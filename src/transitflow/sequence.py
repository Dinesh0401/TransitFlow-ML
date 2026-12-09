"""Causal fixed-length history for the sequence experiment."""
from .trajectory import distance_m
from .features import NY

STEPS=4

def history_features(known,times,asof):
    """Four movement transitions from five already-available positions.
    Older transitions may exceed the current-position freshness limit.
    """
    if len(times)<STEPS+1:
        return None
    chosen=times[-(STEPS+1):]
    if any(len(known[t])!=1 for t in chosen):
        return None
    observations=[next(iter(known[t].values())) for t in chosen]
    if any(o.available_at>asof for o in observations):
        return None
    values=[]
    local=asof.astimezone(NY)
    for a,b in zip(observations,observations[1:]):
        dt=(b.event.observed_at-a.event.observed_at).total_seconds()
        age=(asof-b.event.observed_at).total_seconds()
        if not 0<dt<=300 or not 0<=age<=900:
            return None
        speed=distance_m(a.event,b.event)/dt
        if speed>35:
            return None
        values.append((b.event.latitude,b.event.longitude,speed,age,dt,local.hour+local.minute/60))
    return tuple(values)
