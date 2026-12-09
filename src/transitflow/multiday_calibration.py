"""Predeclared multi-day robustness study; previously evaluated days are development only."""
import json
from datetime import date,timedelta
from pathlib import Path
from statistics import median
from .history import catalog,partition_url,download
from .ingestion import read_archive
from .fault_aware import cohorts,MODERATE
from .multiday import evaluate
from .width_calibration import fit,bounds
from .robustness import interval_metrics
from .promotion import decide

DEVELOPMENT=("2026-11-21","2026-11-22","2026-11-24","2026-11-26","2026-11-27","2026-11-28")
START,END=date(2026,12,2),date(2026,12,8)

def chronological(groups):
    if len(groups)!=10:
        raise ValueError("six development, two calibration and two test days required")
    for i in range(len(groups)-1):
        boundary=min(r.asof for name in MODERATE for r in groups[i+1][name])
        for name in MODERATE:
            if max(r.asof for r in groups[i][name])>=boundary:
                raise ValueError("day prediction windows overlap")
            groups[i][name]=[r for r in groups[i][name] if r.label_available<boundary]
            if len(groups[i][name])<1000:
                raise ValueError("insufficient examples after chronological purge")
    return groups

def experiment(groups):
    import numpy as np
    from lightgbm import LGBMRegressor
    groups=chronological(groups)
    train=[r for g in groups[:6] for name in MODERATE for r in g[name]]
    base=median(r.target for g in groups[:6] for r in g["clean"])
    X=lambda rs:np.asarray([r.features for r in rs])
    Y=lambda rs:[r.target for r in rs]
    params=dict(n_estimators=200,num_leaves=31,random_state=42,n_jobs=2,verbosity=-1,deterministic=True,force_col_wise=True)
    models=[LGBMRegressor(**params),LGBMRegressor(**params,objective="quantile",alpha=.05),LGBMRegressor(**params,objective="quantile",alpha=.95)]
    for m in models:m.fit(X(train),Y(train))
    def predict(m,rs):
        return [max(0,float(v)) for v in m.predict(X(rs))]
    calibration={}
    for i,g in enumerate(groups[6:8]):
        for name in MODERATE:
            rs=g[name]
            calibration[f"{i}:{name}"]=list(zip([r.features for r in rs],Y(rs),predict(models[1],rs),predict(models[2],rs)))
    radii,fallback=fit(calibration)
    def report(gs):
        result={}
        n=sum(len(g["clean"]) for g in gs)
        for name in (*MODERATE,"delay_180s"):
            rs=[r for g in gs for r in g[name]]
            if not rs:
                result[name]={"eligible_examples":0,"status":"NO_ELIGIBLE_PREDICTIONS","relative_eligible_count":0}
                continue
            p,lo,hi=[predict(m,rs) for m in models]
            y=Y(rs)
            result[name]={"eligible_examples":len(rs),"relative_eligible_count":len(rs)/n,
                          "point":evaluate(y,p),"median":evaluate(y,[base]*len(rs)),
                          "quantile_conformal":interval_metrics(y,[bounds(r.features,a,b,radii,fallback) for r,a,b in zip(rs,lo,hi)])}
        r={"mode":"REPLAY","task":"retrospective GPS displacement, NOT stop ETA","scenarios":result}
        return {**r,"decision":decide(r)}
    pooled=report(groups[8:])
    per_day=[report([g]) for g in groups[8:]]
    return {"mode":"REPLAY","development_examples":len(train),"calibration_radii":radii,"fallback":fallback,
            "pooled":pooled,"per_test_day":per_day,
            "all_days_pass":pooled["decision"]["research_candidate_eligible"] and all(r["decision"]["research_candidate_eligible"] for r in per_day),
            "production_promotion":False,"live_serving":False,
            "limitations":["single route; first-N sampling","availability-based retrospective eligibility","no temporal distribution-free guarantee","development days previously evaluated, fresh days reserved","no artifact exported"]}

def main():
    info=catalog()
    table=next(t for t in info["tables"] if t["name"]=="bus_vehicle_positions")
    listed=set(table["files"])
    selected=[];diagnostics=[];groups=[]
    def get(day,role):
        path,manifest=download(day,"data/multiday-calibration")
        quality={}
        rows=list(read_archive(path,"M15",10000,clock_audit=quality))
        g=cohorts(rows)
        counts={name:len(g[name]) for name in MODERATE}
        item={"date":day.isoformat(),"role":role,"raw_count":len(rows),"eligible":counts,"clock_quality":quality,"sha256":manifest["sha256"]}
        diagnostics.append(item)
        Path("multiday-preflight.json").write_text(json.dumps(diagnostics,indent=2))
        print(json.dumps(item),flush=True)
        return g if all(n>=1000 for n in counts.values()) else None
    # Select fresh roles before fitting, using only cohort availability, not errors.
    for i in range((END-START).days+1):
        day=START+timedelta(days=i)
        if partition_url(day) not in listed:continue
        g=get(day,"calibration" if len(selected)<2 else "test")
        if g is not None:
            selected.append((day,g))
        if len(selected)==4:break
    if len(selected)!=4:
        result={"status":"INSUFFICIENT_FRESH_DATA","selected_dates":[d.isoformat() for d,_ in selected],
                "required_fresh_days":4,"production_promotion":False}
        Path("multiday-calibration-report.json").write_text(json.dumps(result,indent=2))
        print(json.dumps(result))
        return
    for stamp in DEVELOPMENT:
        g=get(date.fromisoformat(stamp),"development")
        if g is None:raise ValueError("development cohort insufficient")
        groups.append(g)
    result=experiment(groups+[g for _,g in selected])
    result["status"]="EVALUATED"
    result["fresh_dates"]=[d.isoformat() for d,_ in selected]
    Path("multiday-calibration-report.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=="__main__":
    main()
