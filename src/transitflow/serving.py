"""Explicitly non-live movement replay endpoint; no untrusted model loading."""
from datetime import datetime
import os
from .live_status import status as snapshot_status
from .collector_status import status as collector_status
from .proximity_status import status as proximity_status
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .local_security import MovementBodyLimit,page_policy
from .dashboard import PAGE
from .arrival_evidence import evidence
from pydantic import BaseModel, ConfigDict, Field
from .events import VehicleEvent
from .ingestion import Observation
from .features import movement_features, FEATURE_VERSION

class Position(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    source: str=Field(min_length=1,max_length=100)
    vehicle_id: str=Field(min_length=1,max_length=100)
    route_id: str=Field(min_length=1,max_length=100)
    trip_id: str=Field(min_length=1,max_length=200)
    observed_at: datetime
    available_at: datetime
    latitude: float=Field(ge=-90,le=90)
    longitude: float=Field(ge=-180,le=180)
    def observation(self):
        event=VehicleEvent(self.source,self.vehicle_id,self.route_id,self.observed_at,
                           self.latitude,self.longitude,self.trip_id)
        return Observation(event,self.available_at)

class Request(BaseModel):
    model_config=ConfigDict(extra="forbid")
    mode: Literal["REPLAY","SYNTHETIC"]
    asof: datetime
    previous: Position
    current: Position

def create_app():
    app=FastAPI(title="TransitFlow movement replay",version="0.1.0")
    app.add_middleware(MovementBodyLimit)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","[::1]","testserver"])
    @app.exception_handler(RequestValidationError)
    async def validation_error(request,exc):
        return JSONResponse({"detail":"invalid request contract"},status_code=422,headers={"Cache-Control":"no-store"})
    @app.get("/",response_class=HTMLResponse,include_in_schema=False)
    def dashboard():
        return HTMLResponse(PAGE,headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
            "Referrer-Policy":"no-referrer","X-Frame-Options":"DENY",
            "Content-Security-Policy":page_policy(PAGE),"Permissions-Policy":"camera=(), microphone=(), geolocation=()"})
    @app.get("/health")
    def health():
        return {"status":"ok","mode":"REPLAY_ONLY","model":"constant_speed_baseline",
                "trained_model_loaded":False,"stop_eta_supported":False}
    @app.get("/v1/live-status")
    def live_status():
        return JSONResponse(snapshot_status(os.environ.get("TRANSITFLOW_LIVE_REPORT")),headers={"Cache-Control":"no-store"})
    @app.get("/v1/collector-status")
    def collector_state():
        return JSONResponse(collector_status(os.environ.get("TRANSITFLOW_COLLECTOR_REPORT")),headers={"Cache-Control":"no-store"})
    @app.get("/v1/proximity-status")
    def proximity_state():
        return JSONResponse(proximity_status(os.environ.get("TRANSITFLOW_SIRI_REPORT")),headers={"Cache-Control":"no-store"})
    @app.get("/v1/arrival-evidence")
    def arrival_evidence():
        return JSONResponse(evidence(),headers={"Cache-Control":"no-store"})
    @app.post("/v1/movement")
    def predict(request:Request):
        try:
            values=movement_features(request.previous.observation(),request.current.observation(),request.asof)
        except (ValueError,TypeError):
            raise HTTPException(status_code=422,detail="invalid, stale or unavailable observation pair") from None
        return {"mode":request.mode,"task":"displacement","target_horizon_seconds":[60,90],
                "prediction_m":values[2]*(75+values[3]),"feature_version":FEATURE_VERSION,
                "model_version":"constant-speed-v1","trained_model":False,
                "uncertainty":None,"asof":request.asof.isoformat(),"stop_eta_supported":False}
    return app

app=create_app()
