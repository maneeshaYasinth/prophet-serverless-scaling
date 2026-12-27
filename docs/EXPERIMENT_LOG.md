# Experiment Log

Log every run here, even failed/partial ones — the panel and your supervisor will want to see
iteration, not just final numbers. One entry per run.
Figures are embedded under the run that produced them, each with how to read it and what
it shows (view in the Markdown preview or on GitHub).

## Template (copy for each new run)

### Run: YYYY-MM-DD-N

- **Condition:** reactive-baseline | vanilla-prophet | enhanced-prophet
- **Traffic pattern:** steady | spiky | seasonal
- **Enhancement layers active (if enhanced-prophet):** regressors / confidence-bound / z-score / adaptive-retrain
- **Data source:** synthetic | real CloudWatch+Locust
- **Duration / sample size:**
- **Results:**
  - P95 latency:
  - P99 latency:
  - Cold start count:
  - Cost per request:
- **Notes / anomalies:**
- **Next step:**

---

## Known issues

Open problems that affect the validity of results. Update the status when one is
resolved; details are in the run entries named.

| # | Issue | First seen | Status / mitigation |
|---|---|---|---|
| 1 | Laptop load generator throttled on battery with the display off: throughput capped at about 45 req/s regardless of users | 2026-10-10-3 | Resolved: Locust and the controller now run on EC2 (`loadgen/`, c7i-flex.large in ap-south-1); validated in 2026-10-16-1 |
| 2 | Single-process Locust saturates at high load (5x users gave 3.6x throughput; client P95 up while billed time flat) | 2026-10-04-1 | Resolved (2026-11-04-1): `run_experiment.sh` runs Locust with `--processes 2` (`LOCUST_PROCESSES`, recorded in meta.json). A single process on c7i-flex.large topped out at about 880 req/s (80.4% of the spike target, 2026-11-03-2); with two, spikes reach 95.3% of target (peak 1,364 req/s) and spike P99 fell from 209.9 to 80.0 ms. The remaining ~5% shortfall is the ramp at spike onsets |
| 3 | Network conditions vary between sessions (131 vs 225 req/s at 20 users) | 2026-10-06-1 | Resolved: same-region EC2 client plus `USER_RPS` (fixed requests per second per user) makes the load independent of latency. Still run conditions back-to-back |
| 4 | Sandbox stack missing at run time (destroyed between sessions), so every request failed | 2026-10-04-1, 2026-10-10-3 | Mitigated: keep the function deployed (idle cost is zero); invoke once and check Locust `# fails` = 0 before each run |
| 5 | `sandbox_user.py` appends to the invoke log, mixing runs in one file | 2026-10-04-1 | Mitigated: unique `SANDBOX_INVOKE_LOG` per run |
| 6 | `cold_start` flag counts environment inits, not user-visible cold starts (proactive initialisation hides most) | 2026-10-06-1 | Open. Decide the metric: report both, with a latency threshold (e.g. > 1 s) for user-visible |
| 7 | Capacity calibration evaluated in-sample, on a falling segment only | 2026-10-10-2 | Partly mitigated (2026-10-29-1): pooled fit on EC2 runs 1 + 2 (80-400 req/s) with a multiplicative margin; leave-one-run-out shows no margin fixes extrapolation, so the calibration data must cover the experiment's load range. Held-out run 3 (2026-10-29-5): live decisions 0/29 under (old calibration 6/29) at +17% env-minutes, but concurrency per req/s drifts upward between sessions (17% of minutes above the margin). Candidate fix: recalibrate online from the live 60-minute window |
| 8 | `concurrency` as a Layer 1 regressor leaks future data unless lagged | 2026-10-06-1 | Resolved (2026-11-10-1): Layer 1 uses concurrency lagged by `regressor_lag_minutes: 9`, looked up only in data already seen; `plan()` refuses a lag shorter than `steps_ahead` |
| 9 | `TrafficPatternShape` spikes can overlap and merge at high `SPIKES_PER_HOUR` | 2026-10-04-1 | Open. Document in the method or enforce non-overlapping spikes |
| 10 | Controller trained on data from before the run (an earlier session plus zero-filled gap inside the fetch lookback) | 2026-10-16-2 | Resolved: `--history-start`, set by `run_experiment.sh` to the run's first full minute; confirmed live in 2026-10-18-5 (first decision at minute 64) |
| 11 | Seasonal traffic from EC2 is a near-exact repeating sine (fixed per-user rate, no noise), so a trivial seasonal-naive forecast beats Prophet 3x; the forecasting comparison is too easy to be meaningful | 2026-10-18-2 | Mitigated: seeded noise and drift in `TrafficPatternShape` (`traffic_realism` in the config); Prophet skill over seasonal naive +0.22 in simulation (2026-10-18-3) and +0.21 live (2026-10-18-5). Real Azure Functions trace planned before the thesis |
| 12 | Start state not controlled: a run started minutes after earlier traffic finds environments already warm, so it has no start-up cold starts (0 in 2026-10-18-5 vs 20 in 2026-10-16-2) | 2026-10-18-5 | Fixed (2026-10-30-1): `run_experiment.sh` publishes a fresh Lambda version and moves alias `prod` to it before every run, so no environment is warm; the version is recorded in each meta file (`lambda_version`, `start_state`). Validation run: 23 cold starts, all in the first 10 s, none after. Seen again in 2026-10-29-5 |
| 13 | A run started on stale code after `git pull` failed on the instance | 2026-10-18-4 | Resolved: `run_experiment.sh` refuses to start unless HEAD equals `origin/main`; since `7e439d5` it fast-forwards itself, moving clashing untracked results to `~/stash` |
| 14 | Re-targeting Provisioned Concurrency every minute stalls scale-up: each new `put` restarts an allocation that needs about 84 s, so the config stays IN_PROGRESS and the added environments never take traffic (usable PC stuck at 9 while the API reported 10-22) | 2026-11-01-1 | Fixed (2026-11-02-1, live): usable PC now follows the configured value on every ramp (was stuck at 9). Fix written and replayed in 2026-11-01-2: `controller.scale_up_policy: wait_for_ready` raises PC only when the config is READY (or none), to the peak over the longer window a raise stays in charge; lowers apply at once unless mid-raise above the usable count. Replay: minutes with usable PC short 2/29 vs 10/29 (held-out run 3) |
| 15 | Cold-start flag overstates user impact: provisioned environments flag their first request cold (no wait), and Lambda's proactive initialisation makes many on-demand inits fast too | 2026-11-01-1 | Mitigated: handler logs `init_type` (commit `7e439d5`); report user-visible cold starts (response > 1 s) as the primary count, with on-demand inits alongside |
| 16 | PC allocation time varies: raises took 1-5 min to reach READY (median 2; 7 of 19 took 3 min or more), longer than `pc_ready_minutes: 2`; small raises right after another change took 5 min twice | 2026-11-02-1 | Open: consider pc_ready 3, which needs `lead_time_minutes` 11 for the raise window |
| 17 | Spillover to on-demand environments with provisioned ones free: 25-48% of invocations spilled in minutes where PC utilisation peaked below 1.0. Mostly served by warm on-demand environments, so not cold starts, but it means PC is not the only capacity serving traffic | 2026-11-01-1 | Open: observed, cause not confirmed; report spillover alongside cold starts |
| 18 | Visible cold-start counts vary a lot between sessions under identical conditions: minutes 0-63 (same traffic, no PC in either run) gave 3 mid-run visible cold starts in 2026-11-03-1 and 13 in 2026-11-02-1 | 2026-11-03-1 | Open: single runs cannot separate conditions on counts this small; needs replicate runs, or a pattern with more cold starts, or both. Compare conditions with the warm-up period as a within-run control |
| 19 | Client latency inside spikes rises whenever PC is allocated: in-spike P95 ~101 ms in C2 and C3 against 60.5 ms in C1 (PC period), outside spikes unchanged (46-47 ms), warm-up (no PC) unchanged. In C3 the rise is the same for requests served by provisioned and by on-demand environments, and in spikes with almost no spillover, so it is not spillover. Billed duration is unchanged (median 2 ms), so the extra time is outside the function (invoke path at ~1,000 req/s with PC on the alias is the likely place, not confirmed). Not controller CPU (one Prophet step ~0.05 s) | 2026-11-04-3 | Resolved (2026-12-03-3): not a PC effect. A repeat of C1 seed 7 with no PC gave inside-spike P95 104.1 ms (original 60.5); the original C1 run was the low outlier. Inside-spike P95/P99 varies ~40 ms between sessions; condition differences of that size are noise from one run per cell |

## Runs

### Run: 2026-09-07-1
- Condition: vanilla-prophet
- Traffic pattern: steady, spiky, seasonal (synthetic)
- Data source: synthetic
- Notes: initial Prophet fit via `prophet_starter.py`. Spiky pattern produced wide,
  negative-floored confidence intervals — concretely motivates the confidence-bound
  trigger layer (layer 2) in the enhanced framework.
- Next step: pull real CloudWatch/Locust data, replace synthetic generator.

### Run: 2026-09-16-1
- Condition: enhanced-prophet
- Traffic pattern: spiky (synthetic)
- Enhancement layers active (if enhanced-prophet): confidence-bound / z-score
- Data source: synthetic
- Duration / sample size: 150 holdout points
- Results:
  - Point-forecast capacity total: 300
  - Confidence-bound capacity total: 1057 (+252.3% vs point forecast)
  - Enhanced capacity total: 1122 (+274.0% vs point forecast)
  - Negative lower-bound forecasts: 100.0% of points
  - Layer 2 activations: 126 / 150 decisions
  - Layer 3 overrides: 24 / 150 decisions
- Notes / anomalies: The demo completed without errors and saved
  `testing/layer_validation/results/layer_comparison_spiky.png`. This synthetic demo does not measure P95/P99
  latency, cold starts, or cost per request.
- Figure:

  ![Provisioned capacity under three strategies, synthetic spiky traffic](../testing/layer_validation/results/layer_comparison_spiky.png)

  *Provisioned capacity (in requests/s) for point-forecast (orange), confidence-bound
  (blue) and Layer 2+3 (green dashed) scaling; black dots are actual traffic.*
  - How to read it: a line above the dots is spare capacity (cost); a dot above
    the line is unserved demand (cold starts).
  - What it shows: `yhat` (orange) sits at about 20 req/s, so every spike at about
    80 req/s is unserved. `yhat_upper` (blue) covers 70 req/s all the time, which
    is 7x the normal load. Layer 3 (green) jumps to about 110 when a spike is
    detected, but only after it has started. The blue line sits under the green
    one wherever the two agree. Synthetic data only.
- Next step: validate the layers against real CloudWatch/Locust data.

### Run: 2026-09-16-2
- Condition: vanilla-prophet
- Traffic pattern: steady, spiky, seasonal (synthetic)
- Data source: synthetic
- Duration / sample size: 48 hours per pattern, 576 points per pattern at 5-minute intervals
- Results:
  - Generated `steady_traffic.csv`, `spiky_traffic.csv`, and `seasonal_traffic.csv`
    under `testing/pattern_exploration/data/processed/`.
  - Prophet forecast plots generated for all three traffic patterns under
    `testing/pattern_exploration/results/`.
- Notes / anomalies: This run prepares reproducible local input data and visual
  forecast outputs. It does not measure P95/P99 latency, cold starts, or cost per
  request.
- Figure:

  ![Vanilla Prophet forecast on synthetic spiky traffic](../testing/pattern_exploration/results/spiky_forecast.png)

  *Vanilla Prophet fit on 48 h of synthetic spiky traffic. Black dots are
  observations, the line is `yhat`, the shaded band is the 95% interval.*
  (`steady_forecast.png` and `seasonal_forecast.png` in the same folder.)
  - What it shows: Prophet cannot place short random spikes in time, so it
    averages them: `yhat` (about 20) sits above the normal level (about 10)
    and far below the spikes (about 80), and the band spans -25 to 65. A
    negative lower bound is meaningless for a request count. This is the
    motivation for Layer 3 (detect spikes rather than forecast them).
- Next step: use the generated data as the common input for the three scaling
  conditions before moving to real CloudWatch/Locust data.

### Run: 2026-09-16-3
- Condition: enhanced-prophet
- Traffic pattern: spiky (synthetic)
- Enhancement layers active (if enhanced-prophet): confidence-bound / z-score
- Data source: synthetic
- Duration / sample size: 150 holdout points
- Results:
  - Point-forecast capacity total: 300
  - Confidence-bound capacity total: 1052 (+250.7% vs point forecast)
  - Enhanced capacity total: 1120 (+273.3% vs point forecast)
  - Negative lower-bound forecasts: 100.0% of points
  - Layer 2 activations: 126 / 150 decisions
  - Layer 3 overrides: 24 / 150 decisions
- Notes / anomalies: A rerun of the demo completed successfully and saved
  `testing/layer_validation/results/layer_comparison_spiky.png`. Capacity totals vary slightly between Prophet
  runs because of numerical variation in Stan fitting. This synthetic demo does
  not measure P95/P99 latency, cold starts, or cost per request.
- Next step: validate cold-start and latency impact using the same workloads on
  the real Lambda application.

### Run: 2026-09-16-4
- Condition: vanilla-prophet and enhanced-prophet local validation
- Traffic pattern: steady, spiky, seasonal for pattern exploration; spiky for
  layer validation
- Enhancement layers active (if enhanced-prophet): confidence-bound / z-score
- Data source: synthetic
- Duration / sample size: 576 points per traffic pattern; 150 holdout points for
  the Layer 2/3 demo
- Results:
  - Reorganized local testing into `testing/pattern_exploration/` for vanilla
    Prophet behavior and `testing/layer_validation/` for enhancement-layer
    validation.
  - Moved generated CSV inputs and forecast plots into the corresponding testing
    environment directories.
  - Updated both scripts to resolve imports and output paths from their own file
    locations, so they run from the repository root.
  - Pattern exploration completed for all three traffic shapes.
  - Layer validation completed successfully with 100.0% negative lower bounds,
    126 Layer 2 activations, and 24 Layer 3 overrides.
- Notes / anomalies: The local validation measures forecast and capacity behavior
  only. It does not yet measure AWS Lambda P95/P99 latency, cold starts, or cost
  per request.
- Next step: run the same separated workflows against real CloudWatch/Locust
  data and connect the validated controller to Lambda Provisioned Concurrency.

### Run: 2026-09-28-1
- Condition: reactive-baseline
- Traffic pattern: steady
- Data source: sandbox Lambda via signed boto3 Invoke and Locust
- Duration / sample size: default steady shape, 9,611 successful requests
- Results:
  - P95 latency: 165.15 ms
  - P99 latency: 273.21 ms
  - Cold start count: 17
  - Cost per request: approximately $2.2e-7
- Notes / anomalies: The per-request source log is stored in
  `results/reactive_baseline_steady_log.jsonl`, with the canonical summary in
  `results/reactive-baseline_steady.json`. Latency includes signed boto3 and
  network overhead. This is a sandbox pipeline measurement, not a final
  `snip-infra` or Function URL result. The baseline runner now supports steady,
  spiky, and seasonal shapes; only steady has been run and recorded here.
- Next step: run the same baseline for spiky and seasonal traffic, then repeat
  the workloads with vanilla and enhanced Prophet control.

### Run: 2026-09-28-2
- Condition: infrastructure measurement
- Traffic pattern: not applicable
- Data source: sandbox Lambda Provisioned Concurrency API
- Duration / sample size: three allocation changes on alias `prod` in `ap-south-1`
- Results:
  - 0 -> 2 provisioned instances: 84.3 seconds
  - 2 -> 5 provisioned instances: 84.4 seconds
  - 5 -> 2 provisioned instances: 12.5 seconds
  - All changes reached `READY`
- Notes / anomalies: `measure_pc_lag.py` removes the Provisioned Concurrency
  configuration in a `finally` block. These samples support the configured
  `forecasting.lead_time_minutes: 10`, but they are limited to this sandbox and
  these capacity values; more repetitions are needed for a robust lag
  distribution.
- Next step: collect repeated lag measurements and include Provisioned
  Concurrency cost in the proactive-condition comparison.

### Run: 2026-10-04-1
- Condition: reactive-baseline (smoke test of the new traffic-pattern harness;
  no Provisioned Concurrency)
- Traffic pattern: spiky (`TrafficPatternShape`, `SEED=42`, `BASE_USERS=20`,
  `SPIKES_PER_HOUR=24`, `DURATION_S=300`)
- Data source: sandbox Lambda via signed boto3 Invoke and Locust
  (`sandbox_locustfile_patterns.py`, same `LambdaInvokeUser` as 2026-09-28-1)
- Duration / sample size: 300 s (12:30:32-12:35:32 +05:30), 83,863 successful
  requests, 0 errors
- Results:
  - P95 latency: 340 ms
  - P99 latency: 561 ms
  - Cold start count: 93 (0.11%); 19 at start-up, 74 at spike onset, all within
    the first 57 s; cold-start latency 2.6-3.7 s (median 3.16 s)
  - Cost per request: approximately $2.2e-7 (mean billed duration 9 ms, 128 MB)
  - Per phase:

    | Phase | Users | req/s | P95 | P99 | Cold starts |
    |---|---|---|---|---|---|
    | Pre-spike (0-49.5 s) | 20 | 131 | 241 ms | 392 ms | 19 |
    | Spike (49.5-176.6 s) | 100 | 476 | 360 ms | 616 ms | 74 |
    | Post-spike (176.6-300 s) | 20 | 137 | 250 ms | 372 ms | 0 |
- Notes / anomalies:
  - Raw log: `data/raw/smoke_spiky.jsonl` (gitignored). It also contains 16,420
    rows from an earlier failed attempt (12:26:55-12:27:58, all
    `ResourceNotFoundException: Function not found`), because `sandbox_user.py`
    appends to the log. Those rows are excluded from the figures above.
  - The two seeded spikes (49.5-122.9 s and 115.1-176.6 s) overlapped and merged
    into one 127 s spike. Likely only at a high `SPIKES_PER_HOUR` relative to
    `DURATION_S`.
  - Possible load-generator bottleneck: 5x users gave only 3.6x throughput, and
    response P95 rose 241 -> 360 ms while billed duration P95 stayed at
    15-16 ms. The added tail latency is outside Lambda (client CPU or network),
    so single-process Locust may confound spike tail latency.
  - 19 (not 20) start-up cold starts because a manual `aws lambda invoke` just
    before the run had already warmed one environment.
- Next step: use a unique `SANDBOX_INVOKE_LOG` per run; re-run with
  `--processes 4` (or fewer users) to check whether spike P95 drops back toward
  the pre-spike level; decide whether `TrafficPatternShape` replaces the shapes
  in `shapes.py` for all nine scenarios.

### Run: 2026-10-06-1
- Condition: reactive-baseline (Prophet training-data collection; no
  Provisioned Concurrency, confirmed empty with
  `list-provisioned-concurrency-configs` before the run)
- Traffic pattern: seasonal (`TrafficPatternShape`, `SEED=42`, `BASE_USERS=20`,
  amplitude +/-60% so 8-32 users, `SEASON_PERIOD_S=1800`, `DURATION_S=5400`)
- Data source: sandbox Lambda via signed boto3 Invoke and Locust
  (`sandbox_locustfile_patterns.py`, single process), plus CloudWatch via
  `cloudwatch_fetch.py`
- Duration / sample size: 5400 s, 2026-10-06 22:58:51 -> 2026-10-07 00:28:51
  +05:30 (17:28:51 -> 18:58:51 UTC), 1,123,469 requests, 0 errors
- Results:
  - P95 latency: 122 ms (P50 92 ms, P99.9 260 ms, max 3.63 s)
  - P99 latency: 156 ms
  - Cold start count: 51 (`cold_start: true`; 0.0045%), 20 at start-up and 31
    during the run
  - Cost per request: approximately $2.1e-7 (mean billed duration 5.4 ms, 128 MB)
  - Per-minute invocations by cycle:

    | Cycle | Mean /min | Peak /min (minute) | Trough /min (minute) |
    |---|---|---|---|
    | 1 | 12,347 | 19,389 (6) | 5,286 (22) |
    | 2 | 12,454 | 19,416 (36) | 5,336 (52) |
    | 3 | 12,644 | 19,981 (67) | 5,400 (82) |
- Notes / anomalies:
  - Files: raw log `data/raw/20261006-2258_seasonal_train.jsonl`; CloudWatch
    export `data/raw/seasonal_train_run1.csv` (91 rows, `--minutes 100`);
    trimmed Prophet input `data/processed/seasonal_train_run1.csv` (89 full
    minutes, 17:29 -> 18:57 UTC, partial first and last minutes dropped). All
    gitignored. `ds` is tz-naive UTC.
  - CloudWatch validation: total invocations 1,123,550 (CloudWatch) vs
    1,123,469 (Locust), +81 (0.007%), probably manual CLI invokes. Per full
    minute the difference is -0.19% to +0.18% (minute-boundary timing), so
    CloudWatch `Invocations` is a valid target series for Prophet.
  - No load-generator bottleneck: throughput stayed at about 10-11 req/s per
    user from 8 to 32 users (peak about 327 req/s), P95 109-138 ms at every user
    level, billed P95 15-16 ms throughout.
  - Cold starts recur on each rising slope (about 464-571 s, 1535-1994 s,
    3380-3935 s, 5248-5380 s): environments reclaimed in the trough are
    re-created on the next rise. This is a periodic, forecastable cold-start
    cost.
  - Only 5 of the 31 mid-run cold starts were visible to the client (3142,
    2087, 1774, 1009, 460 ms); the other 26 returned in 70-180 ms despite a
    billed duration of about 3.1 s. Likely Lambda proactive initialisation
    (init runs before the request arrives, init time billed to the first
    invoke). The 20 start-up cold starts all waited about 3.6 s. The
    `cold_start` flag therefore counts environment inits, not user-visible
    cold starts.
  - Throughput per user was higher than in 2026-10-04-1 (about 225 vs 131
    req/s at 20 users), so network/client conditions vary between sessions.
  - Regressors: `concurrency` correlates 0.954 with `y` and is not known in
    advance, so it can only be used lagged (leakage risk); `duration_ms` is
    nearly flat (3.7-5.6 ms).
- Next step: fit vanilla Prophet (C2) on the trimmed file with a custom
  30-minute seasonality (built-in daily/weekly off) and a rolling 10-minute-ahead
  forecast; define the cold-start metric as both inits and user-visible cold
  starts (e.g. latency > 1 s); run C1/C2/C3 for a pattern back-to-back in one
  session; add `--csv`/`--html` to future Locust runs.

### Run: 2026-10-10-1
- Condition: vanilla-prophet (offline rolling-origin forecast evaluation; no AWS
  calls, no scaling actions)
- Traffic pattern: seasonal
- Data source: real CloudWatch+Locust (`data/processed/seasonal_train_run1.csv`
  from Run 2026-10-06-1, 89 full minutes)
- Duration / sample size: 20 forecast origins (18:38 -> 18:57 UTC) x 10 horizon
  steps = 200 forecasts
- Configuration (`configs/experiment_config.yaml`):
  - Training window W = 60 min (two full cycles), horizon H = 10 min
    (`lead_time_minutes`), step S = 1 min
  - Custom seasonality: period 30 min, Fourier order 3; built-in
    daily/weekly/yearly seasonality off; interval width 0.95; seed 42
  - At origin t the model is fitted on [t - W, t) only, so no future data leaks
    into training
- Results:
  - P95 / P99 latency, cold starts, cost: not applicable (forecast accuracy only)

    | Horizon | MAE (invocations/min) | MAPE | 95% interval coverage |
    |---|---|---|---|
    | 1 min | 355 | 2.23% | 95% |
    | 2-4 min | 371-389 | 2.40-2.58% | 90% |
    | 5 min | 207 | 1.65% | 95% |
    | 6-9 min | 144-161 | 1.45-1.50% | 95-100% |
    | 10 min | 176 | 1.59% | 95% |
  - Negative `yhat_lower`: 0% (vs about 100% on synthetic spiky data,
    Run 2026-09-07-1)
  - Mean interval width about 1,720-1,740 invocations/min at every horizon
- Notes / anomalies:
  - Outputs: `results/rolling_forecast/seasonal_train_run1_forecasts.csv`,
    `_summary.json`, `_forecast.png`. Reproducible: two runs gave
    byte-identical CSVs.
  - Error is higher at h = 1-4 than h = 5-10. This is not a real horizon effect:
    all 20 origins sit on one descending segment, so short-horizon targets fall
    on the steep drop just after the 18:36 peak. Too few origins to infer a
    horizon trend.
  - Near-best case for Prophet: near-sinusoidal traffic with a known period.
  - Small dips in actual traffic at about 17:58 and 18:32 UTC (e.g. 14,600 vs
    about 16,000 expected), probably client-side; candidates for testing the
    Layer 3 Z-score detector.
  - `aws.function_name` in the config changed from `snip-infra-handler` to
    `sandbox-lambda`.
- Figure:

  ![Walk-forward Prophet forecast, laptop seasonal run](../results/rolling_forecast/seasonal_train_run1_forecast.png)

  *(a) Actual invocations per minute (blue) and the 10-minute-ahead forecast
  (orange, 95% band shaded) from each origin. (b) Mean absolute percentage
  error by forecast horizon.*
  - How to read it: forecasts start at the dashed line, once 60 minutes of
    history exist. Each orange point was made 10 minutes before that time,
    using only earlier data.
  - What it shows: the forecast follows the falling and rising slope within
    about 2%, and the actual line stays inside the band. The higher error at
    1-4 minutes comes from the steep drop just after the peak, not a real
    horizon effect (see notes).
- Next step: collect a longer seasonal training run (e.g. 3 h) for more origins
  across all phases of the cycle; convert forecasts to a Provisioned
  Concurrency target using the measured concurrency-vs-rate relationship.

### Run: 2026-10-10-2
- Condition: vanilla-prophet vs enhanced-prophet Layer 2 (offline capacity
  replay; no AWS calls, no scaling actions)
- Traffic pattern: seasonal
- Enhancement layers active (if enhanced-prophet): confidence-bound only
- Data source: real CloudWatch+Locust (`data/processed/seasonal_train_run1.csv`)
  and the 10-minute-ahead forecasts from Run 2026-10-10-1
- Duration / sample size: calibration on 89 minutes; replay on 20 minutes
  (18:38 -> 18:57 UTC)
- Configuration:
  - Conversion (`src/controller/capacity_model.py`):
    target = ceil(intercept + slope x req/s + headroom), with req/s =
    forecast invocations per minute / 60
  - Fitted: intercept 3.91, slope 0.0550 per req/s (about 1 environment per
    18 req/s), R^2 0.910; headroom 1.68 = 95th percentile of fit residuals
    (`capacity.calibration_quantile: 0.95`)
  - C2 feeds `yhat`, C3 feeds `yhat_upper` through the identical conversion
- Results:
  - P95 / P99 latency, cold starts, cost per request: not applicable (offline)

    | Target | Under-provisioned minutes | Env-minutes | Excess env-minutes |
    |---|---|---|---|
    | C2 (`yhat`) | 0 / 20 | 316 | 54 (mean +2.7 per minute) |
    | C3 (`yhat_upper`) | 0 / 20 | 332 | 70 (mean +3.5 per minute) |
    | Perfect forecast (actual rate) | 0 / 20 | 315 | 53 |
- Notes / anomalies:
  - Little's law (rate x billed duration) predicts about 1 concurrent
    environment, but CloudWatch measured 7-28, so an empirical calibration is
    used instead of an assumed formula.
  - With the 10% AWS buffer on top of the headroom (first pass), excess was 84
    (C2) / 102 (C3) env-minutes, about 30% over even with a perfect forecast.
    `aws.pc_buffer_percent` changed 10 -> 0: the measured headroom replaces the
    rule of thumb.
  - C2 is within one env-minute of a perfect forecast; C3 adds about 5%
    capacity with no under-provisioning to prevent on this segment.
  - Falling-traffic minutes sit below the fit line: concurrency may drop faster
    than request rate on the way down (possible hysteresis; not yet tested).
  - In-sample (calibrated and evaluated on the same run) and only covers a
    falling segment, so it cannot show under-provisioning on a rise.
  - Outputs: `results/capacity_calibration/seasonal_train_run1.json`,
    `_replay.csv`, `_calibration.png`.
- Figure:

  ![Capacity calibration, laptop seasonal run](../results/capacity_calibration/seasonal_train_run1_calibration.png)

  *(a) Peak concurrency per minute against request rate, with the least-squares
  line and line + headroom. (b) What C2 (`yhat`) and C3 (`yhat_upper`) would have
  provisioned from 10-minute-ahead forecasts, against actual concurrency.*
  - How to read it: (a) is the conversion rule: read a forecast rate on the x
    axis and go up to the dashed line to get the target. In (b), target above
    actual = no cold starts but extra cost.
  - What it shows: concurrency rises almost linearly with load (R^2 0.91), so a
    measured rule replaces Little's law, which predicts about 1. Both targets
    stay above actual in all 20 minutes; C3 is one environment above C2 most of
    the time. In-sample and on a falling segment only.
- Next step: 3-hour seasonal training run plus a separate evaluation run, so
  calibration and replay are out-of-sample and cover rising slopes.

### Run: 2026-10-10-3 (FAILED: load generator throttled)
- Condition: vanilla-prophet, live dry run (`live_controller.py`, no `--apply`;
  decisions computed, Provisioned Concurrency never changed)
- Traffic pattern: seasonal (`TrafficPatternShape`, `SEED=42`, `DURATION_S=5700`)
- Data source: sandbox Lambda (redeployed with Terraform before the run, now
  version 6) via signed boto3 Invoke and Locust; controller reading CloudWatch
- Duration / sample size: 16:45:53 -> 18:05:25 UTC (stopped early), 397,130
  requests, 11 errors (`Read timeout`); 81 controller ticks (62 warming up,
  19 decisions, targets 7-11)
- Results:
  - Not valid as a seasonal test; no latency/cost results reported.
  - Cold start count: 21 (19 at start-up, as predicted after one manual invoke)
- Notes / anomalies:
  - First attempt (22:08 local) sent 68,521 requests that all failed with
    `ResourceNotFoundException`: the sandbox stack had been destroyed. Files
    deleted; stack redeployed with `terraform apply`.
  - Minutes 0-17: normal seasonal load (9,700-15,900 requests/min, about 9
    req/s per user, P95 131-158 ms).
  - From minute 18 (22:33:04 local) throughput capped at about 2,700
    requests/min (about 45 req/s) regardless of user count (9-31 users).
    Client P95 rose to 450-2,100 ms while billed duration stayed at 2 ms, so the
    bottleneck was the client, not Lambda.
  - Power log: on battery for the whole session; display turned off at
    22:33:04, the same minute the cap began. No sleep events and no gap in
    requests longer than 0.88 s, so the Mac did not sleep. Throughput stayed
    capped after the display came back on.
  - Likely cause: macOS power management throttling the background Locust
    process (inside VS Code's terminal) on battery once the display was off;
    `caffeinate -i` prevents sleep but not throttling. The 2026-10-06 run, on
    AC power, kept full throughput with the display off.
  - With flat post-drop data, Prophet's forecasts were unstable (`yhat`
    568-5,635/min) and targets low (7-11): the controller behaved consistently
    with its input, but the input was not seasonal.
  - Files kept: `data/raw/20261010-2215_*`,
    `results/controller/20261010-2215_c2_seasonal_dryrun.csv`.
- Next step: rerun on AC power with `caffeinate -dis`, checking throughput
  against user count in the first 20 minutes; or move Locust to an EC2 instance
  in ap-south-1 so the load generator is independent of laptop power settings
  and network.

### Run: 2026-10-16-1
- Condition: infrastructure validation (EC2 load generator; no scaling actions)
- Traffic pattern: steady (`TrafficPatternShape`, 20 users, `USER_RPS=10`)
- Data source: sandbox Lambda via signed boto3 Invoke from EC2 (`loadgen/`,
  c7i-flex.large, ap-south-1, commit `c45c23c`), plus a 2-minute
  `live_controller.py` dry run reading CloudWatch
- Duration / sample size: 120 s, 23,982 requests, 0 failures (after a 12 s
  aborted first attempt: 1,808 requests, 0 failures)
- Results:
  - Throughput: 199.7 req/s (= 20 users x 10 req/s, as configured)
  - P50 / P95 / P99 / P99.9 / max: 25 / 44 / 46 / 66 / 190 ms
  - Cold start count: none in the 120 s run (environments still warm from the
    aborted attempt a minute earlier, whose P99 of 3.3 s was its 20 start-up
    cold starts)
  - Cost per request: not computed (smoke test)
- Notes / anomalies:
  - Versus the laptop (2026-10-06-1, 20 users): median 92 -> 25 ms, P95
    122 -> 44 ms, P99 156 -> 46 ms. Warm latency now sits in a tight 25-46 ms
    band, so a 3 s cold start is far more visible in P99/P99.9.
  - The Free plan rejected `c6i.large` (not Free-tier eligible); used
    `c7i-flex.large`, which is non-burstable.
  - `Connection pool is full ... 169.254.169.254` warnings at start-up are
    harmless: 20 boto3 clients fetching IAM-role credentials from the instance
    metadata service at once.
  - Controller dry run: `train` 0 -> 1 -> 2, no permission errors, so
    `cloudwatch:GetMetricData` works from the instance role.
  - The instance clock and file timestamps are UTC.
- Next step: C2 live dry run, seasonal, 95 minutes, from EC2 with `USER_RPS=10`;
  then recalibrate the capacity model on EC2-generated data, because the client
  changed.

### Run: 2026-10-16-2
- Condition: vanilla-prophet, live dry run (decisions computed, Provisioned
  Concurrency never changed), first valid end-to-end run of the controller
- Traffic pattern: seasonal (`TrafficPatternShape`, `SEED=42`, `USER_RPS=10`,
  8-32 users, 30-minute period)
- Data source: EC2 load generator (c7i-flex.large, commit `879a6cd`) via
  `run_experiment.sh seasonal c2 dryrun 95`; CloudWatch export
  `data/raw/seasonal_c2dry_ec2_run1.csv` (trimmed copy in `data/processed/`)
- Duration / sample size: 95 min, 19:07:32-20:42 UTC, 1,156,490 requests,
  0 errors; 96 controller ticks (54 warming up, 42 decisions)
- Results:
  - P95 latency: 43.8 ms (P50 24.9, P99.9 60.9, max 3,425 ms)
  - P99 latency: 45.7 ms
  - Cold start count: 53 inits; 24 user-visible (> 1 s): all 20 start-up
    plus 4 of 33 mid-run
  - Cost per request: not computed (billed mean 6.0 ms)
  - Load accuracy: requests per minute 99.0-101.1% of users x 10 req/s;
    latency flat across 8-32 users (P95 42-44 ms), so no client bottleneck
  - CloudWatch vs Locust: 1,156,516 vs 1,156,490 invocations (+26)
  - Forecast accuracy (peak `yhat` over each decision's window vs actual):
    32 clean decisions MAPE 0.4% (worst 5.5%); 10 contaminated decisions MAPE
    14.1% (worst 39.9%)
- Notes / anomalies:
  - Bug found: the first 10 decisions (19:39-19:48) trained on a window
    reaching back to the EC2 smoke test at 18:36-18:39 plus 27 zero-filled
    minutes, so decisions started after 32 min instead of 63. Once those minutes
    left the fetch lookback the controller warmed up again until 20:11. Fixed
    with `--history-start` (Known issue 10); an offline replay reproduces the
    bug (first decision 19:39) and the fix (first decision 20:11).
  - Peak concurrency from EC2 is 5-18, against 7-28 from the laptop at the same
    user counts. The laptop calibration therefore over-provisions: its targets
    were 11-30, a mean excess of 7.8 environments.
  - In-sample EC2 fit: concurrency = 1.47 + 0.0432 x req/s (R^2 0.89),
    headroom 2.04; 2 of 39 decisions under-provisioned and mean excess 2.9 when
    applied to this run. Needs an out-of-sample check.
  - Mid-run inits again cluster on rising slopes (about 1,677-2,400 s,
    3,397-4,203 s, 5,102-5,636 s); 29 of 33 returned in 14-74 ms (proactive
    initialisation), matching 2026-10-06-1.
- Next step: switch `controller.calibration_file` to an EC2 calibration; run a
  second seasonal dry run to evaluate it out of sample; then the first
  `--apply` run.

### Run: 2026-10-18-1
- Condition: capacity recalibration on EC2 data (offline; no AWS calls)
- Traffic pattern: seasonal
- Data source: `data/processed/seasonal_c2dry_ec2_run1.csv` (Run 2026-10-16-2)
- Duration / sample size: fit on 94 minutes; replay on 25 forecast origins
- Results:
  - Fit: concurrency = 1.47 + 0.0432 x req/s (R^2 0.893), headroom 2.04
    (95th percentile of residuals), buffer 0%
  - Prophet walk-forward on this run: MAPE 0.21-0.30% per horizon, 95% band
    coverage 80-100% (mean 90%), band width about 86 invocations/min
  - Replay (in-sample): C2 1/25 minutes under-provisioned, 69 excess
    env-minutes; C3 1/25, 71; perfect forecast 1/25, 68
- Notes / anomalies:
  - `controller.calibration_file` now points at
    `results/capacity_calibration/seasonal_c2dry_ec2_run1.json`; the laptop
    calibration over-provisioned by about 8 environments on EC2.
  - 1 short minute in 25 even with a perfect forecast is expected from a
    95th-percentile headroom.
  - Still in-sample: the next EC2 dry run is the out-of-sample check.
- Figures:

  ![Walk-forward Prophet forecast, EC2 seasonal run 1](../results/rolling_forecast/seasonal_c2dry_ec2_run1_forecast.png)

  *Same layout as Run 2026-10-10-1, on the first EC2 run.*
  - What it shows: EC2 traffic is a near-perfect sine (fixed requests per user,
    no network noise), so the forecast lies on top of the actual line, the
    band is too narrow to see, and the error is 0.2-0.3%. This "too easy"
    traffic led to Known issue 11.

  ![Capacity calibration, EC2 seasonal run 1](../results/capacity_calibration/seasonal_c2dry_ec2_run1_calibration.png)

  *Same layout as Run 2026-10-10-2, on EC2 data.*
  - What it shows: from EC2 the line is lower (5-18 environments vs 7-28 from
    the laptop), which is why the laptop calibration was replaced. In (b) C2
    and C3 overlap except at 20:28-20:30, because the band is so narrow. One
    minute (20:17) is under-provisioned, as expected from a 95% headroom.
- Next step: second seasonal dry run with this calibration.

### Run: 2026-10-18-2
- Condition: forecaster benchmark, Prophet vs seasonal naive (offline; no AWS)
- Traffic pattern: seasonal
- Data source: `seasonal_train_run1` (laptop, 2026-10-06-1) and
  `seasonal_c2dry_ec2_run1` (EC2, 2026-10-16-2)
- Duration / sample size: identical walk-forward windows for both models (W = 60,
  H = 10, S = 1): 200 paired forecasts (laptop), 250 (EC2)
- Configuration: seasonal naive = value one 30-minute cycle earlier
  (`src/forecasting/seasonal_naive.py`); its band = 2.5th/97.5th percentiles of
  the window's seasonal differences
- Results:

  | Data | Model | MAE (inv/min) | MAPE | Coverage | Band width |
  |---|---|---|---|---|---|
  | Laptop | Prophet | 250.2 | 1.89% | 94.5% | 1,730 |
  | Laptop | Seasonal naive | 320.3 | 2.50% | 97.5% | 2,244 |
  | EC2 | Prophet | 22.7 | 0.27% | 90.0% | 86 |
  | EC2 | Seasonal naive | 7.3 | 0.09% | 84.0% | 28 |

  - Laptop: Prophet has 22% less error, closer in 61% of forecasts.
  - EC2: seasonal naive has 3.1x less error; Prophet closer in only 18%.
- Notes / anomalies:
  - On noisy traffic (laptop, varying network) Prophet's smooth seasonal fit
    averages out noise that a copy of the last cycle repeats. On EC2 traffic,
    which repeats almost exactly (fixed requests per user, no noise), copying
    the last cycle is near-perfect and Prophet's 3-term Fourier fit carries a
    small systematic error.
  - The gap does not change any capacity decision: 15.4 invocations/min is
    0.26 req/s, about 0.01 environments with the EC2 fit. Forecast accuracy is
    not the limiting factor; the capacity conversion and headroom are.
  - Prophet's value therefore has to come from what seasonal naive lacks:
    calibrated bands (Layer 2), trend and drift handling, regressors and
    retraining (Layers 1 and 4). Recorded as Known issue 11.
  - Outputs: `results/rolling_forecast/<name>_snaive_*`, `<name>_comparison.csv`,
    `_comparison_by_horizon.csv`, `_comparison.png`.
- Figures:

  ![Prophet vs seasonal naive, laptop data](../results/rolling_forecast/seasonal_train_run1_comparison.png)
  ![Prophet vs seasonal naive, EC2 data](../results/rolling_forecast/seasonal_c2dry_ec2_run1_comparison.png)

  *Mean absolute error by forecast horizon for Prophet (blue) and seasonal
  naive (grey) on the same walk-forward origins: laptop data (top), EC2 data
  (bottom). Lower is better.*
  - How to read it: seasonal naive is the "copy the last cycle" baseline that
    any forecaster has to beat to be worth using.
  - What it shows: on noisy laptop traffic Prophet is lower at every horizon.
    On noise-free EC2 traffic the baseline is about 3x better (note the y axis
    is only 0-28 there), because a repeating sine is copied exactly.
- Next step: decide how to make the seasonal traffic realistic (seeded noise and
  drift, or a real trace) before the reported runs.

### Run: 2026-10-18-3
- Condition: traffic-realism check, Prophet vs seasonal naive on simulated
  traffic (offline: `TrafficPatternShape.users_at` evaluated directly, no Locust
  or AWS)
- Traffic pattern: seasonal, 95 min, `SEED=42`, 10 req/s per user
- Data source: simulated per-minute invocations (mean users x 600), first and
  last minute dropped
- Configuration: new `traffic_realism` config section: `noise_pct: 10`
  (per-minute multiplicative noise, capped at 3 sigma), `noise_interval_s: 60`,
  `drift_pct: 20` (linear rise in the base level over the run); separate RNG
  stream for noise
- Results:

  | Traffic | Users | Prophet MAE | Seasonal naive MAE | Skill | Coverage (P / SN) |
  |---|---|---|---|---|---|
  | Noiseless | 8-32 | 35 | 0 | n/a (naive exact) | 91% / 100% |
  | Realism on | 8-41 | 1,048 | 1,345 | +0.22 | 92% / 92% |
- Notes / anomalies:
  - Checks passed: realism off reproduces the old seasonal shape exactly; spike
    schedule identical with noise on; same seed gives identical traffic.
  - Noiseless simulated traffic repeats exactly, so seasonal naive has zero
    error, matching the EC2 finding (2026-10-18-2).
  - With realism on, peak load is about 410 req/s (41 users); EC2 has only been
    validated at 200 req/s, so watch throughput against design in the next run.
- Next step: second seasonal dry run on EC2 with realism on; it doubles as the
  out-of-sample test of the EC2 capacity calibration.

### Run: 2026-10-18-4 (ABORTED: stale code)
- Condition: vanilla-prophet, live dry run (intended as the out-of-sample run)
- Traffic pattern: seasonal, 95 min planned
- Data source: EC2 load generator, run `20261018-0742_seasonal_c2_dryrun`
- Duration / sample size: about 5 min (07:42-07:47 UTC), 75,619 requests, 0
  failures; stopped with the instance
- Results: none used
- Notes / anomalies:
  - `git pull` on the instance failed (two untracked controller CSVs from
    2026-10-16-2 would have been overwritten), so the run used commit `879a6cd`:
    no traffic realism, no `--history-start` fix, laptop calibration. Spotted from
    the commit in the start banner. Known issue 13; `run_experiment.sh` now
    refuses to start unless HEAD equals `origin/main`.
  - Its traffic ended about 2.6 min before 2026-10-18-5 started, which left
    that run's environments warm (Known issue 12).
- Next step: move the CSVs aside, pull, rerun (2026-10-18-5).

### Run: 2026-10-18-5
- Condition: vanilla-prophet, live dry run (decisions computed, Provisioned
  Concurrency never changed); out-of-sample test of the EC2 capacity calibration
  and first live run with traffic realism
- Traffic pattern: seasonal (`TrafficPatternShape`, `SEED=42`, `USER_RPS=10`,
  `NOISE_PCT=10`, `NOISE_INTERVAL_S=60`, `DRIFT_PCT=20`; 8-40 users)
- Data source: EC2 load generator (c7i-flex.large, commit `d71b1e0`), run
  `20261018-0750_seasonal_c2_dryrun`; CloudWatch export
  `data/raw/seasonal_c2dry_ec2_run2.csv`, trimmed to 07:51-09:24 in
  `data/processed/`
- Duration / sample size: 95 min, 07:50:02-09:25 UTC, 1,270,623 requests, 0
  failures; 95 controller ticks (64 warming up, 31 decisions, 29 scorable)
- Results:
  - P95 latency: 45 ms (P50 27, P99.9 65, max 3,125 ms)
  - P99 latency: 48 ms
  - Cold start count: 57 inits, all mid-run; 8 user-visible (> 1 s), at 1,803,
    1,984, 2,403 and 3,606 s; 47 returned in under 100 ms. No start-up cold
    starts because the aborted run had warmed the function (Known issue 12)
  - Cost per request: not computed (billed mean 5.9 ms)
  - Load accuracy: 98.4-100.2% of users x 10 req/s per minute (mean 100.0%),
    including 11 minutes at 35-40 users (about 400 req/s); P95 45 ms at every
    load level
  - CloudWatch vs Locust: 1,270,678 vs 1,270,623 invocations (+55)
  - Forecasters, walk-forward (W = 60, H = 10, S = 1, 250 paired forecasts):

    | Model | MAE (inv/min) | MAPE | Coverage | Band width |
    |---|---|---|---|---|
    | Prophet | 1,005.0 | 7.99% | 92.4% | 4,465 |
    | Seasonal naive | 1,266.5 | 9.46% | 92.0% | 5,199 |

    Skill +0.21, Prophet closer in 61% of forecasts (simulation predicted +0.22).
  - Live decisions (target vs actual peak concurrency in each decision's
    window): 7 of 29 under-provisioned (shortfalls 9, 8, 6, 5, 1, 1, 1), 1 exact,
    mean excess 2.07 environments; peak-forecast MAPE 11.3% (worst 33.3%)
  - Calibration out of sample (run-1 fit applied to all 94 minutes): residual
    mean +1.51, 26.6% of minutes above the headroom (designed for 5%), R^2 0.76;
    even a perfect forecast would leave 16 of 94 minutes under-provisioned
- Notes / anomalies:
  - First decision at 08:54, minute 64: the `--history-start` fix works live
    (Known issue 10).
  - The calibration error depends on load. Mean residual by request rate:
    <= 150 req/s +0.14, 150-250 +0.54, 250-320 +2.34, > 320 +3.92 (max 10.3).
    Run 1 only reached 320 req/s, so the fit is extrapolated at the new peaks,
    and concurrency rises faster than linearly there. Billed duration also rose
    (5.1 -> 5.9 ms mean). A refit on this run gives -0.48 + 0.0587 x req/s,
    headroom 3.82 (R^2 0.88). Known issue 7 stays open.
  - The worst shortfalls (9, 8, 6) are at the 08:54-09:02 peak, above 320
    req/s. The largest forecast errors (29-33%, 09:12-09:19) are over-forecasts
    on a noise dip, so they cost money but not cold starts.
  - Outputs: `results/rolling_forecast/seasonal_c2dry_ec2_run2_*` (Prophet,
    seasonal naive, comparison), `results/controller/20261018-0750_*.csv`
    (decision log, plus `_evaluation.csv` and `.png` from `evaluate_decisions.py`).
- Figures:

  ![Walk-forward Prophet forecast, EC2 seasonal run 2 with realism](../results/rolling_forecast/seasonal_c2dry_ec2_run2_forecast.png)

  *Same layout as Run 2026-10-10-1, on this run (noise 10%, drift 20%).*
  - What it shows: the traffic is now irregular minute to minute and each peak
    is higher than the last (drift). Prophet follows the cycle but cannot
    predict the random minute-to-minute noise, so error is about 8%. The
    actual line stays inside the band (92% coverage).

  ![Prophet vs seasonal naive, EC2 run 2](../results/rolling_forecast/seasonal_c2dry_ec2_run2_comparison.png)

  *Mean absolute error by horizon, Prophet vs seasonal naive.*
  - What it shows: with realistic traffic Prophet is better at every horizon
    (21% less error overall). This reverses the EC2 run 1 result and matches
    the simulation (Run 2026-10-18-3).

  ![Calibration out of sample and live decisions, EC2 run 2](../results/controller/20261018-0750_seasonal_c2_dryrun_evaluation.png)

  *(a) The run-1 calibration (line and dashed headroom) applied to this run
  (blue) and to the run it was fitted on (grey); dotted line = highest load in
  the calibration run. (b) The controller's target for each minute against the
  peak concurrency that arrived; orange dots = under-provisioned minutes.
  Produced by `src/evaluation/evaluate_decisions.py`.*
  - How to read it: in (a), blue points above the dashed line are minutes the
    rule would have under-provisioned even with a perfect forecast.
  - What it shows: below about 250 req/s the blue points fall on the grey ones,
    so the calibration transfers. Beyond the fitted range (right of the dotted
    line) they rise well above it. In (b) most shortfalls are at the 08:56-09:00
    peak (above 320 req/s) and at a single burst at 09:04. The target tracks
    the shape well; the error comes from the conversion rule, not the forecast.
- Next step: decide how to calibrate across the full load range (pool runs 1
  and 2 and test on a third, or add a non-linear term), fix the start protocol
  (Known issue 12), then the first `--apply` run.

### Run: 2026-10-29-1
- Condition: capacity-model comparison (offline; no AWS calls)
- Traffic pattern: seasonal
- Data source: `data/processed/seasonal_c2dry_ec2_run1.csv` (2026-10-16-2, 80-320 req/s)
  and `seasonal_c2dry_ec2_run2.csv` (2026-10-18-5, 80-400 req/s), 94 minutes each
- Configuration: `src/evaluation/compare_capacity_models.py`; linear fit of peak
  concurrency on request rate, margin at the 95th percentile, scored with a perfect
  forecast (each minute's actual rate) so only the capacity model is judged
  - additive: fit + residual quantile (the model used so far)
  - multiplicative: fit x quantile of actual / fitted (new `capacity.headroom_mode`)
  - leave-one-run-out (fit on one run, test on the other) and pooled (in-sample)
- Results:

  | Margin | Split | Under-provisioned minutes | Worst shortfall | Excess env-minutes (% of actual) |
  |---|---|---|---|---|
  | Additive | held out run 1 | 0 / 94 (0%) | 0 | 528 (55.0%) |
  | Additive | held out run 2 | 16 / 94 (17.0%) | 8 | 156 (13.2%) |
  | Additive | pooled | 9 / 188 (4.8%) | 5 | 684 (31.9%) |
  | Multiplicative | held out run 1 | 0 / 94 (0%) | 0 | 444 (46.2%) |
  | Multiplicative | held out run 2 | 17 / 94 (18.1%) | 8 | 122 (10.3%) |
  | Multiplicative | pooled | 4 / 188 (2.1%) | 5 | 662 (30.9%) |

  - Chosen: pooled multiplicative, concurrency = 0.17 + 0.0529 x req/s, x 1.26
    (R^2 0.858, 80-400 req/s); `controller.calibration_file` now points at
    `results/capacity_calibration/ec2_pooled_run1_run2.json`
  - Controller replay on run 2 (Prophet `yhat`, C2): under-provisioned decisions
    10/28 with the run-1 calibration -> 5/28 with the pooled one; mean excess
    1.2 -> 2.5 environments. On run 1: 0/28, mean excess 3.7. Both in-sample for
    the pooled fit.
- Notes / anomalies:
  - The two runs agree below about 250 req/s (mean concurrency per 50 req/s band
    within 0.5). At 250-350 req/s run 2 needs about 3 more environments than run 1
    at the same rate.
  - Request rate explains about 86% of concurrency. Billed duration adds nothing
    (correlation with the residual 0.01); the minute-to-minute change in rate adds a
    little (R^2 0.859 -> 0.868; run 2 changes about 34 req/s per minute vs 13 in
    run 1, from the 10% noise). Effective occupancy is about 52-57 ms per request
    (concurrency / rate), against about 5 ms billed.
  - The scatter grows with load (residual standard deviation 0.67 below 150 req/s,
    3.09 above 320), which is why a margin proportional to the fit suits it better
    than a constant one: fewer under-provisioned minutes pooled (2.1% vs 4.8%) and
    less spare capacity in every split.
  - Extrapolation is not fixed by either margin, nor by a quadratic fit (tested:
    17/94 when fitted on run 1 and tested on run 2, because run 1 has no curvature
    to learn). Rule adopted: the calibration data must cover the load range of the
    experiment it is used for. Seasonal runs peak at about 400 req/s; the spiky
    pattern (about 1,000 req/s) will need its own calibration coverage.
  - Outputs: `results/capacity_calibration/ec2_pooled_run1_run2.json`,
    `_comparison.csv`, `_comparison.png`; replay logs
    `results/controller/replay_pooled_run{1,2}.csv`.
- Figure:

  ![Capacity margin comparison, EC2 runs 1 and 2](../results/capacity_calibration/ec2_pooled_run1_run2_comparison.png)

  *(a) Peak concurrency per minute against request rate for both EC2 runs, with the
  pooled fit plus an additive margin (dashed) and a multiplicative margin (solid).
  (b) Share of minutes under-provisioned, and (c) spare capacity as a share of
  actual environment-minutes, for each margin when one run is held out and when
  both are pooled, scored with a perfect forecast.*
  - How to read it: in (b) lower is fewer cold-start minutes; the dotted line is the
    5% the 95th-percentile margin is designed for. In (c) lower is cheaper.
  - What it shows: the multiplicative margin sits lower at low load and higher at
    high load, following the widening scatter. It is cheaper in every split and
    halves under-provisioning when pooled. Holding out run 2 fails for both
    margins (17-18%), because run 1 never reached run 2's peak: the fix is
    calibration data that covers the load range, not a different margin.
- Next step: fix the start protocol (Known issue 12); use the next seasonal run as
  the held-out test of this calibration; then the first `--apply` run.

### Run: 2026-10-29-2 (ABORTED: instance stopped mid-run)
- Condition: vanilla-prophet, live dry run (intended as the held-out test of the
  pooled calibration from 2026-10-29-1)
- Traffic pattern: seasonal, `SEED=7` (new noise, same load range), 95 min planned
- Data source: EC2 load generator, run `20261029-1544_seasonal_c2_dryrun`
- Duration / sample size: about 3.5 min (15:44-15:47:34 UTC), first minute 12,043
  requests and 0 errors; nothing uploaded
- Results: none
- Notes / anomalies:
  - `git pull` on the instance failed again (two untracked controller CSVs from
    2026-10-18 now tracked in the repo), so the run started on commit `d71b1e0`,
    which predates the stale-code check in `run_experiment.sh` (Known issue 13).
  - `loadgen/session.sh stop` was run from the laptop straight after the start,
    which stopped the instance and killed the run. `results` and `stop` are for
    after the run has finished.
- Next step: move the two CSVs aside on the instance, pull to `f6ce563`, rerun with
  `SEED=7`, and leave the instance running until the run uploads to S3.

### Run: 2026-10-29-3 (ABORTED: instance stopped mid-run)
- Condition: vanilla-prophet, live dry run (held-out test, second attempt)
- Traffic pattern: seasonal, `SEED=7`
- Data source: EC2 load generator, run `20261029-1553_seasonal_c2_dryrun`, commit
  `f6ce563` (pull succeeded after moving the two CSVs aside)
- Duration / sample size: about 3 min (15:53 UTC until the instance stopped);
  first minute 12,428 requests, 0 errors; nothing uploaded
- Results: none
- Notes / anomalies: `loadgen/session.sh stop` was again run straight after the
  start (interrupted with Ctrl-C, but the stop request had already been sent).
  The next attempt (`20261029-1558_seasonal_c2_dryrun`) was started after the
  instance came back up. Its start banner warned of uncommitted changes: the `mv`
  was repeated after the pull, which deleted two tracked output CSVs from the
  instance's working tree. Code and config were unchanged, so the run still
  matches `f6ce563`.

### Run: 2026-10-29-4 (ABORTED: stopped by hand)
- Condition: vanilla-prophet, live dry run (held-out test, third attempt)
- Traffic pattern: seasonal, `SEED=7`
- Data source: EC2 load generator, run `20261029-1558_seasonal_c2_dryrun`, commit `f6ce563`
- Duration / sample size: about 4 min (15:58-16:02 UTC); traffic normal (9,994-17,595
  invocations per minute in CloudWatch); nothing uploaded
- Results: none
- Notes / anomalies: stopped by hand after a misunderstanding about the run length
  (95 min is required: about 63 min of warm-up before the first decision, then about
  30 decisions). The instance stayed running.

### Run: 2026-10-29-5
- Condition: vanilla-prophet, live dry run (decisions computed, Provisioned
  Concurrency never changed); held-out test of the pooled multiplicative
  calibration from 2026-10-29-1
- Traffic pattern: seasonal (`TrafficPatternShape`, `SEED=7`, `USER_RPS=10`,
  `NOISE_PCT=10`, `DRIFT_PCT=20`): same shape and load range as runs 1-2, new noise
- Data source: EC2 load generator (c7i-flex.large, commit `f6ce563`), run
  `20261029-1604_seasonal_c2_dryrun`; CloudWatch export
  `data/raw/seasonal_c2dry_ec2_run3.csv`, trimmed to 16:05-17:38 UTC in `data/processed/`
- Duration / sample size: 95 min, 16:04:29-17:39 UTC, 1,275,906 requests, 0
  failures; 29 scored decisions (17:10-17:38)
- Results:
  - P95 latency: 45.1 ms (P50 26.2, P99.9 67.1, max 3,175 ms)
  - P99 latency: 47.5 ms
  - Cold start count: 65 inits, all mid-run; 18 user-visible (> 1 s); 40 returned
    in under 100 ms. No start-up cold starts: the aborted attempts minutes earlier
    (2026-10-29-2 to -4) had left the function warm (Known issue 12)
  - Cost per request: about $2.1e-7 (billed mean 6.5 ms, 128 MB)
  - Load range: 85-366 req/s, concurrency 5-37
  - Live decisions with the pooled calibration, against the old run-1 calibration
    applied to the same forecasts (`yhat_max` from the decision log):

    | Calibration | Under-provisioned decisions | Shortfalls | Mean excess | Env-minutes |
    |---|---|---|---|---|
    | Run 1, additive (old) | 6 / 29 | 1, 1, 2, 2, 4, 5 | 1.93 | 427 |
    | Pooled, multiplicative (new) | 0 / 29 | none | 3.86 | 498 (+17%) |

  - Perfect-forecast check over all 94 minutes: under-provisioned 16/94 (17.0%) with
    the new calibration, 37/94 (39.4%) with the old; excess 11.5% vs 6.6% of
    actual env-minutes. Residual mean +2.63; 26.6% of minutes above the margin
    (designed for 5%)
- Notes / anomalies:
  - Concurrency per request rate rose again from session to session. Mean peak
    concurrency per load band (runs 1 / 2 / 3): up to 150 req/s 5.9 / 6.3 / 7.0;
    150-250 10.5 / 10.9 / 12.3; 250-320 14.0 / 16.1 / 19.2; above 320 n/a / 20.6 / 24.3.
    A calibration fitted on earlier sessions therefore drifts.
  - The outlier minutes coincide with bursts of cold starts: 16:35 (27
    environments, 15 cold starts), 16:40 (30, 3), 16:46 (34, 3), 17:06 (27, 9),
    17:08 (37, 1). A cold start holds an environment for about 3 s instead of about
    50 ms, so requests arriving meanwhile need further new environments: the
    concurrency spike is partly caused by the cold starts themselves. Under
    Provisioned Concurrency these minutes should be smaller, so a calibration
    measured under reactive scaling is conservative at those minutes.
  - The 0/29 result is real but favoured by timing: decisions start after the
    63-minute warm-up, and four of the five outlier minutes fell before 17:10.
  - Figure: `results/controller/20261029-1604_seasonal_c2_dryrun_evaluation.png`.
- Next step: discuss online recalibration (refit the capacity line every minute on
  the same 60-minute window Prophet uses, so session drift is absorbed); fix the
  start protocol (Known issue 12); then the first `--apply` run.

### Run: 2026-10-30-1
- Condition: reactive baseline (C1), traffic only; validation of the start protocol
  (Known issue 12), not one of the nine scenarios
- Traffic pattern: steady (`TrafficPatternShape`, `SEED=42`, `USER_RPS=10`,
  `NOISE_PCT=10`, `DRIFT_PCT=20`)
- Data source: EC2 load generator (c7i-flex.large, commit `349c334`), run
  `20261030-1756_steady_c1_traffic`; alias `prod` moved to freshly published
  version 12 before the run (`lambda_version: "12"`, `start_state: "fresh version
  (cold)"` in the meta file)
- Duration / sample size: 5 min, 17:56:34-18:01:31 UTC, 65,668 requests (about 221
  req/s), 0 failures
- Results:
  - P95 latency: 45.1 ms (P50 26.7, P99.9 72.8, max 3,621 ms)
  - P99 latency: 47.5 ms
  - Cold start count: 23, all within the first 10 s of the run, none afterwards;
    each 3.3-3.6 s (the simulated 3 s init)
  - Cost per request: about $2.2e-7 (billed mean 8.1 ms, 128 MB)
- Notes / anomalies:
  - The start protocol works: every run now starts from no warm environments,
    regardless of earlier traffic (compare 0 start-up cold starts in 2026-10-18-5
    and 2026-10-29-5).
  - Four earlier attempts (versions 8-11) failed in the `published-version-active`
    waiter with AccessDenied on `lambda:GetFunctionConfiguration` for the
    version-qualified ARN: the IAM statement first listed only the function and
    `:prod`. Fixed by allowing `function:sandbox-lambda:*` (commit `349c334`); the
    last failure came about 30 s after the apply, before IAM had propagated.
    Versions 8-11 were published but never received traffic.
  - The instance's `git pull` was again blocked by an untracked controller CSV that
    had since been committed from the laptop (moved to `~/stash`).
- Next step: online recalibration of the capacity model, then the first `--apply` run.

### Run: 2026-11-01-1
- Condition: vanilla-prophet (C2), live **apply**: first run in which the controller
  set Provisioned Concurrency; pipeline validation, not one of the nine scenarios
- Traffic pattern: seasonal (`TrafficPatternShape`, `SEED=7`, `USER_RPS=10`,
  `NOISE_PCT=10`, `DRIFT_PCT=20`): identical to the dry run 2026-10-29-5 (requests per
  minute correlate 1.000, ratio 0.999), so the two runs differ only in PC being set
- Data source: EC2 load generator (c7i-flex.large, commit `7e439d5`), run
  `20261101-1201_seasonal_c2_apply`; fresh version 14 (start protocol), handler now
  logs `init_type`; calibration `ec2_pooled_run1_run2.json`
- Duration / sample size: 95 min, 12:02-13:37 UTC, 1,275,412 requests, 0 failures;
  32 decisions (13:05-13:36), PC in charge from 13:07 (run minute 65)
- Results (apply vs the same-traffic dry run, run minutes 65-95, while PC was set):

  | | Dry run (no PC) | Apply (PC) |
  |---|---|---|
  | P95 / P99 latency | 44.9 / 47.0 ms | 45.8 / 49.0 ms |
  | Max latency | 250 ms | 2,085 ms |
  | User-visible cold starts (> 1 s) | 0 | 2 (minute 92) |
  | On-demand inits | 16 | 8 |
  | Billed duration mean | 6.58 ms | 6.03 ms |

  - Warm-up (minutes 0-63, no PC in either run): P99 47.7 vs 49.2 ms, visible cold
    starts 18 vs 24, so differences of 1-2 ms in P99 are between-session noise.
  - Whole run: 102 cold flags in the apply run, of which 29 were
    `provisioned-concurrency` (first request on a pre-warmed environment, no wait) and
    73 on-demand; 26 visible (20 at start-up).
  - PC configured: mean 17.9 environments, 574 env-minutes; about $0.018 at the
    us-east-1 list price ($0.0000041667 per GB-s, ap-south-1 price to confirm), about
    +21% on the on-demand cost of the same 31 minutes. The config was deleted at the
    end; none left allocated.
- Notes / anomalies:
  - Apply mode works end to end: first `put` at 13:05 (target 25), READY by 13:07,
    then one update per minute as the forecast changed, deleted on exit.
  - **Scale-up stalled (Known issue 14).** CloudWatch `ProvisionedConcurrencyUtilization`
    and `ProvisionedConcurrentExecutions` show usable PC following the targets down
    (25 -> 8, 13:11-13:22) but not back up: from 13:24 to 13:35 it stayed at about 9
    (utilisation 1.00 at 9 executions) while the API reported 10 -> 22 allocated.
    Every minute brought a new, larger target, so the config never left
    IN_PROGRESS. The one minute without a new target (13:35) was followed by usable PC
    rising to 14. Spillover to on-demand reached 70% of invocations at 13:33-13:34,
    the same minutes as the 2 visible cold starts.
  - The dry run had no visible cold starts in minutes 65-95 at all: on this
    sandbox, reactive scaling with proactive initialisation already copes with the
    one ramp inside the decision window. A 95-minute run (63 of them warm-up) gives
    too few ramps to measure a difference between conditions.
- Next step: fix the scale-up policy (Known issue 14); lengthen runs so the decision
  period covers several cycles (e.g. 155 min = 63 warm-up + 3 x 30-min cycles);
  then repeat this apply run with the same seed.

### Run: 2026-11-01-2
- Condition: vanilla-prophet (C2), offline replay (`--replay`, no AWS calls) of the
  scale-up policy fix for Known issue 14
- Traffic pattern: seasonal; CloudWatch exports of EC2 runs 1, 2 and 3
  (`data/processed/seasonal_c2dry_ec2_run{1,2,3}.csv`); run 3 has the same traffic as
  the apply run 2026-11-01-1 and was not used for calibration
- Method: `SimulatedPC` stands in for the PC API: a raise is usable `pc_ready_minutes`
  (2) after it is set, a put while a raise is IN_PROGRESS restarts it (as observed in
  2026-11-01-1), a lower is usable at once. Each minute after the first decision, the
  usable PC is compared with the measured peak concurrency.
- Results (29 scored minutes per run):

  | Run | every_minute (old): minutes short / shortfall | wait_for_ready (new): minutes short / shortfall | Configured env-min old -> new |
  |---|---|---|---|
  | 1 | 9 / 35 env-min | 0 / 0 | 415 -> 439 (+6%) |
  | 2 | 11 / 57 | 3 / 13 | 484 -> 512 (+6%) |
  | 3 (held-out) | 10 / 37 | 2 / 3 | 497 -> 523 (+5%) |

- Notes / anomalies:
  - The simulator reproduces the stall seen live: under every_minute, usable PC stays
    at 8 from 17:25 to 17:37 in run 3 while the target climbs to 25 (live: about 9).
    Under wait_for_ready it climbs 8 -> 10 -> 13 -> 17 -> 21 -> 25, alternating raise
    and held.
  - The scale-up window [now + 2, now + 5] needs a 9-step forecast, inside
    `lead_time_minutes: 10`.
  - The replay scores capacity against concurrency measured under reactive scaling,
    and the restart behaviour rests on one live observation; the live apply run is the
    real test.
  - Default run length raised to 155 min (63 warm-up + 3 x 30-min cycles of decisions).
- Next step: live apply run, `SEED=7`, 155 min, to confirm usable PC follows the
  configured value on the ramps and to count user-visible cold starts.

### Run: 2026-11-02-1
- Condition: vanilla-prophet (C2), live apply with `scale_up_policy: wait_for_ready`;
  validation of the Known issue 14 fix, not one of the nine scenarios
- Traffic pattern: seasonal (`SEED=7`, `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`);
  155 min, so the drift is spread over 155 min (not minute-identical to 2026-11-01-1)
- Data source: EC2 load generator (c7i-flex.large, commit `b6ce585`), run
  `20261102-1539_seasonal_c2_apply`; fresh version 15; calibration
  `ec2_pooled_run1_run2.json`
- Duration / sample size: 155 min, 15:39:35-18:14 UTC, 2,073,629 requests, 0
  failures; 92 decisions (16:43-18:14): 19 raise, 22 held, 37 lower, 14 keep
- Results:

  | Period | P95 / P99 (ms) | Max (ms) | Visible cold starts (> 1 s) | On-demand inits | Billed mean (ms) |
  |---|---|---|---|---|---|
  | Warm-up, minutes 0-63 (no PC) | 45.5 / 48.4 | 3,403 | 33 (20 at start-up) | 56 | 6.51 |
  | PC in charge, minutes 65-155 | 45.0 / 47.8 | 3,110 | 8 | 24 | 5.55 |
  | cycle 65-95 | 45.2 / 47.9 | 305 | 0 | 3 | 5.89 |
  | cycle 95-125 | 45.1 / 47.9 | 3,110 | 6 | 11 | 5.39 |
  | cycle 125-155 | 44.8 / 47.6 | 2,846 | 2 | 10 | 5.40 |

  - Cold flags: 85 on-demand, 58 `provisioned-concurrency` (no wait, excluded).
  - PC configured: mean 17.3 environments, 1,595 env-minutes, about $0.050 at the
    us-east-1 list price, +19% on the on-demand cost of the same period. Deleted at
    the end; none left allocated.
- Notes / anomalies:
  - **Stall fixed.** Usable PC (CloudWatch `ProvisionedConcurrentExecutions` /
    `ProvisionedConcurrencyUtilization`) followed the configured value on all three
    ramps, e.g. 10 -> 20 -> 22 (17:06-17:13), 9 -> 12 -> 17 -> 22 -> 24 -> 25
    (17:32-17:45), 12 -> 21 -> 25 -> 27 (18:07-18:14).
  - Mid-run visible cold starts fell from 13 in the two warm-up cycles (minutes 0-63,
    no PC) to 8 in the three PC cycles. This is not a controlled comparison (the
    warm-up cycles are earlier and lower in the drift); a C1 run of the same length
    and seed is needed.
  - Where the 8 came from: 5 at 17:14-17:15, the peak, where concurrency reached
    29-32 against 23 configured (the forecast and capacity model under-shot the
    peak; the max cap of 40 was not reached); 1 at 18:06 on a ramp where a raise
    took 5 min (Known issue 16); 2 at 17:41 and 18:12 with spare PC (Known issue 17).
  - Raise-to-READY times: 1 min (5 raises, all +1 or +2), 2 min (6), 3 min (6),
    5 min (2: 9 -> 10 at 17:01 and 10 -> 12 at 18:02, both right after another change).
- Next step: freeze the C2 controller and run C1 seasonal, `SEED=7`, 155 min, for the
  first like-for-like C1 vs C2 comparison.

### Run: 2026-11-03-1
- Condition: reactive baseline (C1), traffic only; like-for-like partner of the C2
  apply run 2026-11-02-1 (same seed, length, code and start protocol)
- Traffic pattern: seasonal (`SEED=7`, `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`),
  155 min; requests per minute correlate 1.0000 with 2026-11-02-1 (ratio 1.001)
- Data source: EC2 load generator (c7i-flex.large, commit `870fcfd`: same code as
  `b6ce585`, log changes only), run `20261103-0647_seasonal_c1_traffic`; fresh version 16
- Duration / sample size: 155 min, 06:47:33-09:22 UTC, 2,073,487 requests, 0 failures
- Results (C1 this run vs C2 2026-11-02-1):

  | Period | Condition | P95 / P99 (ms) | P99.9 (ms) | Visible cold starts (> 1 s) | On-demand inits | Billed mean (ms) |
  |---|---|---|---|---|---|---|
  | Warm-up 0-63 (no PC in either) | C1 | 46.2 / 50.4 | 76.2 | 23 (20 at start-up) | 58 | 6.81 |
  | | C2 | 45.5 / 48.4 | 70.4 | 33 (20 at start-up) | 56 | 6.51 |
  | Decisions 65-155 | C1 | 46.5 / 50.8 | 83.9 | 3 | 75 | 6.72 |
  | | C2 | 45.0 / 47.8 | 67.3 | 8 | 24 | 5.55 |

  - Cost per request, minutes 65-155 (us-east-1 list prices, ap-south-1 to confirm):
    C1 $2.14e-7, C2 $2.49e-7 (+16%), including PC allocation ($0.050) and the lower
    duration price for the 71% of invocations served by PC.
  - Per-minute P99 in minutes 65-155: C2 lower in 89 of 91 minutes (mean 47.4 vs 50.3 ms).
- Notes / anomalies:
  - Felt cold starts were **not** reduced: 3 (C1, all at minute 150) vs 8 (C2).
    Reactive Lambda with proactive initialisation already handles the gentle
    30-min seasonal ramps; most on-demand inits in C1 (75) were not felt.
  - The P99 gap is partly a session effect: C2 was already 2.0 ms lower in the
    warm-up, before any PC. Difference-in-differences (decision minus warm-up):
    C1 +0.4 ms, C2 -0.6 ms, so PC's own effect on P99 is about -1 ms.
  - Session-to-session spread in visible cold starts (3 vs 13 in identical warm-ups,
    Known issue 18) is larger than the difference between conditions.
  - Billed duration was 17% lower under C2 (5.55 vs 6.72 ms), consistent with the
    warm-up gap (6.51 vs 6.81) plus requests landing on pre-initialised environments.
- Interpretation: on predictable, gentle ramps, forecasting-based PC buys about 1 ms
  of P99 for +16% cost and does not reduce felt cold starts on this function.
  Proactive scaling can only pay off where reactive scaling has to create many
  environments quickly (sharp spikes).
- Next step: run the spiky row, where reactive scaling should struggle and C3's
  `yhat_upper` headroom matters most; plan replicates for the final comparison.

### Run: 2026-11-03-2
- Condition: reactive baseline (C1), traffic only; first spiky scenario run, also
  the calibration data source above 400 req/s
- Traffic pattern: spiky (`TrafficPatternShape`, `SEED=7`, `USER_RPS=10`,
  `NOISE_PCT=10`, `DRIFT_PCT=20`; base 20 users, x5 during 16 random spikes of
  63-117 s), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `f950ff3`, same code as the
  seasonal runs), run `20261103-1339_spiky_c1_traffic`; fresh version 17; CloudWatch
  export `data/processed/spiky_c1_ec2_run1.csv`
- Duration / sample size: 155 min, 13:39:35-16:14 UTC, 2,980,046 requests, 0 failures
- Results:
  - P95 / P99 latency: 110.7 / 186.5 ms overall; inside spikes 135.8 / 209.9 ms
    (P99.9 760.5); outside spikes 46.6 / 83.7 ms
  - Cold starts: 642 on-demand inits; **600 felt (> 1 s), 577 of them inside spikes**
    (20 at start-up, 3 elsewhere)
  - Felt cold starts per spike (start minute: count): 5.7: 56, 8.9: 0, 10.7: 0,
    18.9: 43, 22.1: 0, 27.7: 0, 47.2: 55, 49.5: 0, 65.0: 80, 82.0: 91, 88.3: 6,
    96.0: 58, 97.8: 0, 99.6: 18, 131.3: 88, 149.4: 82
  - Peak concurrency 130 (minute after a spike onset); above the PC cap of 40 in 36
    of 155 minutes; request rate 128-918 req/s per minute
- Notes / anomalies:
  - Spikes cost felt cold starts only when the previous spike was long enough ago
    for Lambda to reclaim its environments: every spike within about 6 min of the
    previous one had 0, every spike 10+ min after one had 43-91. This is the
    cold-start problem proactive capacity could remove.
  - **Load generator ceiling (Known issue 2):** in spikes Locust delivered 880 req/s
    against a 1,096 req/s mean target (80.4%), flat across spikes; outside spikes
    102%. Spike latency percentiles therefore include client-side queueing; the
    felt-cold-start count (3 s inits) is still valid.
  - Concurrency peaks of 100-130 coincide with cold-start bursts (each init holds an
    environment about 3 s); warm, 880 req/s needs about 47 environments by the pooled
    calibration (about 59 with the 1.26 margin).
  - The pooled calibration only covers 80-400 req/s; this run supplies 400-918.
- Next step: fix the generator ceiling (`--processes 2`) and rerun C1 spiky so the
  spiky row uses the full design load; raise `max_provisioned_concurrency` above 40
  before C2/C3 spiky; extend the calibration to the spiky load range.

### Run: 2026-11-04-1
- Condition: reactive baseline (C1), traffic only; rerun of 2026-11-03-2 with the
  load generator fix, and the C1 spiky result used in the 3x3 comparison
- Traffic pattern: spiky, identical to 2026-11-03-2 (`SEED=7`, `USER_RPS=10`,
  `NOISE_PCT=10`, `DRIFT_PCT=20`; same 16 spikes), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `a51d765`, Locust
  `--processes 2`), run `20261104-0439_spiky_c1_traffic`; fresh version 18;
  CloudWatch export `data/processed/spiky_c1_ec2_run2.csv`
- Duration / sample size: 155 min, 04:39:13-07:14 UTC, 3,217,025 requests, 0 failures
- Results:
  - Load delivered: inside spikes 1,045 req/s against a 1,096 target (**95.3%**, was
    80.4%), peak second 1,364; outside spikes 103.3%
  - P95 / P99 latency: 55.5 / 69.2 ms overall; inside spikes 60.3 / 80.0 ms
    (P99.9 478.2); outside spikes 46.2 / 55.7 ms
  - Cold starts: 630 on-demand inits; **566 felt (> 1 s), 545 of them inside spikes**
    (20 at start-up, 1 elsewhere)
  - Felt cold starts per spike (start minute, gap since previous spike ended: count):
    5.7 (start): 59, 8.9 (1.7): 0, 10.7 (0.3): 0, 18.9 (7.2): 33, 22.1 (1.9): 0,
    27.7 (4.5): 0, 47.2 (18.0): 68, 49.5 (0.5): 0, 65.0 (14.3): 76, 82.0 (15.2): 87,
    88.3 (4.9): 0, 96.0 (6.3): 62, 97.8 (overlap): 0, 99.6 (0.5): 0, 131.3 (30.7): 88,
    149.4 (16.7): 72
  - Concurrency (CloudWatch per-minute maximum): peak 128; above 70 in 27 of 154
    minutes, above 40 in 33; 174-1,194 req/s per minute
  - Cost (us-east-1 list prices, 128 MB, no PC): $0.694 total, $2.16e-7 per request
- Notes / anomalies:
  - The generator fix worked: spike load rose from 80.4% to 95.3% of target, and
    spike P99 fell from 209.9 ms to 80.0 ms, so most of the earlier spike latency was
    client-side queueing (Known issue 2). The remaining ~5% is mostly the ramp at
    each spike onset.
  - Felt cold starts barely changed (566 vs 600), and the same gap rule holds: every
    spike that started within 5 min of the previous one had 0, every spike 6.3+ min
    after one had 33-88. Two spikes that had a few felt cold starts last time (88.3,
    99.6) had 0 now; total spike count is consistent across the two sessions.
  - **The PC cap of 70 is too low for this load.** Even spikes with no cold starts
    (8.9, 10.7, 22.1, 27.7, 88.3) reached a per-minute maximum concurrency of 74-89,
    because a spike covers only part of a minute and its in-spike rate (~1,000-1,360
    req/s) is far above the per-minute average. The pooled calibration (80-400
    req/s) gives 72 x 1.26 = 91 at 1,364 req/s. Raise the cap to about 95 before
    C2/C3 spiky (~$0.18/h allocated at 95 x 128 MB).
  - Minutes with cold-start bursts (e.g. 64.8: 782 req/s, concurrency 128) inflate
    concurrency because each init holds an environment for ~3 s; exclude them when
    extending the calibration.
- Next step: extend the capacity calibration to the spiky range with warm minutes
  from runs 2026-11-03-2 and 2026-11-04-1; raise `max_provisioned_concurrency`; then
  C2 spiky (apply).

### Run: 2026-11-04-2
- Condition: analysis only (no AWS traffic); capacity calibration for the spiky row
- Data source: CloudWatch exports of C1 spiky runs 2026-11-03-2 and 2026-11-04-1
  (`data/processed/spiky_c1_ec2_run{1,2}.csv`) and their invoke logs
- Method:
  - `src/evaluation/warm_minutes.py` drops every minute in which any request that
    *started* in it was a felt cold start (> `evaluation.felt_cold_start_ms`, 1000 ms),
    writing `*_warm.csv`. Start time = log timestamp - response time: the log is
    stamped when the response arrives, so without this a burst starting at :57 landed
    in the next minute and its inflated minute stayed in (2026-11-03 15:50:
    242 req/s, concurrency 115). Dropped 14 of 155 and 9 of 154 minutes.
  - `src/evaluation/compare_capacity_models.py` on the two warm files,
    `--name ec2_spiky_run1_run2`; leave-one-run-out with a perfect forecast
- Results (multiplicative margin, the configured mode):
  - Pooled fit: concurrency = -1.91 + 0.0902 x req/s, x 1.44 (R^2 0.809, 128-1,194
    req/s). Seasonal pooled fit was 0.165 + 0.0529 x req/s, x 1.26
  - Held-out run 1: 3.5% of minutes under-provisioned (worst 23), 63.9% spare;
    held-out run 2: 3.4% (worst 45), 45.0% spare. Both within the 5% design target
  - Highest warm minute: concurrency 112 at 1,167 req/s (run 2); 78 in run 1, whose
    spikes were capped at 880 req/s by the load generator
- Notes / anomalies:
  - Spiky needs about 1.7x the environments per average req/s of seasonal. A 60-120 s
    spike fills only part of a minute, so the minute's peak concurrency reflects the
    in-spike rate while its invocation count reflects the average. Under-provisioned
    minutes are spike edges (a spike starting or ending a few seconds into a minute).
    This is a limit of minute-level forecasting, not of the fit.
  - Using a pattern-specific calibration matches how seasonal was done: each workload
    is calibrated on its own observed traffic before its C2/C3 runs, and C2 and C3
    share the same file, so the comparison between them is unaffected. The
    calibration traffic uses the same seed as the C2/C3 runs (also true for seasonal),
    so the fit is optimistic for unseen spiky traffic.
  - Config: `controller.calibration_file_by_pattern.spiky` points at the new file;
    seasonal keeps `ec2_pooled_run1_run2.json`. `max_provisioned_concurrency` 70 -> 120,
    just above the highest warm minute (112); 120 x 128 MB costs about $0.23/h
    while allocated. The controller prints which calibration and cap it loaded.
  - Replay check (C2, run 2 CloudWatch data) loaded the spiky file and cap 120 and ran
    without errors; its numbers are not a result (the replay sees the same run it
    was calibrated on).
- Next step: C2 spiky `--apply` run.

### Run: 2026-11-04-3
- Condition: vanilla Prophet (C2), `--apply`; first spiky run with Provisioned Concurrency
- Traffic pattern: spiky, identical to 2026-11-04-1 (`SEED=7`, `USER_RPS=10`,
  `NOISE_PCT=10`, `DRIFT_PCT=20`; same 16 spikes), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `dbf9550`, Locust
  `--processes 2`), run `20261104-0848_spiky_c2_apply`; fresh version 20; capacity model
  `ec2_spiky_run1_run2.json` (x 1.44), cap 120, `wait_for_ready`; CloudWatch export
  (with PC metrics) `data/processed/spiky_c2_apply_ec2_run1.csv`
- Aborted attempt first: `20261104-0843_spiky_c2_apply` (version 19) lost its controller
  window to a Ctrl-c about 2 min in; killed before any PC was set, files moved to
  `~/aborted` on the instance, not uploaded. Restarted 5 min later
- Instance stopped by a scheduled `autostop` tmux session at 11:45 UTC (deletes any PC,
  then `sudo shutdown -h now`); PC none afterwards
- Duration / sample size: 155 min, 08:48:18-11:23 UTC, 3,194,670 requests, 0 failures
- Results (C1 = run 2026-11-04-1, same traffic):
  - Felt cold starts (> 1 s): whole run 641 vs C1 566; **PC period (min 65-155) 407 vs
    386**; warm-up (no PC in either) 234 vs 180
  - Per spike in the PC period (C1/C2): 65.0: 76/66, 82.0: 87/111, 88.3: 0/0,
    96.0: 62/27, 97.8: 0/0, 99.6: 0/0, 131.3: 88/109, 149.4: 72/92
  - P95 / P99, PC period: 86.3 / 113.5 ms vs C1 54.9 / 68.2; inside spikes 102.5 / 131.7
    vs 60.5 / 79.1; outside spikes 46.4 / 66.1 vs 46.0 / 55.3. Warm-up (no PC):
    57.7 / 76.0 vs 56.3 / 71.0
  - PC: configured mean 39.8 (max 70), allocated mean 37.7 over the PC period, usable
    at most 50; 3,393 env-minutes; 73% of PC-period requests on provisioned
    environments, 468,946 spilled
  - Cost (us-east-1 list prices, 128 MB): whole run $0.787, **$2.46e-7 per request vs
    $2.16e-7 (+14%)**; PC period $2.69e-7 vs $2.16e-7 (+25%); PC allocation $0.106
- Notes / anomalies:
  - **C2 did not reduce cold starts under spiky traffic.** Spikes need 80-123
    concurrent environments; PC at spike onsets was 0-50. Vanilla Prophet forecasts
    the per-minute level, and random spikes are not in that level, so PC sized for
    the base load is fully used by it and every spike spills ~50-90 environments to
    on-demand, which start cold after a long gap exactly as in C1.
  - The forecast echoes past spikes: after the 96-100 min cluster, configured PC sat at
    48-59 for ~20 min while concurrency was 13-18 (10:30-10:48). PC is raised after
    spikes, not before them. This is what Layer 3 (residual anomaly override) and the
    wider `yhat_upper` band (Layer 2) are meant to address, so C3 spiky is the test.
  - Per-spike counts differ by up to ~35 between sessions under identical conditions
    (27.7 had 0 in C1 and 34 in C2, both before any PC; Known issue 18), so the PC-period
    difference (407 vs 386) is within session noise: no reduction, no clear increase.
  - In-spike latency got worse with PC: Known issue 19. Not CPU on the load generator:
    no second-of-minute pattern, outside-spike P95 unchanged, one controller step
    ~0.05 s of CPU.
- Next step: C3-layer2 spiky (`--apply`), same traffic; then Layer 3 in the live
  controller.

### Run: 2026-11-06-1
- Condition: enhanced Prophet, Layer 2 only (C3-layer2: scale to `yhat_upper`), `--apply`
- Traffic pattern: spiky, identical to 2026-11-04-1 and -3 (`SEED=7`, `USER_RPS=10`,
  `NOISE_PCT=10`, `DRIFT_PCT=20`; same 16 spikes), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `6ff6723`: code identical to
  the C2 run, the commit only adds its log entry; Locust `--processes 2`), run
  `20261106-0420_spiky_c3-layer2_apply`; fresh version 21; capacity model
  `ec2_spiky_run1_run2.json`, cap 120, `wait_for_ready`; CloudWatch export (with PC
  metrics) `data/processed/spiky_c3l2_apply_ec2_run1.csv`. Instance stopped by the
  scheduled `autostop` at 07:15 UTC; PC none afterwards
- Duration / sample size: 155 min, 04:20:55-06:56 UTC, 3,205,565 requests, 0 failures
- Results (C1 = 2026-11-04-1, C2 = 2026-11-04-3, same traffic):
  - Felt cold starts (> 1 s), PC period (min 65-155): **C1 386, C2 407, C3 144 (-63%
    vs C1)**; whole run 566 / 641 / 327; warm-up (no PC) 180 / 234 / 183
  - Per spike in the PC period (C1/C2/C3): 65.0: 76/66/0, 82.0: 87/111/56, 88.3: 0/0/0,
    96.0: 62/27/0, 97.8: 0/0/2, 99.6: 0/0/0, 131.3: 88/109/43, 149.4: 72/92/41
  - P95 / P99, PC period: C1 54.9 / 68.2, C2 86.3 / 113.5, C3 84.9 / 114.8 ms; inside
    spikes 60.5 / 79.1, 102.5 / 131.7, 101.0 / 130.5; outside spikes 46.0 / 55.3,
    46.4 / 66.1, 46.9 / 66.6
  - PC: configured mean 106.1 (cap 120 reached in 21 minutes), allocated mean 102.7,
    usable at most 97; PC at spike onsets 85-114 (C2: 0-50); 96% of PC-period requests
    on provisioned environments, 78,410 spilled (C2: 468,946)
  - Cost per request (us-east-1 list prices, 128 MB), whole run: C1 $2.16e-7, C2
    $2.46e-7, **C3 $3.02e-7 (+40% vs C1)**; PC period $2.16e-7 / $2.69e-7 / $3.67e-7
    (+70%); PC allocation $0.289 (C2 $0.106)
- Notes / anomalies:
  - First condition that reduced cold starts: the difference (386 -> 144) is far larger
    than the session-to-session spread per spike (up to ~35, Known issue 18). Two long-gap
    spikes went to 0 (65.0, 96.0); three were roughly halved (82.0, 131.3, 149.4).
  - How: under spiky traffic Prophet's band is very wide (the preliminary
    `yhat_upper` result), so scaling to `yhat_upper` keeps PC near 100 most of the
    time instead of chasing spikes. That is close to a static high PC level, and
    costs like one: +40% per request. An examiner may ask whether a static PC of ~100
    would do as well; that is not in the 3x3 design.
  - Remaining felt cold starts sit in spikes with spillover although allocated PC was
    at or above concurrency (82.0: 99 allocated, peak 85, 20,478 spilled), the
    spillover-with-free-PC behaviour of Known issue 17.
  - Tail latency did not improve: in-spike P95 is the same as C2 (~101 ms vs C1 60.5),
    for provisioned and on-demand environments alike (Known issue 19). The cold-start
    gain shows at P99.9 inside spikes (500.8 ms vs C2 591.8, C1 527.7) more than at
    P95/P99, because felt cold starts are under 0.1% of requests.
- Next step: Layer 3 (residual anomaly override) in the live controller and the full C3
  run; decide with the supervisor whether to add a static-PC diagnostic run (Known
  issue 19, and the static-PC question above); steady row.

### Run: 2026-11-06-2
- Condition: analysis and replay only (no AWS); Layer 3 (z-score residual override)
  design check and implementation
- Data source: CloudWatch exports `data/processed/spiky_c1_ec2_run2.csv` (C1 spiky,
  2026-11-04-1) and `data/processed/seasonal_c2dry_ec2_run2.csv`
- Method:
  - Detection timing: one-step-ahead Prophet forecast of each minute from the 60
    minutes before it (no leakage), residual = actual - yhat, rolling z-score over 30
    residuals, threshold 2.0 (`ZScoreAnomalyDetector` as written). A minute is visible
    to the controller 1 + `cloudwatch_delay_minutes` (3) after it starts, and a raise is
    usable `pc_ready_minutes` (2) later
  - Implementation replayed with `--condition c3-layer2` and `--condition c3-layer23`
    on both files
- Results:
  - Detection works: 7 of 8 spikes after warm-up flagged (z 2.3-21.7); all 11 flags were
    upward. The spike at 99.6 scored z 1.82 because earlier spike residuals stayed in
    the window and inflated the std
  - Timing does not: every override would be usable 5.8-6.8 min after its spike began,
    after the spike (60-120 s) had ended (e.g. spike 65.0-66.8 -> usable 70.8;
    131.3-132.6 -> 136.8)
  - Replay of the implementation, spiky: 11 flagged minutes, 11 overrides, all of them
    after the spike they answer; usable PC below concurrency 5/89 minutes for both
    `c3-layer2` and `c3-layer23` (shortfall 74 vs 77 env-min), configured env-min +0.2%.
    Seasonal: 0 flags, identical decisions
- Decision (with the student): implement Layer 3 as proposed, not as an
  anomaly-triggered hold, and report the detection lag as a measured limit:
  - Residual of the newest complete minute against a forecast from the window one
    minute earlier (`plan(residual=True)`), scored once per minute (`Layer3`)
  - z > +threshold: `target` and `target_up` raised to at least
    `capacity_model.target(observed invocations)`, the same calibrated conversion as the
    forecast (the old stub's fixed 10 requests per environment is not used). Lasts
    while that minute is flagged
  - z < -threshold: logged only, never lowers PC (cost asymmetry, as in the capacity
    margin)
  - Flagged residuals are kept out of the detector window (`exclude_anomalies`), so the
    spread describes normal error; `zscore_min_residuals: 10` before any flag
  - Config: `forecasting.zscore_window_minutes: 30`, `zscore_min_residuals: 10`;
    condition `c3-layer23` in `live_controller.py` and `run_experiment.sh`; decision log
    gains residual_ds, residual_y, residual_yhat, z_score, anomaly, override_target
- Notes / anomalies:
  - Scoring starts at minute 64 (needs 61 minutes of data) and flags from about
    minute 74, so the first spike after warm-up (65.0) can never be flagged.
  - Expected outcome of the live run: little or no cold-start change against
    `c3-layer2` on spiky traffic, because Layer 2 already holds PC near the cap and
    Layer 3 reacts ~6 min late. That is a result about reactive overrides on
    CloudWatch data, not a reason to change the design after seeing it.
- Next step: C3-layer23 spiky `--apply` run, same traffic.


### Run: 2026-11-06-3
- Condition: enhanced Prophet, Layers 2 + 3 (C3-layer23: scale to `yhat_upper`, z-score
  residual override), `--apply`
- Traffic pattern: spiky, identical to 2026-11-04-1, 2026-11-04-3 and 2026-11-06-1
  (`SEED=7`, `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`; same 16 spikes), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `ec2361f`, Locust
  `--processes 2`), run `20261106-0809_spiky_c3-layer23_apply`; fresh version 22;
  capacity model `ec2_spiky_run1_run2.json`, cap 120, `wait_for_ready`; Layer 3 window
  30, min residuals 10, threshold 2.0; CloudWatch export (with PC metrics)
  `data/processed/spiky_c3l23_apply_ec2_run1.csv`. Instance stopped by the scheduled
  `autostop` at 11:05 UTC; PC none afterwards
- Duration / sample size: 155 min, 08:09:38-10:45 UTC, 3,209,970 requests, 0 failures
- Results (C1 = 2026-11-04-1, C2 = 2026-11-04-3, L2 = C3-layer2 2026-11-06-1, L23 = this
  run; same traffic):
  - Felt cold starts (> 1 s), PC period (min 65-155): C1 386, C2 407, L2 144, **L23 143**;
    whole run 566 / 641 / 327 / 361; warm-up (no PC) 180 / 234 / 183 / 218
  - Per spike in the PC period (C1/C2/L2/L23): 65.0: 76/66/0/1, 82.0: 87/111/56/47,
    88.3: 0/0/0/0, 96.0: 62/27/0/18, 97.8: 0/0/2/0, 99.6: 0/0/0/0, 131.3: 88/109/43/42,
    149.4: 72/92/41/35
  - P95 / P99, PC period: L23 78.3 / 109.7 ms (L2 84.9 / 114.8, C1 54.9 / 68.2); inside
    spikes 94.9 / 124.7 (L2 101.0 / 130.5, C1 60.5 / 79.1); outside 47.4 / 68.4
  - PC: configured mean 105.5 (cap 120 reached in 24 minutes), allocated mean 101.7 (L2
    102.7), usable at most 90; PC at spike onsets 87-111 (L2 85-114); 95% of PC-period
    requests on provisioned environments, 87,514 spilled (L2 78,410)
  - Layer 3: 91 minutes scored, 10 flagged (all upward, z 2.2-16.3), 10 overrides. Each
    flag answers the minute a spike started (82.4, 88.4, 96.4-99.4, 131.4-132.4,
    149.4-150.4) and is decided 4 min after it (1 + `cloudwatch_delay_minutes`). Of the
    10 overrides, 7 were "held" (5) or "keep" (2) (PC already at or near the override target, or
    an allocation still IN_PROGRESS); 3 raised PC (at 92.4, 101.4, 153.4), each after the
    spike or cluster it answers had ended. No override was usable during a spike
  - Cost per request (us-east-1 list prices, 128 MB), whole run: C1 $2.16e-7, C2
    $2.46e-7, L2 $3.02e-7, **L23 $3.01e-7**; PC period $3.65e-7; PC allocation $0.286
- Notes / anomalies:
  - Layer 3 changed nothing measurable on spiky traffic: 143 vs 144 felt cold starts in
    the PC period, same cost, same PC levels. Per-spike differences (96.0: 0 vs 18) are
    within the session-to-session spread (Known issue 18). This matches the replay
    prediction of Run 2026-11-06-2, made before the run.
  - Reason, measured live: a flag needs the spike minute to be complete and published
    (1 + 3 min), then PC needs ~2 min to become usable, ~6 min in total, while spikes
    last 1-2 min. With Layer 2 PC already near the cap, an override also rarely has
    room to raise anything.
  - In-spike P95 is ~6 ms lower than L2 (94.9 vs 101.0) but still far above C1 (60.5);
    treat as noise until repeated (Known issue 19).
  - Warm-up cold starts (no PC, identical for every condition) ranged 180-234 across the
    four sessions, so session noise alone moves the whole-run total by ~50.
- Next step: Layer 1 (CloudWatch regressors) and Layer 4 (sliding-window retraining),
  then full C3; C3 seasonal; steady row; ask the supervisor about a static-PC diagnostic
  and repeat runs.

### Run: 2026-11-10-1
- Condition: replay only (no AWS); Layers 1 and 4 implemented, full C3 (`--condition c3`,
  Layers 1-4) and a layer-by-layer ablation (`--layers`)
- Data source: CloudWatch exports of C1 spiky runs 1 and 2
  (`data/processed/spiky_c1_ec2_run{1,2}.csv`) and seasonal C2 dry runs 1-3
  (`data/processed/seasonal_c2dry_ec2_run{1,2,3}.csv`, 94 min each, 29 scored minutes)
- Design decisions (with the student, before the replays):
  - Layer 1: Prophet needs a regressor's value for every forecast minute, and those
    minutes have no CloudWatch data yet, so a same-minute regressor would leak future
    data. `ConcurrentExecutions` enters lagged by `regressor_lag_minutes: 9`, equal to the
    decision's `steps_ahead` (all 92 decisions of Run 2026-11-06-3); `plan()` raises an
    error if the lag is shorter than steps_ahead. Values are looked up only in data the
    controller had seen. Duration is not used: it changes environments per request,
    which the capacity model already covers, not demand
  - Layer 4: every Prophet condition (C2 too) already refits each minute on a sliding
    60-min window, so "sliding-window retraining" alone would not separate C3 from C2.
    Layer 4 makes the window length adaptive: if |median of the newest 10 residuals -
    mean| > 1.0 x std of normal residuals (Layer 3's window, spikes excluded), the
    window restarts at the oldest of those 10 minutes (at least 30 min, one seasonal
    cycle) and grows back to 60 by one minute per minute. `retrain_window_hours: 24`
    (unused stub value) removed from the config
  - Condition `c3` = Layers 1-4; `--layers` (replay only) runs any subset on the same data
- Results (minutes with usable PC below measured concurrency / shortfall env-min /
  configured env-min):

  | Data | L23 | L123 | L234 | L1234 (full C3) |
  |---|---|---|---|---|
  | spiky run 1 | 4/90, 124, 8,289 | 4/90, 124, 8,327 | 5/90, 232, 7,683 | 5/90, 227, 7,658 |
  | spiky run 2 | 5/89, 77, 9,482 | 6/89, 89, 9,520 | 5/89, 172, 8,662 | 6/89, 179, 8,781 |
  | seasonal run 1 | 0/29, 0, 440 | same | same | same |
  | seasonal run 2 | 2/29, 7, 586 | - | - | 2/29, 7, 589 |
  | seasonal run 3 | 0/29, 0, 577 | 0/29, 0, 579 | 0/29, 0, 577 | 0/29, 0, 579 |

  - Regression check: `c3-layer23` replay on spiky run 2 reproduces Run 2026-11-06-2
    exactly (5/89, 77 env-min)
  - Layer 1: no measurable effect on either pattern (configured env-min within 0.5%)
  - Layer 4: 0 restarts on seasonal; 3-4 restarts per spiky run, 47-49 decisions on a
    shortened window. Restarts go both ways (drift scores +1.08 to +1.22 and -1.04 to
    -1.45), just above the 1.0 threshold
  - Layer 4 on spiky: usable PC falls to 32 (L23: 69-87 minimum), configured env-min
    -7 to -9%, shortfall roughly doubles (124 -> 232, 77 -> 172)
- Notes / anomalies:
  - Why Layer 4 hurts on spiky traffic: the spike process does not change, but after a
    spike cluster the forecast stays high (negative residuals) and before the next
    cluster it runs low, so the median test reads "drift". The restarted 30-min window
    holds fewer spikes, Prophet's band narrows, and `yhat_upper` falls. Layer 2's gain on
    spiky traffic partly comes from the window *remembering* past spikes (the "echo" of
    Run 2026-11-04-3); Layer 4 forgets them. Adaptive retraining and confidence-bound
    scaling pull against each other here.
  - The false-restart estimate (about once per 100 min) assumed roughly normal residuals;
    spiky residuals are not, so restarts came every ~25 min.
  - Neither pattern contains a real level shift (only 20% linear drift), which is what
    Layer 4 is for; it is never triggered where it could help. A level-shift pattern is
    outside the 3x3 design (limitation / future work).
  - Seasonal replays have only 29 scored minutes each, too few to separate layers.
  - Parameters kept as designed, not tuned on these replays (same principle as Layer 3).
- Next step: full C3 spiky `--apply` run (`SEED=7 loadgen/run_experiment.sh spiky c3 apply`).
  Expected from replay: fewer PC env-min and more felt cold starts than C3-layer23.

### Run: 2026-11-10-2
- Condition: full enhanced Prophet (C3 = Layers 1-4: lagged concurrency regressor,
  `yhat_upper`, z-score override, adaptive window), `--apply`
- Traffic pattern: spiky, identical to 2026-11-04-1, -04-3, -06-1 and -06-3 (`SEED=7`,
  `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`; same 16 spikes), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `da2eaf1`, Locust
  `--processes 2`), run `20261110-0925_spiky_c3_apply`; fresh version 23; capacity model
  `ec2_spiky_run1_run2.json`, cap 120, `wait_for_ready`; Layer 1 lag 9; Layer 4 parameters
  as in Run 2026-11-10-1; CloudWatch export (with PC metrics)
  `data/processed/spiky_c3full_apply_ec2_run1.csv`. Instance stopped by the scheduled
  `autostop` at 12:20 UTC; PC none afterwards
- Duration / sample size: 155 min, 09:25:39-12:01 UTC, 3,193,546 requests, 0 failures
- Results (C1 = 2026-11-04-1, C2 = 2026-11-04-3, L2 = 2026-11-06-1, L23 = 2026-11-06-3,
  C3 = this run; same traffic):
  - Felt cold starts (> 1 s), PC period (min 65-155): C1 386, C2 407, L2 144, L23 143,
    **C3 196** (-49% vs C1, +37% vs L23); whole run 566 / 641 / 327 / 361 / 404; warm-up
    (no PC) 180 / 234 / 183 / 218 / 208
  - Per spike in the PC period (C1/C2/L2/L23/C3): 65.0: 76/66/0/1/0,
    82.0: 87/111/56/47/48, 88.3: 0/0/0/0/0, 96.0: 62/27/0/18/0, 97.8: 0/0/2/0/0,
    99.6: 0/0/0/0/0, **131.3: 88/109/43/42/101**, 149.4: 72/92/41/35/47
  - P95 / P99, PC period: C3 90.7 / 119.0 ms (L23 78.3 / 109.7, C1 54.9 / 68.2); inside
    spikes 107.0 / 138.9 (L23 94.9 / 124.7); outside 46.3 / 70.9
  - PC: configured mean 96.8 (L23 105.5), allocated mean 92.1 (L23 101.7), minimum 33
    (L23 81); 93% of PC-period requests on provisioned environments, 119,455 spilled
    (L23 87,514)
  - Layer 4: 4 window restarts (decided at minutes 105.4, 115.4, 130.4, 145.4; drift
    scores +1.20, -1.17, +1.06, -1.01), 49 of 92 decisions on a shortened window, as in
    the replay (3-4 restarts, 47-49 decisions)
  - Layer 3: 11 flagged minutes, 9 overrides
  - Cost per request (us-east-1 list prices, 128 MB), whole run: C1 $2.16e-7, C2
    $2.46e-7, L2 $3.02e-7, L23 $3.01e-7, **C3 $2.93e-7** (-3% vs L23, +35% vs C1); PC
    period $3.51e-7; PC allocation $0.259 (L23 $0.286)
- Notes / anomalies:
  - The whole difference to L23 is the spike at 131.3 (101 vs 42 felt cold starts, +59;
    the other spikes sum to -6). Its cause is visible in the decision log: after the
    restarts at 105.4 and 115.4 the window was 30 min, so from about minute 128 it no
    longer held the 96-100 spike cluster. Prophet's band narrowed and PC was lowered step
    by step from 120 (minute 114) to 38 at the spike's onset (L2 and L23: 99). Peak
    concurrency was 112, usable PC 39, 40,962 invocations spilled in that minute.
  - This is the mechanism predicted in Run 2026-11-10-1: on spiky traffic Layer 4 reads
    the after-cluster/before-cluster forecast bias as drift and forgets the spikes that
    keep `yhat_upper` (Layer 2) high. The +59 at one spike is larger than the
    session-to-session spread (up to ~35 per spike, Known issue 18) and has a measured
    cause (PC 38 vs 99 at onset), but it rests on one spike in one run.
  - Layer 1 cannot be separated in this run; in replay it changed nothing (Run 2026-11-10-1).
  - In-spike P95 again sits near C2/L2 (~100-107 ms), far above C1 (Known issue 19).
- Reporting decision (student, 2026-11-10; to confirm with the supervisor): report full C3
  (Layers 1-4) as the C3 cell of the 3x3 design **and** the layer-by-layer results (L2,
  L23, full C3), so each layer's contribution is visible.
  - Spiky row: complete for this (C1, C2, L2, L23, C3 live).
  - Seasonal and steady rows: live C1, C2 and full C3. A layer subset gets its own live
    run only if a replay of that row's live C3 CloudWatch data with `--layers 2`, `23`
    and `1234` gives different decisions. Identical decisions on identical traffic mean
    the live outcome can only differ by session noise. Seasonal replays so far: Layers
    3 and 4 never fired (Run 2026-11-10-1).
  - Seasonal C1 (2026-11-03-1) and C2 (2026-11-02-1) ran with one Locust process, so
    seasonal C3 uses `LOCUST_PROCESSES=1` (seasonal peaks of ~300-400 req/s are far
    below the ~880 req/s single-process ceiling of Known issue 2).
- Next step: C3 seasonal `--apply` (`SEED=7 LOCUST_PROCESSES=1`); steady row; possible
  static-PC diagnostic and repeat runs.

### Run: 2026-11-10-3
- Condition: full enhanced Prophet (C3 = Layers 1-4), `--apply`; then replay ablation of
  this run's CloudWatch data (`--layers 2`, `23`, `1234`), the Option B check
- Traffic pattern: seasonal, identical to 2026-11-02-1 and 2026-11-03-1 (`SEED=7`,
  `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `e228ce7`, Locust
  `LOCUST_PROCESSES=1` as in seasonal C1/C2), run `20261110-1401_seasonal_c3_apply`;
  fresh version 25; capacity model `ec2_pooled_run1_run2.json` (seasonal, x 1.26), cap
  120, `wait_for_ready`; Layer 1 lag 9; Layer 3/4 parameters as in 2026-11-10-1.
  CloudWatch export (with PC metrics) `data/processed/seasonal_c3full_apply_ec2_run1.csv`
  (fetched 2026-11-12). PC none after the run
- Duration / sample size: 155 min, 14:01:25-16:36 UTC, 2,073,601 requests, 0 failures
- Results (C1 = 2026-11-03-1, C2 = 2026-11-02-1, C3 = this run; same traffic):

  | Period | Condition | P95 / P99 (ms) | P99.9 (ms) | Felt cold starts (> 1 s) | On-demand inits | Billed mean (ms) |
  |---|---|---|---|---|---|---|
  | Warm-up 0-63 (no PC) | C1 | 46.2 / 50.4 | 76.2 | 23 | 58 | 6.81 |
  | | C2 | 45.5 / 48.4 | 70.4 | 33 | 56 | 6.51 |
  | | C3 | 45.7 / 48.9 | 82.3 | 20 | 84 | 6.58 |
  | Decisions 65-155 | C1 | 46.5 / 50.8 | 83.9 | 3 | 75 | 6.72 |
  | | C2 | 45.0 / 47.8 | 67.3 | 8 | 24 | 5.55 |
  | | C3 | 45.3 / 48.9 | 80.2 | **6** | 27 | 5.55 |

  - Felt cold starts in minutes 65-155: 3 at minute 95.1 (the first peak after warm-up,
    where C2 also had 5), 1 each at 122.1, 147.1, 150.1; all on-demand inits
  - PC: configured mean 19.8 (C2 17.3), 1,819 env-min (C2 1,595, +14%); 78.5% of
    PC-period invocations on provisioned environments (C2 70.7%), 261,726 spilled (C2
    358,226); peak concurrency 41
  - Cost per request, minutes 65-155 (us-east-1 list prices, 128 MB, same method as
    2026-11-03-1, which it reproduces for C2): C1 $2.14e-7, C2 $2.49e-7, **C3 $2.54e-7**
    (+19% vs C1, +2% vs C2); PC allocation $0.057 (C2 $0.050)
  - Layer 3: 14 flagged minutes (9 upward, z 2.0-3.8; 5 downward, logged only), 9
    overrides; the override set the target in 5 minutes (99.6, 102.6, 103.6, 108.6, 136.6)
  - Layer 4: 1 window restart (decided at minute 104.6, drift score +1.12), 49 of 92
    decisions on a shortened window
- Replay ablation (this run's CloudWatch data, `--history-start 2026-11-10T14:02`):

  | Layers | Configured env-min | Minutes usable PC < concurrency | Shortfall env-min |
  |---|---|---|---|
  | 2 | 1,781 | 45/91 | 235 |
  | 2+3 | 1,812 | 45/91 | 227 |
  | 1-4 (replays the live run) | 1,820 | 42/91 | 226 |

  - Fidelity: the L1234 replay reproduces the live run (same restart at 15:33, 14 flags /
    9 overrides, target within 1 environment in 86 of 92 decisions, 1,820 vs 1,819
    env-min)
  - Decisions are not identical: L2 vs L23 differ in 13 of 93 minutes, L2 vs L1234 in 36
    (by up to 10 environments), but total capacity differs by at most 2.2% and shortfall
    minutes are about equal
- Notes / anomalies:
  - C3 did not reduce felt cold starts on seasonal traffic: 6 vs C1 3 and C2 8, all
    within the session-to-session spread (warm-ups 20-33, Known issue 18). Seasonal row
    result: proactive PC buys ~1-3 ms of P99 at most and costs +16-19% per request.
  - Layers 3 and 4 **did** fire on seasonal live, although the seasonal replays of
    2026-11-10-1 showed none. Those replays had only 29 scored minutes (94-min dry runs);
    this run has 91. With 10% noise and 20% drift, residuals beyond 2 sigma and a
    10-minute median bias above 1.0 sigma occur by chance over 91 minutes. The earlier
    statement "Layers 3 and 4 never fire on seasonal" is withdrawn.
  - Calibration drift (Known issue 7): measured concurrency per req/s in minutes 65-155
    was 0.065 (C2), 0.075 (C1) and 0.088 (C3), against the calibration's ~0.067 with
    margin. In this session concurrency exceeded the calibrated target in 77 of 90
    minutes (C1 session 43, C2 session 23), so the replay shortfall (42-45/91) is mostly
    drift, not forecast error. Felt cold starts stayed low because the excess was served
    by warm on-demand environments. Relevant to the steady row, which also uses the
    seasonal calibration.
- Option B decision needed (student / supervisor): the rule was "a layer subset gets a
  live run only if replay gives different decisions". Decisions differ in 13-36 minutes,
  but by at most 2.2% capacity with equal shortfall, and felt cold-start counts on this
  pattern (3-8) cannot resolve a difference that small. Suggested: no live subset runs
  for seasonal; report the replay table above as the seasonal ablation.
- Next step: decide the seasonal ablation; steady row (C1, C2, C3); consider recalibrating
  from the live 60-minute window (Known issue 7) before steady.

### Analysis: 2026-11-12-1 (spiky per-spike diagnosis, no AWS run)
- Goal: target agreed with student on 2026-11-12: "C3 beats C1 and C2 on cold starts where
  cold starts actually occur" (spiky). Find what causes the felt cold starts still left
  in the C3 variants before changing anything.
- Data: client logs + controller logs + CloudWatch exports of 2026-11-04-1 (C1), -04-3
  (C2), -06-1 (L2), -06-3 (L23), -10-2 (full C3). Spike times regenerated from
  `traffic_shapes.py` with `SEED=7`, 155 min. Felt cold start counted from 5 s before
  onset to 30 s after the end. Script: scratchpad `spike_diag.py` (not yet in repo).
- Results:
  - Every felt cold start inside a spike is a real on-demand init (`init_type`
    on-demand, billed ~3,085 ms); 0-2 felt cold starts per run fall outside spikes.
  - All felt cold starts happen in the first ~3-7 s of a spike.
  - Spikes that start within ~6 min of the previous spike (88.3, 97.75, 99.59) have 0 felt
    cold starts in every condition, C1 included.
  - In L2 / L23 / full C3, the spikes at 82.0, 131.35 (not full C3) and 149.37 had 35-56
    felt cold starts **although PC allocated at onset (84-99) was at or above the peak
    concurrency of the spike minute (76-97)**, and peak ProvisionedConcurrentExecutions
    stayed below allocated (e.g. L23 spike 82: allocated 94, peak concurrency 79, PC in
    use 64, 47 on-demand inits). So these cold starts are spillover with spare PC, not
    under-provisioning.
  - Full C3 spike 131.35 is the only real under-provisioning case (allocated 38-45 vs
    peak 112; Layer 4 window restart, Run 2026-11-10-2).
  - In every one of those spillover-with-spare-PC cases, the controller had issued a
    small **lower** (3-5 environments) within ~1 min before onset, or a lower was still
    IN_PROGRESS. Spike 96.0 is the one within-spike contrast: L23 (lower IN_PROGRESS at
    onset) 18 felt; L2 (raise held) and full C3 (raise just issued) 0 felt. Spike 65 (PC
    just raised from 0, no lower) had 0-1 felt in every PC run.
  - The controller trims PC almost every other minute: 25-34 lowers per run, median size
    3-5 environments (C2: 43 lowers, median 2).
- Notes / anomalies:
  - Hypothesis (unconfirmed): a PC scale-down in progress, or just finished, makes Lambda
    spill a sudden burst to on-demand even when the remaining PC covers it. Confounded:
    spikes after a quiet period are also the ones that meet a lower (the band narrows in
    quiet periods), so only spike 96 separates the two. Replay cannot test this; it needs
    a live run.
  - Implication: raising the cap or headroom would not remove most remaining cold starts
    (PC already >= peak at those onsets).
- Proposed next steps (C3 v2, to be confirmed with student):
  1. Fix the Layer 3 / Layer 4 interaction: minutes flagged as anomalies by Layer 3 are
     excluded from Layer 4's drift check (a spike is not a level shift). Check in replay
     that the restart before spike 131 disappears.
  2. Scale-down hysteresis: lower PC only when the target has stayed below configured by
     more than a set margin for a set number of minutes (values in config, justified from
     these logs). Tests the hypothesis above; standard scale-in cooldown practice.
  3. One live C3 v2 run on spiky `SEED=7` (C1/C2 stay comparable), then confirm on a
     second seed with a C1 run on the same seed, to rule out tuning to one spike schedule.

### Replay: 2026-11-12-2 (C3 v2 check, no AWS)
- Code: `live_controller.py` adds condition `c3v2` = Layers 1, 2, 3, 4 (v2), 5.
  - Layer 4 v2 (`forecasting.layer4_variants.v2`): minutes Layer 3 flags are left out of
    the drift check; restarts only on upward drift. `c3` keeps v1, so earlier runs
    replay unchanged.
  - Layer 5 (`controller.scale_down_stabilization_minutes: 5`,
    `scale_down_min_step_fraction: 0.10`): a lower goes only to the highest target of
    the last 5 decisions and is skipped (`damped`) when under 10% of configured.
  - `--layer4 v1|v2` and `--layers` digit 5 for replay ablations; `run_experiment.sh`
    accepts `c3v2`.
- Why Layer 4 restarted in 2026-11-10-2 (decision log): minute 105.4, drift +1.20, with
  the four spike residuals of minutes 96-99 (z 2.0-4.3) inside the 10-minute median;
  minute 115.4, drift -1.17, the over-forecast after the spike cluster. Each restart
  cut the window to 30 min and the band narrowed (PC 38 at spike 131.35).
- Data: `data/processed/spiky_c3full_apply_ec2_run1.csv`, `--history-start
  2026-11-10T09:26`; seasonal: `seasonal_c3full_apply_ec2_run1.csv`, `2026-11-10T14:02`.
  Decision logs `results/controller/replay_spiky_c3live_{c3v1,L23,L4v2,L235,c3v2}.csv`,
  `replay_seasonal_c3live_c3v2.csv`.
- Results (spiky, minutes 65-155; usable PC at spike onset, (L) = a lower in the 1.5 min
  before onset):

  | Onset (min) | Peak conc. (live) | c3 v1 | L23 | L1234 v2 | L235 | c3v2 |
  |---|---|---|---|---|---|---|
  | 81.99 | 77 | 93 (L) | 93 (L) | 93 (L) | 109 | 111 |
  | 88.30 | 69 | 95 | 93 | 95 | 97 | 96 |
  | 96.00 | 64 | 109 | 109 | 109 | 120 | 120 |
  | 97.75 | 79 | 110 | 109 (L) | 110 | 120 | 120 |
  | 99.59 | 81 | 108 (L) | 107 (L) | 108 (L) | 120 | 120 |
  | 131.35 | 112 | **39** | 98 (L) | 98 (L) | 107 | **108** |
  | 149.37 | 76 | 83 (L) | 85 (L) | 83 (L) | 91 (L) | 89 |
  | Window restarts | | 4 | - | 1 (min ~120) | - | 1 |
  | Lowers / damped | | 38 / 0 | 29 / 0 | 33 / 0 | 5 / 25 | 4 / 32 |
  | Shortfall env-min | | 100 | 14 | 14 | 5 | 4 |
  | PC configured env-min | | 8,696 | 9,502 | 9,391 | 10,129 | 10,110 |

  - Fidelity: the v1 replay reproduces the live run's four restarts at the same minutes.
  - Layer 4 v2 alone removes the restarts at 105 and 115 and holds PC 98 at spike 131
    (v1 39). Layer 5 removes every lower before a spike onset except one at 149 (L235
    only), at +6% configured PC vs L23 and +16% vs v1.
  - Seasonal c3v2 vs v1 (L1234 replay of 2026-11-10-3): configured 2,079 vs 1,820
    env-min (+14%), shortfall 121 vs 226 env-min, short minutes 25/91 vs 42/91; 0 window
    restarts (v1 1); lowers 10 + 16 damped vs 32.
- Notes / anomalies:
  - Replay can show that PC is higher and no longer trimmed before onsets; it cannot show
    whether that removes the spillover-with-spare-PC cold starts (hypothesis of Analysis
    2026-11-12-1). Only a live run can.
  - The L1234 v2 replay has a 2-minute dip of usable PC to 33 at minute 135 (simulator
    state during a raise to 120); not at a spike onset, absent with Layer 5.
- Next step: live spiky c3v2 run (`SEED=7`), then confirm on a second seed with C1 on
  the same seed. Needs the student's go-ahead (PC billed during the run).

### Run: 2026-11-12-3
- Condition: C3 v2 (`c3v2` = Layers 1, 2, 3, Layer 4 v2, Layer 5), `--apply`
- Traffic pattern: spiky, identical to 2026-11-04-1, -04-3, -06-1, -06-3 and -10-2
  (`SEED=7`, `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `ab5a039`,
  `LOCUST_PROCESSES=2`), run `20261112-0732_spiky_c3v2_apply`; fresh version 26;
  capacity model `ec2_spiky_run1_run2.json` (x 1.44), cap 120, `wait_for_ready`; Layer 4
  v2; Layer 5 stabilisation 5 min, min step 10%. CloudWatch export (with PC metrics)
  `data/processed/spiky_c3v2_apply_ec2_run1.csv`. PC none after the run; instance stopped
- Duration / sample size: 155 min, 07:33:05-10:08 UTC, 3,210,409 requests, 0 failures
- Results (C1 = 2026-11-04-1, C2 = -04-3, L2 = -06-1, L23 = -06-3, C3 v1 = -10-2; same
  traffic), PC period (min 65-155) unless stated:

  | | C1 | C2 | L2 | L23 | C3 v1 | **C3 v2** |
  |---|---|---|---|---|---|---|
  | Felt cold starts (> 1 s) | 386 | 407 | 144 | 143 | 196 | **101** |
  | Warm-up control, min 0-63 (no PC) | 180 | 234 | 183 | 218 | 208 | 158 |
  | P95 / P99 (ms) | 54.9 / 68.2 | 86.3 / 113.5 | 84.9 / 114.8 | 78.3 / 109.7 | 90.7 / 119.0 | 81.0 / 111.4 |
  | P95 / P99 inside spikes (ms) | 60.5 / 79.1 | 102.5 / 131.7 | 101.0 / 130.5 | 94.9 / 124.7 | 107.0 / 138.9 | 97.1 / 127.9 |
  | P95 / P99 outside spikes (ms) | 46.0 / 55.3 | 46.4 / 66.1 | 46.9 / 66.6 | 47.4 / 68.4 | 46.3 / 70.9 | 46.4 / 69.0 |
  | Allocated PC, mean | 0 | 37.7 | 102.7 | 101.7 | 92.1 | 109.5 (min 86) |
  | Spilled to on-demand | all | 468,946 | 78,410 | 87,514 | 119,455 | 44,635 (97.5% on PC) |
  | PC allocation cost | - | $0.106 | $0.289 | $0.286 | $0.259 | $0.308 |
  | Cost per request, whole run | $2.16e-7 | $2.46e-7 | $3.02e-7 | $3.01e-7 | $2.93e-7 | $3.07e-7 (+42% vs C1) |

  - Per spike (C1 / L23 / C3 v1 / C3 v2): 65.0: 76/1/0/0, 82.0: 87/47/48/**24**,
    88.3: 0/0/0/0, 96.0: 62/18/0/16, 97.8: 0/0/0/0, 99.6: 0/0/0/0,
    131.3: 88/42/101/**26**, 149.4: 72/35/47/**33**; 2 felt outside spikes
  - Controller: 46 keep, 27 damped, 9 raise, 7 held, 4 lower; Layer 3 12 flags / 12
    overrides; Layer 4 v2 1 restart (decided 09:34, minute ~121)
  - PC at onset vs peak concurrency: 82.0: 106 vs 68 (READY, no lower for 3+ min, damped
    each minute); 96.0: 116, raise to 119 IN_PROGRESS, vs 86; 131.3: 120, a lower to 107
    sent 0.4 min before onset, vs 64; 149.4: 92 vs 80 (READY, damped for 3+ min)
  - Cost method checked by reproducing logged C3 v1 ($0.259, $2.92e-7) and L23 ($0.286,
    $3.01e-7): allocation on allocated PC over minutes 65-155
- Notes / anomalies:
  - Target met on spiky: C3 v2 has 74% fewer felt cold starts than C1 and 75% fewer than
    C2, far beyond the session spread, at +42% cost per request (+2% vs L23).
  - Layer 4 fix confirmed: spike 131.3 had 26 felt cold starts (C3 v1 101) with PC
    107-120 at onset (v1 39). The single v2 restart did not lower PC before a spike.
  - Layer 5 hypothesis (Analysis 2026-11-12-1) **not supported**: spikes 82.0 and 149.4
    still had 24 and 33 on-demand cold starts with PC READY above peak concurrency and no
    lower for 3+ minutes. Spillover with spare PC does not need a recent trim. Spikes
    that hit it are the ones after 8-31 minutes of base load (82.0, 96.0, 131.3,
    149.4); the first spike (65.0, PC just allocated) and spikes within ~6 min of the
    previous one have none. Cause unknown (Lambda routing; not controllable from PC).
  - Session effect: this warm-up had 158 felt cold starts, the lowest of six spiky
    sessions (180-234). PC-period felt / warm-up felt: C1 2.14, C2 1.74, L2 0.79, L23
    0.66, C3 v1 0.94, C3 v2 0.64. So C3 v2 vs L23 (101 vs 143) is within session noise;
    C3 v2 vs C1/C2 and vs C3 v1 at spike 131 are not.
  - Layer 5 cost: +7.7 allocated PC on average vs L23; spilled invocations halved (44,635
    vs 87,514), but felt cold starts per spike only lower at 82.0.
  - Tail latency: P95/P99 still well above C1 inside spikes (Known issue 19), slightly
    better than C3 v1 and close to L23.
- Next step: second seed (C1 and C3 v2) to confirm the result is not tied to the
  `SEED=7` spike schedule; decide with the supervisor whether Layer 5 stays (its
  mechanism is not confirmed, its cost is +2% per request vs L23).

### Decision + replay: 2026-11-12-4 (C3 v3 = Layers 1-4 with Layer 4 v2; Layer 5 dropped)
- Decision (student, 2026-11-12): drop Layer 5. Its mechanism was not supported live (Run
  2026-11-12-3: spillover with spare PC also at spikes with no recent cut) and it costs
  PC. New condition `c3v3` = Layers 1, 2, 3, 4 (v2); `c3v2` kept for reproducibility.
- Replay on the C3 v2 run's CloudWatch data (`spiky_c3v2_apply_ec2_run1.csv`,
  `--history-start 2026-11-12T07:33`): c3v2 replay reproduces the live restart (09:34);
  c3v3 configured 9,541 env-min vs c3v2 10,147 (-6%), shortfall 0 env-min for both,
  usable PC 77-120. PC at onset (peak concurrency): 82.0: 92 (68), 96.0: 103 (86),
  131.35: 99 (64), 149.37: 85 (80); every onset at or above the peak.
- Seasonal replay (2026-11-10-3 data): c3v3 1,815 env-min, shortfall 223, 0 restarts
  (v1 1,820 / 226 / 1).
- Second seed, rule fixed before any run: the next seed after 7 whose PC period (min
  65-155) has as many spikes as seed 7 (8). Seed 8 has 4; **seed 9** has 8 (70.8, 77.5,
  84.8, 90.3, 103.2, 107.6, 110.9, 137.4). Runs: C1 and C3 v3 on `SEED=9`; C2 optional.
  Known limit: the spiky capacity calibration was fitted on `SEED=7` C1 runs.

### Run: 2026-11-12-5
- Condition: C1 reactive baseline (no PC), `traffic`
- Traffic pattern: spiky, **`SEED=9`** (held-out schedule, rule in 2026-11-12-4),
  `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`, 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `785bb3e`,
  `LOCUST_PROCESSES=2`), run `20261112-1122_spiky_c1_traffic`; fresh version 27
- Duration / sample size: 155 min, 11:22:11-13:57 UTC, 3,203,331 requests, 0 failures
- Results:
  - Felt cold starts (> 1 s): warm-up (min 0-63) 291, PC period (min 65-155) **119**;
    on-demand inits 322 / 179
  - P95 / P99 / P99.9: warm-up 55.9 / 71.9 / 196.6 ms; PC period 69.9 / 102.5 / 176.7 ms
  - Per spike (start min, gap after previous spike, felt): 1.0 (start-up) 51; 6.3 (3.8)
    0; 15.6 (7.9) 43; 21.2 (4.3) 31; 36.4 (13.4) 72; 40.8 (3.3) 0; 58.7 (16.7) 72; 64.5
    (4.1) 3; 70.8 (5.2) 0; 77.5 (5.2) 0; 84.8 (5.4) 0; 90.3 (3.9) 0; **103.2 (11.0) 73**;
    107.6 (2.7) 0; 110.9 (1.9) 0; **137.4 (25.3) 46**; 0 felt outside spikes in the PC period
- Notes / anomalies:
  - Same pattern as seed 7: in C1 a spike causes cold starts only after a gap of about
    6+ minutes (21.2 after 4.3 min is the exception, 31). On seed 9 only two PC-period
    spikes have such a gap (103.2 and 137.4), so the whole PC-period count (119) rests
    on two spikes, against five on seed 7 (386). The seed rule matched spike count, not
    gaps; this was not foreseen and the rule is kept as fixed.
  - Warm-up count (291) is not comparable with seed 7 warm-ups (different spikes); it
    is the within-run control for C3 v3 on this seed.
- Next step: C3 v3 on `SEED=9` (same traffic), then compare per spike.

### Run: 2026-11-12-6
- Condition: C3 v3 (`c3v3` = Layers 1, 2, 3, 4 v2; no Layer 5), `--apply`
- Traffic pattern: spiky, `SEED=9`, identical to 2026-11-12-5 (C1), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `785bb3e`,
  `LOCUST_PROCESSES=2`), run `20261112-1408_spiky_c3v3_apply`; fresh version 28;
  capacity model `ec2_spiky_run1_run2.json` (x 1.44), cap 120, `wait_for_ready`.
  CloudWatch exports: `data/processed/spiky_c3v3_seed9_apply_ec2_run1.csv` and, for C1,
  `spiky_c1_seed9_ec2_run1.csv` (fetched 2026-11-17). Instance stopped by an `autostop`
  tmux session after the S3 upload (deletes PC, then shutdown); PC none afterwards
- Duration / sample size: 155 min, 14:08:50-16:44 UTC, 3,207,749 requests, 0 failures
- Analysis: `python -m src.evaluation.run_analysis RUN --cw RUN=CSV` (new; reproduces
  Run 2026-11-12-3 exactly: 101 / 158 felt, $0.308, $3.071e-7, spikes 24/16/26/33).
  Output `results/analysis/RUN.json`
- Results (C1 = 2026-11-12-5, same traffic), PC period (min 65-155) unless stated:

  | | C1 seed 9 | C3 v3 seed 9 |
  |---|---|---|
  | Felt cold starts (> 1 s) | 119 | **53 (-55%)** |
  | Warm-up control, min 0-63 (no PC) | 291 | 278 |
  | P95 / P99 (ms) | 69.9 / 102.5 | 66.8 / 99.4 |
  | P95 / P99 inside spikes (ms) | 87.1 / 113.6 | 83.8 / 114.9 |
  | P95 / P99 outside spikes (ms) | 45.9 / 61.2 | 45.7 / 56.3 |
  | P99.9 inside spikes (ms) | 440.2 | 379.1 |
  | Allocated PC, mean (min) | 0 | 103.4 (57) |
  | Served by PC / spilled | 0% / all | 98.6% / 25,973 |
  | PC allocation cost | - | $0.291 |
  | Cost per request, whole run | $2.15e-7 | $3.02e-7 (+40%) |

  - Per spike, PC period (start min, gap: C1 / C3 v3 felt; C3 v3 PC at onset vs peak
    concurrency): 64.53 (4.1): 3 / 0 (raise to 101 in progress); 70.84 (5.2): 0 / 0;
    77.46 (5.2): 0 / **15** (101 vs 87, lower just before); 84.80 (5.4): 0 / 2;
    90.34 (3.9): 0 / 0; **103.16 (11.0): 73 / 7** (120 vs 90); 107.63 (2.7): 0 / 0;
    110.94 (1.9): 0 / 7 (118 vs 66, lower just before); **137.44 (25.3): 46 / 22** (98
    vs 89, lower just before)
- Notes / anomalies:
  - Held-out confirmation: on a spike schedule not used to design C3 v3 or its
    capacity model, C3 v3 cut felt cold starts by 55% vs C1. The two sessions had
    similar warm-ups (291 vs 278), so this is not a session effect (PC-period / warm-up
    felt: C1 0.41, C3 v3 0.19).
  - The two spikes that cost C1 its cold starts (103.16, 137.44) went from 119 to 29.
    Spillover with spare PC again at the long-gap spike (137.44: 22 with PC above peak).
  - New: C3 v3 had 24 felt cold starts at three spikes where C1 had 0 (77.46, 84.80,
    110.94), all with PC above peak. In C1, those spikes come within ~5 min of the
    previous one and find its on-demand environments still warm; with PC serving the
    earlier spike there are fewer warm on-demand environments to absorb a spillover.
    Mechanism inferred, not measured.
  - Latency: on seed 9, C3 v3's P95/P99 match or beat C1's, inside and outside spikes;
    seed 9 C1 in-spike P95 was 87.1 ms against 60.5 on seed 7. So the in-spike gap of
    Known issue 19 is not seen on this pair; it may depend on the session or schedule
    rather than on PC alone.
  - C3 v3 has not run on `SEED=7`; the seed 7 C3 cell is C3 v2 (with Layer 5).
- Next step: C3 v3 on `SEED=7` so the final C3 has both schedules; then the steady row.

### Run: 2026-11-17-1
- Condition: C3 v3 (`c3v3` = Layers 1, 2, 3, 4 v2; no Layer 5), `--apply`
- Traffic pattern: spiky, `SEED=7`, identical to 2026-11-04-1 (C1), 2026-11-04-3 (C2),
  2026-11-06-1/-3 (L2, L23), 2026-11-10-2 (C3 v1), 2026-11-12-3 (C3 v2), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `c839860`,
  `LOCUST_PROCESSES=2`), run `20261117-0622_spiky_c3v3_apply`; fresh version 29;
  capacity model `ec2_spiky_run1_run2.json` (x 1.44), cap 120, `wait_for_ready`.
  CloudWatch export `data/processed/spiky_c3v3_seed7_apply_ec2_run1.csv`. Instance
  stopped by `autostop` after the S3 upload; PC none afterwards
- Duration / sample size: 155 min, 06:22:20-08:57 UTC, 3,204,033 requests, 0 failures
- Results, PC period (min 65-155) unless stated:

  | | C1 | L23 | C3 v1 | C3 v2 | C3 v3 |
  |---|---|---|---|---|---|
  | Felt cold starts (> 1 s) | 386 | 143 | 196 | 101 | **206 (-47%)** |
  | ... excluding the 64.95 spike (see notes) | 310 | 142 | 196 | 101 | **129 (-58%)** |
  | Warm-up control, min 0-63 (no PC) | 180 | 218 | 208 | 158 | 204 |
  | P95 / P99 (ms) | 54.9 / 68.2 | 78.3 / 109.7 | 90.7 / 119.0 | 81.0 / 111.4 | 81.4 / 111.0 |
  | P95 / P99 inside spikes (ms) | 60.5 / 79.1 | 94.9 / 124.7 | 107.0 / 138.9 | 97.1 / 127.9 | 97.8 / 127.0 |
  | P95 / P99 outside spikes (ms) | 46.0 / 55.3 | 47.4 / 68.4 | 46.3 / 70.9 | 46.4 / 69.0 | 45.4 / 59.7 |
  | Allocated PC, mean (min) | 0 | 101.7 | 92.1 | 109.5 | 101.7 (59) |
  | Served by PC / spilled | 0% / all | 95% / 87,514 | 93% / 119,455 | 97.5% / 44,635 | 95.2% / 86,323 |
  | PC allocation cost | - | $0.286 | $0.259 | $0.308 | $0.286 |
  | Cost per request, whole run | $2.16e-7 | $3.01e-7 | $2.93e-7 | $3.07e-7 | $3.00e-7 (+39%) |

  - Per spike (start min: C3 v2 / C3 v3 felt; v3 PC allocated at onset vs peak
    concurrency): **64.95: 0 / 77** (0 vs 127; raise to 100 still IN_PROGRESS);
    81.99: 24 / 46 (91 vs 74, lower just before); 88.30: 0 / 0; 96.00: 16 / 13;
    97.75: 0 / 0; 99.59: 0 / 0; 131.35: 26 / 39 (98 vs 84); 149.37: 33 / 31 (93 vs 86)
  - Actions: 22 raise, 26 lower, 22 keep, 22 held; one Layer 4 window restart (08:23)
- Notes / anomalies:
  - **Boundary spike.** The first decision lands in minute 63-64 and a raise takes
    ~2 min to READY. Spike 64.95 started 1.25 min after the first decision here
    (started at :20 s past the minute) but 2.0 min after it in C3 v2 (:05 s), whose PC
    was READY at onset. So 77 of the 206 come from the handover between warm-up and
    controller, set by the run's start second, not by the strategy. Seed 9 has the same
    exposure (64.53, PC 0 at onset in 2026-11-12-6; only 3 felt in C1 because its gap
    was 4.1 min). Report both counts; do not drop the spike silently.
  - Excluding the boundary spike, C3 v3 (129) sits between C3 v2 (101) and L23 (142),
    and well below C1 (310) and C3 v1 (196). The v2-v3 gap is mostly 81.99 (+22) and
    131.35 (+13), both with PC above peak (spillover with spare PC); this session's
    warm-up was also 29% higher than C3 v2's (204 vs 158). Not attributable to Layer 5
    on this evidence.
  - Layer 4 v2 fixed the C3 v1 failure: at 131.35 PC was 98 (v1: 38), felt 39 (v1: 101).
  - Latency (Known issue 19) is back on seed 7: in-spike P95 97.8 vs C1 60.5 ms, while
    on seed 9 C3 v3 matched C1. Outside spikes C3 v3 equals or beats C1.
- Next step: fix the PC handover so the first raise is READY before minute 65 (see
  proposal in chat 2026-11-17), then the steady row.

### Analysis: 2026-11-28-1 (handover-excluded count, no AWS run)
- What: `run_analysis.py` now also reports `pc_period_after_handover`: the PC period
  without minutes 65-67 and without any spike that started before minute 67 (with its
  `spike_window_s`). Rule in `evaluation.handover_end_minute: 67`: the first decision lands
  in minute 63-65 depending on the run's start second, plus `pc_ready_minutes` (2), so no
  condition can have PC before about minute 67 (Run 2026-11-17-1). Same rule for C1, C2
  and C3; reported beside `pc_period`, never instead of it.
- Re-ran all nine spiky runs (CloudWatch exports in `data/processed/`):

  | Run | Condition, seed | PC period felt | After handover | Warm-up |
  |---|---|---|---|---|
  | 2026-11-04-1 | C1, 7 | 386 | 310 | 180 |
  | 2026-11-04-3 | C2, 7 | 406 | 341 | 234 |
  | 2026-11-06-1 | L2, 7 | 144 | 144 | 183 |
  | 2026-11-06-3 | L23, 7 | 143 | 142 | 218 |
  | 2026-11-10-2 | C3 v1, 7 | 196 | 196 | 208 |
  | 2026-11-12-3 | C3 v2, 7 | 101 | 101 | 158 |
  | 2026-11-17-1 | C3 v3, 7 | 206 | 129 | 204 |
  | 2026-11-12-5 | C1, 9 | 119 | 119 | 291 |
  | 2026-11-12-6 | C3 v3, 9 | 53 | 53 | 278 |

- Notes: every other number reproduces the log; C2 gives 406 against 407 logged (the
  earlier scratch script; one request at a period boundary). On seed 9 the first spike
  (64.53) starts before the PC period and is already outside it, so nothing changes.
  After the handover, C3 v3 cuts felt cold starts by 58% on seed 7 (129 vs 310) and 55%
  on seed 9 (53 vs 119); C2 does not help on either measure (341 vs 310).

### Run: 2026-11-28-2
- Condition: C1 reactive baseline (no PC), `traffic`; first run of the steady row
- Traffic pattern: steady (`TrafficPatternShape`, `SEED=7`, `USER_RPS=10`, `NOISE_PCT=10`,
  `DRIFT_PCT=20`), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `5285da4`,
  `LOCUST_PROCESSES=2`), run `20261128-0723_steady_c1_traffic`; fresh version 30.
  CloudWatch export `data/processed/steady_c1_seed7_ec2_run1.csv` (fetched 2026-11-28,
  without PC metrics: C1 has no PC)
- Duration / sample size: 155 min, 07:23:42-09:58 UTC, 2,066,785 requests, 0 failures
- Results (`run_analysis.py`, `results/analysis/20261128-0723_steady_c1_traffic.json`):
  - Felt cold starts (> 1 s): warm-up (min 0-63) 20 (start-up), PC period (min 65-155)
    **1** (after handover also 1); on-demand inits 26 / 23
  - P95 / P99 / P99.9: warm-up 43.9 / 46.9 / 65.4 ms; PC period 43.8 / 46.6 / 64.2 ms
  - Cost per request: $2.115e-7 (no PC)
  - CloudWatch: 13,249 invocations/min mean (~221 req/s), concurrency 9-25 (median 19)
- Replay preview (no AWS, this run's CloudWatch data, `--history-start 2026-11-28T07:24`,
  pooled calibration x 1.26):

  | Condition | Actions (keep / raise / lower) | Configured env-min | Minutes usable PC < concurrency | Shortfall env-min |
  |---|---|---|---|---|
  | C2 | 85 / 5 / 3 | 1,477 | 70/91 | 325 |
  | C3 v3 | 58 / 19 / 16 | 1,705 | 53/91 | 171 |

  - C3 v3 Layer 3: 5 flagged minutes, 0 overrides; Layer 4: 0 restarts
- Notes / anomalies:
  - Reactive Lambda already serves steady traffic with 1 felt cold start in 91 minutes,
    so on the cold-start metric C2 and C3 have almost nothing to remove; any PC they
    allocate shows up as cost. Expected steady-row result, as for seasonal (2026-11-10-3).
  - Replay PC sits mostly just below measured peak concurrency (usable 15-20 vs median
    19), as in the seasonal replays (shortfall 223 env-min); the pooled calibration covers
    ~95% of minutes of its own fit, not of this run.
- Next step: C2 and C3 v3 steady apply runs, `SEED=7`, 155 min, same protocol.

### Run: 2026-11-28-3
- Condition: vanilla Prophet (C2), `--apply`; second run of the steady row
- Traffic pattern: steady, identical to 2026-11-28-2 (`SEED=7`, `USER_RPS=10`,
  `NOISE_PCT=10`, `DRIFT_PCT=20`), 155 min; CloudWatch invocations per minute mean 13,249
  in both runs
- Data source: EC2 load generator (c7i-flex.large, commit `1c1a608`,
  `LOCUST_PROCESSES=2`), run `20261128-1014_steady_c2_apply`; fresh version 31; capacity
  model `ec2_pooled_run1_run2.json` (x 1.26), cap 120, `wait_for_ready`. CloudWatch export
  (with PC metrics) `data/processed/steady_c2_seed7_apply_ec2_run1.csv`
- Duration / sample size: 155 min, 10:14:23-12:49 UTC, 2,066,889 requests, 0 failures;
  first decision 11:18; PC none after the run
- Results (C1 = 2026-11-28-2, same traffic), `run_analysis.py`:

  | Period | Condition | P95 / P99 / P99.9 (ms) | Felt cold starts (> 1 s) | On-demand inits |
  |---|---|---|---|---|
  | Warm-up 0-63 (no PC) | C1 | 43.9 / 46.9 / 65.4 | 20 | 26 |
  | | C2 | 43.8 / 46.8 / 66.4 | 20 | 31 |
  | PC period 65-155 | C1 | 43.8 / 46.6 / 64.2 | 1 | 23 |
  | | C2 | 43.1 / 46.5 / 61.5 | **0** | 12 |

  - PC: allocated mean 16.1 (min 15), configured 15-17; 71% of PC-period invocations on
    provisioned environments, 357,856 spilled
  - Actions: 81 keep, 6 raise, 4 lower, 1 held; no errors
  - Cost per request: C1 $2.115e-7, **C2 $2.308e-7 (+9.1%)**; PC allocation $0.045
  - Replay fidelity: the C2 replay on C1's data (2026-11-28-2) configured 1,509 env-min,
    the live run 1,494 (-1%)
- Notes / anomalies:
  - As expected from C1: one felt cold start to remove, and C2 removed it (1 -> 0), with
    P99 unchanged (-0.1 ms, below the session spread) and +9% cost. Like seasonal, PC
    only halves on-demand inits that users did not feel.
  - Autostop did not shut the instance down after the S3 upload (12:50 UTC); found
    running at 16:19 UTC and stopped by hand (~3.5 h idle EC2, ~$0.30; PC was already
    none). Cause not checked; check `tmux ls` / the autostop session on the next run.
- Next step: C3 v3 steady apply, `SEED=7`, 155 min, same protocol.

### Run: 2026-11-28-4
- Condition: enhanced Prophet C3 v3 (`c3v3` = Layers 1, 2, 3, 4 v2), `--apply`; completes
  the steady row
- Traffic pattern: steady, identical to 2026-11-28-2 (C1) and -3 (C2) (`SEED=7`,
  `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`), 155 min; CloudWatch invocations per
  minute mean 13,250 (C1 13,249, C2 13,249)
- Data source: EC2 load generator (c7i-flex.large, commit `f5bf6cb`,
  `LOCUST_PROCESSES=2`), run `20261128-1703_steady_c3v3_apply`; fresh version 32; capacity
  model `ec2_pooled_run1_run2.json` (x 1.26), cap 120, `wait_for_ready`. CloudWatch export
  (with PC metrics) `data/processed/steady_c3v3_seed7_apply_ec2_run1.csv`. Autostop as a
  fixed 170-min timer (sleep 10200) worked: instance stopped, PC none afterwards
- Duration / sample size: 155 min, 17:03:46-19:38 UTC, 2,066,980 requests, 0 failures;
  first decision 18:07
- Results, steady row (same traffic), `run_analysis.py`:

  | Period | Condition | P95 / P99 / P99.9 (ms) | Felt cold starts (> 1 s) | On-demand inits |
  |---|---|---|---|---|
  | Warm-up 0-63 (no PC) | C1 | 43.9 / 46.9 / 65.4 | 20 | 26 |
  | | C2 | 43.8 / 46.8 / 66.4 | 20 | 31 |
  | | C3 v3 | 42.4 / 45.5 / 63.5 | 20 | 35 |
  | PC period 65-155 | C1 | 43.8 / 46.6 / 64.2 | 1 | 23 |
  | | C2 | 43.1 / 46.5 / 61.5 | 0 | 12 |
  | | C3 v3 | 41.9 / 45.3 / 60.3 | **0** | 10 |

  | | C1 | C2 | C3 v3 |
  |---|---|---|---|
  | Allocated PC, mean (min) | 0 | 16.1 (15) | 19.0 (18) |
  | Served by PC / spilled (PC period) | 0% / all | 71% / 357,856 | 82.9% / 211,602 |
  | PC allocation cost | - | $0.045 | $0.053 |
  | Cost per request | $2.115e-7 | $2.308e-7 (+9.1%) | $2.338e-7 (+10.5%) |

  - C3 v3 controller: 64 keep, 15 raise, 13 lower; Layer 3 5 flagged minutes, 0
    overrides; Layer 4 0 restarts. One `no_data` tick at 17:03 (minute 0, before any
    CloudWatch data; warm-up, no effect)
  - Replay fidelity: C3 v3 replay on C1's data configured 1,741 env-min, live 1,749 (+0.5%)
- Notes / anomalies:
  - Steady row result: both forecasting conditions remove C1's single felt cold start, at
    +9-11% cost per request. The P99 differences (C3 v3 -1.3 ms vs C1) match the warm-up
    differences before any PC (C3 v3 -1.4 ms), so they are session effects, not PC:
    difference-in-differences C2 -0.1 ms, C3 v3 +0.1 ms.
  - Layer 3 and 4 stayed quiet, as they should on steady traffic (no spikes, no level
    shift beyond the 20% drift the sliding window already follows).
  - Same conclusion as seasonal: on predictable traffic reactive Lambda already serves
    almost every request warm; proactive PC only removes on-demand inits users do not feel.
- Next step: 3x3 table is complete except seasonal C3, which is v1 (2026-11-10-3). Decide
  whether to rerun seasonal with C3 v3 (replay predicts ~0.3% capacity difference).

### Run: 2026-11-30-1
- Condition: enhanced Prophet C3 v3 (`c3v3` = Layers 1, 2, 3, 4 v2), `--apply`; seasonal
  rerun so every C3 cell of the 3x3 uses the same version (C3 v1 seasonal: 2026-11-10-3)
- Traffic pattern: seasonal, identical to 2026-11-02-1 (C2), 2026-11-03-1 (C1) and
  2026-11-10-3 (C3 v1) (`SEED=7`, `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`,
  **`LOCUST_PROCESSES=1`** as in those runs), 155 min
- Data source: EC2 load generator (c7i-flex.large, commit `4741ae8`), run
  `20261130-0459_seasonal_c3v3_apply`; fresh version 33; capacity model
  `ec2_pooled_run1_run2.json` (x 1.26), cap 120, `wait_for_ready`. CloudWatch export (with
  PC metrics) `data/processed/seasonal_c3v3_seed7_apply_ec2_run1.csv`. Autostop timer
  worked; instance stopped, PC none afterwards
- Duration / sample size: 155 min, 04:59:54-07:35 UTC, 2,073,904 requests, 0 failures
- Results, seasonal row (`run_analysis.py`; C1/C2/C3 v1 re-analysed with it, see below),
  PC period (min 65-155):

  | | C1 | C2 | C3 v1 | C3 v3 |
  |---|---|---|---|---|
  | P95 / P99 / P99.9 (ms) | 46.5 / 50.8 / 83.9 | 45.0 / 47.8 / 67.3 | 45.3 / 48.9 / 80.2 | 43.9 / 48.0 / 72.5 |
  | Warm-up P99 (ms, no PC) | 50.4 | 48.4 | 48.9 | 47.6 |
  | P99 change, warm-up to PC period | +0.4 | -0.6 | 0.0 | +0.4 |
  | Felt cold starts (> 1 s) | 3 | 8 | 6 | **6** |
  | Warm-up felt (control) | 23 | 33 | 20 | 20 |
  | On-demand inits | 75 | 24 | 27 | 27 |
  | Allocated PC, mean (min) | 0 | 16.3 (7) | 18.6 (8) | 19.4 (10) |
  | Served by PC / spilled | 0% / all | 70.7% / 358,226 | 78.5% / 261,726 | 81.2% / 231,056 |
  | Cost per request, PC period | $2.14e-7 | $2.45e-7 (+15%) | $2.50e-7 (+17%) | $2.51e-7 (+17%) |
  | Cost per request, whole run | $2.14e-7 | $2.32e-7 (+8%) | $2.35e-7 (+10%) | $2.35e-7 (+10%) |

  - C3 v3 controller: 32 lower, 26 raise, 20 held, 14 keep; configured 10-30, 1,894
    env-min; Layer 3 12 flagged minutes, 6 overrides; Layer 4 v2 0 restarts (v1: 1). One
    `no_data` tick at minute 0 (no effect)
- Cost method (applies to the whole 3x3): seasonal costs logged up to 2026-11-10-3 were
  per request over minutes 65-155; spiky and steady costs were over the whole run (also
  `run_analysis.py`'s `cost_per_request_usd`). `run_analysis.py` now also writes
  `cost_per_request_pc_period_usd` (same formula over the PC period, with that period's
  PC-served share). Re-ran all 16 live runs: every other number unchanged (diff = the new
  field only). The PC-period figure for seasonal C2 / C3 v1 is $2.45e-7 / $2.50e-7 against
  $2.49e-7 / $2.54e-7 logged by the scratch script (-1.5%). Seasonal C2's PC metrics were
  re-fetched at 5-min resolution (1-min data past CloudWatch's 15-day retention):
  `seasonal_c2_apply_ec2_run1_5min.csv`; its PC-served share reproduces the logged 70.7%.
  Report both cost figures and say which; the PC period is where the strategies differ.
- Notes / anomalies:
  - C3 v3 matches C3 v1 on seasonal: 6 vs 6 felt cold starts, +4% PC, same cost, and its
    P99 change from warm-up equals C1's (+0.4 ms). Seasonal row conclusion unchanged:
    proactive PC does not reduce felt cold starts or P99 here and costs +15-17% per
    request in the PC period.
  - Layer 4 v2 made no restart where v1 made one, as intended (v2 restarts only on
    upward drift outside Layer 3's flagged minutes).
- 3x3 status: complete, all C3 cells C3 v3, `SEED=7` (spiky also `SEED=9` for C1, C3 v3).

### Analysis: 2026-12-03-1 (ap-south-1 prices, no AWS run)
- What: replaced the us-east-1 list prices in `evaluation.pricing` with ap-south-1 (Mumbai)
  list prices for x86_64 (`sandbox-lambda` sets no architecture), read from the AWS Pricing
  API (`get_products`, ServiceCode AWSLambda, regionCode ap-south-1; usage types `APS3-*`).
  | Price | us-east-1 (used until now) | ap-south-1 |
  |---|---|---|
  | Request | $2.0e-7 | $2.0e-7 |
  | On-demand duration, GB-s (first tier) | $1.66667e-5 | $1.66667e-5 |
  | PC allocation, GB-s | $4.1667e-6 | $4.4985e-6 (+8.0%) |
  | PC duration, GB-s | $9.7222e-6 | $1.04966e-5 (+8.0%) |
- Re-ran `run_analysis.py` on all 16 live runs (same command and CloudWatch exports as
  2026-11-30) and `plot_results.py`. Only cost fields changed (`pc_allocation_usd`,
  `cost_per_request_usd`, `cost_per_request_pc_period_usd`); C1 costs unchanged (no PC).
- Cost per request, PC period (minutes 65-155), premium over C1, us-east-1 → ap-south-1:
  | Pattern | C1 | C2 | C3 v3 |
  |---|---|---|---|
  | Steady | $2.12e-7 | +15% → **+17%** ($2.47e-7) | +18% → **+20%** ($2.53e-7) |
  | Spiky seed 7 | $2.16e-7 | +24% → **+27%** ($2.74e-7) | +69% → **+75%** ($3.77e-7) |
  | Spiky seed 9 | $2.14e-7 | — | +69% → **+75%** ($3.76e-7) |
  | Seasonal | $2.14e-7 | +15% → **+16%** ($2.49e-7) | +17% → **+19%** ($2.55e-7) |
- Conclusions unchanged: the ranking of conditions and the felt cold start / latency
  results do not depend on price; the PC premium grows ~2-6 points. All costs reported from
  now on are ap-south-1 list prices (no free tier, no Savings Plans).

### Analysis: 2026-12-03-2 (tail latency at spike onsets; P95/P99 rise inside spikes not confirmed on seed 9, no AWS run)
- Why: the research aim includes tail latency, but over the whole PC period felt cold starts are
  ~0.02% of requests (seed 7 C1: 386 of 1.84 M), too few to move P95 (5%) or P99 (1% = ~18,000
  requests): even P99.99 barely moves (C1 3,163 ms, C3 v3 3,114 ms). Their effect on the tail is
  only visible where they concentrate, the first seconds of each spike.
- What: `run_analysis.py` writes `pc_period_spike_onsets`: requests that start in the first
  `evaluation.spike_onset_window_s` = [0, 30] s of each spike (clipped to the spike), within the
  PC period. Same window for every condition. **Chosen after the main results were known:
  secondary analysis, reported beside `pc_period`, never instead of it.** Re-ran the nine spiky
  runs: diff = the new field only. `results_3x3.csv` gains `p99_spike_onsets_ms`,
  `p999_spike_onsets_ms`.
- Spike onsets, PC period:
  | Run | Requests | P95 | P99 | P99.9 | Felt |
  |---|---|---|---|---|---|
  | Seed 7 C1 | 238,049 | 61.5 | 96.2 | **3,153.5** | 385 |
  | Seed 7 C2 | 237,508 | 103.5 | 146.6 | 3,198.7 | 404 |
  | Seed 7 Layer 2 only | 245,022 | 102.3 | 141.7 | 694.3 | 140 |
  | Seed 7 Layers 2+3 | 241,755 | 97.1 | 142.1 | 682.3 | 143 |
  | Seed 7 C3 v3 | 241,153 | 102.2 | 145.5 | **722.3** (-77%) | 206 |
  | Seed 9 C1 | 224,253 | 80.9 | 117.4 | 613.9 | 119 |
  | Seed 9 C3 v3 | 229,072 | 69.4 | 114.0 | 566.1 (-8%) | 37 |
- Reading: on seed 7, C3 v3 cuts the far tail at spike onsets from ~3.2 s to ~0.7 s (P99.9),
  because cold starts are >0.1% of onset requests in C1 (385 of 238k) and they set P99.9 there.
  On seed 9, C1 had fewer onset cold starts (119), so P99.9 was already 614 ms and the gain is
  small. P95/P99 at onsets are not improved on seed 7 (61.5 / 96.2 C1 vs 102.2 / 145.5 C3 v3).
- Correction to Known issue 19 ("P95/P99 inside spikes rise whenever PC is allocated"): it rests
  on seed 7 only, where C1 is the low run (inside-spike P95 60.5 ms vs C2 102.5, C3 v3 97.8). On
  seed 9 there is no rise: inside-spike P95 C1 87.1 ms vs C3 v3 83.8 ms. The cause may be
  session-to-session variation in the C1 seed 7 run rather than PC. Check: repeat C1 spiky seed 7
  (Run 2026-12-0x, planned); if its inside-spike P95 is ~85 ms, the rise is not a PC effect.

### Run: 2026-12-03-3
- Condition: C1 reactive baseline (no PC), `traffic`; **repeat** of Run 2026-11-04 seed 7
  (`20261104-0439_spiky_c1_traffic`), planned in Analysis 2026-12-03-2 to test Known issue 19
- Traffic pattern: spiky, `SEED=7`, `USER_RPS=10`, `NOISE_PCT=10`, `DRIFT_PCT=20`, 155 min
  (identical schedule to the original: same 16 spike starts)
- Data source: EC2 load generator (c7i-flex.large, `LOCUST_PROCESSES=2`), run
  `20261203-0451_spiky_c1_traffic`; fresh version 34. meta.json records commit `2222fb7`;
  that commit was later reworded to `ab9c44b` (only the message changed; tree identical).
  CloudWatch export `data/processed/spiky_c1_ec2_run3.csv` (fetched 2026-12-03, with PC
  metrics: all 0). Instance stopped by `autostop`; PC none afterwards (checked)
- Duration / sample size: 155 min, 04:51:15-07:27 UTC, 3,197,853 requests, 0 failures
- Results (`results/analysis/20261203-0451_spiky_c1_traffic.json`), PC period (min 65-155):

  | | C1 original (11-04) | **C1 repeat (12-03)** | C3 v3 seed 7 (11-17) |
  |---|---|---|---|
  | Felt cold starts | 386 | **304** | 206 |
  | Felt, after handover (min 67+) | 310 | 231 | - |
  | Warm-up felt (min 0-63, no PC) | 180 | 141 | - |
  | P95 / P99, whole PC period (ms) | 54.9 / 68.2 | **86.9 / 115.6** | 81.4 / 111.0 |
  | P95 / P99 inside spikes (ms) | 60.5 / 79.1 | **104.1 / 132.4** | 97.8 / - |
  | P95 outside spikes (ms) | 46.0 | 45.0 | 45.4 |
  | P99.9 at spike onsets, 0-30 s (ms) | 3,153.5 | **3,120.8** | 722.3 |
  | Cost per request | $2.16e-7 | $2.13e-7 | $3.77e-7 |
  | Mean Lambda duration, PC period (CW) | 4.6 ms | 5.1 ms | 5.4 ms |

- Reading:
  - **Known issue 19 is not a PC effect.** With no PC at all, the repeat's inside-spike P95 is
    104.1 ms, the same level as C2 / C3 (~98-102 ms). The original C1 run (60.5 ms) was the
    outlier. Inside-spike P95/P99 varies by ~40 ms between sessions with identical traffic and
    configuration; outside spikes it does not (45-46 ms). Lambda duration differs by < 1 ms,
    so the variation is on the client / invoke path, not in the function.
  - Consequence: inside-spike and whole-period P95/P99 differences between conditions of
    the size seen so far (tens of ms) are within session-to-session noise and cannot be
    attributed to the scaling strategy from one run per cell.
  - **The spike-onset far-tail result replicates**: P99.9 at onsets 3,120.8 ms vs 3,153.5 ms
    in the original. C3 v3 (722.3 ms) is -77% against either C1 run.
  - Felt cold starts vary between C1 sessions too (386 vs 304, warm-up 180 vs 141). C3 v3's
    206 is -47% against the original and -32% against the repeat. Reporting both C1 runs
    (or their mean, 345 -> -40%) is more honest than picking one.
- Figures / 3x3 table not changed yet: `results_3x3.csv` still uses the original C1 for the
  seed 7 spiky cell (decision pending: original only, mean of both, or both shown).

### Analysis: 2026-12-03-4 (forecaster benchmark: Prophet vs auto-ARIMA, offline, no AWS run)
- Why: supervisor question (email 2026-12-03): with only 60 minutes of history, should the
  forecaster be a short-memory stochastic model instead of Prophet?
- Model: auto-ARIMA (`src/forecasting/arima_forecast.py`), refitted per window as
  auto.arima does (Hyndman & Khandakar 2008): d in 0..1 by KPSS test (5%), then p, q in 0..2
  by lowest AICc; constant (d = 0) or drift (d = 1); band = its own 95% prediction interval.
  Non-seasonal: 60 points hold only two 30-minute cycles, too few for seasonal ARIMA terms.
  Settings `forecasting.arima` in the config; statsmodels 0.15.0 added to requirements.
- Harness: `rolling_forecast` walk-forward, identical windows for every model (W = 60, H = 10,
  S = 1), new `--trim-edges` (first and last minute are partial), then
  `compare_forecasters --models ...` (now also reports horizons 6-9, the steps a live
  decision uses). One seed 7 run per pattern; the invocation series does not depend on the
  scaling condition, so the seasonal cell uses the C3 v3 export.
- Data: `steady_c1_seed7_ec2_run1`, `spiky_c1_ec2_run2`, `seasonal_c3v3_seed7_apply_ec2_run1`
  (83-85 origins each, 830-850 paired forecasts).
- Results (MAE in invocations per minute, horizons 6-9; skill = 1 - MAE_Prophet / MAE_benchmark):

  | Pattern | Prophet MAE | Auto-ARIMA MAE | Seasonal naive MAE | Skill vs ARIMA | Prophet closer (all h) | Coverage P / A |
  |---|---|---|---|---|---|---|
  | Steady | 1,005 | 1,091 | n/a | +0.079 | 60.4% | 92.1% / 90.9% |
  | Spiky | 11,168 | 11,498 | n/a | +0.029 | 54.7% | 89.5% / 89.5% |
  | Seasonal | 1,153 | 2,681 | 1,627 | +0.570 | 66.9% | 88.8% / 85.9% |

  - ARIMA orders chosen (h = 1 origins): steady mostly (0,0,1), (1,0,0), (2,0,1); spiky
    (1,0,0) in 50 of 83; seasonal (2,0,2) in 68 of 85.
- Notes:
  - Steady: near tie (Prophet 8% less error). Without structure to learn, both models
    reduce to a level plus noise.
  - Spiky: tie; both miss the spikes (MAPE ~53%). Spikes are not predictable from the
    previous hour by either model, which is why Layer 3 (z-score override) exists, not a
    reason to prefer either forecaster.
  - Seasonal: ARIMA is closest to Prophet 1 minute ahead (1,493 vs 1,107) and its error
    then rises to ~2,700 by 6-9 minutes: a short-memory model reverts
    to the window mean and cannot anticipate the next turn of the cycle. Prophet's error is
    flat across horizons because its seasonal term carries the cycle forward. Decisions use
    6-9 minutes ahead, so that is where the comparison matters.
  - Limitation: one run per pattern; seasonal ARIMA (SARIMA) not tested (needs more than two
    cycles of history).
- Figures:

  ![Prophet vs auto-ARIMA vs seasonal naive, seasonal](../results/rolling_forecast/seasonal_c3v3_seed7_apply_ec2_run1_comparison_snaive_arima.png)

  *Mean absolute error (invocations per minute) by forecast horizon on the same walk-forward
  origins, seasonal seed 7. The shaded band marks horizons 6-9, the steps a scaling decision
  uses. Lower is better.* ARIMA starts close to Prophet one minute ahead and more than doubles
  its error by six minutes; Prophet stays flat. Steady and spiky figures:
  `results/rolling_forecast/{steady_c1_seed7_ec2_run1,spiky_c1_ec2_run2}_comparison_arima.png`.

### Run: 2026-12-03-5 (demo rehearsal, not a result)
- Purpose: watch the live dashboard (Live tab, dark theme) while a controlled run hits the
  Lambda. Not part of the 3x3: 90 min instead of 155, so the spike schedule differs from
  every seed 7 result run (the generator places spikes over the run's own duration).
- Condition: C3 v3 (`c3v3 apply`), spiky, `SEED=7`, 90 min, commit 37cb451, c7i-flex.large
- Run: `20261203-1709_spiky_c3v3_apply`, Lambda version 35, 1,825,511 requests, 0 errors.
  Autostop cleaned up (PC deleted, instance stopped); verified with `session.sh status`.
- CloudWatch export: `data/processed/spiky_c3v3_seed7_demo90_apply_ec2_run1.csv`; added to
  `demo.cloudwatch_exports`, so the Replay tab can play it.
- Results (`results/analysis/20261203-1709_spiky_c3v3_apply.json`):

  | Period | Requests | P95 ms | P99 ms | Felt cold starts |
  |---|---|---|---|---|
  | Warm-up (0-63) | 1,433,952 | 80.3 | 111.2 | 212 |
  | PC period (65-90) | 361,034 | 41.3 | 45.4 | 0 |

  - First decision 18:13 (minute 64): `yhat_upper` 71.6k/min -> target 120 (the cap),
    READY by 18:15. PC then fell steadily to 70-79 as the big early spikes left the 60-minute
    window (12 lowers, 9 raises); mean allocated 94.1, min 69. PC served 100% of PC-period
    invocations, 0 spilled. PC allocation $0.079.
- Notes:
  - No spike fell in the PC period: all nine started by minute 57.3, so the 0 felt cold
    starts test nothing about spikes. Base traffic alone is served by PC as expected.
  - For a live demo, pick a seed whose spikes land after PC is READY (minute 67). Checked
    offline with `TrafficPatternShape` at 90 min: seed 27 -> spikes at 71.7, 73.8, 80.1,
    84.2; seed 5 -> 70.0, 79.3, 83.0; seed 2 -> 73.5, 83.5, 84.1. Seed 7 at 90 min has none.
  - Dashboard: badge none -> IN_PROGRESS -> READY in < 2 min, matching the 84 s scale-up;
    "PC in use" tracked peak concurrency exactly (e.g. 16 = 16 at 18:27).

### Analysis: 2026-12-04-1 (do the chosen settings hold up? offline, no AWS run)
- Why: back every design choice for PP2. Full list with sources: `docs/DESIGN_DECISIONS.md`.
- Method: `python -m src.evaluation.design_checks` (settings in `design_checks`), replayed on recorded runs;
  output `results/analysis/design_checks.json`. These checks were made after the settings were chosen.
- Results:
  - Window 30/45/60/90 min, error at the decision's steps: spiky 86/72/60/57%, seasonal 17/9.5/8.3/7.9%,
    steady 8.6/7.1/6.7/6.3%. 60 min is reasonable; 90 is slightly better but starts 30 min later.
  - Band 80/90/95/99% on spiky: 4/7/9/13 of 14 spike minutes covered, mean PC 86/99/108/119. 99% looks better
    for 10% more PC; not tested live. `confidence_interval` comment corrected: 95% is not Prophet's default (80%).
  - Felt cold-start limit: 750-2500 ms gives 575-561, so 1 s is not a sensitive choice.
  - **Constant PC with C3's mean covers as many minutes as C3 on spiky traffic** (88 of 88 for both, seeds 7 and 9),
    worse on seasonal (51 vs 66 of 88), equal on steady (37 vs 36). Coverage is not a cold-start count (Known issue
    17), so the live fixed-PC run is still needed, and now matters more.
- Literature: the gap "no published controller forecasts PC for Lambda" is wrong (Kyrychenko et al. 2025; Saravana
  Kumar and Samy 2025). PP2 deck corrected; the proposal and thesis wording still need it.

### Analysis: 2026-12-09-1 (cost-benefit and break-even; PP2 panel request, offline, no AWS run)
- Why: the PP2 panel asked for a cost comparison users can apply: what the system costs against what
  they lose without it.
- Method: `python -m src.evaluation.cost_benefit` (settings in `cost_benefit`), on the
  `results_figures.cells` runs, PC period, ap-south-1 list prices. Measured: extra cost and felt cold
  starts avoided per million requests vs C1. Not measured: what a felt cold start costs a business
  (sandbox-lambda has no users), so it is an input and the result is a break-even:
  extra cost per M ÷ cold starts avoided per M. Example workload values in the config are assumptions.
- Output: `results/figures/fig7_break_even.{png,pdf}`, `results/figures/cost_benefit.csv`; dashboard tab
  "$ Cost calculator" (user enters monthly requests and value per cold start).
- Results (break-even value per felt cold start):
  | Pattern | C2 | C3 v3 |
  |---|---|---|
  | Steady | $0.044 (1 → 0 felt) | $0.052 (1 → 0 felt) |
  | Spiky seed 7 | never (386 → 406) | **$0.0017** (386 → 206) |
  | Spiky seed 9 | — | **$0.0046** (119 → 53) |
  | Seasonal | never (3 → 8) | never (3 → 6) |
  - Example (100 M requests/month, 1% abandon × $1 = $0.01 per felt cold start): spiky C3 costs
    $16.17/month extra and avoids ~9,700 felt cold starts ($97.15), net +$80.98; steady C3 net -$3.36;
    seasonal C3 net -$4.13.
- Reading: C3 pays off on spiky traffic even if a felt cold start is worth only ~0.2-0.5 cents; on
  steady and seasonal traffic there are almost no cold starts to avoid, so the extra PC is not worth it.
  Same conclusion as fig5, now in units a user can apply.
- Limits: one run per cell; steady rests on a single cold start; scaling per million assumes the run's
  traffic shape; list prices without free tier or Savings Plans; value per cold start is the user's
  assumption (any industry latency/revenue figure needs a cited source).

### Analysis: 2026-12-18-1 (few-shot LSTM vs Prophet; supervisor request, offline, no AWS run)
- Why: supervisor (email after PP2) asked for an LSTM with few-shot learning, compared with the
  existing approach. Few-shot also targets the no-history weakness: Prophet's controller waits 60 min.
- Method: `python -m src.evaluation.fewshot_eval` (settings `forecasting.lstm`, `forecasting.fewshot`),
  plus `rolling_forecast --model lstm --trim-edges` and `compare_forecasters --models lstm` on the same three
  traces as the ARIMA benchmark (2026-12-03-4). LSTM: 15-min input, 1 layer x 32, quantile outputs
  (2.5/50/97.5%, pinball loss), each window scaled by its input mean. Pre-trained leave-one-pattern-out
  (the tested pattern never seen; 917-2011 windows from 9-18 traces), output layer fine-tuned on the pairs
  before each origin. Compared: few-shot, zero-shot (pre-trained only), from scratch (this trace only),
  Prophet (C2 model, window min(t, 60)), seasonal naive (seasonal only). torch 2.16.0, seed 42; reruns identical.
- Output: `results/fewshot/` (fewshot_summary.csv, fewshot_meta.json, fewshot_wmape.{png,pdf}, per-trace
  forecasts); `results/rolling_forecast/*_lstm_*` and `*_comparison_lstm*`.
- Results, wMAPE at the decision's 6-9 min ahead (%), by minutes since the function started:
  | Pattern | Model | 15-29 | 30-44 | 45-59 | 60+ |
  |---|---|---|---|---|---|
  | Steady | Prophet | 9.4 | 7.0 | 6.1 | 7.3 |
  | Steady | LSTM few-shot | 15.9 | 13.7 | 9.5 | 14.3 |
  | Steady | LSTM scratch | 10.7 | 7.2 | 6.0 | 8.5 |
  | Spiky | Prophet | 74.3 | 59.2 | 50.3 | 56.2 |
  | Spiky | LSTM few-shot | 125.0 | 50.8 | 105.4 | 99.7 |
  | Spiky | LSTM scratch | 65.2 | 59.5 | 37.7 | 48.7 |
  | Seasonal | Prophet | 237.5 | 13.5 | 8.7 | 8.6 |
  | Seasonal | LSTM few-shot | 78.2 | 96.2 | 102.7 | 86.0 |
  | Seasonal | LSTM zero-shot | 65.0 | 60.3 | 71.5 | 63.2 |
  | Seasonal | Seasonal naive | - | 13.7 | 14.7 | 12.2 |
  - Standard 60-min regime (compare_forecasters, all origins): Prophet beats the few-shot LSTM on every
    pattern: skill 0.49 steady, 0.44 spiky, 0.90 seasonal (h6-9); Prophet closer in 71-94% of forecasts.
- Reading:
  1. Pre-training on other patterns did not help: few-shot was worse than from-scratch on steady and spiky
     (negative transfer). With only three synthetic patterns, the other two are too unlike the tested one.
  2. The only place an LSTM beat Prophet: seasonal at 15-29 min (zero-shot 65% vs Prophet 238%; Prophet's
     30-min seasonality fitted on under one cycle fails), and from-scratch on spiky at 45+ min (38-49% vs
     50-56%, fewer minutes above the upper band: 3-8% vs 7-11%).
  3. Seasonal LSTM error peaks every 30 min (fig, panel c): a 15-min input is half a cycle, so the model
     cannot know the phase and overshoots at each turn. A design limit, not noise.
- Limits: one trace per pattern; LSTM settings set once, not tuned (input length matters most, see 3);
  synthetic patterns are a poor pre-training source. Fairer next tests: input >= 30 min; pre-train on other
  runs of the same pattern (a "similar function"); a real multi-function trace (e.g. Azure Functions 2019).

### Analysis: 2026-12-18-2 (few-shot LSTM, fairer tests: 30-min input, same-pattern pre-training; offline)
- Why: 2026-12-18-1 left two objections open: a 15-min input cannot see a 30-min cycle, and other-pattern
  pre-training may simply be the wrong source.
- Method: `fewshot_eval` with `--input-minutes 30` and/or `--pretrain-source same_pattern`; outputs in
  `results/fewshot/{in30_other,in15_same,in30_same}/` (2026-12-18-1 = in15_other, `results/fewshot/`).
  Same-pattern pre-training uses other runs of the tested pattern, minus copies of its traffic: a trace is a
  copy when its minute-to-minute changes correlate > 0.3 with the test trace's
  (`fewshot.shared_traffic_max_corr`; values cluster at 0.43-1.0 and -0.30-0.24, one at 0.31, left out).
  Left: spiky 6 traces (622-712 windows), seasonal 2 (106-136 windows), steady none (all runs seed 7), so
  steady has no pre-trained variant in the same-pattern runs. Prophet numbers are identical across variants.
- Results, wMAPE at 6-9 min ahead (%), 60+ min since start (15-29 min in brackets where the input allows):
  | Pattern | Prophet | Best LSTM (variant) | 15-29 min: Prophet vs best LSTM |
  |---|---|---|---|
  | Steady | 7.3 | 7.2 scratch (in30) | 9.4 vs 10.7 |
  | Spiky | 56.2 | **39.9 zero-shot (in30_same)** | 74.3 vs **47.3** zero-shot (in15_same) |
  | Seasonal | **8.6** | 39.0 zero-shot (in30_same) | 237.5 vs **49.1** zero-shot (in15_same) |
  - Spiky, in30_same, 60+: zero-shot LSTM closer than Prophet in 65% of paired forecasts; above the upper band
    4.2% vs 10.5% of minutes, coverage 94.0% vs 89.5%, but mean yhat_upper 29% higher (3.36 vs 2.60 x mean
    traffic), so part of the gain is extra provisioning.
- Reading:
  1. The pre-training source decides it: same-pattern pre-training removes the negative transfer
     (spiky few-shot 99.7% -> 48.0% at 15-min input). Transfer works between similar functions only.
  2. Spiky: a pre-trained LSTM forecasts better than vanilla Prophet from minute 15 on. This is the one
     pattern where Prophet is clearly beaten, and it is the pattern where C3 matters most live.
  3. Seasonal: the 30-min input helps (zero-shot 63.2 -> 39.0%) but Prophet stays ~4.5x better once it has a
     full cycle; seasonal naive (12.2%) also beats every LSTM. Before 30 min, every LSTM beats Prophet.
  4. Steady: no practical difference.
  5. Fine-tuning the output layer rarely beat zero-shot (it did only on spiky 30-44 at 15-min input): with
     a handful of pairs it overfits. Pre-training carries the benefit, not the few-shot step.
- Limits: one test trace per pattern; seasonal same-pattern pre-training saw only 2 traces; compared with
  vanilla Prophet (C2's model), not C3's layers; forecast error only, no replay of PC or cold starts.

### Analysis: 2026-12-27-1 (one-metric ranking of all forecasters; supervisor request, offline, no AWS run)
- Why: the supervisor asked for all time-series models to be presented together and the most accurate one
  highlighted. 2026-12-03-4 reported ARIMA in MAE and 2026-12-18-2 reported LSTM in wMAPE, so no single
  ranking existed.
- Method: wMAPE (sum |y - max(0, yhat)| / sum y) at 6-9 min ahead, recomputed from the saved rolling
  forecasts in `results/rolling_forecast/` (`<run>_forecasts.csv` = Prophet, `_arima_`, `_snaive_`), on the
  same test runs as 2026-12-18-2 (seasonal_c3v3_seed7_apply_ec2_run1, spiky_c1_ec2_run2,
  steady_c1_seed7_ec2_run1). Same origins for every model (340 / 332 / 340 forecasts). Prophet reproduces
  the 2026-12-18-2 values exactly, so the numbers are comparable. No new model fits.
- Results, wMAPE at 6-9 min ahead (%), 60+ min since start:
  | Pattern | Prophet | auto-ARIMA | Seasonal naive | Best LSTM (2026-12-18-2) | Most accurate |
  |---|---|---|---|---|---|
  | Steady | 7.3 | 7.9 | - | 7.2 | tie (Prophet / LSTM) |
  | Spiky | 56.2 | 57.8 | - | **39.9** | pre-trained LSTM |
  | Seasonal | **8.6** | 20.1 | 12.2 | 39.0 | Prophet |
- Reading: Prophet is the most accurate on seasonal traffic and ties on steady; on spiky traffic a
  same-pattern pre-trained LSTM wins and Prophet and ARIMA are about equal. Ranking matches the MAE results
  of 2026-12-03-4.
