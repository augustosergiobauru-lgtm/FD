"""Import attributed historical squads into a separate CC BY-SA overlay."""
import sqlite3, pathlib, duckdb, hashlib, json, re, sys, urllib.request, tarfile
from nation_codes import normalize_code
ROOT=pathlib.Path(__file__).resolve().parent
URL='https://github.com/florentfougeres/OpenFootballBase-Data/releases/download/data-1.38.4/openfootballbase-data.tar.gz'
SHA='34d325a8f8ac2f60d47240d029fe4c46f287d91b724df50233ef0485d6fcd09e'
def load_excluded_competitions():
    """Competitions approved for removal from the 2026/27 season only
    (user decision 2026-12-08, see excluded_competitions.json). Other
    seasons keep their history; clubs/people are never deleted."""
    path = ROOT / "excluded_competitions.json"
    if not path.exists():
        return set()
    return {c["code"] for c in json.loads(path.read_text(encoding="utf-8"))["competitions"]}


def load_excluded_clubs():
    """Clubs approved for removal from the 2026/27 season only
    (user decision 2026-12-08, see excluded_clubs.json). The club
    stays in the cadastro and in other seasons; only its 2026/27
    squad/version lines go. The league it plays in is kept."""
    path = ROOT / "excluded_clubs.json"
    if not path.exists():
        return set()
    return {c["code"] for c in json.loads(path.read_text(encoding="utf-8"))["clubs"]}


def load_excluded_versions():
    """Individual 2026/27 versions approved for removal (user decision
    2026-12-09, see excluded_versions.json): 678 (person, club) pairs
    without evidence in any accessible source — 221 no corte das 221 e
    457 no corte final (opção 4). Only those squad rows are skipped;
    the calibrated versions of the same clubs stay, and the clubs/people
    stay in the cadastro and in other seasons."""
    path = ROOT / "excluded_versions.json"
    if not path.exists():
        return set()
    return {(v["person_id"], v["club_id"])
            for v in json.loads(path.read_text(encoding="utf-8"))["versions"]}


def build(base, out, root):
    if out.exists(): raise FileExistsError(out)
    excluded = load_excluded_competitions()
    excluded_clubs = load_excluded_clubs()
    excluded_versions = load_excluded_versions()
    d=duckdb.connect()
    db=sqlite3.connect(out)
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('ATTACH DATABASE ? AS catalog',(str(base),))
    db.executescript("""
    CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE clubs(id TEXT PRIMARY KEY,title TEXT NOT NULL,country TEXT,city TEXT,stadium TEXT,capacity INTEGER);
    CREATE TABLE competitions(code TEXT PRIMARY KEY,name TEXT,country TEXT,level INTEGER);
    CREATE TABLE people(id TEXT PRIMARY KEY,name TEXT NOT NULL,catalog_id TEXT,link_source TEXT);
    CREATE TABLE club_seasons(season TEXT,competition TEXT REFERENCES competitions(code),club_id TEXT REFERENCES clubs(id),source_lang TEXT,source_title TEXT,source_revid INTEGER,reported_players INTEGER,gap TEXT,PRIMARY KEY(season,competition,club_id));
    CREATE TABLE squads(id INTEGER PRIMARY KEY,season TEXT,competition TEXT,club_id TEXT,person_id TEXT REFERENCES people(id),shirt_number INTEGER,position TEXT,nationality TEXT,nationality_source TEXT DEFAULT 'ofb',stint TEXT,source_lang TEXT,source_title TEXT,source_revid INTEGER,FOREIGN KEY(season,competition,club_id) REFERENCES club_seasons(season,competition,club_id),UNIQUE(season,competition,club_id,person_id,stint));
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
        if season == '2026/27' and comp in excluded: continue
        if season == '2026/27' and clubs.get(club) in excluded_clubs: continue
        if club in clubs and db.execute('SELECT 1 FROM competitions WHERE code=?',(comp,)).fetchone():
            db.execute('INSERT OR IGNORE INTO club_seasons VALUES (?,?,?,?,?,?,?,?)',(season,comp,clubs[club],lang,title,rev,n,gap))
    catalog={q:i for q,i in db.execute('SELECT wikidata,id FROM catalog.people WHERE wikidata IS NOT NULL')}
    def person(q,name):
        db.execute('INSERT OR IGNORE INTO people(id,name,catalog_id) VALUES (?,?,?)',(q,name,catalog.get(q)))
        return q
    skipped={}
    def skip(reason): skipped[reason]=skipped.get(reason,0)+1
    for season,comp,club,name,q,num,pos,nat,stint,confidence,lang,title,rev in rows('squad','season,competition,club,player,player_qid,shirt_number,position,nationality,stint,confidence,source_lang,source_title,source_revid'):
        if confidence!='attested': skip('inferred'); continue
        if not q or not re.fullmatch(r'Q[0-9]+',q): skip('no_qid'); continue
        if not name or not rev or not lang or not title: skip('no_provenance'); continue
        cid=clubs.get(club)
        if season == '2026/27' and (q, cid) in excluded_versions: skip('excluded_version_221'); continue
        if not db.execute('SELECT 1 FROM club_seasons WHERE season=? AND competition=? AND club_id=?',(season,comp,cid)).fetchone(): skip('no_club_season'); continue
        person(q,name)
        if not db.execute('INSERT OR IGNORE INTO squads(season,competition,club_id,person_id,shirt_number,position,nationality,stint,source_lang,source_title,source_revid) VALUES (?,?,?,?,?,?,?,?,?,?,?)',(season,comp,cid,q,num,pos,nat,stint or 'unknown',lang,title,rev)).rowcount: skip('duplicate_squad')
    # --- Step 2a: backfill missing squad nationalities from evidence only ---
    # A squad row with no nationality is filled ONLY when the same person has
    # exactly one distinct normalized nationality in other seasons (and the
    # Reep base nationality, when present, agrees), or when other seasons
    # have none and the Reep base gives one unambiguous code. Conflicts and
    # missing evidence stay NULL. See nation_codes.py.
    hist_codes={}
    for pid,nat in db.execute("SELECT person_id,nationality FROM squads WHERE nationality IS NOT NULL AND trim(nationality)!=''"):
        code=normalize_code(nat)
        if code: hist_codes.setdefault(pid,set()).add(code)
    base_codes={}
    for pid,nat in db.execute("SELECT id,nationality FROM catalog.people WHERE nationality IS NOT NULL AND trim(nationality)!=''"):
        code=normalize_code(nat)
        if code: base_codes[pid]=code
    resolved={}
    for pid in {r[0] for r in db.execute("SELECT person_id FROM squads WHERE nationality IS NULL OR trim(nationality)=''")}:
        h=hist_codes.get(pid,set()); b=base_codes.get(pid)
        if len(h)==1 and (b is None or b in h): resolved[pid]=(next(iter(h)),'other_season')
        elif not h and b: resolved[pid]=(b,'reep_base')
    backfilled={}
    for pid,(code,source) in resolved.items():
        cur=db.execute("UPDATE squads SET nationality=?,nationality_source=? WHERE person_id=? AND (nationality IS NULL OR trim(nationality)='')",(code,source,pid))
        backfilled[source]=backfilled.get(source,0)+cur.rowcount
    # --- Step 2b: link history people verified by date of birth ---
    # Only the pairs in history_link_evidence.json, each verified at build
    # time again (name, base birth_date, base wikidata must be NULL). Name +
    # position + nationality alone was proven unsafe (37 candidates had
    # different birth dates), so no other linking is done here.
    evidence=json.loads((ROOT/'history_link_evidence.json').read_text(encoding='utf-8'))
    linked=0; link_skipped={}
    for item in evidence['links']:
        row=db.execute("SELECT name FROM people WHERE id=?",(item['history_id'],)).fetchone()
        brow=db.execute("SELECT name,birth_date,wikidata FROM catalog.people WHERE id=?",(item['catalog_id'],)).fetchone()
        if not row or not brow or row[0]!=item['name'] or brow[1]!=item['birth_date'] or (brow[2] is not None and brow[2]!=item['history_id']):
            link_skipped['verification_failed']=link_skipped.get('verification_failed',0)+1; continue
        cur=db.execute("UPDATE people SET catalog_id=?,link_source='dob_verified' WHERE id=? AND catalog_id IS NULL",(item['catalog_id'],item['history_id']))
        linked+=cur.rowcount
    for club,q,name,start,end in rows('coach','club,coach_qid,coach_name,start_date,end_date'):
        if not q or not re.fullmatch(r'Q[0-9]+',q) or not name or club not in clubs: skip('coach_unresolved'); continue
        person(q,name)
        db.execute('INSERT OR IGNORE INTO coach_tenures(club_id,person_id,start_date,end_date) VALUES (?,?,?,?)',(clubs[club],q,str(start) if start else '',str(end) if end else ''))
    db.commit()
    report={t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['clubs','competitions','people','club_seasons','squads','coach_tenures']}
    report['nationality_backfilled']=backfilled
    report['nationality_backfilled_persons']=len(resolved)
    report['people_linked_dob_verified']=linked
    report['people_link_skipped']=link_skipped
    report['people_still_unlinked']=db.execute('SELECT count(*) FROM people WHERE catalog_id IS NULL').fetchone()[0]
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
