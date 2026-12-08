# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Public history verified; schedule access and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 84 tests passed at c32c8ef run 48090650678 |
| 02 Historical/live ingestion | IN_PROGRESS | Historical acquisition/replay verified; authenticated live key pending |
| 03 Streaming/lakehouse | IN_PROGRESS | Real Kafka/Spark integration passed; Delta fixture transaction log/checkpoint/time travel passed run 48090432379; real Kafka-to-Delta and durable deployment pending |
| 04 Geospatial labels | BLOCKED_PARTIAL | Historical schedule ZIP and stop-label audit pending |
| 05 Baseline ML | PILOT_VALIDATED | Multi-day movement prediction verified; stop ETA blocked |
| 06 Advanced ML | IN_PROGRESS | TCN comparison passed 48090308354; sequence LightGBM 121.64 m MAE, 90.25% clean interval coverage; TCN 128.26 m; fault robustness gate still blocked; GNN pending |
| 07 Features and inference | IN_PROGRESS | Redis replay fixture passed; offline research inference fixture passed 48090651274; no trained public API, real artifact inference test or live feature store |
| 08 MLOps | IN_PROGRESS | MLflow v1 and artifact parity verified; production gate BLOCKED; durable registry, automated retraining and rollback pending |
| 09 Product | IN_PROGRESS | Desktop/mobile Chromium replay lab passed 48088939454; no live mode or public deployment |
| 10 Verification | IN_PROGRESS | CI evidence recorded; independent research/security review pending |
| 11 Portfolio release | NOT_STARTED | Verified release deliverables and PR review required |

Nine stacked draft PRs remain unmerged. No independent agents, live GPS, stop ETA, production promotion or public hosting. See docs/TCN_RESULTS.md and docs/INTEGRATION_EVIDENCE.md.