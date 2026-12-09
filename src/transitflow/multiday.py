"""Predeclared multi-day movement evaluation; independent of stop ETA."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
from statistics import median
from .history import download
from .ingestion import read_archive
from .movement import build_examples
from .uncertainty import calibrate, assess

DAYS=("2026-10-07","2026-10-08","2026-10-09","2026-10-10")
FEATURES=("latitude","longitude","speed_mps","age_seconds","sample_gap_seconds","local_hour")
FULL=tuple(range(6))
ABLATION=(0,1,2,5)

def purge_days(groups):
    if len(groups)!=4 or any(not g for g in groups):
        raise ValueError("four nonempty chronological groups required")
    ordered=[sorted(g,key=lambda r:r.asof) for g in groups]
    for a,b in zip(ordered,ordered[1:]):
        if a[-1].asof>=b[0].asof:
            raise ValueError("partition prediction windows overlap")
    output=[]
    for i,group in enumerate(ordered):
        if i<3:
            boundary=ordered[i+1][0].asof
            group=[r for r in group if r.label_available<boundary]
        if len(group)<100:
            raise ValueError("insufficient eligible examples in split")
        output.append(group)
    return output

def matrix(rows, indices):
    return [[r.features[i] for i in indices] for r in rows]

def evaluate(actual,pred):
    from sklearn.metrics import mean_absolute_error,root_mean_squared_error
    import numpy as np
    return {"mae_m":float(mean_absolute_error(actual,pred)),
            "rmse_m":float(root_mean_squared_error(actual,pred)),
            "p90_absolute_error_m":float(np.quantile(np.abs(np.asarray(actual)-pred),.9))}

def run(groups):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from lightgbm import LGBMRegressor
    import numpy as np
    train,val,cal,test=purge_days(groups)
    y=[r.target for r in train]
    models={
      "hist_gradient_boosting":(HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=15,random_state=42,early_stopping=False),FULL),
      "without_freshness_gap":(HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=15,random_state=42,early_stopping=False),ABLATION),
      "lightgbm":(LGBMRegressor(n_estimators=100,num_leaves=15,random_state=42,n_jobs=2,verbosity=-1,deterministic=True,force_col_wise=True),FULL)}
    for model,idx in models.values():
        model.fit(np.asarray(matrix(train,idx)),y)
    def predict(name,rows):
        if name=="train_median":
            return [median(y)]*len(rows)
        if name=="constant_speed":
            return [r.persistence for r in rows]
        model,idx=models[name]
        return [max(0,float(v)) for v in model.predict(np.asarray(matrix(rows,idx)))]
    names=("train_median","constant_speed",*models)
    def metrics(rows):
        return {name:evaluate([r.target for r in rows],predict(name,rows)) for name in names}
    validation=metrics(val)
    selected=min(names,key=lambda name:validation[name]["mae_m"])
    radius=calibrate([r.target for r in cal],predict(selected,cal),alpha=.1)
    uncertainty=assess([r.target for r in test],predict(selected,test),radius)
    # Report all predeclared comparisons; never select a model from test results.
    return {"task":"GPS displacement 60–90 s after as-of, NOT stop ETA","mode":"REPLAY",
            "split_sizes":dict(zip(("train","validation","calibration","test"),map(len,(train,val,cal,test)))),
            "purged":sum(map(len,groups))-sum(map(len,(train,val,cal,test))),
            "split_windows":[{"first_prediction":g[0].asof.isoformat(),"last_prediction":g[-1].asof.isoformat(),
                              "last_label_available":max(r.label_available for r in g).isoformat()} for g in (train,val,cal,test)],
            "validation":validation,"selected_on_validation":selected,
            "test":metrics(test),"selected_uncertainty":uncertainty,
            "limitations":["one route, four sampled UTC partitions","retrospective eligibility","fixed first-N samples per day",
                           "no stop labels","no route-held-out validation","temporal coverage guarantee not established"]}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",default="data/multiday")
    p.add_argument("--limit",type=int,default=10000)
    args=p.parse_args(argv)
    if not 0<args.limit<=100000:
        p.error("invalid limit")
    groups=[]; manifests=[]
    for stamp in DAYS:
        path,manifest=download(date.fromisoformat(stamp),Path(args.directory))
        groups.append(build_examples(read_archive(path,"M15",args.limit)))
        manifests.append({k:manifest[k] for k in ("partition_date_utc","sha256","bytes","parquet_rows","source_url","license")})
    report=run(groups)
    report.update({"archive_manifests":manifests,"input_limit_per_day":args.limit,"route":"M15"})
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
