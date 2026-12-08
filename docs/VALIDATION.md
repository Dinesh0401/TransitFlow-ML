# Validation evidence
2026-12-08:
- 23 unit tests: https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48075941872
- Historical real GPS trajectory audit: https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48075941992 — 10,000 observations, 29 vehicles, 4 duplicate IDs, 12 conflicting timestamp groups, 40 gaps, 9,792 accepted segments.
- Spark file-source fixture: https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48078021555 — 3 Bronze, 1 Silver, 1 quarantine, repeated checkpoint execution preserved counts.
- Static GTFS audit fixture suite CI: https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48078194222 — workflow success. Real historical schedule ZIP not acquired.
- Real archive Kafka integration workflow added: isolated Kafka 3.9.1, Spark 3.5.6, 1,000 M15 historical observations, offset uniqueness, quarantine counts and checkpoint restart audit. Result pending at authoring time. Count comparison is not a crash-recovery or end-to-end exactly-once proof. Broker is temporary and unauthenticated on localhost, not production-ready.
No independent subagents or human reviewers executed; PRs remain draft. Live API key and schedule access pending. No actual model metrics.
