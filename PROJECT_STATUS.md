# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Public history verified; historical GTFS access and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 61 tests passed before artifact and retrain additions; latest CI pending |
| 02 Historical/live ingestion | IN_PROGRESS | Historical acquisition/replay verified; live key pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Real Kafka/Spark integration 48078475835 passed; Delta Lake and durable deployment pending |
| 04 Geospatial labels | BLOCKED_PARTIAL | Historical schedule and stop-label audit pending |
| 05 Baseline ML | PILOT_VALIDATED | Multi-day GPS displacement verified; stop ETA blocked |
| 06 Advanced ML | IN_PROGRESS | Fault-aware clean 89.79% and dropout 89.92% coverage below target; TCN/GNN pending |
| 07 Features and inference | IN_PROGRESS | Baseline replay API tested; trained serving and online store pending |
| 08 MLOps | IN_PROGRESS | MLflow model version 1 registered in run 48087919156; BLOCKED candidate; artifact integrity and explicit research retraining plan added; latest CI pending; durable registry and rollback pending |
| 09 Product | IN_PROGRESS | Local replay dashboard HTTP tests passed; browser run 48088552629 failed before app testing due to unsupported Ubuntu 26.04; runner pinned to 24.04, revalidation pending |
| 10 Verification | IN_PROGRESS | CI evidence available; independent research/security review pending |
| 11 Portfolio release | NOT_STARTED | Verified deliverables and PR review required |

Eight stacked draft PRs remain unmerged. No independent agents, live data, stop ETA, production promotion or public hosting. MLflow registry is ephemeral. Manual research retraining plan is not an automated scheduler. See docs/ARTIFACT_INTEGRITY.md and docs/RETRAINING.md.
