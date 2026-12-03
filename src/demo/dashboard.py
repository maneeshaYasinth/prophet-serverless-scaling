"""
Demo dashboard: what the proactive controller saw, forecast, decided, and what it changed.

    streamlit run src/demo/dashboard.py          (from the repo root, venv active)

Replay tab (offline, no AWS): steps through a finished live run minute by minute:
traffic vs forecast, configured / allocated PC vs demand, decisions and Layer 3
overrides, felt cold starts against a comparison run (e.g. C1, same traffic), and a
plain-language account of the decision at the cursor.

Live tab (read-only AWS: get_provisioned_concurrency_config + CloudWatch): the PC
config as it changes (IN_PROGRESS -> READY) and the last hour of Lambda metrics.
It never creates, changes or deletes anything.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, for `src.` imports

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.demo import data, envview, figures  # noqa: E402

st.set_page_config(page_title="Proactive Lambda Scaling", page_icon="⚡", layout="wide")
cfg = data.load_config()
# Charts follow the active theme (.streamlit/config.toml, --theme.base dark, or Settings menu)
DARK = st.context.theme.type == "dark"


@st.cache_data(show_spinner="Loading run (first time per run ~20 s: summarising the client log) ...")
def get_run(run: str):
    return data.load_run(run, cfg)


st.title("Prophet-based proactive scaling for AWS Lambda")
tab_replay, tab_live = st.tabs(["▶ Replay a run", "● Live"])

# --- Replay ------------------------------------------------------------------------
with tab_replay:
    runs = data.available_runs()
    metas = {r: data.read_meta(r) for r in runs}
    # Replayable: runs listed in demo.cloudwatch_exports that have a decision log (C2 / C3)
    controlled = [r for r in runs if r in cfg["demo"]["cloudwatch_exports"] and (data.LOG_DIR / f"{r}.csv").exists()]
    default = cfg["demo"]["default_run"]

    c1, c2 = st.columns([3, 2])
    run_id = c1.selectbox("Run", controlled, index=controlled.index(default) if default in controlled else 0,
                          format_func=lambda r: data.label(r, metas[r]))
    m = metas[run_id]
    same = [r for r in runs if r != run_id and metas[r]["pattern"] == m["pattern"] and metas[r]["seed"] == m["seed"]]
    c1_first = sorted(same, key=lambda r: metas[r]["condition"] != "c1")
    compare_id = c2.selectbox("Compare felt cold starts with (same traffic)", [None] + c1_first,
                              index=1 if c1_first else 0,
                              format_func=lambda r: "none" if r is None else data.label(r, metas[r]))

    run = get_run(run_id)
    compare = get_run(compare_id) if compare_id else None
    n = int(m["minutes"])

    # Cursor + autoplay. The slider's state is advanced before the slider is drawn
    if st.session_state.get("run_id") != run_id:
        st.session_state.update(run_id=run_id, cursor=n - 1, playing=False)
    if st.session_state.playing:
        st.session_state.cursor = min(st.session_state.cursor + 1, n - 1)
        if st.session_state.cursor >= n - 1:
            st.session_state.playing = False

    b1, b2, b3, b4 = st.columns([1, 1, 1, 5])
    if b1.button("⏮ Start of decisions"):
        st.session_state.update(cursor=cfg["evaluation"]["pc_period_minutes"][0] - 2, playing=False)
    if b2.button("⏸ Pause" if st.session_state.playing else "▶ Play"):
        st.session_state.playing = not st.session_state.playing
        if st.session_state.playing and st.session_state.cursor >= n - 1:
            st.session_state.cursor = 0
    reveal = b3.toggle("Reveal up to cursor", value=True,
                       help="Off: show the whole run, cursor only marks a minute")
    spikes_txt = ", ".join(f"{s:.1f}" for s, _ in run.spikes if s >= cfg["evaluation"]["pc_period_minutes"][0])
    b4.caption(f"Spike onsets in the PC period (min): {spikes_txt}" if spikes_txt else
               f"Pattern: {m['pattern']} (no spikes)")
    cursor = st.slider("Run minute", 0, n - 1, key="cursor")

    # KPIs up to the cursor, PC period only (where the strategies differ)
    p0 = cfg["evaluation"]["pc_period_minutes"][0]
    upto = lambda mins: mins[(mins.m >= p0) & (mins.m <= cursor)]  # noqa: E731
    felt = int(upto(run.minutes).felt.sum())
    k = st.columns(5)
    k[0].metric("Felt cold starts, PC period so far", f"{felt:,}",
                None if compare is None else f"{felt - int(upto(compare.minutes).felt.sum()):+,} vs "
                                             f"{compare.meta['condition'].upper()}",
                delta_color="inverse")
    row = None
    if run.log is not None:
        at = run.log[run.log.m.round() <= cursor]
        row = at.iloc[-1] if len(at) else None
        pc = run.log[(run.log.m >= p0) & (run.log.m <= cursor)]
        k[1].metric("PC environment-minutes so far", f"{int(pc.pc_allocated.fillna(0).sum()):,}")
    if row is not None:
        k[2].metric("Configured PC", int(row.configured), f"{int(row.configured - row.prev_configured):+d}"
                    if row.configured != row.prev_configured else None)
        k[3].metric("PC status", str(row.pc_status), f"{int(row.pc_allocated)} allocated", delta_color="off")
        k[4].metric("Decision", str(row.action).upper() if pd.notna(row.action) else "—")

    # Environments view: the minute at the cursor as boxes (execution environments) with
    # requests flying into them; side by side with the comparison run when one is chosen
    if st.toggle("Show execution environments", value=True,
                 help="Each box is one Lambda execution environment at this minute; dots are requests"):
        views = [(run, "This run: " + data.label(run_id, m).split(" · ")[1])]
        if compare is not None:
            views.append((compare, "Same traffic: " + data.label(compare_id, compare.meta).split(" · ")[1]))
        states = [data.environment_state(r, cursor) for r, _ in views]
        h = max(envview.height(s, 560 if len(views) > 1 else 1200) for s in states)
        for col, (r, title), s in zip(st.columns(len(views)), views, states):
            with col:
                st.iframe(envview.html(s, title, DARK), height=h)

    st.plotly_chart(figures.replay_figure(run, cursor, compare, reveal, cfg, DARK), width="stretch",
                    key="replay_fig")

    with st.container(border=True):
        st.subheader("Why the controller did this")
        if row is None:
            st.write("No decision yet at this minute.")
        else:
            for line in data.explain(row, run, cfg):
                st.markdown(line)

    with st.expander("Decision log around the cursor"):
        if run.log is not None:
            cols = ["now", "status", "yhat_max", "yhat_upper_max", "z_score", "override_target", "target",
                    "target_up", "pc_status", "pc_allocated", "action", "configured"]
            near = run.log[(run.log.m >= cursor - 5) & (run.log.m <= cursor + 1)]
            st.dataframe(near[[c for c in cols if c in near]], hide_index=True, width="stretch")

    if st.session_state.playing:
        time.sleep(cfg["demo"]["play_step_seconds"])
        st.rerun()

# --- Live --------------------------------------------------------------------------
with tab_live:
    aws = cfg["aws"]
    st.caption(f"Read-only view of `{aws['function_name']}:{aws['alias']}` in {aws['region']}. "
               "The controller runs elsewhere (EC2); this page only reads AWS.")
    on = st.toggle("Connect to AWS", value=False,
                   help="Off by default so the replay tab never makes AWS calls")
    if on:
        @st.fragment(run_every=cfg["demo"]["live_pc_poll_seconds"])
        def pc_panel():
            try:
                s = data.live_pc_status(cfg)
            except Exception as e:  # credentials, network
                st.error(f"Could not read the PC config: {e}")
                return
            badge = {"READY": "🟢", "IN_PROGRESS": "🟡", "FAILED": "🔴", "none": "⚪"}.get(s["status"], "")
            c = st.columns(4)
            c[0].metric("PC status", f"{badge} {s['status']}")
            c[1].metric("Requested", s["requested"])
            c[2].metric("Allocated", s["allocated"])
            c[3].metric("Available", s["available"])
            if s["status"] == "IN_PROGRESS" and s["requested"]:
                st.progress(min(s["allocated"] / s["requested"], 1.0),
                            text=f"Creating environments: {s['allocated']} / {s['requested']} "
                                 "(measured scale-up ~84 s)")
            st.caption(f"Polled {pd.Timestamp.now(tz='UTC'):%H:%M:%S} UTC"
                       + (f" · last change {s['updated']}" if s.get("updated") else ""))

        @st.fragment(run_every=cfg["demo"]["live_cloudwatch_poll_seconds"])
        def cw_panel():
            try:
                cw = data.live_cloudwatch(cfg)
            except SystemExit:
                st.info("No CloudWatch datapoints in the window yet (no traffic, or the run just started).")
                return
            except Exception as e:
                st.error(f"Could not read CloudWatch: {e}")
                return
            st.plotly_chart(figures.live_figure(cw, DARK), width="stretch")

        pc_panel()
        cw_panel()
