import unittest
import json
from datetime import datetime,timezone,timedelta
from transitflow.events import VehicleEvent
from transitflow.ingestion import Observation
from transitflow.live_kafka import publish_snapshot,collect,TOPIC
class FakeProducer:
    def __init__(self,fail=False):
        self.rows=[];self.fail=fail
    def produce(self,topic,key,value,on_delivery):
        self.rows.append((topic,key,json.loads(value)))
        on_delivery("error" if self.fail else None,None)
    def poll(self,timeout):pass
    def flush(self,timeout):return 0
def obs(age=10,source="mta:gtfs-rt",route="M15"):
    t=datetime.now(timezone.utc)
    return Observation(VehicleEvent(source,"v",route,t-timedelta(seconds=age),40.5,-73.5,"trip"),t)
class LiveKafkaTests(unittest.TestCase):
    def test_live_mode_and_delivery(self):
        p=FakeProducer()
        r=publish_snapshot(p,[obs(),obs(150)],datetime.now(timezone.utc),"M15")
        self.assertEqual(r["delivered"],2)
        self.assertEqual(r["fresh_at_acquisition"],1)
        self.assertEqual(p.rows[0][0],TOPIC)
        self.assertEqual(p.rows[0][2]["mode"],"LIVE")
        self.assertNotIn("vehicle_id",str(r))
    def test_stale_or_wrong_source_rejected(self):
        for items in ([],[obs(150)],[obs(source="fixture")],[obs(route="M1")]):
            with self.assertRaises(ValueError):
                publish_snapshot(FakeProducer(),items,datetime.now(timezone.utc),"M15")
    def test_delivery_failure(self):
        with self.assertRaises(RuntimeError):
            publish_snapshot(FakeProducer(True),[obs()],datetime.now(timezone.utc),"M15")
    def test_bounded_polling(self):
        waits=[]
        r=collect(FakeProducer(),"M15",fetch=lambda route:[obs()],sleep=waits.append)
        self.assertEqual(waits,[60])
        self.assertEqual(r["total_delivered"],2)
        self.assertFalse(r["continuous_service"])
        with self.assertRaises(ValueError):
            collect(FakeProducer(),"M15",interval=1)
