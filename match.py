"""FD original deterministic event simulation. No external services."""
from dataclasses import dataclass, field
import random, math
from playstyles import STYLES, effect, stamina
STYLE={r[0]:r for r in STYLES}
def _slots(df, mf, fw):
    return ('GK',) + ('DF',) * df + ('MF',) * mf + ('FW',) * fw
# 19 formações comuns (ampliado 10/12/2026, decisão do Augusto): antes só
# 4-4-2, 4-3-3 e 3-5-2. Cada tupla tem 11 slots, GK primeiro, DF+MF+FW=10.
# Formações com mesmo DF/MF/FW (ex: 4-2-3-1 e 4-1-4-1) são chaves distintas
# porque o nome da formação é o que o treinador usa; o motor só distingue
# a posição geral de cada slot.
FORMATIONS = {
    '4-4-2': _slots(4, 4, 2), '4-3-3': _slots(4, 3, 3), '3-5-2': _slots(3, 5, 2),
    '4-2-3-1': _slots(4, 5, 1), '4-1-4-1': _slots(4, 5, 1),
    '4-2-2-2': _slots(4, 4, 2), '4-1-2-1-2': _slots(4, 4, 2),
    '3-4-3': _slots(3, 4, 3), '3-4-2-1': _slots(3, 6, 1),
    '3-4-1-2': _slots(3, 5, 2), '3-3-3-1': _slots(3, 6, 1),
    '5-3-2': _slots(5, 3, 2), '5-4-1': _slots(5, 4, 1), '5-2-3': _slots(5, 2, 3),
    '4-5-1': _slots(4, 5, 1), '4-4-1-1': _slots(4, 5, 1),
    '3-6-1': _slots(3, 6, 1), '4-3-2-1': _slots(4, 5, 1),
    '4-3-1-2': _slots(4, 4, 2),
}
def clamp(x,a=0,b=1): return max(a,min(b,x))
@dataclass
class Player:
    id:str
    position:str
    attributes:dict
    styles:dict=field(default_factory=dict)
    energy:float=100
    morale:float=70
    injured:bool=False
    yellow:int=0
    sent_off:bool=False
    def __post_init__(self):
        if self.position not in ('GK','DF','MF','FW') or not all(1<=self.attributes.get(k,0)<=99 for k in ('pace','finishing','passing','dribbling','defending','physical','mentality','goalkeeping')): raise ValueError('invalid player')
        if not 0<=self.energy<=100 or not 0<=self.morale<=100: raise ValueError('invalid condition')
        for k,v in self.styles.items():
            if k not in STYLE or v not in (1,2,3) or (self.position=='GK')!=(STYLE[k][4]=='GK'): raise ValueError('invalid style')
@dataclass(frozen=True)
class Tactics:
    formation:str='4-4-2'
    pressing:int=50
    tempo:int=50
    width:int=50
    line:int=50
    passing:str='mixed'
    mentality:str='balanced'
    def __post_init__(self):
        if self.formation not in FORMATIONS or self.passing not in ('short','mixed','long') or self.mentality not in ('defensive','balanced','attacking') or any(not 0<=v<=100 for v in (self.pressing,self.tempo,self.width,self.line)): raise ValueError('invalid tactics')
@dataclass
class Team:
    name:str
    players:list
    tactics:Tactics=field(default_factory=Tactics)
    chemistry:int=0
    bonding:float=0
    attendance:float=0
    bench:list=field(default_factory=list)
    captain:str|None=None
    penalty_taker:str|None=None
    set_piece_taker:str|None=None
    def __post_init__(self):
        if len(self.players)!=11 or len({p.id for p in self.players+self.bench})!=len(self.players+self.bench) or not 0<=self.chemistry<=33 or not 0<=self.bonding<=1 or not 0<=self.attendance<=1: raise ValueError('invalid team')
        if self.players[0].position!='GK': raise ValueError('goalkeeper required')
class Match:
    def __init__(self,home,away,seed=1,weather='dry'):
        if weather not in ('dry','rain'): raise ValueError('weather')
        if set(p.id for p in home.players+home.bench)&set(p.id for p in away.players+away.bench): raise ValueError('duplicate identity')
        self.teams=[home,away];self.rng=random.Random(seed);self.weather=weather
        self.minute=0;self.score=[0,0];self.events=[];self.subs=[0,0]
        self.stats=[dict(possession=0,shots=0,on_target=0,xg=0.,fouls=0,passes=0,completed=0,corners=0,offsides=0) for _ in range(2)]
    def log(self,side,event,p=None,**details):
        self.events.append(dict(minute=self.minute,side=side,event=event,player=p.id if p else None,**details))
    def active(self,i): return [p for p in self.teams[i].players if not p.injured and not p.sent_off]
    def attr(self,i,p,k):
        t=self.teams[i];slot=t.players.index(p)
        fit=1 if p.position==FORMATIONS[t.tactics.formation][slot] else .82
        return p.attributes[k]*(.65+.35*p.energy/100)*(.9+.1*p.morale/100)*fit*(.94+.06*t.chemistry/33+.05*t.bonding)
    def avg(self,i,k):
        a=self.active(i);return sum(self.attr(i,p,k) for p in a)/max(1,len(a))*len(a)/11
    def chance(self,p,event,prob):
        for k,l in p.styles.items():
            if STYLE[k][3]==event: return effect(clamp(prob),l,STYLE[k][5])
        return clamp(prob)
    def choose(self,i,k,field_only=True,preferred=None):
        a=[p for p in self.active(i) if not field_only or p.position!='GK']
        if not a:return None
        return next((p for p in a if p.id==preferred),None) or self.rng.choices(a,weights=[max(1,self.attr(i,p,k)) for p in a])[0]
    def substitute(self,i,slot,replacement):
        t=self.teams[i]
        if self.minute>=90 or self.subs[i]>=5 or not 0<=slot<11 or t.players[slot].sent_off: raise ValueError('substitution unavailable')
        p=next((p for p in t.bench if p.id==replacement and not p.injured),None)
        if p is None or (slot==0)!=(p.position=='GK'): raise ValueError('invalid replacement')
        old=t.players[slot];t.players[slot]=p;t.bench.remove(p);self.subs[i]+=1
        self.log(i,'substitution',p,replaced=old.id)
    def change_tactics(self,i,tactics):
        if tactics.formation!=self.teams[i].tactics.formation: raise ValueError('coach formation locked')
        self.teams[i].tactics=tactics
    def step(self):
        if self.minute>=90:return False
        self.minute+=1
        for i,t in enumerate(self.teams):
            for p in self.active(i):
                cost=.22+.003*t.tactics.pressing+.002*t.tactics.tempo
                if 'engine' in p.styles:cost=stamina(cost,p.styles['engine'],STYLE['engine'][5])
                p.energy=max(0,p.energy-cost*(1.2-p.attributes['physical']/200))
                if self.rng.random()<.00014*(1+(100-p.energy)/50):
                    p.injured=True;self.log(i,'injury',p)
        # One possession phase per minute; attack/defense both respond to tactics.
        control=[max(1,self.avg(i,'passing')+.10*self.teams[i].tactics.pressing+3*(self.teams[i].attendance if i==0 else 0)) for i in range(2)]
        i=0 if self.rng.random()<control[0]/sum(control) else 1;j=1-i;t=self.teams[i];opp=self.teams[j];st=self.stats[i]
        st['possession']+=1
        p=self.choose(i,'passing')
        if not p:return True
        event={'short':'short_pass','mixed':'through_pass','long':'switch_pass'}[t.tactics.passing]
        weather=(.07 if t.tactics.passing=='long' else -.09 if t.tactics.passing=='short' else 0) if self.weather=='rain' else (.04 if t.tactics.passing=='short' else 0)
        prob=.74+(self.attr(i,p,'passing')-self.avg(j,'defending'))/220+weather-(opp.tactics.pressing-50)/500
        st['passes']+=1
        if self.rng.random()>=self.chance(p,event,clamp(prob,.15,.96)):
            if self.rng.random()<.22:
                defender=self.choose(j,'defending')
                if defender:self.log(j,'interception',defender)
            return True
        st['completed']+=1
        if self.rng.random()<.13:
            defender=self.choose(j,'defending')
            if defender:
                self.stats[j]['fouls']+=1;self.log(j,'foul',defender)
                if self.rng.random()<.22:
                    defender.yellow+=1;self.log(j,'yellow',defender)
                    if defender.yellow>=2: defender.sent_off=True;self.log(j,'red',defender)
                if self.rng.random()<.08:
                    shooter=self.choose(i,'finishing',preferred=t.penalty_taker)
                    if shooter:self.shot(i,shooter,'penalty',.76)
                    return True
                if self.rng.random()<.18:
                    shooter=self.choose(i,'finishing',preferred=t.set_piece_taker)
                    if shooter:self.shot(i,shooter,'set_piece',.09)
                    return True
        if self.rng.random()<.04+opp.tactics.line/2000:
            st['offsides']+=1;self.log(i,'offside',p);return True
        attack=.24+(t.tactics.tempo-50)/350+{'attacking':.07,'balanced':0,'defensive':-.06}[t.tactics.mentality]+(self.avg(i,'dribbling')-self.avg(j,'defending'))/300
        attack-=.035 if opp.tactics.mentality=='defensive' else 0
        if self.rng.random()<clamp(attack,.05,.65):
            shooter=self.choose(i,'finishing')
            if shooter:
                kind='header_shot' if self.rng.random()<(.27 if self.weather=='rain' else .13)+t.tactics.width/500 else self.rng.choice(['close_shot','curl_shot','long_shot'])
                xg=clamp(.13+(self.attr(i,shooter,'finishing')-self.avg(j,'defending'))/400,.035,.38)
                self.shot(i,shooter,kind,xg)
        return True
    def shot(self,i,p,kind,xg):
        j=1-i;st=self.stats[i];st['shots']+=1;st['xg']+=xg
        keeper=next((k for k in self.active(j) if k.position=='GK'),None)
        target=clamp(.46+(self.attr(i,p,'finishing')-65)/200,.18,.85)
        if kind=='penalty':target=.90
        baseline_target=target
        target=self.chance(p,kind,target)
        if self.rng.random()>=target:self.log(i,'shot_off',p);return
        st['on_target']+=1
        goal=clamp(xg/max(.1,baseline_target),.02,.95)
        if keeper:
            goal=clamp(goal+(65-self.attr(j,keeper,'goalkeeping'))/220,.015,.97)
            save_event='penalty_save' if kind=='penalty' else 'long_save' if kind=='long_shot' else 'close_save'
            goal=1-self.chance(keeper,save_event,1-goal)
        else:goal=clamp(goal+.25)
        if self.rng.random()<goal:
            self.score[i]+=1;self.log(i,'goal',p,kind=kind,score=self.score[:])
        else:
            self.log(j,'save',keeper) if keeper else self.log(i,'blocked',p)
            if self.rng.random()<.25:st['corners']+=1;self.log(i,'corner',p)
    def run(self):
        while self.step():pass
        return self.result()
    def result(self):
        return dict(minute=self.minute,score=self.score[:],stats=self.stats,events=self.events)
def demo_team(name,level=70,styles=False,formation='4-4-2'):
    keys=('pace','finishing','passing','dribbling','defending','physical','mentality','goalkeeping')
    players=[Player(f'{name}-{i}',pos,{k:level for k in keys},({'reflex':2} if pos=='GK' else {'engine':2}) if styles else {}) for i,pos in enumerate(FORMATIONS[formation])]
    return Team(name,players,chemistry=25,bonding=.6)
if __name__=='__main__':
    import json
    print(json.dumps(Match(demo_team('FD Azul',75,True),demo_team('FD Verde',70),seed=42).run(),indent=2))
