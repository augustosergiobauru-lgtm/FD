"""Manager match adapter. Opponent supplied by caller; no Android bridge yet."""
from copy import deepcopy
import json
from match import Player, Team, Match
from squad import Squad, chemistry
from manager_assets import Assets

class ManagerMatches:
    def __init__(self,session,coaches,stadiums):
        self.session=session
        self.db=session.db
        self.squad=Squad(self.db,session.manager.catalog)
        self.assets=Assets(self.db,coaches,stadiums)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS manager_condition(owned_id INTEGER PRIMARY KEY,energy REAL NOT NULL CHECK(energy BETWEEN 0 AND 100),injured INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS manager_match_result(id TEXT PRIMARY KEY,result TEXT NOT NULL);
        """)
    def play(self,match_id,opponent,home=True,seed=1,weather='dry'):
        if not match_id: raise ValueError('match id')
        previous=self.db.execute('SELECT result FROM manager_match_result WHERE id=?',(match_id,)).fetchone()
        if previous:return json.loads(previous[0])
        coach_id,formation=self.db.execute('SELECT coach,formation FROM manager_account WHERE id=1').fetchone()
        coach=self.assets.coaches[str(coach_id)]
        tactics=self.assets.coach_tactics(coach)
        if tactics.formation!=formation: raise ValueError('formation mismatch')
        rows=self.db.execute('SELECT s.owned_id,o.version_id FROM squad_slot s JOIN owned_card o ON o.id=s.owned_id ORDER BY s.slot').fetchall()
        cards=[dict(self.squad.catalog[str(v)],owned_id=i) for i,v in rows]
        _,chem=chemistry(cards,formation,coach)
        players=[]
        for c in cards:
            oid=c['owned_id']
            condition=self.db.execute('SELECT energy,injured FROM manager_condition WHERE owned_id=?',(oid,)).fetchone() or (100,0)
            if condition[1]: raise ValueError('injured starter')
            players.append(Player('owned:'+str(oid),c['position'],c['attributes'],c.get('styles',{}),energy=condition[0]))
        ids=[i for i,v in rows]
        occupancy=self.assets.attendance()['occupancy']
        team=Team('FD',players,tactics,chem,self.squad.bonding(ids),occupancy if home else 0)
        other=deepcopy(opponent)
        match=Match(team,other,seed,weather) if home else Match(other,team,seed,weather)
        result=match.run()
        a,b=result['score'] if home else result['score'][::-1]
        outcome='win' if a>b else 'loss' if a<b else 'draw'
        # One transaction: do not call helpers that independently commit.
        coins=round({'win':300,'draw':180,'loss':100}[outcome]*(1+.5*occupancy if home else 1))
        result.update(coins=coins,outcome=outcome)
        from itertools import combinations
        with self.db:
            self.db.execute('INSERT INTO manager_match_result VALUES(?,?)',(match_id,json.dumps(result)))
            self.db.execute('INSERT INTO reward_claim VALUES(?,?)',(match_id,coins))
            self.db.execute('UPDATE manager_account SET coins=coins+? WHERE id=1',(coins,))
            self.db.execute('INSERT INTO bonding_match VALUES(?)',(match_id,))
            self.db.executemany('INSERT INTO pair_games VALUES(?,?,1) ON CONFLICT(a,b) DO UPDATE SET games=games+1',list(combinations(sorted(ids),2)))
            self.db.execute('INSERT INTO fan_result VALUES(?,?)',(match_id,outcome))
            self.db.execute('UPDATE manager_venue SET occupancy=max(.15,min(1,occupancy+?)) WHERE id=1',({'win':.06,'draw':.01,'loss':-.05}[outcome],))
            self.db.executemany('INSERT INTO manager_condition VALUES(?,?,?) ON CONFLICT(owned_id) DO UPDATE SET energy=excluded.energy,injured=excluded.injured',[(oid,p.energy,int(p.injured)) for oid,p in zip(ids,players)])
        return result
