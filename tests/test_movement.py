import unittest
from datetime import datetime, timezone, timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.movement import build_examples, temporal_split, Example

START=datetime(2026,10,6,12,tzinfo=timezone.utc)

def observation(sec, delay=5, lat=None):
    t=START+timedelta(seconds=sec)
    e=VehicleEvent("test","v","M15",t,40.5+sec*.00001 if lat is None else lat,-73.5,"trip")
    return Observation(e,t+timedelta(seconds=delay))

class MovementTests(unittest.TestCase):
    def test_asof_and_future_target(self):
        rows=[observation(s) for s in range(0,301,30)]
        result=build_examples(reversed(rows))
        self.assertTrue(result)
        self.assertEqual(result[0].asof,START+timedelta(seconds=35))
        self.assertGreaterEqual((result[0].label_available-result[0].asof).total_seconds(),60)
        self.assertEqual(result[0].features[3],5)
    def test_future_mutation_does_not_change_earlier_features(self):
        rows=[observation(s) for s in range(0,301,30)]
        before=build_examples(rows)[0]
        after=build_examples([*rows,observation(30,delay=300,lat=40.501)])[0]
        self.assertEqual(before.features,after.features)
    def test_purged_chronological_split(self):
        rows=[Example(START+timedelta(seconds=i),START+timedelta(seconds=i+2),1,(),1) for i in range(200)]
        train,val,test=temporal_split(rows)
        self.assertLess(max(r.label_available for r in train),val[0].asof)
        self.assertLess(max(r.label_available for r in val),test[0].asof)
    def test_insufficient_data(self):
        with self.assertRaises(ValueError):
            temporal_split([])
