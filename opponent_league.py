"""Select real club IDs from supplied reviewed catalog; simulate AI fixtures."""
import hashlib
import random
from copy import deepcopy
from match import Match

def select_clubs(catalog,division,user_club,count=19,seed=1):
    if division not in range(1,6) or count<1: raise ValueError('division/count')
    target=6-division
    pool={}
    for c in catalog:
        cid=str(c['id'])
        if cid!=str(user_club) and c.get('squad_ready') and 1<=c['stars']<=5:
            pool[cid]=c
    rng=random.Random(seed)
    candidates=list(pool.values())
    rng.shuffle(candidates)
    candidates.sort(key=lambda c:abs(c['stars']-target))
    if len(candidates)<count: raise ValueError('insufficient playable clubs')
    return [str(c['id']) for c in candidates[:count]]

class OpponentLeague:
    def __init__(self,calendar,team_factory):
        self.calendar=calendar
        self.db=calendar.db
        self.team_factory=team_factory
    def simulate_round(self,season,round_no):
        user=self.db.execute('SELECT user_club FROM fd_season WHERE id=?',(season,)).fetchone()
        if not user: raise ValueError('season')
        fixtures=self.db.execute('SELECT home,away FROM fd_fixture WHERE season=? AND round=? AND hg IS NULL ORDER BY home,away',(season,round_no)).fetchall()
        results=[]
        for home,away in fixtures:
            if user[0] in (home,away):continue
            seed=int.from_bytes(hashlib.sha256(repr((season,round_no,home,away)).encode()).digest()[:8],'big')
            rng=random.Random(seed)
            h=deepcopy(self.team_factory(home))
            a=deepcopy(self.team_factory(away))
            # Namespace IDs so opposing versions of a player cannot collide.
            for prefix,team in (('home:',h),('away:',a)):
                for p in team.players+team.bench:p.id=prefix+p.id
                for key in ('captain','penalty_taker','set_piece_taker'):
                    value=getattr(team,key)
                    if value is not None:setattr(team,key,prefix+value)
            result=Match(h,a,seed=seed,weather='rain' if rng.random()<.2 else 'dry').run()
            hg,ag=result['score']
            if self.calendar.record(season,round_no,home,away,hg,ag):
                results.append(dict(home=home,away=away,score=[hg,ag]))
        return results
