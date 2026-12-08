"""Validate an explicit research retraining plan; never deploy or schedule it."""
import argparse
from datetime import date,timedelta
import json
from pathlib import Path

LAST_CONSUMED=date(2026,11,26)  # Includes consumed adaptive recovery dates.

def plan(days, *, reason, today=None):
    if not isinstance(reason,str) or not reason.strip() or len(reason)>500:
        raise ValueError("a bounded review reason is required")
    today=today or date.today()
    if len(days)!=4:
        raise ValueError("exactly four UTC partition dates required")
    dates=[date.fromisoformat(s) for s in days]
    if dates[0]<=LAST_CONSUMED or any(a>=b for a,b in zip(dates,dates[1:])):
        raise ValueError("use strictly ordered dates after the consumed holdouts")
    if dates[-1]>=today:
        raise ValueError("only completed UTC dates are eligible")
    return {"mode":"REPLAY","reason":reason.strip(),"roles":dict(zip(
            ("train","validation","calibration","test"),[d.isoformat() for d in dates])),
            "production_promotion":False,"live_serving":False,"independent_review_required":True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days",nargs=4,required=True)
    p.add_argument("--reason",required=True)
    p.add_argument("--output",required=True)
    args=p.parse_args()
    result=plan(args.days,reason=args.reason)
    with Path(args.output).open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2)
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
