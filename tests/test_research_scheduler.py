import tempfile
import unittest
from datetime import date
from pathlib import Path
from transitflow.history import partition_url
from transitflow.research_scheduler import reserve
class ReservationTests(unittest.TestCase):
    def catalog(self,days):
        return {"tables":[{"name":"bus_vehicle_positions","files":[partition_url(date(2026,12,d)) for d in days]}]}
    def test_persistent_nonreuse(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"research.db"
            a=reserve(db,self.catalog(range(7,18)),reason="fresh test",today=date(2026,12,18))
            self.assertEqual(a["plan"]["roles"]["train"],"2026-12-09")
            b=reserve(db,self.catalog(range(7,18)),reason="fresh test",today=date(2026,12,18))
            self.assertEqual(b["plan"]["roles"]["train"],"2026-12-13")
            c=reserve(db,self.catalog(range(7,18)),reason="fresh test",today=date(2026,12,18))
            self.assertEqual(c["status"],"WAITING_FOR_FRESH_DATA")
    def test_reserved_and_future_days_excluded(self):
        with tempfile.TemporaryDirectory() as d:
            r=reserve(Path(d)/"db",self.catalog([1,8,9,10,11,12]),reason="test",today=date(2026,12,12))
            self.assertEqual(r["available_days"],3)
            self.assertFalse(r["production_promotion"])
