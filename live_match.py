"""Interactive controller for the existing match engine; no visual changes."""
from copy import deepcopy
from dataclasses import replace
from match import Match

class LiveMatch:
    def __init__(self,home,away,user_side=0,seed=1,weather='dry'):
        if user_side not in (0,1): raise ValueError('side')
        self.match=Match(deepcopy(home),deepcopy(away),seed,weather)
        self.side=user_side
        self.paused=True
        self.speed=1
    def pause(self,value=True):
        self.paused=bool(value)
    def set_speed(self,value):
        if value not in (1,2,4,8): raise ValueError('speed')
        self.speed=value
    def tick(self):
        if not self.paused:
            for _ in range(self.speed):
                if not self.match.step(): break
        return self.snapshot()
    def substitute(self,slot,replacement):
        if not self.paused: raise ValueError('pause first')
        self.match.substitute(self.side,slot,replacement)
        return self.snapshot()
    def tactics(self,**changes):
        if not self.paused or self.match.minute>=90: raise ValueError('unavailable')
        if set(changes)-{'pressing','tempo','width','line','passing','mentality'}: raise ValueError('locked formation')
        team=self.match.teams[self.side]
        self.match.change_tactics(self.side,replace(team.tactics,**changes))
        return self.snapshot()
    def roles(self,captain=None,penalty=None,free_kick=None):
        if not self.paused or self.match.minute>=90: raise ValueError('unavailable')
        team=self.match.teams[self.side]
        active={p.id for p in self.match.active(self.side)}
        for value in (captain,penalty,free_kick):
            if value is not None and value not in active: raise ValueError('inactive player')
        if captain is not None: team.captain=captain
        if penalty is not None: team.penalty_taker=penalty
        if free_kick is not None: team.set_piece_taker=free_kick
    def snapshot(self):
        team=self.match.teams[self.side]
        def card(p): return dict(id=p.id,position=p.position,energy=p.energy,injured=p.injured,yellow=p.yellow,sent_off=p.sent_off)
        return deepcopy(dict(result=self.match.result(),paused=self.paused,speed=self.speed,finished=self.match.minute>=90,remaining_subs=5-self.match.subs[self.side],players=[card(p) for p in team.players],bench=[card(p) for p in team.bench],tactics=vars(team.tactics)))
