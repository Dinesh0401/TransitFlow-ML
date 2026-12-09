# Local collector
Install ingestion and Redis requirements. Start a private loopback Redis 7.4 instance and securely export MTA_BUS_API_KEY (never commit it). Set PYTHONPATH=src. 
```sh
python -m transitflow.collector --route M15 --cycles 2 --output data/collector-status.json
# Explicit opt-in for a long-lived local process:
python -m transitflow.collector --route M15 --continuous --output data/collector-status.json
```
Direct authenticated API -> Redis, separate from the verified bounded Kafka/Delta path. Poll no more frequently than every 60 seconds; transient failure backoff capped at 600 seconds, fatal missing/401/403 auth stops, SIGINT/SIGTERM stops between requests. Cache namespace rotates on failure, losing warmup but avoiding partial-state reuse. Atomic aggregate heartbeat file (one writer only; trusted local directory). No raw GPS/key in report. No automatic external supervisor, machine restart recovery, durable queue, or always-on hosted deployment. Default two cycles; continuous mode requires explicit launch. Feature readiness at capture is not current prediction availability.
Set TRANSITFLOW_COLLECTOR_REPORT=data/collector-status.json for the local web server. Dashboard refreshes aggregate reports every 30 seconds, flags stale heartbeats (>120 s) and stale snapshots separately, and never asserts current feature readiness. CI runs exactly two authenticated polls with private Redis; fixture tests exercise recovery and fatal auth. No system service or host configured.