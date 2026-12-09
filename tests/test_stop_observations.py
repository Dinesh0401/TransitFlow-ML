import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from datetime import datetime,timezone,timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.stop_observations import audit_snapshots
class StopTests(unittest.TestCase):
    def fixture(self,d):
        p=Path(d)/"feed.zip"
        with ZipFile(p,"w") as z:
            z.writestr("feed_info.txt","feed_start_date,feed_end_date\n20261201,20261231\n")
            z.writestr("routes.txt","route_id,route_short_name\nr,M15\n")
            z.writestr("trips.txt","route_id,service_id,trip_id\nr,s,t\n")
            z.writestr("calendar_dates.txt","service_id,date,exception_type\ns,20261208,1\n")
            z.writestr("stops.txt","stop_id,stop_lat,stop_lon\na,40.5,-73.5\n")
            z.writestr("stop_times.txt","trip_id,stop_sequence,stop_id\nt,2,a\n")
        return p
    def item(self,seconds,status,stop="a",lat=40.5):
        t=datetime(2026,12,8,12,tzinfo=timezone.utc)+timedelta(seconds=seconds)
        return Observation(VehicleEvent("mta:gtfs-rt","v","M15",t,lat,-73.5,"t"),t+timedelta(seconds=5),
                           service_start_date="20261208",stop_id=stop,stop_sequence=2,stop_status=status)
    def test_proxy_bracket_not_label(self):
        with tempfile.TemporaryDirectory() as d:
            r=audit_snapshots(self.fixture(d),[[self.item(0,"IN_TRANSIT_TO")],[self.item(60,"STOPPED_AT")]])
            self.assertEqual(r["candidate_arrival_brackets"],1)
            self.assertEqual(r["mean_bracket_seconds"],60)
            self.assertFalse(r["verified_arrival_labels"])
    def test_wrong_stop_far_and_stale_gap(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d)
            for b in (self.item(60,"STOPPED_AT","wrong"),self.item(60,"STOPPED_AT",lat=40.6),self.item(180,"STOPPED_AT")):
                r=audit_snapshots(p,[[self.item(0,"INCOMING_AT")],[b]])
                self.assertEqual(r["candidate_arrival_brackets"],0)
