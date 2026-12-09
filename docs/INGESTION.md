# Acquisition
Install optional dependencies: python -m pip install -r requirements-ingestion.txt
From repository root, set PYTHONPATH=src (PowerShell: $env:PYTHONPATH = "src").

Historical: download a bounded daily Parquet file from the provider, e.g.
https://data.transitlab.nyc/v1/bus_vehicle_positions/year=2026/month=10/2026-10-06.parquet
to ignored local data/; verify its size and schema. Then run:
python -m transitflow.acquire archive data/2026-10-06.parquet --route M15 --limit 10000

Archive credit: TransitLab NYC analysis of MTA public data, CC BY 4.0, https://docs.transitlab.nyc/datasets/bus-vehicle-positions/. Review source terms before redistribution. This adapter preserves availability and vehicle timestamps, skips removal markers, and does not deduplicate or reconstruct fleet state. A partial output on error must not be treated as a complete dataset. No real sample yet.

Live: register at https://register.developer.obanyc.com/ and set MTA_BUS_API_KEY in the local environment, not in a committed file. Run:
python -m transitflow.acquire live-once --route M15
No keys should be pasted in logs or GitHub. Only one request, no automatic retries; a future poller must enforce rate limits. GPS timestamp required; no substitution with fetch time. No authenticated test yet. Freshness threshold 120 seconds is an initial configurable-in-future heuristic, not an MTA SLA. Empty output returns nonzero. Fixture tests do not establish live availability.
