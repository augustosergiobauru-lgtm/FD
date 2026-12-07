"""Shared offline Manager save and atomic daily rewards."""
import sqlite3
from manager import Manager, PACKS
from daily_challenge import init_claims, claim

class ManagerSession:
    def __init__(self,path,catalog,seed=None):
        self.db=sqlite3.connect(path)
        try:
            self.db.execute('PRAGMA foreign_keys=ON')
            self.db.execute('PRAGMA journal_mode=WAL')
            self.manager=Manager(self.db,catalog,seed)
            init_claims(self.db)
        except Exception:
            self.db.close()
            raise
    def grant(self,db,reward):
        if db is not self.db: raise ValueError('wrong save')
        if not db.execute('SELECT 1 FROM manager_account WHERE id=1 AND coach IS NOT NULL').fetchone(): raise ValueError('starter required')
        kind=reward['kind']
        if kind=='coins':
            amount=reward['coins']
            if type(amount)!=int or amount<=0: raise ValueError('coins')
            db.execute('UPDATE manager_account SET coins=coins+? WHERE id=1',(amount,))
            return
        if kind=='player':
            pool=[c for c in self.manager.catalog if c['ovr']>=reward['min_ovr']]
            if not pool: raise ValueError('empty player pool')
            cards=[self.manager.rng.choice(pool)]
        elif kind=='pack':
            _,count,odds=PACKS[reward['pack']]
            if any(not self.manager.pools[r] for r in odds): raise ValueError('incomplete pack pool')
            cards=[self.manager.rng.choice(self.manager.pools[self.manager.rng.choices(list(odds),weights=list(odds.values()))[0]]) for _ in range(count)]
        else: raise ValueError('reward kind')
        db.executemany('INSERT INTO owned_card(version_id) VALUES(?)',[(c['id'],) for c in cards])
    def claim_daily(self,day,goals_for,goals_against):
        return claim(self.db,day,goals_for,goals_against,self.grant)
    def inventory(self):
        return self.db.execute('SELECT id,version_id,first_owner FROM owned_card ORDER BY id').fetchall()
    def close(self):
        self.db.close()
