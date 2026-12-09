# Verified movement pilot results — 2026-12-08

Source: TransitLab NYC October 6, 2026 UTC bus position archive; M15; 10,000 archived observations. Archive SHA-256 527f27a631672647c74e427283cc318e76ca6c49db3f5313391a0d59b169012e. Not live data.

Task: displacement from latest known position to first observed GPS position 60–90 seconds after prediction time. This is NOT stop ETA. Fixed models, chronological split and unavailable-label purge.

7,720 eligible examples; train 4,616; validation 1,522; test 1,547; purged 35.

| Model | Test MAE (m) | Test RMSE (m) |
|---|---:|---:|
| Training median | 182.20 | 224.82 |
| Constant speed | 270.71 | 365.07 |
| Histogram gradient boosting | 131.55 | 167.44 |

Relative MAE reduction vs the strongest evaluated baseline: 27.8%. Source: https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48079997122 (198f07c).

Fixed residual calibration, nominal 90%: calibration radius 426.51 m; empirical test coverage 98.32%; mean interval width 768.88 m; 1,547 test examples. High coverage with wide intervals does not establish operational usefulness. Temporal dependence prevents claiming an unconditional conformal guarantee.
Source: https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48080177873 (4328d04).
34 unit tests passed: https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48080178033.

Limitations: single sampled day and route, retrospective eligibility, variable target horizon, recurring vehicles, no stop labels, no route-held-out validation, no persistent model registry or deployment. The same test window was reused for the predefined interval extension; do not tune future models against it. Need fresh multi-day chronological holdout, baseline comparisons, interval sharpness evaluation, and independent review before promotion. Historical GTFS archive access and live MTA credentials remain blockers.
