# Phase 00 — initial design review
Date: 2026-12-08. AI-assisted single-session review from six specialist perspectives, not six independently executing agents.

| Perspective | Proposal | Risk / decision |
|---|---|---|
| Architect | Thin vertical slice first | Avoid premature distributed infrastructure; preserve adapters |
| Software | Typed immutable events, replay CLI | Fail closed on malformed input |
| Data | Preserve source observation time, not just poll time | No historical schedule joins until version alignment |
| ML | Historical median then boosted trees; advanced models conditional | Evaluate observed stop-crossing labels, not agency predictions |
| MLOps | Local-first, versioned reproducibility | No paid hosting; CI and registry later |
| QA | Separate synthetic/replay/live; test boundaries | No phase pass or performance claim without execution evidence |

Decision: start with a dependency-free event contract and offline replay; next sample an actual archive, validate GTFS static compatibility, then connect the authenticated live feed. Kafka/Spark integration follows a measured baseline. Independent human/subagent review not yet available.

## Source feasibility (documentation only)
- MTA GTFS-RT: https://bustime-classic.mta.info/wiki/Developers/GTFSRt — developer key required for vehicle positions.
- Registration: https://register.developer.obanyc.com/
- TransitLab: https://docs.transitlab.nyc/datasets/bus-vehicle-positions/ — partitioned daily Parquet files; archives have gaps.
- Archive license: https://docs.transitlab.nyc/start/license/ — CC BY 4.0 for their live-feed archive; attribute TransitLab analysis of MTA data. Verify upstream MTA terms and any public redistribution restrictions separately.
- Catalog: https://docs.transitlab.nyc/api-reference/open-data-files/get-data-catalog/

No authenticated request or archive download yet. Scope one route and one day initially; do not assume trip ID compatibility or label precision. Phase 00 remains in progress.

## Hypotheses
H1 freshness and missingness features improve error under delayed observations.
H2 temporal/spatial models outperform route/time median and tree baselines.
H3 gated drift-triggered training improves future error relative to fixed and periodic models.
Use chronological disjoint splits, a held-out test, uncertainty coverage and width; audit derived labels. Report negative outcomes. Novelty unverified.
