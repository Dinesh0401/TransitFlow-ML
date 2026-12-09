# Width calibration results
Run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48104691736 at 3d418a9 completed. Training Nov 27, validation Nov 28, calibration Nov 29, final test Dec 1. Nov 30 failed preflight (556 accepted, two rejected clock inversions; only 104 clean examples). 40,000 selected raw observations. On the test cohort:
| Scenario | N | Fixed coverage | Fixed width m | Signed normalized coverage | Signed normalized width m |
|---|---:|---:|---:|---:|---:|
| Clean | 7620 | 79.37% | 537.42 | 79.38% | 539.80 |
| Delay | 7296 | 86.58% | 620.97 | 86.35% | 620.97 |
| Dropout | 6150 | 79.33% | 536.03 | 79.32% | 538.36 |
| Combined | 5893 | 86.92% | 620.03 | 86.66% | 620.03 |

All four coverage gates failed, delay/combined width gates failed. Candidate BLOCKED, not a deployment. The new method did not improve the width-coverage tradeoff versus matched fixed-radius comparison on this test. Prior experiment dates cannot be used as new untouched evaluation. Further work needs a predeclared multi-day calibration protocol and sufficient new data; do not repeatedly tune on test metrics. Unit suite 127 passed and scoped security CI succeeded at 3d418a9.