# Multi-day calibration evidence — 2026-12-09
Run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48213207846 passed execution at 8f3c044. Six previously evaluated development days, 163,078 augmented training examples. Fresh calibration Dec 2/3, fresh test Dec 4/6. 100,000 raw observations across ten selected partitions; 40,000 on fresh days. Pooled clean point MAE 115.89 m vs development median 160.28 m (27.7% lower). Pooled:
| Scenario | N | Coverage | Width m |
|---|---:|---:|---:|
| Clean |15525|88.76%|486.45|
| Delay |14848|89.61%|554.62|
| Dropout |12370|88.78%|486.17|
| Combined |11874|89.46%|555.11|
Every width gate passed, every pooled coverage gate failed; individual Dec 4 clean/dropout failed and Dec 6 all coverage failed. Stale180 no eligible examples. No research selection or production promotion. Dec 2–8 fully reserved; subsequent experiments must use later completed data, not tune on these results. Reproduction at pinned revision allowed, not new holdout evidence.