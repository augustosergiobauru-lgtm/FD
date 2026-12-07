"""Offline cosmetic kits. Only reviewed assets enter packs."""
import random
RARITIES=('bronze','silver','gold','elite','historical','hero','icon','epic')
ODDS=(35,28,20,9,4,2,1.5,.5)
PRICE=600
class Kits:
    def __init__(self,db,catalog,seed=None):
        self.db=db
        self.catalog={str(c['id']):c for c in catalog if c.get('approved') and c.get('sprite') and c.get('reference') and c.get('license') and c.get('rarity') in RARITIES and c.get('variant') in ('home','away','third','gk')}
        self.rng=random.Random(seed)
        db.executescript("""
        CREATE TABLE IF NOT EXISTS owned_kit(kit_id TEXT PRIMARY KEY,first_owner INTEGER NOT NULL DEFAULT 1 CHECK(first_owner=1));
        CREATE TABLE IF NOT EXISTS equipped_kit(slot TEXT PRIMARY KEY CHECK(slot IN ('home','away','gk')),kit_id TEXT NOT NULL REFERENCES owned_kit(kit_id));
        """)
    def open_pack(self):
        with self.db:
            owned={r[0] for r in self.db.execute('SELECT kit_id FROM owned_kit')}
            pools={r:[k for k,c in self.catalog.items() if c['rarity']==r and k not in owned] for r in RARITIES}
            available=[r for r in RARITIES if pools[r]]
            if not available: raise ValueError('no new reviewed kits')
            if not self.db.execute('UPDATE manager_account SET coins=coins-? WHERE id=1 AND coins>=?',(PRICE,PRICE)).rowcount: raise ValueError('insufficient coins')
            rarity=self.rng.choices(available,weights=[ODDS[RARITIES.index(r)] for r in available])[0]
            kit=self.rng.choice(pools[rarity])
            self.db.execute('INSERT INTO owned_kit(kit_id) VALUES(?)',(kit,))
            return self.catalog[kit]
    def equip(self,slot,kit):
        kit=str(kit)
        if slot not in ('home','away','gk') or kit not in self.catalog: raise ValueError('kit')
        if (slot=='gk')!=(self.catalog[kit]['variant']=='gk'): raise ValueError('wrong variant')
        with self.db:
            if not self.db.execute('SELECT 1 FROM owned_kit WHERE kit_id=?',(kit,)).fetchone(): raise ValueError('not owned')
            if self.db.execute('SELECT 1 FROM equipped_kit WHERE kit_id=? AND slot<>?',(kit,slot)).fetchone(): raise ValueError('already equipped')
            self.db.execute('INSERT INTO equipped_kit VALUES(?,?) ON CONFLICT(slot) DO UPDATE SET kit_id=excluded.kit_id',(slot,kit))
    def equipped(self):
        return {slot:self.catalog[k] for slot,k in self.db.execute('SELECT slot,kit_id FROM equipped_kit') if k in self.catalog}
