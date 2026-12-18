"""
Few-shot evaluation: forecast accuracy against how long the function has existed.

Replays a trace from its first minute as if the function had just been deployed. At each
origin t (t = minutes since the trace started) every model sees only the minutes before t,
capped at the training window W (forecasting.rolling.training_window_minutes), the window the
live controller uses, and forecasts t+1 .. t+H:

    lstm_fewshot   pre-trained on the other patterns, output layer fine-tuned on the pairs before t
    lstm_zeroshot  pre-trained only: no data from this function at all
    lstm_scratch   same LSTM trained only on the pairs before t: what pre-training adds
    prophet        vanilla Prophet (C2's model) fitted on the minutes before t; the live
                   controller waits until t = W, so t < W shows what it would do earlier
    snaive         seasonal naive, seasonal pattern only, once a full cycle has been seen

Metrics per model and history bucket (forecasting.fewshot.bucket_edges_minutes), over all
horizons and over the horizons a live decision uses (6..9, as in compare_forecasters):
    wMAPE        sum |y - yhat| / sum y, in %: scale-free, so traces of different volume compare
    coverage     share of actuals inside [yhat_lower, yhat_upper]; the target is 95%
    above_upper  share of actuals above yhat_upper: minutes that Layer 2 would under-provision

Variants (Analysis 2026-12-18-2): --input-minutes overrides lstm.input_minutes; --pretrain-source
same_pattern pre-trains on other runs of the tested pattern whose traffic is not a copy of it (see
lstm_fewshot.pretrain_files). With no qualifying trace the pre-trained variants are skipped. --tag
writes to results/fewshot/<tag>/ so variants do not overwrite each other.

Usage (from the repo root; traces default to forecasting.fewshot.eval_traces):
    python -m src.evaluation.fewshot_eval
    python -m src.evaluation.fewshot_eval data/processed/spiky_c1_ec2_run2.csv
    python -m src.evaluation.fewshot_eval --input-minutes 30 --pretrain-source same_pattern --tag in30_same
"""

import argparse
import json
import logging
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from src.evaluation.rolling_forecast import ACTUAL_COLOR, CONFIG_PATH, FORECAST_COLOR, INK_SECONDARY, _style
from src.forecasting.lstm_fewshot import (REPO_ROOT, finetune, from_scratch, lstm_forecast, pattern_of,
                                          pretrain)
from src.forecasting.prophet_baseline import fit_vanilla_prophet
from src.forecasting.seasonal_naive import seasonal_naive_forecast

OUT_DIR = REPO_ROOT / "results" / "fewshot"
PLOT_BIN_MINUTES = 5  # x resolution of the figure: wMAPE over 5-minute groups of origins

# Prophet keeps its blue from the other figures; the few-shot LSTM is the challenger
STYLE = {"prophet": ("Prophet (C2 model)", ACTUAL_COLOR, "-"),
         "lstm_fewshot": ("LSTM, pre-trained + fine-tuned", FORECAST_COLOR, "-"),
         "lstm_zeroshot": ("LSTM, pre-trained only", FORECAST_COLOR, ":"),
         "lstm_scratch": ("LSTM, this function only", "#a3a29c", "-"),
         "snaive": ("Seasonal naive", "#52514e", "--")}


def evaluate_trace(path: Path, cfg: dict, source: str) -> tuple[pd.DataFrame, dict]:
    fc = cfg["forecasting"]
    horizon, window = fc["lead_time_minutes"], fc["rolling"]["training_window_minutes"]
    first = fc["lstm"]["input_minutes"]
    pattern = pattern_of(path)
    period = cfg["traffic_patterns"][pattern].get("period_minutes")
    df = pd.read_csv(path, parse_dates=["ds"])[["ds", "y"]].iloc[1:-1].reset_index(drop=True)

    pretrained, info = pretrain(pattern, cfg, source, path)
    rows = []
    for t in range(first, len(df) - horizon + 1):
        hist = df.iloc[max(0, t - window):t]
        actual = df.iloc[t:t + horizon]
        y_hist = hist.y.to_numpy(dtype=float)
        fcsts, n_pairs = {}, None
        if pretrained is not None:
            tuned, n_pairs = finetune(pretrained, y_hist, cfg)
            fcsts["lstm_fewshot"] = lstm_forecast(tuned, y_hist, actual.ds, cfg)
            fcsts["lstm_zeroshot"] = lstm_forecast(pretrained, y_hist, actual.ds, cfg)
        scratch = from_scratch(y_hist, cfg)
        if scratch is not None:
            fcsts["lstm_scratch"] = lstm_forecast(scratch, y_hist, actual.ds, cfg)
        fcsts["prophet"] = fit_vanilla_prophet(
            hist, interval_width=fc["confidence_interval"], seasonality_period_minutes=period,
            fourier_order=fc["rolling"]["fourier_order"]).predict(actual[["ds"]])
        if period and len(hist) > period:
            fcsts["snaive"] = seasonal_naive_forecast(hist, actual.ds, period, fc["confidence_interval"])
        for model, f in fcsts.items():
            for h, (a, p) in enumerate(zip(actual.itertuples(), f.itertuples()), start=1):
                rows.append({"trace": path.stem, "pattern": pattern, "model": model, "origin": a.ds if h == 1 else None,
                             "history_minutes": t, "n_pairs": n_pairs, "h": h, "ds": a.ds, "y": a.y,
                             "yhat": p.yhat, "yhat_lower": p.yhat_lower, "yhat_upper": p.yhat_upper})
    out = pd.DataFrame(rows)
    out["origin"] = out.groupby(["model", "history_minutes"]).origin.transform("first")
    return out, info


def add_errors(r: pd.DataFrame) -> pd.DataFrame:
    return r.assign(abs_err=(r.y - r.yhat).abs(),
                    covered=(r.y >= r.yhat_lower) & (r.y <= r.yhat_upper),
                    above_upper=r.y > r.yhat_upper)


def metrics(d: pd.DataFrame) -> pd.Series:
    return pd.Series({"forecasts": len(d),
                      "wmape_pct": d.abs_err.sum() / d.y.sum() * 100,
                      "coverage_pct": d.covered.mean() * 100,
                      "above_upper_pct": d.above_upper.mean() * 100})


def summarize(r: pd.DataFrame, edges: list[int], decision_h: range) -> pd.DataFrame:
    labels = [f"{a}-{b - 1}" for a, b in zip(edges, edges[1:])] + [f"{edges[-1]}+"]
    r = r.assign(bucket=pd.cut(r.history_minutes, edges + [np.inf], right=False, labels=labels))
    keys = ["pattern", "model", "bucket"]
    every = r.groupby(keys, observed=True)[r.columns].apply(metrics)
    dec = r[r.h.isin(decision_h)].groupby(keys, observed=True)[r.columns].apply(metrics)
    table = every.join(dec.drop(columns="forecasts").add_suffix(f"_h{decision_h[0]}_{decision_h[-1]}"))
    return table.round(1)


def plot(r: pd.DataFrame, window: int, decision_h: range, out_path: Path):
    traces = list(dict.fromkeys(r.trace))
    fig, axes = plt.subplots(1, len(traces), figsize=(5.2 * len(traces), 4.2), constrained_layout=True,
                             squeeze=False)
    dec = r[r.h.isin(decision_h)]
    for ax, trace in zip(axes[0], traces):
        d = dec[dec.trace == trace]
        d = d.assign(bin=d.history_minutes // PLOT_BIN_MINUTES * PLOT_BIN_MINUTES)
        for model, (label, color, ls) in STYLE.items():
            m = d[d.model == model]
            if m.empty:
                continue
            w = m.groupby("bin").apply(lambda g: g.abs_err.sum() / g.y.sum() * 100, include_groups=False)
            ax.plot(w.index + PLOT_BIN_MINUTES / 2, w.values, color=color, linestyle=ls, linewidth=2, label=label)
        ax.axvline(window, color=INK_SECONDARY, linewidth=1, linestyle="--")
        ax.text(window, ax.get_ylim()[1], f" controller's\n {window}-min window full", color=INK_SECONDARY,
                fontsize=8, va="top")
        ax.set_title(f"({'abc'[traces.index(trace)]}) {d.pattern.iloc[0]}", loc="left", fontsize=11)
        ax.set_xlabel("Minutes since the function started")
        ax.set_ylabel(f"wMAPE at {decision_h[0]}-{decision_h[-1]} min ahead (%)")
        _style(ax)
    # One legend for all panels, below them: seasonal naive appears only in the seasonal panel
    handles = {}
    for ax in axes[0]:
        for h, lab in zip(*ax.get_legend_handles_labels()):
            handles.setdefault(lab, h)
    fig.legend(handles.values(), handles.keys(), loc="outside lower center", ncol=len(handles), frameon=False,
               fontsize=9)
    for ext in ("png", "pdf"):
        fig.savefig(out_path.with_suffix(f".{ext}"), dpi=200)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("traces", nargs="*", help="processed CSVs; default forecasting.fewshot.eval_traces")
    p.add_argument("--input-minutes", type=int, help="override forecasting.lstm.input_minutes")
    p.add_argument("--pretrain-source", choices=["other_patterns", "same_pattern"], default="other_patterns")
    p.add_argument("--tag", help="write to results/fewshot/<tag>/")
    args = p.parse_args()
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    if args.input_minutes:
        cfg["forecasting"]["lstm"]["input_minutes"] = args.input_minutes
    out_dir = OUT_DIR / args.tag if args.tag else OUT_DIR
    fc, ctl = cfg["forecasting"], cfg["controller"]
    lo = ctl["cloudwatch_delay_minutes"] + ctl["pc_ready_minutes"] + 1
    decision_h = range(lo, fc["regressor_lag_minutes"] + 1)

    logging.getLogger("cmdstanpy").disabled = True
    np.random.seed(fc["rolling"]["random_seed"])  # Prophet's uncertainty sampling
    out_dir.mkdir(parents=True, exist_ok=True)

    paths = [REPO_ROOT / t for t in (args.traces or fc["fewshot"]["eval_traces"])]
    all_rows, pretrain_info = [], []
    for path in paths:
        start = time.time()
        rows, info = evaluate_trace(path, cfg, args.pretrain_source)
        rows.to_csv(out_dir / f"{path.stem}_fewshot_forecasts.csv", index=False)
        all_rows.append(rows)
        pretrain_info.append(info)
        print(f"{path.stem}: {rows.history_minutes.nunique()} origins, pre-trained on {info['windows']} "
              f"windows from {len(info['files'])} traces, {time.time() - start:.0f} s")

    r = add_errors(pd.concat(all_rows, ignore_index=True))
    table = summarize(r, fc["fewshot"]["bucket_edges_minutes"], decision_h)
    table.to_csv(out_dir / "fewshot_summary.csv")
    (out_dir / "fewshot_meta.json").write_text(json.dumps(
        {"traces": [str(p.relative_to(REPO_ROOT)) for p in paths], "pretrain_source": args.pretrain_source,
         "lstm": fc["lstm"],
         "training_window_minutes": fc["rolling"]["training_window_minutes"],
         "horizon_minutes": fc["lead_time_minutes"], "decision_horizons": list(decision_h),
         "pretraining": pretrain_info}, indent=2))
    plot(r, fc["rolling"]["training_window_minutes"], decision_h, out_dir / "fewshot_wmape")
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(table)
    print(f"Saved to {out_dir}")


if __name__ == "__main__":
    main()
