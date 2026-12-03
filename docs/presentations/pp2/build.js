// PP2 deck: Enhanced Prophet-Based Proactive Auto-Scaling for Serverless Architectures
// node build.js  ->  PP2_deck.pptx
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const NAVY = "1F3A5F", AMBER = "F2A900", ICE = "8FC9E0", ICE_L = "EAF4F9", RED = "D64545",
      SLATE = "5B6B7F", INK = "1F2933", MUTED = "52606D", WHITE = "FFFFFF", GREEN = "2E9E5B",
      AMBER_L = "FDF3D6", GREY_L = "F2F4F7", AMBER_D = "8A6200";
const THEME = {
  name: "PP2 navy amber ice", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: INK, lt1: WHITE, dk2: NAVY, lt2: ICE_L, accent1: AMBER, accent2: ICE, accent3: RED,
            accent4: SLATE, accent5: GREEN, accent6: "7A5C00", hlink: NAVY, folHlink: SLATE },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };
pres.author = "S.M.D.M.Y Gunarathna";
pres.title = "Enhanced Prophet-Based Proactive Auto-Scaling for Serverless Architectures";

const W = 13.333, M = 0.6;
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.9,
        fontSize: 34, bold: true, color: NAVY, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Gunarathna · PP2 · Proactive auto-scaling for AWS Lambda",
        options: { x: M, y: 7.0, w: 8, h: 0.3, fontSize: 11, color: SLATE, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 11, color: SLATE, align: "right" },
});
pres.defineSlideMaster({ title: "DARK", background: { color: NAVY }, objects: [] });

let sec = "";
function slide(section, title, notes) {
  if (section !== sec) { pres.addSection({ title: section }); sec = section; }
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontSize: 18, color: INK, valign: "top", ...o });
function card(s, x, y, w, h, fill, o = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, rectRadius: 0.12,
    line: o.line ? { color: o.line, width: 1.25 } : { type: "none" } });
}
// Motif: an execution environment = small rounded square (as in the demo dashboard)
function env(s, x, y, kind, size = 0.22) {
  const o = { x, y, w: size, h: size, rectRadius: 0.04 };
  if (kind === "busy") s.addShape(pres.shapes.ROUNDED_RECTANGLE, { ...o, fill: { color: AMBER }, line: { type: "none" } });
  if (kind === "idle") s.addShape(pres.shapes.ROUNDED_RECTANGLE, { ...o, fill: { color: WHITE }, line: { color: AMBER, width: 1.5 } });
  if (kind === "creating") s.addShape(pres.shapes.ROUNDED_RECTANGLE, { ...o, fill: { color: AMBER_L }, line: { color: AMBER, width: 1.5, dashType: "dash" } });
  if (kind === "warm") s.addShape(pres.shapes.ROUNDED_RECTANGLE, { ...o, fill: { color: NAVY }, line: { type: "none" } });
  if (kind === "cold") s.addShape(pres.shapes.ROUNDED_RECTANGLE, { ...o, fill: { color: RED }, line: { type: "none" } });
}
function num(s, x, y, n, fill = AMBER, color = NAVY, d = 0.5) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" } });
  T(s, String(n), { x, y, w: d, h: d, fontSize: 18, bold: true, color, align: "center", valign: "middle" });
}
function arrow(s, x1, y1, x2, y2, color = SLATE, label) {
  s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001,
    h: Math.abs(y2 - y1) || 0.001, flipH: x2 < x1, flipV: y2 < y1, line: { color, width: 2, endArrowType: "triangle" } });
  if (label) T(s, label, { x: Math.min(x1, x2) - 0.2, y: Math.min(y1, y2) - 0.42, w: Math.abs(x2 - x1) + 0.4, h: 0.36,
    fontSize: 13, color: MUTED, align: "center" });
}
const chartText = { catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: "Calibri",
  valAxisLabelFontFace: "Calibri", dataLabelFontFace: "Calibri", legendFontFace: "Calibri", titleFontFace: "Calibri",
  catAxisLabelFontSize: 14, valAxisLabelFontSize: 12, dataLabelFontSize: 14, legendFontSize: 14,
  dataLabelColor: INK, valGridLine: { color: "E3E7EC", size: 0.75 }, catGridLine: { style: "none" } };

// ---------------------------------------------------------------- 1 Title
{
  pres.addSection({ title: "Introduction" }); sec = "Introduction";
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Introduction" });
  T(s, "COSC 43378 Research Project · Progress Presentation 2", { x: M, y: 0.9, w: 8, h: 0.4, fontSize: 16, color: AMBER, bold: true });
  T(s, "Enhanced Prophet-Based Proactive Auto-Scaling for Serverless Architectures",
    { x: M, y: 1.5, w: 7.6, h: 2.4, fontSize: 40, bold: true, color: WHITE, valign: "middle" });
  T(s, [
    { text: "S.M.D.M.Y Gunarathna (EC/2021/026)", options: { breakLine: true, bold: true, color: WHITE } },
    { text: "Supervisor: Dr. Dhanushka Jayasuriya", options: { breakLine: true } },
    { text: "Department of Statistics & Computer Science, University of Kelaniya", options: { breakLine: true } },
    { text: "7 December 2026" },
  ], { x: M, y: 4.5, w: 8, h: 1.6, fontSize: 18, color: ICE, paraSpaceAfter: 4 });
  // motif: a grid of environments, warm PC (amber), on-demand (navy outline look) and cold (red)
  const kinds = ["busy", "busy", "busy", "busy", "idle", "busy", "busy", "busy", "creating", "creating", "cold", "busy", "busy", "idle", "cold", "busy"];
  for (let i = 0; i < 36; i++) {
    const k = kinds[(i * 7) % kinds.length];
    const x = 9.2 + (i % 6) * 0.6, y = 1.6 + Math.floor(i / 6) * 0.6;
    if (k === "busy") s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 0.42, h: 0.42, rectRadius: 0.06, fill: { color: AMBER }, line: { type: "none" } });
    else if (k === "cold") s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 0.42, h: 0.42, rectRadius: 0.06, fill: { color: RED }, line: { type: "none" } });
    else s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 0.42, h: 0.42, rectRadius: 0.06, fill: { color: NAVY }, line: { color: AMBER, width: 1.5, dashType: k === "creating" ? "dash" : "solid" } });
  }
  T(s, "Each square: one Lambda execution environment", { x: 9.2, y: 5.3, w: 3.6, h: 0.4, fontSize: 13, color: ICE });
  s.addNotes("Introduce yourself and the title. One sentence: I built and evaluated a controller that forecasts Lambda traffic with Prophet and creates capacity before the traffic arrives.");
}

// ---------------------------------------------------------------- 2 Introduction
{
  const s = slide("Introduction", "Serverless scales only after requests arrive",
    "AWS Lambda creates a new execution environment when a request finds none free. That first request waits for initialisation: the cold start. The users who hit those cold starts see the tail latency.");
  const steps = [
    ["Burst of requests arrives", "Traffic rises suddenly", "warm"],
    ["No free environment", "All running copies are busy", "busy"],
    ["New one is created", "Init before serving: the cold start (seconds)", "cold"],
  ];
  steps.forEach(([h, b, k], i) => {
    const x = M + i * 4.15;
    card(s, x, 1.6, 3.65, 2.5, ICE_L);
    for (let j = 0; j < 4; j++) env(s, x + 0.35 + j * 0.42, 1.95, j === 3 && k === "cold" ? "cold" : (k === "cold" ? "busy" : k), 0.3);
    T(s, h, { x: x + 0.35, y: 2.55, w: 3.0, h: 0.5, fontSize: 21, bold: true, color: NAVY });
    T(s, b, { x: x + 0.35, y: 3.1, w: 3.0, h: 0.8, fontSize: 17, color: MUTED });
    if (i < 2) arrow(s, x + 3.7, 2.85, x + 4.1, 2.85, SLATE);
  });
  T(s, [
    { text: "Cold starts push up tail latency (P95 / P99) for the users who hit them.", options: { bullet: true, breakLine: true } },
    { text: "The managed fix, Provisioned Concurrency, keeps environments warm, but it must be set in advance and AWS only adjusts it reactively.", options: { bullet: true } },
  ], { x: M, y: 4.6, w: W - 2 * M, h: 1.8, fontSize: 20, paraSpaceAfter: 10 });
}

// ---------------------------------------------------------------- 3 Background
{
  const s = slide("Introduction", "Background: four concepts this work builds on",
    "Keep this quick. The key link: Provisioned Concurrency takes about 84 s to become ready and costs money while allocated, so it has to be set before the demand arrives. That is a forecasting problem.");
  const cards = [
    ["Execution environment", "One running copy of the function. Serves one request at a time; 100 requests at once need 100 environments.", "warm"],
    ["Cold start", "A new environment initialises before it can serve. sandbox-lambda simulates a 3 s init.", "cold"],
    ["Provisioned Concurrency (PC)", "Environments created in advance and kept initialised. Ready ~84 s after the request (measured); billed while allocated.", "busy"],
    ["Prophet [7]", "Additive time-series model: trend + seasonality. Gives a point forecast yhat and an uncertainty band up to yhat_upper.", null],
  ];
  cards.forEach(([h, b, k], i) => {
    const x = M + (i % 2) * 6.2, y = 1.5 + Math.floor(i / 2) * 2.65;
    card(s, x, y, 5.9, 2.35, i === 3 ? AMBER_L : ICE_L);
    if (k) env(s, x + 0.35, y + 0.4, k, 0.34);
    else { s.addShape(pres.shapes.LINE, { x: x + 0.3, y: y + 0.72, w: 0.45, h: 0.001, line: { color: NAVY, width: 2.5 } }); }
    T(s, h, { x: x + 0.95, y: y + 0.32, w: 4.7, h: 0.5, fontSize: 22, bold: true, color: NAVY });
    T(s, b, { x: x + 0.35, y: y + 0.95, w: 5.25, h: 1.3, fontSize: 17, color: INK });
  });
}

// ---------------------------------------------------------------- 4 Problem
{
  const s = slide("Introduction", "Problem: no forecasting-based scaling for Lambda",
    "AWS offers predictive scaling for EC2 and ECS but not for Lambda. For Lambda, target tracking waits for load (about three minutes of sustained load, three CloudWatch data points), and scheduled scaling is set by hand and never learns. Research on forecasting autoscalers targets Kubernetes and VMs, which keep long instance histories. Lambda environments are ephemeral: there is no history to learn from, so the training data has to be generated.");
  T(s, "Scaling AWS offers", { x: M, y: 1.45, w: 6, h: 0.45, fontSize: 20, bold: true, color: NAVY });
  const rows = [
    [{ text: "Service", options: { bold: true, color: WHITE, fill: { color: NAVY } } },
     { text: "Predictive (forecasting)?", options: { bold: true, color: WHITE, fill: { color: NAVY } } }],
    ["EC2 Auto Scaling", { text: "Yes", options: { color: GREEN, bold: true } }],
    ["ECS services", { text: "Yes", options: { color: GREEN, bold: true } }],
    ["Lambda Provisioned Concurrency", { text: "No: target tracking (reactive, ~3 min) or manual schedules", options: { color: RED, bold: true } }],
  ];
  s.addTable(rows, { x: M, y: 2.0, w: 6.4, colW: [2.9, 3.5], fontSize: 17, color: INK, fontFace: "Calibri",
    border: { type: "solid", color: "D5DCE3", pt: 1 }, rowH: [0.5, 0.5, 0.5, 0.85], valign: "middle", margin: 0.08 });
  card(s, 7.5, 1.45, 5.23, 3.0, ICE_L);
  T(s, "Why research has not filled it", { x: 7.8, y: 1.65, w: 4.7, h: 0.45, fontSize: 20, bold: true, color: NAVY });
  T(s, [
    { text: "Forecasting autoscalers target Kubernetes and VMs [5], which keep long instance histories to train on.", options: { bullet: true, breakLine: true } },
    { text: "Lambda environments are ephemeral: no history exists, so training data must be self-generated.", options: { bullet: true } },
  ], { x: 7.8, y: 2.2, w: 4.7, h: 2.1, fontSize: 17, paraSpaceAfter: 8 });
  card(s, M, 4.85, W - 2 * M, 1.75, NAVY);
  T(s, "RESEARCH QUESTION", { x: M + 0.4, y: 5.05, w: 5, h: 0.35, fontSize: 14, bold: true, color: AMBER });
  T(s, "Can an enhanced Prophet controller reduce cold starts and tail latency on AWS Lambda, compared with reactive scaling and vanilla Prophet, at an acceptable cost, across different traffic patterns?",
    { x: M + 0.4, y: 5.45, w: W - 2 * M - 0.8, h: 1.05, fontSize: 19, color: WHITE });
}

// ---------------------------------------------------------------- 5 Aims and objectives
{
  const s = slide("Introduction", "Aim and objectives",
    "Aim in one sentence, then the objectives. All experimental objectives are complete; the thesis is in progress.");
  card(s, M, 1.45, W - 2 * M, 1.0, AMBER_L);
  T(s, [{ text: "Aim: ", options: { bold: true, color: NAVY } },
        { text: "build and evaluate a Prophet-based controller that sets Lambda Provisioned Concurrency before demand arrives." }],
    { x: M + 0.35, y: 1.45, w: W - 2 * M - 0.7, h: 1.0, fontSize: 20, valign: "middle" });
  const obj = [
    ["Build a measurement pipeline on Lambda: load generator, CloudWatch metrics, felt cold starts", "Done"],
    ["Implement three controllers: reactive (C1), vanilla Prophet (C2), enhanced Prophet (C3)", "Done"],
    ["Run all 9 scenarios (3 controllers × 3 traffic patterns) with identical traffic", "Done"],
    ["Compare felt cold starts, P95 / P99 latency and cost per request", "Done"],
    ["Demonstrate the controller: replay dashboard and live PC view", "Done"],
    ["Write the thesis", "In progress"],
  ];
  obj.forEach(([t, st], i) => {
    const y = 2.75 + i * 0.66;
    num(s, M, y, i + 1, NAVY, WHITE, 0.46);
    T(s, t, { x: M + 0.7, y, w: 9.6, h: 0.46, fontSize: 18, valign: "middle" });
    const done = st === "Done";
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 11.2, y: y + 0.03, w: 1.5, h: 0.4, rectRadius: 0.2,
      fill: { color: done ? "E5F4E4" : AMBER_L }, line: { type: "none" } });
    T(s, st, { x: 11.2, y: y + 0.03, w: 1.5, h: 0.4, fontSize: 14, bold: true, color: done ? GREEN : AMBER_D, align: "center", valign: "middle" });
  });
}

// ---------------------------------------------------------------- 6 Significance
{
  const s = slide("Introduction", "Significance",
    "Three contributions: the controller itself, the evidence of when it helps and when it does not, and the measured platform limits that any proactive Lambda controller must work within.");
  const c = [
    ["A working controller", "A proactive Provisioned Concurrency controller for Lambda that learns only from data it generates live, with no instance history."],
    ["Evidence, both ways", "Shows when forecasting helps serverless (sudden bursts) and when it only adds cost (steady and seasonal traffic)."],
    ["Measured platform limits", "84 s PC ramp-up, a new PC request restarts an allocation in progress, metrics ~3 min late: these set how far ahead any controller must forecast."],
  ];
  c.forEach(([h, b], i) => {
    const x = M + i * 4.1;
    card(s, x, 1.6, 3.85, 4.6, i === 1 ? AMBER_L : ICE_L);
    num(s, x + 0.35, 1.95, i + 1, i === 1 ? AMBER : NAVY, i === 1 ? NAVY : WHITE, 0.6);
    T(s, h, { x: x + 0.35, y: 2.8, w: 3.2, h: 0.9, fontSize: 23, bold: true, color: NAVY });
    T(s, b, { x: x + 0.35, y: 3.75, w: 3.2, h: 2.3, fontSize: 18, color: INK });
  });
}

// ---------------------------------------------------------------- 7 LR themes
{
  const s = slide("Literature review", "Literature review: four strands",
    "Walk through the four strands with the reference numbers. Check the grouping matches your own reading of each paper before presenting.");
  const strands = [
    ["Serverless and cold starts", "[1] [2]", "Serverless trades control for elasticity; cold starts are a central open problem."],
    ["Auto-scaling approaches", "[3] [4] [8]", "Reactive thresholds, control theory and reinforcement learning for cloud resources."],
    ["Forecasting-based scaling", "[5] [6]", "Predict load, provision ahead. Closest work: Prophet + LSTM on Kubernetes [5]."],
    ["Forecasting model", "[7]", "Prophet: decomposable trend + seasonality with uncertainty intervals."],
  ];
  strands.forEach(([h, r, b], i) => {
    const x = M + i * 3.08;
    card(s, x, 1.6, 2.85, 4.2, i === 2 ? AMBER_L : ICE_L);
    T(s, r, { x: x + 0.3, y: 1.9, w: 2.3, h: 0.5, fontSize: 22, bold: true, color: i === 2 ? AMBER_D : SLATE });
    T(s, h, { x: x + 0.3, y: 2.5, w: 2.3, h: 1.0, fontSize: 21, bold: true, color: NAVY });
    T(s, b, { x: x + 0.3, y: 3.55, w: 2.3, h: 2.1, fontSize: 17, color: INK });
  });
  T(s, "Common thread: proactive scaling is studied where persistent instance history exists, not on ephemeral serverless platforms.",
    { x: M, y: 6.05, w: W - 2 * M, h: 0.6, fontSize: 18, italic: true, color: NAVY });
}

// ---------------------------------------------------------------- 8 LR gap
{
  const s = slide("Literature review", "Research gap: forecasting for ephemeral serverless",
    "The closest work [5] forecasts with Prophet and LSTM on Kubernetes, learning from persistent history. This work targets Lambda, where the controller must generate its own training data and must respect Lambda's PC timing.");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY } } });
  const me = (t) => ({ text: t, options: { bold: true, color: NAVY, fill: { color: AMBER_L } } });
  s.addTable([
    [hdr("Approach"), hdr("Platform"), hdr("Scaling"), hdr("Learns from")],
    ["AWS target tracking", "Lambda PC", "Reactive: waits for load", "Nothing (rule)"],
    ["AWS scheduled scaling", "Lambda PC", "Manual schedule", "Nothing (set by hand)"],
    ["Guruge & Priyadarshana [5]", "Kubernetes", "Proactive: Prophet + LSTM", "Persistent cluster history"],
    [me("This work"), me("Lambda PC"), me("Proactive: Prophet + 4 layers"), me("Self-generated live CloudWatch data")],
  ], { x: M, y: 1.6, w: W - 2 * M, colW: [3.3, 2.0, 3.4, 3.43], fontSize: 18, color: INK, fontFace: "Calibri",
       border: { type: "solid", color: "D5DCE3", pt: 1 }, rowH: 0.7, valign: "middle", margin: 0.1 });
  card(s, M, 5.4, W - 2 * M, 1.2, ICE_L);
  T(s, [{ text: "Gap: ", options: { bold: true, color: NAVY } },
        { text: "no published controller forecasts Provisioned Concurrency for Lambda, where there is no instance history and capacity takes ~84 s to become ready." }],
    { x: M + 0.35, y: 5.4, w: W - 2 * M - 0.7, h: 1.2, fontSize: 19, valign: "middle" });
}

// ---------------------------------------------------------------- 9 Methodology
{
  const s = slide("Methodology", "Methodology: a controlled 3 × 3 experiment",
    "Quantitative, controlled experiment. Two independent variables: the scaling strategy and the traffic pattern. Everything else is held fixed: identical seeded traffic, the same function and the same measurement harness, so only the strategy changes between C1, C2 and C3.");
  const cols = ["Steady", "Spiky", "Seasonal"], rows = ["C1 Reactive", "C2 Vanilla Prophet", "C3 Enhanced Prophet"];
  const gx = M + 2.6, gy = 1.95, cw = 1.45, ch = 1.15;
  cols.forEach((c, j) => T(s, c, { x: gx + j * cw, y: 1.5, w: cw, h: 0.4, fontSize: 17, bold: true, color: NAVY, align: "center" }));
  rows.forEach((r, i) => {
    T(s, r, { x: M, y: gy + i * ch, w: 2.5, h: ch - 0.15, fontSize: 17, bold: true, color: NAVY, valign: "middle" });
    cols.forEach((c, j) => {
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: gx + j * cw + 0.1, y: gy + i * ch, w: cw - 0.2, h: ch - 0.15, rectRadius: 0.1,
        fill: { color: i === 2 ? AMBER : (i === 1 ? ICE : NAVY) }, line: { type: "none" } });
      T(s, "✓", { x: gx + j * cw + 0.1, y: gy + i * ch, w: cw - 0.2, h: ch - 0.15, fontSize: 22, bold: true,
        color: i === 0 ? WHITE : NAVY, align: "center", valign: "middle" });
    });
  });
  T(s, "9 live runs, all complete · spiky repeated on a 2nd seed", { x: M, y: 5.5, w: 7.2, h: 0.4, fontSize: 15, color: MUTED });
  const blocks = [
    ["Varied", "Scaling strategy (C1 / C2 / C3) · traffic pattern"],
    ["Measured", "Felt cold starts (> 1 s) · P95 / P99 latency · cost per request"],
    ["Held fixed", "Seeded traffic · same function (128 MB) · same load generator and harness · fresh Lambda version per run"],
  ];
  blocks.forEach(([h, b], i) => {
    const y = 1.55 + i * 1.6;
    card(s, 7.7, y, 5.03, 1.4, i === 2 ? AMBER_L : ICE_L);
    T(s, h, { x: 8.0, y: y + 0.15, w: 4.5, h: 0.4, fontSize: 19, bold: true, color: NAVY });
    T(s, b, { x: 8.0, y: y + 0.55, w: 4.5, h: 0.8, fontSize: 16, color: INK });
  });
}

// ---------------------------------------------------------------- 10 Research method: architecture
{
  const s = slide("Methodology", "Research method: system architecture",
    "Everything runs in ap-south-1. The EC2 instance runs the Locust load generator and the controller. Locust invokes the function with signed boto3 calls. CloudWatch publishes Lambda metrics about three minutes late. The controller reads them every minute, forecasts, and sets Provisioned Concurrency through the Lambda API. Request logs and decision logs go to S3 and are analysed on the laptop.");
  card(s, M, 1.5, 4.6, 4.4, GREY_L, { line: "C9D2DC" });
  T(s, "EC2 · c7i-flex.large (ap-south-1)", { x: M + 0.25, y: 1.62, w: 4.2, h: 0.4, fontSize: 15, bold: true, color: SLATE });
  card(s, M + 0.3, 2.15, 4.0, 1.4, WHITE, { line: NAVY });
  T(s, "Locust load generator", { x: M + 0.5, y: 2.25, w: 3.6, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, "steady · spiky · seasonal, seeded", { x: M + 0.5, y: 2.7, w: 3.6, h: 0.7, fontSize: 15, color: MUTED });
  card(s, M + 0.3, 3.85, 4.0, 1.75, AMBER_L, { line: AMBER });
  T(s, "Controller (every minute)", { x: M + 0.5, y: 3.95, w: 3.6, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, "C1: none · C2: Prophet yhat · C3: Prophet + 4 layers", { x: M + 0.5, y: 4.4, w: 3.6, h: 1.1, fontSize: 15, color: INK });
  // Lambda
  card(s, 6.6, 1.5, 2.9, 1.6, NAVY);
  T(s, "AWS Lambda", { x: 6.8, y: 1.62, w: 2.5, h: 0.45, fontSize: 19, bold: true, color: WHITE });
  T(s, "sandbox-lambda · alias prod · 128 MB", { x: 6.8, y: 2.08, w: 2.5, h: 0.9, fontSize: 14, color: ICE });
  // CloudWatch
  card(s, 10.1, 1.5, 2.63, 1.6, ICE_L, { line: ICE });
  T(s, "CloudWatch", { x: 10.3, y: 1.62, w: 2.3, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, "Invocations, concurrency, PC metrics (~3 min late)", { x: 10.3, y: 2.08, w: 2.3, h: 0.95, fontSize: 14, color: MUTED });
  // PC
  card(s, 6.6, 4.0, 2.9, 1.5, AMBER);
  T(s, "Provisioned Concurrency", { x: 6.8, y: 4.1, w: 2.5, h: 0.75, fontSize: 18, bold: true, color: NAVY });
  T(s, "ready ~84 s after a raise", { x: 6.8, y: 4.85, w: 2.5, h: 0.5, fontSize: 14, color: NAVY });
  // S3 + analysis
  card(s, 10.1, 4.0, 2.63, 1.5, GREY_L, { line: "C9D2DC" });
  T(s, "S3 → analysis", { x: 10.3, y: 4.1, w: 2.3, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, "request + decision logs, dashboard", { x: 10.3, y: 4.55, w: 2.3, h: 0.8, fontSize: 14, color: MUTED });
  arrow(s, M + 4.3, 2.55, 6.6, 2.55, NAVY, "invoke (IAM-signed)");
  arrow(s, 9.5, 2.3, 10.1, 2.3, NAVY);
  s.addShape(pres.shapes.LINE, { x: 11.4, y: 3.1, w: 0.001, h: 0.45, line: { color: NAVY, width: 2 } });
  s.addShape(pres.shapes.LINE, { x: M + 4.3, y: 3.55, w: 11.4 - (M + 4.3), h: 0.001, line: { color: NAVY, width: 2 } });
  arrow(s, M + 4.3, 3.55, M + 4.3, 3.85, NAVY);
  T(s, "read every minute", { x: 8.0, y: 3.15, w: 2.2, h: 0.36, fontSize: 13, color: MUTED, align: "center" });
  arrow(s, M + 4.3, 4.75, 6.6, 4.75, AMBER_D, "set PC");
  arrow(s, 8.05, 4.0, 8.05, 3.1, AMBER_D);
  s.addShape(pres.shapes.LINE, { x: M + 2.3, y: 5.9, w: 0.001, h: 0.45, line: { color: SLATE, width: 2 } });
  s.addShape(pres.shapes.LINE, { x: M + 2.3, y: 6.35, w: 11.4 - (M + 2.3), h: 0.001, line: { color: SLATE, width: 2 } });
  arrow(s, 11.4, 6.35, 11.4, 5.5, SLATE);
  T(s, "logs", { x: 8.0, y: 6.38, w: 1.5, h: 0.32, fontSize: 13, color: MUTED, align: "center" });
}

// ---------------------------------------------------------------- 11 Controller loop
{
  const s = slide("Methodology", "Every minute: forecast → environments → PC",
    "This answers the supervisor's two questions. Windowing: Prophet is refitted every minute on the newest 60 complete minutes; it never sees data newer than now minus three minutes, so nothing from the future leaks in. Thresholds: forecast requests per second are converted to environments with a linear fit of measured concurrency against request rate from warm-up runs, multiplied by a margin that covers 95% of observed minutes. Spiky traffic uses its own fit.");
  const steps = [
    ["Read", "CloudWatch up to now − 3 min"],
    ["Refit", "Prophet on the newest 60 min"],
    ["Forecast", "the minutes this decision covers (now + 2 min →)"],
    ["Convert", "req/s → environments (capacity model)"],
    ["Set PC", "raise only once the last raise is READY"],
  ];
  steps.forEach(([h, b], i) => {
    const x = M + i * 2.46;
    card(s, x, 1.5, 2.24, 2.2, i === 3 ? AMBER_L : ICE_L);
    num(s, x + 0.25, 1.7, i + 1, i === 3 ? AMBER : NAVY, i === 3 ? NAVY : WHITE, 0.46);
    T(s, h, { x: x + 0.85, y: 1.7, w: 1.3, h: 0.46, fontSize: 20, bold: true, color: NAVY, valign: "middle" });
    T(s, b, { x: x + 0.25, y: 2.35, w: 1.85, h: 1.25, fontSize: 16, color: INK });
    if (i < 4) arrow(s, x + 2.24, 2.6, x + 2.46, 2.6, SLATE);
  });
  card(s, M, 4.05, 5.9, 2.65, WHITE, { line: "D5DCE3" });
  T(s, "How data enters Prophet", { x: M + 0.3, y: 4.2, w: 5.3, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, [
    { text: "Sliding 60-min window, refitted every minute", options: { bullet: true, breakLine: true } },
    { text: "Newest data is 3 min old (CloudWatch delay), so the forecast starts 3 min back", options: { bullet: true, breakLine: true } },
    { text: "No future data: Layer 1's regressor is lagged ≥ the forecast horizon (9 min)", options: { bullet: true } },
  ], { x: M + 0.3, y: 4.7, w: 5.35, h: 1.9, fontSize: 16, paraSpaceAfter: 6 });
  card(s, 6.83, 4.05, 5.9, 2.65, WHITE, { line: "D5DCE3" });
  T(s, "How a forecast becomes a PC number", { x: 7.13, y: 4.2, w: 5.3, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, "PC = ⌈ (a + b × req/s) × h ⌉", { x: 7.13, y: 4.72, w: 5.3, h: 0.55, fontSize: 24, bold: true, color: AMBER_D });
  T(s, [
    { text: "a, b: linear fit of measured concurrency vs request rate on warm-up runs (R² = 0.86)", options: { bullet: true, breakLine: true } },
    { text: "h = 1.26: margin covering 95% of observed minutes (spiky: own fit, h = 1.44)", options: { bullet: true } },
  ], { x: 7.13, y: 5.35, w: 5.35, h: 1.3, fontSize: 15, paraSpaceAfter: 6 });
}

// ---------------------------------------------------------------- 12 Layers
{
  const s = slide("Methodology", "C3: four enhancement layers on top of Prophet",
    "Each layer and why it exists. Layer 2 is the one that matters in the results. Layer 3 detects spikes correctly but too late: about six minutes after a burst begins (1 min decision + 3 min CloudWatch delay + 2 min PC ready), while spikes last 1 to 2 minutes. Layer 4's first version made things worse, so version 2 restarts only on upward drift.");
  const L = [
    ["L1", "CloudWatch regressor", "Concurrency fed to Prophet, lagged 9 min so no future data is needed", "Small effect"],
    ["L2", "Scale to yhat_upper", "Provision for the top of the uncertainty band, not the point forecast", "Main gain"],
    ["L3", "Z-score override", "Residual > 2σ → emergency raise, overriding the forecast", "Fires ~6 min late"],
    ["L4", "Adaptive window", "Forecast biased upward for most of 10 min → restart the training window", "v2 fixed v1"],
  ];
  L.forEach(([k, h, b, r], i) => {
    const x = M + (i % 2) * 6.2, y = 1.5 + Math.floor(i / 2) * 2.65;
    const main = i === 1;
    card(s, x, y, 5.9, 2.35, main ? AMBER_L : ICE_L);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.3, y: y + 0.3, w: 0.8, h: 0.55, rectRadius: 0.1,
      fill: { color: main ? AMBER : NAVY }, line: { type: "none" } });
    T(s, k, { x: x + 0.3, y: y + 0.3, w: 0.8, h: 0.55, fontSize: 20, bold: true, color: main ? NAVY : WHITE, align: "center", valign: "middle" });
    T(s, h, { x: x + 1.3, y: y + 0.3, w: 4.4, h: 0.55, fontSize: 22, bold: true, color: NAVY, valign: "middle" });
    T(s, b, { x: x + 0.3, y: y + 1.0, w: 5.3, h: 0.85, fontSize: 17, color: INK });
    T(s, "Result: " + r, { x: x + 0.3, y: y + 1.85, w: 5.3, h: 0.4, fontSize: 15, bold: true, color: main ? AMBER_D : SLATE });
  });
}

// ---------------------------------------------------------------- 13 Research data
{
  const tr = JSON.parse(fs.readFileSync(path.join(__dirname, "traffic.json")));
  const s = slide("Methodology", "Research data: self-generated, live traffic",
    "There is no public dataset for this problem, so all data is generated: Locust on EC2 drives the function and CloudWatch records it. The chart shows the three traffic patterns as measured in the C1 runs. The first 63 minutes are a warm-up with no PC in any condition: Prophet needs 60 minutes of data, and it gives a within-run control.");
  s.addImage({ path: path.join(__dirname, "chart_traffic.png"), x: M, y: 1.45, w: 7.7, h: 4.9 });
  T(s, "Measured request rate in the C1 runs (CloudWatch, per minute). Minutes 0–63: warm-up, no PC in any condition.",
    { x: M, y: 6.4, w: 7.7, h: 0.5, fontSize: 12, color: MUTED });
  const facts = [
    ["155 min", "per run; controller in charge minutes 65–155"],
    ["1.2–1.9 M", "requests per run in the controller period"],
    ["Seed 7", "identical traffic in C1, C2, C3 (spiky also seed 9)"],
    ["+10% / +20%", "noise and drift added to every pattern"],
  ];
  facts.forEach(([b, t], i) => {
    const y = 1.5 + i * 1.22;
    card(s, 8.65, y, 4.08, 1.05, i % 2 ? ICE_L : AMBER_L);
    T(s, b, { x: 8.9, y: y + 0.08, w: 3.7, h: 0.45, fontSize: 22, bold: true, color: NAVY });
    T(s, t, { x: 8.9, y: y + 0.52, w: 3.7, h: 0.5, fontSize: 14, color: INK });
  });
}

// ---------------------------------------------------------------- 14 Tools
{
  const s = slide("Methodology", "Tools and technologies",
    "Group by role. Locust was chosen over k6 because the load profiles and the controller are both Python.");
  const groups = [
    ["Forecasting", ["Python 3", "Prophet", "pandas, NumPy"]],
    ["Load generation", ["Locust (2 processes)", "EC2 c7i-flex.large"]],
    ["Cloud platform", ["AWS Lambda", "Provisioned Concurrency API (boto3)", "CloudWatch", "S3"]],
    ["Infrastructure", ["Terraform", "IAM-signed Function URL / invoke"]],
    ["Analysis and demo", ["matplotlib (thesis figures)", "Streamlit + Plotly (dashboard)"]],
  ];
  groups.forEach(([h, items], i) => {
    const x = M + (i % 3) * 4.1, y = 1.5 + Math.floor(i / 3) * 2.7;
    card(s, x, y, 3.85, 2.45, i === 2 ? AMBER_L : ICE_L);
    T(s, h, { x: x + 0.3, y: y + 0.22, w: 3.3, h: 0.45, fontSize: 20, bold: true, color: NAVY });
    T(s, items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })),
      { x: x + 0.3, y: y + 0.75, w: 3.35, h: 1.6, fontSize: 17, paraSpaceAfter: 4 });
  });
  card(s, M + 2 * 4.1, 1.5 + 2.7, 3.85, 2.45, NAVY);
  T(s, "Region", { x: M + 2 * 4.1 + 0.3, y: 4.42, w: 3.3, h: 0.45, fontSize: 20, bold: true, color: AMBER });
  T(s, "ap-south-1 (Mumbai) for every component; costs at Mumbai list prices",
    { x: M + 2 * 4.1 + 0.3, y: 4.95, w: 3.3, h: 1.4, fontSize: 17, color: WHITE });
}

// ---------------------------------------------------------------- 15 Validation
{
  const s = slide("Methodology", "Validation techniques",
    "How I know the numbers are trustworthy. Point out that every layer was replayed offline on recorded data first, and the live result matched the replay each time.");
  const v = [
    ["Pipeline first", "Validated on sandbox-lambda: cold and warm starts confirmed, PC ramp-up measured (84 s)"],
    ["Identical traffic", "Seeded load profiles: C1, C2 and C3 see the same requests"],
    ["Within-run control", "Minutes 0–63 have no PC in any condition; differences there are session noise"],
    ["Replay before live", "Each layer replayed offline on recorded data; live results matched the replay"],
    ["No data leakage", "CloudWatch delay and regressor lag ≥ forecast horizon, enforced in code"],
    ["Honest metric", "Felt cold start = response > 1 s; the cold_start flag also counts PC inits"],
  ];
  v.forEach(([h, b], i) => {
    const x = M + (i % 2) * 6.2, y = 1.5 + Math.floor(i / 2) * 1.75;
    card(s, x, y, 5.9, 1.55, i % 3 === 0 ? AMBER_L : ICE_L);
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: y + 0.3, w: 0.45, h: 0.45, fill: { color: GREEN }, line: { type: "none" } });
    T(s, "✓", { x: x + 0.3, y: y + 0.3, w: 0.45, h: 0.45, fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle" });
    T(s, h, { x: x + 0.95, y: y + 0.25, w: 4.7, h: 0.45, fontSize: 20, bold: true, color: NAVY });
    T(s, b, { x: x + 0.95, y: y + 0.72, w: 4.75, h: 0.8, fontSize: 15, color: INK });
  });
}

// ---------------------------------------------------------------- 16 Results: cold starts
{
  const s = slide("Experiments and results", "C3 roughly halves felt cold starts on spiky traffic",
    "Spiky seed 7: C1 386, C2 406, C3 206, all over minutes 65 to 155. C2 is no better than reactive: the point forecast smooths over short spikes. A repeat reactive run on seed 7 had 304, so against that run the cut is 32 percent; both reactive runs are reported. On a second seed C3 cut 119 to 53. Excluding the handover spike at minute 65, which no condition could cover, seed 7 goes 310 to 129. Steady and seasonal had almost nothing to fix.");
  s.addImage({ path: path.join(__dirname, "chart_cold.png"), x: M, y: 1.45, w: 6.6, h: 4.9 });
  const st = [["−47%", "spiky, seed 7 (386 → 206)\nRepeat C1 run (304): −32%"], ["−55%", "spiky, seed 9 (119 → 53)"]];
  st.forEach(([b, t], i) => {
    const y = 1.5 + i * 1.75;
    card(s, 7.6, y, 5.13, 1.55, AMBER_L);
    T(s, b, { x: 7.9, y: y + 0.1, w: 2.2, h: 1.3, fontSize: 48, bold: true, color: NAVY, valign: "middle" });
    T(s, t, { x: 10.1, y: y + 0.1, w: 2.5, h: 1.3, fontSize: 17, color: INK, valign: "middle" });
  });
  card(s, 7.6, 5.0, 5.13, 1.35, ICE_L);
  T(s, "Steady and seasonal: ≤ 8 felt cold starts in every condition, so little to improve.",
    { x: 7.9, y: 5.0, w: 4.6, h: 1.35, fontSize: 17, color: INK, valign: "middle" });
}

// ---------------------------------------------------------------- 17 Results: 3x3 table
{
  const s = slide("Experiments and results", "Full 3 × 3: the gain is spiky-only, and costs +75%",
    "Felt cold starts and cost per million requests over minutes 65 to 155, at ap-south-1 list prices. On steady and seasonal traffic, proactive PC adds 16 to 20 percent cost and does not reduce felt cold starts.");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, align: "center" } });
  const c = (t, o = {}) => ({ text: t, options: { align: "center", ...o } });
  const hi = { bold: true, color: NAVY, fill: { color: AMBER_L } };
  s.addTable([
    [hdr(""), hdr("Felt cold starts: C1"), hdr("C2"), hdr("C3"), hdr("Cost vs C1: C2"), hdr("C3")],
    [{ text: "Steady", options: { bold: true } }, c("1"), c("0"), c("0"), c("+17%"), c("+20%")],
    [{ text: "Spiky (seed 7)", options: { bold: true } }, c("386"), c("406"), c("206", hi), c("+27%"), c("+75%", hi)],
    [{ text: "Spiky (seed 9)", options: { bold: true } }, c("119"), c("—"), c("53", hi), c("—"), c("+75%", hi)],
    [{ text: "Seasonal", options: { bold: true } }, c("3"), c("8"), c("6"), c("+16%"), c("+19%")],
  ], { x: M, y: 1.6, w: W - 2 * M, colW: [2.53, 2.2, 1.6, 1.6, 2.2, 2.0], fontSize: 20, color: INK, fontFace: "Calibri",
       border: { type: "solid", color: "D5DCE3", pt: 1 }, rowH: 0.75, valign: "middle", margin: 0.1 });
  T(s, "Minutes 65–155 (controller in charge). Cost per request at ap-south-1 list prices, 128 MB, x86. C1 ≈ $0.21 per million requests.",
    { x: M, y: 5.5, w: W - 2 * M, h: 0.4, fontSize: 14, color: MUTED });
  T(s, "Proactive PC only pays off where bursts arrive after quiet gaps.", { x: M, y: 6.0, w: W - 2 * M, h: 0.5, fontSize: 20, bold: true, color: NAVY });
}

// ---------------------------------------------------------------- 18 Results: latency
{
  const s = slide("Experiments and results", "Tail latency: P95 / P99 unchanged, far tail cut at spike onsets",
    "Over the whole controller period, felt cold starts are about 0.02 percent of requests: 386 of 1.84 million. P99 is set by the slowest one percent, about 18,000 requests, so even removing every cold start could not move P95 or P99. Cold starts concentrate in the first seconds of each spike. There, on seed 7, P99.9 fell from 3.2 seconds with reactive scaling to 0.7 seconds with C3. On seed 9 the reactive run had fewer onset cold starts, so P99.9 was already 614 ms and the gain is small. This onset window is a secondary analysis, chosen after the main results, with the same 30-second window for every condition. On seed 7, P95 inside spikes first looked higher with PC. A repeat reactive run with no PC gave 104 ms inside spikes, the same as C3, so that was session-to-session noise, not PC. The onset result repeated: 3.1 seconds again for reactive.");
  s.addImage({ path: path.join(__dirname, "chart_onset.png"), x: M, y: 1.45, w: 7.2, h: 4.9 });
  const pts = [
    ["0.02%", "of requests are felt cold starts: too few to move P95 / P99"],
    ["−77%", "P99.9 at spike onsets, seed 7 (3.2 s → 0.7 s); seed 9: −8%"],
  ];
  pts.forEach(([b, t], i) => {
    const y = 1.5 + i * 2.0;
    card(s, 8.2, y, 4.53, 1.8, i ? AMBER_L : ICE_L);
    T(s, b, { x: 8.5, y: y + 0.15, w: 4.0, h: 0.7, fontSize: 36, bold: true, color: NAVY });
    T(s, t, { x: 8.5, y: y + 0.9, w: 4.0, h: 0.85, fontSize: 16, color: INK });
  });
  T(s, "Secondary analysis: the same 30 s window for every condition.", { x: 8.2, y: 5.6, w: 4.53, h: 0.7, fontSize: 15, italic: true, color: NAVY });
}

// ---------------------------------------------------------------- 19 Results: ablation
{
  const s = slide("Experiments and results", "Scaling to yhat_upper does most of the work",
    "Ablation on spiky seed 7, excluding the handover spike. Layer 2 alone takes felt cold starts from 310 to 144. Adding Layer 3, then Layers 1 and 4, changes little: 142 and 129 are within session-to-session noise.");
  s.addImage({ path: path.join(__dirname, "chart_ablation.png"), x: M, y: 1.45, w: 7.6, h: 4.9 });
  card(s, 8.6, 1.5, 4.13, 2.2, AMBER_L);
  T(s, "−54%", { x: 8.9, y: 1.6, w: 3.6, h: 0.9, fontSize: 48, bold: true, color: NAVY });
  T(s, "from Layer 2 alone (310 → 144)", { x: 8.9, y: 2.55, w: 3.6, h: 0.9, fontSize: 17, color: INK });
  card(s, 8.6, 3.95, 4.13, 2.4, ICE_L);
  T(s, "Why", { x: 8.9, y: 4.1, w: 3.6, h: 0.4, fontSize: 19, bold: true, color: NAVY });
  T(s, "Prophet's band is wide on spiky data, so yhat_upper keeps PC near the spike peak. Layer 3 reacts ~6 min late; spikes last 1–2 min.",
    { x: 8.9, y: 4.55, w: 3.6, h: 1.75, fontSize: 16, color: INK });
}

// ---------------------------------------------------------------- 20 Demonstration
{
  const s = slide("Demonstration", "Demonstration",
    "Switch to the dashboard. 1: replay the spiky C3 run, compared with C1. Show the warm-up, the handover at minute 65, a spike at minute 82 and the idle PC between spikes at minute 71. Read one decision explanation aloud. 2: the environments view, C3 against C1 at the same minute. 3: live tab, set PC to 5 and watch IN_PROGRESS change to READY in about 84 s, then reset PC to 0. Backup: the screen recording.");
  s.addImage({ path: path.join(__dirname, "env_c3.png"), x: M, y: 1.45, w: 6.2, h: 6.2 * 500 / 1240 });
  s.addImage({ path: path.join(__dirname, "env_c1.png"), x: M, y: 4.15, w: 6.2, h: 6.2 * 500 / 1240 });
  const d = [
    ["Replay a real run", "Spiky C3 vs C1, minute by minute: traffic vs forecast, PC decisions and the reason for each"],
    ["Environments view", "Same minute, both strategies: warm PC (amber), new environments = cold starts (red)"],
    ["Live on AWS", "Raise PC on sandbox-lambda, watch IN_PROGRESS → READY (~84 s), reset to 0"],
  ];
  d.forEach(([h, b], i) => {
    const y = 1.5 + i * 1.75;
    card(s, 7.3, y, 5.43, 1.55, i === 2 ? AMBER_L : ICE_L);
    num(s, 7.55, y + 0.25, i + 1, i === 2 ? AMBER : NAVY, i === 2 ? NAVY : WHITE, 0.5);
    T(s, h, { x: 8.25, y: y + 0.22, w: 4.3, h: 0.5, fontSize: 20, bold: true, color: NAVY });
    T(s, b, { x: 8.25, y: y + 0.72, w: 4.35, h: 0.8, fontSize: 15, color: INK });
  });
  T(s, "Minute 82 of the spiky run: C3 (top) vs C1 (bottom)", { x: M, y: 6.55, w: 6.2, h: 0.35, fontSize: 12, color: MUTED });
}

// ---------------------------------------------------------------- 21 Discussion
{
  const s = slide("Discussion and conclusion", "Discussion: what the results mean",
    "Four points. Keep each to one or two sentences when speaking.");
  const p = [
    ["Proactive scaling pays off only for sudden bursts", "Lambda's own scaling keeps steady and seasonal traffic warm. Gains came at spikes after 15–31 min gaps."],
    ["A point forecast is not enough", "yhat smooths over short spikes, so C2 never provisioned enough for them."],
    ["Cold starts live in the far tail", "0.02% of requests: they set P99.9 at spike onsets, not P95 / P99. That is where C3 helps."],
    ["Platform timing sets the limit", "Metrics 3 min late + PC ready in ~2 min: bursts shorter than that cannot be reacted to, only anticipated."],
  ];
  p.forEach(([h, b], i) => {
    const x = M + (i % 2) * 6.2, y = 1.5 + Math.floor(i / 2) * 2.65;
    card(s, x, y, 5.9, 2.35, i === 2 ? AMBER_L : ICE_L);
    num(s, x + 0.3, y + 0.3, i + 1, i === 2 ? AMBER : NAVY, i === 2 ? NAVY : WHITE, 0.5);
    T(s, h, { x: x + 1.0, y: y + 0.25, w: 4.7, h: 0.9, fontSize: 20, bold: true, color: NAVY });
    T(s, b, { x: x + 0.3, y: y + 1.2, w: 5.3, h: 1.05, fontSize: 16, color: INK });
  });
}

// ---------------------------------------------------------------- 22 Conclusion
{
  const s = slide("Discussion and conclusion", "Conclusion and future work",
    "Answer the research question directly: yes for spiky traffic, with a cost; no for steady and seasonal. Tail latency: P95 and P99 unchanged, but the far tail at spike onsets fell sharply on seed 7. Then limitations and what comes next.");
  T(s, "Answer to the research question", { x: M, y: 1.45, w: 6, h: 0.45, fontSize: 20, bold: true, color: NAVY });
  const a = [
    ["Spiky", "Yes: −32 to −55% felt cold starts, at +75% cost", AMBER_L],
    ["Steady / seasonal", "No: nothing to fix; +16 to 20% cost", ICE_L],
    ["Tail latency", "P95 / P99 unchanged; P99.9 at spike onsets −77% (seed 7)", ICE_L],
  ];
  a.forEach(([h, b, f], i) => {
    const y = 2.0 + i * 1.3;
    card(s, M, y, 6.0, 1.1, f);
    T(s, h, { x: M + 0.3, y, w: 2.3, h: 1.1, fontSize: 19, bold: true, color: NAVY, valign: "middle" });
    T(s, b, { x: M + 2.7, y, w: 3.15, h: 1.1, fontSize: 17, color: INK, valign: "middle" });
  });
  card(s, 7.0, 1.45, 5.73, 2.4, GREY_L);
  T(s, "Limitations", { x: 7.3, y: 1.6, w: 5.2, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, [
    { text: "One run per cell (spiky: two seeds, C1 seed 7 twice)", options: { bullet: true, breakLine: true } },
    { text: "Session noise: P95 in spikes varies ~40 ms", options: { bullet: true, breakLine: true } },
    { text: "Test function with simulated 3 s init, synthetic traffic", options: { bullet: true } },
  ], { x: 7.3, y: 2.1, w: 5.2, h: 1.6, fontSize: 16, paraSpaceAfter: 6 });
  card(s, 7.0, 4.05, 5.73, 2.55, NAVY);
  T(s, "Next", { x: 7.3, y: 4.2, w: 5.2, h: 0.45, fontSize: 19, bold: true, color: AMBER });
  T(s, [
    { text: "Repeat runs per cell to size session noise", options: { bullet: true, breakLine: true } },
    { text: "Real application (snip-infra)", options: { bullet: true, breakLine: true } },
    { text: "Future work: Cloud Run, Azure Functions", options: { bullet: true } },
  ], { x: 7.3, y: 4.7, w: 5.2, h: 1.8, fontSize: 16, color: WHITE, paraSpaceAfter: 6 });
}

// ---------------------------------------------------------------- 23 References
{
  const s = slide("Discussion and conclusion", "References",
    "Complete every entry from your thesis bibliography before presenting.");
  const refs = [
    "[1] E. Jonas et al., “Cloud programming simplified: A Berkeley view on serverless computing,” arXiv:1902.03383, 2019.",
    "[2] Golec et al., [complete from bibliography].",
    "[3] Alharthi et al., [complete from bibliography].",
    "[4] Garí et al., [complete from bibliography].",
    "[5] Guruge and Priyadarshana, Frontiers in Computer Science, 2025, doi: 10.3389/fcomp.2025.1509165. [complete title]",
    "[6] Joshi et al., [complete from bibliography].",
    "[7] S. J. Taylor and B. Letham, “Forecasting at scale,” The American Statistician, vol. 72, no. 1, pp. 37–45, 2018.",
    "[8] Rossi et al., [complete from bibliography].",
  ];
  T(s, refs.map((r, i) => ({ text: r, options: { breakLine: i < refs.length - 1 } })),
    { x: M, y: 1.5, w: W - 2 * M, h: 5.2, fontSize: 16, paraSpaceAfter: 9 });
}

// ---------------------------------------------------------------- 24 Thanks
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Discussion and conclusion" });
  T(s, "Thank you", { x: M, y: 2.2, w: 8, h: 1.2, fontSize: 54, bold: true, color: WHITE });
  T(s, "Questions", { x: M, y: 3.4, w: 8, h: 0.8, fontSize: 30, color: AMBER });
  T(s, "github.com/maneeshaYasinth/prophet-serverless-scaling", { x: M, y: 5.2, w: 8, h: 0.5, fontSize: 16, color: ICE });
  for (let i = 0; i < 12; i++) {
    const x = 9.6 + (i % 4) * 0.6, y = 2.2 + Math.floor(i / 4) * 0.6;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 0.42, h: 0.42, rectRadius: 0.06, fill: { color: i === 5 ? RED : AMBER }, line: { type: "none" } });
  }
  s.addNotes("Likely questions: Doesn't AWS already do predictive scaling for Lambda? (Target tracking is reactive; scheduled scaling is manual and does not learn.) Why is C3 75% more expensive? Why did P95 get worse inside spikes? (It did not: a repeat C1 run with no PC gave 104 ms, same as C3; the first C1 run was low by chance.) Why Locust, not k6?");
}

(async () => {
  const out = path.join(__dirname, "PP2_deck.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
