"""Prioritize evidence review without assigning unverified traits or tactics."""
import argparse
import json
import sqlite3
from pathlib import Path
from datetime import date

def review(root, season, as_of):
    date.fromisoformat(as_of)
    root=Path(root)
    with sqlite3.connect(":memory:",uri=True) as db:
        for alias, filename in (("r","fd_ratings.sqlite"),("h","fd_history.sqlite"),("e","fd_performance.sqlite")):
            db.execute(f"ATTACH DATABASE ? AS {alias}",((root/filename).resolve().as_uri()+"?mode=ro",))
        # Scoring rate is not shot conversion. Queue only, never authorize clinical/poacher.
        scoring=[]
        for vid,pid,name,club,pos,apps,goals in db.execute("""
            SELECT v.id,v.person_id,p.name,v.club_id,v.position,e.apps,e.goals
            FROM r.versions v JOIN e.evidence e ON e.version_id=v.id
            AND e.person_id=v.person_id AND e.club_id=v.club_id AND e.season=v.season
            JOIN h.people p ON p.id=v.person_id
            WHERE v.season=? AND v.position<>'GK' AND e.apps>=15
            AND e.goals>=5 AND e.goals<=2*e.apps ORDER BY v.id""",(season,)):
            expected={"DF":.04,"MF":.12,"FW":.30}[pos]
            rate=(goals+15*expected)/(apps+15)
            if rate>=max(.25,expected+.12):
                scoring.append(dict(version_id=vid,person_id=pid,name=name,club_id=club,position=pos,
                    apps=apps,goals=goals,review="finishing_and_scoring_profile",approved=False,
                    source="OpenFootballBase league statistics; unverified_source"))
        coaches=[]
        for pid,name,cid,club,start,end in db.execute("""
            SELECT DISTINCT t.person_id,p.name,t.club_id,c.title,t.start_date,t.end_date
            FROM h.coach_tenures t JOIN h.people p ON p.id=t.person_id
            JOIN h.clubs c ON c.id=t.club_id
            WHERE t.start_date<>'' AND t.start_date<=? AND (t.end_date='' OR t.end_date>=?)
            AND EXISTS(SELECT 1 FROM h.squads s WHERE s.club_id=t.club_id AND s.season=?)
            ORDER BY t.club_id,t.person_id,t.start_date""",(as_of,as_of,season)):
            coaches.append(dict(person_id=pid,name=name,club_id=cid,club=club,start_date=start,end_date=end or None,
                formation=None,philosophy=None,approved=False,source="OpenFootballBase coach tenure; current status unverified"))
        return dict(season=season,as_of=as_of,scoring_candidates=scoring,coach_candidates=coaches)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",default=".");p.add_argument("--season",default="2026/27");p.add_argument("--as-of",required=True);p.add_argument("--output",required=True)
    a=p.parse_args(); result=review(a.root,a.season,a.as_of)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print({k:len(result[k]) for k in ("scoring_candidates","coach_candidates")})
