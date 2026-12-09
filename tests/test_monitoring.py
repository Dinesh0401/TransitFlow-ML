import unittest
from datetime import datetime,timezone,timedelta
from transitflow.monitoring import Prediction, Outcome, summarize
T=datetime(2026,10,14,12,tzinfo=timezone.utc)
def pred(i="a",version="v1"):
    return Prediction(i,version,T,100,50,150)
def out(i="a",actual=100,delay=120,horizon=75):
    return Outcome(i,T+timedelta(seconds=horizon),T+timedelta(seconds=delay),actual)
class MonitoringTests(unittest.TestCase):
    def test_future_labels_excluded(self):
        r=summarize([pred()],[out()],asof=T+timedelta(seconds=90),model_version="v1",min_labels=1)
        self.assertEqual(r["status"],"INSUFFICIENT_LABELS")
        self.assertEqual(r["unmatched_predictions"],1)
        self.assertIsNone(r["mae_m"])
    def test_version_scope_and_deduplication(self):
        r=summarize([pred(),pred(),pred("b","v2")],[out(),out(delay=140),out("b")],
                    asof=T+timedelta(seconds=150),model_version="v1",min_labels=1)
        self.assertEqual(r["matched_labels"],1)
        self.assertEqual(r["predictions"],1)
        self.assertEqual(r["status"],"WITHIN_THRESHOLDS")
    def test_degradation_only_requests_review(self):
        r=summarize([pred()],[out(actual=500)],asof=T+timedelta(seconds=150),model_version="v1",min_labels=1)
        self.assertEqual(r["status"],"DEGRADATION_SIGNAL")
        self.assertTrue(r["review_requested"])
        self.assertFalse(r["retrain_triggered"])
        self.assertFalse(r["promotion"])
    def test_conflicting_labels_and_horizon_rejected(self):
        for labels in ([out(),out(actual=200)],[out(horizon=50)]):
            with self.assertRaises(ValueError):
                summarize([pred()],labels,asof=T+timedelta(seconds=150),model_version="v1",min_labels=1)
    def test_insufficient_labels_precede_thresholds(self):
        r=summarize([pred()],[out(actual=500)],asof=T+timedelta(seconds=150),model_version="v1")
        self.assertEqual(r["status"],"INSUFFICIENT_LABELS")
        self.assertFalse(r["review_requested"])
