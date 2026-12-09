import tempfile
import unittest
from transitflow.streaming import ensure_storage
class StorageTests(unittest.TestCase):
    def test_format_marker(self):
        with tempfile.TemporaryDirectory() as d:
            ensure_storage(d,"delta")
            ensure_storage(d,"delta")
            with self.assertRaisesRegex(ValueError,"format mismatch"):
                ensure_storage(d,"parquet")
    def test_unknown_format(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                ensure_storage(d,"unknown")
