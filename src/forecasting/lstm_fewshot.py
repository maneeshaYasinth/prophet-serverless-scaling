"""
Few-shot LSTM forecaster: a benchmark for Prophet (supervisor request, 2026-12-18).

Why few-shot. Prophet learns only from the function it forecasts, so the live controller waits
for 60 minutes of history before its first forecast. An LSTM can instead learn the general shape
of request traffic from OTHER functions first (pre-training), then adapt to a new function from
a few minutes of its own data (fine-tuning). The question it answers: can a pre-trained model
forecast usefully from 15-30 minutes of a new function's history?

How it works
1. Windows. A series is cut into pairs: input = L minutes, target = the next H minutes
   (L = lstm.input_minutes, H = forecasting.lead_time_minutes).
2. Scaling. Each pair is divided by the mean of its input window. Traces differ in volume
   (20 to 1000+ req/s), so without this the model would learn volumes, not shapes, and
   could not transfer between functions.
3. Quantile output. For every future minute the model outputs three quantiles: the band edges
   (1 - w)/2 and (1 + w)/2 (w = forecasting.confidence_interval) and the median. They are
   trained with the pinball loss, whose minimum is exactly that quantile. The upper one plays
   the role of Prophet's yhat_upper, so Layer 2 and the capacity model work unchanged.
4. Pre-training on every trace of the other traffic patterns (leave-one-pattern-out): the
   pattern being tested is never seen, as for a genuinely new function.
5. Fine-tuning on the pairs inside the new function's history only. finetune_scope "head"
   adapts only the output layer (~1k of ~5.5k weights): with few examples, adapting
   everything would overfit them.

No future data: a pair is used for fine-tuning only if its whole target lies before the
forecast origin, and the forecast's input is the L minutes just before the origin.
Settings: forecasting.lstm in configs/experiment_config.yaml.
"""

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

REPO_ROOT = Path(__file__).resolve().parents[2]
MIN_SCALE = 1.0  # invocations per minute; guards the division when an input window is all zeros

# torch 2.16 on macOS: the oneDNN LSTM kernel fails under no_grad ("could not create a primitive").
# The plain kernel gives the same results, and these models are small enough that speed does not matter
torch.backends.mkldnn.enabled = False


def quantile_levels(interval_width: float) -> tuple[float, float, float]:
    """(lower, median, upper) quantiles matching a central interval of this width."""
    return ((1 - interval_width) / 2, 0.5, (1 + interval_width) / 2)


class QuantileLSTM(nn.Module):
    """One LSTM layer reads the scaled input minutes; a linear head maps its last state to
    horizon x n_quantiles outputs."""

    def __init__(self, horizon: int, n_quantiles: int, hidden_size: int, num_layers: int):
        super().__init__()
        self.horizon, self.n_quantiles = horizon, n_quantiles
        self.lstm = nn.LSTM(1, hidden_size, num_layers, batch_first=True)
        self.head = nn.Linear(hidden_size, horizon * n_quantiles)

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # x: (batch, input_minutes)
        out, _ = self.lstm(x.unsqueeze(-1))
        return self.head(out[:, -1]).view(-1, self.horizon, self.n_quantiles)


def make_windows(y: np.ndarray, input_minutes: int, horizon: int) -> tuple[np.ndarray, np.ndarray]:
    """Every (input, target) pair in y, each scaled by its input window's mean.
    Pair i: input y[i : i+L], target y[i+L : i+L+H]."""
    n = len(y) - input_minutes - horizon + 1
    if n <= 0:
        return np.empty((0, input_minutes)), np.empty((0, horizon))
    start = np.arange(n)[:, None]
    x = y[start + np.arange(input_minutes)]
    t = y[start + input_minutes + np.arange(horizon)]
    scale = np.maximum(x.mean(axis=1, keepdims=True), MIN_SCALE)
    return x / scale, t / scale


def pinball_loss(pred: torch.Tensor, target: torch.Tensor, levels: torch.Tensor) -> torch.Tensor:
    """Quantile loss: under-forecasts cost q per unit, over-forecasts (1 - q), so the minimum
    sits at the q-quantile. pred (B, H, Q), target (B, H), levels (Q,)."""
    err = target.unsqueeze(-1) - pred
    return torch.maximum(levels * err, (levels - 1) * err).mean()


def train(model: QuantileLSTM, x: np.ndarray, t: np.ndarray, levels, epochs: int, lr: float,
          batch_size: int, seed: int, params=None) -> float:
    """Adam on the pinball loss; params limits which weights move (fine-tuning). Returns the
    final loss over all pairs."""
    xt, tt = torch.tensor(x, dtype=torch.float32), torch.tensor(t, dtype=torch.float32)
    q = torch.tensor(levels, dtype=torch.float32)
    opt = torch.optim.Adam(model.parameters() if params is None else params, lr=lr)
    gen = torch.Generator().manual_seed(seed)
    for _ in range(epochs):
        order = torch.randperm(len(xt), generator=gen)
        for b in range(0, len(xt), batch_size):
            i = order[b:b + batch_size]
            opt.zero_grad()
            pinball_loss(model(xt[i]), tt[i], q).backward()
            opt.step()
    with torch.no_grad():
        return float(pinball_loss(model(xt), tt, q))


def new_model(cfg: dict, horizon: int) -> QuantileLSTM:
    lc = cfg["forecasting"]["lstm"]
    torch.manual_seed(lc["random_seed"])  # same initial weights every time
    return QuantileLSTM(horizon, 3, lc["hidden_size"], lc["num_layers"])


def pattern_of(path: Path) -> str:
    """Traffic pattern from the file name: steady_..., spiky_..., seasonal_..."""
    return path.stem.split("_")[0]


def load_series(path: Path) -> np.ndarray:
    """y of a processed trace, first and last (partial) minute dropped."""
    return pd.read_csv(path)["y"].to_numpy(dtype=float)[1:-1]


def shared_traffic_corr(a: np.ndarray, b: np.ndarray) -> float:
    """Correlation of minute-to-minute changes over the common length. Runs of the same pattern share
    its shape, but the shape barely moves from one minute to the next; the seeded noise and spike
    schedule do. A high value therefore means the same seed, i.e. the same traffic, not just the
    same pattern (Analysis 2026-12-18-2)."""
    n = min(len(a), len(b))
    return float(np.corrcoef(np.diff(a[:n]), np.diff(b[:n]))[0, 1])


def pretrain_files(test_pattern: str, cfg: dict, source: str = "other_patterns",
                   test_path: Path | None = None) -> tuple[list[Path], dict]:
    """Traces to pre-train on, derived copies excluded, and the shared-traffic check made.
    other_patterns: every trace of the other patterns (leave-one-pattern-out).
    same_pattern:   other runs of the same pattern (a "similar function"), minus any whose traffic
                    is a copy of the test trace's (shared_traffic_corr above fewshot.shared_traffic_max_corr)."""
    lc = cfg["forecasting"]["lstm"]
    files = [f for f in sorted((REPO_ROOT / "data" / "processed").glob("*.csv"))
             if not any(f.stem.endswith(s) for s in lc["exclude_suffixes"])]
    if source == "other_patterns":
        return [f for f in files if pattern_of(f) != test_pattern], {}
    if source != "same_pattern":
        raise ValueError(f"unknown pretrain source {source!r}")
    limit = cfg["forecasting"]["fewshot"]["shared_traffic_max_corr"]
    test_y = load_series(test_path)
    corr = {f.name: round(shared_traffic_corr(load_series(f), test_y), 3)
            for f in files if pattern_of(f) == test_pattern and f.stem != test_path.stem}
    return [f for f in files if corr.get(f.name, np.inf) <= limit], corr


def pretrain(test_pattern: str, cfg: dict, source: str = "other_patterns",
             test_path: Path | None = None) -> tuple[QuantileLSTM | None, dict]:
    """Pre-trains on the chosen source. Returns the model (None when no trace qualifies) and a
    record of what it saw."""
    lc, fc = cfg["forecasting"]["lstm"], cfg["forecasting"]
    horizon = fc["lead_time_minutes"]
    files, corr = pretrain_files(test_pattern, cfg, source, test_path)
    info = {"test_pattern": test_pattern, "source": source, "files": [f.name for f in files],
            **({"shared_traffic_corr": corr} if corr else {})}
    if not files:
        return None, {**info, "windows": 0}
    pairs = [make_windows(load_series(f), lc["input_minutes"], horizon) for f in files]
    x = np.concatenate([p[0] for p in pairs])
    t = np.concatenate([p[1] for p in pairs])
    model = new_model(cfg, horizon)
    loss = train(model, x, t, quantile_levels(fc["confidence_interval"]), lc["pretrain_epochs"],
                 lc["pretrain_lr"], lc["batch_size"], lc["random_seed"])
    return model, {**info, "windows": len(x), "final_pinball_loss": round(loss, 4)}


def finetune(pretrained: QuantileLSTM, history: np.ndarray, cfg: dict) -> tuple[QuantileLSTM, int]:
    """A copy of the pre-trained model adapted to the pairs inside `history` (which must end at the
    forecast origin). With no complete pair it is returned unchanged (zero-shot)."""
    lc, fc = cfg["forecasting"]["lstm"], cfg["forecasting"]
    x, t = make_windows(history, lc["input_minutes"], fc["lead_time_minutes"])
    model = copy.deepcopy(pretrained)
    if len(x):
        params = model.head.parameters() if lc["finetune_scope"] == "head" else model.parameters()
        train(model, x, t, quantile_levels(fc["confidence_interval"]), lc["finetune_epochs"],
              lc["finetune_lr"], lc["batch_size"], lc["random_seed"], params=params)
    return model, len(x)


def from_scratch(history: np.ndarray, cfg: dict) -> QuantileLSTM | None:
    """Same architecture trained only on `history`: shows what pre-training adds. None without a pair."""
    lc, fc = cfg["forecasting"]["lstm"], cfg["forecasting"]
    x, t = make_windows(history, lc["input_minutes"], fc["lead_time_minutes"])
    if not len(x):
        return None
    model = new_model(cfg, fc["lead_time_minutes"])
    train(model, x, t, quantile_levels(fc["confidence_interval"]), lc["scratch_epochs"],
          lc["pretrain_lr"], lc["batch_size"], lc["random_seed"])
    return model


def lstm_forecast(model: QuantileLSTM, history: np.ndarray, future_ds: pd.Series, cfg: dict) -> pd.DataFrame:
    """Forecast from the last input_minutes of `history`. Same columns as Prophet's output:
    ds, yhat (median), yhat_lower, yhat_upper."""
    x = history[-cfg["forecasting"]["lstm"]["input_minutes"]:]
    scale = max(float(x.mean()), MIN_SCALE)
    with torch.no_grad():
        q = model(torch.tensor(x / scale, dtype=torch.float32)[None])[0].numpy() * scale
    q = np.sort(q, axis=1)[: len(future_ds)]  # separately learned quantiles can cross; sorting fixes the order
    return pd.DataFrame({"ds": np.asarray(future_ds), "yhat": q[:, 1], "yhat_lower": q[:, 0], "yhat_upper": q[:, 2]})
