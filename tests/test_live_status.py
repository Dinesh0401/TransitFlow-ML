import json
import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from transitflow.live_status import status
T=datetime(2026,12,8,16,tzinfo=timezone.utc)
class StatusTests(unittest.TestCase):
    def test_not_configured(self):
        self.assertEqual(status(None,T)["status"],"NOT_CONFIGURED")
    def test_recent_then_stale(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json"
            p.write_text(json.dumps({"mode":"LIVE_ORIGIN_SNAPSHOT","continuous_service":False,
                "capture_cutoff_utc":T.isoformat(),"audit_at_utc":T.isoformat(),"records":20,"trip_groups":10,"ready_at_capture":8}))
            a=status(p,T+timedelta(seconds=10))
            self.assertEqual(a["status"],"RECENT_SNAPSHOT")
            self.assertIsNone(a["current_ready"])
            self.assertFalse(a["continuous_service"])
            self.assertEqual(status(p,T+timedelta(seconds=121))["status"],"STALE_SNAPSHOT")
            self.assertEqual(status(p,T-timedelta(seconds=1))["status"],"UNAVAILABLE")
    def test_invalid_report(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json"
            p.write_text('{"mode":"LIVE","continuous_service":true}')
            self.assertEqual(status(p,T)["status"],"UNAVAILABLE")
