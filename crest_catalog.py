"""Generate offline identity queue with no guessed logos or implicit rights."""
import argparse
import json
import sqlite3
from pathlib import Path

def queue(history, season):
    with sqlite3.connect(Path(history).resolve().as_uri()+"?mode=ro",uri=True) as db:
        clubs = [{"kind":"club","id":i,"name":n,"status":"pending_source","asset":None}
                 for i,n in db.execute("SELECT DISTINCT c.id,c.title FROM clubs c JOIN squads s ON s.club_id=c.id WHERE s.season=? ORDER BY lower(c.title),c.id",(season,))]
        competitions = [{"kind":"competition","id":i,"name":n,"status":"pending_source","asset":None}
                 for i,n in db.execute("SELECT DISTINCT c.code,c.name FROM competitions c JOIN squads s ON s.competition=c.code WHERE s.season=? ORDER BY lower(c.name),c.code",(season,))]
    return {"season":season,"entries":clubs+competitions,
            "historical_candidates":[{"kind":"club","id":"Q8682","name":"Real Madrid CF","from_year":1902,"to_year":1908,
              "source":"https://commons.wikimedia.org/wiki/File:Real_de_Madrid_football_1902-1908_logo.svg",
              "source_license_claim":"public domain (simple logo)","status":"pending_download_and_rights_review","asset":None}],
            "national_teams_status":"pending identity mapping; nationality is not a federation ID"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("history");p.add_argument("season");p.add_argument("output")
    a=p.parse_args();Path(a.output).write_text(json.dumps(queue(a.history,a.season),ensure_ascii=False,indent=2),encoding="utf-8")

