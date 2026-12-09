import unittest
from datetime import datetime,timezone,timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.features import movement_features
from transitflow.movement import build_examples

START=datetime(2026,10,7,12,tzinfo=timezone.utc)
def row(s,delay=5,trip="t"):
    t=START+timedelta(seconds=s)
    return Observation(VehicleEvent("fixture","v","M15",t,40.5+s*.00001,-73.5,trip),t+timedelta(seconds=delay))
class FeatureTests(unittest.TestCase):
    def test_training_serving_parity(self):
        rows=[row(s) for s in range(0,301,30)]
        x=build_examples(rows)[0]
        self.assertEqual(x.features,movement_features(rows[0],rows[1],x.asof))
    def test_future_availability_and_stale(self):
        with self.assertRaises(ValueError):
            movement_features(row(0),row(30,delay=50),START+timedelta(seconds=35))
        with self.assertRaises(ValueError):
            movement_features(row(0),row(30),START+timedelta(seconds=151))
    def test_trip_boundary(self):
        with self.assertRaises(ValueError):
            movement_features(row(0),row(30,trip="other"),START+timedelta(seconds=35))
