"""Fail-closed research candidate gate; never authorizes live deployment."""
import math
from dataclasses import dataclass, asdict
from typing import Mapping

POLICY_VERSION="movement-pilot-gate-v1"

@dataclass(frozen=True)
class Policy:
    min_test_rows:int=1000
    min_relative_mae_improvement:float=.10
    min_coverage:float=.90
    max_interval_width_m:float=600
    min_fault_relative_eligible:float=.70
    max_fault_mae_ratio:float=1.5

def number(obj,key):
    v=obj.get(key)
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0:
        raise ValueError("invalid metric: "+key)
    return v

def decide(report:Mapping,policy=Policy()):
    """Evaluate fixed pilot criteria. Unknown/incomplete reports always block."""
    failures=[]
    checks={}
    def check(name,ok):
        checks[name]=bool(ok)
        if not ok:
            failures.append(name)
    try:
        check("replay_movement_task",report["mode"]=="REPLAY" and
              report["task"]=="retrospective GPS displacement, NOT stop ETA")
        clean=report["scenarios"]["clean"]
        n=number(clean,"eligible_examples")
        mae=number(clean["point"],"mae_m")
        baseline=number(clean["median"],"mae_m")
        interval=clean["quantile_conformal"]
        coverage=number(interval,"empirical_coverage")
        width=number(interval,"mean_width_m")
        check("minimum_test_rows",n>=policy.min_test_rows and number(interval,"test_rows")==n)
        check("baseline_improvement",baseline>0 and mae<=baseline*(1-policy.min_relative_mae_improvement))
        check("clean_coverage",policy.min_coverage<=coverage<=1)
        check("clean_interval_width",width<=policy.max_interval_width_m)
        for name in ("delay_30s","drop_20pct","combined"):
            fault=report["scenarios"][name]
            count=number(fault,"eligible_examples")
            ratio=number(fault,"relative_eligible_count")
            check(name+"_eligible_count",n>0 and math.isclose(ratio,count/n,rel_tol=1e-9) and
                  ratio>=policy.min_fault_relative_eligible)
            check(name+"_mae",mae>0 and number(fault["point"],"mae_m")<=mae*policy.max_fault_mae_ratio)
            fc=number(fault["quantile_conformal"],"empirical_coverage")
            check(name+"_coverage",policy.min_coverage<=fc<=1 and
                  number(fault["quantile_conformal"],"test_rows")==count)
            check(name+"_interval_width",number(fault["quantile_conformal"],"mean_width_m")<=policy.max_interval_width_m)
        stale=report["scenarios"]["delay_180s"]
        check("stale_rejected",number(stale,"eligible_examples")==0 and stale["status"]=="NO_ELIGIBLE_PREDICTIONS")
    except (KeyError,TypeError,ValueError,AttributeError,ZeroDivisionError):
        failures.append("missing_or_invalid_evidence")
    return {"policy_version":POLICY_VERSION,"policy":asdict(policy),"checks":checks,
            "failed_checks":failures,"research_candidate_eligible":not failures,
            "decision":"RESEARCH_ELIGIBLE" if not failures else "BLOCKED",
            "production_promotion":False,"live_serving":False,
            "production_blockers":["no verified stop ETA labels","no continuously validated live model service",
                                   "no independent review","no production deployment validation"] }
