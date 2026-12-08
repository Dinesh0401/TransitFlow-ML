"""Bounded offline trajectory preparation; not an arrival-label generator."""
from dataclasses import dataclass
from math import radians, sin, cos, asin, sqrt
from collections import defaultdict
from .ingestion import Observation


def distance_m(a, b):
    lat1, lat2 = radians(a.latitude), radians(b.latitude)
    dlat = lat2 - lat1
    dlon = radians(b.longitude - a.longitude)
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 6371008.8 * 2 * asin(sqrt(max(0.0, min(1.0, h))))


@dataclass(frozen=True)
class Segment:
    previous: Observation
    current: Observation
    elapsed_seconds: float
    distance_m: float
    speed_mps: float


def prepare(observations, *, max_rows=100000, max_gap_seconds=300, max_speed_mps=35):
    """Offline audit only. Retain earliest available exact duplicates; exclude
    conflicting same-time positions and never connect across a known conflict.
    Missing trip IDs are not safe for trip-level segment construction.
    """
    if not 0 < max_rows <= 100000 or max_gap_seconds <= 0 or max_speed_mps <= 0:
        raise ValueError("invalid trajectory limits")
    stats = dict(input_rows=0, duplicates=0, missing_trip=0, conflicts=0,
                 gaps=0, implausible_speed=0, segments=0)
    unique = {}
    for item in observations:
        stats["input_rows"] += 1
        if stats["input_rows"] > max_rows:
            raise ValueError("trajectory row budget exceeded")
        key = item.event.event_id
        if key in unique:
            stats["duplicates"] += 1
            if item.available_at >= unique[key].available_at:
                continue
        unique[key] = item
    groups = defaultdict(lambda: defaultdict(list))
    for item in unique.values():
        e = item.event
        if not e.trip_id:
            stats["missing_trip"] += 1
            continue
        groups[(e.source, e.vehicle_id, e.route_id, e.trip_id)][e.observed_at].append(item)
    segments = []
    for group in groups.values():
        previous = None
        for _, items in sorted(group.items()):
            if len(items) != 1:
                stats["conflicts"] += 1
                previous = None
                continue
            current = items[0]
            if previous is not None:
                elapsed = (current.event.observed_at - previous.event.observed_at).total_seconds()
                dist = distance_m(previous.event, current.event)
                speed = dist / elapsed
                if elapsed > max_gap_seconds:
                    stats["gaps"] += 1
                elif speed > max_speed_mps:
                    stats["implausible_speed"] += 1
                    previous = None
                    continue
                else:
                    segments.append(Segment(previous, current, elapsed, dist, speed))
            previous = current
    stats["segments"] = len(segments)
    return segments, stats
