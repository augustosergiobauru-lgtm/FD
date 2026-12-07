"""Build local FD catalog from checked open-source snapshots; no invented ratings."""
import csv, sqlite3, pathlib, re, hashlib, json, unicodedata, sys
ROOT=pathlib.Path(__file__).resolve().parent
RAW=ROOT/'raw'
def key(*parts):
    return hashlib.sha256('|'.join(parts).casefold().encode()).hexdigest()[:24]
def clean(s): return unicodedata.normalize('NFC',s.strip())
def build(target):
    if target.exists(): raise FileExistsError(target)
    db=sqlite3.connect(target)
    db.executescript((ROOT/'schema.sql').read_text())
    for name,url,rev in [('reep','https://github.com/withqwerty/reep','2026.25'),('clubs','https://github.com/openfootball/clubs',json.load(open(RAW/'clubs-tree.json'))['sha']),('leagues','https://github.com/openfootball/leagues',json.load(open(RAW/'leagues-tree.json'))['sha'])]:
        db.execute('INSERT INTO sources VALUES (?,?,?,?)',(name,url,'CC0-1.0',rev))
    skipped=duplicates=0
    with open(RAW/'people.csv',encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):
            name=clean(r['name']); role=r['type']; qid=r['key_wikidata'].strip() or None
            if not name or role not in ('player','coach') or not r['reep_id']: skipped+=1; continue
            pid=qid or r['reep_id']
            h=r['height_cm']; h=int(h) if h.isdigit() else None
            c=db.execute('INSERT OR IGNORE INTO people VALUES (?,?,?,?,?,?,?,?)',(pid,qid,name,r['full_name'] or None,r['date_of_birth'] or None,r['nationality'] or None,h,'reep'))
            if c.rowcount==0: duplicates+=1
            if role=='player': db.execute('INSERT OR IGNORE INTO players VALUES (?,?)',(pid,r['position'] or None))
            else: db.execute('INSERT OR IGNORE INTO coaches(person_id) VALUES (?)',(pid,))
    rejected={}
    for kind in ('clubs','stadiums','leagues'):
        count=0
        base=RAW/('leagues-master' if kind=='leagues' else 'clubs-master')
        for path in sorted(base.rglob('*'+kind+'.txt')):
            if any(p.startswith(('0-','1-')) for p in path.relative_to(base).parts): continue
            if kind!='leagues' and not re.fullmatch(r'[a-z]{2,3}\.'+kind+r'\.txt',path.name): continue
            country=path.parent.name; last=None
            for line in path.read_text(encoding='utf-8-sig').splitlines():
                s=clean(line.split('#',1)[0])
                if not s: continue
                if s.startswith('='):
                    if not s.startswith('=='): country=s.strip('= ').strip() or country
                    last=None; continue
                if s.startswith('|'):
                    if last:
                        for a in s.split('|')[1:]:
                            if clean(a): db.execute('INSERT OR IGNORE INTO aliases VALUES (?,?,?)',(kind,last,clean(a)))
                    continue
                if line[:1].isspace() or s.startswith(('*','@','!','-')): count+=1; continue
                if kind=='leagues':
                    m=re.match(r'([\w.]+)\s{2,}(.+)',s)
                    if not m: count+=1; continue
                    code,name=m.groups(); id=key(kind,country,code,name)
                    db.execute('INSERT OR IGNORE INTO leagues VALUES (?,?,?,?,?,?)',(id,name,country,code,'leagues',s))
                else:
                    parts=[clean(x) for x in s.split(',')]; name=parts[0].replace('$','')
                    if not name or not any(c.isalpha() for c in name): count+=1; continue
                    id=key(kind,country,name)
                    if kind=='stadiums':
                        cap=next((int(x.replace('_','')) for x in parts[1:] if re.fullmatch(r'[0-9_]+',x)),None)
                        city=parts[-1] if len(parts)>2 else None
                        db.execute('INSERT OR IGNORE INTO stadiums VALUES (?,?,?,?,?,?,?)',(id,name,country,city,cap,'clubs',s))
                    else:
                        db.execute('INSERT OR IGNORE INTO clubs(id,name,country,source_id,raw) VALUES (?,?,?,?,?)',(id,name,country,'clubs',s))
                last=id
        rejected[kind]=count
    db.commit()
    report={t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['people','players','coaches','clubs','stadiums','leagues','aliases','memberships','player_versions','facecards']}
    report.update(skipped_people=skipped,merged_person_rows=duplicates,skipped_lines=rejected,integrity=db.execute('PRAGMA integrity_check').fetchone()[0],foreign_key_errors=len(db.execute('PRAGMA foreign_key_check').fetchall()))
    db.close()
    return report
if __name__=='__main__':
    print(json.dumps(build(pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ROOT/'fd.sqlite')),ensure_ascii=False,indent=2))
