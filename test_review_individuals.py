import unittest
from pathlib import Path
from review_individuals import review
class IndividualReviewTest(unittest.TestCase):
    def test_real_review(self):
        if not all(Path(f).exists() for f in ("fd_ratings.sqlite","fd_history.sqlite","fd_performance.sqlite")):
            self.skipTest("Build databases first")
        result=review(".","2026/27","2026-12-08")
        scores=result["scoring_candidates"];coaches=result["coach_candidates"]
        self.assertTrue(scores and coaches)
        self.assertEqual(len(scores), len({x["version_id"] for x in scores}))
        self.assertTrue(all(not x["approved"] and x["position"]!="GK" and x["apps"]>=15 for x in scores))
        self.assertTrue(all(not x["approved"] and x["formation"] is None for x in coaches))
