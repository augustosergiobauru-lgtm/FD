"""Offline daily challenge definitions; rewards require integration with inventory."""
from datetime import date
import hashlib, random
from copy import deepcopy

def daily(day):
    if type(day) is not date: raise ValueError('date')
    rng=random.Random(int.from_bytes(hashlib.sha256(('FD-daily-v1:'+day.isoformat()).encode()).digest(),'big'))
    objective=rng.choice(['win','score_two','clean_sheet','win_by_two'])
    kind=rng.choice(['pack','player','coins'])
    reward={'kind':kind}
    if kind=='pack': reward['pack']=rng.choice(['bronze','silver','gold'])
    elif kind=='player': reward['min_ovr']=rng.choice([75,80,83,85])
    else: reward['coins']=rng.choice([500,1000,1500,2500])
    return {'id':day.isoformat(),'objective':objective,'reward':reward,'permanent_energy_cost':0}

def challenge_team(team):
    return deepcopy(team)

def completed(challenge,goals_for,goals_against):
    if any(type(x)!=int or x<0 for x in (goals_for,goals_against)): raise ValueError('score')
    return {'win':goals_for>goals_against,'score_two':goals_for>=2,'clean_sheet':goals_against==0,'win_by_two':goals_for-goals_against>=2}[challenge['objective']]

def init_claims(db):
    db.execute('CREATE TABLE IF NOT EXISTS daily_claim(day TEXT PRIMARY KEY)')
    db.commit()

def claim(db,day,goals_for,goals_against,grant):
    """grant(db,reward) must use same transaction, never commit itself."""
    challenge=daily(day)
    if not completed(challenge,goals_for,goals_against): return False
    with db:
        if not db.execute('INSERT OR IGNORE INTO daily_claim VALUES(?)',(challenge['id'],)).rowcount: return False
        grant(db,challenge['reward'])
    return True
