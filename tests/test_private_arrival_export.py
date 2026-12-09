import json
import os
import tempfile
import unittest
from pathlib import Path
from transitflow.private_arrival_export import export
from transitflow.arrival_validation import evaluate
from test_arrival_candidates import CandidateTests

@unittest.skipUnless(os.name=="posix","POSIX privacy permissions required")
class PrivateExportTests(unittest.TestCase):
    def test_candidate_export_and_reference_join(self):
        fixture=CandidateTests()
        _,idx=fixture.fixture()
        from transitflow.arrival_candidates import candidates
        rows=[]
        report=candidates(fixture.segments([40.001,40.0001]),idx,lambda day:{"s"},private_rows=rows)
        self.assertEqual(report["candidate_brackets"],1)
        self.assertNotIn("vehicle_id",json.dumps(report))
        with tempfile.TemporaryDirectory() as folder:
            dest=export(rows,"pilot",Path(folder)/"private")
            p=json.loads((dest/"candidates.json").read_text())
            m=json.loads((dest/"coordinator-only.json").read_text())
            self.assertEqual(p[0]["id"],m[0]["id"])
            self.assertEqual(set(p[0]),{"id","lower_utc","upper_utc"})
            self.assertEqual(m[0]["vehicle_id"],"v")
            self.assertEqual((dest/"coordinator-only.json").stat().st_mode&0o777,0o600)
            self.assertEqual(dest.stat().st_mode&0o777,0o700)
            r=[{"id":p[0]["id"],"arrival_utc":p[0]["lower_utc"],"reference_source":"independent_observer","uncertainty_seconds":1}]
            self.assertEqual(evaluate(p,r)["matched"],1)
            with self.assertRaises(FileExistsError):export(rows,"pilot",Path(folder)/"private")
    def test_reject_unsafe_path_and_permissions(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"private"
            with self.assertRaises(ValueError):export([],"../escape",root)
            root.mkdir(mode=0o755)
            root.chmod(0o755)
            with self.assertRaises(ValueError):export([],"pilot",root)
    def test_duplicate_key_rejected(self):
        fixture=CandidateTests()
        _,idx=fixture.fixture()
        from transitflow.arrival_candidates import candidates
        rows=[]
        candidates(fixture.segments([40.001,40.0001]),idx,lambda day:{"s"},private_rows=rows)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):export(rows*2,"pilot",Path(folder)/"private")
