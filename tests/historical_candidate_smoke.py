"""Reproduce an existing historical candidate and inspect a real archived GPS pair.
Not a new accuracy test or promotion attempt.
"""
import json
from pathlib import Path
from collections import defaultdict
from transitflow.ingestion import read_archive
from transitflow.feature_store import group_key
from transitflow.features import movement_features
from transitflow.research_inference import inspect_candidate
from transitflow.research_registry import Registry
from transitflow.promotion import decide

def main():
    model=Path("data/candidate.txt")
    report=Path("fault-aware-report.json")
    evidence=json.loads(report.read_text())
    decision=decide(evidence)
    assert decision["decision"]=="BLOCKED", "expected previously documented blocked candidate"
    by_group=defaultdict(list)
    for row in read_archive("data/fault-aware/2026-10-18.parquet","M15",1000):
        if row.event.trip_id:
            by_group[group_key(row.event)].append(row)
    payload=None
    for key,rows in sorted(by_group.items()):
        rows.sort(key=lambda x:(x.available_at,x.event.observed_at,x.event.event_id))
        for a,b in zip(rows,rows[1:]):
            try:
                movement_features(a,b,b.available_at)
            except ValueError:
                continue
            payload={"mode":"REPLAY","asof":b.available_at.isoformat(),"previous":a.record("REPLAY"),"current":b.record("REPLAY")}
            break
        if payload:break
    if payload is None:
        raise ValueError("no valid archived observation pair")
    try:
        inspect_candidate(model,report,payload)
    except ValueError as exc:
        assert "blocked research candidate" in str(exc)
    else:
        raise AssertionError("blocked candidate was accepted without opt-in")
    result=inspect_candidate(model,report,payload,allow_blocked=True)
    assert result["candidate_decision"]=="BLOCKED"
    assert not result["live_serving"] and not result["production_promotion"]
    reg=Registry("data/research-registry.sqlite")
    ident=reg.register(model.read_bytes(),report.read_bytes())
    reopened=Registry("data/research-registry.sqlite")
    assert reopened.history()[-1][3]==ident
    assert reopened.current()["research_candidate"] is None
    try:
        reopened.change(ident,expected=None,reason="verify blocked selection")
    except ValueError as exc:
        assert "blocked" in str(exc)
    else:
        raise AssertionError("blocked selection accepted")
    aggregate={"mode":"REPLAY","historical_artifact_inspection":True,
               "prediction_finite_nonnegative":result["prediction_m"]>=0,
               "artifact_sha256":result["model_sha256"],"registered_candidate":ident,
               "default_blocked_rejection":True,"durable_registry_reopen":True,
               "blocked_selection_rejected":True,"production_promotion":False,
               "new_accuracy_evaluation":False}
    Path("historical-inference-evidence.json").write_text(json.dumps(aggregate,indent=2))
    print(json.dumps(aggregate,indent=2))
if __name__=="__main__":
    main()
