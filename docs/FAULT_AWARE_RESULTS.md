# Fault-aware experiment, initial run
Run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48087475637 at 9bc9b35: actual historical training and evaluation completed; workflow failed subsequently on MLflow SQLAlchemy 2.1.10 import of FallbackAsyncAdaptedQueuePool. Registry not validated. Pin SQLAlchemy to 2.0 series and retry; preserve audit/report even if tracking fails. No claims of successful registry yet.

Oct 15–18 UTC, M15; augmented training examples 26,845 (correlated, not unique independent observations). Test metrics:

| Scenario | Examples | Point MAE m | Coverage | Mean width m |
|---|---:|---:|---:|---:|
| Clean | 7827 | 129.95 | 89.79% | 529.28 |
| 30s delay | 7601 | 144.59 | 90.87% | 597.60 |
| 20% dropout | 6220 | 129.16 | 89.92% | 528.31 |
| Combined | 6005 | 144.96 | 91.01% | 596.46 |
| 180s delay | 0 | N/A | N/A | N/A |

Clean median 161.01 m; point MAE reduction approximately 19.3%. Clean and dropout coverage still miss 90%; no promotion. Formal audit on rerun pending. Comparisons to prior days are not paired causal evidence of improvement. Fresh test partitions are now consumed and must not be used for tuning. Native point candidate only; no quantile artifacts, stop ETA, live data or deployment. Dashboard HTTP tests passed (61 total) in run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48087633781; browser testing pending.