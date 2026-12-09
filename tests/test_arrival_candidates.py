import unittest
from datetime import date,datetime,timedelta,timezone
from types import SimpleNamespace
from transitflow.arrival_candidates import candidates
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.trajectory import prepare

class CandidateTests(unittest.TestCase):
    def fixture(self):
        d=date(2026,10,6)
        return d,(d,d+timedelta(days=1),{"t":"s"},{"stop":SimpleNamespace(latitude=40.0,longitude=-73.0)},{("t",1):"stop"})
    def segments(self,points):
        t=datetime(2026,10,6,12,tzinfo=timezone.utc)
        items=[]
        for i,lat in enumerate(points):
            ts=t+timedelta(seconds=30*i)
            items.append(Observation(VehicleEvent("transitlab:archive","v","M15",ts,lat,-73.0,"t"),ts))
        return prepare(items,max_gap_seconds=120)[0]
    def test_clear_entry(self):
        d,index=self.fixture()
        r=candidates(self.segments([40.001,40.0001]),index,lambda day:{"s"})
        self.assertEqual(r["candidate_brackets"],1)
        self.assertEqual(r["median_bracket_seconds"],30)
    def test_no_clear_entry(self):
        d,index=self.fixture()
        r=candidates(self.segments([40.0004,40.0001]),index,lambda day:{"s"})
        self.assertEqual(r["candidate_brackets"],0)
    def test_repeated_entry_rejected(self):
        d,index=self.fixture()
        r=candidates(self.segments([40.001,40.0001,40.001,40.0001]),index,lambda day:{"s"})
        self.assertEqual(r["candidate_brackets"],0)
        self.assertEqual(r["counts"]["repeat_entry_rejected"],2)
    def test_ambiguous_stop(self):
        d,index=self.fixture()
        index[-1][("t",2)]="stop"
        self.assertEqual(candidates(self.segments([40.001,40.0001]),index,lambda day:{"s"})["candidate_brackets"],0)
    def test_ambiguous_service_day(self):
        d,index=self.fixture()
        index=(d-timedelta(days=1),*index[1:])
        r=candidates(self.segments([40.001,40.0001]),index,lambda day:{"s"})
        self.assertEqual(r["counts"]["ambiguous_service_day"],1)
        self.assertEqual(r["candidate_brackets"],0)
