"""Materialize live-origin observations and report aggregates at explicit cutoffs."""
from collections import Counter
from datetime import datetime,timezone
from .feature_store import LiveOriginFeatureStore,group_key,unpack
from .events import timestamp

def materialize(client,run_id,records,now):
    if now.utcoffset() is None:
        raise ValueError("aware audit clock required")
    if not 0<len(records)<=10000:
        raise ValueError("bounded nonempty snapshot required")
    store=LiveOriginFeatureStore(client,run_id)
    counts=Counter()
    groups={}
    ordered=sorted(records,key=lambda r:(timestamp(r["available_at"]),timestamp(r["observed_at"]),r["event_id"]))
    for row in ordered:
        if row.get("mode")!="LIVE" or row.get("source")!="mta:gtfs-rt":
            raise ValueError("non-live record in live-origin cache")
        item=unpack(row)
        if item.event.event_id!=row["event_id"]:
            raise ValueError("event ID mismatch")
        if item.available_at>now:
            raise ValueError("future availability")
        if not item.event.trip_id:
            counts["missing_trip"]+=1
            continue
        counts[store.put(item)]+=1
        groups[group_key(item.event)]=item
    # Evaluate at the final acquisition cutoff to distinguish acquisition readiness
    # from later batch-processing freshness. Current time remains authoritative.
    cutoff=max(timestamp(r["available_at"]) for r in ordered)
    at_capture=Counter()
    at_audit=Counter()
    for item in groups.values():
        at_capture[store.get(item.event,cutoff)["status"]]+=1
        at_audit[store.get(item.event,now)["status"]]+=1
    return {"mode":"LIVE_ORIGIN_SNAPSHOT","records":len(records),"trip_groups":len(groups),
            "materialization_counts":dict(counts),"capture_cutoff_utc":cutoff.isoformat(),
            "audit_at_utc":now.isoformat(),"ready_at_capture":at_capture["READY"],
            "ready_at_audit":at_audit["READY"],"capture_status_counts":dict(at_capture),
            "audit_status_counts":dict(at_audit),"continuous_service":False,
            "production_model_loaded":False,"stop_eta_supported":False}
