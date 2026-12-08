import unittest
from datetime import datetime,timezone,timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.movement import build_examples
from transitflow.robustness import conformal_radius, intervals, interval_metrics

START=datetime(2026,10,14,12,tzinfo=timezone.utc)
def fixture():
    return [Observation(VehicleEvent("fixture","v","M15",START+timedelta(seconds=s),40.5+s*.00001,-73.5,"t"),
                        START+timedelta(seconds=s+5)) for s in range(0,601,30)]
class RobustnessTests(unittest.TestCase):
    def test_delay_changes_age_and_prediction_time(self):
        clean=build_examples(fixture())
        delayed=build_examples(fixture(),delay_seconds=30)
        self.assertTrue(delayed)
        self.assertEqual(delayed[0].features[3],35)
        self.assertEqual(delayed[0].asof-clean[0].asof,timedelta(seconds=30))
    def test_stale_gate(self):
        self.assertEqual(build_examples(fixture(),delay_seconds=180),[])
    def test_dropout_deterministic(self):
        self.assertEqual(build_examples(fixture(),drop_percent=20),build_examples(reversed(fixture()),drop_percent=20))
    def test_calibration_and_crossed_quantiles(self):
        self.assertEqual(conformal_radius(list(range(10))),9)
        self.assertEqual(intervals([4],[2],3),[(0,7)])
        self.assertEqual(interval_metrics([5,9],[(0,7),(0,7)])["empirical_coverage"],.5)
