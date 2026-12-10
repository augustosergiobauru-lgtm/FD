import sys; sys.path.insert(0,'.')
import sqlite3, statistics, collections
from calibrate_ratings import (load_efootball, load_pesdb, match_efootball,
    match_pesdb, efoot_to_fd, build_short_index, norm_name, norm_club,
    NAME_ALIASES, normalize_code)
con=sqlite3.connect('fd_ratings.sqlite')
hdb=sqlite3.connect('fd_history.sqlite')
club_title={r[0]:r[1] for r in hdb.execute('SELECT id, title FROM clubs')}
fdb=sqlite3.connect('fd.sqlite')
people={r[0]:(r[1],r[2],r[3]) for r in fdb.execute('SELECT id,name,birth_date,nationality FROM people')}
cal={r[0]:r for r in con.execute("SELECT version_id,source,fc_overall,fd_overall FROM version_calibration")}
vers={}
for vid,pid,club,pos,ovr,method in con.execute("SELECT id,person_id,club_id,position,overall,method FROM versions WHERE season='2026/27'"):
    name,dob,nat=people.get(pid,('?','?','?'))
    names={norm_name(name)} - {''}
    if not names: continue
    for _n in list(names): names |= NAME_ALIASES.get(_n,set())
    vers[vid]={'names':names,'club':norm_club(club_title.get(club,club)),'pos':pos,
               'nat':normalize_code(nat) if nat else None,'name':name,
               'club_title':club_title.get(club,club),'ovr':ovr}
rows=[]; seen=set()
for loader,path,matcher in [(load_efootball,'raw/efootball_base.csv',match_efootball),
        (load_efootball,'raw/efootball_r16_asia.csv',match_efootball),
        (load_efootball,'raw/efootball_r16_brasil.csv',match_efootball),
        (load_efootball,'raw/efootball_r16_resto.csv',match_efootball),
        (load_pesdb,'raw/pesdb_base.csv',match_pesdb)]:
    src=loader(path); idx=build_short_index(src)
    for vid,v in vers.items():
        c=cal.get(vid)
        if not c or not str(c[1]).startswith('FC'): continue
        if vid in seen: continue
        m,key=matcher(v, idx)
        if m:
            seen.add(vid)
            conv=efoot_to_fd(m['ovr'])
            rows.append((v['name'],v['club_title'],m['ovr'],conv,c[3],conv-c[3],c[1],path))
print("pairs:",len(rows))
errs=[abs(r[5]) for r in rows]
print("MAE", round(statistics.mean(errs),2), "bias", round(statistics.mean([r[5] for r in rows]),2),
      "max", max(errs), "within2:", sum(1 for e in errs if e<=2), "/", len(errs))
xs=[r[2] for r in rows]; ys=[r[4] for r in rows]
mx=sum(xs)/len(xs); my=sum(ys)/len(ys)
b=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
a=my-b*mx
print(f"OLS refit on new pairs: FD = {a:.2f} + {b:.3f}*efoot  (old: -21.78 + 1.329)")
for r in sorted(rows,key=lambda r:-abs(r[5]))[:12]: print(r)
