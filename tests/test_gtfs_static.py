import hashlib
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone
from zipfile import ZipFile
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.gtfs_static import audit

class ScheduleTests(unittest.TestCase):
    def fixture(self, folder):
        path = Path(folder)/"gtfs.zip"
        with ZipFile(path,"w") as z:
            z.writestr("feed_info.txt","feed_start_date,feed_end_date\n20261006,20261010\n")
            z.writestr("routes.txt","route_id,route_short_name\nr,M15\nother,B1\n")
            z.writestr("trips.txt","route_id,service_id,trip_id\nr,s,t\nother,s,b\nr,off,u\n")
            z.writestr("calendar_dates.txt","service_id,date,exception_type\ns,20261006,1\noff,20261006,2\ns,20261007,1\n")
        return path,hashlib.sha1(path.read_bytes(),usedforsecurity=False).hexdigest()
    def item(self,trip,day=6):
        ts=datetime(2026,10,day,12,tzinfo=timezone.utc)
        return Observation(VehicleEvent("test","v","M15",ts,40.5,-73.5,trip),ts)
    def test_exact_and_unmatched(self):
        with tempfile.TemporaryDirectory() as d:
            path,h=self.fixture(d)
            result=audit(path,h,"M15",[self.item("t"),self.item("x"),self.item("b"),self.item("u"),self.item(None),self.item("t",5)])
            self.assertEqual(result["audit"],dict(total=6,exact_trip_active_candidate=1,missing_trip_id=1,
                unmatched_trip_id=1,route_mismatch=1,inactive_service=1,ambiguous_service_date=0,outside_feed_span=1,explicit_start_date=0,invalid_start_date=0))
            self.assertFalse(result["label_generation_approved"])
    def test_ambiguous_overnight(self):
        with tempfile.TemporaryDirectory() as d:
            path,h=self.fixture(d)
            result=audit(path,h,"M15",[self.item("t",7)])
            self.assertEqual(result["audit"]["ambiguous_service_date"],1)
    def test_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            path,h=self.fixture(d)
            with self.assertRaisesRegex(ValueError,"hash mismatch"):
                audit(path,"0"*40,"M15",[])

    def test_provider_date_resolves_ambiguity(self):
        with tempfile.TemporaryDirectory() as d:
            path,h=self.fixture(d)
            ts=datetime(2026,10,7,12,tzinfo=timezone.utc)
            e=VehicleEvent("mta:gtfs-rt","v","M15",ts,40.5,-73.5,"t")
            a=Observation(e,ts,service_start_date="20261007")
            b=Observation(e,ts,service_start_date="20261005")
            c=Observation(e,ts,service_start_date="2026107")
            r=audit(path,h,"M15",[a,b,c])
            self.assertEqual(r["audit"]["exact_trip_active_candidate"],1)
            self.assertEqual(r["audit"]["explicit_start_date"],1)
            self.assertEqual(r["audit"]["invalid_start_date"],2)
            self.assertFalse(r["label_generation_approved"])
