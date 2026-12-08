import unittest
from pathlib import Path
from real_catalog import RealCatalog
from season_metadata import add_metadata, award_prior
from ratings import ATTR, overall
import json

class SeasonMetadataTest(unittest.TestCase):
    def test_real_data(self):
        if not Path("fd_ratings.sqlite").exists(): self.skipTest("Build databases")
        catalog=RealCatalog("fd_ratings.sqlite","fd_history.sqlite")
        try:
            cards=catalog.cards("2026/27")
            metadata=add_metadata(cards,"fd_history.sqlite","fd_ratings.sqlite","2026/27")
            self.assertTrue(all(c["club"] in metadata["clubs"] for c in cards))
            self.assertTrue(all(1<=c["shirt_number"]<=99 for c in cards if "shirt_number" in c))
            self.assertGreater(award_prior(cards,"fd_ratings.sqlite","2026/27"),0)
            for c in cards:
                if "award_estimate" in c:
                    self.assertEqual(c["award_estimate"]["season"],"2024/25")
                    self.assertEqual(c["ovr"],overall(c["position"],[c["attributes"][a] for a in ATTR]))
            data=json.loads(Path("curated_evidence.json").read_text())
            for row in data["player_styles"]:
                versions=catalog.cards(row["season"],row["club_id"])
                self.assertTrue(any(c["id"]==row["version_id"] and c["person_id"]==row["person_id"] for c in versions))
            for row in data["coach_profiles"]:
                self.assertTrue(catalog.db.execute("SELECT 1 FROM history.coach_tenures WHERE person_id=? AND club_id=?",(row["person_id"],row["club_id"])).fetchone())
        finally: catalog.close()
