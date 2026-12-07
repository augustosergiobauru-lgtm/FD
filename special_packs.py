"""Special packs: only reviewed cards, virtual coins, explicit odds."""
from legends import approved_pool
import random
PACKS={'historical':(3000,{'historical':100}),'hero':(5000,{'historical':70,'hero':30}),'icon':(8000,{'historical':55,'hero':35,'icon':10})}
class SpecialPacks:
    def __init__(self,manager,legend_db,seed=None):
        self.manager=manager
        self.db=manager.db
        self.legend_db=legend_db
        self.rng=random.Random(seed)
    def catalog(self):
        return [dict(c,styles=c['playstyles'],rarity=c['kind']) for c in approved_pool(self.legend_db)]
    def open(self,name):
        cost,odds=PACKS[name]
        cards=self.catalog()
        pools={k:[c for c in cards if c['kind']==k] for k in odds}
        if any(not p for p in pools.values()):raise ValueError('special catalog incomplete')
        known={c['id'] for c in self.manager.catalog}
        if any(c['id'] not in known for p in pools.values() for c in p):raise ValueError('special cards not integrated in manager catalog')
        kind=self.rng.choices(list(odds),weights=list(odds.values()))[0]
        card=self.rng.choice(pools[kind])
        with self.db:
            if not self.db.execute('UPDATE manager_account SET coins=coins-? WHERE id=1 AND coach IS NOT NULL AND coins>=?',(cost,cost)).rowcount:raise ValueError('insufficient coins')
            self.db.execute('INSERT INTO owned_card(version_id) VALUES(?)',(card['id'],))
        return card
