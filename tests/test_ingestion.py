import os
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
from transitflow.ingestion import archive_observation, read_archive, decode_gtfs
from transitflow.mta import fetch_positions, FeedError

UTC = datetime(2026, 10, 6, 12, tzinfo=timezone.utc)
ROW = dict(row_id="r", source="collector", event="changed", vehicle_id="v",
           route_id="M15", trip_id="t", vehicle_ts=UTC.replace(tzinfo=None),
           observed_at=(UTC + timedelta(seconds=30)).replace(tzinfo=None), lat=40.5, lon=-73.5)


class AcquisitionTests(unittest.TestCase):
    def test_archive_timestamps_and_mode(self):
        obj = archive_observation(ROW)
        self.assertEqual(obj.event.observed_at, UTC)
        self.assertEqual(obj.available_at, UTC + timedelta(seconds=30))
        self.assertEqual(obj.record("REPLAY")["mode"], "REPLAY")

    def test_removed_is_not_position(self):
        self.assertIsNone(archive_observation({**ROW, "event": "removed"}))

    def test_future_observation_is_rejected(self):
        with self.assertRaises(ValueError):
            archive_observation({**ROW, "observed_at": UTC - timedelta(seconds=1)})

    def test_stale_freshness(self):
        obj = archive_observation(ROW)
        self.assertEqual(obj.record("LIVE", UTC + timedelta(seconds=30))["freshness"], "FRESH")
        self.assertEqual(obj.record("LIVE", UTC + timedelta(seconds=121))["freshness"], "STALE")

    def test_missing_key_fails_without_network(self):
        with patch.dict(os.environ, {"MTA_BUS_API_KEY": ""}):
            with self.assertRaises(FeedError):
                fetch_positions()

    def test_parquet_route_limit(self):
        import pyarrow as pa
        import pyarrow.parquet as pq
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.parquet"
            pq.write_table(pa.Table.from_pylist([{**ROW, "route_id": "B1"}, ROW,
                         {**ROW, "event": "removed"}, {**ROW, "row_id": "r2"}]), path)
            self.assertEqual(len(list(read_archive(path, "M15", 1))), 1)
            self.assertEqual(len(list(read_archive(path, "M15", 10))), 2)

    def test_gtfs_protobuf(self):
        from google.transit import gtfs_realtime_pb2 as pb
        feed = pb.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        entity = feed.entity.add()
        entity.id = "e"
        v = entity.vehicle
        v.timestamp = int(UTC.timestamp())
        v.vehicle.id = "v"
        v.trip.route_id = "M15"
        v.trip.trip_id = "t"
        v.trip.start_date = "20261006"
        v.position.latitude = 40.5
        v.position.longitude = -73.5
        result = list(decode_gtfs(feed.SerializeToString(), UTC + timedelta(seconds=5), "M15"))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].event.observed_at, UTC)
        self.assertEqual(result[0].service_start_date,'20261006')
        self.assertNotIn('service_start_date',result[0].record('REPLAY'))
        self.assertEqual(list(decode_gtfs(feed.SerializeToString(), UTC, "B1")), [])
        v.ClearField("timestamp")
        self.assertEqual(list(decode_gtfs(feed.SerializeToString(), UTC)), [])
