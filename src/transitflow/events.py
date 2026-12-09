"""Versioned normalized vehicle observation contract."""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math


def timestamp(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp must be ISO-8601 text")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("timezone required")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True, slots=True)
class VehicleEvent:
    source: str
    vehicle_id: str
    route_id: str
    observed_at: datetime
    latitude: float
    longitude: float
    trip_id: str | None = None

    def __post_init__(self):
        for field in (self.source, self.vehicle_id, self.route_id):
            if not isinstance(field, str) or not field.strip():
                raise ValueError("source, vehicle_id and route_id are required")
        if self.trip_id is not None and (not isinstance(self.trip_id, str) or not self.trip_id.strip()):
            raise ValueError("invalid trip_id")
        if not isinstance(self.observed_at, datetime) or self.observed_at.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware")
        object.__setattr__(self, "observed_at", self.observed_at.astimezone(timezone.utc))
        for name, bound in (("latitude", 90), ("longitude", 180)):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > bound:
                raise ValueError(f"invalid {name}")
            object.__setattr__(self, name, 0.0 if value == 0 else float(value))

    @classmethod
    def from_record(cls, row: dict):
        if not isinstance(row, dict):
            raise ValueError("expected a JSON object")
        return cls(source=row["source"], vehicle_id=row["vehicle_id"],
                   route_id=row["route_id"], observed_at=timestamp(row["observed_at"]),
                   latitude=row["latitude"], longitude=row["longitude"],
                   trip_id=row.get("trip_id"))

    def record(self) -> dict:
        return {"schema_version": 1, "source": self.source, "vehicle_id": self.vehicle_id,
                "route_id": self.route_id, "observed_at": self.observed_at.isoformat(),
                "latitude": self.latitude, "longitude": self.longitude, "trip_id": self.trip_id}

    @property
    def event_id(self) -> str:
        payload = json.dumps(self.record(), sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
