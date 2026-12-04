"""
Environments view for the demo dashboard: one run minute drawn as Lambda execution
environments, with requests animated flying into them.

    html(state, title) -> self-contained HTML (canvas + JS, no external scripts) for
                          streamlit.components.v1.html

One box = one execution environment (peak in the minute, from data.environment_state):
    PC, busy        amber filled       created before the demand, serving requests
    PC, idle        amber outline      created before the demand, paid for, unused
    PC, creating    dashed, filling    put_provisioned_concurrency_config IN_PROGRESS (~84 s)
    on-demand warm  navy filled        created earlier on demand, reused
    on-demand new   red, pulsing       created this minute because no free environment
                                       existed: a cold start (~3 s init)

Requests (dots) go to PC boxes in the measured PC-invocation share, the rest to on-demand
boxes that are ready. A new (red) box takes ~3 s to start; a white dot held inside it is a request
waiting for it, the cold start the user feels. One box holds a waiting request per measured felt
cold start (at most one each); then it turns warm. The start-up replays every few seconds so it can
be talked through. Dot rate and start order are illustrative; the numbers in the text are measured.
"""

import json

# Project palette (navy / amber / ice) plus signal colours, as in figures.py (THEMES there)
NAVY, AMBER, ICE, RED, SLATE = "#1f3a5f", "#f2a900", "#8fc9e0", "#d64545", "#5b6b7f"
THEMES = {
    False: {"__NAVY__": NAVY, "__AMBER__": AMBER, "__ICE__": ICE, "__RED__": RED, "__SLATE__": SLATE,
            "__BG__": "#fff", "__INK__": "#1f2933", "__MUTED__": "#52606d", "__GREEN__": "#2e9e5b",
            "__DOT_PC__": "#b07a00"},
    True: {"__NAVY__": "#7fb2e5", "__AMBER__": AMBER, "__ICE__": "#c4e6f3", "__RED__": "#ef6b6b",
           "__SLATE__": "#a7b3c2", "__BG__": "#0e1117", "__INK__": "#e6eaef", "__MUTED__": "#a7b3c2",
           "__GREEN__": "#4cc27e", "__DOT_PC__": "#ffd25c"},
}

_TEMPLATE = r"""
<!doctype html><html><head><meta charset="utf-8"><style>
  html,body{margin:0;background:__BG__;font-family:"Source Sans Pro",system-ui,sans-serif;color:__INK__}
  .hd{display:flex;justify-content:space-between;align-items:baseline;padding:2px 4px 4px}
  .t{font-weight:700;font-size:16px;color:__NAVY__}
  .s{font-size:13px;color:__MUTED__}
  .w{font-size:14px;font-weight:700;padding:0 4px 4px;height:20px}
  canvas{display:block;width:100%}
  .lg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:__MUTED__;padding:4px}
  .lg span{display:inline-flex;align-items:center;gap:5px}
  .sw{width:12px;height:12px;border-radius:2px;display:inline-block;box-sizing:border-box}
</style></head><body>
<div class="hd"><span class="t">__TITLE__</span><span class="s" id="sub"></span></div>
<div class="w" id="wait"></div>
<canvas id="c"></canvas>
<div class="lg">
  <span><i class="sw" style="background:__AMBER__"></i>PC, serving</span>
  <span><i class="sw" style="border:2px solid __AMBER__"></i>PC, idle (paid)</span>
  <span><i class="sw" style="border:2px dashed __AMBER__"></i>PC being created (~84 s)</span>
  <span><i class="sw" style="background:__NAVY__"></i>On-demand, warm</span>
  <span><i class="sw" style="background:__RED__"></i>New, starting (~3 s) = cold start; white dot = request waiting</span>
</div>
<script>
const S = __STATE__;
const C = {navy:"__NAVY__", amber:"__AMBER__", ice:"__ICE__", red:"__RED__", slate:"__SLATE__"};
const cv = document.getElementById("c"), cx = cv.getContext("2d");
const fmt = n => n.toLocaleString("en-US");
document.getElementById("sub").textContent =
  `minute ${S.minute} · ${fmt(S.requests)} requests · ${S.felt} felt cold starts`;

const wt = document.getElementById("wait");
wt.textContent = S.felt ? `${fmt(S.felt)} requests waited more than 1 s for a response` : "No request waited more than 1 s";
wt.style.color = S.felt ? C.red : "__GREEN__";

const INIT = 3, FLY = 0.6, CYCLE = 8;      // s: environment start-up, request flight, replay interval
let cyc = 0, t0 = performance.now();
const startAt = b => b.ph * 1.5, readyAt = b => startAt(b) + FLY + INIT;
const ready = b => b.k !== "new" || cyc >= readyAt(b);

let W, H, boxes = [], src, dpr = window.devicePixelRatio || 1;
const BOX = 15, GAP = 4, LEFT = 120, HEAD = 22;

function zone(kinds, x, y, w) {            // grid of boxes, returns height used
  const cols = Math.max(1, Math.floor((w + GAP) / (BOX + GAP)));
  kinds.forEach((k, i) => boxes.push({k, x: x + (i % cols) * (BOX + GAP), y: y + Math.floor(i / cols) * (BOX + GAP), hit: 0, ph: Math.random()}));
  return Math.max(1, Math.ceil(kinds.length / cols)) * (BOX + GAP);
}
function layout() {
  W = cv.clientWidth;
  boxes = [];
  const rep = (k, n) => Array(Math.max(0, n)).fill(k);
  const pc = [...rep("busy", S.pc_busy), ...rep("idle", S.pc_idle), ...rep("creating", S.creating)];
  const od = [...rep("new", S.od_new), ...rep("warm", S.od_warm)];
  const w = W - LEFT - 10;
  let y = HEAD;
  zones = [];
  zones.push({label: S.condition === "c1" ? "Provisioned Concurrency: none (reactive baseline)"
                    : `Provisioned Concurrency: ${S.configured} configured, ${S.allocated} ready (${S.pc_status})`, y: y - 6});
  y += pc.length ? zone(pc, LEFT, y, w) : 18;
  y += HEAD + 8;
  zones.push({label: `On-demand: ${S.od_warm + S.od_new} environments, ${S.od_new} created this minute`, y: y - 6});
  y += od.length ? zone(od, LEFT, y, w) : 18;
  // one waiting request per measured felt cold start, at most one per new environment
  boxes.filter(b => b.k === "new").forEach((b, i) => { b.waits = i < S.felt; });
  dots = [];
  H = y + 6;
  cv.style.height = H + "px"; cv.width = W * dpr; cv.height = H * dpr;
  cx.setTransform(dpr, 0, 0, dpr, 0, 0);
  src = {x: 46, y: H / 2};
}
let zones = [];

// Requests: spawn rate from req/min (illustrative), split by measured PC share
const rate = S.requests > 0 ? Math.min(70, Math.max(2, S.requests / 1000)) : 0;  // dots per second
const pcShare = S.pc_share;
let dots = [], acc = 0, last = performance.now();
function pick() {
  const toPC = Math.random() < pcShare;
  const pool = boxes.filter(b => toPC ? b.k === "busy" : (b.k === "warm" || (b.k === "new" && ready(b))));
  const alt = boxes.filter(b => b.k === "busy" || b.k === "warm" || (b.k === "new" && ready(b)));
  const p = pool.length ? pool : alt;
  if (!p.length) return null;
  return p[Math.floor(Math.random() * p.length)];
}
function spawn() {
  const b = pick(); if (!b) return;
  dots.push({b, t: 0, dur: 0.55 + Math.random() * 0.25, wait: 0,
             y0: src.y + (Math.random() - 0.5) * 30});
}
function drawBox(b, now) {
  const x = b.x, y = b.y, r = 3;
  cx.lineWidth = 2; cx.setLineDash([]);
  cx.beginPath(); cx.roundRect(x, y, BOX, BOX, r);
  if (b.k === "busy") { cx.fillStyle = C.amber; cx.fill(); }
  else if (b.k === "idle") { cx.strokeStyle = C.amber; cx.stroke(); }
  else if (b.k === "creating") {
    cx.setLineDash([3, 2]); cx.strokeStyle = C.amber; cx.stroke(); cx.setLineDash([]);
    const f = ((now / 2400) + (b.x + b.y) / 500) % 1;            // filling = being created
    cx.fillStyle = C.amber + "88"; cx.fillRect(x + 2, y + BOX - 2 - (BOX - 4) * f, BOX - 4, (BOX - 4) * f);
  }
  else if (b.k === "warm") { cx.fillStyle = C.navy; cx.fill(); }
  else if (b.k === "new" && ready(b)) { cx.fillStyle = C.navy; cx.fill(); }   // started: now warm
  else if (b.k === "new") {                                      // starting: fills up over ~3 s
    cx.strokeStyle = C.red; cx.stroke();
    const f = Math.max(0, Math.min(1, (cyc - startAt(b)) / (FLY + INIT)));
    cx.globalAlpha = 0.35; cx.fillStyle = C.red; cx.fill(); cx.globalAlpha = 1;
    cx.fillRect(x + 1, y + BOX - 1 - (BOX - 2) * f, BOX - 2, (BOX - 2) * f);
  }
  if (b.hit > 0) {                                               // flash when a request lands
    cx.beginPath(); cx.roundRect(x - 2, y - 2, BOX + 4, BOX + 4, r + 1);
    cx.strokeStyle = "__GREEN__"; cx.globalAlpha = b.hit; cx.stroke(); cx.globalAlpha = 1;
  }
}
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if ((now - t0) / 1000 >= CYCLE) { t0 = now; dots = dots.filter(d => !d.wait); boxes.forEach(b => { b.sent = false; }); }
  cyc = (now - t0) / 1000;
  boxes.forEach(b => {                                           // the request that triggered this environment
    if (b.waits && !b.sent && cyc >= startAt(b)) {
      b.sent = true; dots.push({b, t: 0, dur: FLY, wait: INIT, y0: src.y});
    }
  });
  acc += rate * dt; while (acc >= 1) { spawn(); acc -= 1; }
  cx.clearRect(0, 0, W, H);
  // source
  cx.fillStyle = C.navy; cx.font = "600 13px system-ui"; cx.textAlign = "center";
  cx.beginPath(); cx.arc(src.x, src.y - 14, 9, 0, 7); cx.fill();
  cx.beginPath(); cx.roundRect(src.x - 15, src.y - 2, 30, 18, 8); cx.fill();
  cx.fillStyle = "__MUTED__"; cx.font = "12px system-ui";
  cx.fillText("users", src.x, src.y + 32);
  cx.fillText(`${fmt(Math.round(S.requests / 60))} req/s`, src.x, src.y + 47);
  cx.textAlign = "left";
  zones.forEach(z => { cx.fillStyle = C.slate; cx.font = "600 12px system-ui"; cx.fillText(z.label, LEFT, z.y); });
  boxes.forEach(b => { drawBox(b, now); b.hit = Math.max(0, b.hit - dt * 3); });
  // requests
  dots = dots.filter(d => {
    d.t += dt;
    const tx = d.b.x + BOX / 2, ty = d.b.y + BOX / 2;
    const f = Math.min(1, d.t / d.dur), e = f * (2 - f);
    if (f >= 1 && d.t >= d.dur + d.wait) { d.b.hit = 1; return false; }
    const x = src.x + 22 + (tx - src.x - 22) * e, y = d.y0 + (ty - d.y0) * e;
    const waiting = f >= 1 && d.wait > 0;
    cx.beginPath(); cx.arc(x, y, 3, 0, 7);
    cx.fillStyle = waiting ? "#fff" : d.wait ? C.red : (d.b.k === "busy" ? "__DOT_PC__" : C.ice);
    cx.fill();
    return true;
  });
  requestAnimationFrame(frame);
}
layout();
window.addEventListener("resize", layout);
requestAnimationFrame(frame);
</script></body></html>
"""


def height(state: dict, width_px: int = 620) -> int:
    """Iframe height for a state at a given width (same grid maths as the JS)."""
    cols = max(1, (width_px - 130 + 4) // 19)
    rows = lambda n: max(1, -(-n // cols))  # noqa: E731
    pc = state["pc_busy"] + state["pc_idle"] + state["creating"]
    od = state["od_warm"] + state["od_new"]
    return 22 + rows(pc) * 19 + 30 + rows(od) * 19 + 6 + 30 + 46 + 44


def html(state: dict, title: str, dark: bool = False) -> str:
    out = _TEMPLATE
    for k, v in {**THEMES[dark], "__TITLE__": title, "__STATE__": json.dumps(state)}.items():
        out = out.replace(k, v)
    return out
