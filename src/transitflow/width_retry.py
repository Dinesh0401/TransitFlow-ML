"""Fresh reserved width-efficiency benchmark; never select dates by errors."""
from datetime import date,timedelta
import json
from pathlib import Path
from .history import catalog,partition_url,download,select_partition
from .ingestion import read_archive
from .fault_aware import cohorts,experiment,MODERATE
from .retrain import plan
from .audit_candidate import audit

def main():
    info=catalog()
    table=next(t for t in info["tables"] if t["name"]=="bus_vehicle_positions")
    urls=set(table["files"])
    start,end=date(2026,11,27),date(2026,12,7)
    days=[start+timedelta(days=i) for i in range((end-start).days+1)]
    candidates=[d for d in days if partition_url(d) in urls][:8]
    raw=[]; manifests=[]; diagnostics=[]
    for day in candidates:
        select_partition(info,day)
        path,m=download(day,"data/width-retry")
        quality={}
        rows=list(read_archive(path,"M15",10000,clock_audit=quality))
        groups=cohorts(rows)
        counts={name:len(groups[name]) for name in MODERATE}
        usable=all(n>=1000 for n in counts.values())
        diagnostic={"day":day.isoformat(),"raw_count":len(rows),"eligible_counts":counts,"clock_quality":quality,"selected":usable}
        diagnostics.append(diagnostic)
        print(json.dumps(diagnostic),flush=True)
        Path("width-preflight.json").write_text(json.dumps(diagnostics,indent=2))
        if usable:
            raw.append(rows)
            manifests.append({**{k:m[k] for k in ("partition_date_utc","sha256","bytes","parquet_rows","license","source_url")},"clock_quality":quality})
        if len(raw)==4:
            break
    if len(raw)!=4:
        raise ValueError("insufficient eligible M15 partitions in bounded unused window")
    proposal=plan([m["partition_date_utc"] for m in manifests],reason="signed normalized CQR; predeclared fresh availability preflight")
    report=experiment(raw,"data/width-retry-model.txt",width_efficient=True)
    report["archives"]=manifests
    report["research_plan"]=proposal
    report["availability_preflight"]=diagnostics
    Path("width-report.json").write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps(audit("width-report.json","width-decision.json"),indent=2))
if __name__=="__main__":
    main()
