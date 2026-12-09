"""Read a bounded, trusted local aggregate report; never advertise a live stream."""
import json
from datetime import datetime,timezone
from pathlib import Path
from .events import timestamp

def status(path,now=None):
    now=now or datetime.now(timezone.utc)
    base={"mode":"LIVE_ORIGIN_SNAPSHOT","continuous_service":False,
          "production_model_loaded":False,"stop_eta_supported":False}
    if not path:
        return {**base,"status":"NOT_CONFIGURED"}
    try:
        with Path(path).open("rb") as f:
            raw=f.read(65537)
        if len(raw)>65536:
            raise ValueError("report too large")
        r=json.loads(raw)
        if r["mode"]!="LIVE_ORIGIN_SNAPSHOT" or r["continuous_service"] is not False:
            raise ValueError("incorrect report scope")
        captured=timestamp(r["capture_cutoff_utc"])
        audited=timestamp(r["audit_at_utc"])
        age=(now-captured).total_seconds()
        if not captured<=audited<=now:
            raise ValueError("invalid report timestamps")
        records,groups,ready=[r[k] for k in ("records","trip_groups","ready_at_capture")]
        if any(type(v) is not int for v in (records,groups,ready)) or not 0<=ready<=groups<=records<=10000:
            raise ValueError("invalid counts")
        return {**base,"status":"STALE_SNAPSHOT" if age>120 else "RECENT_SNAPSHOT",
                "capture_cutoff_utc":captured.isoformat(),"snapshot_age_seconds":round(age,2),
                "records":records,"trip_groups":groups,"ready_at_capture":ready,
                "current_ready":None}
    except (OSError,ValueError,TypeError,KeyError,OverflowError):
        return {**base,"status":"UNAVAILABLE"}
