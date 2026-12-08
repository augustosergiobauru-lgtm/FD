import unittest
from pathlib import Path
from real_catalog import RealCatalog, normalize_nation
class NormalizationTest(unittest.TestCase):
    def test_aliases(self):
        self.assertEqual(normalize_nation("France"), "FRA")
        self.assertEqual(normalize_nation("GER"), "DEU")
        self.assertEqual(normalize_nation("England"), "ENG")
        self.assertIsNone(normalize_nation(""))
        self.assertEqual(normalize_nation("United Kingdom"), "United Kingdom")
    def test_real_season(self):
        if not Path("fd_ratings.sqlite").exists() or not Path("fd_history.sqlite").exists():
            self.skipTest("Build databases first")
        catalog = RealCatalog("fd_ratings.sqlite","fd_history.sqlite")
        try:
            cards = catalog.cards("2026/27")
            self.assertTrue(cards)
            for league in ("BRA-SA","ENG-PL","ESP-LL","DEU-BL","USA-MLS"):
                self.assertTrue(any(c["league"] == league for c in cards), league)
            self.assertFalse(any(c["nation"] in ("France","GER","Brazil") for c in cards))
            self.assertEqual(len(cards), len({c["id"] for c in cards}))
        finally:
            catalog.close()
