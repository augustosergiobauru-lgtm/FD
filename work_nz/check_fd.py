import json, sqlite3, urllib.request, urllib.parse
def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'FD-research/1.0'})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())
# George Best + Luis Hernandez (born 1968) via Wikipedia API
for title in ['George Best','Luis Hernández (footballer, born 1968)']:
    d=get('https://en.wikipedia.org/w/api.php?action=query&prop=pageprops&titles='+urllib.parse.quote(title)+'&format=json')
    print(title, json.dumps(d['query']['pages'], ensure_ascii=False))
d=json.load(open('work_nz/wikidata_nz.json'))
d['George Best']={'qid':'Q164521','label':'George Best','desc':'Northern Irish footballer (1946–2005)','dob':'1946-05-22'}
json.dump(d, open('work_nz/wikidata_nz.json','w'), ensure_ascii=False, indent=1)
db=sqlite3.connect('fd.sqlite')
print('--- by QID ---')
for n,v in d.items():
    q=v.get('qid')
    row=db.execute("SELECT id,name,birth_date,nationality FROM people WHERE id=?",(q,)).fetchone() if q else None
    print(('IN ' if row else 'OUT'), n, q, v.get('dob'), row)
print('--- name search for OUT ones ---')
for n,v in d.items():
    q=v.get('qid')
    row=db.execute("SELECT id,name,birth_date,nationality FROM people WHERE id=?",(q,)).fetchone() if q else None
    if not row:
        rows=db.execute("SELECT id,name,birth_date,nationality FROM people WHERE name LIKE ? LIMIT 5",('%'+n.split()[0]+'%',)).fetchall()
        print(n, '->', rows)
