# Phase 03 — incremental streaming infrastructure
2026-12-08; six engineering perspectives, single AI execution (no independent agents).
Architect: implement local bounded microbatch before permanent broker/cluster.
Software: command-line source adapters and separate checkpoints.
Data: immutable raw Bronze, quarantine malformed rows, Silver with event-time watermark and deduplication.
ML: preserve availability time; do not claim online feature parity.
MLOps: pinned Spark and Kafka Python client, Spark file-source integration CI, no paid cloud.
QA: restart test, invalid coordinate fixture, explicit limitations. No end-to-end exactly-once or real Kafka claims yet.

Historical evidence: 23 unit tests passed in run 48075941872. Real archive run 48075941992: 10,000 observations, four duplicate IDs, 12 conflicting timestamp groups, 40 gaps, 9,792 segments; no missing trip IDs or speed flags. Both existing PRs draft. Next branch stacked on Phase 02.
