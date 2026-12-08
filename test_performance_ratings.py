import unittest
from copy import deepcopy
from performance_ratings import adjust
from ratings import ATTR, overall

class PerformanceRatings(unittest.TestCase):
    def card(self,role='FW'):
        return {'position':role,'ovr':70,'attributes':dict.fromkeys(ATTR,70)}
    def test_scoring_updates_only_finishing(self):
        c=self.card()
        self.assertTrue(adjust(c,(20,20)))
        self.assertGreater(c['attributes']['finishing'],70)
        self.assertEqual(c['ovr'],overall('FW',[c['attributes'][a] for a in ATTR]))
        self.assertTrue(all(c['attributes'][a]==70 for a in ATTR if a!='finishing'))
    def test_invalid_or_small_sample(self):
        for evidence in [(0,14),(9,10),(20,None),(10,99)]:
            c=self.card()
            prior=deepcopy(c)
            self.assertFalse(adjust(c,evidence))
            self.assertEqual(c,prior)
        self.assertFalse(adjust(self.card('GK'),(20,0)))
    def test_bounded(self):
        c=self.card()
        adjust(c,(100,200))
        self.assertLessEqual(c['attributes']['finishing'],88)
