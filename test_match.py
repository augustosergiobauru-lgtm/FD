import unittest
from match import *
class MatchTests(unittest.TestCase):
    def match(self,seed=42,weather='dry'):
        return Match(demo_team('A',75,True),demo_team('B',70),seed,weather)
    def test_repeat(self):
        self.assertEqual(self.match().run(),self.match().run())
    def test_invariants(self):
        for seed in range(60):
            m=self.match(seed);r=m.run()
            self.assertEqual(r['minute'],90)
            self.assertFalse(m.step())
            self.assertEqual(sum(s['possession'] for s in r['stats']),90)
            for i,s in enumerate(r['stats']):
                self.assertLessEqual(r['score'][i],s['on_target'])
                self.assertLessEqual(s['on_target'],s['shots'])
                self.assertLessEqual(s['completed'],s['passes'])
                self.assertEqual(r['score'][i],sum(e['event']=='goal' and e['side']==i for e in r['events']))
    def test_formation(self):
        m=self.match()
        with self.assertRaises(ValueError):m.change_tactics(0,Tactics(formation='4-3-3'))
        m.change_tactics(0,Tactics(pressing=90))
        self.assertEqual(m.teams[0].tactics.pressing,90)
    def test_substitution(self):
        m=self.match();p=demo_team('C').players[1];m.teams[0].bench.append(p)
        m.substitute(0,1,p.id)
        self.assertEqual(m.teams[0].players[1],p)
        with self.assertRaises(ValueError):m.substitute(0,1,p.id)
    def test_energy_and_style(self):
        m=self.match();m.run()
        self.assertTrue(all(0<=p.energy<100 for t in m.teams for p in t.players))
        p=m.teams[0].players[0];self.assertGreater(m.chance(p,'close_save',.5),.5)
    def test_strength(self):
        a=b=0
        for seed in range(200):
            m=Match(demo_team('A',90),demo_team('B',60),seed)
            x,y=m.run()['score'];a+=x;b+=y
        self.assertGreater(a,b)
if __name__=='__main__':unittest.main()
