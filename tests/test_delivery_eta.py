"""Unit-tests using plain objects: no DB required."""
import unittest
from types import SimpleNamespace as Obj
from backend.app.services.delivery_service import calculate_delivery_eta, calculate_distance

class DeliveryTests(unittest.TestCase):
    def test_same_location(self):
        self.assertAlmostEqual(calculate_distance(12.9716,77.5946,12.9716,77.5946),0)
        r=Obj(id="R1",lat=12.9716,lng=77.5946)
        user=Obj(latitude=r.lat,longitude=r.lng,city="Bengaluru")
        result=calculate_delivery_eta([Obj(restaurant=r,prep_minutes=10)],user)
        self.assertEqual(result["eta_minutes"],15)
        self.assertEqual(result["eta_basis"],"saved_address")

    def test_city_centre_fallback(self):
        r=Obj(id="R1",lat=12.99,lng=77.60)
        user=Obj(latitude=None,longitude=None,city="Bengaluru")
        result=calculate_delivery_eta([Obj(restaurant=r,prep_minutes=8)],user)
        self.assertGreater(result["distance_km"],0)
        self.assertGreater(result["eta_minutes"],13)
        self.assertEqual(result["eta_basis"],"city_centre_estimate")

    def test_multi_item(self):
        r=Obj(id="R1",lat=12.9716,lng=77.5946)
        user=Obj(latitude=r.lat,longitude=r.lng,city="Bengaluru")
        self.assertEqual(calculate_delivery_eta([Obj(restaurant=r,prep_minutes=10),Obj(restaurant=r,prep_minutes=20)],user)["eta_minutes"],25)

    def test_unknown_city_and_empty(self):
        r=Obj(id="R1",lat=0,lng=0)
        user=Obj(latitude=None,longitude=None,city="Unknown")
        self.assertIsNone(calculate_delivery_eta([Obj(restaurant=r,prep_minutes=5)],user)["distance_km"])
        with self.assertRaises(ValueError):
            calculate_delivery_eta([],user)

if __name__=="__main__":
    unittest.main()
