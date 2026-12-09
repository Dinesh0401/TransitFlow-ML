import json
import tempfile
import unittest
from pathlib import Path
from transitflow.promotion import decide
from transitflow.audit_candidate import audit

def report():
    clean={"eligible_examples":1200,"point":{"mae_m":100},"median":{"mae_m":150},
           "quantile_conformal":{"empirical_coverage":.91,"mean_width_m":500,"test_rows":1200}}
    faults={name:{"eligible_examples":1000,"relative_eligible_count":1000/1200,
                 "point":{"mae_m":120},
                 "quantile_conformal":{"empirical_coverage":.91,"mean_width_m":550,"test_rows":1000}}
            for name in ("delay_30s","drop_20pct","combined")}
    return {"mode":"REPLAY","task":"retrospective GPS displacement, NOT stop ETA",
            "scenarios":{"clean":clean,**faults,"delay_180s":{"eligible_examples":0,"status":"NO_ELIGIBLE_PREDICTIONS"}}}

class GateTests(unittest.TestCase):
    def test_eligible_is_not_production(self):
        decision=decide(report())
        self.assertEqual(decision["decision"],"RESEARCH_ELIGIBLE")
        self.assertFalse(decision["production_promotion"])
    def test_undercoverage_blocks(self):
        r=report();r["scenarios"]["clean"]["quantile_conformal"]["empirical_coverage"]=.8725
        self.assertIn("clean_coverage",decide(r)["failed_checks"])
    def test_invalid_or_missing_blocks(self):
        for r in ({}, {"mode":"REPLAY"}, {"mode":"LIVE","task":"x"}):
            self.assertFalse(decide(r)["research_candidate_eligible"])
        r=report();r["scenarios"]["clean"]["point"]["mae_m"]=float("nan")
        self.assertFalse(decide(r)["research_candidate_eligible"])
    def test_stale_gate(self):
        r=report();r["scenarios"]["delay_180s"]["eligible_examples"]=1
        self.assertIn("stale_rejected",decide(r)["failed_checks"])
    def test_fault_ratio_and_coverage_gate(self):
        r=report();r["scenarios"]["combined"]["relative_eligible_count"]=.9
        r["scenarios"]["combined"]["quantile_conformal"]["empirical_coverage"]=.8
        d=decide(r)
        self.assertIn("combined_eligible_count",d["failed_checks"])
        self.assertIn("combined_coverage",d["failed_checks"])
    def test_audit_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"report.json",Path(d)/"audit.json"
            a.write_text(json.dumps(report()))
            record=audit(a,b)
            self.assertEqual(len(record["report_sha256"]),64)
            with self.assertRaises(FileExistsError):
                audit(a,b)
