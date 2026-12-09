import unittest
from types import SimpleNamespace
from transitflow.spatial_graph import build_graph,node_id,cell

def example(coords):
    return SimpleNamespace(sequence=tuple((lat,lon,0,0,30,12) for lat,lon in coords))
class SpatialGraphTests(unittest.TestCase):
    def test_train_only_and_unknown(self):
        a=example([(40.5001,-73.5),(40.5021,-73.5),(40.5041,-73.5),(40.5061,-73.5)])
        ids,edges=build_graph([a])
        self.assertEqual(len(ids),4)
        self.assertEqual(len(edges),3)
        unknown=example([(41,-73.5)]*4)
        self.assertEqual(node_id(unknown,ids),0)
        self.assertEqual(len(ids),4)
    def test_repeated_cell_and_weight(self):
        a=example([(40.5001,-73.5),(40.5001,-73.5),(40.5021,-73.5),(40.5021,-73.5)])
        ids,edges=build_graph([a,a])
        self.assertEqual(len(ids),2)
        self.assertEqual(len(edges),1)
        self.assertEqual(edges[0][2],2)
    def test_invalid_graph(self):
        for examples in ([],[example([(40,-73)])]):
            with self.assertRaises(ValueError):
                build_graph(examples)
