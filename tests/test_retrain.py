import unittest
from datetime import date
from transitflow.retrain import plan

DAYS=["2026-10-27","2026-10-28","2026-10-29","2026-10-30"]
class RetrainTests(unittest.TestCase):
    def test_fresh_ordered_plan_is_research_only(self):
        r=plan(DAYS,reason="review undercoverage",today=date(2026,12,8))
        self.assertEqual(r["roles"]["test"],DAYS[-1])
        self.assertFalse(r["production_promotion"])
        self.assertTrue(r["independent_review_required"])
    def test_consumed_dates_rejected(self):
        with self.assertRaises(ValueError):
            plan(["2026-10-26",*DAYS[1:]],reason="review",today=date(2026,12,8))
    def test_unordered_and_duplicate_dates_rejected(self):
        for days in (list(reversed(DAYS)),[DAYS[0]]*4):
            with self.assertRaises(ValueError):
                plan(days,reason="review",today=date(2026,12,8))
    def test_future_and_empty_reason_rejected(self):
        with self.assertRaises(ValueError):
            plan(DAYS,reason="review",today=date(2026,10,30))
        with self.assertRaises(ValueError):
            plan(DAYS,reason=" ",today=date(2026,12,8))
