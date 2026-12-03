"""'Why Prophet' chart for the deck: forecast error 6-9 min ahead (the steps a scaling decision
uses), Prophet vs auto-ARIMA, per traffic pattern (Analysis 2026-12-03-4).
Run from the repo root: python docs/presentations/pp2/chart_forecasters.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

D = Path(__file__).parent
R = D.parents[2] / "results" / "rolling_forecast"
NAVY, AMBER, MUTED, GRID = "#1F3A5F", "#F2A900", "#52606D", "#E3E7EC"
plt.rcParams.update({"font.family": ["Calibri", "Arial", "Helvetica"], "font.size": 15, "axes.edgecolor": "#C9D2DC",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})
runs = [("Steady", "steady_c1_seed7_ec2_run1_comparison_arima"), ("Spiky", "spiky_c1_ec2_run2_comparison_arima"),
        ("Seasonal", "seasonal_c3v3_seed7_apply_ec2_run1_comparison_snaive_arima")]
rows = []
for label, stem in runs:
    t = pd.read_csv(R / f"{stem}.csv", index_col="model")
    # error as % of traffic (MAPE), so patterns of different size share one axis
    rows.append((label, t.loc["prophet", "mape_pct_h6_9"], t.loc["arima", "mape_pct_h6_9"]))
df = pd.DataFrame(rows, columns=["pattern", "prophet", "arima"])

fig, ax = plt.subplots(figsize=(7.4, 4.9))
x, w = range(len(df)), 0.36
b1 = ax.bar([i - w / 2 for i in x], df.prophet, w, color=AMBER, label="Prophet (used in this work)")
b2 = ax.bar([i + w / 2 for i in x], df.arima, w, color=NAVY, label="ARIMA (simpler statistical model)")
for bars in (b1, b2):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, f"{b.get_height():.0f}%", ha="center",
                va="bottom", fontsize=14, color="#1F2933")
ax.set_xticks(list(x), df.pattern, fontsize=16)
ax.set_ylabel("Forecast error, 6–9 min ahead (% of traffic)")
ax.set_ylim(0, df[["prophet", "arima"]].max().max() * 1.18)
ax.spines[["top", "right"]].set_visible(False)
ax.yaxis.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=14, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=1)
fig.tight_layout()
fig.savefig(D / "chart_forecasters.png", dpi=250, facecolor="white")
print(df.round(1).to_string(index=False))
