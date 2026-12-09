"""Schedule-independent, retrospective short-horizon movement benchmark.

Target is displacement from the most recent known GPS position to the first
observed position 60–90 seconds after prediction time, not stop arrival time.
"""
from bisect import bisect_left, insort
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from zoneinfo import ZoneInfo
from .trajectory import distance_m
from .features import movement_features
from .ingestion import Observation

NY = ZoneInfo("America/New_York")

@dataclass(frozen=True)
class Example:
    asof: object
    label_available: object
    target: float
    features: tuple
    persistence: float
    sequence: tuple = ()

def build_examples(observations, max_rows=100000, *, delay_seconds=0, drop_percent=0, include_sequence=False):
    """Stress only the feature stream; retain unmodified archival target lookup."""
    if type(delay_seconds) is not int or not 0 <= delay_seconds <= 300:
        raise ValueError("invalid simulated delay")
    if type(drop_percent) is not int or not 0 <= drop_percent < 100:
        raise ValueError("invalid simulated drop percentage")
    if not 0 < max_rows <= 100000:
        raise ValueError("invalid row budget")
    groups = defaultdict(list)
    for i, obs in enumerate(observations):
        if i >= max_rows:
            raise ValueError("row budget exceeded")
        e = obs.event
        if e.trip_id:
            groups[(e.source,e.vehicle_id,e.route_id,e.trip_id,
                    e.observed_at.astimezone(NY).date())].append(obs)
    out = []
    for group in groups.values():
        # Offline target lookup; ambiguous same-time positions are not labels.
        targets = defaultdict(dict)
        for o in sorted(group,key=lambda x:x.available_at):
            targets[o.event.observed_at].setdefault(o.event.event_id,o)
        times = sorted(targets)
        # Causal feature state, updated only with observations available at asof.
        known = defaultdict(dict)
        known_times = []
        last_prediction = None
        by_availability = defaultdict(list)
        for o in group:
            # Deterministic event-ID dropout preserves the treatment of duplicates.
            if int(o.event.event_id[:8],16)%100 < drop_percent:
                continue
            delayed = Observation(o.event, o.available_at+timedelta(seconds=delay_seconds), o.provider_record_id)
            by_availability[delayed.available_at].append(delayed)
        for asof, batch in sorted(by_availability.items()):
            for o in batch:
                ts = o.event.observed_at
                if ts not in known:
                    insort(known_times,ts)
                known[ts].setdefault(o.event.event_id,o)
            if len(known_times)<2:
                continue
            current_t, previous_t = known_times[-1],known_times[-2]
            if current_t == last_prediction or len(known[current_t])!=1 or len(known[previous_t])!=1:
                continue
            current = next(iter(known[current_t].values()))
            previous = next(iter(known[previous_t].values()))
            try:
                features = movement_features(previous,current,asof)
            except ValueError:
                continue
            speed,age=features[2:4]
            sequence=()
            if include_sequence:
                from .sequence import history_features
                sequence=history_features(known,known_times,asof)
                if sequence is None:
                    continue
            last_prediction = current_t
            target_i = bisect_left(times,asof+timedelta(seconds=60))
            if target_i == len(times) or times[target_i] > asof+timedelta(seconds=90):
                continue
            candidates = targets[times[target_i]]
            if len(candidates)!=1:
                continue
            future = next(iter(candidates.values()))
            horizon = (future.event.observed_at-current_t).total_seconds()
            displacement = distance_m(current.event,future.event)
            if displacement/horizon > 35:
                continue
            out.append(Example(asof,future.available_at,displacement,features,speed*(75+age),sequence))
    return sorted(out,key=lambda x:x.asof)

def temporal_split(examples):
    if len(examples)<100:
        raise ValueError("insufficient movement examples")
    first = examples[int(len(examples)*.6)].asof
    second = examples[int(len(examples)*.8)].asof
    train = [x for x in examples if x.asof<first and x.label_available<first]
    validation = [x for x in examples if first<=x.asof<second and x.label_available<second]
    test = [x for x in examples if x.asof>=second]
    if min(map(len,(train,validation,test)))<20:
        raise ValueError("insufficient purged chronological splits")
    return train,validation,test
