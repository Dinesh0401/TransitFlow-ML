import os
import sqlite3
import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from transitflow.cloud_lite import create_app,setup,record,current,poll,MAX_ROWS
from transitflow.mta import FeedError
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation

class CloudLiteTests(unittest.TestCase):
    def test_public_replay_no_private_status(self):
        with tempfile.TemporaryDirectory() as d:
            with TestClient(create_app(Path(d)/"test.sqlite",False,"x"*32)) as c:
                self.assertEqual(c.get("/").status_code,200)
                self.assertFalse(c.get("/health").json()["stop_eta_supported"])
                self.assertEqual(c.get("/v1/private/status",headers={"Authorization":"Bearer "+"x"*32}).status_code,404)
                self.assertEqual(c.get("/docs").status_code,404)
                self.assertEqual(c.get("/",headers={"Host":"evil.example"}).status_code,400)
    def test_live_requires_credentials(self):
        with patch.dict(os.environ,{"MTA_BUS_API_KEY":""}):
            with self.assertRaises(ValueError):create_app(enable=True,token="x"*32)
    def test_private_auth_and_aggregate_only(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"MTA_BUS_API_KEY":"fixture"}), patch("transitflow.cloud_lite.loop"):
            p=Path(d)/"test.sqlite"
            with TestClient(create_app(p,True,"x"*32)) as c:
                now=datetime.now(timezone.utc)
                event=VehicleEvent("mta:gtfs-rt","secret-vehicle","M15",now,40,-73,"secret-trip")
                self.assertEqual(poll(p,lambda route:[Observation(event,now)],lambda:now),(True,False))
                self.assertEqual(c.get("/v1/private/status").status_code,404)
                r=c.get("/v1/private/status",headers={"Authorization":"Bearer "+"x"*32})
                self.assertEqual(r.json()["fresh_observations"],1)
                self.assertNotIn("secret-vehicle",r.text)
                self.assertNotIn("secret-trip",p.read_bytes().decode(errors="ignore"))
                self.assertEqual(current(p,now+timedelta(seconds=181))["status"],"STALE")
    def test_bounded_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.sqlite";setup(p)
            now=datetime.now(timezone.utc)
            for _ in range(MAX_ROWS+1):record(p,now,"ERROR")
            with sqlite3.connect(p) as c:self.assertEqual(c.execute("SELECT count(*) FROM polls").fetchone()[0],MAX_ROWS)
            def denied(route):raise FeedError("MTA HTTP status 403")
            self.assertEqual(poll(p,denied,lambda:now),(False,True))
            self.assertEqual(current(p,now)["status"],"AUTH_FAILED")
