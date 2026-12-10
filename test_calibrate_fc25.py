"""Tests for calibration round 6 (FC25 SoFIFA) and the norm_name hyphen fix."""
import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from calibrate_ratings import (norm_name, load_fc25, match_fc25, fc25_to_fd,
                               FC25_LEAGUE_TO_COMP)

ROOT = pathlib.Path(__file__).resolve().parent


class TestNormNameHyphen(unittest.TestCase):
    def test_hyphen_splits(self):
        self.assertEqual(norm_name('Byeon Jun-soo'), 'byeon jun soo')
        self.assertEqual(norm_name('Abdulrahman Al-Dawsari'), 'abdulrahman al dawsari')
        self.assertEqual(norm_name('Jean-Pierre Papin'), 'jean pierre papin')

    def test_plain_unchanged(self):
        self.assertEqual(norm_name('Lionel Messi'), 'lionel messi')
        self.assertEqual(norm_name("Francesco D'Aniello"), 'francesco daniello')


class TestFC25Loader(unittest.TestCase):
    def test_loads_and_excludes_fabricated_brazil(self):
        rows = load_fc25(ROOT / 'raw' / 'fc25_sofifa.csv')
        self.assertGreater(len(rows), 15000)
        leagues = {r['comp'] for r in rows}
        self.assertNotIn('BRA-SA', leagues)
        self.assertIn('PRT-PL', leagues)
        self.assertIn('ESP-SD', leagues)
        self.assertIn('KOR-L1', leagues)
        self.assertIn('SAU-PL', leagues)

    def test_known_player(self):
        rows = load_fc25(ROOT / 'raw' / 'fc25_sofifa.csv')
        by_name = {r['name']: r for r in rows}
        self.assertIn('lionel messi', by_name)
        self.assertEqual(by_name['lionel messi']['ovr'], 88)
        self.assertEqual(by_name['lionel messi']['comp'], 'USA-MLS')
        self.assertIn('jun soo byeon', by_name)
        self.assertEqual(by_name['jun soo byeon']['comp'], 'KOR-L1')

    def test_round14_league_codes_match_fd_competitions(self):
        # Round 14: the map used CHN-SL/GRC-SL/ARE-PL/SCO-PL/CHE-SL/AUT-BL,
        # but the FD competition codes (history.club_seasons) are
        # CHN-L1/GRC-L1/ARE-L1/SCO-L1/CHE-L1/AUT-L1, so no FC25 row in
        # those leagues could ever match. The loaded rows must carry
        # the FD codes.
        rows = load_fc25(ROOT / 'raw' / 'fc25_sofifa.csv')
        leagues = {r['comp'] for r in rows}
        for comp in ('CHN-L1', 'GRC-L1', 'ARE-L1', 'SCO-L1', 'CHE-L1', 'AUT-L1'):
            self.assertIn(comp, leagues)
        for comp in ('CHN-SL', 'GRC-SL', 'ARE-PL', 'SCO-PL', 'CHE-SL', 'AUT-BL'):
            self.assertNotIn(comp, leagues)
        self.assertEqual(FC25_LEAGUE_TO_COMP['Super League (China PR)'], 'CHN-L1')
        self.assertEqual(FC25_LEAGUE_TO_COMP['Super League (Greece)'], 'GRC-L1')
        self.assertEqual(FC25_LEAGUE_TO_COMP['Pro League (United Arab Emirates)'], 'ARE-L1')
        self.assertEqual(FC25_LEAGUE_TO_COMP['Premiership (Scotland)'], 'SCO-L1')
        self.assertEqual(FC25_LEAGUE_TO_COMP['Super League (Switzerland)'], 'CHE-L1')
        self.assertEqual(FC25_LEAGUE_TO_COMP['Bundesliga (Austria)'], 'AUT-L1')

    def test_drift_conversion(self):
        self.assertEqual(fc25_to_fd(75), 76)
        self.assertEqual(fc25_to_fd(94), 94)
        self.assertEqual(fc25_to_fd(47), 48)


class TestFC25Matcher(unittest.TestCase):
    def setUp(self):
        self.rows = load_fc25(ROOT / 'raw' / 'fc25_sofifa.csv')
        import collections
        self.idx = collections.defaultdict(list)
        for r in self.rows:
            self.idx[r['comp']].append(r)

    def test_korean_name_order_flip(self):
        fd = {'names': {'byeon jun soo'}, 'pos': 'DF', 'birth_year': 2001}
        m, key = match_fc25(fd, {'KOR-L1'}, self.idx)
        self.assertIsNotNone(m)
        self.assertEqual(m['name'], 'jun soo byeon')
        self.assertIn('tier2', key)

    def test_wrong_birth_year_rejected(self):
        fd = {'names': {'byeon jun soo'}, 'pos': 'DF', 'birth_year': 1990}
        m, _ = match_fc25(fd, {'KOR-L1'}, self.idx)
        self.assertIsNone(m)

    def test_wrong_league_rejected(self):
        fd = {'names': {'byeon jun soo'}, 'pos': 'DF', 'birth_year': 2001}
        m, _ = match_fc25(fd, {'ESP-SD'}, self.idx)
        self.assertIsNone(m)

    def test_unknown_player(self):
        fd = {'names': {'fulano de tal inexistente'}, 'pos': 'FW', 'birth_year': 2000}
        m, _ = match_fc25(fd, {'PRT-PL'}, self.idx)
        self.assertIsNone(m)


if __name__ == '__main__':
    unittest.main()
