"""Offline draft and SBC rules; reward delivery uses a transactional callback."""
import random
from match import FORMATIONS
from squad import chemistry

class Draft:
    def __init__(self,catalog,formation,seed=None):
        self.slots=FORMATIONS[formation]
        self.catalog=list(catalog)
        self.rng=random.Random(seed)
        self.cards=[]
        self.offers=None
        self.wins=0
        self.finished=False
        self.matches=set()
    def offer(self):
        if len(self.cards)==11: raise ValueError('complete')
        if self.offers is None:
            used={c['person_id'] for c in self.cards}
            pool={}
            for c in self.catalog:
                if c['position']==self.slots[len(self.cards)] and c['person_id'] not in used:
                    pool.setdefault(c['person_id'],c)
            if len(pool)<5: raise ValueError('insufficient catalog')
            self.offers=self.rng.sample(list(pool.values()),5)
        return [dict(c) for c in self.offers]
    def pick(self,index):
        if self.offers is None or not 0<=index<5: raise ValueError('offer')
        self.cards.append(self.offers[index])
        self.offers=None
    def result(self,match_id,won):
        if self.finished or len(self.cards)!=11 or not match_id or match_id in self.matches or type(won)!=bool: raise ValueError('match')
        self.matches.add(match_id)
        self.wins+=int(won)
        self.finished=not won or self.wins==4
    def reward(self):
        if not self.finished: raise ValueError('unfinished')
        return {'coins':[200,500,1000,2000,4000][self.wins],
                'pack':[None,'bronze','silver','gold','gold'][self.wins]}

def validate_sbc(cards,formation,min_ovr,min_chem,required_nation=None,min_nation=0):
    if len(cards)!=11: return False
    _,chem=chemistry(cards,formation)
    return (sum(c['ovr'] for c in cards)>=11*min_ovr and chem>=min_chem
        and (not required_nation or sum(c.get('nation')==required_nation for c in cards)>=min_nation))

def submit_sbc(db,challenge_id,owned_ids,catalog,rules,reward,grant):
    """grant must write using the same transaction without committing."""
    if not challenge_id or len(owned_ids)!=11 or len(set(owned_ids))!=11: raise ValueError('submission')
    db.execute('CREATE TABLE IF NOT EXISTS sbc_claim(challenge_id TEXT PRIMARY KEY)')
    with db:
        cards=[]
        for oid in owned_ids:
            row=db.execute('SELECT version_id FROM owned_card WHERE id=?',(oid,)).fetchone()
            if not row: raise ValueError('not owned')
            cards.append(dict(catalog[str(row[0])],owned_id=oid))
        if not validate_sbc(cards,**rules): raise ValueError('requirements')
        if not db.execute('INSERT OR IGNORE INTO sbc_claim VALUES(?)',(challenge_id,)).rowcount: raise ValueError('already claimed')
        for oid in owned_ids:
            db.execute('DELETE FROM squad_slot WHERE owned_id=?',(oid,))
            db.execute('DELETE FROM pair_games WHERE a=? OR b=?',(oid,oid))
            db.execute('DELETE FROM owned_card WHERE id=?',(oid,))
        grant(db,reward)
    return True
