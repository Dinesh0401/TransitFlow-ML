# Verified sequence benchmark
Run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48090308354 at d270e34, October 19–22 UTC, 40,000 accepted M15 GPS records; 14 clock-inverted records excluded in Oct 21 partition; other three partitions zero. Train 7478, validation 7307, calibration 7328, test 7320. All candidates use identical sequence-eligible samples.

| Model | Validation MAE m | Test MAE m | Test RMSE m |
|---|---:|---:|---:|
| Median | 186.27 | 186.08 | 234.38 |
| Constant speed | 258.94 | 254.84 | 345.12 |
| Latest LightGBM | 116.37 | 123.43 | 165.14 |
| Sequence LightGBM | 114.70 | 121.64 | 162.42 |
| TCN | 126.11 | 128.26 | 173.12 |

TCN 2233 parameters, validation-selected epoch 12. Sequence LightGBM selected on validation, 34.6% test MAE reduction vs median. TCN did not outperform trees. Selected model fixed residual interval coverage 90.25%, mean width 491.27 m, calibration radius 263.89 m. Clean held-out cohort only, no fault robustness validation or production promotion. No distribution-free temporal guarantee. Results for displacement, not stop ETA. No tuning on these consumed dates; GNN requires defensible graph construction and new dates. No independent review.
