"""Deterministic offline competition scheduling and standings."""
from datetime import date
import hashlib

def league_schedule(teams):
    teams=list(teams)
    if len(teams)<2 or len(set(teams))!=len(teams) or None in teams: raise ValueError('teams')
    if len(teams)%2: teams.append(None)
    rounds=[]
    for r in range(len(teams)-1):
        games=[]
        for i in range(len(teams)//2):
            a,b=teams[i],teams[-1-i]
            if a is not None and b is not None: games.append((a,b) if (r+i)%2==0 else (b,a))
        rounds.append(games)
        teams=[teams[0],teams[-1],*teams[1:-1]]
    return rounds+[[(b,a) for a,b in games] for games in rounds]

class League:
    def __init__(self,teams):
        self.schedule=league_schedule(teams)
        self.table={t:[0,0,0,0,0,0,0] for t in teams}
        self.results={}
    def record(self,round_no,game_no,home_goals,away_goals):
        if not 0<=round_no<len(self.schedule) or not 0<=game_no<len(self.schedule[round_no]): raise ValueError('fixture')
        if any(type(x)!=int or x<0 for x in (home_goals,away_goals)): raise ValueError('score')
        key=(round_no,game_no)
        if key in self.results: raise ValueError('already played')
        a,b=self.schedule[round_no][game_no]
        self.results[key]=(home_goals,away_goals)
        for t,g,c in ((a,home_goals,away_goals),(b,away_goals,home_goals)):
            s=self.table[t];s[0]+=1;s[1]+=int(g>c);s[2]+=int(g==c);s[3]+=int(g<c);s[4]+=g;s[5]+=c;s[6]+=3 if g>c else int(g==c)
    def standings(self):
        return sorted(self.table.items(),key=lambda p:(-p[1][6],-(p[1][4]-p[1][5]),-p[1][4],str(p[0])))

def knockout_round(teams):
    if len(teams)<2 or len(teams)&(len(teams)-1) or len(set(teams))!=len(teams): raise ValueError('power of two unique teams')
    return list(zip(teams[::2],teams[1::2]))

def daily_event(day):
    if not isinstance(day,date): raise ValueError('date')
    templates=[('bronze_cup','bronze',3),('silver_cup','silver',3),('open_cup',None,4),('nation_challenge',None,3)]
    index=int.from_bytes(hashlib.sha256(day.isoformat().encode()).digest()[:4],'big')%len(templates)
    name,rarity,games=templates[index]
    return dict(id=day.isoformat()+':'+name,name=name,max_rarity=rarity,games=games)
