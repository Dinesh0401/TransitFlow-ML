"""Expose whitelisted collector heartbeat fields without assuming process liveness."""
import json
from pathlib import Path
from datetime import datetime,timezone
from .events import timestamp

def status(path,now=None):
    now=now or datetime.now(timezone.utc)
    base={"mode":"LOCAL_COLLECTOR","production_model_loaded":False,"stop_eta_supported":False}
    if not path:
        return {**base,"status":"NOT_CONFIGURED"}
    try:
        with Path(path).open("rb") as f:
            raw=f.read(65537)
        if len(raw)>65536:
            raise ValueError("oversized report")
        r=json.loads(raw)
        states={"STARTING","POLLING","HEALTHY","DEGRADED","AUTH_FAILED","STOPPED"}
        if r["mode"]!="LOCAL_COLLECTOR" or r["state"] not in states:
            raise ValueError("invalid state")
        heartbeat=timestamp(r["heartbeat_utc"])
        age=(now-heartbeat).total_seconds()
        if age<0:
            raise ValueError("future heartbeat")
        attempts,successes,failures,consecutive=[r[k] for k in ("attempts","successes","failures","consecutive_failures")]
        if any(type(x) is not int or x<0 for x in (attempts,successes,failures,consecutive)):
            raise ValueError("invalid counters")
        if successes+failures>attempts or consecutive>failures:
            raise ValueError("inconsistent counters")
        state=r["state"]
        label=state if state in {"STOPPED","AUTH_FAILED"} else "HEARTBEAT_STALE" if age>120 else state
        output={**base,"status":label,"reported_state":state,"heartbeat_age_seconds":round(age,2),
                "attempts":attempts,"successes":successes,"failures":failures,
                "current_ready":None,"process_liveness_verified":False}
        last=r.get("last_success")
        if last is not None:
            if last["mode"]!="LIVE_ORIGIN_SNAPSHOT":
                raise ValueError("invalid snapshot scope")
            capture=timestamp(last["capture_cutoff_utc"])
            if not capture<=heartbeat<=now:
                raise ValueError("invalid capture")
            records,groups,ready=[last[k] for k in ("records","trip_groups","ready_at_capture")]
            if any(type(v) is not int for v in (records,groups,ready)) or not 0<=ready<=groups<=records<=10000:
                raise ValueError("invalid snapshot counts")
            output.update(capture_cutoff_utc=capture.isoformat(),snapshot_age_seconds=round((now-capture).total_seconds(),2),
                          records=records,ready_at_capture=ready,snapshot_status="STALE_SNAPSHOT" if (now-capture).total_seconds()>120 else "RECENT_SNAPSHOT")
        return output
    except (OSError,ValueError,TypeError,KeyError,OverflowError):
        return {**base,"status":"UNAVAILABLE"}
