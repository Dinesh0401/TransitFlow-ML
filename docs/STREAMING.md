# Phase 03 — streaming foundation
Python 3.11, Java 17, Spark 3.5.6. Install requirements-ingestion.txt and requirements-streaming.txt. Set PYTHONPATH=src. File-based integration test: python tests/streaming_smoke.py.

Kafka local broker (optional; not yet tested):
docker run --rm --name transitflow-kafka -p 127.0.0.1:9092:9092 apache/kafka:3.9.1
Create topic transitflow.observations with kafka-topics.sh inside the container; verify advertised listeners and readiness.
python -m transitflow.kafka_replay data/historical/2026-10-06.parquet --route M15
spark-submit --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.6 --master local[2] src/transitflow/streaming.py --root data/lake --brokers localhost:9092
For the Kafka job ensure the src directory is on PYTHONPATH. This is a bounded AvailableNow job, not a permanent streaming daemon. Never share checkpoint roots across different sources or queries. Bronze retains raw source messages; Silver rejects malformed events, deduplicates within a ten-minute event-time watermark; late duplicates outside the watermark are not guaranteed to be removed. Event IDs are trusted upstream identifiers; hashes not recomputed in Spark. Conflicting same-time positions retained for downstream quality audit. Parquet sinks rather than Delta Lake initially. Independent Kafka integration, fault injection, durable retention and deployment remain pending. Do not infer exactly-once guarantees from idempotent producer settings. 
