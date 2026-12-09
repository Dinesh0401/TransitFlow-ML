"""Publish validated historical observations; never mark replay as live."""
import argparse
import json
from .ingestion import read_archive

def main(argv=None):
    from confluent_kafka import Producer
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive")
    p.add_argument("--route", required=True)
    p.add_argument("--brokers", default="localhost:9092")
    p.add_argument("--topic", default="transitflow.observations")
    p.add_argument("--limit", type=int, default=10000)
    args = p.parse_args(argv)
    if not 0 < args.limit <= 100000:
        p.error("limit must be between 1 and 100000")
    producer = Producer({"bootstrap.servers":args.brokers,"enable.idempotence":True,
                         "acks":"all","message.timeout.ms":30000})
    failures = []
    def delivered(error, message):
        if error is not None:
            failures.append(str(error))
    count = 0
    for item in read_archive(args.archive,args.route,args.limit):
        event = item.event
        producer.produce(args.topic,key=f"{event.source}:{event.vehicle_id}",
                         value=json.dumps(item.record("REPLAY"),allow_nan=False),on_delivery=delivered)
        producer.poll(0)
        count += 1
    remaining = producer.flush(35)
    if failures or remaining or not count:
        raise RuntimeError(f"replay incomplete: queued={remaining}, delivery_errors={len(failures)}, rows={count}")
    print(json.dumps({"mode":"REPLAY","delivered":count}))

if __name__ == "__main__":
    main()
