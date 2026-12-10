"""Rodada 15 — verifica a allow-list adjudicada (41 versoes) contra os
1.324 pendentes reais (pending_r15.csv) e o metodo no DB.
Criterios: nome normalizado + DOB (quando conhecida) + clube (substring)
+ posicao. Falha se nao houver EXATAMENTE 1 versao pendente por entrada.
Escreve allow_r15_verified.json com person_id/version_id/clube exato."""
import csv, json, sqlite3, unicodedata, sys

ROOT = '/home/hatch/workspace/goals/jogo-fd-para-android/hidden_files/fd-build'

def norm(s):
    s = unicodedata.normalize('NFKD', (s or '').lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return ' '.join(s.split())

# (fd_name, dob, club_hint, fd_pos, pes_ovr, pes_name, pes_team, pes_pos,
#  pes_age, pes_nat, source, source_url)
ALLOW = [
 ("Éverson","1990-07-22","Atlético Mineiro","GK",77,"Éverson","Atlético Mineiro","GK",30,"Brazil","pesdb","https://pesdb.net/pes2021/players/?team=ATL%C3%89TICO%20MINEIRO"),
 ("Gerson","1997-05-20","Cruzeiro","MF",81,"Gerson","Flamengo","CMF",23,"Brazil","pesmaster-console","https://www.pesmaster.com/flamengo/pes-2021/team/1248/"),
 ("Thiago Maia","1997-03-23","Internacional","MF",76,"Thiago Maia","Flamengo","DMF",23,"Brazil","pesmaster-console","https://www.pesmaster.com/flamengo/pes-2021/team/1248/"),
 ("João Paulo","1995-06-29","Bahia","GK",75,"João Paulo","Santos","GK",25,"Brazil","pesmaster-console","https://www.pesmaster.com/santos/pes-2021/team/1254/"),
 ("Heitor","2000-11-05","Chapecoense","DF",67,"Heitor","Internacional","RB",20,"Brazil","pesmaster-console","https://www.pesmaster.com/internacional/pes-2021/team/1252/"),
 ("Keiller","1996-10-29","Coritiba","GK",66,"Keiller","Internacional","GK",24,"Brazil","pesmaster-console","https://www.pesmaster.com/internacional/pes-2021/team/1252/"),
 ("Andreas Pereira","1996-01-01","Palmeiras","MF",78,"Andreas Pereira","Lazio","AMF",24,"Brazil","pesmaster-console","https://www.pesmaster.com/lazio/pes-2021/team/122/"),
 ("Mohamed Fares","1996-02-15","Lazio","DF",77,"Mohamed Fares","Lazio","LMF",24,"Algeria","pesmaster-console","https://www.pesmaster.com/lazio/pes-2021/team/122/"),
 ("Hotaka Nakamura","1997-08-12","Machida","DF",67,"Hotaka Nakamura","FC Tokyo","RB",23,"Japan","pesmaster-console","https://www.pesmaster.com/fc-tokyo/pes-2021/team/150/"),
 ("Yoshitake Suzuki","1998-07-06","Fagiano","DF",63,"Yoshitake Suzuki","FC Tokyo","DMF",22,"Japan","pesmaster-console","https://www.pesmaster.com/fc-tokyo/pes-2021/team/150/"),
 ("Ryō Hatsuse","1997-07-10","Gamba","DF",68,"Ryō Hatsuse","Vissel Kobe","LB",23,"Japan","pesmaster-console","https://www.pesmaster.com/vissel-kobe/pes-2021/team/65694/"),
 ("Takuya Yasui","1998-11-21","JEF United","MF",63,"Takuya Yasui","Vissel Kobe","AMF",22,"Japan","pesmaster-console","https://www.pesmaster.com/vissel-kobe/pes-2021/team/65694/"),
 ("Diego Pituca","1992-08-15","V-Varen","MF",74,"Diego Pituca","Free Agents","CMF",28,"Brazil","pesdb","https://pesdb.net/pes2021/?id=117721"),
 ("Sho Inagaki","1991-12-25","Nagoya","MF",69,"Sho Inagaki","Nagoya Grampus","CMF",29,"Japan","pesmaster-console","https://www.pesmaster.com/nagoya-grampus/pes-2021/team/155/"),
 ("Matheus Thuler","1999-03-10","Vissel","DF",70,"Thuler","Flamengo","CB",21,"Brazil","pesmaster-console","https://www.pesmaster.com/flamengo/pes-2021/team/1248/"),
 ("Maurício","2001-06-22","Palmeiras","MF",71,"Maurício","Internacional","AMF",19,"Brazil","pesmaster-console","https://www.pesmaster.com/internacional/pes-2021/team/1252/"),
 ("Tyias Browning","1994-05-27","Shanghai Port","DF",68,"Jiang Guangtai","Guangzhou Evergrande","CB",26,"China","pesmaster-console","https://www.pesmaster.com/guangzhou-evergrande/pes-2021/team/310/"),
 ("Kei Ishikawa","1992-09-30","Shimizu","GK",62,"Kei Ishikawa","Gamba Osaka","GK",28,"Japan","pesmaster-console","https://www.pesmaster.com/gamba-osaka/pes-2021/team/157/"),
 ("Shumpei Naruse","2001-01-17","Kashiwa","FW",63,"Shumpei Naruse","Nagoya Grampus","RMF",19,"Japan","pesmaster-console","https://www.pesmaster.com/nagoya-grampus/pes-2021/team/155/"),
 ("Kazunari Ichimi","1997-11-10","Tokyo Verdy","FW",67,"Kazunari Ichimi","Gamba Osaka","CF",23,"Japan","pesmaster-console","https://www.pesmaster.com/gamba-osaka/pes-2021/team/157/"),
 ("John Hou Sæter","1998-01-13","Yunnan","MF",67,"John Hou Sæter","Beijing Guoan","RMF",22,"Norway","pesmaster-console","https://www.pesmaster.com/beijing-guoan/pes-2021/team/295/"),
 ("Nico Yennaris","1993-05-24","Shanghai Shenhua","MF",72,"Li Ke","Beijing Guoan","CMF",27,"China","pesmaster-console","https://www.pesmaster.com/beijing-guoan/pes-2021/team/295/"),
 ("Monchu","1999-09-13","Juárez","MF",73,"Monchu","Girona","CMF",21,"Spain","pesmaster-console","https://www.pesmaster.com/girona-r/pes-2021/team/2187/"),
 ("Valery Fernández","1999-11-23","Viseu","FW",70,"Valery","Girona","RWF",21,"Spain","pesmaster-console","https://www.pesmaster.com/girona-r/pes-2021/team/2187/"),
 ("Juanpe","1991-04-30","San Luis","DF",73,"Juanpe","Girona","CB",29,"Spain","pesmaster-console","https://www.pesmaster.com/girona-r/pes-2021/team/2187/"),
 ("Maycon","1997-07-15","Atlético Mineiro","MF",76,"Maycon","Shakhtar Donetsk","CMF",23,"Brazil","pesmaster-console","https://www.pesmaster.com/shakhtar-donetsk/pes-2021/team/1232/"),
 ("Fernando","1999-03-01","Bragantino","FW",71,"Fernando","Shakhtar Donetsk","LWF",21,"Brazil","pesmaster-console","https://www.pesmaster.com/shakhtar-donetsk/pes-2021/team/1232/"),
 ("Tetê","2000-02-15","Grêmio","FW",78,"Tetê","Shakhtar Donetsk","RWF",20,"Brazil","pesmaster-console","https://www.pesmaster.com/shakhtar-donetsk/pes-2021/team/1232/"),
 ("Matheus Fernandes","1998-06-30","Bragantino","MF",72,"Matheus Fernandes","Barcelona","CMF",22,"Brazil","pesmaster-console","https://www.pesmaster.com/pes-2021/compare/?id=114661"),
 ("Bernard","1992-09-08","Atlético Mineiro","MF",77,"Bernard","Everton","LWF",28,"Brazil","pesmaster-console","https://www.pesmaster.com/everton-b/pes-2021/team/177/"),
 ("Felipe Anderson","1993-04-15","Palmeiras","MF",82,"Felipe Anderson","Porto","LMF",27,"Brazil","pesmaster-console","https://www.pesmaster.com/porto/pes-2021/team/192/"),
 ("Danilo","1996-02-28","Grêmio","MF",77,"Danilo Barbosa","Nice","CMF",24,"Brazil","pesmaster-console","https://www.pesmaster.com/danilo-barbosa/pes-2021/player/103066/"),
 ("Ryotaro Meshino","1998-06-18","Gamba","MF",67,"Ryotaro Meshino","Rio Ave","SS",22,"Japan","pesmaster-console","https://www.pesmaster.com/rio-ave/pes-2021/team/1979/"),
 ("Crysan","1996-07-07","Shandong","FW",69,"Cryzan","Santa Clara","CF",24,"Brazil","pesmaster-console","https://www.pesmaster.com/santa-clara/pes-2021/team/2391/"),
 ("Kewin","1995-01-25","Fagiano","GK",65,"Kewin","Moreirense","GK",25,"Brazil","pesmaster-console","https://www.pesmaster.com/moreirense/pes-2021/team/2388/"),
 ("Jefferson Galego","1997-04-04","Bucheon","FW",62,"Jefferson Galego","Moreirense","CF",23,"Brazil","pesmaster-console","https://www.pesmaster.com/moreirense/pes-2021/team/2388/"),
 ("Kaio","1995-09-18","Botafogo","DF",75,"Kaio","Krasnodar","CB",25,"Brazil","pesmaster-console","https://www.pesmaster.com/krasnodar/pes-2021/team/2618/"),
 ("Wanderson","1994-10-07","Cruzeiro","FW",78,"Wanderson","Krasnodar","RWF",26,"Brazil","pesmaster-console","https://www.pesmaster.com/krasnodar/pes-2021/team/2618/"),
 ("Matías Viña","1997-11-09","Cruzeiro","DF",74,"M. Viña","Palmeiras","LB",23,"Uruguay","pesmaster-console","https://www.pesmaster.com/m-vina/pes-2021/player/135400/"),
 ("Gustavo Scarpa","1994-01-05","Atlético Mineiro","MF",78,"Gustavo Scarpa","Palmeiras","AMF",26,"Brazil","pesmaster-console","https://www.pesmaster.com/e-lamela/pes-2021/player/40716/"),
 ("Gustavo Gómez","1993-05-06","Palmeiras","DF",81,"Helge Solis","Palmeiras","CB",27,"Paraguay","pesmaster-console","https://www.pesmaster.com/helge-solis/pes-2021-mobile/player/307900/"),
]

pend = list(csv.DictReader(open(f'{ROOT}/pending_r15.csv', encoding='utf-8')))
by_name = {}
for r in pend:
    by_name.setdefault(norm(r['name']), []).append(r)

db = sqlite3.connect(f'{ROOT}/fd_ratings.sqlite')
fails, out = [], []
for (name, dob, hint, pos, ovr, pname, pteam, ppos, page, pnat, src, url) in ALLOW:
    cands = by_name.get(norm(name), [])
    if dob:
        cands = [c for c in cands if c['birth_date'] == dob]
    if len(cands) != 1:
        fails.append((name, dob, f'{len(cands)} candidatos por nome+DOB'))
        continue
    c = cands[0]
    problems = []
    if norm(hint) not in norm(c['club']):
        problems.append(f"clube FD '{c['club']}' nao contem '{hint}'")
    if c['position'] != pos:
        problems.append(f"posicao FD {c['position']} != {pos}")
    # idade PES 2021 (lancamento set/2020): 2020-ano_nasc ou 2021-ano_nasc
    by = int(dob[:4]) if dob else None
    age_ok = by is not None and page in (2020 - by, 2021 - by)
    if not age_ok:
        problems.append(f"idade PES {page} incompatível com nasc {dob}")
    m = db.execute("SELECT method FROM versions WHERE id=?", (c['version_id'],)).fetchone()
    if not m or m[0] != 'FD-v0.2':
        problems.append(f"metodo no DB: {m}")
    if problems:
        fails.append((name, dob, '; '.join(problems)))
        continue
    out.append({'fd_name': name, 'person_id': c['person_id'], 'version_id': c['version_id'],
                'dob': dob, 'fd_nat': c['nationality'], 'fd_club': c['club'], 'fd_pos': pos,
                'fd_sim_ovr': int(c['overall']), 'pes_ovr': ovr, 'pes_name': pname,
                'pes_team': pteam, 'pes_pos': ppos, 'pes_age': page, 'pes_nat': pnat,
                'source': src, 'source_url': url})
    print(f"OK  {name:20s} {c['person_id']:12s} {c['club']:35s} {pos} sim={c['overall']:>2s} -> PES2021 {ovr} ({pname} @ {pteam} {ppos}, {page}a, {pnat})")

print(f"\nverificados: {len(out)}/{len(ALLOW)}")
if fails:
    print("FALHAS:")
    for f in fails:
        print("  ", f)
    sys.exit(1)
# unicidade de versao
vids = [o['version_id'] for o in out]
assert len(set(vids)) == len(vids), "version_id duplicado!"
json.dump(out, open(f'{ROOT}/allow_r15_verified.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print("allow_r15_verified.json escrito.")
