"""
Thesis figures and table for the 3x3 experiment, from results/analysis/RUN.json
(run_analysis.py). Which run fills which cell: configs/experiment_config.yaml,
results_figures.cells. All numbers are the PC period (run minutes 65-155, the
controller in charge) unless a figure says otherwise.

    python -m src.evaluation.plot_results

Writes to results_figures.out_dir (results/figures/):
    fig1_felt_cold_starts      felt cold starts per cell (+ spiky seed 9)
    fig2_tail_latency          P95 and P99 per cell
    fig3_spiky_latency_split   spiky P95 / P99 inside vs outside spikes (Known issue 19)
    fig4_cost                  cost per million requests, PC period, % vs C1
    fig5_tradeoff              felt cold starts avoided vs extra cost, every C2 / C3 cell
    fig6_per_spike             spiky seed 7 felt cold starts per spike, C1 vs C2 vs C3
    results_3x3.csv            every number plotted (the table view of the figures)
each figure as .png (300 dpi, drafts) and .pdf (vector, for the bound thesis).

Colours: validated categorical palette, first three slots (blue / orange / aqua:
all-pairs CVD dE >= 9.2, normal-vision dE >= 24). Aqua is below 3:1 contrast on
white, so every bar carries its value as text. C2 and C3 are also hatched
(45 / 135 degrees) so the conditions survive greyscale printing.
"""

import json

import matplotlib
import numpy as np
import pandas as pd
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

from src.evaluation.rolling_forecast import CONFIG_PATH, REPO_ROOT  # noqa: E402

COND = ["c1", "c2", "c3"]
COND_NAME = {"c1": "C1 Reactive", "c2": "C2 Vanilla Prophet", "c3": "C3 Enhanced Prophet"}
COLOR = {"c1": "#2a78d6", "c2": "#eb6834", "c3": "#1baf7a"}
HATCH = {"c1": "", "c2": "////", "c3": "\\\\\\\\"}
PATTERN_NAME = {"steady": "Steady", "spiky": "Spiky (seed 7)", "spiky_seed9": "Spiky (seed 9)",
                "seasonal": "Seasonal"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e6e6e3"

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10, "xtick.labelsize": 9.5,
    "ytick.labelsize": 9, "legend.fontsize": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "hatch.color": "white", "hatch.linewidth": 0.8, "savefig.bbox": "tight", "pdf.fonttype": 42,
})


def load(cfg):
    cells = cfg["results_figures"]["cells"]
    out = {}
    for pattern, runs in cells.items():
        for cond, run in runs.items():
            out[(pattern, cond)] = json.loads((REPO_ROOT / "results" / "analysis" / f"{run}.json").read_text())
    return out


def table(res) -> pd.DataFrame:
    rows = []
    for (pattern, cond), r in res.items():
        pc, ah = r["pc_period"], r["pc_period_after_handover"]
        rows.append({
            "pattern": pattern, "condition": cond, "run": r["run"], "seed": r["seed"],
            "requests_pc_period": pc["requests"], "p95_ms": pc["p95_ms"], "p99_ms": pc["p99_ms"],
            "p999_ms": pc["p999_ms"], "felt_cold_starts": pc["felt_cold_starts"],
            "felt_cold_starts_after_handover": ah["felt_cold_starts"],
            "on_demand_inits": pc["on_demand_inits"],
            "felt_per_100k_requests": round(pc["felt_cold_starts"] / pc["requests"] * 1e5, 2),
            "warmup_felt_cold_starts": r["warmup"]["felt_cold_starts"], "warmup_p99_ms": r["warmup"]["p99_ms"],
            "p95_inside_spikes_ms": r.get("pc_period_inside_spikes", {}).get("p95_ms"),
            "p99_inside_spikes_ms": r.get("pc_period_inside_spikes", {}).get("p99_ms"),
            "p95_outside_spikes_ms": r.get("pc_period_outside_spikes", {}).get("p95_ms"),
            "p99_outside_spikes_ms": r.get("pc_period_outside_spikes", {}).get("p99_ms"),
            "p99_spike_onsets_ms": r.get("pc_period_spike_onsets", {}).get("p99_ms"),
            "p999_spike_onsets_ms": r.get("pc_period_spike_onsets", {}).get("p999_ms"),
            "pc_allocated_mean": r.get("pc_allocated_mean", 0.0),
            "cost_per_m_requests_pc_period_usd": round(r["cost_per_request_pc_period_usd"] * 1e6, 4),
            "cost_per_m_requests_whole_run_usd": round(r["cost_per_request_usd"] * 1e6, 4),
        })
    df = pd.DataFrame(rows)
    base = df[df.condition == "c1"].set_index("pattern")
    for col in ("cost_per_m_requests_pc_period_usd", "cost_per_m_requests_whole_run_usd", "felt_cold_starts"):
        df[f"{col}_vs_c1_pct"] = [round((v / base.loc[p, col] - 1) * 100, 1) if base.loc[p, col] else None
                                  for p, v in zip(df.pattern, df[col])]
    return df


def bars(ax, df, pattern, col, fmt="{:.0f}", ylabel=None, title=None, ymax=None):
    """ymax: shared top for panels on one y scale (sharey); otherwise fitted to this panel."""
    d = df[df.pattern == pattern].set_index("condition")
    conds = [c for c in COND if c in d.index]
    x = np.arange(len(conds))
    vals = [d.loc[c, col] for c in conds]
    ax.bar(x, vals, width=0.68, color=[COLOR[c] for c in conds], hatch=[HATCH[c] for c in conds],
           edgecolor="white", linewidth=1.5, zorder=2)
    top = ymax or (max(vals) if max(vals) > 0 else 1)
    for xi, v in zip(x, vals):
        ax.text(xi, v + top * 0.02, fmt.format(v), ha="center", va="bottom", fontsize=9.5, color=INK)
    ax.set_xticks(x, [c.upper() for c in conds])
    ax.set_ylim(0, top * 1.18)
    if col.startswith("felt"):
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.set_title(title or PATTERN_NAME[pattern], color=INK)
    if ylabel:
        ax.set_ylabel(ylabel)
    return x, conds


def legend(fig, conds=COND, y=-0.02):
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=COLOR[c], hatch=HATCH[c], edgecolor="white") for c in conds]
    fig.legend(handles, [COND_NAME[c] for c in conds], loc="upper center", ncol=len(conds),
               bbox_to_anchor=(0.5, y), frameon=False)


def save(fig, out, name):
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}", dpi=300)
    plt.close(fig)


def fig_felt(df, out):
    pats = ["steady", "spiky", "spiky_seed9", "seasonal"]
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.4), gridspec_kw={"width_ratios": [3, 3, 2, 3]})
    for ax, p in zip(axes, pats):
        bars(ax, df, p, "felt_cold_starts", ylabel="Felt cold starts (count)" if p == "steady" else None)
    # Spiky seed 7: the same PC period without the minute-65 handover spike (Analysis 2026-11-28-1)
    d = df[df.pattern == "spiky"].set_index("condition")
    for xi, c in enumerate(COND):
        v = d.loc[c, "felt_cold_starts_after_handover"]
        axes[1].hlines(v, xi - 0.34, xi + 0.34, colors=INK, linewidth=1.6, linestyles=(0, (3, 1.5)), zorder=3)
    axes[1].text(2.42, d.loc["c3", "felt_cold_starts_after_handover"], "excl.\nhandover\nspike",
                 fontsize=7.5, color=INK2, va="center", ha="left")
    legend(fig, y=0.0)
    fig.suptitle("Felt cold starts (responses > 1 s) while the controller is in charge, run minutes 65–155",
                 fontsize=11, color=INK, y=1.02)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, out, "fig1_felt_cold_starts")


def fig_latency(df, out):
    pats = ["steady", "spiky", "seasonal"]
    fig, axes = plt.subplots(2, 3, figsize=(9.5, 5.6), sharey="row")
    d = df[df.pattern.isin(pats)]
    for j, p in enumerate(pats):
        bars(axes[0, j], df, p, "p95_ms", "{:.1f}", "P95 latency (ms)" if j == 0 else None, ymax=d.p95_ms.max())
        bars(axes[1, j], df, p, "p99_ms", "{:.1f}", "P99 latency (ms)" if j == 0 else None, title=" ",
             ymax=d.p99_ms.max())
    legend(fig, y=0.0)
    fig.suptitle("Client-side tail latency, run minutes 65–155", fontsize=11, color=INK, y=1.01)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, out, "fig2_tail_latency")


def fig_spiky_split(df, out):
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.3), sharey=True)
    for ax, (col, title) in zip(axes, [("p95_inside_spikes_ms", "P95 inside spikes"),
                                       ("p95_outside_spikes_ms", "P95 outside spikes"),
                                       ("p99_inside_spikes_ms", "P99 inside spikes"),
                                       ("p99_outside_spikes_ms", "P99 outside spikes")]):
        bars(ax, df, "spiky", col, "{:.1f}", "Latency (ms)" if ax is axes[0] else None, title=title,
             ymax=df[df.pattern == "spiky"].p99_inside_spikes_ms.max())
    legend(fig, y=0.0)
    fig.suptitle("Spiky traffic (seed 7): tail latency inside and outside spikes, run minutes 65–155",
                 fontsize=11, color=INK, y=1.02)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, out, "fig3_spiky_latency_split")


def fig_cost(df, out):
    pats = ["steady", "spiky", "seasonal"]
    fig, axes = plt.subplots(1, 3, figsize=(9.5, 3.4), sharey=True)
    col = "cost_per_m_requests_pc_period_usd"
    for j, (ax, p) in enumerate(zip(axes, pats)):
        x, conds = bars(ax, df, p, col, "${:.3f}", "Cost per million requests (USD)" if j == 0 else None,
                        ymax=df[df.pattern.isin(pats)][col].max())
        d = df[df.pattern == p].set_index("condition")
        for xi, c in zip(x, conds):
            if c != "c1":
                ax.text(xi, d.loc[c, col] * 0.5, f"{d.loc[c, col + '_vs_c1_pct']:+.0f}%", ha="center",
                        va="center", fontsize=9, color=INK,
                        bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.9))
    legend(fig, y=0.0)
    fig.suptitle("Cost per million requests while the controller is in charge (run minutes 65–155); "
                 "% = change vs C1", fontsize=11, color=INK, y=1.03)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, out, "fig4_cost")


def fig_tradeoff(df, out):
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    base = df[df.condition == "c1"].set_index("pattern")
    marker = {"steady": "o", "spiky": "s", "spiky_seed9": "D", "seasonal": "^"}
    offsets = {("steady", "c2"): (8, -12), ("steady", "c3"): (8, 6), ("seasonal", "c2"): (8, -12),
               ("seasonal", "c3"): (8, 6), ("spiky", "c2"): (8, -4), ("spiky", "c3"): (-10, 0),
               ("spiky_seed9", "c3"): (-10, 0)}
    for _, r in df[df.condition != "c1"].iterrows():
        b = base.loc[r.pattern]
        x = r.cost_per_m_requests_pc_period_usd - b.cost_per_m_requests_pc_period_usd
        y = b.felt_cold_starts - r.felt_cold_starts
        ax.scatter(x, y, s=70, marker=marker[r.pattern], color=COLOR[r.condition], edgecolor="white",
                   linewidth=1.5, zorder=3)
        if not r.pattern.startswith("spiky"):
            continue  # steady / seasonal cluster near 0: one note below instead of four labels
        dx, dy = offsets.get((r.pattern, r.condition), (8, 0))
        ax.annotate(f"{r.condition.upper()} {PATTERN_NAME[r.pattern].lower()}\n"
                    f"{int(b.felt_cold_starts)} → {int(r.felt_cold_starts)} felt",
                    (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=8.5, color=INK,
                    ha="right" if dx < 0 else "left", va="center")
    near = df[(df.condition != "c1") & ~df.pattern.str.startswith("spiky")]
    note = "Steady and seasonal (cluster near 0):\n" + "\n".join(
        f"{r.condition.upper()} {r.pattern}: {int(base.loc[r.pattern].felt_cold_starts)} → {int(r.felt_cold_starts)} felt"
        for _, r in near.sort_values(["pattern", "condition"]).iterrows())
    cx = (near.cost_per_m_requests_pc_period_usd.values
          - base.loc[near.pattern].cost_per_m_requests_pc_period_usd.values).mean()
    ax.annotate(note, (cx, 0), xytext=(0.075, 45), textcoords="data", fontsize=8.5, color=INK, va="bottom",
                arrowprops=dict(arrowstyle="-", color=INK2, linewidth=0.8))
    ax.axhline(0, color=INK2, linewidth=0.8, zorder=1)
    ax.grid(color=GRID, linewidth=0.8, zorder=0)
    ax.set_xlabel("Extra cost vs C1 (USD per million requests, run minutes 65–155)")
    ax.set_ylabel("Felt cold starts avoided vs C1 (count)")
    ax.set_xlim(left=0)
    handles = [plt.Line2D([], [], marker="o", linestyle="", color=COLOR[c], markersize=8) for c in ("c2", "c3")]
    handles += [plt.Line2D([], [], marker=marker[p], linestyle="", color=INK2, markersize=7) for p in marker]
    ax.legend(handles, [COND_NAME["c2"], COND_NAME["c3"]] + [PATTERN_NAME[p] for p in marker],
              loc="upper left", frameon=False, ncol=2)
    ax.set_title("Cold starts avoided against extra cost, per traffic pattern", color=INK)
    save(fig, out, "fig5_tradeoff")


def fig_per_spike(res, cfg, out):
    p0, p1 = cfg["evaluation"]["pc_period_minutes"]
    spikes = {c: [s for s in res[("spiky", c)]["spikes"] if p0 - 0.1 <= s["start_min"] < p1] for c in COND}
    starts = [s["start_min"] for s in spikes["c1"]]
    fig, ax = plt.subplots(figsize=(9.5, 3.6))
    x = np.arange(len(starts))
    w = 0.26
    for i, c in enumerate(COND):
        vals = [s["felt"] for s in spikes[c]]
        ax.bar(x + (i - 1) * w, vals, width=w, color=COLOR[c], hatch=HATCH[c], edgecolor="white",
               linewidth=1.2, zorder=2, label=COND_NAME[c])
        for xi, v in zip(x + (i - 1) * w, vals):
            ax.text(xi, v + 1.5, str(v), ha="center", va="bottom", fontsize=7.5, color=INK)
    gaps = [s["gap_min"] for s in spikes["c1"]]
    ax.set_xticks(x, [f"{s:.1f}\n" + ("(overlaps\nprevious)" if g < 0 else f"(gap {g:.1f})")
                      for s, g in zip(starts, gaps)])
    ax.set_ylim(0, max(s["felt"] for c in COND for s in spikes[c]) * 1.15)
    ax.set_xlabel("Spike onset, run minute (minutes since the previous spike ended)")
    ax.set_ylabel("Felt cold starts in the spike (count)")
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=3)
    ax.set_title("Spiky traffic (seed 7): felt cold starts per spike while the controller is in charge",
                 color=INK)
    save(fig, out, "fig6_per_spike")


def main():
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    out = REPO_ROOT / cfg["results_figures"]["out_dir"]
    out.mkdir(parents=True, exist_ok=True)
    res = load(cfg)
    df = table(res)
    df.to_csv(out / "results_3x3.csv", index=False)
    fig_felt(df, out)
    fig_latency(df, out)
    fig_spiky_split(df, out)
    fig_cost(df, out)
    fig_tradeoff(df, out)
    fig_per_spike(res, cfg, out)
    print(df[["pattern", "condition", "felt_cold_starts", "felt_cold_starts_after_handover", "p95_ms", "p99_ms",
              "cost_per_m_requests_pc_period_usd", "cost_per_m_requests_pc_period_usd_vs_c1_pct"]].to_string(index=False))
    print(f"Figures written to {out}")


if __name__ == "__main__":
    main()
