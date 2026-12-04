# Why each choice was made

Preparation notes for questions, not thesis text. "Type" says how strong the backing is:
**Tested** = compared with alternatives on our data · **Measured** = follows from a measurement ·
**Published** = supported by a source · **Convention** = standard value, not tuned · **Assumption** = our decision.

Offline tests: `python -m src.evaluation.design_checks` -> `results/analysis/design_checks.json`.

## Research position

| Choice | Why | Evidence | Type |
|---|---|---|---|
| AWS Lambda | AWS offers no predictive scaling for it | [Application Auto Scaling page for Lambda](https://docs.aws.amazon.com/autoscaling/application/userguide/services-that-can-integrate-lambda.html) lists only target tracking and scheduled scaling | Published |
| Act before traffic arrives | AWS target tracking needs a burst to last 3 min and 3 data points | [Lambda guide](https://docs.aws.amazon.com/lambda/latest/dg/provisioned-concurrency.html) | Published |
| Research gap | Not "first to forecast for Lambda": [Kyrychenko et al. 2025](https://ceur-ws.org/Vol-3963/paper7.pdf) (queue metrics, DeepAR, fixed steps) and [Saravana Kumar & Samy 2025](https://doi.org/10.1002/cpe.8392) (abstract read only) did. Ours compares reactive, plain and enhanced forecasting on three patterns, with cost | Two searches on 2026-12-04, not a systematic review | Published |
| Steady and daily traffic | Azure: about half of invocations are constant, plus clear daily and weekly patterns | [Shahrad et al. 2020](https://arxiv.org/pdf/2003.03423), section 3.3 | Published |
| Spiky traffic | Alibaba: a gaming application jumped from 22 to 485 requests/s. Ours is milder (5x) | [FaaSNet 2021](https://arxiv.org/pdf/2105.11229), section 2.2 | Published |

## Forecasting and scaling

| Choice | Why | Evidence | Type |
|---|---|---|---|
| Prophet | Learns repeating patterns and gives an upper bound | Error vs ARIMA: seasonal 9% vs 26%, steady 8% vs 8%, spiky 53% vs 56% (Analysis 2026-12-03-4) | Tested |
| 60-minute window | Most of the accuracy without a longer wait | Error at 30/45/60/90 min: spiky 86/72/60/57%, seasonal 17/9.5/8.3/7.9%, steady 8.6/7.1/6.7/6.3%. 90 is slightly better but delays the first decision by 30 min | Tested |
| Retrain every minute | CloudWatch reports Lambda once a minute | - | Measured |
| Plan 2-5 min from now | Capacity took 84 s to become ready; newest data is ~4 min old | Run 2026-09-28-2; decision logs | Measured |
| 95% upper bound | Covers more spikes for more capacity | Spiky, 80/90/95/99%: 4/7/9/13 of 14 spike minutes, mean PC 86/99/108/119. **99% covers more for 10% more PC**; not run live. (95% is not Prophet's default, which is 80%) | Tested |
| PC = (0.17 + 0.053 x req/s) x 1.26 | Straight-line fit to 188 measured minutes, margin covers 95% of them | 78 of 94 minutes on an unseen run | Measured |
| Cap of 120 PC | Limits cost above the highest warm minute (112) | Run 2026-11-04-1 | Measured |
| Layer 3 at 2 sigma | Flags roughly the most unusual 5% | Not tuned | Convention |
| Layer 4 settings (10 min check, 30 min minimum) | One false restart per ~100 min by design; 30 min is one full cycle | Calculated, not tuned; no clear gain in results | Convention |

## Experiment

| Choice | Why | Evidence | Type |
|---|---|---|---|
| Cold start = response over 1 s | Normal replies take under 0.1 s, cold starts ~3 s | Limits of 750-2500 ms count 575-561 | Tested |
| 155-minute runs | 63 min warm-up, then three 30-min cycles | 95 min gave only one rise to compare (Run 2026-11-01-1) | Measured |
| Locust | Python, custom traffic shapes | Also used by Kyrychenko et al. | Convention |
| C1 = plain on-demand scaling | What a Lambda user gets by default | Target tracking not tested | Assumption |
| 30-minute "day" | Several cycles in one run | Real days are 24 h | Assumption |
| 3 s simulated start-up | Stands in for a slow-starting function | Not a real application | Assumption |
| 10% noise, 20% growth | Without it, copying the last cycle beat Prophet 3x | Values themselves are ours | Assumption |

## Weakest points: prepare these

1. **"Would a fixed number of environments do as well?"** On spiky traffic, probably yes. C3 averaged 102 PC and
   covered 88 of 88 minutes; a constant 102 also covers 88 of 88 (seed 9: 104, same result). What C3 adds is choosing
   the level by itself: 19 on steady, 10-27 on seasonal (66 of 88 minutes covered, constant 51), ~102 on spiky.
   Coverage is not a cold-start count, so a live fixed-PC run is still needed.
2. **Steady traffic:** PC was below the peak in 52 of 88 minutes, far from the 95% the margin was designed for.
   On-demand environments absorbed it, with no cold starts.
3. **One run per scenario**, and the same C1 run gave 386 and 304 cold starts.
