"""Deck charts as PNG (Keynote does not render pptxgenjs native charts). Sizes match the slide boxes."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = Path(sys.argv[1])
NAVY, AMBER, ICE, RED, MUTED, INK, GRID = "#1F3A5F", "#F2A900", "#8FC9E0", "#D64545", "#52606D", "#1F2933", "#E3E7EC"
plt.rcParams.update({"font.family": ["Calibri", "Arial", "Helvetica"], "font.size": 15, "axes.edgecolor": "#C9D2DC",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.titlecolor": NAVY,
                     "axes.titleweight": "bold", "axes.titlesize": 16, "axes.titlelocation": "left"})


def frame(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(D / name, dpi=250, facecolor="white")
    plt.close(fig)


def bars(name, size, labels, values, colors, title, ylabel, ymax):
    fig, ax = plt.subplots(figsize=size)
    b = ax.bar(labels, values, color=colors, width=0.6)
    ax.bar_label(b, padding=4, fontsize=17, color=INK, fontweight="bold")
    ax.set_ylim(0, ymax)
    ax.set_title(title, pad=12)
    ax.set_ylabel(ylabel)
    ax.tick_params(axis="x", labelsize=16, colors=INK)
    frame(ax)
    save(fig, name)


# Traffic patterns (C1 runs, CloudWatch per minute)
tr = json.loads((D / "traffic.json").read_text())
fig, ax = plt.subplots(figsize=(7.7, 4.9))
ax.axvspan(0, 63, color="#F2F4F7", lw=0)
ax.text(3, 1390, "warm-up: no PC", ha="left", color=MUTED, fontsize=13)
for n, c in (("Spiky", RED), ("Seasonal", AMBER), ("Steady", NAVY)):
    ax.plot(tr[n]["m"], tr[n]["rps"], color=c, lw=2, label=n)
ax.set_xlim(0, 155)
ax.set_ylim(0, 1500)
ax.set_xlabel("Run minute")
ax.set_ylabel("Requests / s")
ax.legend(loc="upper right", frameon=False, ncol=3, fontsize=14)
frame(ax)
save(fig, "chart_traffic.png")

bars("chart_cold.png", (6.6, 4.9), ["C1 Reactive", "C2 Vanilla", "C3 Enhanced"], [386, 406, 206], [NAVY, ICE, AMBER],
     "Spiky, seed 7 · minutes 65–155", "Felt cold starts (count)", 460)
bars("chart_ablation.png", (7.6, 4.9), ["C1 Reactive", "Layer 2 only", "Layers 2 + 3", "C3: Layers 1–4"], [310, 144, 142, 129],
     [NAVY, AMBER, AMBER, AMBER], "Spiky, seed 7 · minutes 67–155 (handover spike excluded)", "Felt cold starts (count)", 350)

# P95 inside vs outside spikes
fig, ax = plt.subplots(figsize=(7.2, 4.9))
x = range(3)
lab = ["C1 Reactive", "C2 Vanilla", "C3 Enhanced"]
for off, vals, c, n in ((-0.19, [60.5, 102.5, 97.8], RED, "Inside spikes"), (0.19, [46.0, 46.4, 45.4], NAVY, "Outside spikes")):
    b = ax.bar([i + off for i in x], vals, width=0.36, color=c, label=n)
    ax.bar_label(b, labels=[f"{v:.0f}" for v in vals], padding=4, fontsize=16, color=INK, fontweight="bold")
ax.set_xticks(list(x), lab, fontsize=16, color=INK)
ax.set_ylim(0, 125)
ax.set_ylabel("P95 latency (ms)")
ax.set_title("P95 latency, spiky seed 7 · minutes 65–155", pad=12)
ax.legend(frameon=False, loc="upper left", fontsize=14)
frame(ax)
save(fig, "chart_latency.png")
print("charts ok")

# P99.9 in the first 30 s of each spike (secondary analysis, Analysis 2026-12-03-2)
fig, ax = plt.subplots(figsize=(7.2, 4.9))
for off, vals, c, n in ((-0.19, [3153.5, 613.9], NAVY, "C1 Reactive"), (0.19, [722.3, 566.1], AMBER, "C3 Enhanced")):
    b = ax.bar([i + off for i in range(2)], vals, width=0.36, color=c, label=n)
    ax.bar_label(b, labels=[f"{v:,.0f}" for v in vals], padding=4, fontsize=16, color=INK, fontweight="bold")
ax.set_xticks([0, 1], ["Spiky, seed 7", "Spiky, seed 9"], fontsize=16, color=INK)
ax.set_ylim(0, 3600)
ax.set_ylabel("P99.9 latency (ms)")
ax.set_title("P99.9 in the first 30 s of each spike · minutes 65–155", pad=12)
ax.legend(frameon=False, loc="upper right", fontsize=14)
frame(ax)
save(fig, "chart_onset.png")
