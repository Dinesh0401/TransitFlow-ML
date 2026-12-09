import unittest
from fastapi.testclient import TestClient
from transitflow.serving import create_app

class DashboardTests(unittest.TestCase):
    def test_replay_disclosure(self):
        r=TestClient(create_app()).get("/")
        self.assertEqual(r.status_code,200)
        self.assertIn("REPLAY LAB — NOT LIVE",r.text)
        self.assertIn("Not bus-stop ETA",r.text)
        self.assertIn("SYNTHETIC",r.text)
    def test_local_security_headers(self):
        r=TestClient(create_app()).get("/")
        self.assertEqual(r.headers["cache-control"],"no-store")
        self.assertEqual(r.headers["x-content-type-options"],"nosniff")
        self.assertEqual(r.headers["x-frame-options"],"DENY")
