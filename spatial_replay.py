"""Presentation-only spatial replay. Does not change match outcomes."""
from match import Match, demo_team, FORMATIONS
import json

def anchors(team, side):
    slots=FORMATIONS[team.tactics.formation]
    result={}
    for role,x in [('GK',5),('DF',25),('MF',45),('FW',67)]:
        indices=[i for i,r in enumerate(slots) if r==role]
        for j,i in enumerate(indices):
            y=34 if len(indices)==1 else 8+52*j/(len(indices)-1)
            result[team.players[i].id]=[x if side==0 else 105-x,y]
    return result

def replay(match):
    frames=[]
    while match.minute<90:
        before=len(match.events)
        match.step()
        events=match.events[before:]
        positions={}
        for side,team in enumerate(match.teams):
            active={p.id for p in match.active(side)}
            positions.update({k:v for k,v in anchors(team,side).items() if k in active})
        ball=[52.5,34]
        for event in events:
            if event['player'] in positions:
                ball=positions[event['player']][:]
            if event['event']=='goal':
                ball=[105 if event['side']==0 else 0,34]
        frames.append(dict(minute=match.minute,score=match.score[:],players=positions,ball=ball,events=events))
    return frames

if __name__=='__main__':
    print(json.dumps(replay(Match(demo_team('Azul'),demo_team('Verde'),seed=42))))
