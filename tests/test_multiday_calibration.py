import unittest
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from transitflow.multiday_calibration import chronological
from transitflow.fault_aware import MODERATE
class ChronologyTests(unittest.TestCase):
    def fixture(self):
        t=datetime(2026,11,1,tzinfo=timezone.utc)
        return [{name:[SimpleNamespace(asof=t+timedelta(days=i,seconds=j),label_available=t+timedelta(days=i,seconds=j+90)) for j in range(1001)] for name in MODERATE} for i in range(10)]
    def test_separate_days(self):
        self.assertEqual(len(chronological(self.fixture())),10)
    def test_overlap_rejected(self):
        g=self.fixture()
        g[1]=g[0]
        with self.assertRaisesRegex(ValueError,"overlap"):
            chronological(g)
    def test_missing_role_rejected(self):
        with self.assertRaises(ValueError):chronological(self.fixture()[:9])
