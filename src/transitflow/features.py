"""Shared point-in-time feature definitions for training and replay serving."""
from zoneinfo import ZoneInfo
from .trajectory import distance_m

FEATURE_VERSION="movement-v1"
FEATURE_NAMES=("latitude","longitude","speed_mps","age_seconds","sample_gap_seconds","local_hour")
NY=ZoneInfo("America/New_York")

def movement_features(previous,current,asof):
    if asof.utcoffset() is None:
        raise ValueError("asof requires timezone")
    a,b=previous.event,current.event
    key=lambda e:(e.source,e.vehicle_id,e.route_id,e.trip_id,e.observed_at.astimezone(NY).date())
    if not a.trip_id or key(a)!=key(b):
        raise ValueError("observations must share a known trip group")
    if max(previous.available_at,current.available_at)>asof:
        raise ValueError("observation unavailable at prediction time")
    age=(asof-b.observed_at).total_seconds()
    dt=(b.observed_at-a.observed_at).total_seconds()
    if not 0<=age<=120 or not 0<dt<=300:
        raise ValueError("stale or invalid GPS interval")
    speed=distance_m(a,b)/dt
    if speed>35:
        raise ValueError("implausible speed")
    local=asof.astimezone(NY)
    return (b.latitude,b.longitude,speed,age,dt,local.hour+local.minute/60)
