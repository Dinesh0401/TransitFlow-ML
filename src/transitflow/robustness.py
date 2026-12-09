"""Fresh-day movement uncertainty and feature-stream stress experiments."""
import argparse
import json
import math
from datetime import date
from pathlib import Path
from statistics import median
from .history import download
from .ingestion import read_archive
from .movement import build_examples
from .multiday import purge_days, evaluate
from .uncertainty import calibrate, assess

DAYS=("2026-10-11","2026-10-12","2026-10-13","2026-10-14")
SCENARIOS={"clean":(0,0),"delay_30s":(30,0),"drop_20pct":(0,20),"combined":(30,20),"delay_180s":(180,0)}

def conformal_radius(scores,alpha=.1):
    if not scores or not 0<alpha<1 or any(not math.isfinite(s) or s<0 for s in scores):
        raise ValueError("invalid calibration scores")
    rank=math.ceil((len(scores)+1)*(1-alpha))
    if rank>len(scores):
        raise ValueError("insufficient calibration rows")
    return sorted(scores)[rank-1]

def intervals(lower,upper,radius):
    if len(lower)!=len(upper) or not math.isfinite(radius) or radius<0:
        raise ValueError("invalid interval arguments")
    return [(max(0,min(a,b)-radius),max(0,max(a,b)+radius)) for a,b in zip(lower,upper)]

def interval_metrics(actual,bounds):
    if not actual or len(actual)!=len(bounds):
        raise ValueError("nonempty aligned targets required")
    return {"empirical_coverage":sum(lo<=y<=hi for y,(lo,hi) in zip(actual,bounds))/len(actual),
            "mean_width_m":sum(hi-lo for lo,hi in bounds)/len(actual),"test_rows":len(actual),
            "nominal_coverage":.9}

def experiment(groups, test_observations):
    import numpy as np
    from lightgbm import LGBMRegressor
    train,val,cal,test=purge_days(groups)
    X=lambda rows: np.asarray([x.features for x in rows])
    Y=lambda rows: [x.target for x in rows]
    base=dict(n_estimators=100,num_leaves=15,random_state=42,n_jobs=2,verbosity=-1,
              deterministic=True,force_col_wise=True)
    point=LGBMRegressor(**base)
    low=LGBMRegressor(**base,objective="quantile",alpha=.05)
    high=LGBMRegressor(**base,objective="quantile",alpha=.95)
    for model in (point,low,high):
        model.fit(X(train),Y(train))
    def pred(model,rows):
        return [max(0,float(p)) for p in model.predict(X(rows))]
    lp,hp=pred(low,cal),pred(high,cal)
    scores=[max(0,min(a,b)-y,y-max(a,b)) for y,a,b in zip(Y(cal),lp,hp)]
    radius=conformal_radius(scores)
    residual_radius=calibrate(Y(cal),pred(point,cal))
    def evaluate_rows(rows):
        if not rows:
            return {"eligible_examples":0,"status":"NO_ELIGIBLE_PREDICTIONS"}
        y=Y(rows); p=pred(point,rows)
        return {"eligible_examples":len(rows),"status":"EVALUATED",
                "point":evaluate(y,p),"median":evaluate(y,[median(Y(train))]*len(rows)),
                "fixed_residual":assess(y,p,residual_radius),
                "quantile_conformal":interval_metrics(y,intervals(pred(low,rows),pred(high,rows),radius))}
    results={}
    for name,(delay,drop) in SCENARIOS.items():
        rows=test if name=="clean" else build_examples(test_observations,delay_seconds=delay,drop_percent=drop)
        report=evaluate_rows(rows)
        report["relative_eligible_count"]=len(rows)/len(test)
        results[name]=report
    return {"mode":"REPLAY","task":"retrospective GPS displacement, NOT stop ETA",
            "split_sizes":dict(zip(("train","validation","calibration","test"),map(len,(train,val,cal,test)))),
            "validation":evaluate_rows(val),"scenarios":results,"cqr_radius_m":radius,
            "fixed_radius_m":residual_radius,
            "limitations":["scenario cohorts and prediction times differ; not paired causal effects",
              "relative eligible count is not online availability","archive labels unchanged by stress",
              "temporal dependence prevents distribution-free coverage guarantee","one route; no stop labels"]}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",default="data/robustness")
    p.add_argument("--limit",type=int,default=10000)
    args=p.parse_args(argv)
    if not 0<args.limit<=100000:
        p.error("invalid limit")
    groups=[]; manifests=[]; rows=[]
    for stamp in DAYS:
        path,m=download(date.fromisoformat(stamp),Path(args.directory))
        rows=list(read_archive(path,"M15",args.limit))
        groups.append(build_examples(rows))
        manifests.append({k:m[k] for k in ("partition_date_utc","sha256","bytes","parquet_rows","license","source_url")})
    report=experiment(groups,rows)
    report["archives"]=manifests
    report["input_limit_per_day"]=args.limit
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
