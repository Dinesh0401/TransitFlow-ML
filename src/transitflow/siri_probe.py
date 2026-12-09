"""Aggregate next-stop proximity evidence from documented SIRI VM, not ground truth."""
import json
import math
import os
from collections import Counter
from datetime import datetime,timezone
from urllib.parse import urlencode
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError
from .events import timestamp
from .stop_observations import read_index

URL="https://bustime-classic.mta.info/api/siri/vehicle-monitoring.json"
LINE="MTA NYCT_M15"
MAX_BYTES=16*1024*1024
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def fetch():
    key=os.environ.get("MTA_BUS_API_KEY","").strip()
    if not key:raise ValueError("MTA key not configured")
    query=urlencode({"key":key,"version":"2","OperatorRef":"MTA","LineRef":LINE,"VehicleMonitoringDetailLevel":"normal"})
    try:
        with build_opener(NoRedirect()).open(Request(URL+"?"+query,headers={"Accept":"application/json","User-Agent":"TransitFlowML/0.1"}),timeout=20) as response:
            raw=response.read(MAX_BYTES+1)
    except HTTPError as exc:
        raise RuntimeError(f"SIRI HTTP status {exc.code}") from None
    except (URLError,OSError) as exc:
        raise RuntimeError(f"SIRI transport failure ({type(exc).__name__})") from None
    if not 0<len(raw)<=MAX_BYTES:raise ValueError("SIRI payload exceeds budget")
    try:return json.loads(raw)
    except (ValueError,UnicodeError):raise ValueError("invalid SIRI JSON") from None

def summarize(payload,now,allowed_stops):
    if now.utcoffset() is None:raise ValueError("aware clock required")
    delivery=payload["Siri"]["ServiceDelivery"]["VehicleMonitoringDelivery"]
    activities=[]
    for d in delivery:
        if d.get("Status") is False:raise ValueError("provider reports failure")
        activities.extend(d.get("VehicleActivity",[]))
    if len(activities)>10000:raise ValueError("activity budget exceeded")
    counts=Counter()
    for row in activities:
        counts["activities"]+=1
        stage="journey"
        try:
            j=row["MonitoredVehicleJourney"]
            if j.get("LineRef")!=LINE or j.get("Monitored") is not True:
                counts["unmonitored_or_wrong_route"]+=1;continue
            flags=j.get("ProgressStatus",[])
            flags=flags if isinstance(flags,list) else [flags]
            if any(flag in {"layover","spooking","prevTrip"} for flag in flags):
                counts["excluded_progress_status"]+=1;continue
            stage="recorded_at"
            age=(now-timestamp(row["RecordedAtTime"])).total_seconds()
            if not 0<=age<=120:
                counts["stale_or_future"]+=1;continue
            stage="monitored_call"
            call=j["MonitoredCall"]
            stage="stop_ref"
            ref=call["StopPointRef"]
            if not isinstance(ref,str) or not ref.startswith("MTA_") or ref.removeprefix("MTA_") not in allowed_stops:
                counts["stop_not_on_route"]+=1;continue
            stage="distance_extension"
            if "DistanceFromStop" in call:
                meters=call["DistanceFromStop"]
                proximity=call.get("ArrivalProximityText")
                layout="direct"
            else:
                dist=call["Extensions"]["Distances"]
                meters=dist["DistanceFromCall"]
                proximity=dist.get("PresentableDistance")
                layout="legacy"
            stage="distance_value"
            if isinstance(meters,bool) or not isinstance(meters,(float,int)) or not math.isfinite(meters) or meters<0:
                raise ValueError("invalid distance")
            counts["fresh_route_stop_proximity"]+=1
            counts["validated_"+layout+"_distance"]+=1
            if isinstance(proximity,str) and proximity.strip().lower()=="at stop" and meters<=30.48:
                counts["provider_at_stop_proximity"]+=1
        except (KeyError,TypeError,ValueError,AttributeError):
            counts["missing_or_invalid_metadata"]+=1
            counts["invalid_"+stage]+=1
    return {"mode":"SIRI_PROXIMITY_AUDIT","audited_at_utc":now.isoformat(),"counts":dict(counts),"verified_arrival_labels":False,
            "historical_stop_eta_supported":False,"production_promotion":False}

def main():
    from pathlib import Path
    from .schedule_snapshot import acquire
    p="data/siri-current.zip"
    meta=acquire(p)
    _,_,_,_,sequence=read_index(p)
    report=summarize(fetch(),datetime.now(timezone.utc),set(sequence.values()))
    report["schedule_sha256"]=meta["sha256"]
    Path("siri-report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
