"""Export verified identity joins and observed metadata, never assert active rosters."""
import sqlite3
from pathlib import Path
from datetime import date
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

def award_prior(cards, ratings, season):
    """Recent award signal for gameplay only; no current-season rank claim."""
    if len(season)!=7 or not season[:4].isdigit(): return 0
    year=int(season[:4])-2
    prior=f"{year}/{(year+1)%100:02d}"
    with sqlite3.connect(Path(ratings).resolve().as_uri()+"?mode=ro",uri=True) as db:
        ranks=dict(db.execute("SELECT person_id,min(award_rank) FROM versions WHERE season=? AND award_rank BETWEEN 1 AND 30 GROUP BY person_id",(prior,)))
    changed=0
    for card in cards:
        rank=ranks.get(card["person_id"])
        if rank is None or card["confidence"]!="prior_only": continue
        # Modest capped simulation adjustment, distinct from measured ability.
        boost=8 if rank<=3 else 6 if rank<=10 else 4
        for key in ATTR:
            if key=="goalkeeping" and card["position"]!="GK": continue
            card["attributes"][key]=clamp(card["attributes"][key]+boost)
        card["ovr"]=overall(card["position"],[card["attributes"][a] for a in ATTR])
        card["award_estimate"]={"season":prior,"rank":rank,"boost":boost,"status":"historical_provisional"}
        changed+=1
    return changed
