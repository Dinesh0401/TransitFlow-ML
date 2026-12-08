# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Historical archive verified; upstream terms, historical schedule and live credentials pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 34 unit tests passed, run 48080178033; stacked draft PRs |
| 02 Historical and live ingestion | IN_PROGRESS | Historical trajectory audit passed; authenticated live request pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Real Kafka/Spark run 48078475835 passed: 1000 Bronze, 1000 Silver, zero quarantine; restart counts unchanged; Delta Lake and durable deployment pending |
| 04 Geospatial labels | IN_PROGRESS | Real trajectories verified; pinned GTFS ZIP access and stop label validation pending |
| 05 Baseline ML | PILOT_VALIDATED | Movement pilot 7,720 eligible examples; test MAE 131.55 m vs median 182.20 m; stop ETA blocked |
| 06 Advanced ML | IN_PROGRESS | Residual interval pilot verified: 98.32% empirical coverage, mean width 768.88 m; multi-day and advanced-model evaluation pending |
| 07 Features and inference | NOT_STARTED | Model validation and serving artifact required |
| 08 MLOps | NOT_STARTED | Model registry, promotion and monitoring required |
| 09 Live product | NOT_STARTED | Live data required |
| 10 Verification | NOT_STARTED | Independent evaluation required |
| 11 Portfolio release | NOT_STARTED | Verified evidence required |

See docs/MOVEMENT_RESULTS.md. No production claims, actual live predictions, independently reviewed model results, or separate subagent execution. Stacked draft PRs remain open.
