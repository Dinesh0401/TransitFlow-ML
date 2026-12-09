import unittest
import tempfile
import json
from pathlib import Path
from datetime import datetime,timezone,timedelta
from transitflow.collector_status import status
T=datetime(2026,12,8,16,tzinfo=timezone.utc)
class CollectorStatusTests(unittest.TestCase):
    def test_heartbeat_stales_and_stopped_remains_stopped(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json"
            row={"mode":"LOCAL_COLLECTOR","state":"HEALTHY","heartbeat_utc":T.isoformat(),"attempts":1,"successes":1,"failures":0,"consecutive_failures":0,"last_success":None}
            p.write_text(json.dumps(row))
            self.assertEqual(status(p,T)["status"],"HEALTHY")
            self.assertEqual(status(p,T+timedelta(seconds=121))["status"],"HEARTBEAT_STALE")
            row["state"]="STOPPED";p.write_text(json.dumps(row))
            self.assertEqual(status(p,T+timedelta(seconds=121))["status"],"STOPPED")
            self.assertFalse(status(p,T)["process_liveness_verified"])
    def test_unconfigured(self):
        self.assertEqual(status(None,T)["status"],"NOT_CONFIGURED")
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json";p.write_text("{}")
            self.assertEqual(status(p,T)["status"],"UNAVAILABLE")
