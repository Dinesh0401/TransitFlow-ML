"""Separate low-resource research host; never exposes raw live records or ETA."""
import hashlib
import hmac
import json
import os
import sqlite3
import threading
from contextlib import closing, asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .mta import fetch_positions, FeedError
from .live_probe import summarize
from .arrival_evidence import evidence

MAX_ROWS=1440
INTERVAL=60
HOST="transitflowml.coalbyte.fun"
PAGE="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>TransitFlow ML | Research Edition</title><h1>TransitFlow ML</h1><p>Research Edition · Lightweight cloud profile</p><p>Historical GPS displacement research, not a production ETA service.</p><h2>Research evidence</h2><p>Historical stop-zone entry candidates on October 6–9: 765, 0, 0, 14. These are not verified arrivals.</p><p>Live monitoring is private and optional. No trained live model is loaded.</p><p><a href="/health">Service health</a> · <a href="/v1/arrival-evidence">Historical aggregate evidence</a> · <a href="https://github.com/Dinesh0401/TransitFlow-ML/releases/tag/v1.0.0">Research release</a></p></html>"""

def utcnow():
    return datetime.now(timezone.utc)

def connect(path):
    conn=sqlite3.connect(path,timeout=3)
    conn.execute("PRAGMA busy_timeout=3000")
    return conn

def setup(path):
    path=Path(path)
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with closing(connect(path)) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS polls (id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, outcome TEXT NOT NULL, observations INTEGER NOT NULL, fresh INTEGER NOT NULL)")
    os.chmod(path,0o600)

def record(path,stamp,outcome,observations=0,fresh=0):
    if outcome not in {"FRESH","NO_FRESH","ERROR","AUTH_FAILED"} or not 0<=fresh<=observations<=10000:
        raise ValueError("invalid aggregate")
    with closing(connect(path)) as conn, conn:
        conn.execute("INSERT INTO polls(stamp,outcome,observations,fresh) VALUES (?,?,?,?)",(stamp.isoformat(),outcome,observations,fresh))
        conn.execute("DELETE FROM polls WHERE id NOT IN (SELECT id FROM polls ORDER BY id DESC LIMIT ?)",(MAX_ROWS,))

def current(path,now):
    with closing(connect(path)) as conn:
        row=conn.execute("SELECT stamp,outcome,observations,fresh FROM polls ORDER BY id DESC LIMIT 1").fetchone()
    if not row:
        return {"status":"NO_POLLS"}
    stamp,outcome,total,fresh=row
    age=(now-datetime.fromisoformat(stamp)).total_seconds()
    return {"status":outcome if 0<=age<=180 else "STALE","checked_at_utc":stamp,"observations":total,"fresh_observations":fresh,
            "production_model_loaded":False,"stop_eta_supported":False}

def poll(path,fetch=fetch_positions,clock=utcnow):
    try:
        items=fetch("M15")
        if len(items)>10000 or any(o.event.route_id!="M15" for o in items):
            raise ValueError("invalid feed cohort")
        now=clock()
        s=summarize(items,now)
        record(path,now,"FRESH" if s["fresh_observations"] else "NO_FRESH",len(items),s["fresh_observations"])
        return bool(s["fresh_observations"]),False
    except Exception as exc:
        fatal=isinstance(exc,FeedError) and str(exc) in {"MTA HTTP status 401","MTA HTTP status 403","MTA_BUS_API_KEY is not configured"}
        record(path,clock(),"AUTH_FAILED" if fatal else "ERROR")
        return False,fatal

def loop(path,stop):
    failures=0
    while not stop.is_set():
        ok,fatal=poll(path)
        if fatal:return
        failures=0 if ok else min(failures+1,4)
        if stop.wait(min(600,INTERVAL*2**failures)):return

def create_app(path=None,enable=None,token=None):
    path=Path(path or os.environ.get("TRANSITFLOW_CLOUD_DB","data/cloud-lite.sqlite"))
    enable=(os.environ.get("TRANSITFLOW_LIVE_ENABLED")=="1") if enable is None else enable
    token=os.environ.get("TRANSITFLOW_MONITOR_TOKEN","") if token is None else token
    # No live collection without explicit opt-in, provider credential and strong private status token.
    if enable and (not os.environ.get("MTA_BUS_API_KEY","").strip() or len(token)<32):
        raise ValueError("live mode requires configured provider key and monitoring token")
    @asynccontextmanager
    async def lifespan(app):
        setup(path)
        stop=threading.Event()
        worker=None
        if enable:
            worker=threading.Thread(target=loop,args=(path,stop),daemon=True)
            worker.start()
        try:yield
        finally:
            stop.set()
            if worker:worker.join(timeout=25)
    app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=[HOST,"localhost","127.0.0.1","testserver"])
    @app.middleware("http")
    async def headers(request,call_next):
        response=await call_next(request)
        response.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"})
        return response
    @app.get("/",response_class=HTMLResponse)
    def home():return HTMLResponse(PAGE)
    @app.get("/health")
    def health():return {"status":"ok","mode":"CLOUD_RESEARCH_LITE","trained_model_loaded":False,"stop_eta_supported":False}
    @app.get("/v1/arrival-evidence")
    def historical():return evidence()
    @app.get("/v1/private/status")
    def private(request:Request):
        supplied=request.headers.get("authorization","")
        if not enable or not token or not hmac.compare_digest(hashlib.sha256(supplied.encode()).digest(),hashlib.sha256(("Bearer "+token).encode()).digest()):
            return JSONResponse({"detail":"not available"},status_code=404)
        return current(path,utcnow())
    return app

if __name__=="__main__":
    import uvicorn
    port=int(os.environ.get("PORT","27086"))
    if not 1024<=port<=65535:raise ValueError("invalid port")
    uvicorn.run(create_app(),host="0.0.0.0",port=port,workers=1,proxy_headers=False,access_log=False,limit_concurrency=32,timeout_keep_alive=5)
