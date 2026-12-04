"""Evidence for the requests -> PC equation (slide after the controller loop): the 188 measured
minutes it was fitted on (Run 2026-10-29-1), the fitted line and the line with the safety margin.
Refits from the data and stops if the result differs from the calibration the controller uses.
Run from the repo root: python docs/presentations/pp2/chart_equation.py"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
ROOT = D.parents[2]
sys.path.insert(0, str(ROOT))
from src.controller.capacity_model import CapacityModel  # noqa: E402

P = ROOT / "data" / "processed"
used = CapacityModel.load(ROOT / "results" / "capacity_calibration" / "ec2_pooled_run1_run2.json")
df = pd.concat([pd.read_csv(P / f"seasonal_c2dry_ec2_run{i}.csv") for i in (1, 2)])
refit = CapacityModel.fit(df, quantile=0.95, buffer_percent=0, headroom_mode="multiplicative")
for f in ("intercept", "slope_per_rps", "headroom_factor"):
    assert np.isclose(getattr(refit, f), getattr(used, f), rtol=1e-6), f"refit differs from the controller's {f}"
new = pd.read_csv(P / "seasonal_c2dry_ec2_run3.csv")
enough = int((new.y.map(used.target) >= new.concurrency).sum())
within = float((df.concurrency <= used.provisioned(df.y / 60)).mean())

NAVY, AMBER, RED, MUTED, GRID = "#1F3A5F", "#F2A900", "#D64545", "#52606D", "#E3E7EC"
plt.rcParams.update({"font.family": ["Arial", "Helvetica"], "font.size": 15, "axes.edgecolor": "#C9D2DC",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})
fig, ax = plt.subplots(figsize=(7.2, 4.9))
x = np.linspace(80, 400, 50)
ax.scatter(df.y / 60, df.concurrency, s=34, color="#8FC9E0", edgecolor=NAVY, linewidth=0.6, label="One measured minute")
ax.plot(x, used.intercept + used.slope_per_rps * x, color=NAVY, lw=2.5, label="Best-fit line: 0.17 + 0.053 × req/s")
ax.plot(x, used.provisioned(x), color=AMBER, lw=3, ls="--", label="With safety margin: × 1.26")
ax.set_xlabel("Requests per second")
ax.set_ylabel("Environments used (peak in the minute)")
ax.set_ylim(0, max(df.concurrency.max(), used.provisioned(400)) * 1.3)
ax.spines[["top", "right"]].set_visible(False)
ax.yaxis.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=13, loc="upper left")
fig.tight_layout()
fig.savefig(D / "chart_equation.png", dpi=250, facecolor="white")
print(f"fit matches the controller; {len(df)} minutes, {within:.1%} under the margin line; new run: {enough}/{len(new)} covered")
