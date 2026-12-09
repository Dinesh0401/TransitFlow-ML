import unittest
from datetime import datetime,timezone,timedelta
from transitflow.movement import Example
from transitflow.multiday import purge_days

START=datetime(2026,10,7,tzinfo=timezone.utc)
def group(day):
    return [Example(START+timedelta(days=day,seconds=i),
                    START+timedelta(days=day,seconds=i+90),1,(1,2,3,4,5,6),1) for i in range(110)]
class MultidayTests(unittest.TestCase):
    def test_separate_days(self):
        result=purge_days([group(i) for i in range(4)])
        self.assertEqual(list(map(len,result)),[110]*4)
        for a,b in zip(result,result[1:]):
            self.assertLess(max(x.label_available for x in a),b[0].asof)
    def test_overlap_rejected(self):
        with self.assertRaisesRegex(ValueError,"overlap"):
            purge_days([group(0),group(0),group(2),group(3)])
    def test_late_label_purged(self):
        groups=[group(i) for i in range(4)]
        old=groups[0][-1]
        groups[0][-1]=Example(old.asof,groups[1][0].asof,old.target,old.features,old.persistence)
        self.assertEqual(len(purge_days(groups)[0]),109)
