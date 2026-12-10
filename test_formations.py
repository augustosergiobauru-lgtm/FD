"""Testes da ampliação do motor para 19 formações (10/12/2026).

Antes o motor só aceitava 4-4-2, 4-3-3 e 3-5-2; agora aceita todas as
formações comuns de 11 jogadores. Cada formação tem 11 slots, GK
primeiro, DF+MF+FW=10, e uma partida simulada tem que rodar com ela.
"""
import unittest
from match import FORMATIONS, Tactics, Match, demo_team

EXPECTED = {
    '4-4-2': (4, 4, 2), '4-3-3': (4, 3, 3), '3-5-2': (3, 5, 2),
    '4-2-3-1': (4, 5, 1), '4-1-4-1': (4, 5, 1),
    '4-2-2-2': (4, 4, 2), '4-1-2-1-2': (4, 4, 2),
    '3-4-3': (3, 4, 3), '3-4-2-1': (3, 6, 1),
    '3-4-1-2': (3, 5, 2), '3-3-3-1': (3, 6, 1),
    '5-3-2': (5, 3, 2), '5-4-1': (5, 4, 1), '5-2-3': (5, 2, 3),
    '4-5-1': (4, 5, 1), '4-4-1-1': (4, 5, 1),
    '3-6-1': (3, 6, 1), '4-3-2-1': (4, 5, 1),
    '4-3-1-2': (4, 4, 2),
}


class FormationTests(unittest.TestCase):
    def test_all_expected_present(self):
        self.assertEqual(set(FORMATIONS), set(EXPECTED))

    def test_slots_valid(self):
        for name, slots in FORMATIONS.items():
            with self.subTest(formation=name):
                self.assertEqual(len(slots), 11)
                self.assertEqual(slots[0], 'GK')
                self.assertEqual(slots.count('GK'), 1)
                df, mf, fw = EXPECTED[name]
                self.assertEqual(slots.count('DF'), df)
                self.assertEqual(slots.count('MF'), mf)
                self.assertEqual(slots.count('FW'), fw)
                self.assertEqual(df + mf + fw, 10)

    def test_invalid_formation_rejected(self):
        with self.assertRaises(ValueError):
            Tactics(formation='4-2-4')
        with self.assertRaises(ValueError):
            Tactics(formation='3-3-3')
        with self.assertRaises(ValueError):
            Tactics(formation='4-4-3')

    def test_match_runs_with_every_formation(self):
        for name in FORMATIONS:
            with self.subTest(formation=name):
                home = demo_team('A', 75, formation=name)
                away = demo_team('B', 70, formation='4-4-2')
                result = Match(home, away, seed=42).run()
                self.assertEqual(result['minute'], 90)

    def test_match_new_vs_new(self):
        result = Match(demo_team('A', 75, formation='4-2-3-1'),
                       demo_team('B', 70, formation='3-4-3'), seed=7).run()
        self.assertEqual(result['minute'], 90)
        self.assertEqual(sum(s['possession'] for s in result['stats']), 90)


if __name__ == '__main__':
    unittest.main()
