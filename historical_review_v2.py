"""Review queue only: separate identity, seasonal evidence and category approval."""
import argparse
import json
import sqlite3
from pathlib import Path
from historical_candidates import candidates

# Explicit editorial nominations, identity checked against the CC0 catalog.
NOMINATIONS = {
    'Q12897':'Pelé','Q17515':'Diego Maradona','Q180642':'Garrincha',
    'Q178649':'Romário','Q47526':'Zico','Q17163':'Johan Cruyff',
}

def build(ratings, history, catalog):
    cards = candidates(ratings, history)
    with sqlite3.connect(Path(history).resolve().as_uri()+'?mode=ro',uri=True) as db:
        recent = {p for p, in db.execute("SELECT DISTINCT person_id FROM squads WHERE season IN ('2026/27','2026')")}
    with sqlite3.connect(Path(catalog).resolve().as_uri()+'?mode=ro',uri=True) as db:
        people = {p:(n,b) for p,n,b in db.execute(
            'SELECT id,name,birth_date FROM people WHERE id IN ('+','.join('?' for _ in NOMINATIONS)+')',tuple(NOMINATIONS))}
    result = []
    for c in cards:
        c['activity_evidence'] = 'recent_squad_record' if c['person_id'] in recent else 'unknown'
        c['retirement_verified'] = False
        c['category_candidates'] = ['historical','epic']
        c['review_required'] = ['season_achievement','individual_performance','identity','rating','facecard']
        result.append(c)
    nominations = []
    for pid, name in NOMINATIONS.items():
        if pid not in people:
            continue
        nominations.append({'person_id':pid,'name':name,'catalog_name':people[pid][0],
            'birth_date':people[pid][1],'kind_candidate':'icon','approved':False,
            'retirement_verified':False,'season':None,'ovr':None,'facecard':None,
            'review_required':['career_achievement','retirement_or_career_ended','season','rating','facecard']})
    return {'schema':2,'review_only':True,'cards':result,'nominations':nominations}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('ratings','history','catalog','output'):p.add_argument(name)
    a=p.parse_args()
    data=build(a.ratings,a.history,a.catalog)
    Path(a.output).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(len(data['cards']),len(data['nominations']))
