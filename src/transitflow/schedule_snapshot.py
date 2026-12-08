"""Acquire current Manhattan GTFS from documented source; never assume history."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
from zipfile import ZipFile
from .gtfs_static import MAX_ZIP,rows,audit

URL="https://rrgtfsfeeds.s3.amazonaws.com/gtfs_m.zip"
HISTORICAL_SHA1="44b9897f35b3b0a4a167f3f53f9ff4e5774e0d01"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def acquire(path):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        raise FileExistsError("schedule already exists")
    with build_opener(NoRedirect()).open(Request(URL,headers={"User-Agent":"TransitFlowML/0.1"}),timeout=60) as response:
        raw=response.read(MAX_ZIP+1)
    if not 0<len(raw)<=MAX_ZIP:
        raise ValueError("schedule size outside budget")
    sha1=hashlib.sha1(raw,usedforsecurity=False).hexdigest()
    sha256=hashlib.sha256(raw).hexdigest()
    with path.open("xb") as f:f.write(raw)
    try:
        with ZipFile(path) as z:
            required={"routes.txt","trips.txt","stops.txt","stop_times.txt"}
            if not required.issubset(z.namelist()):
                raise ValueError("missing schedule tables")
            info=list(rows(z,"feed_info.txt",False))
            route_ids={r["route_id"] for r in rows(z,"routes.txt") if r["route_short_name"]=="M15"}
            if not route_ids:
                raise ValueError("M15 route absent")
        return {"source_url":URL,"retrieved_at_utc":datetime.now(timezone.utc).isoformat(),
                "bytes":len(raw),"sha1":sha1,"sha256":sha256,
                "exact_pinned_historical_match":sha1==HISTORICAL_SHA1,
                "feed_start":info[0].get("feed_start_date") if len(info)==1 else None,
                "feed_end":info[0].get("feed_end_date") if len(info)==1 else None,
                "route_ids":len(route_ids),"historical_labels_approved":False}
    except BaseException:
        path.unlink(missing_ok=True)
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True)
    a=p.parse_args()
    print(json.dumps(acquire(a.output),indent=2))
if __name__=="__main__":
    main()
