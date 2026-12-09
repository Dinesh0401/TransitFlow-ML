"""Read a trusted local aggregate proximity report; no live arrival claims."""
import json
from datetime import datetime,timezone
from pathlib import Path
from .events import timestamp

def status(path,now=None):
    now=now or datetime.now(timezone.utc)
    base={"mode":"SIRI_PROXIMITY_AUDIT","verified_arrival_labels":False,
          "continuous_service":False,"production_promotion":False}
    if not path:return {**base,"status":"NOT_CONFIGURED"}
    try:
        with Path(path).open("rb") as f:
            raw=f.read(65537)
        if len(raw)>65536:raise ValueError("oversized report")
        r=json.loads(raw)
        if r["mode"]!="SIRI_PROXIMITY_AUDIT" or r["verified_arrival_labels"] is not False or r["production_promotion"] is not False:
            raise ValueError("incorrect scope")
        captured=timestamp(r["audited_at_utc"])
        age=(now-captured).total_seconds()
        if age<0:raise ValueError("future audit")
        c=r["counts"]
        if not isinstance(c,dict):raise ValueError("invalid counters")
        keys=("activities","fresh_route_stop_proximity","provider_at_stop_proximity","excluded_progress_status","unmonitored_or_wrong_route","stale_or_future","stop_not_on_route","missing_or_invalid_metadata")
        vals={k:c.get(k,0) for k in keys}
        if any(type(n) is not int or not 0<=n<=10000 for n in vals.values()):raise ValueError("invalid counts")
        total,valid,near=(vals[k] for k in keys[:3])
        if near>valid or valid+sum(vals[k] for k in keys[3:])!=total:
            raise ValueError("inconsistent aggregate")
        return {**base,"status":"STALE_AUDIT" if age>120 else "RECENT_AUDIT",
                "audited_at_utc":captured.isoformat(),"audit_age_seconds":round(age,2),"counts":vals}
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return {**base,"status":"UNAVAILABLE"}
