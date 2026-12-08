"""Build a separate, licensed performance evidence database; never overwrite ratings."""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
import duckdb

def build(ratings, raw, output):
    ratings, raw, output = map(Path, (ratings, raw, output))
    if output.exists():
        raise FileExistsError(output)
    files = sorted((raw / 'stat_club').glob('*.parquet'))
    if not files:
        raise ValueError('missing performance source')
    manifest = json.loads((raw / 'manifest.json').read_text())
    d = duckdb.connect()
    # Only exact identity/club/season and unambiguous league rows. No total/cup mixing.
    rows = d.execute("""
        SELECT player_qid,club_qid,replace(season,'–','/'),
               min(apps),min(goals),min(assists)
        FROM read_parquet(?) WHERE competition_group='League'
          AND regexp_full_match(player_qid,'Q[0-9]+')
          AND regexp_full_match(club_qid,'Q[0-9]+')
          AND regexp_full_match(season,'[0-9]{4}–[0-9]{2}|[0-9]{4}')
          AND apps BETWEEN 0 AND 100 AND (goals IS NULL OR goals BETWEEN 0 AND 100)
          AND (assists IS NULL OR assists BETWEEN 0 AND 100)
        GROUP BY 1,2,3 HAVING count(*)=1
    """, [list(map(str,files))]).fetchall()
    d.close()
    with sqlite3.connect(ratings.resolve().as_uri()+'?mode=ro', uri=True) as src:
        lookup = {(p,c,s):v for v,p,c,s in src.execute('SELECT id,person_id,club_id,season FROM versions')}
    with sqlite3.connect(output) as db:
        db.executescript("""
        CREATE TABLE evidence(version_id TEXT PRIMARY KEY,person_id TEXT NOT NULL,club_id TEXT NOT NULL,season TEXT NOT NULL,
          apps INTEGER NOT NULL,goals INTEGER,assists INTEGER,confidence TEXT NOT NULL DEFAULT 'unverified_source',
          UNIQUE(person_id,club_id,season));
        CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        """)
        matches = [(lookup[p,c,s],p,c,s,a,g,h) for p,c,s,a,g,h in rows if (p,c,s) in lookup]
        db.executemany('INSERT INTO evidence(version_id,person_id,club_id,season,apps,goals,assists) VALUES (?,?,?,?,?,?,?)',matches)
        db.executemany('INSERT INTO metadata VALUES (?,?)',[
            ('source','OpenFootballBase-Data / Wikipedia contributors'),
            ('license','CC BY-SA 4.0'),('source_generated_at',manifest['generated_at']),
            ('source_sha256',json.dumps({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files})),
            ('method','exact QID, club QID, season; one domestic League row; no inferred ratings')])
        return {'matched':len(matches),'season_2026_27':db.execute("SELECT count(*) FROM evidence WHERE season='2026/27'").fetchone()[0],
                'with_assists':db.execute('SELECT count(*) FROM evidence WHERE assists IS NOT NULL').fetchone()[0],
                'integrity':db.execute('PRAGMA integrity_check').fetchone()[0]}

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for name in ('ratings','raw','output'): p.add_argument(name)
    print(json.dumps(build(**vars(p.parse_args())),indent=2))
