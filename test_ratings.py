import unittest, sqlite3, pathlib
from ratings import overall,estimate,rarity,stars,WEIGHTS
ROOT=pathlib.Path(__file__).resolve().parent
class Ratings(unittest.TestCase):
    def test_weights(self):
        for p,w in WEIGHTS.items():
            self.assertEqual(sum(w),100)
            self.assertEqual(overall(p,[75]*8),75)
    def test_award(self):
        for p in WEIGHTS:
            self.assertGreater(estimate(p,1,1)[0],estimate(p,1)[0])
    def test_positions(self):
        self.assertGreater(overall('GK',[50]*7+[90]),overall('FW',[50]*7+[90]))
    def test_boundaries(self):
        self.assertEqual([rarity(x) for x in (64,65,75,85)],['bronze','silver','gold','elite'])
        self.assertEqual([stars(x) for x in (50,60,68,76,84)],[1,2,3,4,5])
    def test_domestic_league_codes_and_balanced_positions(self):
        for pos in WEIGHTS:
            self.assertEqual(estimate(pos,1,None,'ENG-PL')[0],75)
            self.assertEqual(estimate(pos,1,None,'DEU-BL')[0],75)
            self.assertEqual(estimate(pos,1,None,'BRA-SA')[0],73)
            self.assertEqual(estimate(pos,2,None,'ENG-CH')[0],66)
            self.assertEqual(estimate(pos,1,None,'LUX-L1')[0],64)
    def test_database(self):
        with sqlite3.connect(ROOT/'fd_ratings.sqlite') as d:
            self.assertEqual(d.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(d.execute('PRAGMA foreign_key_check').fetchall(),[])
            self.assertEqual(d.execute('SELECT count(*) FROM attributes').fetchone()[0],8*d.execute('SELECT count(*) FROM versions').fetchone()[0])
            self.assertEqual(d.execute("SELECT count(*) FROM facecard_queue WHERE status<>'pending'").fetchone()[0],0)
            # Formações (10/12/2026): 191 treinadores famosos com formação real
            # documentada em coach_formations_evidence.json; resto continua sem
            # formação fixa (sorteada na hora do jogo, decisão Augusto 07/12/2026).
            self.assertEqual(d.execute('SELECT count(*) FROM coach_profiles WHERE formation IS NOT NULL').fetchone()[0],191)
if __name__=='__main__': unittest.main()
