"""
Timeline of one live scaling decision (thesis Section 3.5).

Shows, for a decision made at minute T, which minutes Prophet trains on, which minutes CloudWatch
has not published yet, how long Provisioned Concurrency takes to become READY, which minutes the
decision is responsible for, and which forecast steps (minutes ahead of the newest training
minute) the decision therefore reads. Every number comes from configs/experiment_config.yaml and
follows src/controller/live_controller.plan():

    newest training minute  = T - cloudwatch_delay - 1          (plan(): ds < now - cloudwatch_delay)
    training window         = the training_window_minutes up to and including it
    first covered minute    = T + pc_ready
    covered minutes         = step_minutes + 1 from there; wait_for_ready adds pc_ready more for raises
    steps ahead             = covered minute - newest training minute

Each minute is drawn as a 1-minute block [m, m + 1). The axis is broken so the 60-minute window
does not squeeze the few minutes around T.

Usage (from the repo root):
    python -m src.evaluation.plot_decision_timeline
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import yaml

from src.evaluation.rolling_forecast import ACTUAL_COLOR, CONFIG_PATH, FORECAST_COLOR, INK_SECONDARY
from src.forecasting.lstm_fewshot import REPO_ROOT

OUT_PATH = REPO_ROOT / "results" / "figures" / "fig_decision_timeline"
DELAY_COLOR = "#a3a29c"
COVER_COLOR = "#2b2a27"
EXTRA_COLOR = "#8f8e88"
STEP_FILL = "#dbe8f8"
BAR_H = 0.55
LEFT_SHOWN = 6     # minutes of the window's start shown left of the break
RIGHT_BEFORE = 12  # minutes before T shown right of the break


def timeline(cfg: dict) -> dict:
    ctl, fc = cfg["controller"], cfg["forecasting"]
    window, step = fc["rolling"]["training_window_minutes"], fc["rolling"]["step_minutes"]
    newest = -ctl["cloudwatch_delay_minutes"] - 1
    first = ctl["pc_ready_minutes"]
    up_extra = ctl["pc_ready_minutes"] if ctl["scale_up_policy"] == "wait_for_ready" else 0
    covered = list(range(first, first + step + 1))
    extra = list(range(covered[-1] + 1, covered[-1] + 1 + up_extra))
    return {"window": window, "train": (newest - window + 1, newest), "newest": newest,
            "delay": ctl["cloudwatch_delay_minutes"], "pc_ready": ctl["pc_ready_minutes"],
            "covered": covered, "extra": extra, "lead": fc["lead_time_minutes"],
            "steps": (covered[0] - newest, (extra or covered)[-1] - newest)}


def label(m: int) -> str:
    return "T" if m == 0 else f"T{'+' if m > 0 else '−'}{abs(m)}"


def draw(ax, t: dict):
    lanes = {"train": 4, "delay": 3, "pc": 2, "cover": 1, "steps": 0}
    lo, hi = t["train"]

    # Lane 4: training window
    ax.add_patch(Rectangle((lo, lanes["train"] - BAR_H / 2), hi + 1 - lo, BAR_H, color=ACTUAL_COLOR))
    # Lane 3: minutes not yet published by CloudWatch
    ax.add_patch(Rectangle((hi + 1, lanes["delay"] - BAR_H / 2), t["delay"], BAR_H, facecolor="white",
                           edgecolor=DELAY_COLOR, hatch="///", linewidth=1.2))
    # Lane 2: PC allocation after the decision at T
    ax.add_patch(Rectangle((0, lanes["pc"] - BAR_H / 2), t["pc_ready"], BAR_H, color=FORECAST_COLOR))
    # Lane 1: minutes the decision is in charge of; a raise also covers the next pc_ready minutes
    for m in t["covered"]:
        ax.add_patch(Rectangle((m, lanes["cover"] - BAR_H / 2), 1, BAR_H, facecolor=COVER_COLOR,
                               edgecolor="white", linewidth=1.5))
    for m in t["extra"]:
        ax.add_patch(Rectangle((m, lanes["cover"] - BAR_H / 2), 1, BAR_H, facecolor=EXTRA_COLOR,
                               edgecolor="white", linewidth=1.5))
    # Lane 0: forecast steps 1..lead_time after the newest training minute; the decision's are filled
    s_lo, s_hi = t["steps"]
    for h in range(1, t["lead"] + 1):
        m = hi + h
        used = s_lo <= h <= s_hi
        ax.add_patch(Rectangle((m, lanes["steps"] - BAR_H / 2), 1, BAR_H, facecolor=STEP_FILL if used else "white",
                               edgecolor=ACTUAL_COLOR if used else DELAY_COLOR, linewidth=1.2))
        ax.text(m + 0.5, lanes["steps"], str(h), ha="center", va="center", fontsize=8,
                color=ACTUAL_COLOR if used else INK_SECONDARY, fontweight="bold" if used else "normal")

    ax.axvline(0, color=COVER_COLOR, linewidth=1.2, linestyle="--", zorder=0)
    ax.set_ylim(-0.7, 4.9)
    ax.set_yticks(list(lanes.values()))
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK_SECONDARY)
    ax.tick_params(colors=INK_SECONDARY, labelsize=9, left=False)
    return lanes


def main():
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    t = timeline(cfg)
    lo, hi = t["train"]
    right_end = (t["extra"] or t["covered"])[-1] + 1
    right_end = max(right_end, hi + t["lead"] + 1) + 1
    text_room = 22  # minutes of empty axis right of the bars, for the annotations

    fig, (axl, axr) = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True,
                                   gridspec_kw={"width_ratios": [LEFT_SHOWN + 1, right_end + text_room + RIGHT_BEFORE],
                                                "wspace": 0.03})
    fig.subplots_adjust(left=0.15, right=0.99, top=0.95, bottom=0.14)
    for ax in (axl, axr):
        lanes = draw(ax, t)
        ax.set_facecolor("none")  # the training label crosses the break into the right panel
    axl.set_xlim(lo - 1, lo + LEFT_SHOWN)
    axr.set_xlim(-RIGHT_BEFORE, right_end + text_room)
    # Ticks name minutes, so they sit at the centre of each minute's block
    left_ticks = [lo, lo + LEFT_SHOWN // 2]
    axl.set_xticks([m + 0.5 for m in left_ticks])
    axl.set_xticklabels([label(m) for m in left_ticks])
    ticks = sorted({hi - 4, hi, t["covered"][0], (t["extra"] or t["covered"])[-1]})
    axr.set_xticks([m + 0.5 for m in ticks])
    axr.set_xticklabels([label(m) for m in ticks])
    names = {"train": "Prophet trains on", "delay": "Not yet in\nCloudWatch", "pc": "PC becoming\nREADY",
             "cover": "Minutes this\ndecision covers", "steps": "Forecast step\n(min after newest data)"}
    axl.set_yticklabels([names[k] for k in lanes], fontsize=9, color=INK_SECONDARY)
    axr.spines["left"].set_visible(False)
    axr.tick_params(labelleft=False)

    # Axis break marks
    d = 0.012
    for ax, x in ((axl, 1), (axr, 0)):
        ax.plot([x - d, x + d], [-d * 3, d * 3], transform=ax.transAxes, color=INK_SECONDARY, clip_on=False,
                linewidth=1)

    # Annotations (right panel, where the detail is)
    axl.text(lo, lanes["train"] + 0.42,
             f"Training window: {t['window']} min, {label(lo)} … {label(hi)}",
             fontsize=9, color=ACTUAL_COLOR, va="bottom", clip_on=False)
    axr.text(hi + 1 + t["delay"] + 0.3, lanes["delay"],
             f"{t['delay']}-min CloudWatch delay: these minutes are incomplete, so never used",
             fontsize=9, color=INK_SECONDARY, va="center")
    axr.text(t["pc_ready"] + 0.3, lanes["pc"],
             f"{t['pc_ready']} min until the new PC is READY (measured 84 s, rounded up)",
             fontsize=9, color=FORECAST_COLOR, va="center")
    cov, ext = t["covered"], t["extra"]
    note = f"{label(cov[0])}–{label(cov[-1])}: until the next decision takes over"
    if ext:
        note += f"\n{label(ext[0])}–{label(ext[-1])} (grey): a raise blocks raises until READY, so covers these too"
    axr.text((ext or cov)[-1] + 1.3, lanes["cover"], note, fontsize=9, color=COVER_COLOR, va="center")
    s_lo, s_hi = t["steps"]
    axr.text(hi + t["lead"] + 1.3, lanes["steps"],
             f"Decision reads steps {s_lo}–{s_hi} of the {t['lead']}-step forecast",
             fontsize=9, color=ACTUAL_COLOR, va="center")
    axr.text(0, 4.85, " decision made at T (start of minute T)", fontsize=9, color=COVER_COLOR, va="top", ha="left")
    axr.set_xlabel("Minute (relative to the decision at T); each block is one minute", color=INK_SECONDARY, fontsize=9)

    for ext_ in ("png", "pdf"):
        fig.savefig(OUT_PATH.with_suffix(f".{ext_}"), dpi=200)
    plt.close(fig)
    print(f"steps used {s_lo}-{s_hi}, training {label(lo)}..{label(hi)}; saved {OUT_PATH}.png/.pdf")


if __name__ == "__main__":
    main()
