# Freshness-stratified calibration results
Run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48103593703 at 66b4b1e. Four preflight-selected fresh UTC dates (Nov 21, 22, 24, 26), 40,000 accepted M15 observations. Train, validation, calibration and test dates separate. Original gate unchanged.

| Scenario | Test examples | Point MAE m | Fixed coverage | Adaptive coverage | Adaptive width m |
|---|---:|---:|---:|---:|---:|
| Clean | 7620 | 118.12 | 92.97% | 95.26% | 650.77 |
| 30s delay | 7203 | 136.25 | 90.74% | 92.66% | 698.17 |
| 20% dropout | 6051 | 117.07 | 93.22% | 95.34% | 649.61 |
| Combined | 5743 | 135.14 | 91.05% | 92.76% | 696.88 |

180s stale case: zero eligible predictions. All coverage checks passed, all 600 m width checks failed. Research eligibility BLOCKED. Production promotion false. This is a coverage-width trade-off, not improved production reliability. Retrospective eligibility and single-route temporal dependence limit claims. No tuning or selection using these test dates. No stop ETA or live model serving. Scoped security and unit CI at 66b4b1e also passed.