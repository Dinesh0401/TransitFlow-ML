"""Actual Redis integration with a synthetic two-observation fixture."""
from datetime import datetime,timezone,timedelta
import os,time,uuid
import redis
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.features import movement_features,FEATURE_NAMES
from transitflow.feature_store import ReplayFeatureStore
T=datetime(2026,10,6,12,tzinfo=timezone.utc)
def item(s,lat):
    t=T+timedelta(seconds=s)
    return Observation(VehicleEvent("fixture","v","M15",t,lat,-73.5,"t"),t+timedelta(seconds=5))
def main():
    client=redis.Redis(host="127.0.0.1",port=6379,socket_timeout=2)
    assert client.ping()
    run=uuid.uuid4().hex
    store=ReplayFeatureStore(client,run,ttl_seconds=5)
    other=ReplayFeatureStore(client,run+"-other")
    a,b=item(0,40.5),item(30,40.501)
    assert store.put(a)=="WARMUP"
    assert store.put(b)=="UPDATED"
    assert store.put(b)=="DUPLICATE"
    result=store.get(b.event,b.available_at)
    assert result["status"]=="READY"
    assert list(result["features"].values())==list(movement_features(a,b,b.available_at))
    assert other.get(b.event,b.available_at)["status"]=="UNAVAILABLE"
    assert store.get(b.event,T+timedelta(seconds=31))["status"]=="STALE_OR_UNAVAILABLE"
    assert store.get(b.event,T+timedelta(seconds=151))["status"]=="STALE_OR_UNAVAILABLE"
    assert store.put(item(30,40.502))=="CONFLICT_OR_LATE"
    assert store.get(b.event,b.available_at)["status"]=="WARMUP_OR_CONFLICT"
    assert 0<client.ttl(store.key(b.event))<=5
    deadline=time.monotonic()+8
    while client.exists(store.key(b.event)) and time.monotonic()<deadline:
        time.sleep(.2)
    assert not client.exists(store.key(b.event))
    assert store.get(b.event,b.available_at)["status"]=="UNAVAILABLE"
    print("Redis integration passed: pair parity, dedup, run isolation, future/stale rejection, conflict invalidation, TTL expiry")
if __name__=="__main__":
    main()
