import unittest
from nation_codes import normalize_code

class NationCodes(unittest.TestCase):
    def test_fifa_codes_kept(self):
        for v in ('ENG','SCO','WAL','NIR','FRA','BRA','ARG','ITA','ESP'):
            self.assertEqual(normalize_code(v), v)
    def test_fifa_alias_codes(self):
        self.assertEqual(normalize_code('GER'), 'DEU')
        self.assertEqual(normalize_code('NED'), 'NLD')
        self.assertEqual(normalize_code('URU'), 'URY')
        self.assertEqual(normalize_code('IRE'), 'IRL')
    def test_country_names(self):
        self.assertEqual(normalize_code('France'), 'FRA')
        self.assertEqual(normalize_code('Germany'), 'DEU')
        self.assertEqual(normalize_code('Brazil'), 'BRA')
        self.assertEqual(normalize_code('Japan'), 'JPN')
        self.assertEqual(normalize_code('Russia'), 'RUS')
        self.assertEqual(normalize_code('Turkey'), 'TUR')
    def test_flag_captions(self):
        self.assertEqual(normalize_code('Vlag van Nederland'), 'NLD')
        self.assertEqual(normalize_code('Drapeau de la France'), 'FRA')
        self.assertEqual(normalize_code('Vlag van België'), 'BEL')
    def test_ambiguous_is_none(self):
        for v in ('United Kingdom', 'United Kingdom of Great Britain and Ireland',
                  'Verenigd Koninkrijk', 'Great Britain', 'Brazilian/Croatian',
                  'Chile Argentina', '-', '11-07-1983', None, ''):
            self.assertIsNone(normalize_code(v))
    def test_historical_states(self):
        self.assertEqual(normalize_code('Yugoslavia'), 'YUG')
        self.assertEqual(normalize_code('Czechoslovakia'), 'CSK')
        self.assertEqual(normalize_code('West Germany'), 'DEU')
        self.assertEqual(normalize_code('Soviet Union'), 'URS')

if __name__ == '__main__':
    unittest.main()
