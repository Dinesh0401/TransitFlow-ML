"""Produce a platform-specific hash lock from pip's resolved wheel report."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

def render(report):
    entries={}
    for row in report["install"]:
        meta=row["metadata"]
        name=re.sub(r"[-_.]+","-",meta["name"]).lower()
        version=meta["version"]
        info=row["download_info"]
        url=urlsplit(info["url"])
        digest=info["archive_info"]["hashes"]["sha256"]
        if (not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",name)
            or not re.fullmatch(r"[a-zA-Z0-9.!+_-]+",version)
            or not re.fullmatch(r"[a-f0-9]{64}",digest)
            or url.scheme!="https" or url.hostname!="files.pythonhosted.org"
            or url.username or url.password or not url.path.endswith(".whl")
            or name in entries or row.get("is_direct")):
            raise ValueError("unexpected distribution or duplicate")
        entries[name]=f"{name}=={version} --hash=sha256:{digest}"
    if not entries:raise ValueError("empty lock")
    return "# Linux x86_64 CPython 3.11; resolved PyPI wheels only\n"+"\n".join(entries[k] for k in sorted(entries))+"\n"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report");p.add_argument("output")
    a=p.parse_args()
    Path(a.output).write_text(render(json.loads(Path(a.report).read_text())),encoding="utf-8")
