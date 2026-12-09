# TransitFlow ML — status
Updated 2026-12-09.

| Phase | Status | Evidence / blocker |
|---|---|---|
| 00 Research feasibility | PARTIAL | Historical archive, live API and pinned GTFS verified; upstream terms review pending |
| 01 Foundation | CI_PASSED | 159 unit tests at 4eba2b7 run 48221704920; latest revision CI pending |
| 02 Ingestion | VALIDATED_LOCAL | Historical and bounded authenticated live collection, opt-in collector verified; continuous hosting pending |
| 03 Streaming/lakehouse | VALIDATED_LOCAL | Real Kafka/Spark/Delta/Redis integration verified; durable continuous deployment pending |
| 04 Geospatial labels | PARTIAL_BLOCKED | Pinned historical archive verified run 48220281825; 5,371 unique active trip matches/10,000, 4,629 ambiguous. Run 48220668872 yielded 765 GPS stop-zone entry candidates at 30 m, median 30 s; actual arrivals unverified. Oct 7–9 0/0/14 candidates at 30m; inconsistent yield (48221312163). Independent comparison protocol implemented; actual reference acquisition pending. SIRI proximity validated, not ground truth. |
| 05 Baseline ML | PILOT_VALIDATED | GPS displacement, not stop ETA |
| 06 Advanced ML | RESEARCH_BLOCKED | TCN/GNN verified; multi-day calibration run 48213207846 all width checks passed, pooled coverage failed; new dates after Dec 8 needed |
| 07 Features/inference | VALIDATED_RESEARCH | Shared features, Redis, historical native candidate inference and blocked selection verified run 48105244954; no live trained serving |
| 08 MLOps | PARTIAL | MLflow, artifact integrity, durable registry, guarded rollback and transactional fresh-date planner tested; no production retraining/promotion |
| 09 Product | LOCAL_VERIFIED | Browser run 48215677109, authenticated collector crash recovery run 48214322733, Compose web crash recovery passed; historical dashboard browser verified 48221704843 and local Docker release preflight verified 48221705044; permanent host not provisioned |
| 10 Verification | SCOPED_CI_PASSED | Latest verified dependency/source audit run 48221704927; independent security/research review pending |
| 11 Portfolio release | DRAFT_READY_FOR_REVIEW | README/evidence updated; nine stacked draft PRs unmerged |

No independent agents, verified stop ETA, permanent cloud host or production model promotion. Fresh-data planner reserves only completed catalog-listed dates after Dec 8, preserves reservations locally; listed dates require eligibility preflight. Branch commits are not equivalent to profile contributions.
Local runtime: 21 exact wheel hashes verified (48226805357), adopted in Docker; rebuild CI pending. MIT approved for original code. Independent security and full environment reproducibility remain pending.

Research security remediation validated at d9c2a4c: 55 previous tracking advisory records reduced to zero detected in the newly resolved environment (48229191120). 92-wheel tracking lock committed. Six workflows passed on prior SHA. Local research only; fresh calibration and external reference validation are blocked.

## Final main integration (2026-12-09)
Nine PRs merged into main 8768316; all six final workflows passed, 159 unit tests, browser and Docker checks. Version 1.0.0 research prerelease prepared; publication depends on release workflow result. Current fresh calibration preflight: zero completed eligible dates listed after Dec 8; no production promotion or cloud service. See RELEASE_NOTES.md.
