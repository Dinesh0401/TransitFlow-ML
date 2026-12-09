"""Offline delayed-label monitoring. No automatic model promotion or retraining."""
from dataclasses import dataclass
from datetime import datetime
import math

def aware(t):
    if not isinstance(t,datetime) or t.utcoffset() is None:
        raise ValueError("timezone-aware datetime required")

def finite(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0

@dataclass(frozen=True)
class Prediction:
    prediction_id:str
    model_version:str
    asof:datetime
    prediction_m:float
    lower_m:float
    upper_m:float
    def __post_init__(self):
        aware(self.asof)
        if not self.prediction_id or not self.model_version:
            raise ValueError("identity required")
        if not all(finite(v) for v in (self.prediction_m,self.lower_m,self.upper_m)) or self.lower_m>self.upper_m:
            raise ValueError("invalid prediction")

@dataclass(frozen=True)
class Outcome:
    prediction_id:str
    observed_at:datetime
    available_at:datetime
    actual_m:float
    def __post_init__(self):
        aware(self.observed_at); aware(self.available_at)
        if not self.prediction_id or self.available_at<self.observed_at or not finite(self.actual_m):
            raise ValueError("invalid outcome")

def summarize(predictions,outcomes,*,asof,model_version,min_labels=100,max_mae_m=180,min_coverage=.9):
    aware(asof)
    if not model_version or type(min_labels) is not int or min_labels<1 or not finite(max_mae_m) or not 0<=min_coverage<=1:
        raise ValueError("invalid monitoring policy")
    selected={}
    for p in predictions:
        if p.asof>asof or p.model_version!=model_version:
            continue
        if p.prediction_id in selected and selected[p.prediction_id]!=p:
            raise ValueError("conflicting prediction")
        selected[p.prediction_id]=p
    labels={}
    for o in outcomes:
        if o.available_at>asof or o.prediction_id not in selected:
            continue
        p=selected[o.prediction_id]
        horizon=(o.observed_at-p.asof).total_seconds()
        if not 60<=horizon<=90:
            raise ValueError("outcome outside declared target horizon")
        old=labels.get(o.prediction_id)
        if old is not None and (old.actual_m,old.observed_at)!=(o.actual_m,o.observed_at):
            raise ValueError("conflicting available outcome")
        if old is None or o.available_at<old.available_at:
            labels[o.prediction_id]=o
    matched=[(selected[key],value) for key,value in labels.items()]
    n=len(matched)
    mae=sum(abs(p.prediction_m-o.actual_m) for p,o in matched)/n if n else None
    coverage=sum(p.lower_m<=o.actual_m<=p.upper_m for p,o in matched)/n if n else None
    status="INSUFFICIENT_LABELS" if n<min_labels else "DEGRADATION_SIGNAL" if mae>max_mae_m or coverage<min_coverage else "WITHIN_THRESHOLDS"
    return {"asof":asof.isoformat(),"model_version":model_version,"predictions":len(selected),
            "matched_labels":n,"unmatched_predictions":len(selected)-n,
            "mae_m":mae,"empirical_coverage":coverage,"status":status,
            "review_requested":status=="DEGRADATION_SIGNAL","retrain_triggered":False,"promotion":False}
