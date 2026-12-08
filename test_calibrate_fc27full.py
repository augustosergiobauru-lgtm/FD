"""FC27 full database (round 11): loader filters to men's football,
computes ages at the 2026-09-12 snapshot, and the matcher finds known
Segunda/Primeira Liga players the Kaggle file missed."""
import json, os, unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from calibrate_ratings import (  # noqa: E402
    load_fc27_full, build_index, match_idx, match_fallback,
    fc27_age_ok, norm_name, norm_club)

HERE = os.path.dirname(os.path.abspath(__file__))


class TestFc27Full(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_fc27_full(os.path.join(HERE, "raw", "fc27_full_players.csv"))
        cls.idx = build_index(cls.rows)

    def test_men_only_and_counts(self):
        self.assertEqual(len(self.rows), 17849)
        # EA ratings in the file run 47-91; the FD clamp [48, 94] is
        # applied at calibration time, not in the loader.
        self.assertTrue(all(40 <= r["ovr"] <= 99 for r in self.rows))
        self.assertTrue(all(r["age"] is None or 15 <= r["age"] <= 45 for r in self.rows))

    def test_known_valladolid_player(self):
        # Julien Ponceau (Real Valladolid, LM) is in the full file but was
        # absent from FC26 and from the Kaggle FC27 file.
        fd = {"names": {norm_name("Julien Ponceau")}, "club": norm_club("Real Valladolid"),
              "pos": "MF", "nat": "FRA", "birth_year": 2000}
        m = match_idx(fd, self.idx)
        self.assertIsNotNone(m)
        self.assertEqual(m["ovr"], 71)
        self.assertTrue(fc27_age_ok(2000, m["age"]))

    def test_known_sabadell_player(self):
        # Pere Pons (CE Sabadell, MF) — Segunda, missing from FC26.
        fd = {"names": {norm_name("Pere Pons")}, "club": norm_club("CE Sabadell FC"),
              "pos": "MF", "nat": "ESP", "birth_year": 1993}
        m = match_idx(fd, self.idx)
        self.assertIsNotNone(m)
        self.assertEqual(m["ovr"], 73)

    def test_age_guard_rejects_wrong_person(self):
        # A 2001-born FD player must not match a same-name 40-year-old.
        self.assertFalse(fc27_age_ok(2001, 40))
        self.assertTrue(fc27_age_ok(2001, 25))
        self.assertTrue(fc27_age_ok(2001, 24))

    def test_women_excluded(self):
        names = {n for r in self.rows for n in r["names"]}
        self.assertNotIn(norm_name("Alexia Putellas"), names)

    def test_report_preserves_divergence_resolutions(self):
        report = json.load(open(os.path.join(HERE, "calibration_report.json"),
                                encoding="utf-8"))
        self.assertEqual(len(report["divergence_resolutions"]), 24)
        self.assertEqual(report["divergence_resolutions_applied"], 8)


if __name__ == "__main__":
    unittest.main()
