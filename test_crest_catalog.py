import unittest
from pathlib import Path
from crest_catalog import queue
class CrestTest(unittest.TestCase):
    def test_real_queue(self):
        if not Path("fd_history.sqlite").exists(): self.skipTest("Build history first")
        q=queue("fd_history.sqlite","2026/27")
        keys=[(e["kind"],e["id"]) for e in q["entries"]]
        self.assertEqual(len(keys),len(set(keys)))
        self.assertIn(("club","Q8682"),keys)
        self.assertTrue(all(e["asset"] is None and e["status"]=="pending_source" for e in q["entries"]))
        self.assertTrue(all(e["asset"] is None for e in q["historical_candidates"]))
