"""Experimental FD estimates from goals per appearance, never measured skill."""
import sqlite3
from pathlib import Path
from ratings import ATTR, overall, clamp

def adjust(card, evidence, *, weight=1.0, evidence_season=None):
    """Only modify finishing for outfield players with sufficient observed games."""
    apps, goals = evidence
    if card['position'] == 'GK' or goals is None or apps < 10 or goals < 0 or goals > 2*apps:
        return False
    # Shrink small samples to positional expected scoring rate.
    expected = {'DF':0.04,'MF':0.12,'FW':0.30}[card['position']]
    rate = (goals + 15*expected)/(apps+15)
    delta = max(-8,min(18,round(30*(rate-expected)*weight)))
    if not delta:
        return False
    attr = card['attributes']
    old = attr['finishing']
    attr['finishing'] = clamp(old+delta)
    card['ovr'] = overall(card['position'],[attr[a] for a in ATTR])
    card.setdefault('performance_estimate',{})['finishing'] = {'method':'FD-finishing-v1','apps':apps,'goals':goals,
         'finishing_delta':attr['finishing']-old,'confidence':'unverified_source','evidence_season':evidence_season,'weight':weight}
    return True

def apply(cards, season, evidence_path):
    """Small, labelled gameplay estimates from attributed but unverified stats."""
    previous = None
    if len(season)==7 and season[:4].isdigit() and season[4]=='/':
        year=int(season[:4])-1
        previous=f"{year}/{(year+1)%100:02d}"
    with sqlite3.connect(Path(evidence_path).resolve().as_uri()+'?mode=ro',uri=True) as db:
        rows = {(p,c):(a,g) for p,c,a,g in db.execute(
            'SELECT person_id,club_id,apps,goals FROM evidence WHERE season=?',(season,))}
        prior = {(p,c):(a,g) for p,c,a,g in db.execute(
            'SELECT person_id,club_id,apps,goals FROM evidence WHERE season=?',(previous,))}
    def valid(e):
        return e is not None and e[0]>=10 and e[1] is not None and 0<=e[1]<=2*e[0]
    changed=0
    for card in cards:
        key=(card['person_id'],card['club'])
        old_apps=prior.get(key,(0,None))[0]
        now_apps=rows.get(key,(0,None))[0]
        # Availability supports a small roster-role estimate, not a claim of
        # technical skill. Never infer it from a different club after transfer.
        participation=min(3,(2 if old_apps>=20 else 0)+(1 if now_apps>=15 else 0))
        updated=False
        if participation:
            attr=card['attributes']
            for name in ATTR:
                if name=='goalkeeping' and card['position']!='GK': continue
                attr[name]=clamp(attr[name]+participation)
            card['ovr']=overall(card['position'],[attr[a] for a in ATTR])
            card['performance_estimate']={'method':'FD-participation-v1','prior_season':previous,
                'prior_apps':old_apps,'current_season':season,'current_apps':now_apps,
                'participation_delta':participation,'confidence':'unverified_source'}
            updated=True
        if valid(rows.get(key)):
            updated=adjust(card,rows[key],evidence_season=season) or updated
        elif valid(prior.get(key)) and prior[key][0]>=15:
            updated=adjust(card,prior[key],weight=.5,evidence_season=previous) or updated
        changed+=updated
    return changed
