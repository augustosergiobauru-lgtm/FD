import unittest
from pathlib import Path
from historical_candidates import candidates
class HistoricalCandidates(unittest.TestCase):
    def test_review_queue(self):
        root=Path(__file__).resolve().parent
        cards=candidates(root/'fd_ratings.sqlite',root/'fd_history.sqlite')
        self.assertGreater(len(cards),0)
        self.assertEqual(len(cards),len({(c['person_id'],c['season']) for c in cards}))
        self.assertEqual(len(cards),len({c['id'] for c in cards}))
        for c in cards:
            self.assertFalse(c['approved'])
            self.assertIsNone(c['facecard'])
            self.assertGreaterEqual(c['ovr'],85)
            self.assertLessEqual(c['evidence']['rank'],30)
