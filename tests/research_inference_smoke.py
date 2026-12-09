"""Native LightGBM fixture model: verifies local inspection and fail-closed controls."""
import json
import tempfile
from pathlib import Path
from datetime import datetime,timezone,timedelta
import numpy as np
from lightgbm import LGBMRegressor
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.artifact_contract import describe
from transitflow.features import movement_features
from transitflow.research_inference import inspect_candidate

def main():
    t=datetime(2026,10,6,12,tzinfo=timezone.utc)
    def obs(sec,lat):
        stamp=t+timedelta(seconds=sec)
        return Observation(VehicleEvent("fixture","v","M15",stamp,lat,-73.5,"t"),stamp+timedelta(seconds=5))
    a,b=obs(0,40.5),obs(30,40.501)
    features=movement_features(a,b,b.available_at)
    rng=np.random.default_rng(42)
    X=np.tile(features,(100,1))+rng.normal(0,.01,(100,6))
    y=np.arange(100,dtype=float)+100
    model=LGBMRegressor(n_estimators=5,num_leaves=7,n_jobs=2,verbosity=-1).fit(X,y)
    raw=model.booster_.model_to_string().encode()
    with tempfile.TemporaryDirectory() as d:
        mp,rp=Path(d)/"candidate.txt",Path(d)/"report.json"
        mp.write_bytes(raw)
        report={"mode":"REPLAY","task":"retrospective GPS displacement, NOT stop ETA",
                "candidate_artifact":describe(raw),"native_roundtrip_verified":True,
                "fixture_only":True}
        rp.write_text(json.dumps(report))
        payload={"mode":"SYNTHETIC","asof":b.available_at.isoformat(),
                 "previous":a.record("SYNTHETIC"),"current":b.record("SYNTHETIC")}
        def rejected(p,allow=False):
            try:
                inspect_candidate(mp,rp,p,allow_blocked=allow)
            except ValueError:
                return
            raise AssertionError("expected rejection")
        rejected(payload)
        actual=inspect_candidate(mp,rp,payload,allow_blocked=True)
        expected=max(0,float(model.predict([list(features)])[0]))
        assert abs(actual["prediction_m"]-expected)<1e-9
        assert actual["candidate_decision"]=="BLOCKED" and not actual["live_serving"]
        rejected({**payload,"mode":"LIVE"},True)
        rejected({**payload,"asof":(t+timedelta(seconds=200)).isoformat()},True)
        mp.write_bytes(raw+b"changed")
        rejected(payload,True)
    print("Research-only LightGBM fixture inspection passed: parity, blocked opt-in, live/stale/tamper rejection")
if __name__=="__main__":
    main()
