import unittest,tempfile
from pathlib import Path
from datetime import date
from manager_session import ManagerSession
from manager_match import ManagerMatches
from match import demo_team
from daily_challenge import daily
from recovery import Recovery

class Integration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=str(Path(self.tmp.name)/'save.sqlite')
        keys=('pace','finishing','passing','dribbling','defending','physical','mentality','goalkeeping')
        self.catalog=[dict(id=f'{pos}-{i}',person_id=f'{pos}-{i}',position=pos,ovr=ovr,attributes=dict.fromkeys(keys,ovr),club='A',league='L',nation='N') for pos in ('GK','DF','MF','FW') for i,ovr in enumerate([60]*12+[70,80,90])]
        self.s=ManagerSession(self.path,self.catalog,42)
        self.s.manager.starter('coach','4-4-2')
        self.m=ManagerMatches(self.s,[dict(id='coach',tactics={'formation':'4-4-2'},league='L',nation='N')],[])
        self.ids=[r[0] for r in self.s.inventory()]
        self.m.squad.save(self.ids)
    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()
    def test_match_reward_once(self):
        before=self.s.manager.balance()
        r=self.m.play('fixture1',demo_team('opponent'),seed=42)
        self.assertEqual(r['minute'],90)
        self.assertEqual(self.s.manager.balance(),before+r['coins'])
        self.assertEqual(self.m.play('fixture1',demo_team('opponent')),r)
        self.assertEqual(self.s.manager.balance(),before+r['coins'])
        self.assertEqual(self.s.db.execute('SELECT count(*) FROM manager_condition').fetchone()[0],11)
    def test_daily_once_no_condition_change(self):
        day=date(2026,12,7)
        before=self.s.db.execute('SELECT * FROM manager_condition').fetchall()
        self.assertTrue(self.s.claim_daily(day,3,0))
        self.assertFalse(self.s.claim_daily(day,3,0))
        self.assertEqual(before,self.s.db.execute('SELECT * FROM manager_condition').fetchall())
    def test_pack_and_save(self):
        before=len(self.s.inventory())
        self.s.manager.open_pack('bronze')
        self.assertEqual(len(self.s.inventory()),before+3)
        self.assertEqual(self.s.manager.balance(),600)
        with __import__('sqlite3').connect(self.path) as other:
            self.assertEqual(other.execute('SELECT count(*) FROM owned_card').fetchone()[0],before+3)
    def test_recovery(self):
        r=Recovery(self.s.db)
        oid=self.ids[0]
        with self.s.db:self.s.db.execute('INSERT INTO manager_condition VALUES(?,30,1)',(oid,))
        r.grant('fitness',1);r.grant('medical',1)
        r.use('fitness',oid);r.use('medical',oid)
        self.assertEqual(self.s.db.execute('SELECT energy,injured FROM manager_condition WHERE owned_id=?',(oid,)).fetchone(),(70,0))
        with self.assertRaises(ValueError):r.use('fitness',oid)

if __name__=='__main__':unittest.main()
