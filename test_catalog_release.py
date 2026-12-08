import unittest
from catalog_release import coverage, metric

class ReleaseCoverageTest(unittest.TestCase):
    def test_denominator_and_pack_availability(self):
        cards=[{"person_id":"Q1","ovr":60,"nation":"BRA","profile":{"height_cm":180}},
               {"person_id":"Q1","ovr":70,"league":"BRA-SA"}]
        report=coverage(cards,{"clubs":{"Q2":{"capacity":1000}},"competitions":{}})
        self.assertEqual(report["distinct_players"],1)
        self.assertEqual(report["nationality"],metric(1,2))
        self.assertEqual(report["height"],metric(1,2))
        self.assertTrue(report["regular_packs"]["bronze"]["available"])
        self.assertFalse(report["regular_packs"]["gold"]["available"])
        self.assertEqual(metric(0,0)["percent"],None)
