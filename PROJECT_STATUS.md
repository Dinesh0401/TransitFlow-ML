# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Public historical archive verified; historical GTFS access and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 59 unit/fixture tests passed at 64f59d9, run 48086636603 |
| 02 Historical and live ingestion | IN_PROGRESS | Historical acquisition and replay verified; authenticated live feed pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Kafka/Spark integration run 48078475835 passed; Delta Lake and durable deployment pending |
| 04 Geospatial labels | BLOCKED_PARTIAL | Trajectory audit verified; historical GTFS ZIP and stop-label audit pending |
| 05 Baseline ML | PILOT_VALIDATED | Multi-day movement pilot verified; stop ETA blocked |
| 06 Advanced ML | FAILED_VALIDATION_PARTIAL | Fresh-day GPS faults and quantile intervals evaluated; coverage 88.26% clean, 78.72% delay, 88.43% dropout, 78.85% combined; TCN/GNN and fresh robustness research pending |
| 07 Features and inference | IN_PROGRESS | Shared features and baseline replay API validated; trained artifact/online store pending |
| 08 MLOps | IN_PROGRESS | Research promotion gate BLOCKED (48086469066); local audit and delayed outcome monitor implemented and fixture tested; MLflow, registry, durable monitoring, retraining and rollback pending |
| 09 Live product | NOT_STARTED | Live connectivity required |
| 10 Verification | IN_PROGRESS | CI evidence available; independent security/research validation pending |
| 11 Portfolio release | NOT_STARTED | Verified deliverables and PR review required |

See docs/ROBUSTNESS_RESULTS.md, docs/PROMOTION.md, docs/MONITORING.md. Seven stacked draft PRs remain unmerged; no independent subagent execution, live deployment or validated stop ETA. No production promotion.