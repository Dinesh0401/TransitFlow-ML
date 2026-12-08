# Keyless archive acquisition
TransitLab documentation explicitly says no key is required for public catalog and partition downloads:
- https://docs.transitlab.nyc/api-reference/open-data-files/get-data-catalog/
- https://docs.transitlab.nyc/api-reference/open-data-files/get-partitioned-table-parquet/
- https://docs.transitlab.nyc/datasets/bus-vehicle-positions/

The optional SQL API uses a free API key but is not needed for this approach. Live MTA access is separate.

Run from repository root after installing requirements-ingestion.txt and setting PYTHONPATH=src:
```sh
python -m transitflow.history --date 2026-10-06 --route M15 --limit 10000
```
Downloads one catalog-listed UTC day, maximum 256 MiB, validates Parquet metadata and required columns, writes ignored raw file and provenance manifest with SHA-256, then reports bounded sample statistics. A full day contains multiple routes; route filtering happens locally. Sample is not necessarily chronological or representative. No raw records uploaded by CI. No training yet.

The initial environment could not resolve the data host. A GitHub Actions smoke test has been configured to attempt actual download; inspect its result before reporting successful acquisition. Do not infer live access from historical access.

## Incident 2026-12-08
Run 48074798182 retrieved the catalog but failed its exact license comparison before downloading a partition. The actual label was not printed. Provider documentation (https://docs.transitlab.nyc/start/license/) confirms CC BY 4.0 for its processing and separate MTA terms for source feeds. The revised gate accepts explicit attribution-only variants, preserves raw catalog license and upstream terms, and reports unfamiliar labels for review. Actual catalog representation and corrected smoke result remain unverified. Do not treat this as permission for public redistribution.

## Verified acquisition evidence
GitHub Actions run https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48075635470 on commit 08b6f18 succeeded. Actual catalog license: "CC BY 4.0 for our processing. The underlying MTA feeds carry the MTA's own data terms." 2026-10-06 UTC partition: 98,813,815 bytes, 5,362,727 metadata rows, SHA-256 527f27a631672647c74e427283cc318e76ca6c49db3f5313391a0d59b169012e. First 10,000 accepted M15 records: 9,996 unique exact event IDs, 29 vehicles, GPS observation interval 2026-10-05T23:59:33Z through 2026-10-06T10:16:03Z. These are sample statistics, not model metrics. Raw download existed on ephemeral CI runner; repeat acquisition locally to persist it. A further smoke run now includes bounded offline trajectory quality auditing. Actual live access, schedule alignment and model training remain unverified.
