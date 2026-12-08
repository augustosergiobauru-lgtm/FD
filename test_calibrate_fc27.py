"""Tests for calibration round 7 (FC27 Rare base items for OVR)."""
import sys, pathlib, unittest, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from calibrate_ratings import (load_fc27, load_fc27_rare, fc27_age_ok,
                               build_index, match_idx)
ROOT = pathlib.Path(__file__).resolve().parent


class TestFC27Rare(unittest.TestCase):
    def test_rare_only(self):
        all_rows = load_fc27(ROOT / 'raw' / 'fc27_players_database.csv')
        rare = load_fc27_rare(ROOT / 'raw' / 'fc27_players_database.csv')
        self.assertLess(len(rare), len(all_rows))
        self.assertTrue(all(r.get('rarity') == 'Rare' for r in rare))
        self.assertGreater(len(rare), 9000)
        # Special items are excluded: Base Icon Messi/Hero etc.
        rarities = {r.get('rarity') for r in all_rows} - {'Rare'}
        self.assertIn('Base Icon', rarities)

    def test_known_liga_mx_players(self):
        rare = load_fc27_rare(ROOT / 'raw' / 'fc27_players_database.csv')
        by_name = {}
        for r in rare:
            for n in r['names']:
                by_name.setdefault(n, []).append(r)
        brunetta = [r for r in by_name.get('juan brunetta', [])
                    if r['club'] == 'tigres']
        self.assertEqual(len(brunetta), 1)
        self.assertEqual(brunetta[0]['ovr'], 78)
        gorriaran = [r for r in by_name.get('fernando gorriaran', [])
                     if r['club'] == 'tigres']
        self.assertEqual(len(gorriaran), 1)
        self.assertEqual(gorriaran[0]['ovr'], 76)

    def test_age_guard(self):
        self.assertTrue(fc27_age_ok(1997, 29))   # 2026-29=1997
        self.assertTrue(fc27_age_ok(1996, 29))   # birthday not yet reached
        self.assertFalse(fc27_age_ok(1990, 29))
        self.assertTrue(fc27_age_ok(None, 29))
        self.assertTrue(fc27_age_ok(1997, None))

    def test_club_match_tigres(self):
        rare = load_fc27_rare(ROOT / 'raw' / 'fc27_players_database.csv')
        idx = build_index(rare)
        fd = {'names': {'juan brunetta'}, 'club': 'tigres uanl', 'pos': 'MF',
              'nat': 'ARG', 'birth_year': 1997}
        m = match_idx(fd, idx)
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 78)
        self.assertTrue(fc27_age_ok(fd['birth_year'], m.get('age')))


if __name__ == '__main__':
    unittest.main()
