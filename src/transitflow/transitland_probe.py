"""Verify authorized historical GTFS access without printing keys, URLs or raw data."""
import argparse
import hashlib
import io
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError
from zipfile import ZipFile

BASE="https://transit.land/api/v2/rest/feed_versions/"
SHA="44b9897f35b3b0a4a167f3f53f9ff4e5774e0d01"
FEED="f-dr5r-mtanyctbusmanhattan"
MAX_META=2*1024*1024
MAX_ZIP=128*1024*1024
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def archive_redirect(url):
    """Allow one HTTPS cloud-object download; no API key forwarded."""
    p=urlsplit(url or "")
    host=p.hostname or ""
    allowed=(host=="transitland.blob.core.windows.net" or host=="storage.googleapis.com" or host=="s3.amazonaws.com" or
             host.endswith(".s3.amazonaws.com") or
             (host.endswith(".amazonaws.com") and any(part=="s3" or part.startswith("s3-") for part in host.split(".")[:-2])) or
             host.endswith(".storage.googleapis.com"))
    if p.scheme!="https" or not allowed or p.username or p.password or p.port not in (None,443) or p.fragment or not p.path:
        raise ValueError("unapproved archive redirect")
    return url

def redirect_diagnostic(location,key,stage):
    # Host only; never emit the signed URL, path, query or any userinfo.
    try:
        p=urlsplit(location or "")
        host=p.hostname or ""
        if p.username or p.password or not re.fullmatch(r"[a-z0-9.-]{1,253}",host) or key.casefold() in host.casefold():
            host="REDACTED_OR_RELATIVE"
    except ValueError:
        host="INVALID"
    return {"redirect_stage":stage,"redirect_host":host}

def get(suffix,key,limit):
    if suffix not in (SHA,SHA+"/download"):raise ValueError("unapproved endpoint")
    try:
        with build_opener(NoRedirect()).open(Request(BASE+suffix,headers={"apikey":key,"User-Agent":"TransitFlowML/0.1"}),timeout=45) as r:
            raw=r.read(limit+1)
            if len(raw)>limit:raise ValueError("response exceeds budget")
            return r.status,raw
    except HTTPError as exc:
        code=exc.code
        if suffix==SHA+"/download" and code in (301,302,303,307,308):
            print(json.dumps(redirect_diagnostic(exc.headers.get("Location"),key,"initial")))
            try:
                target=archive_redirect(exc.headers.get("Location"))
            except ValueError:
                return code,b""
            try:
                with build_opener(NoRedirect()).open(Request(target,headers={"User-Agent":"TransitFlowML/0.1"}),timeout=60) as r:
                    raw=r.read(limit+1)
                    if len(raw)>limit:raise ValueError("archive exceeds budget")
                    return r.status,raw
            except HTTPError as redirected:
                if redirected.code in (301,302,303,307,308):
                    print(json.dumps(redirect_diagnostic(redirected.headers.get("Location"),key,"second")))
                return redirected.code,b""
            except (URLError,OSError):
                raise RuntimeError("archive transport failure") from None
        return code,b""
    except (URLError,OSError):
        raise RuntimeError("Transitland transport failure") from None

def probe(key,fetch=get,archive_path=None):
    if not isinstance(key,str) or not key.strip():raise ValueError("TRANSITLAND_API_KEY missing")
    code,raw=fetch(SHA,key,MAX_META)
    result={"metadata_http_status":code,"authentication_verified":False,"historical_download_verified":False,"arrival_ground_truth_verified":False,"production_promotion":False}
    if code!=200:
        result["status"]="METADATA_ACCESS_NOT_VERIFIED"
        return result
    try:
        records=json.loads(raw)["feed_versions"]
        if len(records)!=1 or records[0]["sha1"]!=SHA or records[0]["feed"]["onestop_id"]!=FEED:
            raise ValueError("unexpected version metadata")
        version=records[0]
    except (ValueError,TypeError,KeyError,IndexError):
        raise ValueError("unexpected Transitland metadata response") from None
    result.update(authentication_verified=True,version_sha1=SHA,feed_onestop_id=FEED,
                  earliest_calendar_date=version.get("earliest_calendar_date"),latest_calendar_date=version.get("latest_calendar_date"))
    code,raw=fetch(SHA+"/download",key,MAX_ZIP)
    result["download_http_status"]=code
    if code!=200:
        result["status"]="HISTORICAL_DOWNLOAD_NOT_VERIFIED"
        return result
    if hashlib.sha1(raw,usedforsecurity=False).hexdigest()!=SHA:
        raise ValueError("archive SHA1 mismatch")
    with ZipFile(io.BytesIO(raw)) as z:
        required={"routes.txt","trips.txt","stops.txt","stop_times.txt"}
        if not required.issubset(z.namelist()):raise ValueError("missing GTFS tables")
    if archive_path is not None:
        with Path(archive_path).open("xb") as out:
            out.write(raw)
    result.update(status="HISTORICAL_ARCHIVE_VERIFIED",historical_download_verified=True,
                  archive_bytes=len(raw),archive_sha256=hashlib.sha256(raw).hexdigest())
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-output",type=Path,help="Private local file only; do not redistribute")
    a=p.parse_args()
    report=probe(os.environ.get("TRANSITLAND_API_KEY",""),archive_path=a.archive_output)
    Path("transitland-access-report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
    if not report["historical_download_verified"]:return 2
    return 0
if __name__=="__main__":
    raise SystemExit(main())
