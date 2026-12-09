"""Offline GPS-derived stop-zone entry brackets; never verified arrival ground truth."""
import argparse
from collections import Counter, defaultdict
from datetime import timedelta
import json
from statistics import median
from zipfile import ZipFile
from .gtfs_static import audit, active_services, NY
from .stop_observations import read_index
from .trajectory import prepare, distance_m
from .ingestion import read_archive
from .transitland_probe import SHA

def unique_day(event, start, end, service, active):
    day=event.observed_at.astimezone(NY).date()
    matches=[d for d in (day,day-timedelta(days=1)) if start<=d<=end and service in active(d)]
    return matches[0] if len(matches)==1 else None

def candidates(segments,index,active,radius=30,*,private_rows=None):
    """Require outside-to-inside transition, unique nearby scheduled stop and
    same uniquely active service date. Reject repeat visits and ambiguous stops.
    Brackets describe observed proximity, not physical door-opening timestamps.
    """
    if radius not in (20,30,40):raise ValueError("unsupported radius")
    start,end,trips,stops,sequence=index
    trip_stops=defaultdict(list)
    for (trip,seq),stop in sequence.items():
        trip_stops[trip].append((seq,stop))
    repeated={trip:{s for s,n in Counter(s for _,s in values).items() if n>1}
              for trip,values in trip_stops.items()}
    counts=Counter()
    entries=defaultdict(list)
    for seg in segments:
        counts["segments"]+=1
        a,b=seg.previous,seg.current
        x,y=a.event,b.event
        if not x.source.startswith("transitlab:") or x.trip_id not in trips:
            counts["unmatched_or_wrong_source"]+=1;continue
        d1=unique_day(x,start,end,trips[x.trip_id],active)
        d2=unique_day(y,start,end,trips[y.trip_id],active)
        if d1 is None or d1!=d2:
            counts["ambiguous_service_day"]+=1;continue
        if not 0<seg.elapsed_seconds<=120 or not 0.5<=seg.speed_mps<=35 or b.available_at<a.available_at:
            counts["unreliable_segment"]+=1;continue
        if any(not 0<=(o.available_at-o.event.observed_at).total_seconds()<=120 for o in (a,b)):
            counts["stale_observation"]+=1;continue
        nearby=[(seq,s) for seq,s in trip_stops[x.trip_id] if distance_m(y,stops[s])<=radius]
        if not nearby:
            counts["outside_stop_zone"]+=1;continue
        if len(nearby)!=1 or nearby[0][1] in repeated[x.trip_id]:
            counts["ambiguous_stop"]+=1;continue
        seq,s=nearby[0]
        if distance_m(x,stops[s])<2*radius:
            counts["no_clear_entry"]+=1;continue
        entries[(x.source,x.vehicle_id,x.trip_id,d1,seq,s)].append(
            {"lower":x.observed_at,"upper":y.observed_at,"available_at":max(a.available_at,b.available_at),
             "width_seconds":seg.elapsed_seconds})
        counts["entry_candidates"]+=1
    accepted=[]
    for key,visits in entries.items():
        if len(visits)!=1:
            counts["repeat_entry_rejected"]+=len(visits);continue
        accepted.append(visits[0])
        if private_rows is not None:
            source,vehicle,trip,day,seq,stop=key
            private_rows.append({"source":source,"vehicle_id":vehicle,"trip_id":trip,"service_date":day.isoformat(),
                "stop_sequence":seq,"stop_id":stop,"lower_utc":visits[0]["lower"].isoformat(),"upper_utc":visits[0]["upper"].isoformat()})
    widths=[v["width_seconds"] for v in accepted]
    return {"radius_m":radius,"counts":dict(counts),"candidate_brackets":len(widths),
            "median_bracket_seconds":median(widths) if widths else None,
            "max_bracket_seconds":max(widths) if widths else None,
            "distinct_vehicle_trip_stop_candidates":len(accepted)}

def run(schedule,archive,limit=10000,*,private_rows=None):
    provenance=audit(schedule,SHA,"M15",[])
    index=read_index(schedule,"M15")
    clock={}
    segments,quality=prepare(read_archive(archive,"M15",limit,clock_audit=clock),max_gap_seconds=120)
    cache={}
    with ZipFile(schedule) as z:
        def active(day):
            if day not in cache:cache[day]=active_services(z,day)
            return cache[day]
        reports=[candidates(segments,index,active,radius,private_rows=private_rows if radius==30 else None) for radius in (20,30,40)]
    return {"mode":"HISTORICAL_GPS_STOP_ZONE_ENTRY_RESEARCH","schedule_sha1":provenance["schedule_sha1"],
            "route":"M15","clock_audit":clock,"trajectory_quality":quality,
            "radius_sensitivity":reports,"primary_radius_m":30,
            "verified_arrival_labels":False,"eta_training_approved":False,"production_promotion":False,
            "limitations":["GPS zone entry is not actual arrival","No stop dwell or door-opening evidence",
                           "Ambiguous service days excluded","Sample selection and GPS errors may bias candidates"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schedule",required=True)
    p.add_argument("--archive",required=True)
    p.add_argument("--limit",type=int,default=10000)
    p.add_argument("--private-export",metavar="RUN_NAME",help="Explicitly export local private 30 m brackets and coordinator mapping; never upload")
    a=p.parse_args()
    if not 0<a.limit<=100000:p.error("invalid limit")
    rows=[] if a.private_export else None
    report=run(a.schedule,a.archive,a.limit,private_rows=rows)
    if rows is not None:
        from .private_arrival_export import export
        export(rows,a.private_export)
        report["private_export_created"]=True
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
