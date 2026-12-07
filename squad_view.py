"""UI-independent squad commands for the approved Manager layout."""
from squad import chemistry
from match import FORMATIONS

class SquadView:
    def __init__(self,squad,coach=None):
        self.squad=squad
        self.db=squad.db
        self.coach=coach
    def formation(self):
        row=self.db.execute('SELECT formation FROM manager_account WHERE id=1').fetchone()
        if not row or row[0] not in FORMATIONS: raise ValueError('coach required')
        return row[0]
    def inventory(self):
        conditions=self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='manager_condition'").fetchone()
        rows=self.db.execute('SELECT id,version_id,first_owner FROM owned_card ORDER BY id').fetchall()
        result=[]
        for oid,vid,first in rows:
            c=dict(self.squad.catalog[str(vid)],owned_id=oid,first_owner=bool(first))
            state=self.db.execute('SELECT energy,injured FROM manager_condition WHERE owned_id=?',(oid,)).fetchone() if conditions else None
            c.update(energy=state[0] if state else 100,injured=bool(state[1]) if state else False)
            result.append(c)
        return result
    def preview(self,ids):
        formation=self.formation()
        if len(ids)!=11: raise ValueError('eleven slots required')
        inventory={c['owned_id']:c for c in self.inventory()}
        if any(i not in inventory for i in ids): raise ValueError('not owned')
        cards=[inventory[i] for i in ids]
        if cards[0]['position']!='GK': raise ValueError('goalkeeper required')
        scores,total=chemistry(cards,formation,self.coach)
        return dict(formation=formation,chemistry=total,bonding=self.squad.bonding(ids),slots=[dict(card=c,role=role,chemistry=score,out_of_position=c['position']!=role) for c,role,score in zip(cards,FORMATIONS[formation],scores)],ready=not any(c['injured'] for c in cards))
    def save(self,ids):
        state=self.preview(ids)
        self.squad.save(ids)
        return state
    def current(self):
        ids=[r[0] for r in self.db.execute('SELECT owned_id FROM squad_slot ORDER BY slot')]
        return self.preview(ids) if len(ids)==11 else dict(formation=self.formation(),slots=[],ready=False)
    def swap(self,a,b):
        ids=[r[0] for r in self.db.execute('SELECT owned_id FROM squad_slot ORDER BY slot')]
        if len(ids)!=11 or not 0<=a<11 or not 0<=b<11: raise ValueError('invalid slots')
        ids[a],ids[b]=ids[b],ids[a]
        return self.save(ids)
    def replace(self,slot,owned_id):
        ids=[r[0] for r in self.db.execute('SELECT owned_id FROM squad_slot ORDER BY slot')]
        if len(ids)!=11 or not 0<=slot<11: raise ValueError('invalid slot')
        ids[slot]=owned_id
        return self.save(ids)
