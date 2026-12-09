"""New disjoint historical experiment: fault-aware augmentation and calibration."""
import argparse
import json
from datetime import date
from pathlib import Path
from statistics import median
from .history import download
from .artifact_contract import describe
from .ingestion import read_archive
from .movement import build_examples
from .multiday import purge_days,evaluate
from .robustness import SCENARIOS, conformal_radius,intervals,interval_metrics

DAYS=("2026-10-15","2026-10-16","2026-10-17","2026-10-18")
MODERATE=("clean","delay_30s","drop_20pct","combined")

def cohorts(raw):
    return {name:build_examples(raw,delay_seconds=delay,drop_percent=drop)
            for name,(delay,drop) in SCENARIOS.items()}

def experiment(raw_days,model_output,*,adaptive=False,width_efficient=False):
    if adaptive and width_efficient:
        raise ValueError('choose one calibration strategy')
    import numpy as np
    from lightgbm import LGBMRegressor
    splits=[cohorts(raw) for raw in raw_days]
    clean=purge_days([s["clean"] for s in splits])
    # Each role has a different UTC partition. Purge augmented labels across role boundaries too.
    for i in range(3):
        boundary=min(r.asof for name in MODERATE for r in splits[i+1][name])
        for name in MODERATE:
            splits[i][name]=[r for r in splits[i][name] if r.asof<boundary and r.label_available<boundary]
            if len(splits[i][name])<100:
                raise ValueError("insufficient augmented rows")
    train=[r for name in MODERATE for r in splits[0][name]]
    calibration={name:splits[2][name] for name in MODERATE}
    X=lambda rows:np.asarray([r.features for r in rows])
    Y=lambda rows:[r.target for r in rows]
    params=dict(n_estimators=100,num_leaves=15,random_state=42,n_jobs=2,verbosity=-1,deterministic=True,force_col_wise=True)
    point=LGBMRegressor(**params)
    low=LGBMRegressor(**params,objective="quantile",alpha=.05)
    high=LGBMRegressor(**params,objective="quantile",alpha=.95)
    for model in (point,low,high):
        model.fit(X(train),Y(train))
    def predict(m,rows):
        return [max(0,float(x)) for x in m.predict(X(rows))]
    # Fixed worst-scenario calibration radius, not selected on test.
    radii={}
    calibration_scores={}
    signed_rows={}
    for name,rows in calibration.items():
        lo,hi=predict(low,rows),predict(high,rows)
        scores=[max(0,min(a,b)-y,y-max(a,b)) for y,a,b in zip(Y(rows),lo,hi)]
        radii[name]=conformal_radius(scores,alpha=.1)
        calibration_scores[name]=list(zip([r.features for r in rows],scores))
        signed_rows[name]=list(zip([r.features for r in rows],Y(rows),lo,hi))
    radius=max(radii.values())
    if adaptive:
        from .adaptive_calibration import fit_radii,bounds
        age_radii,fallback=fit_radii(calibration_scores)
    if width_efficient:
        from .width_calibration import fit as fit_width,bounds as width_bounds
        width_radii,width_fallback=fit_width(signed_rows)
    def score(rows):
        if not rows:
            return {"eligible_examples":0,"status":"NO_ELIGIBLE_PREDICTIONS"}
        lp,hp=predict(low,rows),predict(high,rows)
        fixed=interval_metrics(Y(rows),intervals(lp,hp,radius))
        chosen=interval_metrics(Y(rows),[bounds(r.features,a,b,age_radii,fallback) for r,a,b in zip(rows,lp,hp)]) if adaptive else fixed
        if width_efficient:
            chosen=interval_metrics(Y(rows),[width_bounds(r.features,a,b,width_radii,width_fallback) for r,a,b in zip(rows,lp,hp)])
        return {"eligible_examples":len(rows),"status":"EVALUATED","point":evaluate(Y(rows),predict(point,rows)),
                "median":evaluate(Y(rows),[median(Y(clean[0]))]*len(rows)),
                "fixed_radius_comparison":fixed,"quantile_conformal":chosen}
    results={}
    for name,rows in splits[3].items():
        results[name]=score(rows)
        results[name]["relative_eligible_count"]=len(rows)/len(splits[3]["clean"])
    target=Path(model_output)
    target.parent.mkdir(parents=True,exist_ok=True)
    # LightGBM native text, not pickle; candidate only, no production serving.
    from lightgbm import Booster
    native=point.booster_.model_to_string().encode("utf-8")
    manifest=describe(native)
    restored=Booster(model_str=native.decode("utf-8"))
    probe=X(splits[3]["clean"][:100])
    if not np.allclose(point.predict(probe),restored.predict(probe),rtol=1e-12,atol=1e-9):
        raise ValueError("native model round-trip prediction mismatch")
    with target.open("xb") as f:
        f.write(native)
    return {"mode":"REPLAY","task":"retrospective GPS displacement, NOT stop ETA",
            "candidate_artifact":manifest,"native_roundtrip_verified":True,"training_augmented_examples":len(train),"clean_split_sizes":list(map(len,clean)),
            "calibration_radii_m":radii,"worst_calibration_radius_m":radius,
            "adaptive_calibration": {"age_radii":age_radii,"fallback":fallback,"alpha":.08} if adaptive else None,
            "width_calibration":{"age_radii":width_radii,"fallback":width_fallback,"alpha":.1} if width_efficient else None,
            "validation":{name:score(splits[1][name]) for name in MODERATE},
            "scenarios":results,"limitations":["single route; first-N archive sampling",
             "fault cohorts differ; not paired causal effects","no temporal coverage guarantee",
             "native point model only; interval model artifacts not exported","not stop ETA"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",default="data/fault-aware")
    p.add_argument("--limit",type=int,default=10000)
    p.add_argument("--model-output",required=True)
    p.add_argument("--research-plan",help="explicit fresh-day retraining plan JSON")
    p.add_argument("--adaptive",action="store_true")
    a=p.parse_args()
    if not 0<a.limit<=100000:
        p.error("invalid limit")
    if a.adaptive and not a.research_plan:
        p.error("adaptive experiment requires a fresh research plan")
    raw=[]; manifests=[]
    days=DAYS
    if a.research_plan:
        from .retrain import plan
        proposal=json.loads(Path(a.research_plan).read_text(encoding='utf-8'))
        roles=proposal['roles']
        checked=plan([roles[k] for k in ('train','validation','calibration','test')],reason=proposal['reason'])
        if proposal!=checked:
            raise ValueError('invalid research plan')
        days=tuple(checked['roles'].values())
    for day in days:
        path,m=download(date.fromisoformat(day),a.directory)
        clock={}
        raw.append(list(read_archive(path,"M15",a.limit,clock_audit=clock if a.adaptive else None)))
        manifests.append({k:m[k] for k in ("partition_date_utc","sha256","bytes","parquet_rows","license","source_url")})
        if a.adaptive:
            manifests[-1]["clock_quality"]=clock
    report=experiment(raw,a.model_output,adaptive=a.adaptive)
    report["archives"]=manifests
    if a.research_plan:
        report["research_plan"]=checked
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
