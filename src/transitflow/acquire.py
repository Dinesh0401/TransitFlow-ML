"""Normalize a local archive sample or perform one authenticated live fetch."""
import argparse
import json
import sys
from datetime import datetime, timezone
from .ingestion import read_archive
from .mta import fetch_positions


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    archive = sub.add_parser("archive")
    archive.add_argument("path")
    archive.add_argument("--route", required=True)
    archive.add_argument("--limit", type=int, default=10000)
    live = sub.add_parser("live-once")
    live.add_argument("--route", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "archive":
            items = read_archive(args.path, args.route, args.limit)
            mode = "REPLAY"
        else:
            items = fetch_positions(args.route)
            mode = "LIVE"
        count = 0
        for item in items:
            print(json.dumps(item.record(mode, datetime.now(timezone.utc)), allow_nan=False))
            count += 1
        if count == 0:
            print("No usable observations", file=sys.stderr)
            return 2
    except Exception as exc:
        # Never print exceptions containing upstream credential-bearing URLs.
        print(f"acquisition failed: {type(exc).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
