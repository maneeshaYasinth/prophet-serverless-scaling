"""
Plotly figures for the demo dashboard. Pure: build a figure from loaded data.

Replay figure, three panels on one axis (run minutes):
    1. Traffic vs forecast: measured invocations/min and, for every decision, the peak
       forecast (yhat, yhat_upper) drawn over the minutes that decision is in charge of,
       so the forecast sits ~2-4 min ahead of the traffic it was made for
    2. Capacity: measured peak concurrency, configured PC, usable (allocated) PC, with a
       marker per decision (raise / lower / held) and Layer 3 overrides
    3. Felt cold starts per minute (> 1 s), optionally against a comparison run
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Project palette (navy / amber / ice) plus signal colours
NAVY, AMBER, ICE = "#1f3a5f", "#f2a900", "#8fc9e0"
GREY, RED, GREEN, SLATE = "#9aa5b1", "#d64545", "#2e9e5b", "#5b6b7f"

# Per theme: navy is invisible on a dark background, so the "primary series" colour lifts
# to a light blue there; amber, red and green read on both. bg = plot area and marker outlines
THEMES = {
    False: dict(navy=NAVY, amber=AMBER, ice=ICE, grey=GREY, red=RED, green=GREEN, slate=SLATE,
                bg="white", grid="#eef1f4"),
    True: dict(navy="#7fb2e5", amber=AMBER, ice="#c4e6f3", grey="#6b7785", red="#ef6b6b", green="#4cc27e",
               slate="#a7b3c2", bg="rgba(0,0,0,0)", grid="#2a323d"),
}


def _segments(df: pd.DataFrame, x0: str, x1: str, y: str):
    """Horizontal segments [x0, x1 + 1) at y, separated by None, as one trace."""
    xs, ys = [], []
    for a, b, v in zip(df[x0], df[x1], df[y]):
        xs += [a, b + 1, None]
        ys += [v, v, None]
    return xs, ys


def replay_figure(run, cursor: float, compare=None, reveal: bool = True, cfg: dict | None = None,
                  dark: bool = False) -> go.Figure:
    P = THEMES[dark]
    end = cursor + 1 if reveal else run.meta["minutes"]
    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.38, 0.38, 0.24],
        subplot_titles=("Traffic vs Prophet forecast", "Capacity: Provisioned Concurrency vs demand",
                        "Felt cold starts (responses > 1 s)"))

    # Context shading: warm-up (no PC in any condition) and spikes
    ev = (cfg or {}).get("evaluation", {})
    w1 = ev.get("warmup_minutes", [0, 63])[1]
    for r in (1, 2, 3):
        fig.add_vrect(x0=0, x1=w1, fillcolor=P["grey"], opacity=0.10, line_width=0, row=r, col=1)
        for s, e in run.spikes:
            fig.add_vrect(x0=s, x1=e, fillcolor=P["amber"], opacity=0.13, line_width=0, row=r, col=1)
    fig.add_annotation(x=w1 / 2, y=1, yref="y domain", text="warm-up: no PC (controller learning)",
                       showarrow=False, font=dict(size=11, color=P["slate"]), row=1, col=1)

    # 1. Traffic vs forecast
    if run.cw is not None:
        cw = run.cw[run.cw.m < end]
        fig.add_trace(go.Scatter(x=cw.m, y=cw.y, name="Measured invocations/min", line=dict(color=P["navy"], width=2),
                                 hovertemplate="minute %{x:.0f}: %{y:,.0f}/min<extra>measured</extra>"), row=1, col=1)
    if run.log is not None:
        ok = run.log[(run.log.status == "ok") & (run.log.m <= cursor if reveal else True)]
        if len(ok):
            for col, name, color, dash in (("yhat_upper_max", "Forecast peak yhat_upper", P["amber"], "solid"),
                                           ("yhat_max", "Forecast peak yhat", P["ice"], "dot")):
                xs, ys = _segments(ok, "covers_from_m", "covers_to_m", col)
                fed = (col == "yhat_upper_max") == (run.field == "yhat_upper")
                fig.add_trace(go.Scatter(x=xs, y=ys, name=name + (" (fed to controller)" if fed else ""),
                                         line=dict(color=color, width=3 if fed else 1.5, dash=dash),
                                         opacity=0.9 if fed else 0.6, hoverinfo="skip"), row=1, col=1)

    # 2. Capacity
    if run.cw is not None:
        fig.add_trace(go.Scatter(x=cw.m, y=cw.concurrency, name="Measured peak concurrency",
                                 line=dict(color=P["navy"], width=2),
                                 hovertemplate="minute %{x:.0f}: %{y:.0f}<extra>concurrency</extra>"), row=2, col=1)
        if "pce" in cw:
            fig.add_trace(go.Scatter(x=cw.m, y=cw.pce, name="PC in use (CloudWatch)", line=dict(color=P["green"], width=1.5),
                                     visible="legendonly"), row=2, col=1)
    if run.log is not None:
        lg = run.log[run.log.m <= cursor] if reveal else run.log
        fig.add_trace(go.Scatter(x=lg.m, y=lg.configured, name="Configured PC", line=dict(color=P["amber"], width=3, shape="hv"),
                                 hovertemplate="minute %{x:.0f}: configured %{y:.0f}<extra></extra>"), row=2, col=1)
        fig.add_trace(go.Scatter(x=lg.m, y=lg.pc_allocated, name="Allocated (usable) PC",
                                 line=dict(color=P["green"], width=2, dash="dash", shape="hv"),
                                 hovertemplate="minute %{x:.0f}: allocated %{y:.0f}<extra></extra>"), row=2, col=1)
        for action, symbol, color in (("raise", "triangle-up", P["green"]), ("lower", "triangle-down", P["amber"]),
                                      ("held", "square", P["grey"])):
            a = lg[lg.action == action]
            fig.add_trace(go.Scatter(x=a.m, y=a.configured, mode="markers", name=action,
                                     marker=dict(symbol=symbol, size=9, color=color, line=dict(color="#0e1117" if dark else "white", width=1)),
                                     hovertemplate="minute %{x:.0f}: " + action + " → %{y:.0f}<extra></extra>"),
                          row=2, col=1)
        if "override_target" in lg:
            o = lg[lg.override_target.notna()]
            fig.add_trace(go.Scatter(x=o.m, y=o.configured, mode="markers", name="Layer 3 override",
                                     marker=dict(symbol="star", size=14, color=P["red"], line=dict(color="#0e1117" if dark else "white", width=1)),
                                     hovertemplate="minute %{x:.0f}: z-score override<extra></extra>"), row=2, col=1)
        if "window_restart" in lg:
            for m in lg[lg.window_restart.notna()].m:
                fig.add_vline(x=m, line=dict(color=P["red"], dash="dot", width=1.5), row=2, col=1)

    # 3. Felt cold starts
    mins = run.minutes[run.minutes.m < end]
    fig.add_trace(go.Bar(x=mins.m + 0.5, y=mins.felt, name=f"Felt cold starts: {_short(run)}",
                         marker_color=P["red"], opacity=0.85, width=0.9,
                         hovertemplate="minute %{x:.0f}: %{y} felt<extra></extra>"), row=3, col=1)
    if compare is not None:
        cm = compare.minutes[compare.minutes.m < end]
        fig.add_trace(go.Bar(x=cm.m + 0.5, y=cm.felt, name=f"Felt cold starts: {_short(compare)}",
                             marker_color=P["slate"], opacity=0.45, width=0.9,
                             hovertemplate="minute %{x:.0f}: %{y} felt<extra>comparison</extra>"), row=3, col=1)

    for r in (1, 2, 3):
        fig.add_vline(x=cursor, line=dict(color=P["navy"], width=1.5), row=r, col=1)
    fig.update_xaxes(range=[0, run.meta["minutes"]], row=3, col=1, title_text="Run minute (minutes since the run started)")
    fig.update_yaxes(title_text="Invocations / min", row=1, col=1, rangemode="tozero")
    fig.update_yaxes(title_text="Concurrent environments", row=2, col=1, rangemode="tozero")
    fig.update_yaxes(title_text="Requests / min", row=3, col=1, rangemode="tozero")
    fig.update_layout(height=860, barmode="overlay", margin=dict(l=70, r=20, t=40, b=50),
                      legend=dict(orientation="h", y=-0.08, font=dict(size=11)),
                      hovermode="x", plot_bgcolor=P["bg"], font=dict(size=13))
    fig.update_xaxes(showgrid=True, gridcolor=P["grid"])
    fig.update_yaxes(showgrid=True, gridcolor=P["grid"])
    return fig


def _short(run) -> str:
    return f"{run.meta['condition'].upper()} (seed {run.meta['seed']})"


def live_figure(cw: pd.DataFrame, dark: bool = False) -> go.Figure:
    """Last N minutes of CloudWatch: invocations, concurrency vs PC, spillover (UTC clock time)."""
    P = THEMES[dark]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.07, row_heights=[0.34, 0.42, 0.24],
                        subplot_titles=("Invocations per minute", "Concurrency vs Provisioned Concurrency in use",
                                        "Requests that spilled to on-demand (no free PC)"))
    fig.add_trace(go.Scatter(x=cw.ds, y=cw.y, name="Invocations/min", line=dict(color=P["navy"], width=2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=cw.ds, y=cw.concurrency, name="Peak concurrency", line=dict(color=P["navy"], width=2)), row=2, col=1)
    fig.add_trace(go.Scatter(x=cw.ds, y=cw.pce, name="PC in use", line=dict(color=P["amber"], width=3, shape="hv")), row=2, col=1)
    fig.add_trace(go.Bar(x=cw.ds, y=cw.spill, name="Spillover invocations", marker_color=P["red"], opacity=0.8), row=3, col=1)
    fig.update_yaxes(title_text="Invocations / min", row=1, col=1, rangemode="tozero")
    fig.update_yaxes(title_text="Environments", row=2, col=1, rangemode="tozero")
    fig.update_yaxes(title_text="Invocations / min", row=3, col=1, rangemode="tozero")
    fig.update_xaxes(title_text="Time (UTC; CloudWatch publishes ~3 min late)", row=3, col=1)
    fig.update_layout(height=720, margin=dict(l=70, r=20, t=40, b=50), legend=dict(orientation="h", y=-0.1),
                      hovermode="x", plot_bgcolor=P["bg"], font=dict(size=13))
    fig.update_xaxes(showgrid=True, gridcolor=P["grid"])
    fig.update_yaxes(showgrid=True, gridcolor=P["grid"])
    return fig
