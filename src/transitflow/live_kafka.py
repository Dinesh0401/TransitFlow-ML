"""Bounded authenticated live acquisition, isolated from replay topics."""
import argparse
import json
import time
from datetime import datetime,timezone
from pathlib import Path
from .mta import fetch_positions,FeedError

TOPIC="transitflow.live.observations"

def publish_snapshot(producer,items,now,route):
    if not 0<len(items)<=10000:
        raise ValueError("empty or oversized live snapshot")
    if any(o.event.source!="mta:gtfs-rt" or o.event.route_id!=route for o in items):
        raise ValueError("unexpected live source or route")
    records=[o.record("LIVE",now) for o in items]
    fresh=sum(r["freshness"]=="FRESH" for r in records)
    if not fresh:
        raise ValueError("no fresh observations")
    delivered=0
    errors=0
    def callback(error,message):
        nonlocal delivered,errors
        if error is None:
            delivered+=1
        else:
            errors+=1
    for record in records:
        producer.produce(TOPIC,key=record["source"]+":"+record["vehicle_id"],
                         value=json.dumps(record,allow_nan=False),on_delivery=callback)
        producer.poll(0)
    queued=producer.flush(35)
    if errors or queued or delivered!=len(records):
        raise RuntimeError("live broker delivery incomplete")
    return {"received":len(records),"delivered":delivered,"fresh_at_acquisition":fresh,
            "stale_at_acquisition":sum(r["freshness"]=="STALE" for r in records),
            "checked_at_utc":now.isoformat()}

def collect(producer,route,*,snapshots=2,interval=60,fetch=fetch_positions,sleep=time.sleep):
    if type(snapshots) is not int or not 1<=snapshots<=3 or not 60<=interval<=300:
        raise ValueError("bounded polling requires 1–3 snapshots and 60–300 second interval")
    results=[]
    for i in range(snapshots):
        if i:
            sleep(interval)
        items=fetch(route)
        results.append(publish_snapshot(producer,items,datetime.now(timezone.utc),route))
    return {"mode":"LIVE","route":route,"topic":TOPIC,"snapshots":results,
            "total_delivered":sum(s["delivered"] for s in results),
            "continuous_service":False,"production_model_loaded":False}

def main():
    from confluent_kafka import Producer
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--route",default="M15")
    p.add_argument("--snapshots",type=int,default=2)
    p.add_argument("--output",required=True)
    a=p.parse_args()
    try:
        producer=Producer({"bootstrap.servers":"127.0.0.1:9092","enable.idempotence":True,
                           "acks":"all","message.timeout.ms":30000})
        report=collect(producer,a.route,snapshots=a.snapshots)
        with Path(a.output).open("x",encoding="utf-8") as f:
            json.dump(report,f,indent=2,allow_nan=False)
        print(json.dumps(report,indent=2,allow_nan=False))
    except FeedError as exc:
        print(json.dumps({"status":"ACQUISITION_FAILED","reason":str(exc)}))
        return 1
    except Exception as exc:
        print(json.dumps({"status":"LIVE_PIPELINE_FAILED","reason":type(exc).__name__}))
        return 1
    return 0
if __name__=="__main__":
    raise SystemExit(main())
