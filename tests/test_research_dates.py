import unittest
from datetime import date
from transitflow.history import partition_url
from transitflow.research_dates import select_days
class ResearchDatesTests(unittest.TestCase):
    def fixture(self,days):
        return {"tables":[{"name":"bus_vehicle_positions","license":"CC BY 4.0","files":[partition_url(date.fromisoformat(d)) for d in days]}]}
    def test_catalog_only_sorted_unique(self):
        info=self.fixture(["2026-11-01","2026-10-27","2026-10-29","2026-10-29","2026-10-30","2026-11-02"])
        self.assertEqual(select_days(info,date(2026,10,27),date(2026,11,15)),("2026-10-27","2026-10-29","2026-10-30","2026-11-01"))
    def test_missing_dates_fail_closed(self):
        with self.assertRaisesRegex(ValueError,"need four"):
            select_days(self.fixture(["2026-10-26","2026-11-01"]),date(2026,10,27),date(2026,11,15))
