"""Persistent lineup roles and bench, independent of UI."""
ROLES=('captain','penalty','free_kick','corner_left','corner_right')
class SquadRoles:
    def __init__(self,squad):
        self.squad=squad
        self.db=squad.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS squad_bench(slot INTEGER PRIMARY KEY CHECK(slot BETWEEN 0 AND 6),owned_id INTEGER UNIQUE NOT NULL REFERENCES owned_card(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS squad_role(role TEXT PRIMARY KEY CHECK(role IN ('captain','penalty','free_kick','corner_left','corner_right')),owned_id INTEGER NOT NULL REFERENCES owned_card(id) ON DELETE CASCADE);
        """)
    def starters(self):
        return [r[0] for r in self.db.execute('SELECT owned_id FROM squad_slot ORDER BY slot')]
    def card(self,oid):
        row=self.db.execute('SELECT version_id FROM owned_card WHERE id=?',(oid,)).fetchone()
        if not row: raise ValueError('not owned')
        return self.squad.catalog[str(row[0])]
    def save(self,bench,roles):
        starters=self.starters()
        if len(starters)!=11 or len(bench)>7: raise ValueError('lineup')
        ids=starters+list(bench)
        if len(set(ids))!=len(ids) or len({self.card(i)['person_id'] for i in ids})!=len(ids): raise ValueError('duplicate player')
        if any(k not in ROLES or v not in starters for k,v in roles.items()): raise ValueError('role requires starter')
        with self.db:
            self.db.execute('DELETE FROM squad_bench')
            self.db.execute('DELETE FROM squad_role')
            self.db.executemany('INSERT INTO squad_bench VALUES(?,?)',enumerate(bench))
            self.db.executemany('INSERT INTO squad_role VALUES(?,?)',roles.items())
    def current(self):
        starters=self.starters()
        people={self.card(i)['person_id'] for i in starters}
        bench=[]
        for (oid,) in self.db.execute('SELECT owned_id FROM squad_bench ORDER BY slot'):
            person=self.card(oid)['person_id']
            if person not in people:
                bench.append(oid)
                people.add(person)
        roles={k:v for k,v in self.db.execute('SELECT role,owned_id FROM squad_role') if v in starters}
        return dict(bench=bench,roles=roles)
    def recommendations(self):
        cards=[(i,self.card(i)) for i in self.starters()]
        def score(c,weights):
            return sum(c['attributes'][k]*v for k,v in weights.items())
        weights={'captain':{'mentality':.8,'physical':.2},'penalty':{'finishing':.7,'mentality':.3},'free_kick':{'finishing':.4,'passing':.4,'mentality':.2},'corner_left':{'passing':.8,'mentality':.2},'corner_right':{'passing':.8,'mentality':.2}}
        return {role:max(cards,key=lambda p:score(p[1],w))[0] for role,w in weights.items()} if cards else {}
