"""Single authenticated snapshot validation. Emit aggregate evidence only."""
import json
from datetime import datetime,timezone
from statistics import median
from .mta import fetch_positions,FeedError

def summarize(items, now):
    ages=[(now-o.event.observed_at).total_seconds() for o in items]
    fresh=sum(0<=age<=120 for age in ages)
    stale=sum(age>120 for age in ages)
    invalid=sum(age<0 for age in ages)
    return {"mode":"LIVE","checked_at_utc":now.isoformat(),
            "status":"FRESH_OBSERVATIONS" if fresh else "NO_FRESH_OBSERVATIONS",
            "observations":len(items),"unique_vehicles":len({o.event.vehicle_id for o in items}),
            "routes":len({o.event.route_id for o in items}),
            "fresh_observations":fresh,"stale_observations":stale,"invalid_clock":invalid,
            "median_age_seconds":median(ages) if ages else None,
            "m15_observations":sum(o.event.route_id=="M15" for o in items),
            "m15_fresh":sum(o.event.route_id=="M15" and 0<=age<=120 for o,age in zip(items,ages)),
            "production_model_loaded":False,"stop_eta_supported":False}

def main():
    try:
        items=fetch_positions()
    except FeedError as exc:
        # FeedError messages in MTA client contain only sanitized status/type.
        print(json.dumps({"status":"ACQUISITION_FAILED","reason":str(exc)}))
        return 1
    except Exception as exc:
        print(json.dumps({"status":"ACQUISITION_FAILED","reason":type(exc).__name__}))
        return 1
    report=summarize(items,datetime.now(timezone.utc))
    print(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report["fresh_observations"] else 2

if __name__=="__main__":
    raise SystemExit(main())
