"""Explicit offline blinded candidate export; no remote publication."""
import json
import os
import re
import stat
from pathlib import Path
from uuid import uuid4
from .arrival_validation import index

FIELDS={"source","vehicle_id","trip_id","service_date","stop_sequence","stop_id","lower_utc","upper_utc"}

def export(rows,name,root=Path("private")):
    if os.name!="posix":
        raise ValueError("private export requires a POSIX filesystem with owner-only permissions")
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}",name):
        raise ValueError("invalid private run name")
    if len(rows)>10000:
        raise ValueError("private export row budget exceeded")
    predictions=[];mapping=[];keys=set()
    for row in rows:
        if set(row)!=FIELDS:raise ValueError("invalid private row")
        key=tuple(row[k] for k in ("source","vehicle_id","trip_id","service_date","stop_sequence","stop_id"))
        if key in keys:raise ValueError("duplicate private trip-stop key")
        keys.add(key)
        ident=uuid4().hex
        predictions.append({"id":ident,"lower_utc":row["lower_utc"],"upper_utc":row["upper_utc"]})
        mapping.append({"id":ident,**{k:row[k] for k in sorted(FIELDS)}})
    index(predictions,False)
    blobs=[("candidates.json",json.dumps(predictions,indent=2)),("coordinator-only.json",json.dumps(mapping,indent=2))]
    if any(len(data.encode())>4*1024*1024 for _,data in blobs):raise ValueError("private export size budget exceeded")
    root=Path(root)
    root.mkdir(mode=0o700,exist_ok=True)
    s=root.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)&0o077:
        raise ValueError("private root must be an owner-only real directory")
    dest=root/name
    dest.mkdir(mode=0o700,exist_ok=False)
    for filename,data in blobs:
        fd=os.open(dest/filename,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:f.write(data+"\n")
    return dest
