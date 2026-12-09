"""Local opt-in GPS collector with Redis cache and atomic aggregate heartbeat.

Direct API -> Redis status path, not a continuous Kafka/Delta consumer.
"""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import signal
import tempfile
from threading import Event
from uuid import uuid4
from .mta import fetch_positions,FeedError
from .live_features import materialize

def utcnow():
    return datetime.now(timezone.utc)

def atomic_report(path,report):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=".collector-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(report,f,allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def run(client,output,*,route="M15",cycles=2,interval=60,stop=None,
        fetch=fetch_positions,materializer=materialize,clock=utcnow,wait=None):
    if cycles is not None and (type(cycles) is not int or not 1<=cycles<=100):
        raise ValueError("bounded cycle count must be 1–100")
    if type(interval) is not int or not 60<=interval<=300:
        raise ValueError("poll interval must be 60–300 seconds")
    if not isinstance(route,str) or not 1<=len(route)<=100:
        raise ValueError("invalid route")
    stop=stop if stop is not None else Event()
    wait=wait if wait is not None else stop.wait
    run_id=uuid4().hex
    attempts=successes=failures=consecutive=0
    last_success=None
    last_outcome="NOT_STARTED"
    def emit(state):
        report={"mode":"LOCAL_COLLECTOR","state":state,"route":route,
                "heartbeat_utc":clock().isoformat(),"attempts":attempts,
                "successes":successes,"failures":failures,"consecutive_failures":consecutive,
                "last_outcome":last_outcome,"last_success":last_success,
                "production_model_loaded":False,"stop_eta_supported":False}
        atomic_report(output,report)
        return report
    emit("STARTING")
    while not stop.is_set() and (cycles is None or attempts<cycles):
        attempts+=1
        emit("POLLING")
        fatal=False
        try:
            observations=fetch(route)
            now=clock()
            if not 0<len(observations)<=10000:
                raise ValueError("empty or oversized snapshot")
            if any(o.event.route_id!=route for o in observations):
                raise ValueError("unexpected route")
            records=[o.record("LIVE",now) for o in observations]
            if not any(r["freshness"]=="FRESH" for r in records):
                raise ValueError("no fresh observations")
            last_success=materializer(client,run_id,records,now)
            successes+=1
            consecutive=0
            last_outcome="SUCCESS"
            emit("HEALTHY")
        except Exception as exc:
            failures+=1
            consecutive+=1
            last_outcome="FAILED"
            # Isolate partial cache updates after failure; subsequent cycle re-warms.
            run_id=uuid4().hex
            fatal=isinstance(exc,FeedError) and str(exc) in {
                "MTA HTTP status 401","MTA HTTP status 403","MTA_BUS_API_KEY is not configured"}
            emit("AUTH_FAILED" if fatal else "DEGRADED")
        if fatal:
            return emit("AUTH_FAILED")
        if stop.is_set() or (cycles is not None and attempts>=cycles):
            break
        delay=min(600,interval*(2**min(consecutive,4)))
        if wait(delay):
            break
    return emit("STOPPED")

def main():
    import redis
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--route",default="M15")
    p.add_argument("--interval",type=int,default=60)
    p.add_argument("--output",required=True)
    g=p.add_mutually_exclusive_group()
    g.add_argument("--cycles",type=int,default=2)
    g.add_argument("--continuous",action="store_true")
    a=p.parse_args()
    stop=Event()
    for sig in (signal.SIGINT,signal.SIGTERM):
        signal.signal(sig,lambda *_:stop.set())
    host=os.environ.get("TRANSITFLOW_REDIS_HOST","127.0.0.1")
    if host not in {"127.0.0.1","localhost","redis"}:
        p.error("Redis host must be loopback or the isolated compose service")
    client=redis.Redis(host=host,port=6379,socket_timeout=3,socket_connect_timeout=3)
    try:
        report=run(client,a.output,route=a.route,cycles=None if a.continuous else a.cycles,
                   interval=a.interval,stop=stop)
        print(json.dumps({k:report[k] for k in ("state","attempts","successes","failures","last_outcome")}))
        # A continuous collector deliberately stops on invalid credentials or shutdown.
        # Do not turn a terminal auth failure into a container restart loop.
        if a.continuous and (report["state"]=="AUTH_FAILED" or stop.is_set()):
            return 0
        return 0 if report["successes"] and report["last_outcome"]=="SUCCESS" else 1
    finally:
        client.close()
if __name__=="__main__":
    raise SystemExit(main())
