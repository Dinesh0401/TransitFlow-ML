# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Historical archive and live snapshot verified; historical GTFS and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 111 unit tests passed at 05cf2d0, run 48101602627 |
| 02 Historical/live ingestion | SNAPSHOT_VALIDATED | Authenticated MTA run 48099199578 passed: 2401 vehicles, 286 route IDs, 2399 fresh, 19 fresh M15; bounded two-snapshot Kafka acquisition passed run 48099687029; local opt-in collector and bounded backoff implemented; authenticated collector run 48101011481 passed: two polls, zero failures, 20 ready at final capture; continuous hosting pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Historical Kafka/Spark/Delta integration passed; live-origin Kafka/Delta integration passed run 48099687029: 37 Bronze and Silver records, zero quarantine, unchanged restart content; durable deployment pending |
| 04 Geospatial labels | BLOCKED_PARTIAL | Historical schedule ZIP and stop-label audit pending |
| 05 Baseline ML | PILOT_VALIDATED | Multi-day movement prediction verified; not stop ETA |
| 06 Advanced ML | IN_PROGRESS | TCN and sequence LightGBM verified; GNN run 48097253431 failed on unavailable archive date before training; fresh valid partitions and rerun pending; fault-aware coverage gate blocked |
| 07 Features and inference | IN_PROGRESS | Redis replay and offline native inference fixture verified; live-origin Redis materialization verified run 48100069162: 39 records, 20 trip groups, 19 ready at audit; trained serving pending |
| 08 MLOps | IN_PROGRESS | MLflow and artifact integrity verified; production promotion blocked; durable registry, retraining and rollback pending |
| 09 Product | IN_PROGRESS | Local replay dashboard and security browser regression passed run 48097010937; snapshot UI browser run 48100193180 passed; collector heartbeat and 30-second refresh added; browser run 48101011249 passed; local Docker Compose configuration and web crash recovery test run 48101602588 pending; no hosted continuous feed |
| 10 Verification | IN_PROGRESS | Local request controls and browser checks passed; independent security/research review pending |
| 11 Portfolio release | NOT_STARTED | Verified release deliverables and PR review required |

Nine stacked draft PRs remain unmerged. No independent subagent execution. Authenticated live snapshot verified, not an always-on feed, deployed trained prediction or stop ETA. See docs/LIVE_VALIDATION.md, docs/LIVE_PIPELINE.md, docs/LIVE_FEATURES.md, docs/LIVE_STATUS_UI.md docs/COLLECTOR.md and docs/LOCAL_DEPLOYMENT.md.