import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime,timezone,timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.collector import run
from transitflow.mta import FeedError

T=datetime(2026,12,8,16,tzinfo=timezone.utc)
def observation(age=10):
    return Observation(VehicleEvent("mta:gtfs-rt","v","M15",T-timedelta(seconds=age),40.5,-73.5,"t"),T)
class CollectorTests(unittest.TestCase):
    def test_failure_recovery_and_cache_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"status.json"
            attempts=iter([[observation()],RuntimeError("private"),[observation()]])
            ids=[];waits=[];states=[]
            def fetch(route):
                value=next(attempts)
                if isinstance(value,Exception):raise value
                return value
            def mat(client,rid,records,now):
                ids.append(rid)
                return {"ready_at_capture":0}
            def wait(delay):
                waits.append(delay)
                states.append(json.loads(p.read_text())["state"])
                return False
            r=run(None,p,cycles=3,fetch=fetch,materializer=mat,clock=lambda:T,wait=wait)
            self.assertEqual((r["successes"],r["failures"]),(2,1))
            self.assertEqual(waits,[60,120])
            self.assertEqual(states,["HEALTHY","DEGRADED"])
            self.assertNotEqual(ids[0],ids[1])
            self.assertEqual(r["state"],"STOPPED")
            self.assertNotIn("private",p.read_text())
    def test_auth_failure_stops(self):
        with tempfile.TemporaryDirectory() as d:
            def fetch(route):raise FeedError("MTA HTTP status 403")
            r=run(None,Path(d)/"status.json",fetch=fetch,clock=lambda:T,wait=lambda x:self.fail("auth retry"))
            self.assertEqual(r["state"],"AUTH_FAILED")
            self.assertEqual(r["attempts"],1)
    def test_no_fresh_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            r=run(None,Path(d)/"status.json",cycles=1,fetch=lambda r:[observation(121)],
                  materializer=lambda *a:self.fail("stale materialization"),clock=lambda:T)
            self.assertEqual(r["failures"],1)
            self.assertIsNone(r["last_success"])
    def test_interval_validation(self):
        with self.assertRaises(ValueError):
            run(None,"unused",interval=1)
