"""FD v0.1: transparent simulation estimates, never real measured attributes."""
import sqlite3, pathlib, json, hashlib
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parent
ATTR=('pace','finishing','passing','dribbling','defending','physical','mentality','goalkeeping')
WEIGHTS={
 'GK':(0,0,10,0,0,10,20,60),
 'DF':(10,0,15,5,35,20,15,0),
 'MF':(10,5,30,20,10,10,15,0),
 'FW':(20,35,10,15,0,10,10,0)}
OFFSETS={'GK':(-10,-30,0,-15,-20,0,0,5),'DF':(0,-20,0,-5,7,5,0,-45),'MF':(0,-5,7,5,-5,0,0,-45),'FW':(5,8,0,5,-25,0,0,-45)}
def clamp(v): return max(1,min(99,round(v)))
def overall(pos,values):
    if pos not in WEIGHTS or len(values)!=len(ATTR) or any(not 1<=x<=99 for x in values): raise ValueError('invalid attributes')
    return clamp(sum(x*w for x,w in zip(values,WEIGHTS[pos]))/100)
def estimate(pos,level,rank=None):
    # Tier is a weak prior, not measured ability. Awards are seasonal evidence only.
    baseline=68 if level==1 else 62 if level==2 else 56 if level and level>=3 else 60
    if rank and 1<=rank<=30: baseline=max(baseline,92 if rank==1 else 89 if rank<=3 else 85 if rank<=10 else 80)
    values=tuple(clamp(baseline+x) for x in OFFSETS[pos])
    return overall(pos,values),values
def rarity(ovr): return 'bronze' if ovr<65 else 'silver' if ovr<75 else 'gold' if ovr<85 else 'elite'
def stars(ovr): return max(1,min(5,1+sum(ovr>=x for x in (60,68,76,84))))
def build(history,out,raw):
    if out.exists(): raise FileExistsError(out)
    h=sqlite3.connect(history)
    db=sqlite3.connect(out)
    db.executescript("""PRAGMA foreign_keys=ON;
    CREATE TABLE versions(id TEXT PRIMARY KEY,person_id TEXT NOT NULL,club_id TEXT NOT NULL,season TEXT NOT NULL,position TEXT NOT NULL,overall INTEGER CHECK(overall BETWEEN 1 AND 99),rarity TEXT,confidence TEXT NOT NULL CHECK(confidence IN ('prior_only','award_supported')),method TEXT NOT NULL,award_rank INTEGER,UNIQUE(person_id,club_id,season));
    CREATE TABLE attributes(version_id TEXT REFERENCES versions(id),attribute TEXT,value INTEGER CHECK(value BETWEEN 1 AND 99),PRIMARY KEY(version_id,attribute));
    CREATE TABLE club_ratings(club_id TEXT,season TEXT,overall INTEGER,stars INTEGER CHECK(stars BETWEEN 1 AND 5),player_count INTEGER,PRIMARY KEY(club_id,season));
    CREATE TABLE facecard_queue(version_id TEXT PRIMARY KEY REFERENCES versions(id),status TEXT DEFAULT 'pending',asset_path TEXT,reference_license TEXT);
    CREATE TABLE coach_profiles(person_id TEXT PRIMARY KEY,formation TEXT,philosophy TEXT,status TEXT DEFAULT 'pending_review');
    CREATE INDEX version_person ON versions(person_id,season);
    CREATE INDEX version_club ON versions(club_id,season,overall DESC);
    """)
    import duckdb
    d=duckdb.connect()
    awards={(q,y):r for q,y,r in d.execute("SELECT player_qid,year,min(rank) FROM read_parquet(?) WHERE award='BALLON_DOR' AND player_qid IS NOT NULL AND rank>0 GROUP BY 1,2",[str(raw/'award/*.parquet')]).fetchall()}
    # Domestic league only where code follows country-Ln convention; avoid cups inflating quality.
    rows=h.execute("""SELECT s.person_id,s.club_id,s.season,s.position,MIN(CASE WHEN c.code LIKE '%-L%' THEN c.level END)
    FROM squads s JOIN competitions c ON c.code=s.competition
    WHERE s.position IN ('GK','DF','MF','FW')
    GROUP BY 1,2,3,4 ORDER BY 1,2,3,4""")
    groups={}
    for p,c,t,pos,level in rows:
        groups.setdefault((p,c,t),[]).append((pos,level))
    conflicts=0
    for (p,c,t),items in groups.items():
        if len(items)!=1: conflicts+=1; continue
        pos,level=items[0]
        # Calendar-year award belongs to season ending that year, not all career versions.
        first=int(t[:4]); year=first+1 if '/' in t else first
        rank=awards.get((p,year))
        o,values=estimate(pos,level,rank)
        vid=hashlib.sha256(f'{p}|{c}|{t}'.encode()).hexdigest()[:24]
        db.execute('INSERT INTO versions VALUES (?,?,?,?,?,?,?,?,?,?)',(vid,p,c,t,pos,o,rarity(o),'award_supported' if rank else 'prior_only','FD-v0.1',rank))
        db.executemany('INSERT INTO attributes VALUES (?,?,?)',[(vid,k,v) for k,v in zip(ATTR,values)])
        db.execute('INSERT INTO facecard_queue(version_id) VALUES (?)',(vid,))
    db.executemany('INSERT INTO coach_profiles(person_id) VALUES (?)',h.execute('SELECT DISTINCT person_id FROM coach_tenures'))
    for c,t in db.execute('SELECT DISTINCT club_id,season FROM versions').fetchall():
        vals=[r[0] for r in db.execute('SELECT overall FROM versions WHERE club_id=? AND season=? ORDER BY overall DESC LIMIT 11',(c,t))]
        if len(vals)==11:
            o=round(sum(vals)/11);db.execute('INSERT INTO club_ratings VALUES (?,?,?,?,?)',(c,t,o,stars(o),len(vals)))
    db.commit()
    report={t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['versions','attributes','club_ratings','facecard_queue','coach_profiles']}
    report.update(confidence=dict(db.execute('SELECT confidence,count(*) FROM versions GROUP BY 1')),conflicting_positions=conflicts,integrity=db.execute('PRAGMA integrity_check').fetchone()[0],foreign_key_errors=len(db.execute('PRAGMA foreign_key_check').fetchall()))
    return report
if __name__=='__main__': print(json.dumps(build(ROOT/'fd_history.sqlite',ROOT/'fd_ratings.sqlite',ROOT/'raw/ofb'),indent=2))
