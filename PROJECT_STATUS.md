# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Historical archive verified; historical GTFS schedule access and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 44 unit/fixture tests passed at 30e9528, run 48082593306 |
| 02 Historical and live ingestion | IN_PROGRESS | Public archive acquisition and real replay verified; authenticated live key pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Real Kafka/Spark integration run 48078475835 passed; Delta Lake and durable deployment pending |
| 04 Geospatial labels | BLOCKED_PARTIAL | Trajectory audit verified; historical schedule ZIP and stop-label audit pending |
| 05 Baseline ML | PILOT_VALIDATED | Multi-day movement pilot verified; stop ETA blocked |
| 06 Advanced ML | IN_PROGRESS | LightGBM selected on validation; four-day test MAE 125.69 m; coverage 87.25% below target; fresh-holdout robustness and TCN/GNN pending |
| 07 Features and inference | IN_PROGRESS | Shared two-observation feature function and baseline replay FastAPI tested; trained artifacts, online store and deployment pending |
| 08 MLOps | NOT_STARTED | Promotion blocked; registry/monitoring pending |
| 09 Live product | NOT_STARTED | Live connectivity required |
| 10 Verification | IN_PROGRESS | CI evidence available; independent security/research validation pending |
| 11 Portfolio release | NOT_STARTED | Verified deliverables and PR review required |

See docs/MULTIDAY_RESULTS.md, docs/MOVEMENT_RESULTS.md, docs/SERVING.md. Six stacked draft PRs remain unmerged; no independent subagent execution, stop ETA, or production deployment.