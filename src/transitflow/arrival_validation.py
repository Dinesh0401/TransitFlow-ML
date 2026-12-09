"""Offline comparison protocol. Reference provenance must be reviewed by a human."""
import argparse
import json
from datetime import datetime
from pathlib import Path
from statistics import median
from math import isfinite
MAX_BYTES=4*1024*1024

def load(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("input exceeds budget")
    data=json.loads(raw)
    if not isinstance(data,list) or len(data)>10000:raise ValueError("bounded list required")
    return data

def stamp(v):
    t=datetime.fromisoformat(v.replace("Z","+00:00"))
    if t.utcoffset() is None:raise ValueError("aware timestamp required")
    return t

def index(rows,reference):
    result={}
    for r in rows:
        expected={"id","arrival_utc","reference_source","uncertainty_seconds"} if reference else {"id","lower_utc","upper_utc"}
        if set(r)!=expected:raise ValueError("invalid row schema")
        key=r["id"]
        if not isinstance(key,str) or not 1<=len(key)<=128 or key in result:raise ValueError("invalid or duplicate blinded ID")
        if reference:
            if r["reference_source"] not in ("independent_observer","operator_actual_record"):raise ValueError("independent reference source required")
            u=r["uncertainty_seconds"]
            if type(u) not in (int,float) or not isfinite(u) or not 0<=u<=15:raise ValueError("invalid reference uncertainty")
            result[key]=(stamp(r["arrival_utc"]),u)
        else:
            lo,hi=stamp(r["lower_utc"]),stamp(r["upper_utc"])
            if not 0<(hi-lo).total_seconds()<=120:raise ValueError("invalid candidate bracket")
            result[key]=(lo,hi)
    return result

def evaluate(predictions,references):
    p,r=index(predictions,False),index(references,True)
    shared=p.keys()&r.keys()
    errors=[];covered=0;possible=0
    for k in shared:
        lo,hi=p[k];t,u=r[k]
        midpoint=lo+(hi-lo)/2
        errors.append(abs((midpoint-t).total_seconds()))
        covered+=lo<=t<=hi
        possible+=((lo-t).total_seconds()<=u and (t-hi).total_seconds()<=u)
    n=len(shared)
    return {"mode":"OFFLINE_REFERENCE_COMPARISON","candidate_count":len(p),"reference_count":len(r),
            "matched":n,"unmatched_candidates":len(p)-n,"missed_references":len(r)-n,
            "reference_match_fraction":n/len(r) if r else None,
            "midpoint_mae_seconds":sum(errors)/n if n else None,
            "midpoint_median_ae_seconds":median(errors) if n else None,
            "reference_point_coverage":covered/n if n else None,
            "reference_uncertainty_overlap":possible/n if n else None,
            "status":"REVIEW_REQUIRED" if n else "NO_MATCHED_REFERENCE",
            "independent_provenance_verified":False,"production_promotion":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidates",required=True);p.add_argument("--references",required=True)
    a=p.parse_args();print(json.dumps(evaluate(load(a.candidates),load(a.references)),indent=2))
if __name__=="__main__":main()
