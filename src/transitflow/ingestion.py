"""Provider-specific observation adapters; no network access on import."""
from dataclasses import dataclass
from datetime import datetime, timezone
from .events import VehicleEvent, timestamp


@dataclass(frozen=True, slots=True)
class Observation:
    event: VehicleEvent
    available_at: datetime
    provider_record_id: str | None = None
    # Transient GTFS-RT audit metadata; not part of persisted event identity.
    service_start_date: str | None = None
    stop_id: str | None = None
    stop_sequence: int | None = None
    stop_status: str | None = None

    def __post_init__(self):
        if self.available_at.utcoffset() is None:
            raise ValueError("available_at must be timezone-aware")
        if self.available_at < self.event.observed_at:
            raise ValueError("vehicle timestamp exceeds availability time")

    def record(self, mode: str, now: datetime | None = None):
        if mode not in {"REPLAY", "SYNTHETIC", "LIVE"}:
            raise ValueError("invalid observation mode")
        freshness = None
        if mode == "LIVE":
            if now is None or now.utcoffset() is None:
                raise ValueError("live freshness requires an aware clock")
            age = (now - self.event.observed_at).total_seconds()
            freshness = "FRESH" if 0 <= age <= 120 else "STALE" if age > 120 else "INVALID_CLOCK"
        return {**self.event.record(), "event_id": self.event.event_id,
                "available_at": self.available_at.isoformat(),
                "provider_record_id": self.provider_record_id,
                "mode": mode, "freshness": freshness}


def utc_archive_time(value):
    # TransitLab documents its timezone-naive Parquet timestamps as UTC.
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc) if value.utcoffset() is None else value.astimezone(timezone.utc)
    if isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return utc_archive_time(parsed)
    raise ValueError("missing archive timestamp")


def archive_observation(row):
    if row["event"] == "removed":
        return None
    if row["event"] not in {"baseline", "added", "changed"}:
        raise ValueError("unknown archive event")
    if row["source"] not in {"archive", "collector"}:
        raise ValueError("unknown archive source")
    event = VehicleEvent(
        source="transitlab:" + row["source"], vehicle_id=row["vehicle_id"],
        route_id=row["route_id"], observed_at=utc_archive_time(row["vehicle_ts"]),
        latitude=row["lat"], longitude=row["lon"], trip_id=row.get("trip_id") or None)
    return Observation(event, utc_archive_time(row["observed_at"]), row.get("row_id"))


ARCHIVE_COLUMNS = ("row_id", "event", "source", "vehicle_id", "route_id", "trip_id",
                   "vehicle_ts", "observed_at", "lat", "lon")


def read_archive(path, route, limit=10000, *, clock_audit=None):
    """Yield up to limit valid position rows from a local file; fail on invalid matching rows."""
    import pyarrow.parquet as pq
    if not route or limit < 1:
        raise ValueError("route and positive limit required")
    parquet = pq.ParquetFile(path)
    missing = set(ARCHIVE_COLUMNS) - set(parquet.schema_arrow.names)
    if missing:
        raise ValueError("archive schema missing: " + ", ".join(sorted(missing)))
    emitted = 0
    rejected = 0
    if clock_audit is not None:
        clock_audit.update(accepted=0, clock_rejected=0)
    for batch in parquet.iter_batches(batch_size=4096, columns=list(ARCHIVE_COLUMNS)):
        for row in batch.to_pylist():
            if row["route_id"] != route:
                continue
            # Opt-in quarantine for known clock inversion only; other defects fail closed.
            if clock_audit is not None and row['event'] in {'baseline','added','changed'}:
                if utc_archive_time(row['vehicle_ts']) > utc_archive_time(row['observed_at']):
                    rejected += 1
                    clock_audit['clock_rejected'] = rejected
                    if rejected > 100:
                        raise ValueError('clock rejection count exceeded 100')
                    continue
            item = archive_observation(row)
            if item is None:
                continue
            emitted += 1
            if clock_audit is not None:
                clock_audit['accepted'] = emitted
            yield item
            if emitted >= limit:
                if clock_audit is not None and rejected / (emitted + rejected) > .01:
                    raise ValueError('clock rejection rate exceeds 1%')
                return
    if clock_audit is not None and rejected and rejected / (emitted + rejected) > .01:
        raise ValueError('clock rejection rate exceeds 1%')


def decode_gtfs(payload: bytes, received_at: datetime, route=None):
    """Decode a full GTFS-RT snapshot; yield observations only, not deleted state."""
    from google.transit import gtfs_realtime_pb2 as pb
    feed = pb.FeedMessage()
    feed.ParseFromString(payload)
    if not feed.IsInitialized():
        raise ValueError("incomplete GTFS feed")
    if feed.header.incrementality == pb.FeedHeader.DIFFERENTIAL:
        raise ValueError("differential feed unsupported")
    for entity in feed.entity:
        if entity.is_deleted or not entity.HasField("vehicle"):
            continue
        v = entity.vehicle
        if not (v.HasField("position") and v.HasField("timestamp")
                and v.HasField("vehicle") and v.HasField("trip")):
            continue
        if not v.timestamp or (route is not None and v.trip.route_id != route):
            continue
        if not v.vehicle.id or not v.trip.route_id:
            continue
        event = VehicleEvent(source="mta:gtfs-rt", vehicle_id=v.vehicle.id,
            route_id=v.trip.route_id, observed_at=datetime.fromtimestamp(v.timestamp, timezone.utc),
            latitude=v.position.latitude, longitude=v.position.longitude, trip_id=v.trip.trip_id or None)
        yield Observation(event, received_at, entity.id,
                          v.trip.start_date if v.trip.HasField('start_date') else None,
                          v.stop_id if v.HasField('stop_id') else None,
                          v.current_stop_sequence if v.HasField('current_stop_sequence') else None,
                          pb.VehiclePosition.VehicleStopStatus.Name(v.current_status) if v.HasField('current_status') else None)
