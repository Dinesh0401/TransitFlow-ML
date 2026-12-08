import unittest
from datetime import datetime, timezone, timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.trajectory import prepare, distance_m

START = datetime(2026, 10, 6, tzinfo=timezone.utc)


def obs(seconds, lat=40.5, trip="t", delay=5):
    at = START + timedelta(seconds=seconds)
    return Observation(VehicleEvent("test", "v", "M15", at, lat, -73.5, trip),
                       at + timedelta(seconds=delay))


class TrajectoryTests(unittest.TestCase):
    def test_haversine(self):
        self.assertAlmostEqual(distance_m(obs(0).event, obs(60, 40.501).event), 111.2, places=0)

    def test_order_and_dedup(self):
        segments, stats = prepare([obs(60, 40.501), obs(0, delay=20), obs(0, delay=5)])
        self.assertEqual(stats["duplicates"], 1)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].previous.available_at, START + timedelta(seconds=5))

    def test_gap_and_speed(self):
        segments, stats = prepare([obs(0), obs(600), obs(601, 41.0)])
        self.assertEqual(stats["gaps"], 1)
        self.assertEqual(stats["implausible_speed"], 1)
        self.assertEqual(segments, [])

    def test_conflict_breaks_trajectory(self):
        segments, stats = prepare([obs(0), obs(60), obs(60, 40.501), obs(120)])
        self.assertEqual(stats["conflicts"], 1)
        self.assertEqual(segments, [])

    def test_missing_trip_and_budget(self):
        _, stats = prepare([obs(0, trip=None)])
        self.assertEqual(stats["missing_trip"], 1)
        with self.assertRaisesRegex(ValueError, "budget"):
            prepare([obs(0), obs(60)], max_rows=1)
