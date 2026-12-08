# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Historical archive verified; upstream terms, historical schedule and live credentials pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 26 tests passed previously; draft PRs |
| 02 Historical and live ingestion | IN_PROGRESS | Historical trajectory audit passed; authenticated live request pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Real Kafka/Spark run 48078475835 passed: 1000 Bronze, 1000 Silver, 0 quarantine; restart counts unchanged; Delta Lake and durable deployment pending |
| 04 Geospatial labels | IN_PROGRESS | Real trajectories verified; pinned GTFS ZIP access and stop label validation pending |
| 05 Baseline ML | IN_PROGRESS | Separate schedule-independent movement pilot implemented; real benchmark CI pending; actual stop ETA training remains blocked |
| 06 Advanced ML | NOT_STARTED | Baseline comparison required |
| 07 Features and inference | NOT_STARTED | Model validation required |
| 08 MLOps | NOT_STARTED | Model and runtime required |
| 09 Live product | NOT_STARTED | Live data required |
| 10 Verification | NOT_STARTED | Independent evaluation required |
| 11 Portfolio release | NOT_STARTED | Verified evidence required |

Stacked draft PRs; no independent subagents or production claims.
