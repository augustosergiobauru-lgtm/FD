"""Release-level checks against the real pinned source databases."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from catalog_release import run


class OfflineCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).parent
        dependencies = ("fd.sqlite", "fd_history.sqlite", "fd_ratings.sqlite",
                        "fd_performance.sqlite", "raw/people.csv")
        if any(not (cls.root / name).is_file() for name in dependencies):
            raise unittest.SkipTest("generate the pinned source databases first")
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name)
        cls.report = run(cls.root, "2026/27", cls.output, "2026-12-08")

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "temp"):
            cls.temp.cleanup()

    def test_all_playable_cards_match_json_and_have_roster_citations(self):
        catalog = json.loads((self.output / "manager_catalog.json").read_text())["cards"]
        cards = [c for c in catalog if not c.get('kind')]
        specials = [c for c in catalog if c.get('kind')]
        with sqlite3.connect(self.output / "fd_manager.sqlite") as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            rows = dict(db.execute("SELECT id,overall FROM versions"))
            self.assertEqual(rows, {c["id"]: c["ovr"] for c in cards})
            actual = {}
            for vid, attr, value in db.execute("SELECT version_id,name,value FROM attributes"):
                actual.setdefault(vid, {})[attr] = value
            self.assertEqual(actual, {c["id"]: c["attributes"] for c in cards})
            self.assertEqual(db.execute("SELECT count(DISTINCT version_id) FROM roster_pages").fetchone()[0], len(cards))
            self.assertEqual(db.execute("SELECT count(*) FROM roster_pages WHERE revision<=0 OR title='' OR language=''").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM versions WHERE rating_status!='simulation_estimate'").fetchone()[0], 0)
            self.assertEqual(len(cards), self.report["offline_database"]["versions"])
            self.assertEqual(db.execute("SELECT rarity,count(*) FROM versions GROUP BY rarity ORDER BY rarity").fetchall(),
                             sorted(self.report['after']['rarity_pools'].items()))
            self.assertEqual(db.execute("SELECT overall FROM versions WHERE player_id='Q969725'").fetchone()[0],94)
            # Harry Kane (Q969725): FC26-calibrated base 89 (was FD simulation 75)
            # plus the performance boost and the Ballon d'Or 2026 rank-1 boost
            # (verified: Kane won the 2026 Ballon d'Or on 2026-10-26, ahead of
            # Mbappe and Yamal). The award boost is now +3 (not +14, which was
            # sized for the old ~75 simulation base and pushed the calibrated
            # card to 99) and the final OVR after any award boost is capped
            # at 94 for every player. See CALIBRATION.md.
            self.assertEqual(db.execute("SELECT overall FROM versions WHERE player_id='Q28967995'").fetchone()[0],94)
            self.assertEqual(len(specials), self.report['offline_database']['special_cards'])
            self.assertEqual(dict(db.execute('SELECT kind,count(*) FROM special_cards GROUP BY kind')),
                             {'historical':2,'hero':1,'icon':141})
            self.assertEqual(db.execute('SELECT count(*) FROM special_attributes').fetchone()[0],8*len(specials))

    def test_candidates_do_not_unlock_gameplay(self):
        with sqlite3.connect(self.output / "fd_manager.sqlite") as db:
            packs = dict(db.execute("SELECT id,available FROM packs"))
            self.assertEqual((packs["bronze"], packs["silver"], packs["gold"]), (1, 1, 1))
            self.assertEqual([packs[x] for x in ("historical", "hero", "icon")], [1, 1, 1])
            # 15,595 FC26/FC27-calibrated styles after the cut of the 457
            # no-evidence versions (2026-12-09, opção 4): six approved
            # style rows belonged to cut versions (Adam Mayor/Hibernian
            # 4, Gonzalo Ríos/Independiente Rivadavia 1, Jonathan
            # Herrera/Sarmiento 1) — 15,601 before the cut, minus 6.
            # (15,601 after the cut of the 221 no-evidence versions:
            # 15,602 before that cut, minus 1) plus the 8 curated
            # styles, of which 6 overlap a calibrated row.
            # Carta do Benzema 2026/27 no Al-Hilal (10/12/2026): +6
            # estilos aprovados (curve, header, clinical, comeback,
            # vision, first_touch) — 15,597 passa a 15,603.
            self.assertEqual(db.execute("SELECT count(*) FROM approved_playstyles").fetchone()[0], 15603)
            self.assertEqual(db.execute("SELECT count(*) FROM proposed_playstyles").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM historical_tactics").fetchone()[0], 4)
            # Motor ampliado (10/12/2026) para 19 formações: 4-2-3-1 passou
            # a ser suportado, então as 2 linhas históricas com ela deixam
            # de ser engine_supported=0 (antes eram 2; agora 0) e as 4
            # linhas históricas passam a ser todas suportadas.
            self.assertEqual(db.execute("SELECT count(*) FROM historical_tactics WHERE formation='4-2-3-1' AND engine_supported=0").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM historical_tactics WHERE engine_supported=1").fetchone()[0], 4)
            self.assertEqual(db.execute("SELECT count(*) FROM crest_review WHERE asset_path IS NOT NULL").fetchone()[0], 0)
            self.assertGreater(db.execute("SELECT count(*) FROM special_review WHERE status='pending_review'").fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM special_review').fetchone()[0]+144,
                             self.report['historical_candidates']+self.report['icon_nominations'])
            self.assertEqual(db.execute("SELECT sum(weight) FROM pack_odds WHERE pack_id='silver'").fetchone()[0], 100)
            db.execute("PRAGMA foreign_keys=ON")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO approved_playstyles VALUES ('missing','maestro',1,'fixture')")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("""INSERT INTO crest_review(kind,entity_id,rights_status,asset_path)
                    VALUES ('club','Q1','approved','unreviewed.png')""")


if __name__ == "__main__":
    unittest.main()
