"""Audit bounded authenticated live snapshots through actual Kafka and Delta."""
import hashlib
import json
from pathlib import Path
from transitflow.streaming import session,bronze,silver
from transitflow.live_kafka import TOPIC

def main():
    acquisition=json.loads(Path("live-acquisition.json").read_text())
    expected=acquisition["total_delivered"]
    assert acquisition["mode"]=="LIVE" and len(acquisition["snapshots"])==2
    root=Path("data/live-delta")
    spark=session("delta",kafka=True)
    try:
        def process():
            bronze(spark,root,brokers="127.0.0.1:9092",topic=TOPIC,storage="delta")
            silver(spark,root,storage="delta")
        def audit():
            from delta.tables import DeltaTable
            for name in ("bronze","silver","quarantine"):
                assert DeltaTable.isDeltaTable(spark,str(root/name))
            rows=spark.read.format("delta").load(str(root/"bronze")).select("topic","partition","offset","raw").collect()
            clean=spark.read.format("delta").load(str(root/"silver")).select("event_id","mode","source","route_id").collect()
            bad=spark.read.format("delta").load(str(root/"quarantine")).count()
            offsets={(r.topic,r.partition,r.offset) for r in rows}
            raw_ids={json.loads(r.raw)["event_id"] for r in rows}
            clean_ids={r.event_id for r in clean}
            assert len(rows)==expected==len(offsets)
            assert all(r.topic==TOPIC for r in rows)
            assert bad==0 and len(clean)==len(clean_ids)==len(raw_ids) and clean_ids==raw_ids
            assert all(r.mode=="LIVE" and r.source=="mta:gtfs-rt" and r.route_id==acquisition["route"] for r in clean)
            digest=hashlib.sha256(json.dumps(sorted((r.topic,r.partition,r.offset,r.raw) for r in rows)).encode()).hexdigest()
            return {"bronze_rows":len(rows),"silver_rows":len(clean),"duplicate_events":len(rows)-len(clean),
                    "unique_offsets":len(offsets),"quarantine_rows":bad,"content_sha256":digest}
        process()
        first=audit()
        process()
        assert first==audit()
        report={"mode":"LIVE_SNAPSHOT_REPLAY","source":"authenticated MTA GPS",
                "acquisition":acquisition,**first,"restart_content_unchanged":True,
                "continuous_service":False,"production_model_loaded":False}
        Path("live-delta-report.json").write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps(report,indent=2))
    finally:
        spark.stop()
if __name__=="__main__":
    main()
