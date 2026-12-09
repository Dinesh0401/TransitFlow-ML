import unittest
from datetime import datetime,timedelta,timezone
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.movement import build_examples
T=datetime(2026,10,19,12,tzinfo=timezone.utc)
def row(s,lat=None,delay=5):
    t=T+timedelta(seconds=s)
    return Observation(VehicleEvent("fixture","v","M15",t,40.5+s*.00001 if lat is None else lat,-73.5,"t"),t+timedelta(seconds=delay))
class SequenceTests(unittest.TestCase):
    def test_sequence_matches_latest_features(self):
        data=[row(s) for s in range(0,601,30)]
        examples=build_examples(data,include_sequence=True)
        self.assertTrue(examples)
        self.assertEqual(len(examples[0].sequence),4)
        self.assertEqual(examples[0].sequence[-1],examples[0].features)
        self.assertEqual(examples[0].asof,T+timedelta(seconds=125))
    def test_future_observation_cannot_change_earlier_history(self):
        data=[row(s) for s in range(0,601,30)]
        a=build_examples(data,include_sequence=True)[0]
        b=build_examples([*data,row(30,lat=40.501,delay=400)],include_sequence=True)[0]
        self.assertEqual(a.asof,b.asof)
        self.assertEqual(a.sequence,b.sequence)
    def test_insufficient_history(self):
        self.assertEqual(build_examples([row(0),row(30),row(120)],include_sequence=True),[])
