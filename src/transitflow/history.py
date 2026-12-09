"""Keyless historical GPS acquisition with bounded downloads and provenance."""
import argparse
from datetime import date, datetime, timezone
import hashlib
import json
import re
from pathlib import Path
import tempfile
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .ingestion import ARCHIVE_COLUMNS, read_archive

CATALOG = "https://data.transitlab.nyc/v1/catalog.json"
ROOT = "https://data.transitlab.nyc/v1/bus_vehicle_positions"
MAX_CATALOG = 32 * 1024 * 1024
MAX_FILE = 256 * 1024 * 1024


def partition_url(day):
    if not isinstance(day, date) or isinstance(day, datetime):
        raise ValueError("expected a UTC partition date")
    return f"{ROOT}/year={day.year:04d}/month={day.month:02d}/{day.isoformat()}.parquet"


def select_partition(catalog, day):
    url = partition_url(day)
    table = next((t for t in catalog["tables"] if t["name"] == "bus_vehicle_positions"), None)
    if table is None or url not in table["files"]:
        raise ValueError("requested day not listed in catalog")
    raw_license = table.get("license")
    if not supported_license(raw_license):
        raise ValueError(f"unexpected archive license {str(raw_license)[:240]!r}; review required")
    return url, raw_license


def supported_license(value):
    """Accept explicit CC BY 4.0 labels, preserving source-feed terms."""
    if not isinstance(value, str):
        return False
    normalized = " ".join(value.casefold().split())
    if normalized.rstrip("/") in {
        "https://creativecommons.org/licenses/by/4.0",
        "http://creativecommons.org/licenses/by/4.0",
        "creative commons attribution 4.0",
        "creative commons attribution 4.0 international",
    }:
        return True
    if re.fullmatch(r"cc[ -]by[ -]4\.0", normalized):
        return True
    # Provider docs explicitly distinguish TransitLab processing from MTA source terms.
    # Require an explicit attribution-only license and a source qualifier; reject
    # other CC variants or restrictions not covered by that documentation.
    if not re.search(r"\bcc[ -]by[ -]4\.0\b", normalized):
        return False
    if re.search(r"\bcc[ -]by[ -](?:nc|nd|sa)\b|noncommercial|non-commercial|no derivatives|all rights reserved|not cc", normalized):
        return False
    return "mta" in normalized and any(term in normalized for term in ("terms", "source", "feed"))


class NoArchiveRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def permitted_archive_url(url):
    if url == CATALOG:
        return True
    if not isinstance(url,str) or not url.startswith(ROOT+"/"):
        return False
    try:
        day=date.fromisoformat(url.rsplit("/",1)[1].removesuffix(".parquet"))
    except (ValueError,IndexError):
        return False
    return url == partition_url(day)

def open_public(url):
    if not permitted_archive_url(url):
        raise ValueError("unapproved archive URL")
    response = build_opener(NoArchiveRedirect()).open(Request(url, headers={"User-Agent": "TransitFlowML/0.1"}), timeout=60)
    if response.geturl() != url:
        response.close()
        raise ValueError("unexpected redirect")
    return response


def catalog():
    with open_public(CATALOG) as response:
        raw = response.read(MAX_CATALOG + 1)
    if len(raw) > MAX_CATALOG:
        raise ValueError("catalog exceeds byte budget")
    return json.loads(raw)


def download(day, directory, max_bytes=MAX_FILE):
    import pyarrow.parquet as pq
    if not 0 < max_bytes <= MAX_FILE:
        raise ValueError("invalid byte budget")
    info = catalog()
    url, license_name = select_partition(info, day)
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (day.isoformat() + ".parquet")
    manifest = target.with_suffix(".manifest.json")
    if target.exists() or manifest.exists():
        raise FileExistsError("partition or manifest already exists; choose a new directory")
    digest = hashlib.sha256()
    size = 0
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as out:
            temporary = Path(out.name)
            with open_public(url) as response:
                expected = response.headers.get("Content-Length")
                if expected is not None and int(expected) > max_bytes:
                    raise ValueError("partition exceeds byte budget")
                etag = response.headers.get("ETag")
                while True:
                    block = response.read(1024 * 1024)
                    if not block:
                        break
                    size += len(block)
                    if size > max_bytes:
                        raise ValueError("partition exceeds byte budget")
                    digest.update(block)
                    out.write(block)
            if expected is not None and int(expected) != size:
                raise ValueError("incomplete download")
        with pq.ParquetFile(temporary) as parquet:
            missing = set(ARCHIVE_COLUMNS) - set(parquet.schema_arrow.names)
            if missing or parquet.metadata.num_rows == 0:
                raise ValueError("invalid or empty archive partition")
            rows = parquet.metadata.num_rows
        record = {"source_url": url, "license": license_name, "upstream_terms": "MTA source feed terms apply; review before redistribution", "attribution": "TransitLab NYC; MTA public data",
                  "catalog_updated": info.get("updated"), "retrieved_at": datetime.now(timezone.utc).isoformat(),
                  "partition_date_utc": day.isoformat(), "bytes": size, "sha256": digest.hexdigest(),
                  "etag": etag, "parquet_rows": rows}
        temporary.replace(target)
        try:
            with manifest.open("x", encoding="utf-8") as stream:
                json.dump(record, stream, indent=2)
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return target, record
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True, type=date.fromisoformat)
    parser.add_argument("--directory", default="data/historical")
    parser.add_argument("--route", default="M15")
    parser.add_argument("--limit", type=int, default=10000)
    args = parser.parse_args(argv)
    path, record = download(args.date, args.directory)
    count = 0
    ids = set()
    observations = []
    if not 0 < args.limit <= 100000:
        raise ValueError('sample limit must be between 1 and 100000')
    vehicles = set()
    earliest = latest = None
    for observation in read_archive(path, args.route, args.limit):
        observations.append(observation)
        event = observation.event
        count += 1
        ids.add(event.event_id)
        vehicles.add(event.vehicle_id)
        earliest = event.observed_at if earliest is None else min(earliest, event.observed_at)
        latest = event.observed_at if latest is None else max(latest, event.observed_at)
    if not count:
        raise ValueError("no usable observations for requested route")
    from .trajectory import prepare
    _, quality = prepare(observations)
    print(json.dumps({**record, "trajectory_quality": quality, "mode": "REPLAY", "route": args.route, "sample_limit": args.limit,
                      "sample_rows": count, "unique_event_ids": len(ids), "sample_vehicles": len(vehicles),
                      "sample_first_observation": earliest.isoformat(), "sample_last_observation": latest.isoformat()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
