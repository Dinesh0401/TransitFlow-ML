import unittest
from fastapi.testclient import TestClient
from transitflow.serving import create_app

def payload():
    a=dict(source="fixture",vehicle_id="v",route_id="M15",trip_id="t",
           latitude=40.5,longitude=-73.5,observed_at="2026-10-07T12:00:00Z",
           available_at="2026-10-07T12:00:05Z")
    b={**a,"latitude":40.501,"observed_at":"2026-10-07T12:00:30Z","available_at":"2026-10-07T12:00:35Z"}
    return dict(mode="SYNTHETIC",asof="2026-10-07T12:00:35Z",previous=a,current=b)
class ServingTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(create_app())
    def test_replay_response(self):
        r=self.client.post("/v1/movement",json=payload())
        self.assertEqual(r.status_code,200)
        self.assertFalse(r.json()["trained_model"])
        self.assertFalse(r.json()["stop_eta_supported"])
        self.assertGreater(r.json()["prediction_m"],0)
    def test_live_rejected(self):
        p=payload();p["mode"]="LIVE"
        self.assertEqual(self.client.post("/v1/movement",json=p).status_code,422)
    def test_stale_rejected(self):
        p=payload();p["asof"]="2026-10-07T12:05:00Z"
        self.assertEqual(self.client.post("/v1/movement",json=p).status_code,422)
    def test_health_truthful(self):
        self.assertFalse(self.client.get("/health").json()["trained_model_loaded"])
