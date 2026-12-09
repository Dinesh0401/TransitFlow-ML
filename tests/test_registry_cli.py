import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from transitflow.research_registry import main
from test_research_registry import evidence
class RegistryCLITests(unittest.TestCase):
    def test_blocked_artifact_registers_without_selection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            model,report=root/"model.txt",root/"report.json"
            model.write_bytes(b"test-model")
            report.write_bytes(evidence(b"test-model",True))
            base=["--db",str(root/"registry.sqlite")]
            def command(args):
                buf=io.StringIO()
                with contextlib.redirect_stdout(buf):main(base+args)
                return json.loads(buf.getvalue())
            result=command(["register","--model",str(model),"--report",str(report)])
            self.assertFalse(result["production_promotion"])
            self.assertIsNone(command(["current"])["research_candidate"])
            with self.assertRaisesRegex(ValueError,"blocked"):
                command(["select","--candidate",result["registered"],"--expected","NONE","--reason","fixture"])
            self.assertEqual(len(command(["history"])["audit"]),1)
