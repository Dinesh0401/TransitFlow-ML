"""Signed normalized CQR with calibration-only scenario protection."""
import math
from collections import defaultdict

ALPHA=.10
MIN_BUCKET=100

def signed_quantile(scores,alpha=ALPHA):
    if not scores or not 0<alpha<1 or any(not math.isfinite(s) for s in scores):
        raise ValueError("invalid calibration scores")
    rank=math.ceil((len(scores)+1)*(1-alpha))
    if rank>len(scores):
        raise ValueError("insufficient calibration rows")
    return sorted(scores)[rank-1]

def scale(lo,hi):
    return max(50.,abs(hi-lo))

def bucket(features):
    age=features[3]
    if not math.isfinite(age) or not 0<=age<=120:
        raise ValueError("invalid GPS age")
    return "fresh_30" if age<=30 else "age_60" if age<=60 else "age_120"

def score(features,y,lower,upper):
    lo,hi=sorted((lower,upper))
    if not all(math.isfinite(v) for v in (lo,hi,y)) or y<0:
        raise ValueError("invalid calibration observation")
    return max(lo-y,y-hi)/scale(lo,hi)

def fit(cohorts):
    """Worst scenario per observed age bucket; sparse/missing uses global bound."""
    if not cohorts or any(not rows for rows in cohorts.values()):
        raise ValueError("empty calibration scenario")
    global_radius=max(signed_quantile([score(*r) for r in rows]) for rows in cohorts.values())
    per=defaultdict(list)
    for rows in cohorts.values():
        grouped=defaultdict(list)
        for row in rows:
            grouped[bucket(row[0])].append(score(*row))
        for key in ("fresh_30","age_60","age_120"):
            values=grouped[key]
            per[key].append(signed_quantile(values) if len(values)>=MIN_BUCKET else global_radius)
    return {key:max(values) for key,values in per.items()},global_radius

def bounds(features,lower,upper,radii,fallback):
    lo,hi=sorted((lower,upper))
    if not all(math.isfinite(v) for v in (lo,hi)):
        raise ValueError("invalid model bounds")
    q=radii.get(bucket(features),fallback)
    if not math.isfinite(q):
        raise ValueError("invalid radius")
    delta=q*scale(lo,hi)
    # Negative calibration may shrink. If bounds cross, retain a nonempty midpoint.
    a,b=lo-delta,hi+delta
    if a>b:
        a=b=(lo+hi)/2
    return max(0,a),max(0,b)
