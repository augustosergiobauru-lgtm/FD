"""Offline Manager prototype. Catalog entries must be supplied by caller."""
import random, sqlite3
from match import FORMATIONS
PACKS={'bronze':(400,3,{'bronze':90,'silver':10}),
       'silver':(900,3,{'bronze':15,'silver':75,'gold':10}),
       'gold':(2000,3,{'silver':25,'gold':70,'elite':5})}
def rarity(ovr):
    if not 1<=ovr<=99: raise ValueError('OVR')
    return 'bronze' if ovr<=64 else 'silver' if ovr<=74 else 'gold' if ovr<=84 else 'elite'

class Manager:
    def __init__(self,db,catalog,seed=None):
        self.db=db
        self.rng=random.Random(seed)
        self.catalog=list(catalog)
        if len({c['id'] for c in self.catalog})!=len(self.catalog): raise ValueError('duplicate catalog')
        self.pools={r:[c for c in self.catalog if rarity(c['ovr'])==r] for r in ('bronze','silver','gold','elite')}
        db.executescript("""
        CREATE TABLE IF NOT EXISTS manager_account(id INTEGER PRIMARY KEY CHECK(id=1),coins INTEGER NOT NULL CHECK(coins>=0),coach TEXT,formation TEXT);
        INSERT OR IGNORE INTO manager_account VALUES(1,0,NULL,NULL);
        CREATE TABLE IF NOT EXISTS owned_card(id INTEGER PRIMARY KEY,version_id TEXT NOT NULL,first_owner INTEGER NOT NULL DEFAULT 1 CHECK(first_owner=1));
        CREATE TABLE IF NOT EXISTS reward_claim(match_id TEXT PRIMARY KEY,coins INTEGER NOT NULL);
        """)
    def balance(self):
        return self.db.execute('SELECT coins FROM manager_account WHERE id=1').fetchone()[0]
    def starter(self,coach,formation):
        # Slots vêm do motor (match.FORMATIONS) — não duplicar o dicionário
        # aqui: antes manager.py tinha só 4-4-2/4-3-3/3-5-2 hardcoded e
        # divergia do motor quando ele foi ampliado (10/12/2026).
        slots = FORMATIONS
        if formation not in slots or not coach: raise ValueError('coach')
        chosen=[]
        people=set()
        for role in slots[formation]:
            pool=[c for c in self.pools['bronze'] if c['position']==role and c['id'] not in chosen and c.get('person_id',c['id']) not in people]
            if not pool:
                pool=[c for c in self.pools['silver'] if c['position']==role and c['id'] not in chosen and c.get('person_id',c['id']) not in people]
            if not pool: raise ValueError('insufficient starter catalog')
            card=self.rng.choice(pool)
            chosen.append(card['id'])
            people.add(card.get('person_id',card['id']))
        with self.db:
            cur=self.db.execute('UPDATE manager_account SET coach=?,formation=?,coins=1000 WHERE id=1 AND coach IS NULL',(coach,formation))
            if cur.rowcount!=1: raise ValueError('starter already claimed')
            self.db.executemany('INSERT INTO owned_card(version_id) VALUES(?)',[(c,) for c in chosen])
        return chosen
    def open_pack(self,name):
        cost,count,odds=PACKS[name]
        if any(not self.pools[r] for r in odds): raise ValueError('incomplete catalog')
        chosen=[self.rng.choice(self.pools[self.rng.choices(list(odds),weights=list(odds.values()))[0]])['id'] for _ in range(count)]
        with self.db:
            cur=self.db.execute('UPDATE manager_account SET coins=coins-? WHERE id=1 AND coach IS NOT NULL AND coins>=?',(cost,cost))
            if cur.rowcount!=1: raise ValueError('insufficient coins or no starter')
            self.db.executemany('INSERT INTO owned_card(version_id) VALUES(?)',[(c,) for c in chosen])
        return chosen
    def reward(self,match_id,result,home,occupancy):
        if not match_id or result not in ('win','draw','loss') or not 0<=occupancy<=1: raise ValueError('reward')
        coins=round({'win':300,'draw':180,'loss':100}[result]*(1+.5*occupancy if home else 1))
        with self.db:
            if self.db.execute('SELECT coach FROM manager_account WHERE id=1').fetchone()[0] is None: raise ValueError('no starter')
            cur=self.db.execute('INSERT OR IGNORE INTO reward_claim VALUES(?,?)',(match_id,coins))
            if not cur.rowcount:return 0
            self.db.execute('UPDATE manager_account SET coins=coins+? WHERE id=1',(coins,))
        return coins

