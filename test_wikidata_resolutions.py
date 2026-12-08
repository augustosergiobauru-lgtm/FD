"""Wikidata resolutions (rounds 9-10): nationalities resolved via P27
(and P19 birthplace for the 5 United Kingdom cases) and history people
linked via day-precision P569 == Reep birth_date. See
resolve_nationality.py and resolve_history_links.py."""
import json, os, sqlite3, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
NATIONALITIES = [
    ("Q113313571", "Bastián Ubal", "CHL"),
    ("Q123308334", "Henry Fieldson", "ENG"),   # P19 birthplace chain
    ("Q64176629", "Chris Mochrie", "SCO"),     # P19 Dundee -> Scotland
    ("Q6276860", "Jordan Obita", "ENG"),       # P19 Oxford -> England
]
LINKED = [
    ("Q140596534", "reep_pf16b693b"),
    ("Q137593748", "reep_p62f061a5"),
    ("Q141329787", "reep_pd8eece07"),
]


class TestWikidataResolutions(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(os.path.join(HERE, "fd_history.sqlite"))

    def tearDown(self):
        self.db.close()

    def test_nationalities_resolved(self):
        for qid, _name, code in NATIONALITIES:
            row = self.db.execute(
                "SELECT nationality, nationality_source FROM squads "
                "WHERE person_id=? AND season='2026/27'", (qid,)).fetchone()
            self.assertIsNotNone(row, qid)
            self.assertEqual(row[0], code, qid)
            self.assertTrue(row[1].startswith("wikidata"), qid)

    def test_nationality_pending_count(self):
        pending = json.load(open(os.path.join(HERE, "nationality_pending.json"),
                                 encoding="utf-8"))
        self.assertEqual(pending["total"], 62)
        self.assertEqual(pending["by_reason"],
                         {"wikidata_no_p27": 42, "wikidata_dual": 20})

    def test_history_links(self):
        for qid, catalog_id in LINKED:
            row = self.db.execute(
                "SELECT catalog_id, link_source FROM people WHERE id=?",
                (qid,)).fetchone()
            self.assertEqual(row, (catalog_id, "dob_verified"), qid)
        evidence = json.load(open(os.path.join(HERE, "history_link_evidence.json"),
                                  encoding="utf-8"))
        self.assertEqual(len(evidence["links"]), 283)

    def test_history_pending_count_and_chatzigiovanis(self):
        pending = json.load(open(os.path.join(HERE, "history_unlinked_pending.json"),
                                 encoding="utf-8"))
        self.assertEqual(pending["total"], 964)
        self.assertEqual(pending["by_reason"]["no_base_name_match"], 714)
        # Duplicate-QID review case must stay unlinked.
        row = self.db.execute(
            "SELECT catalog_id FROM people WHERE id='Q140224155'").fetchone()
        self.assertIsNone(row[0])


if __name__ == "__main__":
    unittest.main()
