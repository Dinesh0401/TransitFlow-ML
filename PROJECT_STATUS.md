# TransitFlow ML — status
Updated 2026-12-08.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research and feasibility | PARTIAL | Historical archive and live API verified; GTFS history and upstream terms review pending |
| 01 Engineering foundation | CI_PASSED | 127 tests at 3d418a9, run 48104691498 |
| 02 Historical/live ingestion | VALIDATED_LOCAL | Historical and bounded authenticated live collection verified; opt-in collector tested; continuous hosting pending |
| 03 Streaming/lakehouse | VALIDATED_LOCAL | Real Kafka/Spark/Delta and live-origin Redis integration verified; durable continuous deployment pending |
| 04 Geospatial labels | BLOCKED | Historical schedule ZIP/stop-label validation pending; current schedule probe run 48105407704 submitted |
| 05 Baseline ML | PILOT_VALIDATED | GPS displacement, not stop ETA |
| 06 Advanced ML | PARTIAL | TCN/GNN verified, sequence LightGBM selected; adaptive and signed width experiments completed; width run 48104691736 failed coverage and two width criteria; candidate blocked; new data needed for next experiment |
| 07 Features and inference | PARTIAL | Shared features, Redis, offline native inference fixture tested; historical artifact integration run 48105244954 submitted; no production serving |
| 08 MLOps | PARTIAL | MLflow and artifact integrity verified; durable research registry with guarded rollback tested; retraining plan/CLI and fresh adaptive experiment executed; no automatic production deployment |
| 09 Product | LOCAL_VERIFIED | Browser tests, collector, Compose web crash recovery passed; permanent hosting pending |
| 10 Verification | SCOPED_CI_PASSED | pip-audit and Bandit passed at 3d418a9; independent security/research review pending |
| 11 Portfolio release | DRAFT_READY_FOR_REVIEW | README and evidence updated; nine stacked draft PRs remain unmerged |

No independent agents, verified stop ETA, permanent cloud host or production model promotion. Actual profile contributions are not equivalent to branch commits.
