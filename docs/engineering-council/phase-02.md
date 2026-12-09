# Phase 02 — data acquisition design review
2026-12-08. Single AI session applying six specialist perspectives; not independent agent approvals.

Foundation: GitHub Actions run 48073696051 completed successfully for d037f3e. PR #1 still draft; independent review not performed. This phase is a stacked branch to avoid bypassing review.

| Role | Decision |
|---|---|
| Architect | Isolate provider adapters from normalized events. |
| Software | Explicit single-fetch client, no redirect, bounded response and timeout; sanitize errors. |
| Data | Preserve vehicle timestamp and collector observation time; skip removed state records in position-only extraction. |
| ML | Do not replace unknown GPS timestamps with polling time; label generation remains blocked. |
| MLOps | Optional dependencies and CI; no secrets in source or URLs printed to logs. |
| QA | Fixture tests with real protobuf and Parquet encoders; live access and archive sampling must be independently verified. |

## Verified documentation
- https://docs.transitlab.nyc/datasets/bus-vehicle-positions/ — documented UTC vehicle_ts, observed_at, event, row_id, vehicle_id, route_id, trip_id, lat, lon and archive/collector source. Removed rows repeat prior state, not new GPS observations. Position-only adapter intentionally does not reconstruct active fleet state.
- https://bustime-classic.mta.info/wiki/Developers/GTFSRt — authenticated HTTPS vehiclePositions endpoint.
- https://gtfs.org/documentation/realtime/reference/ — GTFS-RT message definitions.

First test target: M15 on 2026-10-06 UTC, chosen because the archive docs use it as an example. This is an evaluation selection, not a claim of downloaded data. Use local Parquet with bounded batches and route filter; archive file acquisition and validation remain outstanding. For live mode, owner supplies developer key locally, one request at a time; enforce a conservative 60-second cadence before adding a persistent poller. Current CLI performs a single fetch, not a daemon.
