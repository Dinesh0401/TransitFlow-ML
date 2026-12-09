# Verified multi-day movement research results
2026-12-08. GitHub Actions run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48082351352 at commit 0e912a1.

Four public TransitLab UTC partitions October 7–10: 354,710,607 bytes, 19,421,795 source Parquet rows. Sampled up to 10,000 M15 observations per partition (40,000 input observations). Eligible examples 30,331: training 7,481, validation 7,641, calibration 7,593, test 7,616. No label purges necessary across these separated windows. October 6 exploratory data excluded.

| Candidate | Validation MAE m | Test MAE m | Test RMSE m | Test P90 absolute error m |
|---|---:|---:|---:|---:|
| Train median | 180.84 | 166.33 | 212.34 | 324.49 |
| Constant speed | 249.59 | 233.71 | 315.41 | 518.25 |
| Histogram gradient boosting | 115.67 | 125.50 | 169.62 | 285.51 |
| Without freshness/gap | 116.27 | 126.49 | 171.72 | 286.89 |
| LightGBM | 115.23 | 125.69 | 170.41 | 288.21 |

LightGBM selected on validation only; test MAE 24.4% below median. HGB happens to score slightly better on test but must not be selected on that basis. Freshness/gap ablation difference about 1.0 m MAE; no robust advantage established. The selected candidate's residual interval has nominal 90% coverage, actual 87.25%, radius 259.14 m, mean width 485.93 m. Target missed; promotion blocked. Do not tune on this holdout; use future disjoint partitions.

Task remains retrospective GPS displacement, not stop ETA. First-N sample biases, single route, variable horizon and repeated vehicle/trip identities limit inference. No independent research review or live model verification. Archive data on ephemeral runners; report artifacts have bounded retention. Attribution and upstream MTA terms remain applicable.

Serving foundation: 44 fixture/unit tests passed at 30e9528, https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48082593306. Shared feature calculation and constant-speed replay endpoint only; no trained model loaded or promotion.
