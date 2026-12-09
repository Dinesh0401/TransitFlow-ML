"""Durable, opt-in research reservation planner. No unattended deployment."""
from datetime import date,datetime,timezone
from pathlib import Path
import argparse
import json
import sqlite3
from .history import catalog,partition_url
from .retrain import plan

RESERVED_THROUGH=date(2026,12,8)
def reserve(db_path,info,*,reason,today=None):
    today=today or datetime.now(timezone.utc).date()
    if not isinstance(reason,str) or not reason.strip() or len(reason)>500:
        raise ValueError("review reason required")
    table=next((t for t in info["tables"] if t["name"]=="bus_vehicle_positions"),None)
    if table is None:raise ValueError("position catalog unavailable")
    candidates=set()
    for url in table["files"]:
        try:
            d=date.fromisoformat(url.rsplit("/",1)[-1].removesuffix(".parquet"))
        except (ValueError,AttributeError):continue
        if RESERVED_THROUGH<d<today and url==partition_url(d):candidates.add(d)
    with sqlite3.connect(db_path,timeout=5,isolation_level=None) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS reservations(day TEXT PRIMARY KEY, created_at TEXT NOT NULL, reason TEXT NOT NULL)")
        used={r[0] for r in db.execute("SELECT day FROM reservations")}
        eligible=[d.isoformat() for d in sorted(candidates) if d.isoformat() not in used]
        # Keep new experiments strictly after the latest reserved day.
        if used:eligible=[d for d in eligible if d>max(used)]
        if len(eligible)<4:
            return {"status":"WAITING_FOR_FRESH_DATA","available_days":len(eligible),"required_days":4,
                    "production_promotion":False,"live_serving":False}
        chosen=eligible[:4]
        proposal=plan(chosen,reason=reason,today=today)
        db.executemany("INSERT INTO reservations VALUES(?,?,?)",
                       [(d,datetime.now(timezone.utc).isoformat(),reason.strip()) for d in chosen])
        return {"status":"RESERVED_RESEARCH_PLAN","plan":proposal,"production_promotion":False,"live_serving":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True)
    p.add_argument("--reason",required=True)
    a=p.parse_args()
    Path(a.db).parent.mkdir(parents=True,exist_ok=True)
    print(json.dumps(reserve(a.db,catalog(),reason=a.reason),indent=2))
if __name__=="__main__":
    main()
