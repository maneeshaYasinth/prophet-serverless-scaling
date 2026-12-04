"""
Do the chosen settings hold up against alternatives? Offline replay on recorded runs (no AWS).

1. Training window: forecast error at the steps a decision uses, per window length, on the same
   origins for every window (those the longest window can reach).
2. Forecast band: for each interval width, the PC that yhat_upper would ask for, and how many
   minutes it would have covered (PC >= measured concurrency) against its size (cost).
3. Felt cold start threshold: how many responses each threshold would count.
4. Constant PC: C3's allocated PC in the PC period against a constant PC of the same mean
   (same allocation cost): minutes covered, inside spikes and overall.

Coverage is not a cold-start count: warm on-demand environments and spillover (Known issue 17)
are not modelled. It ranks settings; it does not replace a live run.

Usage: python -m src.evaluation.design_checks      ->  results/analysis/design_checks.json
"""

import json
import logging

import numpy as np
import pandas as pd
import yaml

from src.controller.capacity_model import CapacityModel
from src.evaluation.rolling_forecast import CONFIG_PATH, REPO_ROOT
from src.evaluation.run_analysis import OUT_DIR, spike_schedule
from src.forecasting.prophet_baseline import fit_vanilla_prophet


def load_series(path):
    df = pd.read_csv(REPO_ROOT / path, parse_dates=["ds"])
    return df.iloc[1:-1].reset_index(drop=True)  # first and last minute are partial


def capacity(cfg, pattern):
    ctl = cfg["controller"]
    f = ctl["calibration_file_by_pattern"].get(pattern, ctl["calibration_file"])
    return CapacityModel.load(REPO_ROOT / f, max_concurrency=ctl["max_provisioned_concurrency"])


def forecasts(cfg, df, pattern, window, start, widths):
    """One row per (origin, width): error over the decision's steps, and the PC yhat_upper asks for."""
    fc, ctl, roll = cfg["forecasting"], cfg["controller"], cfg["forecasting"]["rolling"]
    lo, hi = ctl["cloudwatch_delay_minutes"] + ctl["pc_ready_minutes"] + 1, fc["regressor_lag_minutes"]
    cap, rows = capacity(cfg, pattern), []
    for o in range(start, len(df) - hi + 1):
        m = fit_vanilla_prophet(df.iloc[o - window:o][["ds", "y"]], interval_width=fc["confidence_interval"],
                                seasonality_period_minutes=cfg["traffic_patterns"][pattern].get("period_minutes"),
                                fourier_order=roll["fourier_order"])
        act = df.iloc[o + lo - 1:o + hi]
        for w in widths:
            m.interval_width = w  # changes only the band, not the fit
            f = m.predict(act[["ds"]])
            # the decision is in charge of its first two steps (covers_from..covers_to)
            rows.append({"width": w, "abs_err": np.abs(act.y.to_numpy() - f.yhat.to_numpy()).mean(), "y": act.y.mean(),
                         "pc": cap.target(f.yhat_upper.iloc[:2].max()), "need": act.concurrency.iloc[0]})
    return pd.DataFrame(rows)


def main():
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    dc, ev, chosen_w = cfg["design_checks"], cfg["evaluation"], cfg["forecasting"]["rolling"]["training_window_minutes"]
    logging.getLogger("cmdstanpy").disabled = True
    np.random.seed(cfg["forecasting"]["rolling"]["random_seed"])
    out = {"window_error_pct": {}, "band": {}}
    start = max(dc["windows_minutes"])
    for pattern, path in dc["series"].items():
        df = load_series(path)
        out["window_error_pct"][pattern] = {}
        for w in dc["windows_minutes"]:
            r = forecasts(cfg, df, pattern, w, start, [cfg["forecasting"]["confidence_interval"]])
            out["window_error_pct"][pattern][w] = round(100 * r.abs_err.sum() / r.y.sum(), 1)
        r = forecasts(cfg, df, pattern, chosen_w, chosen_w, dc["interval_widths"])
        busy = r.groupby("width").need.transform(lambda n: n > 2 * n.median())  # spike minutes
        out["band"][pattern] = {w: {"mean_pc": round(g.pc.mean(), 1), "covered_pct": round(100 * (g.pc >= g.need).mean(), 1),
                                    "spike_minutes": int(busy[g.index].sum()),
                                    "spike_covered": int((g.pc >= g.need)[busy[g.index]].sum())}
                                for w, g in r.groupby("width")}

    counts = {t: 0 for t in dc["felt_thresholds_ms"]}
    with open(REPO_ROOT / "data" / "raw" / f"{dc['threshold_run']}.jsonl") as f:
        for line in f:
            rt = json.loads(line)["response_time_ms"]
            for t in counts:
                counts[t] += rt > t
    out["responses_above_ms"] = counts

    out["constant_pc"] = {}
    for run in dc["controller_runs"]:
        meta = json.loads((REPO_ROOT / "data" / "raw" / f"{run}.meta.json").read_text())
        t0 = pd.Timestamp(meta["started_utc"]).tz_localize(None).floor("min")
        log = pd.read_csv(REPO_ROOT / "results" / "controller" / f"{run}.csv", parse_dates=["now"])
        cw = pd.read_csv(REPO_ROOT / cfg["demo"]["cloudwatch_exports"][run], parse_dates=["ds"])
        d = cw.merge(log.assign(ds=log.now.dt.floor("min"))[["ds", "pc_allocated"]], on="ds")
        d["m"] = (d.ds - t0).dt.total_seconds() / 60
        d = d[(d.m >= ev["handover_end_minute"]) & (d.m < ev["pc_period_minutes"][1])]
        spike = np.zeros(len(d), bool)
        for s, e in spike_schedule(meta):
            spike |= ((d.m + 1 > s / 60) & (d.m < e / 60)).to_numpy()
        const = int(np.ceil(d.pc_allocated.mean()))
        out["constant_pc"][run] = {
            "c3_mean_pc": round(d.pc_allocated.mean(), 1), "c3_min": int(d.pc_allocated.min()), "c3_max": int(d.pc_allocated.max()),
            "peak_concurrency": int(d.concurrency.max()), "minutes": len(d), "spike_minutes": int(spike.sum()),
            "c3_covered": int((d.pc_allocated >= d.concurrency).sum()), "constant_covered": int((const >= d.concurrency).sum()),
            "c3_spike_covered": int((d.pc_allocated >= d.concurrency)[spike].sum()),
            "constant_spike_covered": int((const >= d.concurrency)[spike].sum())}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "design_checks.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
