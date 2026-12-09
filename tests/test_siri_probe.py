import unittest
from datetime import datetime,timezone
from transitflow.siri_probe import summarize,LINE
T=datetime(2026,12,9,2,tzinfo=timezone.utc)
def row(meters=15,flags=None,stop="MTA_a"):
    return {"RecordedAtTime":T.isoformat(),"MonitoredVehicleJourney":{
      "LineRef":LINE,"Monitored":True,"ProgressStatus":flags or [],
      "MonitoredCall":{"StopPointRef":stop,"Extensions":{"Distances":{"DistanceFromCall":meters,"PresentableDistance":"at stop"}}}}}
def feed(rows):
    return {"Siri":{"ServiceDelivery":{"VehicleMonitoringDelivery":[{"VehicleActivity":rows}]}}}
class SiriTests(unittest.TestCase):
    def test_proximity_not_ground_truth(self):
        r=summarize(feed([row(),row(50),row(flags=["spooking"]),row(stop="MTA_b")]),T,{"a"})
        self.assertEqual(r["counts"]["fresh_route_stop_proximity"],2)
        self.assertEqual(r["counts"]["provider_at_stop_proximity"],1)
        self.assertFalse(r["verified_arrival_labels"])
    def test_invalid_values(self):
        r=summarize(feed([row(-1),row(float("nan")),row(True)]),T,{"a"})
        self.assertEqual(r["counts"]["missing_or_invalid_metadata"],3)

    def test_direct_distance_contract(self):
        a=row()
        a["MonitoredVehicleJourney"]["MonitoredCall"]={"StopPointRef":"MTA_a","DistanceFromStop":15,"ArrivalProximityText":"at stop"}
        r=summarize(feed([a]),T,{"a"})
        self.assertEqual(r["counts"]["validated_direct_distance"],1)
        self.assertEqual(r["counts"]["provider_at_stop_proximity"],1)
        self.assertFalse(r["verified_arrival_labels"])
    def test_missing_extension_diagnostic(self):
        a=row()
        a["MonitoredVehicleJourney"]["MonitoredCall"]={"StopPointRef":"MTA_a"}
        r=summarize(feed([a]),T,{"a"})
        self.assertEqual(r["counts"]["invalid_distance_extension"],1)
        self.assertEqual(r["counts"].get("fresh_route_stop_proximity",0),0)
