"""Current GTFS stop-status evidence, not verified ground-truth arrival labels."""
from collections import Counter,defaultdict
from datetime import datetime,timedelta
from math import isfinite
from types import SimpleNamespace
from zipfile import ZipFile
from .gtfs_static import rows,active_services,NY
from .trajectory import distance_m

def read_index(path,route="M15"):
    with ZipFile(path) as z:
        info=list(rows(z,"feed_info.txt"))
        if len(info)!=1:raise ValueError("single feed info required")
        start,end=[datetime.strptime(info[0][k],"%Y%m%d").date() for k in ("feed_start_date","feed_end_date")]
        routes={r["route_id"] for r in rows(z,"routes.txt") if r["route_short_name"]==route}
        trips={}
        for r in rows(z,"trips.txt"):
            if r["route_id"] in routes:
                if r["trip_id"] in trips:raise ValueError("duplicate trip")
                trips[r["trip_id"]]=r["service_id"]
        stops={}
        for r in rows(z,"stops.txt"):
            lat,lon=float(r["stop_lat"]),float(r["stop_lon"])
            if not isfinite(lat) or not isfinite(lon) or not -90<=lat<=90 or not -180<=lon<=180:
                raise ValueError("invalid stop coordinates")
            if r["stop_id"] in stops:raise ValueError("duplicate stop")
            stops[r["stop_id"]]=SimpleNamespace(latitude=lat,longitude=lon)
        sequence={}
        for r in rows(z,"stop_times.txt"):
            if r["trip_id"] not in trips:continue
            key=(r["trip_id"],int(r["stop_sequence"]))
            if key in sequence:raise ValueError("duplicate stop sequence")
            sequence[key]=r["stop_id"]
    return start,end,trips,stops,sequence

def audit_snapshots(path,snapshots,route="M15"):
    if not 1<=len(snapshots)<=3 or sum(map(len,snapshots))>10000:
        raise ValueError("bounded snapshots required")
    start,end,trips,stops,sequence=read_index(path,route)
    counts=Counter()
    history=defaultdict(list)
    active={}
    with ZipFile(path) as z:
        for items in snapshots:
            for o in items:
                counts["observations"]+=1
                e=o.event
                if e.source!="mta:gtfs-rt" or e.route_id!=route or not e.trip_id:
                    counts["invalid_source_or_trip"]+=1;continue
                if o.stop_status not in {"IN_TRANSIT_TO","INCOMING_AT","STOPPED_AT"} or o.stop_id is None or o.stop_sequence is None:
                    counts["missing_stop_metadata"]+=1;continue
                try:
                    hint=o.service_start_date
                    if not hint or len(hint)!=8 or not hint.isascii() or not hint.isdigit():raise ValueError()
                    day=datetime.strptime(hint,"%Y%m%d").date()
                    local=e.observed_at.astimezone(NY).date()
                    if day not in (local,local-timedelta(days=1)) or not start<=day<=end:raise ValueError()
                except ValueError:
                    counts["invalid_service_date"]+=1;continue
                if day not in active:active[day]=active_services(z,day)
                if trips.get(e.trip_id) not in active[day]:
                    counts["inactive_or_unmatched_trip"]+=1;continue
                if sequence.get((e.trip_id,o.stop_sequence))!=o.stop_id or o.stop_id not in stops:
                    counts["stop_sequence_mismatch"]+=1;continue
                if not 0<=(o.available_at-e.observed_at).total_seconds()<=120:
                    counts["stale_at_acquisition"]+=1;continue
                counts["matched_stop_status"]+=1
                near=distance_m(e,stops[o.stop_id])<=50
                if o.stop_status=="STOPPED_AT":
                    counts["stopped_near_stop" if near else "stopped_far_from_stop"]+=1
                history[(e.vehicle_id,e.trip_id,hint,o.stop_sequence,o.stop_id)].append((o,near))
    widths=[]
    for group in history.values():
        by_time=defaultdict(list)
        for o,near in group:by_time[o.event.observed_at].append((o,near))
        previous=None
        for stamp,items in sorted(by_time.items()):
            if len({(o.event.event_id,o.stop_status,near) for o,near in items})!=1:
                counts["conflicting_timestamp"]+=1;previous=None;continue
            current=min(items,key=lambda r:r[0].available_at)
            if previous:
                a,_=previous;b,near=current
                gap=(b.event.observed_at-a.event.observed_at).total_seconds()
                if a.stop_status in {"IN_TRANSIT_TO","INCOMING_AT"} and b.stop_status=="STOPPED_AT" and near and 0<gap<=120 and a.available_at<=b.available_at:
                    widths.append(gap)
            previous=current
    return {"mode":"CURRENT_STOP_STATUS_AUDIT","counts":dict(counts),"candidate_arrival_brackets":len(widths),
            "mean_bracket_seconds":sum(widths)/len(widths) if widths else None,
            "max_bracket_seconds":max(widths) if widths else None,"verified_arrival_labels":False,
            "historical_stop_eta_supported":False,"production_promotion":False}
