"""Split conformal-style absolute residual intervals for the movement pilot.

Temporal dependence and distribution shift invalidate an unconditional
exchangeability guarantee; empirical coverage must be reported.
"""
import math

def _pairs(actual,predicted):
    if len(actual)!=len(predicted) or not len(actual):
        raise ValueError("nonempty aligned observations required")
    pairs=list(zip(actual,predicted))
    if any(not math.isfinite(y) or not math.isfinite(p) or y<0 or p<0 for y,p in pairs):
        raise ValueError("finite nonnegative distances required")
    return pairs

def calibrate(actual,predicted,alpha=.1):
    if not 0<alpha<1:
        raise ValueError("alpha must be between zero and one")
    errors=sorted(abs(y-p) for y,p in _pairs(actual,predicted))
    rank=math.ceil((len(errors)+1)*(1-alpha))
    if rank>len(errors):
        raise ValueError("insufficient calibration rows for requested level")
    return errors[rank-1]

def assess(actual,predicted,radius):
    if not math.isfinite(radius) or radius<0:
        raise ValueError("invalid interval radius")
    pairs=_pairs(actual,predicted)
    bounds=[(max(0,p-radius),p+radius) for _,p in pairs]
    return {"nominal_coverage":.9,"calibration_radius_m":float(radius),
            "empirical_coverage":sum(lo<=y<=hi for (y,_),(lo,hi) in zip(pairs,bounds))/len(pairs),
            "mean_width_m":sum(hi-lo for lo,hi in bounds)/len(pairs),
            "test_rows":len(pairs),"guarantee":"not established under temporal dependence"}
