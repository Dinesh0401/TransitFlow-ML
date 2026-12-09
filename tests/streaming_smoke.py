"""Spark integration test, invoked separately from standard unit tests."""
import json
import tempfile
from pathlib import Path
from transitflow.streaming import session, bronze, silver

def main():
    spark = session()
    try:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            source.mkdir()
            good = dict(schema_version=1,source="synthetic-test",vehicle_id="v1",route_id="M15",
                        trip_id="t",observed_at="2026-10-06T12:00:00Z",
                        available_at="2026-10-06T12:00:30Z",latitude=40.5,longitude=-73.5,
                        event_id="a"*64,mode="SYNTHETIC")
            (source/"batch.jsonl").write_text("\n".join(map(json.dumps,[good,good,{**good,"event_id":"b"*64,"latitude":91}]))+"\n")
            bronze(spark,root,input_dir=source)
            silver(spark,root)
            assert spark.read.parquet(str(root/"bronze")).count()==3
            assert spark.read.parquet(str(root/"silver")).count()==1
            assert spark.read.parquet(str(root/"quarantine")).count()==1
            bronze(spark,root,input_dir=source)
            silver(spark,root)
            assert spark.read.parquet(str(root/"bronze")).count()==3
            assert spark.read.parquet(str(root/"silver")).count()==1
            assert spark.read.parquet(str(root/"quarantine")).count()==1
            print("Spark file streaming: Bronze=3 Silver=1 quarantine=1; checkpoint restart passed")
    finally:
        spark.stop()

if __name__=="__main__":
    main()
