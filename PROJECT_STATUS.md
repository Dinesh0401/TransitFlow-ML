# TransitFlow ML — status
Updated 2026-12-09.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research feasibility | PARTIAL | Historical archive and live API verified; historical GTFS version and upstream terms review pending |
| 01 Foundation | CI_PASSED | 135 unit tests at 907b468 run 48213442390; latest revision CI pending |
| 02 Ingestion | VALIDATED_LOCAL | Historical and bounded authenticated live collection, opt-in collector verified; continuous hosting pending |
| 03 Streaming/lakehouse | VALIDATED_LOCAL | Real Kafka/Spark/Delta/Redis integration verified; durable continuous deployment pending |
| 04 Geospatial labels | PARTIAL_BLOCKED | Current GTFS 21/21 live trip alignment, zero ambiguity run 48105784868; GTFS-RT stop-status absent 28/28 run 48213346660; SIRI proximity alternative submitted; historical labels unverified |
| 05 Baseline ML | PILOT_VALIDATED | GPS displacement, not stop ETA |
| 06 Advanced ML | RESEARCH_BLOCKED | TCN/GNN verified; multi-day calibration run 48213207846 all width checks passed, pooled coverage failed; new dates after Dec 8 needed |
| 07 Features/inference | VALIDATED_RESEARCH | Shared features, Redis, historical native candidate inference and blocked selection verified run 48105244954; no live trained serving |
| 08 MLOps | PARTIAL | MLflow, artifact integrity, durable registry, guarded rollback and transactional fresh-date planner tested; no production retraining/promotion |
| 09 Product | LOCAL_VERIFIED | Browser, collector, Compose web crash recovery passed; permanent host not provisioned |
| 10 Verification | SCOPED_CI_PASSED | Latest verified dependency/source audit run 48213442847; independent security/research review pending |
| 11 Portfolio release | DRAFT_READY_FOR_REVIEW | README/evidence updated; nine stacked draft PRs unmerged |

No independent agents, verified stop ETA, permanent cloud host or production model promotion. Fresh-data planner reserves only completed catalog-listed dates after Dec 8, preserves reservations locally; listed dates require eligibility preflight. Branch commits are not equivalent to profile contributions.