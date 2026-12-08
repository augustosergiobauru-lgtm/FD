import unittest
from pathlib import Path
from audit_catalog import audit

class CatalogAuditTest(unittest.TestCase):
    def test_actual_catalog(self):
        root = Path(__file__).parent
        for name in ("fd.sqlite","fd_history.sqlite","fd_ratings.sqlite","fd_performance.sqlite"):
            if not (root / name).is_file():
                self.skipTest("Generate the four source databases first")
        report = audit(root, "2026/27")
        for result in report["integrity"].values():
            self.assertEqual(result, {"check":"ok","foreign_key_errors":0})
        self.assertGreater(report["season_coverage"]["cards"],0)
        self.assertLessEqual(report["season_coverage"]["distinct_players"],report["season_coverage"]["cards"])
        for key in ("orphan_person_versions","orphan_club_versions","versions_without_eight_attributes"):
            self.assertEqual(report["quality"][key],0)
        self.assertFalse(report["release_ready"])

if __name__ == "__main__":
    unittest.main()
