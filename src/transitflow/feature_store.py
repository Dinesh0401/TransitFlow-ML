"""Replay-only Redis latest-pair store, isolated by replay run and trip.

Monotonic input contract. Does not implement arbitrary historical as-of lookup.
"""
import hashlib
import json
import re
from .events import VehicleEvent,timestamp
from .ingestion import Observation
from .features import NY,FEATURE_VERSION,FEATURE_NAMES,movement_features

def group_key(event):
    if not event.trip_id:
        raise ValueError("trip identity required")
    return (event.source,event.vehicle_id,event.route_id,event.trip_id,
            event.observed_at.astimezone(NY).date().isoformat())

def unpack(record):
    return Observation(VehicleEvent.from_record(record),timestamp(record["available_at"]))

def transition(state,item,*,mode="REPLAY"):
    """Return new state and status; invalidate on late/conflicting observation."""
    record=item.record(mode,item.available_at)
    cutoff=item.available_at.isoformat()
    group_key(item.event)
    if state is None:
        return {"previous":None,"current":record,"invalid":False,"last_available_at":cutoff},"WARMUP"
    old=unpack(state["current"])
    if group_key(old.event)!=group_key(item.event):
        raise ValueError("mismatched group")
    if item.available_at<timestamp(state["last_available_at"]):
        raise ValueError("availability order violated")
    if item.event.event_id==old.event.event_id:
        return {**state,"last_available_at":cutoff},"DUPLICATE"
    if item.event.observed_at<=old.event.observed_at:
        return {"previous":None,"current":state["current"],"invalid":True,"last_available_at":cutoff},"CONFLICT_OR_LATE"
    return {"previous":None if state["invalid"] else state["current"],
            "current":record,"invalid":False,"last_available_at":cutoff},"WARMUP" if state["invalid"] else "UPDATED"

class ReplayFeatureStore:
    def __init__(self,client,run_id,ttl_seconds=900):
        if not isinstance(run_id,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}",run_id):
            raise ValueError("invalid replay run id")
        if type(ttl_seconds) is not int or not 1<=ttl_seconds<=3600:
            raise ValueError("invalid TTL")
        self.mode="REPLAY"
        self.client=client
        self.prefix=f"transitflow:replay:{run_id}:"
        self.ttl=ttl_seconds
    def key(self,event):
        raw=json.dumps(group_key(event),separators=(",",":")).encode()
        return self.prefix+hashlib.sha256(raw).hexdigest()
    def put(self,item):
        from redis.exceptions import WatchError
        key=self.key(item.event)
        for _ in range(5):
            try:
                with self.client.pipeline() as pipe:
                    pipe.watch(key)
                    raw=pipe.get(key)
                    state=json.loads(raw) if raw else None
                    updated,status=transition(state,item,mode=self.mode)
                    pipe.multi()
                    pipe.set(key,json.dumps(updated,allow_nan=False),ex=self.ttl)
                    pipe.execute()
                    return status
            except WatchError:
                continue
        raise RuntimeError("concurrent update retry budget exhausted")
    def get(self,event,asof):
        raw=self.client.get(self.key(event))
        if raw is None:
            return {"status":"UNAVAILABLE","mode":self.mode}
        state=json.loads(raw)
        if asof.utcoffset() is None or timestamp(state["last_available_at"])>asof:
            return {"status":"STALE_OR_UNAVAILABLE","mode":self.mode}
        if state["invalid"] or not state["previous"]:
            return {"status":"WARMUP_OR_CONFLICT","mode":self.mode}
        try:
            values=movement_features(unpack(state["previous"]),unpack(state["current"]),asof)
        except ValueError:
            return {"status":"STALE_OR_UNAVAILABLE","mode":self.mode}
        return {"status":"READY","mode":self.mode,"feature_version":FEATURE_VERSION,
                "features":dict(zip(FEATURE_NAMES,values)),
                "asof":asof.isoformat(),"trained_model":False}

class LiveOriginFeatureStore(ReplayFeatureStore):
    """Isolated bounded live-origin snapshot cache, never a live serving guarantee."""
    def __init__(self,client,run_id,ttl_seconds=300):
        super().__init__(client,run_id,ttl_seconds)
        self.mode="LIVE"
        self.prefix=f"transitflow:live-origin:{run_id}:"
    def put(self,item):
        if item.event.source!="mta:gtfs-rt":
            raise ValueError("unexpected live source")
        return super().put(item)
