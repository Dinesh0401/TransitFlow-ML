"""Read-only catalog readiness check; never reserve or fit on consumed dates."""
from datetime import datetime,timezone,date
import json
from .history import catalog,partition_url
from .research_scheduler import RESERVED_THROUGH

def preview(info,today):
    t=next((t for t in info["tables"] if t["name"]=="bus_vehicle_positions"),None)
    if t is None:raise ValueError("missing catalog table")
    days=set()
    for url in t["files"]:
        try:d=date.fromisoformat(url.rsplit("/",1)[-1].removesuffix(".parquet"))
        except (ValueError,AttributeError):continue
        if RESERVED_THROUGH<d<today and url==partition_url(d):days.add(d.isoformat())
    return {"status":"CATALOG_PREFLIGHT_REQUIRED" if len(days)>=4 else "WAITING_FOR_FRESH_DATA",
            "today_utc":today.isoformat(),"reserved_through":RESERVED_THROUGH.isoformat(),
            "completed_catalog_days":sorted(days),"required_days":4,
            "eligibility_verified":False,"reservation_created":False,"model_trained":False,
            "production_promotion":False}

def main():
    print(json.dumps(preview(catalog(),datetime.now(timezone.utc).date()),indent=2))
if __name__=="__main__":main()
