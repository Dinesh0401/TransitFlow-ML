"""Fixed historical development-day sensitivity audit, not a fresh model holdout."""
import argparse
from datetime import date
import json
from pathlib import Path
from .arrival_candidates import run
from .history import download

DAYS=("2026-10-07","2026-10-08","2026-10-09")
def summarize(reports):
    if tuple(r["partition_date"] for r in reports)!=DAYS:
        raise ValueError("fixed development dates required")
    by_radius=[]
    for radius in (20,30,40):
        rows=[]
        for r in reports:
            if r["verified_arrival_labels"] or r["production_promotion"]:
                raise ValueError("unexpected promotion")
            m=next(x for x in r["radius_sensitivity"] if x["radius_m"]==radius)
            n=m["candidate_brackets"]
            total=m["counts"]["segments"]
            if not 0<=n<=total or total<=0:raise ValueError("invalid cohort")
            rows.append({"partition_date":r["partition_date"],"segments":total,
                         "candidate_brackets":n,"candidate_rate":n/total,
                         "median_bracket_seconds":m["median_bracket_seconds"],
                         "max_bracket_seconds":m["max_bracket_seconds"]})
        by_radius.append({"radius_m":radius,"days":rows,
                          "sum_daily_candidates_not_globally_deduplicated":sum(x["candidate_brackets"] for x in rows),
                          "min_daily_candidate_rate":min(x["candidate_rate"] for x in rows),
                          "max_daily_candidate_rate":max(x["candidate_rate"] for x in rows)})
    return {"mode":"DEVELOPMENT_DAY_SENSITIVITY_ONLY","dates":list(DAYS),
            "radius_sensitivity":by_radius,"verified_arrival_labels":False,
            "fresh_model_calibration":False,"production_promotion":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schedule",required=True)
    p.add_argument("--directory",required=True)
    a=p.parse_args()
    reports=[]
    for day in DAYS:
        path,manifest=download(date.fromisoformat(day),Path(a.directory))
        result=run(a.schedule,path,10000)
        reports.append({**result,"partition_date":day,"archive_sha256":manifest["sha256"]})
        path.unlink()
        path.with_suffix(".manifest.json").unlink()
    print(json.dumps({**summarize(reports),"daily_reports":reports},indent=2))
if __name__=="__main__":
    main()
