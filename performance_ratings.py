"""Experimental FD estimates from goals per appearance, never measured skill."""
import sqlite3
from pathlib import Path
from ratings import ATTR, overall, clamp

def adjust(card, evidence):
    """Only modify finishing for outfield players with sufficient observed games."""
    apps, goals = evidence
    if card['position'] == 'GK' or goals is None or apps < 10 or goals < 0 or goals > 2*apps:
        return False
    # Shrink small samples to positional expected scoring rate.
    expected = {'DF':0.04,'MF':0.12,'FW':0.30}[card['position']]
    rate = (goals + 15*expected)/(apps+15)
    delta = max(-8,min(18,round(30*(rate-expected))))
    if not delta:
        return False
    attr = card['attributes']
    old = attr['finishing']
    attr['finishing'] = clamp(old+delta)
    card['ovr'] = overall(card['position'],[attr[a] for a in ATTR])
    card['performance_estimate'] = {'method':'FD-finishing-v1','apps':apps,'goals':goals,
         'finishing_delta':attr['finishing']-old,'confidence':'unverified_source'}
    return True

def apply(cards, season, evidence_path):
    with sqlite3.connect(Path(evidence_path).resolve().as_uri()+'?mode=ro',uri=True) as db:
        rows = dict((v,(a,g)) for v,a,g in db.execute(
            'SELECT version_id,apps,goals FROM evidence WHERE season=?',(season,)))
    return sum(adjust(c,rows[c['id']]) for c in cards if c['id'] in rows)
