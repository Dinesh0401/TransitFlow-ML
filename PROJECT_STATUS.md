# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Public history verified; historical GTFS and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 93 unit tests at 1e454e0, run 48097253488 |
| 02 Historical/live ingestion | IN_PROGRESS | Historical acquisition and replay verified; live API key pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Real Kafka/Spark/Delta replay 48096873109 passed, 1000 unique offsets and unchanged restart content; durable deployment and crash recovery pending |
| 04 Geospatial labels | BLOCKED_PARTIAL | Historical schedule ZIP and stop-label audit pending |
| 05 Baseline ML | PILOT_VALIDATED | Multi-day movement prediction verified; stop ETA blocked |
| 06 Advanced ML | IN_PROGRESS | Sequence LightGBM and TCN verified; GNN fresh-day pilot run 48097253431 pending; fault-aware uncertainty gate still blocked |
| 07 Features and inference | IN_PROGRESS | Redis replay and offline native inference fixture verified; real candidate CLI and online serving pending |
| 08 MLOps | IN_PROGRESS | MLflow research registration and artifact integrity verified; no production promotion; durable registry, retraining and rollback pending |
| 09 Product | IN_PROGRESS | Replay dashboard browser-tested previously; security regression run 48097010937 pending; no live mode |
| 10 Verification | IN_PROGRESS | Local request controls and CSP implemented; security unit tests passed; independent review and full security audit pending |
| 11 Portfolio release | NOT_STARTED | Verified release deliverables and PR review required |

Nine stacked draft PRs remain unmerged. No independent subagents, authenticated live feed, verified stop ETA, production promotion or public deployment. See docs/REAL_DELTA_SECURITY_EVIDENCE.md and docs/GNN.md.
