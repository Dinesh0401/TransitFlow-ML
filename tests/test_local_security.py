import asyncio
import unittest
from fastapi.testclient import TestClient
from transitflow.serving import create_app
from transitflow.local_security import MovementBodyLimit,MAX_BODY_BYTES

class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(create_app())
    def test_host_rejection(self):
        self.assertEqual(self.client.get("/",headers={"Host":"outside.example"}).status_code,400)
    def test_content_type(self):
        self.assertEqual(self.client.post("/v1/movement",content="{}").status_code,415)
    def test_oversized_body(self):
        r=self.client.post("/v1/movement",content=b"x"*(MAX_BODY_BYTES+1),headers={"Content-Type":"application/json"})
        self.assertEqual(r.status_code,413)
    def test_validation_no_payload_reflection(self):
        r=self.client.post("/v1/movement",json={"mode":"DO_NOT_REFLECT_ME"})
        self.assertEqual(r.status_code,422)
        self.assertNotIn("DO_NOT_REFLECT_ME",r.text)
    def test_browser_policy(self):
        r=self.client.get("/")
        csp=r.headers["content-security-policy"]
        self.assertIn("script-src 'sha256-",csp)
        self.assertIn("style-src 'sha256-",csp)
        self.assertNotIn("unsafe-inline",csp)
        self.assertIn("frame-ancestors 'none'",csp)
    def test_streaming_body_limit_without_content_length(self):
        async def run():
            received=iter([{"type":"http.request","body":b"a"*MAX_BODY_BYTES,"more_body":True},
                           {"type":"http.request","body":b"b","more_body":False}])
            sent=[]
            async def receive():return next(received)
            async def send(message):sent.append(message)
            async def downstream(*args):raise AssertionError("oversized body forwarded")
            scope={"type":"http","path":"/v1/movement","method":"POST","headers":[(b"content-type",b"application/json")]}
            await MovementBodyLimit(downstream)(scope,receive,send)
            self.assertEqual(sent[0]["status"],413)
        asyncio.run(run())
