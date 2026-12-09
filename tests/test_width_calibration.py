import unittest
from transitflow.width_calibration import signed_quantile,score,fit,bounds
def feature(age=15):
    return (40,-73,5,age,30,12)
class WidthTests(unittest.TestCase):
    def test_signed_shrink(self):
        self.assertAlmostEqual(score(feature(),150,100,200),-.5)
        self.assertEqual(bounds(feature(),100,200,{"fresh_30":-.2},0),(120,180))
        self.assertEqual(bounds(feature(),100,200,{"fresh_30":-2},0),(150,150))
    def test_normalization_and_crossed_quantiles(self):
        self.assertEqual(score(feature(),250,200,100),.5)
        self.assertEqual(bounds(feature(),200,100,{},.2),(80,220))
    def test_worst_scenario_and_sparse(self):
        a=[(feature(),150,100,200)]*100
        b=[(feature(),230,100,200)]*100
        radii,fallback=fit({"clean":a,"fault":b})
        self.assertAlmostEqual(radii["fresh_30"],.3)
        self.assertEqual(radii["age_120"],fallback)
    def test_invalid_inputs(self):
        for values in ([],[float("nan")]):
            with self.assertRaises(ValueError):signed_quantile(values)
