import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from transitflow.artifact_contract import describe
from transitflow.research_registry import Registry
from test_promotion import report

def evidence(raw,blocked=False):
    r=report()
    r["candidate_artifact"]=describe(raw)
    r["native_roundtrip_verified"]=True
    if blocked:r["scenarios"]["clean"]["quantile_conformal"]["empirical_coverage"]=.8
    return json.dumps(r).encode()

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"registry.sqlite"
        self.reg=Registry(self.path)
    def candidate(self,raw,blocked=False):
        return self.reg.register(raw,evidence(raw,blocked))
    def test_persist_and_rollback(self):
        a,b=self.candidate(b"fixture-a"),self.candidate(b"fixture-b")
        self.reg.change(a,expected=None,reason="fixture review")
        self.reg.change(b,expected=a,reason="fixture review")
        reopened=Registry(self.path)
        self.assertEqual(reopened.current()["research_candidate"],b)
        result=reopened.change(a,expected=b,reason="fixture rollback",rollback=True)
        self.assertFalse(result["production_promotion"])
        self.assertEqual(reopened.current()["research_candidate"],a)
        self.assertEqual(reopened.history()[-1][1],"ROLLBACK")
    def test_blocked_candidate_cannot_be_selected(self):
        a=self.candidate(b"blocked",True)
        with self.assertRaisesRegex(ValueError,"blocked"):
            self.reg.change(a,expected=None,reason="fixture")
        self.assertIsNone(self.reg.current()["research_candidate"])
    def test_cas_and_never_selected_rollback(self):
        a,b=self.candidate(b"a"),self.candidate(b"b")
        self.reg.change(a,expected=None,reason="fixture")
        with self.assertRaisesRegex(ValueError,"pointer changed"):
            self.reg.change(b,expected=None,reason="fixture")
        with self.assertRaisesRegex(ValueError,"never selected"):
            self.reg.change(b,expected=a,reason="fixture",rollback=True)
    def test_tampering_and_no_duplicate_audit(self):
        a=self.candidate(b"a")
        self.assertEqual(a,self.candidate(b"a"))
        self.assertEqual(len(self.reg.history()),1)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE candidates SET model=? WHERE id=?",(b"wrong",a))
        with self.assertRaises(ValueError):
            self.reg.change(a,expected=None,reason="fixture")
