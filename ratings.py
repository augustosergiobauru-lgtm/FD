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
# FD's editable gameplay bands. Competition level is source data; these bands
# are editorial balance choices and are not an external game's player ratings.
TOP_LEAGUES={'ENG-PL','ESP-LL','ITA-SA','DEU-BL','FRA-L1'}
STRONG_COUNTRIES={'BRA','ARG','PRT','NLD','BEL','TUR','USA','MEX','SAU','JPN',
 'KOR','SCO','AUT','CHE','DNK','GRC','COL','CHL','RUS','UKR','CZE','POL',
 'SRB','NOR','SWE','URY'}
MAJOR_SECOND={'ENG-CH','DEU-B2','ESP-SD','ITA-SB','FRA-L2'}
def league_band(level,code):
    if level==1 and code in TOP_LEAGUES: return 'top'
    if level==1 and code and code.split('-')[0] in STRONG_COUNTRIES: return 'strong'
    if level==1: return 'other_first'
    if level==2 and code in MAJOR_SECOND: return 'major_second'
    if level==2: return 'other_second'
    return 'unclassified'
def clamp(v): return max(1,min(99,round(v)))
def overall(pos,values):
    if pos not in WEIGHTS or len(values)!=len(ATTR) or any(not 1<=x<=99 for x in values): raise ValueError('invalid attributes')
    return clamp(sum(x*w for x,w in zip(values,WEIGHTS[pos]))/100)
def estimate_target(pos,target):
    """Position-balanced, original simulation attributes for an editorial OVR."""
    if pos not in WEIGHTS or not 1<=target<=99: raise ValueError('target')
    # Normalise the position-specific attribute spread so equal evidence does not
    # make forwards Gold while every midfielder in the same league stays Silver.
    baseline=target-overall(pos,tuple(clamp(70+x) for x in OFFSETS[pos]))+70
    values=tuple(clamp(baseline+x) for x in OFFSETS[pos])
    return overall(pos,values),values
def estimate(pos,level,rank=None,league_code=None):
    # FD game-balance estimates, not EA ratings or measured player skills.
    band=league_band(level,league_code)
    target={'top':75,'strong':73,'other_first':64,'major_second':66,
        'other_second':62,'unclassified':62}[band]
    if league_code is None and level in (1,2): target=74 if level==1 else 68
    if rank and 1<=rank<=30:
        target=max(target,91 if rank==1 else 88 if rank<=3 else 85 if rank<=10 else 80)
    return estimate_target(pos,target)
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
    # Domestic leagues have several official codes (ENG-PL, BRA-SA, DEU-BL,
    # ESP-LL, ...). Levels 1/2 are domestic; level 5 is a cup.
    rows=h.execute("""SELECT s.person_id,s.club_id,s.season,s.position,
        MIN(CASE WHEN c.level IN (1,2) AND c.country NOT IN ('AFR','ASI','EUR','SAM','WLD') THEN c.level END),
        COALESCE(MIN(CASE WHEN c.level=1 AND c.country NOT IN ('AFR','ASI','EUR','SAM','WLD') THEN c.code END),
                 MIN(CASE WHEN c.level=2 AND c.country NOT IN ('AFR','ASI','EUR','SAM','WLD') THEN c.code END))
    FROM squads s JOIN competitions c ON c.code=s.competition
    WHERE s.position IN ('GK','DF','MF','FW')
    GROUP BY 1,2,3,4 ORDER BY 1,2,3,4""")
    groups={}
    for p,c,t,pos,level,code in rows:
        groups.setdefault((p,c,t),[]).append((pos,level,code))
    # Guarda duplo dos cortes das 221 + 457 (2026-12-09): sem o squad, o grupo
    # nem existe; se o squad voltar, a versão continua excluída aqui.
    _excl_path = ROOT / "excluded_versions.json"
    _excluded = {(v["person_id"], v["club_id"], v["season"]) for v in json.loads(_excl_path.read_text(encoding="utf-8"))["versions"]} if _excl_path.exists() else set()
    groups = {k: v for k, v in groups.items() if k not in _excluded}
    conflicts=0
    for (p,c,t),items in groups.items():
        if len(items)!=1: conflicts+=1; continue
        pos,level,code=items[0]
        # Calendar-year award belongs to season ending that year, not all career versions.
        first=int(t[:4]); year=first+1 if '/' in t else first
        rank=awards.get((p,year))
        o,values=estimate(pos,level,rank,code)
        vid=hashlib.sha256(f'{p}|{c}|{t}'.encode()).hexdigest()[:24]
        db.execute('INSERT INTO versions VALUES (?,?,?,?,?,?,?,?,?,?)',(vid,p,c,t,pos,o,rarity(o),'award_supported' if rank else 'prior_only','FD-v0.2',rank))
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
