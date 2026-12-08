from datetime import date
import unittest
from transitflow.history import partition_url, select_partition

DAY = date(2026, 10, 6)


class HistoricalTests(unittest.TestCase):
    def test_partition_url(self):
        self.assertEqual(partition_url(DAY), "https://data.transitlab.nyc/v1/bus_vehicle_positions/year=2026/month=10/2026-10-06.parquet")

    def test_catalog_selection(self):
        info = {"tables": [{"name": "bus_vehicle_positions", "license": "CC BY 4.0", "files": [partition_url(DAY)]}]}
        self.assertEqual(select_partition(info, DAY), (partition_url(DAY), "CC BY 4.0"))
        with self.assertRaises(ValueError):
            select_partition(info, date(2026, 10, 7))

    def test_license_change_fails_closed(self):
        info = {"tables": [{"name": "bus_vehicle_positions", "license": "unknown", "files": [partition_url(DAY)]}]}
        with self.assertRaises(ValueError):
            select_partition(info, DAY)

    def test_documented_license_variants(self):
        for label in ("CC BY 4.0 for our processing. The underlying MTA feeds carry the MTA\x27s own data terms.", "CC-BY-4.0", "CC BY 4.0 (TransitLab processing); MTA feed terms apply",
                      "https://creativecommons.org/licenses/by/4.0/"):
            with self.subTest(label=label):
                info = {"tables": [{"name": "bus_vehicle_positions", "license": label, "files": [partition_url(DAY)]}]}
                self.assertEqual(select_partition(info, DAY)[1], label)

    def test_restrictive_or_unknown_labels_rejected(self):
        for label in ("CC BY-NC 4.0", "CC BY 4.0; MTA source; non-commercial", "MTA terms", None):
            with self.subTest(label=label):
                info = {"tables": [{"name": "bus_vehicle_positions", "license": label, "files": [partition_url(DAY)]}]}
                with self.assertRaisesRegex(ValueError, "review required"):
                    select_partition(info, DAY)
