import json, urllib.request, urllib.parse, time
names = ["Alex Morgan","Tobin Heath","Henrik Larsson","Zlatan Ibrahimović","Lotta Schelin","Caroline Seger","Eusébio","Luís Figo","Pepe","Homare Sawa","Aya Miyama","Yūki Nagasato","Hristo Stoichkov","Samuel Eto'o","Davor Šuker","Petr Čech","Pavel Nedvěd","Michael Laudrup","Peter Schmeichel","Michael Essien","Ferenc Puskás","Roy Keane","Didier Drogba","Yaya Touré","Luis Hernández","Hugo Sánchez","George Best","Gheorghe Hagi","Lev Yashin","Kenny Dalglish","Nemanja Vidić","Andriy Shevchenko","Gareth Bale","Ryan Giggs","Cha Bum-kun","Christine Sinclair","Hege Riise","Clarence Seedorf","Marc Overmars","Jens Lehmann","Jari Litmanen","Christian Vieri","Filippo Inzaghi","Rui Costa","Deco","Hidetoshi Nakata","Jay-Jay Okocha","Sissi","Formiga","Nadine Angerer","Birgit Prinz","Steffi Jones","Camille Abily","Marinette Pichon","Kelly Smith","Ellen White"]
def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'FD-research/1.0'})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())
out={}
for n in names:
    s=get('https://www.wikidata.org/w/api.php?action=wbsearchentities&search='+urllib.parse.quote(n)+'&language=en&format=json&limit=5')
    cands=[c for c in s.get('search',[]) if 'football' in (c.get('description','') or '').lower() or 'soccer' in (c.get('description','') or '').lower() or 'player' in (c.get('description','') or '').lower()]
    pick=(cands[0] if cands else (s['search'][0] if s.get('search') else None))
    out[n]={'qid':pick['id'],'label':pick.get('label'),'desc':pick.get('description')} if pick else {'error':'none'}
    time.sleep(0.1)
# Luis Hernandez El Matador: search explicitly
for q in ['Luis Hernández El Matador','Luis Hernandez born 1968 footballer']:
    s=get('https://www.wikidata.org/w/api.php?action=wbsearchentities&search='+urllib.parse.quote(q)+'&language=en&format=json&limit=5')
    print(q, '->', [(c['id'],c.get('label'),c.get('description')) for c in s.get('search',[])])
qids=[v['qid'] for v in out.values() if 'qid' in v]
for i in range(0,len(qids),40):
    ents=get('https://www.wikidata.org/w/api.php?action=wbgetentities&ids='+'|'.join(qids[i:i+40])+'&props=claims&format=json')['entities']
    for n,v in out.items():
        if v.get('qid') in ents:
            cl=ents[v['qid']].get('claims',{}).get('P569',[{}])[0].get('mainsnak',{}).get('datavalue',{}).get('value',{})
            v['dob']=cl.get('time','')[1:11]
json.dump(out, open('work_nz/wikidata_nz.json','w'), ensure_ascii=False, indent=1)
for n,v in out.items(): print(n, v.get('qid'), v.get('dob'), v.get('label'))
