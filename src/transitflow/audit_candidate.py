"""Record a reproducible, local, append-only decision without deploying a model."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from .promotion import decide

def audit(report_path,output):
    raw=Path(report_path).read_bytes()
    if len(raw)>4*1024*1024:
        raise ValueError("report exceeds size limit")
    decision=decide(json.loads(raw))
    record={**decision,"report_sha256":hashlib.sha256(raw).hexdigest(),
            "evaluated_at":datetime.now(timezone.utc).isoformat()}
    path=Path(output)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x",encoding="utf-8") as f:
        json.dump(record,f,indent=2,allow_nan=False)
        f.write("\n")
    return record

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report")
    p.add_argument("--output",required=True)
    args=p.parse_args(argv)
    print(json.dumps(audit(args.report,args.output),indent=2))

if __name__=="__main__":
    main()
