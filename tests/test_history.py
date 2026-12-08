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
