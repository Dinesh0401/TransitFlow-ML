"""Local Delta transaction-log integration using a synthetic file stream."""
import json
import tempfile
from pathlib import Path
from transitflow.streaming import session,bronze,silver

def main():
    from delta.tables import DeltaTable
    spark=session("delta")
    try:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"lake"
            source=Path(d)/"input"
            source.mkdir()
            good=dict(schema_version=1,source="fixture",vehicle_id="v1",route_id="M15",trip_id="t",
                observed_at="2026-10-06T12:00:00Z",available_at="2026-10-06T12:00:30Z",
                latitude=40.5,longitude=-73.5,event_id="a"*64,mode="SYNTHETIC")
            bad={**good,"event_id":"b"*64,"latitude":91}
            (source/"batch1.jsonl").write_text("\n".join(map(json.dumps,[good,good,bad]))+"\n")
            def process():
                bronze(spark,root,input_dir=source,storage="delta")
                silver(spark,root,storage="delta")
            def counts():
                return [spark.read.format("delta").load(str(root/n)).count() for n in ("bronze","silver","quarantine")]
            process()
            assert counts()==[3,1,1]
            for n in ("bronze","silver","quarantine"):
                assert DeltaTable.isDeltaTable(spark,str(root/n))
                assert (root/n/"_delta_log").exists()
            process()
            assert counts()==[3,1,1]
            old=DeltaTable.forPath(spark,str(root/"silver")).history(1).first()["version"]
            newer={**good,"event_id":"c"*64,"observed_at":"2026-10-06T12:01:00Z","available_at":"2026-10-06T12:01:30Z"}
            (source/"batch2.jsonl").write_text(json.dumps(newer)+"\n")
            process()
            assert counts()==[4,2,1]
            assert spark.read.format("delta").option("versionAsOf",old).load(str(root/"silver")).count()==1
            print("Delta integration passed: Bronze=4 Silver=2 Quarantine=1; checkpoint restart and historical version read passed")
    finally:
        spark.stop()
if __name__=="__main__":
    main()
