"""Fit and compare fixed baselines and a tree model on actual archive data."""
import argparse
import json
from statistics import median
from .ingestion import read_archive
from .movement import build_examples, temporal_split

def main(argv=None):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.metrics import mean_absolute_error, root_mean_squared_error
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive")
    p.add_argument("--route",default="M15")
    p.add_argument("--limit",type=int,default=10000)
    args=p.parse_args(argv)
    if not 0<args.limit<=100000:
        p.error("invalid sample limit")
    examples=build_examples(read_archive(args.archive,args.route,args.limit))
    train,val,test=temporal_split(examples)
    model=HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=15,
        random_state=42,early_stopping=False)
    model.fit([x.features for x in train],[x.target for x in train])
    center=median(x.target for x in train)
    from .uncertainty import calibrate, assess
    val_pred=[max(0,float(v)) for v in model.predict([x.features for x in val])]
    test_pred=[max(0,float(v)) for v in model.predict([x.features for x in test])]
    radius=calibrate([x.target for x in val],val_pred,alpha=.1)
    uncertainty=assess([x.target for x in test],test_pred,radius)
    def evaluate(rows):
        actual=[x.target for x in rows]
        preds={"train_median":[center]*len(rows),
               "constant_speed":[x.persistence for x in rows],
               "hist_gradient_boosting":[max(0,float(v)) for v in model.predict([x.features for x in rows])]}
        return {k:{"mae_m":float(mean_absolute_error(actual,v)),
                   "rmse_m":float(root_mean_squared_error(actual,v))} for k,v in preds.items()}
    report={"task":"retrospective GPS displacement 60–90 seconds after as-of time; NOT stop ETA",
            "mode":"REPLAY","route":args.route,"input_limit":args.limit,"eligible_examples":len(examples),
            "split_sizes":{"train":len(train),"validation":len(val),"test":len(test)},
            "purged":len(examples)-len(train)-len(val)-len(test),
            "train_last_label":max(x.label_available for x in train).isoformat(),
            "validation_first_prediction":val[0].asof.isoformat(),
            "validation_last_label":max(x.label_available for x in val).isoformat(),
            "test_first_prediction":test[0].asof.isoformat(),
            "validation":evaluate(val),"test":evaluate(test),"uncertainty":uncertainty,
            "limitations":["single archived sample","retrospective target eligibility","variable target horizon",
                           "no verified stop labels","not a deployed model","no route-held-out evaluation"]}
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
