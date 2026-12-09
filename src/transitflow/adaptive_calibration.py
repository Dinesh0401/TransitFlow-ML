"""Freshness-stratified conservative calibration for a new research experiment."""
from collections import defaultdict
from .robustness import conformal_radius

# Fixed before the new experiment. This buffer is not tuned on test.
ALPHA=.08
MIN_BUCKET=100
def bucket(features):
    age=features[3]
    return "fresh_30" if age<=30 else "age_60" if age<=60 else "age_120"

def fit_radii(cohorts):
    """cohorts maps scenario to (features, nonnegative calibration score) pairs."""
    fallback=max(conformal_radius([score for _,score in rows],alpha=ALPHA) for rows in cohorts.values())
    values=defaultdict(list)
    for rows in cohorts.values():
        grouped=defaultdict(list)
        for features,score in rows:
            grouped[bucket(features)].append(score)
        for key,scores in grouped.items():
            values[key].append(conformal_radius(scores,alpha=ALPHA) if len(scores)>=MIN_BUCKET else fallback)
    radii={key:max(parts) if len(parts)==len(cohorts) else max(fallback,max(parts)) for key,parts in values.items()}
    return radii,fallback

def bounds(features,lower,upper,radii,fallback):
    radius=radii.get(bucket(features),fallback)
    return max(0,min(lower,upper)-radius),max(0,max(lower,upper)+radius)
