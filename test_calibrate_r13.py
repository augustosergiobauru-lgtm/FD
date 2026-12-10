"""Round 13 (main-league polish): nickname / spelling-variant /
surname+DOB / single-token matching, the norm_club 'man utd' fix,
the FC27-full-first re-check matcher, and the Kaggle-vs-full
disagreement guard (14 corrupted Rare rows, e.g. Dylan Connolly
85 vs 59)."""
import unittest

from calibrate_ratings import (
    fc27_age_ok, load_fc26, load_fc27, load_fc27_full, build_index,
    match_fc27, match_name_subseq, match_nickname, match_single_token,
    match_spelling, match_surname_dob, norm_club, norm_name,
)
from pathlib import Path

ROOT = Path(__file__).parent


def _fd(name, club, pos, year):
    return {'names': {norm_name(name)}, 'club': norm_club(club),
            'pos': pos, 'nat': None, 'birth_year': year}


def _club_rows(rows, club):
    return [r for r in rows if r['club'] == norm_club(club)]


class TestNormClubRound13(unittest.TestCase):
    def test_manchester_united_spellings_agree(self):
        # Before round 13, 'Manchester United F.C.' normalised to
        # 'man utd' while 'Manchester United' gave 'man united', so
        # no Man Utd player ever matched on club.
        self.assertEqual(norm_club('Manchester United F.C.'), 'man united')
        self.assertEqual(norm_club('Manchester United'), 'man united')

    def test_deportivo_la_coruna_is_deportivo(self):
        self.assertEqual(norm_club('Deportivo de La Coruña'), 'deportivo')
        self.assertEqual(norm_club('RC Deportivo'), 'deportivo')


class TestNicknameRound13(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc26 = load_fc26(ROOT / 'raw/fc26_players.csv')
        cls.fc27f = load_fc27_full(ROOT / 'raw/fc27_full_players.csv')
        cls.fc27 = load_fc27(ROOT / 'raw/fc27_players_database.csv')
        cls.rare = [r for r in cls.fc27 if r.get('rarity') == 'Rare']

    def test_fede_valverde(self):
        fd = _fd('Fede Valverde', 'Real Madrid CF', 'MF', 1998)
        m = match_nickname(fd, _club_rows(self.fc27f, 'Real Madrid'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 87)

    def test_isi_palazon(self):
        fd = _fd('Isi Palazón', 'Rayo Vallecano', 'FW', 1994)
        m = match_nickname(fd, _club_rows(self.fc26, 'Rayo Vallecano'),
                           lambda y, r: y is None or r.get('birth_year') is None or y == r['birth_year'])
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 81)

    def test_ben_white(self):
        fd = _fd('Ben White', 'Arsenal F.C.', 'DF', 1997)
        m = match_nickname(fd, _club_rows(self.fc27f, 'Arsenal'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 81)

    def test_tasos_douvikas(self):
        fd = _fd('Anastasios Douvikas', 'Como 1907', 'FW', 1999)
        m = match_nickname(fd, _club_rows(self.fc27f, 'Como'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 78)

    def test_jeff_chabot_curated_pair(self):
        fd = _fd('Jeff Chabot', 'VfB Stuttgart', 'DF', 1998)
        m = match_nickname(fd, _club_rows(self.fc27f, 'VfB Stuttgart'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 81)

    def test_bote_baku_curated_pair(self):
        fd = _fd('Bote Baku', 'RB Leipzig', 'DF', 1998)
        m = match_nickname(fd, _club_rows(self.fc27f, 'RB Leipzig'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 79)

    def test_nickname_does_not_match_wrong_club(self):
        fd = _fd('Fede Valverde', 'FC Barcelona', 'MF', 1998)
        m = match_nickname(fd, _club_rows(self.fc27f, 'FC Barcelona'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNone(m)


class TestSpellingRound13(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc27f = load_fc27_full(ROOT / 'raw/fc27_full_players.csv')

    def test_yarmolyuk_yarmoliuk(self):
        fd = _fd('Yehor Yarmolyuk', 'Brentford', 'MF', 2004)
        m = match_spelling(fd, _club_rows(self.fc27f, 'Brentford'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 78)

    def test_sudakov_heorhiy_georgiy(self):
        fd = _fd('Heorhiy Sudakov', 'SL Benfica', 'MF', 2002)
        m = match_spelling(fd, _club_rows(self.fc27f, 'SL Benfica'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 78)


class TestSurnameAndSingleTokenRound13(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc27f = load_fc27_full(ROOT / 'raw/fc27_full_players.csv')
        cls.fc27 = load_fc27(ROOT / 'raw/fc27_players_database.csv')

    def test_surname_dob_rejects_sibling(self):
        # 'Malek El Mala' must not match his brother 'Said El Mala'
        # at Köln: different first name, different exact position
        # (FW vs MF) and a one-year age gap.
        fd = _fd('Malek El Mala', '1. FC Köln', 'FW', 2005)
        rows = [r for r in self.fc27 if r.get('rarity') == 'Rare'
                and r['club'] == norm_club('1. FC Köln')]
        m = match_surname_dob(fd, rows, lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNone(m)

    def test_surname_dob_rejects_unknown_dob(self):
        # 'Dani Martínez' (FD birth date unknown) must not match
        # 'Rodrigo Mendoza Martínez' at Atlético on surname alone.
        fd = _fd('Dani Martínez', 'Atlético Madrid', 'DF', None)
        rows = [r for r in self.fc27 if r.get('rarity') == 'Rare'
                and r['club'] == norm_club('Atlético Madrid')]
        m = match_surname_dob(fd, rows, lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNone(m)

    def test_samatta_first_name_differs(self):
        fd = _fd('Mbwana Samatta', 'Le Havre AC', 'FW', 1992)
        m = match_surname_dob(fd, _club_rows(self.fc27f, 'Le Havre'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 71)

    def test_yeremay_single_token(self):
        fd = _fd('Yeremay', 'Deportivo de La Coruña', 'FW', 2002)
        m = match_single_token(fd, _club_rows(self.fc27f, 'RC Deportivo'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 77)

    def test_haitam_single_token(self):
        fd = _fd('Haitam', 'Málaga CF', 'MF', 2002)
        m = match_single_token(fd, _club_rows(self.fc27f, 'Málaga'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 63)

    def test_oso_single_token_does_not_match_other_club(self):
        # 'Oso' at Strasbourg is a different player from 'Oso'
        # (Joaquín Martínez Gauna) at Sevilla FC: the caller only
        # passes same-club rows, and Strasbourg has no 'Oso' row.
        fd = _fd('Oso', 'Racing Club de Strasbourg Alsace', 'DF', 2003)
        m = match_single_token(fd, _club_rows(self.fc27f, 'Racing Club de Strasbourg Alsace'), lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNone(m)

    def test_reverse_subsequence(self):
        fd = _fd('Noël Aséko Nkili', 'Eintracht Frankfurt', 'MF', 2005)
        rows = _club_rows(self.fc27f, 'Eintracht Frankfurt')
        m = match_name_subseq(fd, rows, lambda y, r: fc27_age_ok(y, r.get('age')))
        self.assertIsNotNone(m)
        self.assertEqual(m['ovr'], 72)


class TestMatchFc27Round13(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc27f = load_fc27_full(ROOT / 'raw/fc27_full_players.csv')
        cls.idx27f = build_index(cls.fc27f)
        cls.f27f_club = {}
        for r in cls.fc27f:
            cls.f27f_club.setdefault(r['club'], []).append(r)
        cls.fc27 = load_fc27(ROOT / 'raw/fc27_players_database.csv')
        cls.rare = [r for r in cls.fc27 if r.get('rarity') == 'Rare']
        cls.idx27r = build_index(cls.rare)
        cls.rare_club = {}
        for r in cls.rare:
            cls.rare_club.setdefault(r['club'], []).append(r)

    def test_full_file_wins_over_kaggle(self):
        # Dylan Connolly: Kaggle Rare says 85, the full file says 59
        # (corrupted Kaggle row); the full file must win.
        fd = _fd('Dylan Connolly', 'Galway United F.C.', 'MF', 1995)
        row, label, _key, alt = match_fc27(fd, self.idx27f, self.f27f_club,
                                           self.idx27r, self.rare_club)
        self.assertIsNotNone(row)
        self.assertEqual(label, 'FC27full')
        self.assertEqual(row['ovr'], 59)
        self.assertIsNotNone(alt)
        self.assertEqual(alt['ovr'], 85)

    def test_valverde_via_fc27(self):
        fd = _fd('Fede Valverde', 'Real Madrid CF', 'MF', 1998)
        row, label, _key, _alt = match_fc27(fd, self.idx27f, self.f27f_club,
                                            self.idx27r, self.rare_club)
        self.assertIsNotNone(row)
        self.assertEqual(row['ovr'], 87)

    def test_no_match_for_academy_player(self):
        fd = _fd('Max Dowman', 'Arsenal F.C.', 'FW', 2009)
        row, _label, _key, _alt = match_fc27(fd, self.idx27f, self.f27f_club,
                                             self.idx27r, self.rare_club)
        self.assertIsNone(row)


if __name__ == '__main__':
    unittest.main()
