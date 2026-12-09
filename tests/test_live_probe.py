import unittest
from datetime import datetime,timezone,timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.live_probe import summarize
T=datetime(2026,12,8,15,tzinfo=timezone.utc)
def obs(v,age,route="M15"):
    return Observation(VehicleEvent("fixture",v,route,T-timedelta(seconds=age),40.5,-73.5,"t"),T)
class ProbeTests(unittest.TestCase):
    def test_freshness_and_scope(self):
        r=summarize([obs("v1",30),obs("v2",121),obs("v3",60,"M1")],T)
        self.assertEqual(r["fresh_observations"],2)
        self.assertEqual(r["stale_observations"],1)
        self.assertEqual(r["m15_fresh"],1)
        self.assertEqual(r["unique_vehicles"],3)
        self.assertFalse(r["production_model_loaded"])
        self.assertNotIn("v1",str(r))
    def test_empty_is_not_live_success(self):
        self.assertEqual(summarize([],T)["status"],"NO_FRESH_OBSERVATIONS")
