import unittest
from transitflow.arrival_multiday import DAYS,summarize
class MultidayTests(unittest.TestCase):
    def fixture(self):
        return [{"partition_date":day,"verified_arrival_labels":False,"production_promotion":False,
                 "radius_sensitivity":[{"radius_m":r,"candidate_brackets":i+1,
                   "counts":{"segments":10},"median_bracket_seconds":30,"max_bracket_seconds":60} for r in (20,30,40)]}
                for i,day in enumerate(DAYS)]
    def test_fixed_dates_and_daily_rates(self):
        result=summarize(self.fixture())
        self.assertEqual(result["radius_sensitivity"][1]["sum_daily_candidates_not_globally_deduplicated"],6)
        self.assertEqual(result["radius_sensitivity"][1]["min_daily_candidate_rate"],.1)
        self.assertFalse(result["fresh_model_calibration"])
    def test_reject_missing_day(self):
        with self.assertRaises(ValueError):summarize(self.fixture()[:-1])
    def test_reject_promotion(self):
        rows=self.fixture()
        rows[0]["production_promotion"]=True
        with self.assertRaises(ValueError):summarize(rows)
