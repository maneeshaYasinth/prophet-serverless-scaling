"""
Prophet vs benchmark forecasters on the same walk-forward forecasts.

Reads results/rolling_forecast/<name>_forecasts.csv (Prophet) and <name>_<model>_forecasts.csv
for each benchmark (snaive = seasonal naive, arima = auto-ARIMA, lstm = few-shot LSTM), which share origins,
horizons and actuals, and reports per model:
- MAE, MAPE, 95%-band coverage and band width, over all horizons and over the horizons a
  live decision uses (decision_horizons below: steps_ahead 6-9, forecasting.regressor_lag_minutes)
- skill = 1 - MAE_prophet / MAE_benchmark  (> 0: Prophet better; 0.2 = 20% less error)
- share of individual forecasts where Prophet's error is smaller (paired)

Usage (after running rolling_forecast once per model, same --trim-edges choice):
    python -m src.evaluation.compare_forecasters seasonal_c2dry_ec2_run1
    python -m src.evaluation.compare_forecasters steady_c1_seed7_ec2_run1 --models arima
"""

import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import yaml

from src.evaluation.rolling_forecast import ACTUAL_COLOR, CONFIG_PATH, RESULTS_DIR, _style

# Prophet is the subject (blue); benchmarks are quiet (grey, and a muted second hue)
STYLE = {"prophet": ("Prophet", ACTUAL_COLOR),
         "snaive": ("Seasonal naive (same minute, one cycle ago)", "#a3a29c"),
         "arima": ("Auto-ARIMA (order chosen per window)", "#eb6834"),
         "lstm": ("Few-shot LSTM (pre-trained on other patterns)", "#52514e")}


SHORT = {"snaive": "seasonal naive", "arima": "auto-ARIMA", "lstm": "few-shot LSTM"}


def load(name: str, model: str) -> pd.DataFrame:
    suffix = "" if model == "prophet" else f"_{model}"
    df = pd.read_csv(RESULTS_DIR / f"{name}{suffix}_forecasts.csv", parse_dates=["origin", "ds"])
    return df.assign(
        abs_err=(df.y - df.yhat).abs(),
        covered=(df.y >= df.yhat_lower) & (df.y <= df.yhat_upper),
        band=df.yhat_upper - df.yhat_lower,
    )


def stats(df: pd.DataFrame) -> dict:
    return {"mae": round(df.abs_err.mean(), 1), "mape_pct": round((df.abs_err / df.y).mean() * 100, 2),
            "coverage_pct": round(df.covered.mean() * 100, 1), "mean_band_width": round(df.band.mean(), 1)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name", help="data file stem, e.g. seasonal_c2dry_ec2_run1")
    p.add_argument("--models", nargs="+", default=["snaive"], choices=["snaive", "arima", "lstm"],
                   help="benchmarks to compare with Prophet")
    args = p.parse_args()
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    ctl = cfg["controller"]
    # A live decision uses steps cloudwatch_delay + pc_ready + 1 .. regressor_lag (6..9)
    lo = ctl["cloudwatch_delay_minutes"] + ctl["pc_ready_minutes"] + 1
    decision_h = range(lo, cfg["forecasting"]["regressor_lag_minutes"] + 1)

    data = {m: load(args.name, m) for m in ["prophet", *args.models]}
    prophet = data["prophet"]
    rows, skills = [], []
    for m, df in data.items():
        paired = prophet.merge(df, on=["origin", "h"], suffixes=("_p", "_b"))
        if len(paired) != len(prophet):
            raise SystemExit(f"{m} forecasts do not cover the same origins and horizons as Prophet")
        dec = df[df.h.isin(decision_h)]
        rows.append({"model": m, "forecasts": len(df), **stats(df),
                     **{f"{k}_h{lo}_{decision_h[-1]}": v for k, v in stats(dec).items()}})
        if m != "prophet":
            pd_ = paired[paired.h.isin(decision_h)]
            skills.append({"benchmark": m,
                           "skill_all_h": round(1 - prophet.abs_err.mean() / df.abs_err.mean(), 3),
                           f"skill_h{lo}_{decision_h[-1]}": round(1 - pd_.abs_err_p.mean() / pd_.abs_err_b.mean(), 3),
                           "prophet_closer_pct": round((paired.abs_err_p < paired.abs_err_b).mean() * 100, 1)})
    table = pd.DataFrame(rows).set_index("model")
    skill = pd.DataFrame(skills).set_index("benchmark")
    by_h = pd.DataFrame({m: df.groupby("h").abs_err.mean() for m, df in data.items()})

    suffix = "" if args.models == ["snaive"] else "_" + "_".join(args.models)
    out = RESULTS_DIR / f"{args.name}_comparison{suffix}"
    table.to_csv(f"{out}.csv")
    skill.to_csv(f"{out}_skill.csv")
    by_h.round(2).to_csv(f"{out}_by_horizon.csv")

    fig, ax = plt.subplots(figsize=(8, 4), constrained_layout=True)
    ax.axvspan(lo - 0.5, decision_h[-1] + 0.5, color="#e4e3df", alpha=0.5, linewidth=0)
    ax.text(lo - 0.4, 0, " horizons a decision uses", color="#52514e", fontsize=9, va="bottom")
    for m in reversed(list(data)):  # Prophet drawn last, on top
        label, color = STYLE[m]
        ax.plot(by_h.index, by_h[m], color=color, linewidth=2, marker="o", markersize=5, label=label)
    ax.set_ylim(bottom=0)
    ax.set_xticks(by_h.index)
    ax.set_xlabel("Forecast horizon (minutes ahead)")
    ax.set_ylabel("Mean absolute error (invocations per minute)")
    parts = [f"{s:+.0%} vs {SHORT[b]}" for b, s in skill[f"skill_h{lo}_{decision_h[-1]}"].items()]
    ax.set_title(f"Prophet skill at {lo}-{decision_h[-1]} min ahead: " + ", ".join(parts), loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    _style(ax)
    fig.savefig(f"{out}.png", dpi=200)
    plt.close(fig)

    print(table.to_string())
    print(skill.to_string())
    print(f"Saved {out}.csv, _skill.csv, _by_horizon.csv, .png")


if __name__ == "__main__":
    main()
