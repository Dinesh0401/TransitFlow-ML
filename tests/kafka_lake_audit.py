"""Audit real historical replay through the integration lake; no raw data exported."""
import argparse
import json
from pathlib import Path
import pyarrow.dataset as ds

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True)
    p.add_argument("--expected",type=int,required=True)
    p.add_argument("--report",required=True)
    p.add_argument("--compare")
    args=p.parse_args()
    root=Path(args.root)
    bronze=ds.dataset(root/"bronze",format="parquet").to_table(columns=["topic","partition","offset","raw"])
    silver=ds.dataset(root/"silver",format="parquet").to_table(columns=["event_id","mode","route_id"])
    quarantine=ds.dataset(root/"quarantine",format="parquet").count_rows()
    records=bronze.to_pylist()
    offsets={(r["topic"],r["partition"],r["offset"]) for r in records}
    raw_ids={json.loads(r["raw"])["event_id"] for r in records}
    silver_rows=silver.to_pylist()
    silver_ids={r["event_id"] for r in silver_rows}
    assert len(records)==args.expected==len(offsets)
    assert all(r["topic"]=="transitflow.observations" and r["offset"] is not None for r in records)
    assert quarantine==0
    assert silver_rows and len(silver_ids)==len(silver_rows)
    assert silver_ids.issubset(raw_ids)
    assert all(r["mode"]=="REPLAY" and r["route_id"]=="M15" for r in silver_rows)
    report={"bronze_rows":len(records),"unique_kafka_offsets":len(offsets),"bronze_unique_event_ids":len(raw_ids),
            "silver_rows":len(silver_rows),"quarantined_rows":quarantine,"mode":"REPLAY"}
    if args.compare:
        assert report==json.loads(Path(args.compare).read_text()), "restart changed audit totals"
    Path(args.report).write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
