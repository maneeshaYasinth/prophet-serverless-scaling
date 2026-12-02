"""
Data for the demo dashboard (src/demo/dashboard.py). Pure: no Streamlit here.

Everything is put on one time axis, **run minutes** (minutes since the run's
started_utc in its meta file), the same axis run_analysis.py uses for its periods
(warm-up 0-63, PC period 65-155), so what the dashboard shows matches the logged
numbers.

    load_run(run)     -> Run: meta, per-minute client summary, decision log, CloudWatch
    minute_summary()  -> requests, felt cold starts, P99 per minute (cached in results/demo/)
    explain(row)      -> plain-language account of one controller decision
    live_pc_status()  -> current Provisioned Concurrency config (read-only AWS call)
    live_cloudwatch() -> last N minutes of Lambda + PC metrics (read-only AWS call)
"""

import json
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import yaml

from src.controller.live_controller import CONDITION_LAYERS
from src.evaluation.rolling_forecast import CONFIG_PATH, REPO_ROOT
from src.evaluation.run_analysis import load_client

CACHE_DIR = REPO_ROOT / "results" / "demo"
RAW_DIR = REPO_ROOT / "data" / "raw"
LOG_DIR = REPO_ROOT / "results" / "controller"
PC_METRICS = {
    "pce": ("ProvisionedConcurrentExecutions", "Maximum"),
    "spill": ("ProvisionedConcurrencySpilloverInvocations", "Sum"),
    "pci": ("ProvisionedConcurrencyInvocations", "Sum"),
}


def load_config() -> dict:
    return yaml.safe_load(CONFIG_PATH.read_text())


def available_runs() -> list[str]:
    """Live runs with a client log and meta file, newest first."""
    runs = [p.name[:-len(".meta.json")] for p in RAW_DIR.glob("*.meta.json")]
    return sorted((r for r in runs if (RAW_DIR / f"{r}.jsonl").exists()), reverse=True)


def read_meta(run: str) -> dict:
    return json.loads((RAW_DIR / f"{run}.meta.json").read_text())


def label(run: str, meta: dict | None = None) -> str:
    m = meta or read_meta(run)
    names = {"c1": "C1 reactive", "c2": "C2 vanilla Prophet", "c3v3": "C3 v3 enhanced",
             "c3": "C3 v1", "c3v2": "C3 v2", "c3-layer2": "C3 Layer 2 only",
             "c3-layer23": "C3 Layers 2+3"}
    return f"{m['pattern']} · {names.get(m['condition'], m['condition'])} · seed {m['seed']} · {run[:13]}"


def minute_summary(run: str, cfg: dict) -> pd.DataFrame:
    """
    Per run minute (by request start, as in run_analysis): requests, felt cold starts
    (> evaluation.felt_cold_start_ms), on-demand inits, P99. Reading a 2M-line client log
    takes ~20 s, so the result is cached in results/demo/RUN_minutes.csv.
    """
    cache = CACHE_DIR / f"{run}_minutes.csv"
    if cache.exists():
        return pd.read_csv(cache)
    meta = read_meta(run)
    t0 = pd.Timestamp(meta["started_utc"]).timestamp()
    df = load_client(run, t0)
    felt_ms = cfg["evaluation"]["felt_cold_start_ms"]
    df["m"] = np.floor(df.start / 60).astype(int)
    df["felt"] = df.rt > felt_ms
    df["od_init"] = df.cold & (df.init == "on-demand")
    g = df.groupby("m")
    out = pd.DataFrame({
        "requests": g.size(),
        "felt": g.felt.sum(),
        "od_inits": g.od_init.sum(),
        "p99_ms": g.rt.quantile(0.99).round(1),
    }).reset_index()
    out = out[(out.m >= 0) & (out.m < meta["minutes"])]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(cache, index=False)
    return out


def spikes_for(run: str, meta: dict) -> list[tuple[float, float]]:
    """
    Spike (start_min, end_min) from TrafficPatternShape with the run's settings, as in
    run_analysis.spike_schedule. That imports Locust, whose gevent monkey-patching breaks
    Streamlit's threads, so it runs in a subprocess; cached in results/demo/RUN_spikes.json.
    """
    if meta["pattern"] != "spiky":
        return []
    cache = CACHE_DIR / f"{run}_spikes.json"
    if not cache.exists():
        code = ("import json, sys; from src.evaluation.run_analysis import spike_schedule; "
                "print(json.dumps(spike_schedule(json.load(sys.stdin))))")
        out = subprocess.run([sys.executable, "-c", code], input=json.dumps(meta), capture_output=True,
                             text=True, cwd=REPO_ROOT, check=True).stdout
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache.write_text(out.strip().splitlines()[-1])
    return [(s / 60, e / 60) for s, e in json.loads(cache.read_text())]


@dataclass
class Run:
    run: str
    meta: dict
    t0: pd.Timestamp            # tz-naive UTC, run minute 0
    minutes: pd.DataFrame       # minute_summary
    log: pd.DataFrame | None    # decision log with m (run minute of the decision); None for C1
    cw: pd.DataFrame | None     # CloudWatch export with m; None if not configured
    spikes: list                # [(start_min, end_min)]
    field: str | None           # forecast field the controller fed to the capacity model


def load_run(run: str, cfg: dict) -> Run:
    meta = read_meta(run)
    t0 = pd.Timestamp(meta["started_utc"]).tz_localize(None)

    def minutes_since(ts):
        return (pd.to_datetime(ts) - t0).dt.total_seconds() / 60

    log = None
    log_path = LOG_DIR / f"{run}.csv"
    if log_path.exists():
        log = pd.read_csv(log_path)
    if log is not None and "configured" not in log:
        log = None  # dry runs before 2026-11-01 never configured PC: nothing to replay
    if log is not None:
        log["m"] = minutes_since(log["now"])
        # Older logs lack later columns (Layer 3 residuals from 2026-11-06-3, covers_up_to with
        # wait_for_ready): a missing one is NaN, and explain() skips what it does not have
        for col in ("covers_from", "covers_to", "covers_up_to", "last_data", "residual_ds", "z_score",
                    "override_target", "window_restart", "target_up"):
            if col not in log:
                log[col] = log["covers_to"] if col == "covers_up_to" else (log["target"] if col == "target_up" else None)
        for col in ("covers_from", "covers_to", "covers_up_to", "last_data", "residual_ds"):
            log[f"{col}_m"] = minutes_since(log[col])
        log["prev_configured"] = log.configured.shift(1).fillna(0)
    cw = None
    cw_path = cfg["demo"]["cloudwatch_exports"].get(run)
    if cw_path and (REPO_ROOT / cw_path).exists():
        cw = pd.read_csv(REPO_ROOT / cw_path)
        cw["m"] = minutes_since(cw["ds"])
    spikes = spikes_for(run, meta)
    layers = CONDITION_LAYERS.get(meta["condition"])
    field = None if layers is None else ("yhat_upper" if "2" in layers else "yhat")
    return Run(run, meta, t0, minute_summary(run, cfg), log, cw, spikes, field)


ACTION_TEXT = {
    "raise": "the forecast needs more than is configured and the last allocation is READY, so PC is raised "
             "now, about 2 min (measured ~84 s) before the demand it is for",
    "lower": "the forecast needs less than is configured; lowering takes ~12 s and only risks cost, "
             "so it is applied at once",
    "keep": "the forecast needs what is already configured",
    "held": "a change is wanted, but a raise is still IN_PROGRESS and a new put would restart it "
            "(Known issue 14), so the controller waits",
    "damped": "a lower smaller than the minimum step is skipped (Layer 5, C3 v2 only)",
}


def explain(row: pd.Series, run: Run, cfg: dict) -> list[str]:
    """Plain-language account of one decision, in the order the controller works."""
    ctl = cfg["controller"]
    t = lambda m: (run.t0 + pd.Timedelta(minutes=m)).round("s").strftime("%H:%M")  # noqa: E731
    if row.status != "ok":
        reason = {"warming_up": f"warming up: Prophet needs {cfg['forecasting']['rolling']['training_window_minutes']} "
                                f"complete minutes of CloudWatch data before the first forecast (has {0 if pd.isna(row.n_train) else int(row.n_train)})",
                  "no_data": "no CloudWatch data yet (run just started)"}.get(row.status, row.status)
        return [f"**{t(row.m)} UTC (run minute {row.m:.0f})**: {reason}. PC stays at {int(row.configured)}."]
    fed = row.yhat_upper_max if run.field == "yhat_upper" else row.yhat_max
    lines = [
        f"**{t(row.m)} UTC (run minute {row.m:.0f})**",
        f"1. **What it knows:** CloudWatch data up to {t(row.last_data_m)} "
        f"(Lambda metrics arrive ~{ctl['cloudwatch_delay_minutes']} min late). Prophet is refitted on the newest "
        f"{int(row.n_train)} minutes; nothing later is used.",
        f"2. **What it forecasts:** PC set now is usable after ~{ctl['pc_ready_minutes']} min, so it forecasts "
        f"{t(row.covers_from_m)}–{t(row.covers_to_m)}. Peak forecast: yhat **{row.yhat_max:,.0f}**, "
        f"yhat_upper **{row.yhat_upper_max:,.0f}** invocations/min.",
        f"3. **Forecast → environments:** feeds **{run.field}** ({fed:,.0f}/min = {fed / 60:,.0f} req/s) to the "
        f"calibrated capacity model → target **{int(row.target)}** (a raise uses {int(row.target_up)}, the peak "
        f"to {t(row.covers_up_to_m)}, because the next raise must wait until this one is READY).",
    ]
    if pd.notna(row.get("z_score")):
        l3 = (f"4. **Layer 3 check:** minute {t(row.residual_ds_m)} measured {row.residual_y:,.0f} vs forecast "
              f"{row.residual_yhat:,.0f} → z = {row.z_score:+.2f}")
        if pd.notna(row.get("override_target")):
            l3 += (f" > {cfg['forecasting']['zscore_anomaly_threshold']}: **emergency override**, target raised to at "
                   f"least {int(row.override_target)}.")
        else:
            l3 += " (no override)."
        lines.append(l3)
    if pd.notna(row.get("window_restart")):
        lines.append(f"5. **Layer 4:** forecast biased for most of the last "
                     f"{cfg['forecasting']['drift_check_minutes']} min → training window restarts at "
                     f"{pd.Timestamp(row.window_restart).strftime('%H:%M')}.")
    lines.append(f"**Decision: {str(row.action).upper()}** {int(row.prev_configured)} → {int(row.configured)}. "
                 f"PC was {row.pc_status} with {int(row.pc_allocated)} allocated; "
                 f"{ACTION_TEXT.get(row.action, '')}.")
    return lines


def environment_state(run: Run, minute: int) -> dict:
    """
    Execution environments in one run minute, for the environments view (envview.py).

    PC side (decision log, latest decision at or before the minute): configured and
    allocated PC; configured - allocated while IN_PROGRESS are environments still being
    created. PC busy = ProvisionedConcurrentExecutions (CloudWatch peak), the rest idle.
    On-demand side: peak concurrency - PC busy; of those, the on-demand inits the client
    log saw this minute are new environments (cold starts). Request split = PC invocations
    vs spillover (CloudWatch). Peaks within a minute, so this is a snapshot, not a census.
    """
    st = {"minute": minute, "requests": 0, "configured": 0, "allocated": 0, "pc_status": "none",
          "creating": 0, "pc_busy": 0, "pc_idle": 0, "od_warm": 0, "od_new": 0, "pc_share": 0.0,
          "felt": 0, "condition": run.meta["condition"]}
    mrow = run.minutes[run.minutes.m == minute]
    if len(mrow):
        st.update(requests=int(mrow.requests.iloc[0]), felt=int(mrow.felt.iloc[0]),
                  od_new=int(mrow.od_inits.iloc[0]))
    if run.log is not None:
        at = run.log[run.log.m.round() <= minute]
        if len(at):
            r = at.iloc[-1]
            st.update(configured=int(r.configured), allocated=int(r.pc_allocated), pc_status=str(r.pc_status))
            # pc_status is read before this decision's put, so a raise made now is creating too
            if r.pc_status == "IN_PROGRESS" or r.action == "raise":
                st["creating"] = max(int(r.configured) - int(r.pc_allocated), 0)
    conc = 0
    if run.cw is not None:
        c = run.cw[np.floor(run.cw.m).astype(int) == minute]
        if len(c):
            c = c.iloc[0]
            conc = int(c.concurrency)
            pce = int(c.get("pce", 0) or 0) if "pce" in run.cw else 0
            st["pc_busy"] = min(pce, st["allocated"]) if st["allocated"] else 0
            pci, spill = (float(c.get("pci", 0) or 0), float(c.get("spill", 0) or 0)) if "pci" in run.cw else (0, 0)
            st["pc_share"] = pci / (pci + spill) if pci + spill > 0 else 0.0
    st["pc_idle"] = max(st["allocated"] - st["pc_busy"], 0)
    od_total = max(conc - st["pc_busy"], st["od_new"])
    st["od_warm"] = od_total - st["od_new"]
    return st


# --- Live (read-only AWS calls) ---------------------------------------------------

def live_pc_status(cfg: dict) -> dict:
    import boto3
    aws = cfg["aws"]
    lam = boto3.client("lambda", region_name=aws["region"])
    try:
        pc = lam.get_provisioned_concurrency_config(FunctionName=aws["function_name"], Qualifier=aws["alias"])
    except lam.exceptions.ProvisionedConcurrencyConfigNotFoundException:
        return {"status": "none", "requested": 0, "allocated": 0, "available": 0, "reason": ""}
    return {"status": pc["Status"], "requested": pc.get("RequestedProvisionedConcurrentExecutions", 0),
            "allocated": pc.get("AllocatedProvisionedConcurrentExecutions", 0),
            "available": pc.get("AvailableProvisionedConcurrentExecutions", 0),
            "reason": pc.get("StatusReason", ""), "updated": pc.get("LastModified", "")}


def live_cloudwatch(cfg: dict) -> pd.DataFrame:
    import src.data_generation.cloudwatch_fetch as cf
    metrics = {**cf.METRICS, **PC_METRICS}
    end = datetime.now(timezone.utc)
    start = end - timedelta(minutes=cfg["demo"]["live_window_minutes"])
    old = dict(cf.METRICS)
    try:
        cf.METRICS.clear()
        cf.METRICS.update(metrics)
        df = cf.fetch(start, end)
    finally:
        cf.METRICS.clear()
        cf.METRICS.update(old)
    for c in PC_METRICS:
        df[c] = df[c].fillna(0) if c in df else 0.0
    return df
