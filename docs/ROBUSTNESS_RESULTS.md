# Verified fresh-day GPS fault and uncertainty results
2026-12-08; run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48086314573 at 3c8187e; candidate gate run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48086469066 at fba9f04. Public TransitLab NYC historical M15 data; October 11–14 UTC, 10,000 accepted observations per partition. No prior test windows reused. Train 7,782, validation 6,802, calibration 7,556, test 7,550. GPS displacement only, not stop ETA.

| Scenario | Eligible examples | Point MAE m | Fixed residual coverage | Quantile interval coverage | Quantile width m |
|---|---:|---:|---:|---:|---:|
| Clean | 7,550 | 130.10 | 89.18% | 88.26% | 497.51 |
| 30s delay | 7,454 | 165.92 | 82.47% | 78.72% | 503.88 |
| 20% dropout | 6,065 | 128.71 | 89.12% | 88.43% | 497.54 |
| Combined | 5,991 | 165.12 | 82.19% | 78.85% | 501.86 |
| 180s delay | 0 | N/A | N/A | N/A | N/A |

Clean historical-median MAE 193.24 m, LightGBM 130.10 m (32.7% reduction). Quantile conformal intervals narrower but lower coverage than fixed residual in clean and delay scenarios. Both fail nominal coverage. Scenario prediction times and eligible cohorts differ, so this is not a paired causal comparison. Validation interval statistics use a later calibration day and are descriptive only; test is later than calibration. No unconditional coverage guarantee. Retrospective eligibility, first-N sampling and one route limit external validity.

Research gate decision BLOCKED: clean_coverage, delay_30s_coverage, drop_20pct_coverage, combined_coverage. Production promotion and live serving false. Report SHA-256 a74d3a71c8f4c0b69a59df38e79ee614b7f42e54bcc85d4b52855e063b93e2b7. Do not tune against these test dates; next study must use fresh disjoint dates, and compare fault-aware training and calibration. Thresholds are provisional engineering decisions, not MTA requirements.

Unit/fixture tests: 59 passed at 64f59d9, https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48086636603. Delayed-outcome monitoring validated only on fixtures, no live alerts or automatic retraining. No model registry, trained serving artifact, historical GTFS labels or live access. No independent reviewer or separate agents executed. Raw data and reports from CI are ephemeral; attribution and MTA terms remain applicable.