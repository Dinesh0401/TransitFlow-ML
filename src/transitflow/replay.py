"""Deterministic offline replay. Not a live feed or durable stream processor."""
import argparse
import json
import sys
from .events import VehicleEvent


def replay(lines):
    """Deduplicate exact normalized observations within one bounded input file."""
    seen = set()
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = VehicleEvent.from_record(json.loads(line))
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            raise ValueError(f"invalid record at line {number}") from exc
        if event.event_id in seen:
            continue
        seen.add(event.event_id)
        yield {**event.record(), "event_id": event.event_id, "mode": "REPLAY"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="normalized UTF-8 JSONL file (bounded size)")
    args = parser.parse_args(argv)
    try:
        with open(args.input, encoding="utf-8") as source:
            for row in replay(source):
                print(json.dumps(row, allow_nan=False))
    except (OSError, ValueError) as exc:
        print(f"replay failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
