import unittest
from transitflow.arrival_validation import evaluate
from transitflow.arrival_evidence import evidence
class ValidationTests(unittest.TestCase):
    def test_comparison(self):
        p=[{"id":"a","lower_utc":"2026-12-09T00:00:00Z","upper_utc":"2026-12-09T00:00:30Z"}]
        r=[{"id":"a","arrival_utc":"2026-12-09T00:00:10Z","reference_source":"independent_observer","uncertainty_seconds":2}]
        x=evaluate(p,r)
        self.assertEqual(x["midpoint_mae_seconds"],5)
        self.assertEqual(x["reference_point_coverage"],1)
        self.assertFalse(x["independent_provenance_verified"])
        with self.assertRaises(ValueError):evaluate(p+p,r)
        r[0]["reference_source"]="gps_proxy"
        with self.assertRaises(ValueError):evaluate(p,r)
    def test_empty(self):
        self.assertEqual(evaluate([],[])["status"],"NO_MATCHED_REFERENCE")
    def test_evidence_keeps_zero_days(self):
        x=evidence()
        self.assertEqual([d["candidates"] for d in x["days"]],[765,0,0,14])
        self.assertFalse(x["verified_arrival_labels"])
