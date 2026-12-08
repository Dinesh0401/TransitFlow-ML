# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | IN_PROGRESS | Historical archive verified; schedule access and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED_REVIEW_PENDING | 79 tests passed at f425472, run 48089724196; latest documentation/cutoff update CI pending |
| 02 Historical/live ingestion | IN_PROGRESS | Historical acquisition and replay verified; live API key pending |
| 03 Streaming/lakehouse | CI_PASSED_REVIEW_PENDING | Real Kafka/Spark integration 48078475835 passed; Delta Lake and durable deployment pending |
| 04 Geospatial labels | BLOCKED_PARTIAL | Historical schedule ZIP and stop-label validation pending |
| 05 Baseline ML | PILOT_VALIDATED | Multi-day GPS displacement verified; not stop ETA |
| 06 Advanced ML | IN_PROGRESS | Fault-aware coverage misses two criteria; TCN implementation and fresh benchmark run 48089724476 pending; GNN pending |
| 07 Features and inference | IN_PROGRESS | Redis replay cache fixture integration passed run 48089525688; shared feature function; trained inference/real archive cache integration pending |
| 08 MLOps | IN_PROGRESS | Native point model round-trip verified and MLflow v1 research registration passed run 48088798878; candidate BLOCKED; durable registry, retraining execution and rollback pending |
| 09 Product | IN_PROGRESS | Local baseline replay dashboard; browser run 48088939454 pending |
| 10 Verification | IN_PROGRESS | CI evidence available; independent research/security review pending |
| 11 Portfolio release | NOT_STARTED | Verified deliverables and PR review required |

Nine stacked draft PRs remain unmerged. No independent subagent execution, live feed, stop ETA, production promotion or public hosting. MLflow registry ephemeral. TCN dates Oct 19–22 reserved and excluded from future plan examples. See docs/FEATURE_STORE.md, docs/TCN.md and docs/ARTIFACT_INTEGRITY.md.