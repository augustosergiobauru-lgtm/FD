import json, sqlite3, urllib.request
def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'FD-research/1.0'})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())
ent=get('https://www.wikidata.org/w/api.php?action=wbgetentities&ids=Q433097|Q485697|Q167828&props=claims|labels&languages=en&format=json')['entities']
for q,e in ent.items():
    dob=e.get('claims',{}).get('P569',[])
    print(q, e.get('labels',{}).get('en',{}).get('value'), [(c.get('mainsnak',{}).get('datavalue',{}).get('value',{}).get('time')) for c in dob])
db=sqlite3.connect('fd.sqlite')
for q in ['Q433097','Q485697','Q167828']:
    print(q, db.execute("SELECT id,name,birth_date,nationality FROM people WHERE id=?",(q,)).fetchone())
    print('  versions:', db.execute("SELECT count(*) FROM versions WHERE person_id=?",(q,)).fetchone() if db.execute("SELECT count(*) FROM sqlite_master WHERE name='versions'").fetchone()[0] else 'no versions table in fd.sqlite')
print('tables:', [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")])
# any of the 57 with versions in fd_ratings?
import sqlite3 as s
r=s.connect('fd_ratings.sqlite')
print('ratings tables:', [x[0] for x in r.execute("SELECT name FROM sqlite_master WHERE type='table'")])
