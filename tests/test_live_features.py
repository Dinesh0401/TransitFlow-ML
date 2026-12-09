import unittest
from datetime import datetime,timezone,timedelta
from transitflow.feature_store import LiveOriginFeatureStore,ReplayFeatureStore,transition
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
T=datetime(2026,12,8,15,tzinfo=timezone.utc)
class LiveFeatureTests(unittest.TestCase):
    def test_namespace_and_source(self):
        live=LiveOriginFeatureStore(None,"test")
        replay=ReplayFeatureStore(None,"test")
        event=VehicleEvent("mta:gtfs-rt","v","M15",T,40.5,-73.5,"t")
        self.assertNotEqual(live.key(event),replay.key(event))
        bad=Observation(VehicleEvent("fixture","v","M15",T,40.5,-73.5,"t"),T)
        with self.assertRaises(ValueError):
            live.put(bad)
    def test_live_mode_preserved(self):
        event=VehicleEvent("mta:gtfs-rt","v","M15",T,40.5,-73.5,"t")
        state,status=transition(None,Observation(event,T+timedelta(seconds=10)),mode="LIVE")
        self.assertEqual(state["current"]["mode"],"LIVE")
        self.assertEqual(status,"WARMUP")
