"""Store presentation model; purchases delegated to existing transactional services."""
from manager import PACKS,rarity
from special_packs import PACKS as SPECIAL
EFFECTS={'bronze':'copper','silver':'metal','gold':'gold_particles','elite':'blue_rays','historical':'retro','hero':'purple_burst','icon':'ivory_gold','epic':'cinematic_red'}
class PackStore:
    def __init__(self,manager,special=None):
        self.manager=manager
        self.special=special
    def offers(self):
        balance=self.manager.balance()
        offers=[]
        for name,(price,count,odds) in PACKS.items():
            ready=all(self.manager.pools.get(k) for k in odds)
            offers.append(dict(id=name,price=price,count=count,odds=dict(odds),available=bool(ready),affordable=balance>=price))
        if self.special:
            cards=self.special.catalog()
            known={c['id'] for c in self.manager.catalog}
            for name,(price,odds) in SPECIAL.items():
                ready=all(any(c['kind']==k and c['id'] in known for c in cards) for k in odds)
                offers.append(dict(id=name,price=price,count=1,odds=dict(odds),available=ready,affordable=balance>=price))
        return offers
    def purchase(self,name):
        offer=next((o for o in self.offers() if o['id']==name),None)
        if not offer or not offer['available'] or not offer['affordable']:raise ValueError('pack unavailable')
        if name in PACKS:
            ids=self.manager.open_pack(name)
            index={c['id']:c for c in self.manager.catalog}
            cards=[index[i] for i in ids]
        else:cards=[self.special.open(name)]
        return dict(balance=self.manager.balance(),reveal=[self.reveal(c) for c in cards])
    @staticmethod
    def reveal(card,reduced_motion=False):
        kind=card.get('kind') or card.get('rarity') or rarity(card['ovr'])
        return dict(card=card,rarity=kind,effect='fade' if reduced_motion else EFFECTS[kind],phases=['sealed','rarity','identity','attributes','complete'],skippable=True)
