"""Bounded, single-request MTA vehicle positions client."""
import os
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from .ingestion import decode_gtfs

ENDPOINT = "https://gtfsrt.prod.obanyc.com/vehiclePositions"
MAX_BYTES = 16 * 1024 * 1024


class FeedError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_positions(route=None, timeout=20):
    key = os.environ.get("MTA_BUS_API_KEY", "").strip()
    if not key:
        raise FeedError("MTA_BUS_API_KEY is not configured")
    request = Request(ENDPOINT + "?" + urlencode({"key": key}),
                      headers={"Accept": "application/x-protobuf", "User-Agent": "TransitFlowML/0.1"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            data = response.read(MAX_BYTES + 1)
    except HTTPError as exc:
        raise FeedError(f"MTA HTTP status {exc.code}") from None
    except (URLError, OSError) as exc:
        raise FeedError(f"MTA transport failure ({type(exc).__name__})") from None
    if len(data) > MAX_BYTES:
        raise FeedError("MTA payload exceeds safety limit")
    received = datetime.now(timezone.utc)
    try:
        return list(decode_gtfs(data, received, route))
    except Exception as exc:
        raise FeedError(f"MTA decode failure ({type(exc).__name__})") from None
