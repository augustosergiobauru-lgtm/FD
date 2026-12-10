#!/usr/bin/env python3
"""Rodada 15 — cruzamento local v2 (indices por sobrenome E primeiro token).

Le: pending_r15.csv, cands_2021_anyclub.csv, pesdb2021_collect.csv,
    raw/fc26_players.csv, raw/fc27_full_players.csv
Imprime: 1) matches PES2021 x pendentes (+ guarda FC), 1b) matches fracos (sobrenome
          so) p/ adjudicacao manual, 1c) conflitos de nacionalidade p/ adjudicacao,
          2) pares PES2021 x FC26 + OLS, 3) clubes 2020/21 ainda nao cobertos.
Regra de ano: idade PES2021 -> ano nasc em {2020-idade, 2021-idade} (janela exata,
sem tolerancia extra).
"""
import csv, unicodedata, re
from collections import Counter, defaultdict

BASE = '/home/hatch/workspace/goals/jogo-fd-para-android/hidden_files/fd-build/'

def norm(s):
    if not s:
        return ''
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode('ascii')
    s = s.lower().replace('-', ' ').replace("'", ' ')
    s = re.sub(r'[^a-z0-9 ]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def tokens(s):
    return norm(s).split()

CLUB_STOP = {'cr', 'se', 'sc', 'fc', 'ec', 'ss', 'as', 'real', 'clube', 'esporte',
             'futebol', 'de', 'do', 'da', 'dos', 'das', 'sfc', 'cf', 'ac', 'us', 'cd',
             'ud', 'sd', 'rc', 'ca', 'aa', 'sp', 'fbc', 'calcio', 'football', 'club',
             'atletico', 'athletico'}
def club_norm(s):
    return ' '.join(t for t in tokens(s) if t not in CLUB_STOP)

NAT_ALIAS = {
    'united states': 'usa', 'usa': 'usa', 'us': 'usa',
    'ivory coast': 'civ', "cote d'ivoire": 'civ', 'cote divoire': 'civ',
    'bosnia and herzegovina': 'bih', 'bosnia-herzegovina': 'bih',
    'korea republic': 'south korea', 'south korea': 'south korea', 'korea': 'south korea',
    'england': 'england', 'great britain': 'england', 'united kingdom': 'england',
    'democratic republic of congo': 'dr congo', 'dr congo': 'dr congo',
    'cape verde': 'cape verde', 'cabo verde': 'cape verde',
    'czech republic': 'czechia', 'czechia': 'czechia',
    'iran': 'iran', 'islamic republic of iran': 'iran',
    'tanzania': 'tanzania', 'united republic of tanzania': 'tanzania',
    'venezuela': 'venezuela', 'bolivarian republic of venezuela': 'venezuela',
    'bolivia': 'bolivia', 'plurinational state of bolivia': 'bolivia',
    'moldova': 'moldova', 'republic of moldova': 'moldova',
    'russia': 'russia', 'russian federation': 'russia',
    'syria': 'syria', 'syrian arab republic': 'syria',
    'palestine': 'palestine', 'state of palestine': 'palestine',
    'swaziland': 'eswatini', 'eswatini': 'eswatini',
}
def nat_norm(s):
    return NAT_ALIAS.get(norm(s), norm(s))

def name_match_tok(pt, ft):
    if not pt or not ft:
        return None
    if pt == ft:
        return 'strong'
    if len(pt) == 1:
        if len(ft) == 1 and pt[0] == ft[0]:
            return 'single'
        if pt[0] == ft[-1]:
            return 'weak'
        return None
    if pt[-1] != ft[-1]:
        return None
    p0, f0 = pt[0], ft[0]
    if p0 == f0:
        pass
    elif len(p0) == 1 and f0.startswith(p0):
        pass
    elif len(f0) == 1 and p0.startswith(f0):
        pass
    else:
        return None
    pm = Counter(t for t in pt[1:-1] if len(t) > 1)
    fm = Counter(t for t in ft[1:-1] if len(t) > 1)
    if pm != fm:
        return None
    return 'initial'

PES2FD = {'GK': 'GK', 'CB': 'DF', 'LB': 'DF', 'RB': 'DF', 'DMF': 'MF',
          'CMF': 'MF', 'LMF': 'MF', 'RMF': 'MF', 'AMF': 'MF',
          'LWF': 'FW', 'RWF': 'FW', 'SS': 'FW', 'CF': 'FW'}
def pos_compat(pes_pos, fd_pos):
    p, f = PES2FD.get(pes_pos, '?'), fd_pos
    if p == '?' or not f:
        return False
    if p == 'GK' or f == 'GK':
        return p == 'GK' and f == 'GK'
    if p == f:
        return True
    return {p, f} in ({'DF', 'MF'}, {'MF', 'FW'})

def read_csv(path):
    with open(path, newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))

pending = read_csv(BASE + 'pending_r15.csv')
cands = read_csv(BASE + 'cands_2021_anyclub.csv')
collect = read_csv(BASE + 'pesdb2021_collect.csv')
fc26 = read_csv(BASE + 'raw/fc26_players.csv')
fc27 = read_csv(BASE + 'raw/fc27_full_players.csv')

cand_by_pid = {c['person_id']: c for c in cands}

def fc26_name(r):
    cn = (r.get('commonName') or '').strip()
    return cn if cn else ((r.get('firstName') or '') + ' ' + (r.get('lastName') or '')).strip()
def fc26_year(r):
    try:
        return int((r.get('birthdate') or '').split('/')[2].split()[0])
    except Exception:
        return None
def fc27_name(r):
    cn = (r.get('common_name') or '').strip()
    return cn if cn else ((r.get('first_name') or '') + ' ' + (r.get('last_name') or '')).strip()
def fc27_year(r):
    try:
        return int((r.get('birthdate') or '').split('-')[2])
    except Exception:
        return None

def build_index(rows, name_fn, year_fn, nat_col):
    idx = defaultdict(list)
    for r in rows:
        t = tokens(name_fn(r))
        if not t:
            continue
        e = (t, year_fn(r), nat_norm(r.get(nat_col) or ''), r)
        idx[t[-1]].append(e)
        idx[t[0]].append(e)  # primeiro token tb (p/ nomes de 1 token no FD)
    return idx

fc26_idx = build_index(fc26, fc26_name, fc26_year, 'nationality')
fc27_idx = build_index(fc27, fc27_name, fc27_year, 'nationality')
pend_idx = defaultdict(list)
for p in pending:
    t = tokens(p['name'])
    if not t:
        continue
    try:
        by = int((p['birth_date'] or '')[:4])
    except Exception:
        by = None
    e = (t, by, nat_norm(p.get('nationality') or ''), p)
    pend_idx[t[-1]].append(e)
    pend_idx[t[0]].append(e)

def year_ok(y, byear_hi):
    """byear_hi = 2021-idade. Aceita {byear_hi-1, byear_hi}."""
    if y is None or byear_hi is None:
        return True
    return (byear_hi - 1) <= y <= byear_hi

def lookup(idx, qtok, byear_hi, nat, skip_nat=False):
    out = []
    keys = {qtok[-1], qtok[0]}
    for k in keys:
        for (t, y, n, r) in idx.get(k, []):
            m = name_match_tok(qtok, t)
            if not m:
                continue
            if not year_ok(y, byear_hi):
                continue
            if not skip_nat and nat and n and nat != n:
                continue
            out.append((m, r))
    # dedupe por id do objeto
    seen = set()
    ded = []
    for m, r in out:
        if id(r) in seen:
            continue
        seen.add(id(r))
        ded.append((m, r))
    return ded

print(f"pendentes={len(pending)} cands2021={len(cands)} coletados={len(collect)} fc26={len(fc26)} fc27full={len(fc27)}")

def guard_for(fd_name, fd_dob, fd_nat):
    byear = int(fd_dob[:4]) if fd_dob else None
    fnat = nat_norm(fd_nat)
    ftok = tokens(fd_name)
    guard = []
    for (mm, r) in lookup(fc26_idx, ftok, byear, fnat):
        guard.append(f"FC26 {r.get('overallRating')} @{r.get('team')} ({r.get('leagueName')})")
    for (mm, r) in lookup(fc27_idx, ftok, byear, fnat):
        if (r.get('gender') or '') == "Women's Football":
            continue
        guard.append(f"FC27full {r.get('overall_rating')} @{r.get('club')} ({r.get('league')})")
    return guard

def fmt(m):
    return (f"- {m['fd_name']} | FD {m['fd_club']} {m['fd_pos']} b.{m['fd_dob']} {m['fd_nat']} simOVR {m['fd_ovr_sim']} "
            f"| PES2021 {m['pes_ovr']} {m['pes_pos']} @{m['pes_team']} idade {m['pes_age']} [{m['tier']}/{m['match']}/{m['source']}]"
            f" | GUARDA: {'; '.join(m['guard']) if m['guard'] else 'nenhuma evidencia FC'}")

print("\n===== 1) MATCHES PES2021 x PENDENTES =====")
matches, weak_list, natconf_list = [], [], []
seen = set()
for row in collect:
    qtok = tokens(row['player_name'])
    try:
        page = int(row['pes_age'])
    except Exception:
        page = None
    byear_hi = 2021 - page if page is not None else None
    pnat = nat_norm(row.get('nationality') or '')
    # 1a) com nacionalidade
    for (m, p) in lookup(pend_idx, qtok, byear_hi, pnat):
        if m == 'weak':
            weak_list.append((row, p, m))
            continue
        if not pos_compat(row['pes_pos'], p['position']):
            continue
        key = (row['player_name'], p['person_id'])
        if key in seen:
            continue
        seen.add(key)
        c = cand_by_pid.get(p['person_id'])
        club2021 = c['club_2021'] if c else None
        tier = 'same-club' if club2021 and club_norm(club2021) == club_norm(row['pes_team']) else 'fallback'
        d = {'pes_name': row['player_name'], 'pes_team': row['pes_team'], 'pes_pos': row['pes_pos'],
             'pes_ovr': int(row['pes_ovr']), 'pes_age': page,
             'fd_name': p['name'], 'fd_club': p['club'], 'fd_pos': p['position'],
             'fd_dob': p['birth_date'], 'fd_nat': p['nationality'],
             'fd_ovr_sim': p['overall'], 'person_id': p['person_id'],
             'club_2021': club2021, 'tier': tier, 'match': m, 'source': row['source']}
        d['guard'] = guard_for(d['fd_name'], d['fd_dob'], d['fd_nat'])
        matches.append(d)
    # 1c) conflitos de nacionalidade (nome+DOB+posicao OK, nat difere)
    for (m, p) in lookup(pend_idx, qtok, byear_hi, pnat, skip_nat=True):
        if m == 'weak':
            continue
        fnat = nat_norm(p.get('nationality') or '')
        if not pnat or not fnat or pnat == fnat:
            continue
        if not pos_compat(row['pes_pos'], p['position']):
            continue
        key = ('natconf', row['player_name'], p['person_id'])
        if key in seen:
            continue
        seen.add(key)
        natconf_list.append((row, p, m))

print(f"total matches: {len(matches)}")
for m in sorted(matches, key=lambda x: (x['tier'], x['fd_club'], x['fd_name'])):
    print(fmt(m))

print(f"\n===== 1b) MATCHES FRACOS (sobrenome so — adjudicar manualmente) =====")
for (row, p, m) in weak_list:
    print(f"- PES '{row['player_name']}' {row['pes_pos']} {row['pes_ovr']} @{row['pes_team']} idade {row['pes_age']} {row.get('nationality')} "
          f"<> FD '{p['name']}' {p['club']} {p['position']} b.{p['birth_date']} {p['nationality']} sim{p['overall']}")

print(f"\n===== 1c) CONFLITOS DE NACIONALIDADE (adjudicar manualmente) =====")
for (row, p, m) in natconf_list:
    print(f"- PES '{row['player_name']}' {row['pes_pos']} {row['pes_ovr']} @{row['pes_team']} idade {row['pes_age']} nat={row.get('nationality')} "
          f"<> FD '{p['name']}' {p['club']} {p['position']} b.{p['birth_date']} nat={p['nationality']} sim{p['overall']}")

print("\n===== 2) PARES PES2021 x FC26 (ajuste) =====")
pairs, seen_pair = [], set()
for row in collect:
    qtok = tokens(row['player_name'])
    try:
        page = int(row['pes_age'])
    except Exception:
        continue
    byear_hi = 2021 - page
    pnat = nat_norm(row.get('nationality') or '')
    hits = lookup(fc26_idx, qtok, byear_hi, pnat)
    if not hits:
        continue
    mm, r = hits[0]
    key = (norm(row['player_name']), fc26_year(r))
    if key in seen_pair:
        continue
    seen_pair.add(key)
    pairs.append((row['player_name'], row['pes_team'], row['pes_pos'], int(row['pes_ovr']),
                  page, fc26_name(r), r.get('team'), r.get('position'),
                  int(r['overallRating']), fc26_year(r)))
print(f"pares: {len(pairs)}")
for p in sorted(pairs, key=lambda x: x[3]):
    print(f"  {p[0]} ({p[1]} {p[2]} {p[3]}, {p[4]}a) -> FC26 {p[8]} {p[7]} @{p[6]} (b.{p[9]})  diff={p[8]-p[3]:+d}")
if pairs:
    xs = [p[3] for p in pairs]; ys = [p[8] for p in pairs]
    n = len(pairs); mx = sum(xs)/n; my = sum(ys)/n
    sxy = sum((x-mx)*(y-my) for x, y in zip(xs, ys)); sxx = sum((x-mx)**2 for x in xs)
    b = sxy/sxx if sxx else 0; a = my - b*mx
    mae_direct = sum(abs(y-x) for x, y in zip(xs, ys))/n
    mae_fit = sum(abs(y-(a+b*x)) for x, y in zip(xs, ys))/n
    mae_efoot = sum(abs(y-max(48, min(94, round(-21.78+1.329*x)))) for x, y in zip(xs, ys))/n
    bias = sum(y-x for x, y in zip(xs, ys))/n
    print(f"\nOLS FC26 = {a:.2f} + {b:.3f} * PES2021  (n={n})")
    print(f"vies medio (FC26-PES2021) = {bias:+.2f} | MAE direto = {mae_direct:.2f} | MAE OLS = {mae_fit:.2f} | MAE conv. eFootball = {mae_efoot:.2f}")
    for lab, sel in [('idade<=25', [p for p in pairs if p[4] <= 25]),
                     ('idade>25', [p for p in pairs if p[4] > 25]),
                     ('idade>=30', [p for p in pairs if p[4] >= 30])]:
        if sel:
            d = [p[8]-p[3] for p in sel]
            print(f"  {lab}: n={len(sel)} vies medio={sum(d)/len(d):+.2f} min={min(d):+d} max={max(d):+d}")

print("\n===== 3) PENDENTES COM CLUBE 2020/21 AINDA NAO COBERTO =====")
covered = {club_norm(r['pes_team']) for r in collect}
covered.add(club_norm('Free Agents'))
by_club = Counter()
for c in cands:
    if club_norm(c['club_2021']) not in covered:
        by_club[c['club_2021']] += 1
for club, cnt in by_club.most_common():
    print(f"  {club}: {cnt}")
print(f"total pendentes-cands sem cobertura: {sum(by_club.values())} de {len(cands)}")
