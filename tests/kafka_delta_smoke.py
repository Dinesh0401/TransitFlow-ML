"""Real archive Kafka to Delta integration; bounded 1,000 event audit."""
import hashlib
import json
from pathlib import Path
from transitflow.streaming import session, bronze, silver

def audit(spark,root,expected):
    from delta.tables import DeltaTable
    for name in ("bronze","silver","quarantine"):
        assert DeltaTable.isDeltaTable(spark,str(root/name))
    rows=spark.read.format("delta").load(str(root/"bronze")).select("topic","partition","offset","raw").collect()
    validated=spark.read.format("delta").load(str(root/"silver")).select("event_id","mode","route_id").collect()
    offsets={(r.topic,r.partition,r.offset) for r in rows}
    raw_ids={json.loads(r.raw)["event_id"] for r in rows}
    ids={r.event_id for r in validated}
    assert len(rows)==expected==len(offsets)
    assert all(r.topic=="transitflow.observations" and r.offset is not None for r in rows)
    assert len(validated)==len(ids)==len(raw_ids) and ids==raw_ids
    assert all(r.mode=="REPLAY" and r.route_id=="M15" for r in validated)
    bad=spark.read.format("delta").load(str(root/"quarantine")).count()
    assert bad==0
    fingerprint=hashlib.sha256(json.dumps(sorted((r.topic,r.partition,r.offset,r.raw) for r in rows),separators=(",",":")).encode()).hexdigest()
    return {"mode":"REPLAY","storage":"delta","bronze_rows":len(rows),"unique_offsets":len(offsets),
            "silver_rows":len(validated),"quarantine_rows":bad,"bronze_content_sha256":fingerprint,
            "silver_ids_sha256":hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()}

def main():
    root=Path("data/delta-real")
    spark=session("delta",kafka=True)
    try:
        def process():
            bronze(spark,root,brokers="localhost:9092",topic="transitflow.observations",storage="delta")
            silver(spark,root,storage="delta")
        process()
        first=audit(spark,root,1000)
        process()
        second=audit(spark,root,1000)
        assert first==second
        result={**second,"restart_content_unchanged":True}
        Path("kafka-delta-report.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(result,indent=2))
    finally:
        spark.stop()

if __name__=="__main__":
    main()
