"""Export verified identity joins and observed metadata, never assert active rosters."""
import sqlite3
from pathlib import Path
from datetime import date
import json
from ratings import ATTR, overall, clamp

def add_metadata(cards, history, ratings, season):
    with sqlite3.connect(Path(history).resolve().as_uri()+"?mode=ro",uri=True) as db:
        clubs={}
        for cid,name,country,city,stadium,capacity in db.execute("""
            SELECT DISTINCT c.id,c.title,c.country,c.city,c.stadium,c.capacity
            FROM clubs c JOIN squads s ON s.club_id=c.id WHERE s.season=? ORDER BY c.id""",(season,)):
            clubs[cid]={"name":name,"country":country,"city":city,"stadium":stadium,
                        "capacity":capacity if capacity and capacity>0 else None,
                        "source":"OpenFootballBase; stadium metadata not season verified"}
        numbers={(p,c):n for p,c,n in db.execute("""
            SELECT person_id,club_id,min(shirt_number) FROM squads WHERE season=?
            GROUP BY person_id,club_id HAVING count(DISTINCT shirt_number)=1
            AND min(shirt_number) BETWEEN 1 AND 99""",(season,))}
        leagues={k:{"name":n,"country":c,"level":l} for k,n,c,l in db.execute(
            "SELECT code,name,country,level FROM competitions WHERE code IN (SELECT competition FROM squads WHERE season=?)",(season,))}
    for card in cards:
        n=numbers.get((card["person_id"],card["club"]))
        if n is not None: card["shirt_number"]=n
    return {"clubs":clubs,"competitions":leagues}

def award_prior(cards, ratings, season, as_of=None):
    """Balance FD cards with recent, dated award evidence; never copy EA OVR."""
    if len(season)!=7 or not season[:4].isdigit(): return 0
    as_of=as_of or date.today().isoformat()
    year=int(season[:4])-2
    prior=f"{year}/{(year+1)%100:02d}"
    with sqlite3.connect(Path(ratings).resolve().as_uri()+"?mode=ro",uri=True) as db:
        ranks=dict(db.execute("SELECT person_id,min(award_rank) FROM versions WHERE season=? AND award_rank BETWEEN 1 AND 30 GROUP BY person_id",(prior,)))
    recent={}
    if season=='2026/27' and as_of>='2026-10-26':
        source=json.loads((Path(__file__).parent/'award_2026.json').read_text(encoding='utf-8'))
        if source['year']!=2026 or not source['source'].startswith('https://www.uefa.com/'):
            raise ValueError('invalid award provenance')
        if [r['rank'] for r in source['ranking']]!=list(range(1,11)) or len({r['person_id'] for r in source['ranking']})!=10:
            raise ValueError('duplicate or missing award rank')
        recent={r['person_id']:r for r in source['ranking']}
    changed=0
    for card in cards:
        rank=ranks.get(card["person_id"])
        current=recent.get(card['person_id'])
        if current and current['name']!=card['name']:
            raise ValueError('award identity mismatch')
        if (rank is None and current is None) or card["confidence"]!="prior_only": continue
        old_boost=(11 if rank==1 else 9 if rank<=3 else 7 if rank<=10 else 3) if rank else 0
        new_rank=current['rank'] if current else None
        new_boost=(14 if new_rank==1 else 12 if new_rank<=3 else 9) if new_rank else 0
        boost=max(old_boost,new_boost)
        for key in ATTR:
            if key=="goalkeeping" and card["position"]!="GK": continue
            card["attributes"][key]=clamp(card["attributes"][key]+boost)
        card["ovr"]=overall(card["position"],[card["attributes"][a] for a in ATTR])
        card["award_estimate"]={"prior_season":prior,"prior_rank":rank,
            "prior_source":"https://www.uefa.com/uefachampionsleague/news/029e-1eeae3a29e5c-64e217276491-1000--2025-ballon-d-or-voting-results-official-rankings/" if rank and season=='2026/27' else "OpenFootballBase-Data",
            "award_year":2026 if current else None,"award_rank":new_rank,
            "award_source":source['source'] if current else None,
            "boost":boost,"status":"FD_simulation_estimate"}
        changed+=1
    return changed
