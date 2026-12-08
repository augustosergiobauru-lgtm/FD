"""Divergence resolutions (round 8): the 8 switched cases must carry the
resolved OVR and source; the 16 kept cases must still be FC26 at the
recorded OVR. See resolve_divergences.py and CALIBRATION.md."""
import json, os, sqlite3, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SWITCHED = [
    ("Anthony Valencia", "CR Flamengo", 71, "eFootball-calibrated"),
    ("Rodrigo Castillo", "Fluminense FC", 77, "eFootball-calibrated"),
    ("Alan Lescano", "CR Vasco da Gama", 77, "eFootball-calibrated"),
    ("João Pedro", "SC Corinthians Paulista", 69, "eFootball-calibrated"),
    ("Román Gómez", "Esporte Clube Bahia", 70, "FC27-calibrated"),
    ("Franco Rossi", "Associação Chapecoense de Futebol", 71, "eFootball-calibrated"),
    ("Miki Yamane", "Urawa Red Diamonds", 77, "eFootball-calibrated"),
    ("Dylan Borrero", "Associação Chapecoense de Futebol", 73, "eFootball-calibrated"),
]
KEPT = [
    ("Marino Hinestroza", "CR Vasco da Gama", 72),
    ("Alejandro García", "Club Athletico Paranaense", 68),
    ("Takuma Asano", "Sanfrecce Hiroshima", 75),
    ("Kaio César", "SC Corinthians Paulista", 73),
    ("Gabriel Pereira", "CR Vasco da Gama", 74),
    ("Alan Saldivia", "CR Vasco da Gama", 72),
    ("Julián Millán", "Fluminense FC", 73),
    ("Zakaria Labyad", "SC Corinthians Paulista", 71),
    ("Claudio Spinelli", "CR Vasco da Gama", 70),
    ("Lucas Paquetá", "CR Flamengo", 80),
    ("André Luis", "Mirassol Futebol Clube", 73),
    ("Facundo Colidio", "CR Vasco da Gama", 76),
    ("Christian Oliva", "Santos FC", 72),
    ("Jesse Lingard", "SC Corinthians Paulista", 74),
    ("Pedro Milans", "SC Corinthians Paulista", 70),
    ("Hayato Inamura", "FC Tokyo", 66),
]


class TestDivergenceResolutions(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(os.path.join(HERE, "fd_ratings.sqlite"))
        self.db.execute("ATTACH DATABASE ? AS history",
                        (os.path.join(HERE, "fd_history.sqlite"),))

    def tearDown(self):
        self.db.close()

    def overall(self, name, club):
        row = self.db.execute("""SELECT v.overall, v.method FROM versions v
            JOIN history.people p ON p.id=v.person_id
            JOIN history.clubs c ON c.id=v.club_id
            WHERE v.season='2026/27' AND p.name=? AND c.title=?""",
            (name, club)).fetchone()
        self.assertIsNotNone(row, f"version missing: {name} @ {club}")
        return row

    def test_switched(self):
        for name, club, ovr, method in SWITCHED:
            got_ovr, got_method = self.overall(name, club)
            self.assertEqual(got_ovr, ovr, name)
            self.assertEqual(got_method, method, name)

    def test_kept_fc26(self):
        for name, club, ovr in KEPT:
            got_ovr, got_method = self.overall(name, club)
            self.assertEqual(got_ovr, ovr, name)
            self.assertIn(got_method, ("FC26-calibrated", "FD-v0.2"), name)

    def test_report_records_all_24(self):
        report = json.load(open(os.path.join(HERE, "calibration_report.json"),
                                encoding="utf-8"))
        res = report["divergence_resolutions"]
        self.assertEqual(len(res), 24)
        self.assertEqual(report["divergence_resolutions_applied"], 8)
        switched = {(r["name"], r["club"]) for r in res
                    if r["decision"] == "switched"}
        self.assertEqual(len(switched), 8)
        self.assertTrue(all(r.get("justification") for r in res))


if __name__ == "__main__":
    unittest.main()
