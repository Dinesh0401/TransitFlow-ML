# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Public historical archive verified; historical GTFS access and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 59 unit/fixture tests previously passed; dashboard tests added, latest CI pending |
| 02 Historical and live ingestion | IN_PROGRESS | Historical acquisition/replay verified; authenticated live feed pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Kafka/Spark integration run 48078475835 passed; Delta Lake and durable deployment pending |
| 04 Geospatial labels | BLOCKED_PARTIAL | Trajectory audit verified; historical GTFS ZIP and stop-label audit pending |
| 05 Baseline ML | PILOT_VALIDATED | Multi-day movement pilot verified; stop ETA blocked |
| 06 Advanced ML | IN_PROGRESS | Prior uncertainty coverage failed; new fault-aware experiment Oct 15–18 run 48087475637 pending; TCN/GNN pending |
| 07 Features and inference | IN_PROGRESS | Shared features and baseline replay API tested; trained artifact serving/online store pending |
| 08 MLOps | IN_PROGRESS | Prior gate BLOCKED, local audit and delayed-label monitor tested; SQLite MLflow tracking and candidate registry workflow added, result pending; durable monitoring/retraining/rollback pending |
| 09 Product | IN_PROGRESS | Local HTML replay lab implemented; HTTP fixture CI and browser verification pending; no live mode |
| 10 Verification | IN_PROGRESS | CI evidence available; independent security/research validation pending |
| 11 Portfolio release | NOT_STARTED | Verified deliverables and PR review required |

See docs/FAULT_AWARE_TRACKING.md and docs/DASHBOARD.md. Eight stacked draft PRs remain unmerged; no independent subagent execution, live deployment or validated stop ETA. No production promotion. Raw archive and registry on CI are ephemeral.
