"""Audit a pinned historical GTFS schedule before constructing arrival labels."""
import argparse
import csv
from datetime import date, datetime, timedelta
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo
from .ingestion import read_archive

NY = ZoneInfo("America/New_York")
MAX_MEMBER = 256 * 1024 * 1024
MAX_ZIP = 128 * 1024 * 1024

def rows(z, name, required=True):
    try:
        info = z.getinfo(name)
    except KeyError:
        if required:
            raise ValueError(f"missing GTFS table: {name}") from None
        return
    if info.file_size > MAX_MEMBER:
        raise ValueError(f"GTFS table exceeds byte budget: {name}")
    with z.open(info) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
        yield from csv.DictReader(text)

def active_services(z, day):
    stamp = day.strftime("%Y%m%d")
    weekday = day.strftime("%A").lower()
    active = {r["service_id"] for r in rows(z,"calendar.txt",False)
              if r["start_date"] <= stamp <= r["end_date"] and r[weekday] == "1"}
    for r in rows(z,"calendar_dates.txt",False):
        if r["date"] == stamp:
            if r["exception_type"] == "1":
                active.add(r["service_id"])
            elif r["exception_type"] == "2":
                active.discard(r["service_id"])
            else:
                raise ValueError("invalid calendar exception")
    return active

def audit(path, expected_sha1, route_short_name, observations):
    path = Path(path)
    if path.stat().st_size > MAX_ZIP:
        raise ValueError("GTFS ZIP exceeds byte budget")
    sha1 = hashlib.sha1(usedforsecurity=False)
    sha256 = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            sha1.update(block)
            sha256.update(block)
    if sha1.hexdigest() != expected_sha1.lower():
        raise ValueError("GTFS version hash mismatch")
    # A small offline audit only; no unverified ID normalization.
    items = []
    for item in observations:
        if len(items) >= 100000:
            raise ValueError("observation budget exceeded")
        items.append(item)
    stats = dict(total=len(items), exact_trip_active_candidate=0, missing_trip_id=0,
                 unmatched_trip_id=0, route_mismatch=0, inactive_service=0,
                 ambiguous_service_date=0, outside_feed_span=0,
                 explicit_start_date=0, invalid_start_date=0)
    with ZipFile(path) as z:
        info = list(rows(z,"feed_info.txt"))
        if len(info) != 1 or not info[0].get("feed_start_date") or not info[0].get("feed_end_date"):
            raise ValueError("explicit feed validity span required")
        start = datetime.strptime(info[0]["feed_start_date"],"%Y%m%d").date()
        end = datetime.strptime(info[0]["feed_end_date"],"%Y%m%d").date()
        routes = {r["route_id"] for r in rows(z,"routes.txt") if r["route_short_name"] == route_short_name}
        if not routes:
            raise ValueError("requested route short name absent")
        trips = {}
        for r in rows(z,"trips.txt"):
            if r["trip_id"] in trips:
                raise ValueError("duplicate GTFS trip ID")
            trips[r["trip_id"]] = (r["route_id"],r["service_id"])
        cache = {}
        for item in items:
            e = item.event
            local_day = e.observed_at.astimezone(NY).date()
            days = [d for d in (local_day,local_day-timedelta(days=1)) if start <= d <= end]
            hint=item.service_start_date
            if e.source=='mta:gtfs-rt' and hint is not None:
                try:
                    if len(hint)!=8 or not hint.isascii() or not hint.isdigit():
                        raise ValueError('invalid start date format')
                    declared=datetime.strptime(hint,'%Y%m%d').date()
                    if declared not in days:
                        raise ValueError('start date outside allowed service days')
                except (ValueError,TypeError):
                    stats['invalid_start_date']+=1
                    continue
                days=[declared]
                stats['explicit_start_date']+=1
            if not days:
                stats["outside_feed_span"] += 1
            elif not e.trip_id:
                stats["missing_trip_id"] += 1
            elif e.trip_id not in trips:
                stats["unmatched_trip_id"] += 1
            elif trips[e.trip_id][0] not in routes:
                stats["route_mismatch"] += 1
            else:
                service = trips[e.trip_id][1]
                matches = 0
                for day in days:
                    if day not in cache:
                        cache[day] = active_services(z,day)
                    matches += service in cache[day]
                if matches == 0:
                    stats["inactive_service"] += 1
                elif matches > 1:
                    stats["ambiguous_service_date"] += 1
                else:
                    stats["exact_trip_active_candidate"] += 1
        return {"schedule_sha1":sha1.hexdigest(),"schedule_sha256":sha256.hexdigest(),
                "feed_start":start.isoformat(),"feed_end":end.isoformat(),
                "route_short_name":route_short_name,"candidate_route_ids":sorted(routes),
                "audit":stats,"label_generation_approved":False}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schedule",required=True)
    p.add_argument("--sha1",required=True)
    p.add_argument("--archive",required=True)
    p.add_argument("--route",default="M15")
    p.add_argument("--route-short-name",default="M15")
    p.add_argument("--limit",type=int,default=10000)
    a = p.parse_args(argv)
    if not 0 < a.limit <= 100000:
        p.error("limit must be between 1 and 100000")
    result = audit(a.schedule,a.sha1,a.route_short_name,read_archive(a.archive,a.route,a.limit))
    print(json.dumps(result,indent=2))
    if not result["audit"]["total"]:
        return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
