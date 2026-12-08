"""Offline inspection of a trusted local research candidate; never a serving endpoint."""
import argparse
import json
import math
from pathlib import Path
from .artifact_contract import verify,MAX_MODEL_BYTES
from .features import movement_features
from .feature_store import unpack
from .events import timestamp
from .promotion import decide

def read_bounded(path,limit):
    with Path(path).open("rb") as handle:
        content=handle.read(limit+1)
    if len(content)>limit:
        raise ValueError("artifact exceeds byte budget")
    return content

def inspect_candidate(model_path,report_path,payload,*,allow_blocked=False):
    """Local trusted-artifact inspection; no live or production access."""
    if payload.get("mode") not in {"REPLAY","SYNTHETIC"}:
        raise ValueError("offline research mode required")
    raw=read_bounded(model_path,MAX_MODEL_BYTES)
    report=json.loads(read_bounded(report_path,4*1024*1024))
    manifest=verify(raw,report)
    if report.get("native_roundtrip_verified") is not True:
        raise ValueError("missing model round-trip evidence")
    decision=decide(report)
    if decision["decision"]!="RESEARCH_ELIGIBLE" and not allow_blocked:
        raise ValueError("blocked research candidate; explicit inspection opt-in required")
    previous,current=unpack(payload["previous"]),unpack(payload["current"])
    asof=timestamp(payload["asof"])
    features=movement_features(previous,current,asof)
    from lightgbm import Booster
    model=Booster(model_str=raw.decode("utf-8"))
    if model.num_feature()!=len(features):
        raise ValueError("model feature count mismatch")
    value=float(model.predict([list(features)])[0])
    if not math.isfinite(value):
        raise ValueError("nonfinite prediction")
    return {"mode":payload["mode"],"scope":"OFFLINE_RESEARCH_ONLY",
            "candidate_decision":decision["decision"],"model_sha256":manifest["sha256"],
            "feature_version":manifest["feature_version"],"prediction_m":max(0,value),
            "target_horizon_seconds":[60,90],"asof":asof.isoformat(),
            "uncertainty":None,"production_promotion":False,"live_serving":False,
            "stop_eta_supported":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",required=True)
    p.add_argument("--report",required=True)
    p.add_argument("--input",required=True)
    p.add_argument("--allow-blocked-research",action="store_true")
    a=p.parse_args()
    payload=json.loads(read_bounded(a.input,64*1024))
    print(json.dumps(inspect_candidate(a.model,a.report,payload,
          allow_blocked=a.allow_blocked_research),indent=2,allow_nan=False))

if __name__=="__main__":
    main()
