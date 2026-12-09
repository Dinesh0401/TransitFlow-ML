import unittest
from datetime import date
from transitflow.calibration_preflight import preview
from transitflow.history import partition_url
class PreviewTests(unittest.TestCase):
    def test_completed_only(self):
        info={"tables":[{"name":"bus_vehicle_positions","files":[partition_url(date(2026,12,d)) for d in range(7,14)]}]}
        r=preview(info,date(2026,12,9))
        self.assertEqual(r["completed_catalog_days"],[])
        self.assertFalse(r["model_trained"])
        r=preview(info,date(2026,12,13))
        self.assertEqual(len(r["completed_catalog_days"]),4)
        self.assertFalse(r["reservation_created"])
