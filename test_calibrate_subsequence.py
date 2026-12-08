"""Subsequence tier (round 12): FD names that omit middle names/suffixes
match the longer source name at the same club, unique, with a
compatible position and an agreeing birth year / age window."""
import json, os, unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from calibrate_ratings import (  # noqa: E402
    load_fc26, load_fc27_full, match_name_subseq, norm_name, norm_club,
    fc27_age_ok)

HERE = os.path.dirname(os.path.abspath(__file__))


def _rows_by_club(rows):
    out = {}
    for r in rows:
        out.setdefault(r["club"], []).append(r)
    return out


class TestSubsequence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc26 = _rows_by_club(load_fc26(os.path.join(HERE, "raw", "fc26_players.csv")))
        cls.fc27full = _rows_by_club(load_fc27_full(os.path.join(HERE, "raw", "fc27_full_players.csv")))

    def test_fc26_teixeira_middle_name(self):
        # João Carlos Teixeira (FD) vs 'João Carlos Vilaça Teixeira' at
        # Shanghai Shenhua; FC26 OVR 72.
        fd = {"names": {norm_name("João Carlos Teixeira")},
              "club": norm_club("Shanghai Shenhua F.C."), "pos": "MF",
              "nat": None, "birth_year": 1993}
        m = match_name_subseq(fd, self.fc26.get(fd["club"], []),
                              lambda y, r: y is None or r.get("birth_year") is None
                              or y == r["birth_year"])
        self.assertIsNotNone(m)
        self.assertEqual(m["ovr"], 72)

    def test_fc27full_romero_suffix(self):
        # Franco Romero (FD) vs 'Franco Agustín Romero' at Toluca; FC27 72.
        fd = {"names": {norm_name("Franco Romero")},
              "club": norm_club("Toluca FC"), "pos": "MF",
              "nat": None, "birth_year": 2000}
        m = match_name_subseq(fd, self.fc27full.get(fd["club"], []),
                              lambda y, r: fc27_age_ok(y, r.get("age")))
        self.assertIsNotNone(m)
        self.assertEqual(m["ovr"], 72)

    def test_token_set_flip(self):
        # Same token set in any order is accepted (Korean flip pattern).
        fd = {"names": {norm_name("Jun Soo Byeon")},
              "club": norm_club("FC Seoul"), "pos": "DF",
              "nat": None, "birth_year": None}
        rows = [{"id": "x1", "names": {"byeon jun soo"}, "club": "seoul",
                 "pos": "DF", "ovr": 66, "birth_year": None, "age": None}]
        m = match_name_subseq(fd, rows, lambda y, r: True)
        self.assertIsNotNone(m)

    def test_single_token_never(self):
        fd = {"names": {norm_name("Gabriel")},
              "club": norm_club("FC Seoul"), "pos": "FW",
              "nat": None, "birth_year": None}
        rows = [{"id": "x1", "names": {"gabriel barbosa"}, "club": "seoul",
                 "pos": "FW", "ovr": 66, "birth_year": None, "age": None}]
        self.assertIsNone(match_name_subseq(fd, rows, lambda y, r: True))

    def test_ambiguous_rejected(self):
        # Two different players at the same club both contain the FD tokens.
        fd = {"names": {norm_name("Carlos Silva")},
              "club": norm_club("FC Seoul"), "pos": "MF",
              "nat": None, "birth_year": None}
        rows = [
            {"id": "x1", "names": {"carlos alberto silva"}, "club": "seoul",
             "pos": "MF", "ovr": 66, "birth_year": None, "age": None},
            {"id": "x2", "names": {"carlos eduardo silva"}, "club": "seoul",
             "pos": "MF", "ovr": 67, "birth_year": None, "age": None},
        ]
        self.assertIsNone(match_name_subseq(fd, rows, lambda y, r: True))

    def test_wrong_birth_year_rejected(self):
        fd = {"names": {norm_name("João Carlos Teixeira")},
              "club": norm_club("Shanghai Shenhua F.C."), "pos": "MF",
              "nat": None, "birth_year": 1990}
        m = match_name_subseq(fd, self.fc26.get(fd["club"], []),
                              lambda y, r: y is None or r.get("birth_year") is None
                              or y == r["birth_year"])
        self.assertIsNone(m)

    def test_report_counts_subseq(self):
        report = json.load(open(os.path.join(HERE, "calibration_report.json"),
                                encoding="utf-8"))
        self.assertGreaterEqual(report["cumulative"]["subseq_matched_total"], 200)


if __name__ == "__main__":
    unittest.main()
