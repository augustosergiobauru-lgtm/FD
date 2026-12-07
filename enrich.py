"""Import attributed historical squads into a separate CC BY-SA overlay."""
import sqlite3, pathlib, duckdb, hashlib, json, re, sys, urllib.request, tarfile
ROOT=pathlib.Path(__file__).resolve().parent
URL='https://github.com/florentfougeres/OpenFootballBase-Data/releases/download/data-1.38.4/openfootballbase-data.tar.gz'
SHA='34d325a8f8ac2f60d47240d029fe4c46f287d91b724df50233ef0485d6fcd09e'
def build(base, out, root):
    if out.exists(): raise FileExistsError(out)
    d=duckdb.connect()
    db=sqlite3.connect(out)
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('ATTACH DATABASE ? AS catalog',(str(base),))
    db.executescript("""
    CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE clubs(id TEXT PRIMARY KEY,title TEXT NOT NULL,country TEXT,city TEXT,stadium TEXT,capacity INTEGER);
    CREATE TABLE competitions(code TEXT PRIMARY KEY,name TEXT,country TEXT,level INTEGER);
    CREATE TABLE people(id TEXT PRIMARY KEY,name TEXT NOT NULL,catalog_id TEXT);
    CREATE TABLE club_seasons(season TEXT,competition TEXT REFERENCES competitions(code),club_id TEXT REFERENCES clubs(id),source_lang TEXT,source_title TEXT,source_revid INTEGER,reported_players INTEGER,gap TEXT,PRIMARY KEY(season,competition,club_id));
    CREATE TABLE squads(id INTEGER PRIMARY KEY,season TEXT,competition TEXT,club_id TEXT,person_id TEXT REFERENCES people(id),shirt_number INTEGER,position TEXT,nationality TEXT,stint TEXT,source_lang TEXT,source_title TEXT,source_revid INTEGER,FOREIGN KEY(season,competition,club_id) REFERENCES club_seasons(season,competition,club_id),UNIQUE(season,competition,club_id,person_id,stint));
    CREATE TABLE coach_tenures(id INTEGER PRIMARY KEY,club_id TEXT REFERENCES clubs(id),person_id TEXT REFERENCES people(id),start_date TEXT,end_date TEXT,UNIQUE(club_id,person_id,start_date,end_date));
    CREATE INDEX squad_person ON squads(person_id);
    CREATE INDEX squads_season ON squads(season,competition,club_id);
    """)
    db.executemany('INSERT INTO metadata VALUES (?,?)',[('source',URL),('license','CC BY-SA 4.0'),('attribution','OpenFootballBase and Wikipedia contributors; Wikidata CC0'),('sha256',SHA)])
    def rows(t,cols):
        return d.execute(f"SELECT {cols} FROM read_parquet(?)",[str(root/t/'*.parquet')]).fetchall()
    clubs={}
    for q,title,country,city,stadium,cap in rows('club','wikidata_qid,wikipedia_title,country_code,city,stadium,stadium_capacity'):
        if not title: continue
        cid=q or 'club:'+title
        if title in clubs and clubs[title]!=cid: raise ValueError('ambiguous club '+title)
        clubs[title]=cid
        db.execute('INSERT OR IGNORE INTO clubs VALUES (?,?,?,?,?,?)',(cid,title,country,city,stadium,cap))
    db.executemany('INSERT INTO competitions VALUES (?,?,?,?)',rows('competition','code,name_en,country_code,level'))
    for season,comp,club,lang,title,rev,n,gap in rows('club_season','season,competition,club,source_lang,source_title,source_revid,players,known_gap_reason'):
        if club in clubs and db.execute('SELECT 1 FROM competitions WHERE code=?',(comp,)).fetchone():
            db.execute('INSERT OR IGNORE INTO club_seasons VALUES (?,?,?,?,?,?,?,?)',(season,comp,clubs[club],lang,title,rev,n,gap))
    catalog={q:i for q,i in db.execute('SELECT wikidata,id FROM catalog.people WHERE wikidata IS NOT NULL')}
    def person(q,name):
        db.execute('INSERT OR IGNORE INTO people VALUES (?,?,?)',(q,name,catalog.get(q)))
        return q
    skipped={}
    def skip(reason): skipped[reason]=skipped.get(reason,0)+1
    for season,comp,club,name,q,num,pos,nat,stint,confidence,lang,title,rev in rows('squad','season,competition,club,player,player_qid,shirt_number,position,nationality,stint,confidence,source_lang,source_title,source_revid'):
        if confidence!='attested': skip('inferred'); continue
        if not q or not re.fullmatch(r'Q[0-9]+',q): skip('no_qid'); continue
        if not name or not rev or not lang or not title: skip('no_provenance'); continue
        cid=clubs.get(club)
        if not db.execute('SELECT 1 FROM club_seasons WHERE season=? AND competition=? AND club_id=?',(season,comp,cid)).fetchone(): skip('no_club_season'); continue
        person(q,name)
        if not db.execute('INSERT OR IGNORE INTO squads(season,competition,club_id,person_id,shirt_number,position,nationality,stint,source_lang,source_title,source_revid) VALUES (?,?,?,?,?,?,?,?,?,?,?)',(season,comp,cid,q,num,pos,nat,stint or 'unknown',lang,title,rev)).rowcount: skip('duplicate_squad')
    for club,q,name,start,end in rows('coach','club,coach_qid,coach_name,start_date,end_date'):
        if not q or not re.fullmatch(r'Q[0-9]+',q) or not name or club not in clubs: skip('coach_unresolved'); continue
        person(q,name)
        db.execute('INSERT OR IGNORE INTO coach_tenures(club_id,person_id,start_date,end_date) VALUES (?,?,?,?)',(clubs[club],q,str(start) if start else '',str(end) if end else ''))
    db.commit()
    report={t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['clubs','competitions','people','club_seasons','squads','coach_tenures']}
    for k,sql in {'linked_people':'SELECT count(*) FROM people WHERE catalog_id IS NOT NULL','distinct_players':'SELECT count(distinct person_id) FROM squads','distinct_coaches':'SELECT count(distinct person_id) FROM coach_tenures','seasons_with_squads':'SELECT count(distinct season) FROM squads','clubs_with_squads':'SELECT count(distinct club_id) FROM squads','latest_squad_rows':"SELECT count(*) FROM squads WHERE season='2026/27'",'integrity':'PRAGMA main.integrity_check'}.items(): report[k]=db.execute(sql).fetchone()[0]
    report['foreign_key_errors']=len(db.execute('PRAGMA main.foreign_key_check').fetchall())
    report['skipped']=skipped
    db.close()
    return report
if __name__=='__main__':
    root=ROOT/'raw/ofb'
    archive=ROOT/'raw/ofb.tar.gz'
    root.mkdir(parents=True,exist_ok=True)
    if not archive.exists(): urllib.request.urlretrieve(URL,archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA: raise ValueError('archive digest mismatch')
    with tarfile.open(archive) as t: t.extractall(root,filter='data')
    print(json.dumps(build(ROOT/'fd.sqlite',ROOT/'fd_history.sqlite',root),indent=2))
