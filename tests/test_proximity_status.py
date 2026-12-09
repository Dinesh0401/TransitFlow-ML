import json
import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from transitflow.proximity_status import status
T=datetime(2026,12,9,2,tzinfo=timezone.utc)
class ProximityStatusTests(unittest.TestCase):
    def sample(self):
        return {"mode":"SIRI_PROXIMITY_AUDIT","audited_at_utc":T.isoformat(),
            "verified_arrival_labels":False,"production_promotion":False,
            "counts":{"activities":14,"fresh_route_stop_proximity":12,"provider_at_stop_proximity":2,"excluded_progress_status":2},
            "raw_private_field":"not returned"}
    def test_recent_stale_and_whitelist(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json";p.write_text(json.dumps(self.sample()))
            a=status(p,T)
            self.assertEqual(a["status"],"RECENT_AUDIT")
            self.assertNotIn("raw_private_field",a)
            self.assertFalse(a["verified_arrival_labels"])
            self.assertEqual(status(p,T+timedelta(seconds=121))["status"],"STALE_AUDIT")
            self.assertEqual(status(p,T-timedelta(seconds=1))["status"],"UNAVAILABLE")
    def test_inconsistent_and_unconfigured(self):
        self.assertEqual(status(None,T)["status"],"NOT_CONFIGURED")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json";r=self.sample();r["counts"]["activities"]=3
            p.write_text(json.dumps(r))
            self.assertEqual(status(p,T)["status"],"UNAVAILABLE")
