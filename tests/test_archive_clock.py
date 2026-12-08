import unittest
import tempfile
from pathlib import Path
from datetime import datetime,timezone,timedelta
from transitflow.ingestion import read_archive
class ArchiveClockTests(unittest.TestCase):
    def fixture(self,folder,good_count):
        import pyarrow as pa
        import pyarrow.parquet as pq
        t=datetime(2026,10,19,12,tzinfo=timezone.utc)
        row=dict(row_id="r",event="changed",source="collector",vehicle_id="v",route_id="M15",trip_id="t",vehicle_ts=t,observed_at=t+timedelta(seconds=2),lat=40.5,lon=-73.5)
        path=Path(folder)/"archive.parquet"
        pq.write_table(pa.Table.from_pylist([{**row,"observed_at":t-timedelta(seconds=1)},*[row]*good_count]),path)
        return path
    def test_strict_default_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"vehicle timestamp"):
                list(read_archive(self.fixture(d,100),"M15"))
    def test_explicit_quarantine_counts(self):
        with tempfile.TemporaryDirectory() as d:
            audit={}
            self.assertEqual(len(list(read_archive(self.fixture(d,100),"M15",clock_audit=audit))),100)
            self.assertEqual(audit,{"accepted":100,"clock_rejected":1})
    def test_rejection_rate_gate(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"rejection rate"):
                list(read_archive(self.fixture(d,10),"M15",clock_audit={}))
