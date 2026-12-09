import unittest
from datetime import datetime,timezone,timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.feature_store import transition,group_key

T=datetime(2026,10,6,12,tzinfo=timezone.utc)
def item(seconds,lat=40.5,delay=5,trip="t"):
    t=T+timedelta(seconds=seconds)
    return Observation(VehicleEvent("test","v","M15",t,lat,-73.5,trip),t+timedelta(seconds=delay))
class StoreTests(unittest.TestCase):
    def test_pair_and_duplicate(self):
        a,status=transition(None,item(0))
        self.assertEqual(status,"WARMUP")
        b,status=transition(a,item(30,40.501))
        self.assertEqual(status,"UPDATED")
        c,status=transition(b,item(30,40.501,delay=10))
        self.assertEqual(status,"DUPLICATE")
        self.assertEqual(c["current"],b["current"])
        self.assertEqual(c["last_available_at"],item(30,40.501,delay=10).available_at.isoformat())
    def test_conflict_resets_pair(self):
        a,_=transition(None,item(0))
        b,_=transition(a,item(30))
        c,status=transition(b,item(30,40.501,delay=10))
        self.assertEqual(status,"CONFLICT_OR_LATE")
        self.assertTrue(c["invalid"])
        d,status=transition(c,item(60))
        self.assertEqual(status,"WARMUP")
        self.assertIsNone(d["previous"])
        _,status=transition(d,item(90))
        self.assertEqual(status,"UPDATED")
    def test_late_event_invalidates(self):
        a,_=transition(None,item(30))
        b,status=transition(a,item(0,delay=40))
        self.assertEqual(status,"CONFLICT_OR_LATE")
        self.assertTrue(b["invalid"])
    def test_availability_order(self):
        a,_=transition(None,item(0,delay=60))
        with self.assertRaisesRegex(ValueError,"availability order"):
            transition(a,item(30))
    def test_missing_or_mismatched_trip(self):
        with self.assertRaises(ValueError):
            transition(None,item(0,trip=None))
        a,_=transition(None,item(0))
        with self.assertRaises(ValueError):
            transition(a,item(30,trip="other"))

    def test_late_conflict_does_not_rewind_cutoff(self):
        a,_=transition(None,item(30))
        b,_=transition(a,item(0,delay=100))
        with self.assertRaises(ValueError):
            transition(b,item(60))
