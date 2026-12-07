import unittest,sqlite3
from manager import Manager
from collection import Collection
from pack_store import PackStore
from season_calendar import SeasonCalendar
from division_progress import Divisions
from live_match import LiveMatch
from match import demo_team

class Extended(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.m=Manager(self.db,[dict(id=f'{p}-{i}',person_id=f'{p}-{i}',position=p,ovr=o,name=f'{p}-{i}') for p in ('GK','DF','MF','FW') for i,o in enumerate([60]*12+[70,80,90])],42)
        self.m.starter('coach','4-4-2')
    def tearDown(self):self.db.close()
    def test_store_collection(self):
        result=PackStore(self.m).purchase('bronze')
        self.assertEqual(result['balance'],600)
        self.assertEqual(len(result['reveal']),3)
        c=Collection(self.m)
        self.assertEqual(c.summary()['total'],14)
        oid=c.players()[0]['owned_id']
        c.favorite(oid)
        self.assertEqual(len(c.players(favorites=True)),1)
    def test_season(self):
        c=SeasonCalendar(self.db)
        c.create('s1',list('ABCDEF'),'A')
        self.assertEqual(self.db.execute('SELECT count(*) FROM fd_fixture').fetchone()[0],30)
        d=Divisions(c)
        with self.assertRaises(ValueError):d.finish('s1')
        for r,h,a in self.db.execute('SELECT round,home,away FROM fd_fixture').fetchall():
            c.record('s1',r,h,a,2 if h=='A' else 0,2 if a=='A' else 0)
        self.assertEqual(c.standings('s1')[0]['club'],'A')
        before=self.m.balance()
        result=d.finish('s1')
        self.assertEqual(result['next_division'],4)
        self.assertEqual(d.finish('s1'),result)
        self.assertEqual(self.m.balance(),before+2000)
    def test_live(self):
        live=LiveMatch(demo_team('A'),demo_team('B'))
        self.assertEqual(live.tick()['result']['minute'],0)
        live.tactics(pressing=75)
        live.set_speed(8)
        live.pause(False)
        for _ in range(12):state=live.tick()
        self.assertTrue(state['finished'])
        self.assertEqual(state['result']['minute'],90)

if __name__=='__main__':unittest.main()
