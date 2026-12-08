import unittest
from transitflow.artifact_contract import describe,verify

def report(raw):
    return {"mode":"REPLAY","task":"retrospective GPS displacement, NOT stop ETA",
            "candidate_artifact":describe(raw)}
class ArtifactTests(unittest.TestCase):
    def test_matches(self):
        self.assertEqual(verify(b"candidate",report(b"candidate")),describe(b"candidate"))
    def test_tampered_model_rejected(self):
        with self.assertRaises(ValueError):
            verify(b"changed!!",report(b"candidate"))
    def test_feature_order_rejected(self):
        r=report(b"candidate")
        r["candidate_artifact"]["feature_names"].reverse()
        with self.assertRaises(ValueError):
            verify(b"candidate",r)
    def test_missing_manifest_rejected(self):
        with self.assertRaises(ValueError):
            verify(b"candidate",{})
    def test_non_research_scope_rejected(self):
        r=report(b"candidate");r["mode"]="LIVE"
        with self.assertRaises(ValueError):
            verify(b"candidate",r)
