import json
import unittest
from transitflow.events import VehicleEvent
from transitflow.replay import replay

ROW = dict(source="synthetic-test", vehicle_id="v1", route_id="r1",
           observed_at="2026-01-01T00:00:00Z", latitude=40.5, longitude=-73.5)


class EventTests(unittest.TestCase):
    def test_timezone_normalization(self):
        a = VehicleEvent.from_record(ROW)
        b = VehicleEvent.from_record({**ROW, "observed_at": "2025-12-31T19:00:00-05:00"})
        self.assertEqual(a.event_id, b.event_id)

    def test_invalid_values(self):
        for changes in ({"latitude": 91}, {"longitude": float("nan")}, {"latitude": True},
                        {"vehicle_id": ""}, {"observed_at": "2026-01-01T00:00:00"}, {"trip_id": 1}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                VehicleEvent.from_record({**ROW, **changes})

    def test_distinct_observations(self):
        a = VehicleEvent.from_record(ROW)
        b = VehicleEvent.from_record({**ROW, "latitude": 40.6})
        self.assertNotEqual(a.event_id, b.event_id)

    def test_replay_deduplicates_and_labels(self):
        line = json.dumps({**ROW, "mode": "LIVE"})
        result = list(replay([line, line, json.dumps({**ROW, "latitude": 40.6})]))
        self.assertEqual(len(result), 2)
        self.assertTrue(all(row["mode"] == "REPLAY" for row in result))
        self.assertEqual(result[0]["source"], "synthetic-test")

    def test_invalid_line_is_explicit(self):
        with self.assertRaisesRegex(ValueError, "line 2"):
            list(replay([json.dumps(ROW), "{}"]))

    def test_numeric_identity(self):
        self.assertEqual(VehicleEvent.from_record({**ROW, "latitude": 0}).event_id,
                         VehicleEvent.from_record({**ROW, "latitude": -0.0}).event_id)
