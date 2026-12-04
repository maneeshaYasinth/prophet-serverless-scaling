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
    { text: "The unlucky users wait seconds instead of milliseconds. This shows up in tail latency: how slow the slowest 5% (P95) or 1% (P99) of requests are.", options: { bullet: true, breakLine: true } },
    { text: "AWS's fix, Provisioned Concurrency, keeps copies ready in advance, but someone has to decide how many, and when.", options: { bullet: true } },
  ], { x: M, y: 4.6, w: W - 2 * M, h: 1.8, fontSize: 20, paraSpaceAfter: 10 });
}

// ---------------------------------------------------------------- 2b The idea (analogy)
{
  const s = slide("Introduction", "The idea in one picture: staff up before the rush",
    "Use the cafe analogy for a non-technical panel. Reactive scaling is calling in extra staff once the queue is already out the door: the first customers wait. Proactive scaling looks at past days, predicts the lunch rush, and has staff ready at 11:55. In this project the customers are requests, the staff are Lambda execution environments, and the prediction comes from Prophet.");
  const cols = [
    ["Reactive (AWS today)", "Queue forms → extra staff called in → first customers wait", ICE_L, "cold",
     "Lambda: requests arrive → new environments start → first requests wait ~3 s (cold start)"],
    ["Proactive (this project)", "Predict the lunch rush → staff ready before it starts → far fewer people wait", AMBER_L, "busy",
     "Lambda: Prophet forecasts traffic → environments created in advance → fewer cold starts"],
  ];
  cols.forEach(([h, cafe, fill, k, lam], i) => {
    const x = M + i * 6.2;
    card(s, x, 1.5, 5.9, 4.9, fill);
    T(s, h, { x: x + 0.35, y: 1.75, w: 5.2, h: 0.55, fontSize: 24, bold: true, color: NAVY });
    for (let j = 0; j < 6; j++) env(s, x + 0.35 + j * 0.5, 2.55, k === "cold" ? (j < 3 ? "warm" : "cold") : "busy", 0.36);
    T(s, "In a café", { x: x + 0.35, y: 3.2, w: 5.2, h: 0.4, fontSize: 16, bold: true, color: SLATE });
    T(s, cafe, { x: x + 0.35, y: 3.6, w: 5.2, h: 1.0, fontSize: 19, color: INK });
    T(s, "On AWS Lambda", { x: x + 0.35, y: 4.65, w: 5.2, h: 0.4, fontSize: 16, bold: true, color: SLATE });
    T(s, lam, { x: x + 0.35, y: 5.05, w: 5.2, h: 1.2, fontSize: 17, color: INK });
  });
}

// ---------------------------------------------------------------- 3 Background
{
  const s = slide("Introduction", "Background: four concepts this work builds on",
    "Keep this quick. The key link: Provisioned Concurrency takes about 84 s to become ready and costs money while allocated, so it has to be set before the demand arrives. That is a forecasting problem.");
  const cards = [
    ["Execution environment", "One running copy of the function. Serves one request at a time; 100 requests at once need 100 environments.", "warm"],
    ["Cold start", "A brand-new environment must start up before it can serve: the first request waits (~3 s in this test function).", "cold"],
    ["Provisioned Concurrency (PC)", "Environments created in advance and kept ready. Takes ~84 s to set up (measured), and costs money while it exists.", "busy"],
    ["Prophet [7]", "A forecasting tool from Meta: learns the trend and repeating patterns in past traffic. Gives a best guess and a likely highest value.", null],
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
  const s = slide("Introduction", "Problem: AWS does not forecast for Lambda",
    "AWS offers predictive scaling for EC2 and ECS but not for Lambda. For Lambda, target tracking waits for load (about three minutes of sustained load, three CloudWatch data points), and scheduled scaling is set by hand and never learns. Sources: the AWS Lambda guide on provisioned concurrency (3 minutes, 3 data points) and the Application Auto Scaling page for Lambda, which lists only target tracking and scheduled scaling. Most forecasting autoscalers target Kubernetes and VMs. Two 2025 papers forecast for Lambda; the research gap slide says how this work differs.");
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
  T(s, "Research on Lambda is limited", { x: 7.8, y: 1.65, w: 4.7, h: 0.45, fontSize: 20, bold: true, color: NAVY });
  T(s, [
    { text: "Most forecasting autoscalers target Kubernetes and VMs [5], with long histories to train on.", options: { bullet: true, breakLine: true } },
    { text: "Two 2025 studies forecast for Lambda [11] [12]. This work adds three traffic patterns and cost.", options: { bullet: true } },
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
    ["Forecasting-based scaling", "[5] [6] [11] [12]", "Predict load, provision ahead: on Kubernetes [5] and, recently, on Lambda [11] [12]."],
    ["Forecasting model", "[7]", "Prophet: decomposable trend + seasonality with uncertainty intervals."],
  ];
  strands.forEach(([h, r, b], i) => {
    const x = M + i * 3.08;
    card(s, x, 1.6, 2.85, 4.2, i === 2 ? AMBER_L : ICE_L);
    T(s, r, { x: x + 0.3, y: 1.9, w: 2.3, h: 0.5, fontSize: 22, bold: true, color: i === 2 ? AMBER_D : SLATE });
    T(s, h, { x: x + 0.3, y: 2.5, w: 2.3, h: 1.0, fontSize: 21, bold: true, color: NAVY });
    T(s, b, { x: x + 0.3, y: 3.55, w: 2.3, h: 2.1, fontSize: 17, color: INK });
  });
  T(s, "Common thread: proactive scaling is mostly studied on long-lived servers, and only recently on Lambda.",
    { x: M, y: 6.05, w: W - 2 * M, h: 0.6, fontSize: 18, italic: true, color: NAVY });
}

// ---------------------------------------------------------------- 8 LR gap
{
  const s = slide("Literature review", "Research gap: when does forecasting help Lambda?",
    "Do not claim to be first. Kyrychenko et al. [11] forecast SQS queue metrics with DeepAR and step Lambda's provisioned concurrency up or down, reporting about 27 percent fewer cold starts for batch processing. Saravana Kumar and Samy [12] predict which invocations will be cold starts with a deep learning model and use provisioned concurrency (read the full paper; only the abstract was checked). This work differs in three ways: it retrains every minute on 60 minutes of live data, it sizes capacity from a measured equation and Prophet's upper bound, and it compares against a reactive baseline and plain Prophet on three traffic patterns, including cost and the cases where it does not help.");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY } } });
  const me = (t) => ({ text: t, options: { bold: true, color: NAVY, fill: { color: AMBER_L } } });
  s.addTable([
    [hdr("Approach"), hdr("Platform"), hdr("Scaling"), hdr("Learns from")],
    ["AWS target tracking", "Lambda PC", "Reactive: waits for load", "Nothing (rule)"],
    ["AWS scheduled scaling", "Lambda PC", "Manual schedule", "Nothing (set by hand)"],
    ["Guruge & Priyadarshana [5]", "Kubernetes", "Proactive: Prophet + LSTM", "Persistent cluster history"],
    ["Kyrychenko et al. [11]", "Lambda PC", "Proactive: DeepAR, fixed steps", "Queue (SQS) metrics"],
    [me("This work"), me("Lambda PC"), me("Proactive: Prophet + 4 layers"), me("Last 60 min of live traffic")],
  ], { x: M, y: 1.6, w: W - 2 * M, colW: [3.3, 2.0, 3.4, 3.43], fontSize: 18, color: INK, fontFace: "Calibri",
       border: { type: "solid", color: "D5DCE3", pt: 1 }, rowH: 0.62, valign: "middle", margin: 0.1 });
  card(s, M, 5.6, W - 2 * M, 1.15, ICE_L);
  T(s, [{ text: "Gap: ", options: { bold: true, color: NAVY } },
        { text: "we found no study that tests Lambda forecasting against reactive scaling across different traffic patterns, showing both where it helps and what it costs." }],
    { x: M + 0.35, y: 5.6, w: W - 2 * M - 0.7, h: 1.15, fontSize: 19, valign: "middle" });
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
  const s = slide("Methodology", "Every minute: predict, then get ready",
    "This answers the supervisor's two questions. The equation, for steady and seasonal traffic: PC = (0.17 + 0.053 x requests per second) x 1.26, rounded up. Worked example: 300 requests per second gives (0.17 + 15.9) x 1.26 = 20.2, so 21 environments. The 0.17 and 0.053 come from a straight-line fit of measured concurrency against request rate (R squared 0.86). The 1.26 margin covers 95 percent of the measured minutes. Spiky traffic: PC = (-1.91 + 0.090 x requests per second) x 1.44 (R squared 0.81). C2 and C3 use the same equation; C2 feeds in the average forecast, C3 the likely highest. Windowing: Prophet is refitted every minute on the newest 60 complete minutes; it never sees data newer than now minus three minutes, so nothing from the future leaks in. Thresholds: forecast requests per second are converted to environments with a linear fit of measured concurrency against request rate from warm-up runs, multiplied by a margin that covers 95% of observed minutes. Spiky traffic uses its own fit.");
  const steps = [
    ["Read", "the latest traffic numbers from AWS"],
    ["Learn", "retrain Prophet on the last 60 minutes"],
    ["Predict", "traffic 2–5 minutes from now"],
    ["Convert", "requests → number of environments"],
    ["Set PC", "ask AWS to have them ready"],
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
  T(s, "What Prophet sees", { x: M + 0.3, y: 4.2, w: 5.3, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, [
    { text: "Learns from the last 60 minutes only, retrained every minute", options: { bullet: true, breakLine: true } },
    { text: "Plans 2–5 min from now, because new capacity takes ~2 min; its newest data is ~4 min old", options: { bullet: true, breakLine: true } },
    { text: "Never uses data from the future (checked in code)", options: { bullet: true } },
  ], { x: M + 0.3, y: 4.7, w: 5.35, h: 1.9, fontSize: 16, paraSpaceAfter: 6 });
  card(s, 6.83, 4.05, 5.9, 2.65, WHITE, { line: "D5DCE3" });
  T(s, "From forecast to environments", { x: 7.13, y: 4.2, w: 5.3, h: 0.45, fontSize: 19, bold: true, color: NAVY });
  T(s, "PC = (0.17 + 0.053 × req/s) × 1.26", { x: 7.13, y: 4.7, w: 5.35, h: 0.45, fontSize: 22, bold: true, color: AMBER_D });
  T(s, [
    { text: "Example: 300 requests/s → 21 environments", options: { bullet: true, bold: true, breakLine: true } },
    { text: "0.17 and 0.053: fitted to our own measurements", options: { bullet: true, breakLine: true } },
    { text: "× 1.26: safety margin (spiky has its own values)", options: { bullet: true } },
  ], { x: 7.13, y: 5.3, w: 5.35, h: 1.3, fontSize: 16, paraSpaceAfter: 5 });
}

// ---------------------------------------------------------------- 11b Evidence for the equation
{
  const s = slide("Methodology", "Where the equation comes from: 188 measured minutes",
    "Each dot is one minute from two live runs on EC2 with no Provisioned Concurrency (16 and 18 October). Across is the request rate, up is the most environments Lambda used at once in that minute, both from CloudWatch. Why not a textbook formula? Little's law (request rate x duration) predicts about 1 environment, but CloudWatch measured 7 to 28, so I fitted the measurements instead. The solid line is a least-squares straight line, R squared 0.86. The dashed line multiplies it by 1.26, the value that puts 95 percent of these minutes under the line. Then I tested it on a third run it had never seen: it gave enough environments in 78 of 94 minutes, 83 percent, below the 95 percent target, because Lambda used more environments for the same traffic in that session. That is a limitation. The fit covers 80 to 400 requests per second; spiky traffic has its own fit, made the same way from 286 minutes.");
  s.addImage({ path: path.join(__dirname, "chart_equation.png"), x: M, y: 1.45, w: 7.2, h: 4.9 });
  const st = [
    ["Measure", "Sent 80–400 requests/s and recorded how many environments Lambda used"],
    ["Fit a line", "Best straight line through the dots: 0.17 + 0.053 × req/s (R² = 0.86)"],
    ["Add a margin", "× 1.26, so 95% of the measured minutes are covered"],
    ["Test on a new run", "Enough environments in 78 of 94 unseen minutes (83%)"],
  ];
  st.forEach(([h, b], i) => {
    const y = 1.5 + i * 1.25, last = i === 3;
    card(s, 8.1, y, 4.63, 1.1, last ? AMBER_L : ICE_L);
    num(s, 8.3, y + 0.3, i + 1, last ? AMBER : NAVY, last ? NAVY : WHITE, 0.5);
    T(s, h, { x: 9.0, y: y + 0.1, w: 3.6, h: 0.35, fontSize: 18, bold: true, color: NAVY });
    T(s, b, { x: 9.0, y: y + 0.46, w: 3.65, h: 0.6, fontSize: 14, color: INK });
  });
}

// ---------------------------------------------------------------- 12 Layers
{
  const s = slide("Methodology", "C3: four improvements on top of plain Prophet",
    "Each layer and why it exists. Technical names if asked: L1 = CloudWatch concurrency as an exogenous regressor, lagged 9 min; L2 = scale to yhat_upper; L3 = z-score of forecast residuals above 2 sigma; L4 = adaptive training window, restarted on upward drift. Layer 2 is the one that matters in the results. Layer 3 detects spikes correctly but too late: about six minutes after a burst begins (1 min decision + 3 min CloudWatch delay + 2 min PC ready), while spikes last 1 to 2 minutes. Layer 4's first version made things worse, so version 2 restarts only on upward drift.");
  const L = [
    ["L1", "Extra clue: current load", "Also gives Prophet the number of busy environments, not just request counts", "Small effect"],
    ["L2", "Plan for the high end", "Prepare for the likely highest traffic, not the average guess", "Main gain"],
    ["L3", "Alarm on surprises", "If traffic is far from the forecast, raise capacity immediately", "Too late for short spikes"],
    ["L4", "Forget outdated data", "When traffic changes for good, drop the older minutes and relearn", "No clear extra gain"],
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

// ---------------------------------------------------------------- 12b Why Prophet
{
  const s = slide("Methodology", "Why Prophet? Compared with a simpler model",
    "Supervisor question: with only 60 minutes of history, would a simpler statistical model do? I tested auto-ARIMA on exactly the same data and windows, choosing its settings automatically in every window. Error is measured 6 to 9 minutes after the newest data, which is 2 to 5 minutes from the moment of the decision, because the newest data is about 4 minutes old. Steady: about equal. Spiky: both miss the spikes, about 53 percent error each; that is why the anomaly alarm (Layer 3) exists. Seasonal: ARIMA's error is almost three times Prophet's, because a short-memory model drifts back to the average and cannot see the next rise coming, while Prophet's repeating-pattern part carries the cycle forward. Also beaten: seasonal naive (copy the value one cycle ago), 29 percent more error than Prophet. Limitation: one run per pattern; seasonal ARIMA not tested because 60 minutes holds only two cycles.");
  s.addImage({ path: path.join(__dirname, "chart_forecasters.png"), x: M, y: 1.45, w: 7.4, h: 4.9 });
  T(s, "Same data and same 60-minute windows for both models. Lower is better.", { x: M, y: 6.4, w: 7.4, h: 0.4, fontSize: 12, color: MUTED });
  card(s, 8.4, 1.5, 4.33, 2.2, AMBER_L);
  T(s, "⅓ of the error", { x: 8.7, y: 1.6, w: 3.9, h: 0.9, fontSize: 40, bold: true, color: NAVY });
  T(s, "of ARIMA on repeating (seasonal) traffic: 9% vs 26%", { x: 8.7, y: 2.55, w: 3.8, h: 1.0, fontSize: 17, color: INK });
  card(s, 8.4, 3.95, 4.33, 2.4, ICE_L);
  T(s, "Why", { x: 8.7, y: 4.1, w: 3.8, h: 0.4, fontSize: 19, bold: true, color: NAVY });
  T(s, "ARIMA only remembers the last few minutes, so it cannot see the next rise coming. Prophet learns the repeating pattern.",
    { x: 8.7, y: 4.55, w: 3.8, h: 1.75, fontSize: 16, color: INK });
}

// ---------------------------------------------------------------- 13 Research data
{
  const tr = JSON.parse(fs.readFileSync(path.join(__dirname, "traffic.json")));
  const s = slide("Methodology", "Research data: self-generated, live traffic",
    "Public traces such as Azure's record invocations but not how Lambda's concurrency and Provisioned Concurrency respond, so all data is generated: Locust on EC2 drives the function and CloudWatch records it. The chart shows the three traffic patterns as measured in the C1 runs. Why three patterns: [9] (Azure Functions) reports a constant baseline of about half of all invocations plus clear daily and weekly patterns. [10] (Alibaba Cloud) shows a gaming application jumping from 22 to 485 requests per second. The spikes here are milder: 5 times the base. Every pattern also has 10 percent noise and 20 percent drift. The first 63 minutes are a warm-up with no PC in any condition: Prophet needs 60 minutes of data, and it gives a within-run control.");
  s.addImage({ path: path.join(__dirname, "chart_traffic.png"), x: M, y: 1.45, w: 7.7, h: 4.9 });
  T(s, "Measured request rate in the C1 runs (CloudWatch, per minute). Minutes 0–63: warm-up, no PC in any condition.",
    { x: M, y: 6.4, w: 7.7, h: 0.5, fontSize: 12, color: MUTED });
  const facts = [
    ["155 min", "per run; controller in charge minutes 65–155"],
    ["1.2–1.9 M", "requests per run in the controller period"],
    ["Seed 7", "identical traffic in C1, C2, C3 (spiky also seed 9)"],
    ["3 patterns", "seen in real serverless traffic: steady and daily cycles [9], sudden spikes [10]"],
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
    ["No peeking at the future", "The model only ever trains on data that existed at decision time; checked in code"],
    ["Honest metric", "A cold start is counted when the user actually waited: any response slower than 1 s"],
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
  const s = slide("Experiments and results", "When traffic spikes, C3 cuts cold starts by 32–55%",
    "Spiky seed 7: C1 386, C2 406, C3 206, all over minutes 65 to 155. C2 is no better than reactive: the point forecast smooths over short spikes. A repeat reactive run on seed 7 had 304, so against that run the cut is 32 percent; both reactive runs are reported. On a second seed C3 cut 119 to 53. Excluding the handover spike at minute 65, which no condition could cover, seed 7 goes 310 to 129. Steady and seasonal had almost nothing to fix.");
  s.addImage({ path: path.join(__dirname, "chart_cold.png"), x: M, y: 1.45, w: 6.6, h: 4.9 });
  const st = [["−47%", "cold starts (386 → 206)\nRepeat C1 run (304): −32%"], ["−55%", "on a second, different\nspiky traffic run (119 → 53)"]];
  st.forEach(([b, t], i) => {
    const y = 1.5 + i * 1.75;
    card(s, 7.6, y, 5.13, 1.55, AMBER_L);
    T(s, b, { x: 7.9, y: y + 0.1, w: 2.2, h: 1.3, fontSize: 48, bold: true, color: NAVY, valign: "middle" });
    T(s, t, { x: 10.1, y: y + 0.1, w: 2.5, h: 1.3, fontSize: 17, color: INK, valign: "middle" });
  });
  card(s, 7.6, 5.0, 5.13, 1.35, ICE_L);
  T(s, "Steady and repeating traffic: almost no cold starts with any method, so nothing to improve.",
    { x: 7.9, y: 5.0, w: 4.6, h: 1.35, fontSize: 17, color: INK, valign: "middle" });
}

// ---------------------------------------------------------------- 17 Results: 3x3 table
{
  const s = slide("Experiments and results", "All 9 scenarios: it helps only with spikes, and costs more",
    "Felt cold starts and cost per million requests over minutes 65 to 155, at ap-south-1 list prices. On steady and seasonal traffic, proactive PC adds 16 to 20 percent cost and does not reduce felt cold starts.");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, align: "center" } });
  const c = (t, o = {}) => ({ text: t, options: { align: "center", ...o } });
  const hi = { bold: true, color: NAVY, fill: { color: AMBER_L } };
  s.addTable([
    [hdr(""), hdr("Cold starts: C1"), hdr("C2"), hdr("C3"), hdr("Cost vs C1: C2"), hdr("C3")],
    [{ text: "Steady", options: { bold: true } }, c("1"), c("0"), c("0"), c("+17%"), c("+20%")],
    [{ text: "Spiky (seed 7)", options: { bold: true } }, c("386"), c("406"), c("206", hi), c("+27%"), c("+75%", hi)],
    [{ text: "Spiky (seed 9)", options: { bold: true } }, c("119"), c("—"), c("53", hi), c("—"), c("+75%", hi)],
    [{ text: "Seasonal", options: { bold: true } }, c("3"), c("8"), c("6"), c("+16%"), c("+19%")],
  ], { x: M, y: 1.6, w: W - 2 * M, colW: [2.53, 2.2, 1.6, 1.6, 2.2, 2.0], fontSize: 20, color: INK, fontFace: "Calibri",
       border: { type: "solid", color: "D5DCE3", pt: 1 }, rowH: 0.75, valign: "middle", margin: 0.1 });
  T(s, "Minutes 65–155 (controller in charge). Cost per request at ap-south-1 list prices, 128 MB, x86. C1 ≈ $0.21 per million requests.",
    { x: M, y: 5.5, w: W - 2 * M, h: 0.4, fontSize: 14, color: MUTED });
  T(s, "Preparing in advance pays off only when traffic jumps suddenly.", { x: M, y: 6.0, w: W - 2 * M, h: 0.5, fontSize: 20, bold: true, color: NAVY });
}

// ---------------------------------------------------------------- 18 Results: latency
{
  const s = slide("Experiments and results", "Most requests were already fast; C3 fixes the worst moments",
    "Over the whole controller period, felt cold starts are about 0.02 percent of requests: 386 of 1.84 million. P99 is set by the slowest one percent, about 18,000 requests, so even removing every cold start could not move P95 or P99. Cold starts concentrate in the first seconds of each spike. There, on seed 7, P99.9 fell from 3.2 seconds with reactive scaling to 0.7 seconds with C3. On seed 9 the reactive run had fewer onset cold starts, so P99.9 was already 614 ms and the gain is small. This onset window is a secondary analysis, chosen after the main results, with the same 30-second window for every condition. On seed 7, P95 inside spikes first looked higher with PC. A repeat reactive run with no PC gave 104 ms inside spikes, the same as C3, so that was session-to-session noise, not PC. The onset result repeated: 3.1 seconds again for reactive.");
  s.addImage({ path: path.join(__dirname, "chart_onset.png"), x: M, y: 1.45, w: 7.2, h: 4.9 });
  const pts = [
    ["0.02%", "of requests hit a cold start: too few to change P95 / P99"],
    ["3.2 s → 0.7 s", "slowest requests (P99.9) in the first 30 s of a spike"],
  ];
  pts.forEach(([b, t], i) => {
    const y = 1.5 + i * 2.0;
    card(s, 8.2, y, 4.53, 1.8, i ? AMBER_L : ICE_L);
    T(s, b, { x: 8.5, y: y + 0.15, w: 4.0, h: 0.7, fontSize: 36, bold: true, color: NAVY });
    T(s, t, { x: 8.5, y: y + 0.9, w: 4.0, h: 0.85, fontSize: 16, color: INK });
  });
  T(s, "Second traffic run: smaller gain (−8%). Same 30 s window for every method.", { x: 8.2, y: 5.6, w: 4.53, h: 0.7, fontSize: 15, italic: true, color: NAVY });
}

// ---------------------------------------------------------------- 19 Results: ablation
{
  const s = slide("Experiments and results", "One idea does most of the work: plan for the high end",
    "Ablation on spiky seed 7, excluding the handover spike. Layer 2 alone takes felt cold starts from 310 to 144. Adding Layer 3, then Layers 1 and 4, changes little: 142 and 129 are within session-to-session noise.");
  s.addImage({ path: path.join(__dirname, "chart_ablation.png"), x: M, y: 1.45, w: 7.6, h: 4.9 });
  card(s, 8.6, 1.5, 4.13, 2.2, AMBER_L);
  T(s, "−54%", { x: 8.9, y: 1.6, w: 3.6, h: 0.9, fontSize: 48, bold: true, color: NAVY });
  T(s, "cold starts from Layer 2 alone (310 → 144)", { x: 8.9, y: 2.55, w: 3.6, h: 0.9, fontSize: 17, color: INK });
  card(s, 8.6, 3.95, 4.13, 2.4, ICE_L);
  T(s, "Why", { x: 8.9, y: 4.1, w: 3.6, h: 0.4, fontSize: 19, bold: true, color: NAVY });
  T(s, "With spikes in the history, Prophet's likely-highest value sits near spike level, so capacity is ready in time. The alarm (L3) reacts ~6 min late; spikes last 1–2 min.",
    { x: 8.9, y: 4.55, w: 3.6, h: 1.75, fontSize: 16, color: INK });
}

// ---------------------------------------------------------------- 20 Demonstration
{
  const s = slide("Demonstration", "Demonstration",
    "Switch to the dashboard. 1: replay the spiky C3 run, compared with C1. Show the warm-up, the handover at minute 65, a spike at minute 82 and the idle PC between spikes at minute 71. Read one decision explanation aloud. 2: the environments view, C3 against C1 at the same minute. 3: live tab. Start SEED=27 loadgen/run_experiment.sh spiky c3v3 apply 90 about 70 minutes before the slot (plus the autostop). The controller takes over at minute 64; spikes at minutes 72, 74, 80 and 84. Show the badge go IN_PROGRESS to READY, and PC in use following concurrency through a spike. The dashboard only reads AWS. Backup: replay of the 3 Dec rehearsal and the screen recording.");
  s.addImage({ path: path.join(__dirname, "env_c3.png"), x: M, y: 1.45, w: 6.2, h: 6.2 * 500 / 1240 });
  s.addImage({ path: path.join(__dirname, "env_c1.png"), x: M, y: 4.15, w: 6.2, h: 6.2 * 500 / 1240 });
  const d = [
    ["Replay a real run", "Spiky C3 vs C1, minute by minute: traffic vs forecast, PC decisions and the reason for each"],
    ["Environments view", "Same minute, both strategies: warm PC (amber), new environments = cold starts (red)"],
    ["Live on AWS", "A real run in progress: watch the controller get capacity ready before a spike arrives"],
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
    ["Preparing early pays off only for sudden bursts", "Lambda already copes with smooth traffic. The gains came when spikes followed quiet gaps."],
    ["The average guess is not enough", "Plain Prophet (C2) averages over short spikes, so it never prepared enough for them."],
    ["Cold starts are rare but painful", "Only 0.02% of requests, mostly at the start of spikes. That is where C3 helps."],
    ["You cannot react fast enough, only predict", "AWS reports traffic 3 min late and capacity takes ~2 min, longer than a spike lasts."],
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
    ["Spiky", "Yes: 32–55% fewer cold starts, at 75% more cost", AMBER_L],
    ["Steady / repeating", "No: nothing to fix, and 16–20% more cost", ICE_L],
    ["Slowest requests", "Typical latency unchanged; worst delays at spike starts 3.2 s → 0.7 s", ICE_L],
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
    { text: "Not yet tested against a fixed level of ~100 PC", options: { bullet: true, breakLine: true } },
    { text: "Test function with simulated 3 s init, synthetic traffic", options: { bullet: true } },
  ], { x: 7.3, y: 2.1, w: 5.2, h: 1.6, fontSize: 16, paraSpaceAfter: 6 });
  card(s, 7.0, 4.05, 5.73, 2.55, NAVY);
  T(s, "Next", { x: 7.3, y: 4.2, w: 5.2, h: 0.45, fontSize: 19, bold: true, color: AMBER });
  T(s, [
    { text: "Fixed-PC comparison run, then repeat runs", options: { bullet: true, breakLine: true } },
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
    "[9] M. Shahrad et al., “Serverless in the wild: Characterizing and optimizing the serverless workload at a large cloud provider,” USENIX ATC, 2020.",
    "[10] A. Wang et al., “FaaSNet: Scalable and fast provisioning of custom serverless container runtimes at Alibaba Cloud Function Compute,” USENIX ATC, 2021.",
    "[11] O. Kyrychenko, S. Ostapov, and O. L. Kyrychenko, “Predictive autoscaling in AWS serverless by means of machine learning and SQS metrics,” CEUR Workshop Proc., vol. 3963, 2025.",
    "[12] Saravana Kumar and Selvakumara Samy, “Cold start prediction and provisioning optimization in serverless computing using deep learning,” Concurrency Comput. Pract. Exp., vol. 37, no. 4–5, 2025.",
  ];
  T(s, refs.map((r, i) => ({ text: r, options: { breakLine: i < refs.length - 1 } })),
    { x: M, y: 1.5, w: W - 2 * M, h: 5.4, fontSize: 14, paraSpaceAfter: 5 });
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

// ---------------------------------------------------------------- Backup: why these choices
function whySlide(title, notes, rows) {
  const s = slide("Backup", title, notes);
  const tag = { Tested: GREEN, Measured: GREEN, Published: NAVY, Convention: AMBER_D, Assumption: RED };
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY } } });
  s.addTable([[hdr("Choice"), hdr("Why"), hdr("Evidence"), hdr("Type")],
    ...rows.map(([c, w, e, t]) => [{ text: c, options: { bold: true, color: NAVY } }, w, e, { text: t, options: { bold: true, color: tag[t] } }])],
    { x: M, y: 1.4, w: W - 2 * M, colW: [2.35, 3.6, 4.78, 1.4], fontSize: 14, color: INK, fontFace: "Calibri",
      border: { type: "solid", color: "D5DCE3", pt: 1 }, rowH: 0.6, valign: "middle", margin: 0.07 });
}
whySlide("Backup: why these forecasting choices?",
  "For questions only. Window, band and cold-start limit were checked offline on recorded runs after they were chosen (src/evaluation/design_checks.py). Convention means a standard value that was not tuned. Full list: docs/DESIGN_DECISIONS.md.", [
  ["Prophet", "Learns repeating patterns; gives a likely highest value", "Seasonal error 9% vs 26% for ARIMA; about equal on steady and spiky", "Tested"],
  ["Last 60 minutes", "Enough history without delaying the start", "Spiky error at 30 / 45 / 60 / 90 min: 86 / 72 / 60 / 57%", "Tested"],
  ["Retrain every minute", "AWS reports Lambda traffic once a minute", "CloudWatch's one-minute data", "Measured"],
  ["Plan 2–5 min ahead", "New capacity needs time to get ready", "84 s measured, rounded up to 2 min", "Measured"],
  ["95% upper bound", "More spikes covered, for more capacity", "Covers 9 of 14 spike minutes; 80%: 4, 99%: 13 with 10% more PC", "Tested"],
  ["Alarm at 2σ", "Flags roughly the most unusual 5%", "Standard statistical rule; not tuned", "Convention"],
]);
whySlide("Backup: why these experiment choices?",
  "For questions only. Be open about the assumptions: they are the same for C1, C2 and C3, so the comparison stays fair, but the absolute numbers depend on them.", [
  ["Three patterns", "They occur in real serverless traffic", "Azure [9]: steady and daily; Alibaba [10]: spikes", "Published"],
  ["Cold start = over 1 s", "Normal replies take under 0.1 s, cold starts ~3 s", "Any limit from 0.75 to 2.5 s gives 561–575 cold starts", "Tested"],
  ["At most 120 PC", "Limits cost without limiting normal demand", "Highest warm minute measured: 112 environments", "Measured"],
  ["155-minute runs", "Warm-up, then three full 30-minute cycles", "95-minute runs held only one rise to compare", "Measured"],
  ["Baseline C1", "What a Lambda user gets by default", "Plain on-demand scaling, no target tracking", "Assumption"],
  ["3 s start-up", "Stands in for a slow-starting function", "Simulated in the test function, not a real app", "Assumption"],
  ["10% noise, 20% growth", "Stops traffic repeating exactly", "Without it, copying the last cycle beat Prophet", "Assumption"],
]);

(async () => {
  const out = path.join(__dirname, "PP2_deck.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
