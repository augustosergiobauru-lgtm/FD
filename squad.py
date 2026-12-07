"""Offline squad rules. Catalog metadata is supplied by the caller."""
from collections import Counter
from itertools import combinations
from match import FORMATIONS

def chemistry(cards,formation,coach=None):
    slots=FORMATIONS[formation]
    if len(cards)!=11 or len({c['owned_id'] for c in cards})!=11 or len({c['person_id'] for c in cards})!=11:
        raise ValueError('eleven distinct players required')
    eligible=[c for c,role in zip(cards,slots) if c['position']==role]
    counts={k:Counter(c[k] for c in eligible if c.get(k)) for k in ('club','league','nation')}
    if coach:
        for k in ('league','nation'):
            if coach.get(k): counts[k][coach[k]]+=1
    thresholds={'club':(2,4,7),'league':(3,5,8),'nation':(2,5,8)}
    scores=[]
    for c,role in zip(cards,slots):
        points=sum(sum(counts[k][c.get(k)]>=n for n in thresholds[k]) for k in thresholds) if c['position']==role else 0
        scores.append(min(3,points))
    return scores,sum(scores)

class Squad:
    def __init__(self,db,catalog):
        self.db=db
        self.catalog={str(c['id']):c for c in catalog}
        db.executescript("""
        CREATE TABLE IF NOT EXISTS squad_slot(slot INTEGER PRIMARY KEY CHECK(slot BETWEEN 0 AND 10),owned_id INTEGER UNIQUE NOT NULL REFERENCES owned_card(id));
        CREATE TABLE IF NOT EXISTS pair_games(a INTEGER,b INTEGER,games INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(a,b),CHECK(a<b));
        CREATE TABLE IF NOT EXISTS bonding_match(match_id TEXT PRIMARY KEY);
        """)
    def save(self,ids):
        row=self.db.execute('SELECT formation FROM manager_account WHERE id=1').fetchone()
        if not row or not row[0]: raise ValueError('no coach')
        cards=[]
        for owned in ids:
            r=self.db.execute('SELECT version_id FROM owned_card WHERE id=?',(owned,)).fetchone()
            if not r: raise ValueError('card not owned')
            cards.append(dict(self.catalog[str(r[0])],owned_id=owned))
        if not cards or cards[0]['position']!='GK': raise ValueError('goalkeeper required')
        result=chemistry(cards,row[0])
        with self.db:
            self.db.execute('DELETE FROM squad_slot')
            self.db.executemany('INSERT INTO squad_slot VALUES(?,?)',enumerate(ids))
        return result
    def record_match(self,match_id,participants):
        ids=sorted(set(participants))
        if not match_id or len(ids)<2 or len(ids)>16: raise ValueError('invalid participants')
        for i in ids:
            if not self.db.execute('SELECT 1 FROM owned_card WHERE id=?',(i,)).fetchone(): raise ValueError('card not owned')
        with self.db:
            if not self.db.execute('INSERT OR IGNORE INTO bonding_match VALUES(?)',(match_id,)).rowcount:return False
            self.db.executemany('INSERT INTO pair_games VALUES(?,?,1) ON CONFLICT(a,b) DO UPDATE SET games=games+1',list(combinations(ids,2)))
        return True
    def bonding(self,ids):
        pairs=list(combinations(sorted(set(ids)),2))
        if not pairs:return 0.
        total=0.
        for a,b in pairs:
            row=self.db.execute('SELECT games FROM pair_games WHERE a=? AND b=?',(a,b)).fetchone()
            total+=min(1,(row[0] if row else 0)/30)
        return total/len(pairs)
