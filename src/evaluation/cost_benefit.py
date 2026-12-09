"""
Cost-benefit and break-even for the proactive controller (PP2 panel request: "what does a
user lose if they do not use this system?").

    python -m src.evaluation.cost_benefit

Measured inputs (results/analysis/RUN.json via plot_results.table, PC period, ap-south-1 list
prices), per C2 / C3 cell against C1 on the same traffic:
    extra_usd_per_m      extra cost per million requests
    avoided_per_m        felt cold starts avoided per million requests

What a cold start costs the business is NOT measured (sandbox-lambda has no users), so it is
left as an input, and the result is a break-even:

    break-even value per felt cold start = extra_usd_per_m / avoided_per_m

If one felt cold start costs the business more than this, the controller pays for itself.
With a monthly volume M and a value V per felt cold start:

    monthly extra cost      = extra_usd_per_m * M / 1e6
    monthly loss avoided    = avoided_per_m   * M / 1e6 * V
    net monthly saving      = loss avoided - extra cost
    benefit-to-cost ratio   = loss avoided / extra cost   (> 1: worth it; = V / break-even)

V can be given directly or as abandonment rate x value of one abandoned action.

Assumptions (say them with the numbers): one run per cell; per-million figures assume the
traffic shape of the run (cost and cold starts scale linearly with volume at the same shape);
list prices without free tier or Savings Plans; a cell with no cold starts avoided never pays
off, whatever V is.

Writes to cost_benefit.out_dir (results/figures/):
    fig7_break_even          benefit-to-cost ratio vs value of one felt cold start (log-log)
    cost_benefit.csv         per cell: measured inputs, break-even, and the example workload's
                             monthly figures (cost_benefit.example_* in the config)
"""

import numpy as np
import pandas as pd
import yaml

from src.evaluation.plot_results import (CONFIG_PATH, COLOR, COND_NAME, GRID, INK, INK2, PATTERN_NAME,
                                         REPO_ROOT, load, plt, save, table)

# Line style per traffic pattern (colour stays per condition, as in fig1-fig6)
LINESTYLE = {"steady": ":", "spiky": "-", "spiky_seed9": "--", "seasonal": "-."}


def break_even_table(cfg: dict) -> pd.DataFrame:
    """One row per C2 / C3 cell: measured extra cost and cold starts avoided vs C1, and break-even."""
    df = table(load(cfg))
    df["felt_per_m"] = df.felt_cold_starts / df.requests_pc_period * 1e6
    base = df[df.condition == "c1"].set_index("pattern")
    rows = []
    for _, r in df[df.condition != "c1"].iterrows():
        b = base.loc[r.pattern]
        extra = r.cost_per_m_requests_pc_period_usd - b.cost_per_m_requests_pc_period_usd
        avoided = b.felt_per_m - r.felt_per_m
        rows.append({
            "pattern": r.pattern, "condition": r.condition, "run": r.run, "c1_run": b.run,
            "felt_cold_starts_c1": int(b.felt_cold_starts), "felt_cold_starts": int(r.felt_cold_starts),
            "felt_per_m_c1": round(b.felt_per_m, 2), "felt_per_m": round(r.felt_per_m, 2),
            "avoided_per_m": round(avoided, 2),
            "extra_usd_per_m": round(extra, 4),
            # None: no cold starts avoided, so no value of V makes it pay off
            "break_even_usd_per_cold_start": round(extra / avoided, 5) if avoided > 0 else None,
        })
    return pd.DataFrame(rows)


def monthly(row, monthly_requests: float, value_per_cold_start: float) -> dict:
    """Monthly figures for one cell (a break_even_table row) at a workload and value per cold start."""
    scale = monthly_requests / 1e6
    extra = row["extra_usd_per_m"] * scale
    avoided = max(row["avoided_per_m"], 0.0) * scale
    loss_avoided = avoided * value_per_cold_start
    return {
        "extra_cost_usd": extra,
        "cold_starts_avoided": avoided,
        "loss_avoided_usd": loss_avoided,
        "net_saving_usd": loss_avoided - extra,
        "benefit_cost_ratio": loss_avoided / extra if extra > 0 else None,
    }


def fig_break_even(be: pd.DataFrame, cb: dict, out):
    lo, hi = cb["value_axis_usd"]
    v = np.logspace(np.log10(lo), np.log10(hi), 200)
    example_v = cb["example_abandonment_rate"] * cb["example_value_per_abandoned_usd"]
    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    ax.axhspan(1e-4, 1, color=GRID, alpha=0.6, zorder=0, linewidth=0)
    ax.axhline(1, color=INK2, linewidth=0.9, zorder=1)
    ax.text(hi * 0.9, 0.8, "below 1: costs more than it saves", fontsize=8.5, color=INK2, va="top", ha="right")
    ax.axvline(example_v, color=INK2, linewidth=0.8, linestyle=(0, (2, 2)), zorder=1)
    # "\$": a plain "$" pair would switch matplotlib to mathtext
    ax.text(example_v * 1.08, 1.5e3,
            f"example: {cb['example_abandonment_rate']:.0%} abandon ×\n"
            f"\\${cb['example_value_per_abandoned_usd']:.2f} = \\${example_v:.3f}",
            fontsize=8.5, color=INK2, va="top")
    never = []
    for _, r in be.iterrows():
        name = f"{r.condition.upper()} {PATTERN_NAME[r.pattern].lower()}"
        if r.break_even_usd_per_cold_start is None or pd.isna(r.break_even_usd_per_cold_start):
            never.append(f"{name}: {r.felt_cold_starts_c1} → {r.felt_cold_starts} felt")
            continue
        x0 = r.break_even_usd_per_cold_start
        ax.plot(v, v / x0, color=COLOR[r.condition], linestyle=LINESTYLE[r.pattern], linewidth=2, zorder=3,
                label=f"{name}: {r.felt_cold_starts_c1} → {r.felt_cold_starts} felt, break-even \\${x0:.4f}")
        ax.scatter([x0], [1], color=COLOR[r.condition], edgecolor="white", linewidth=1.2, s=45, zorder=4)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(lo, hi)
    ax.set_ylim(1e-2, 1e4)
    ax.grid(color=GRID, linewidth=0.8, zorder=0, which="major")
    ax.set_xlabel("Value of one felt cold start to the business (USD, log scale)")
    ax.set_ylabel("Loss avoided ÷ extra cost (log scale)")
    ax.set_title("Break-even: when the controller's extra Provisioned Concurrency spend pays off", color=INK)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, fontsize=8.5, ncol=2)
    if never:
        ax.text(0.98, 0.03, "No cold starts avoided (never pays off):\n" + "\n".join(never),
                transform=ax.transAxes, ha="right", va="bottom", fontsize=8.5, color=INK,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=GRID))
    save(fig, out, "fig7_break_even")


def main():
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    cb = cfg["cost_benefit"]
    out = REPO_ROOT / cb["out_dir"]
    out.mkdir(parents=True, exist_ok=True)
    be = break_even_table(cfg)
    example_v = cb["example_abandonment_rate"] * cb["example_value_per_abandoned_usd"]
    ex = pd.DataFrame([monthly(r, cb["example_monthly_requests"], example_v) for _, r in be.iterrows()])
    ex.columns = [f"example_{c}" for c in ex.columns]
    full = pd.concat([be, ex.round(4)], axis=1)
    full.to_csv(out / "cost_benefit.csv", index=False)
    fig_break_even(be, cb, out)
    print(full[["pattern", "condition", "felt_per_m_c1", "felt_per_m", "avoided_per_m", "extra_usd_per_m",
                "break_even_usd_per_cold_start", "example_extra_cost_usd", "example_loss_avoided_usd",
                "example_net_saving_usd"]].to_string(index=False))
    print(f"Example workload: {cb['example_monthly_requests']:,} requests/month, "
          f"value per felt cold start ${example_v:.4f} (assumption, not measured)")
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
