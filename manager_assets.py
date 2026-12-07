"""Offline coach and stadium inventory; provisional economy."""
from match import Tactics
import random

class Assets:
    def __init__(self,db,coaches,stadiums,seed=None):
        self.db=db
        self.coaches={str(c['id']):c for c in coaches}
        self.stadiums={str(s['id']):s for s in stadiums}
        self.rng=random.Random(seed)
        db.executescript("""
        CREATE TABLE IF NOT EXISTS manager_asset(kind TEXT NOT NULL CHECK(kind IN ('coach','stadium')),asset_id TEXT NOT NULL,PRIMARY KEY(kind,asset_id));
        CREATE TABLE IF NOT EXISTS manager_venue(id INTEGER PRIMARY KEY CHECK(id=1),stadium TEXT,occupancy REAL NOT NULL DEFAULT .5 CHECK(occupancy BETWEEN 0 AND 1));
        INSERT OR IGNORE INTO manager_venue(id) VALUES(1);
        CREATE TABLE IF NOT EXISTS fan_result(match_id TEXT PRIMARY KEY,result TEXT NOT NULL);
        """)
    def coach_tactics(self,c):
        return Tactics(**c['tactics'])
    def open_pack(self,kind):
        if kind not in ('coach','stadium'): raise ValueError('kind')
        catalog=self.coaches if kind=='coach' else self.stadiums
        cost=1200 if kind=='coach' else 1500
        with self.db:
            owned={r[0] for r in self.db.execute('SELECT asset_id FROM manager_asset WHERE kind=?',(kind,))}
            if kind=='coach':
                row=self.db.execute('SELECT coach FROM manager_account WHERE id=1').fetchone()
                if row and row[0]: owned.add(str(row[0]))
            pool=[k for k in catalog if k not in owned]
            if not pool: raise ValueError('all assets owned')
            chosen=self.rng.choice(pool)
            if kind=='coach': self.coach_tactics(catalog[chosen])
            elif int(catalog[chosen]['capacity'])<=0: raise ValueError('capacity')
            if not self.db.execute('UPDATE manager_account SET coins=coins-? WHERE id=1 AND coach IS NOT NULL AND coins>=?',(cost,cost)).rowcount: raise ValueError('insufficient coins')
            self.db.execute('INSERT INTO manager_asset VALUES(?,?)',(kind,chosen))
        return chosen
    def equip(self,kind,asset):
        asset=str(asset)
        with self.db:
            if kind=='coach':
                current=self.db.execute('SELECT coach FROM manager_account WHERE id=1').fetchone()[0]
                if current and str(current) in self.coaches:
                    self.db.execute("INSERT OR IGNORE INTO manager_asset VALUES('coach',?)",(str(current),))
            if not self.db.execute('SELECT 1 FROM manager_asset WHERE kind=? AND asset_id=?',(kind,asset)).fetchone(): raise ValueError('not owned')
            if kind=='coach':
                tactics=self.coach_tactics(self.coaches[asset])
                self.db.execute('UPDATE manager_account SET coach=?,formation=? WHERE id=1',(asset,tactics.formation))
                if self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='squad_slot'").fetchone():
                    self.db.execute('DELETE FROM squad_slot')
            elif kind=='stadium':
                self.db.execute('UPDATE manager_venue SET stadium=? WHERE id=1',(asset,))
            else: raise ValueError('kind')
    def attendance(self):
        stadium,occ=self.db.execute('SELECT stadium,occupancy FROM manager_venue WHERE id=1').fetchone()
        capacity=int(self.stadiums[stadium]['capacity']) if stadium else 0
        return {'stadium':stadium,'capacity':capacity,'occupancy':occ,'fans':round(capacity*occ)}
    def record_result(self,match_id,result):
        if not match_id or result not in ('win','draw','loss'): raise ValueError('result')
        with self.db:
            if not self.db.execute('INSERT OR IGNORE INTO fan_result VALUES(?,?)',(match_id,result)).rowcount:return False
            delta={'win':.06,'draw':.01,'loss':-.05}[result]
            self.db.execute('UPDATE manager_venue SET occupancy=max(.15,min(1,occupancy+?)) WHERE id=1',(delta,))
        return True
