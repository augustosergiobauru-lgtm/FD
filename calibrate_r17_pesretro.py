"""Round 17 — Pes Retro Stats (Brasileirão) OVR calibration.

Source: https://pesretrostats.com/league/37d90aed-brasileirao
16 clubs, 400 players collected 2026-12-09 from the public team pages
(base squad only; the site describes its ratings as PES 6 & PES 21
stats — i.e. a PES 2021-style base rating, NOT a POTM/special card).
File: raw/pesretro_base.csv (club,player,position,ovr) transcribed from
the team pages opened 2026-12-09 06:20-06:24 UTC.

Method (same as rounds 4/5/15):
- Dry-run validation first: match every Pes Retro row against the FD
  2026/27 versions that ALREADY have a calibration line (FC26/27,
  eFootball, pesdb, PES2021) and compare Pes Retro OVR with the FD
  calibrated OVR. Fit OLS, report bias/MAE, decide the conversion.
- Apply only to versions still FD-v0.2, via the shared
  match_short_source matcher (name+club+compatible position, unique,
  nationality tiebreak, FD-side uniqueness guards). No invented OVR.
- OVR update uses ratings.estimate_target(pos, converted) and writes a
  version_calibration row with source='PesRetro', so a rebuild from
  the same inputs reproduces it.
Usage: python3 calibrate_r17_pesretro.py [--apply]
Without --apply: validation + dry-run match list only, no DB write.
"""
import collections, csv, json, math, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from calibrate_ratings import (  # noqa: E402
    COMPAT_POSITIONS, EFOOT_BROAD, NAME_ALIASES, _short_row, build_short_index,
    clubs_equal,
    match_short_source, norm_club, norm_name, normalize_code,
)
import ratings  # noqa: E402


def load_pesretro(path):
    out = []
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            out.append(_short_row(
                r['player'], False, r['club'],
                EFOOT_BROAD.get((r['position'] or '').strip()),
                int(r['ovr']), 'pesretro:' + norm_club(r['club']) + ':' + norm_name(r['player']),
                r['club'], 'https://pesretrostats.com/league/37d90aed-brasileirao',
                None))
    return out


def _is_subseq(short, long):
    it = iter(long)
    return all(any(t == x for x in it) for t in short)


def match_pesretro(fd, idx, sc, rows, allv):
    """Shared short-source matcher, plus a subsequence tier the shared
    matcher lacks: the Pes Retro name's tokens are an ordered subsequence
    of the FD full name ('Nathan Mendes' in 'Nathan Gabriel de Souza
    Mendes', 'Ruan Tressoldi' in 'Ruan Tressoldi Netto'). Requires >=2
    source tokens, same club, compatible position, and uniqueness on
    BOTH sides (only one source row at the club fits, only one FD
    version at the club has those tokens as a subsequence)."""
    m, key = match_short_source(fd, idx, sc, 'PesRetro')
    if m:
        return m, key
    fd_toks = fd['name'].split()
    cands = []
    for r in rows:
        if r['pos'] != fd['pos'] and r['pos'] not in COMPAT_POSITIONS.get(fd['pos'], {fd['pos']}):
            continue
        if not clubs_equal(fd['club'], r['club']):
            continue
        src_toks = sorted(r['names'], key=len)[0].split()
        if len(src_toks) < 2 or len(src_toks) >= len(fd_toks):
            continue
        if _is_subseq(src_toks, fd_toks):
            cands.append(r)
    if len(cands) != 1:
        return None, None
    src_toks = sorted(cands[0]['names'], key=len)[0].split()
    hits = 0
    for v in allv:
        if not clubs_equal(norm_club(v[8]), fd['club']):
            continue
        if _is_subseq(src_toks, norm_name(v[6]).split()):
            hits += 1
    if hits != 1:
        return None, None
    return cands[0], 'name-subsequence+club+position (PesRetro)'


def fd_rows(db):
    return list(db.execute("""SELECT v.id,v.person_id,v.club_id,v.position,v.overall,v.method,
        COALESCE(NULLIF(bp.name,''),p.name),p.name AS hist_name,c.title,s.nationality,bp.birth_date FROM versions v
        JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
        LEFT JOIN history.squads s ON s.person_id=v.person_id AND s.club_id=v.club_id AND s.season=v.season
        LEFT JOIN base.people bp ON bp.id=v.person_id
        WHERE v.season='2026/27'"""))


def counters(all_versions):
    fd_first = collections.Counter(); fd_rest = collections.Counter(); fd_suffix = collections.Counter()
    for _vid, _pid, _club, _pos, _ovr, _method, _name, _hist, _title, _nat, _bdate in all_versions:
        toks = norm_name(_name).split(); clubn = norm_club(_title)
        if toks:
            fd_first[(clubn, toks[0])] += 1
            if len(toks) >= 2:
                fd_rest[(clubn, ' '.join(toks[1:]), toks[0][0])] += 1
                for k in range(2, len(toks) + 1):
                    fd_suffix[(clubn, tuple(toks[-k:]))] += 1
    return (fd_first, fd_rest, fd_suffix)


def fd_dict(v):
    vid, pid, club, pos, ovr, method, name, hist_name, title, nat, bdate = v
    if not norm_name(name or ''):
        name = hist_name
    fd_year = int(bdate[:4]) if bdate and bdate[:4].isdigit() else None
    names = {norm_name(name)}
    for n in list(names):
        names |= NAME_ALIASES.get(n, set())
    return {'names': names, 'name': norm_name(name), 'club': norm_club(title), 'pos': pos,
            'nat': normalize_code(nat) if nat else None, 'birth_year': fd_year}


def main():
    apply = '--apply' in sys.argv
    db = sqlite3.connect(ROOT / 'fd_ratings.sqlite')
    db.execute('ATTACH DATABASE ? AS history', (str(ROOT / 'fd_history.sqlite'),))
    db.execute('ATTACH DATABASE ? AS base', (str(ROOT / 'fd.sqlite'),))
    rows = load_pesretro(ROOT / 'raw/pesretro_base.csv')
    idx = build_short_index(rows)
    allv = fd_rows(db)
    sc = counters(allv)
    cal = {r[0]: r for r in db.execute(
        'SELECT version_id, source, fc_overall, fd_overall FROM version_calibration')}
    # --- validation: Pes Retro OVR vs FD calibrated OVR (already-calibrated versions)
    pairs = []
    for v in allv:
        if v[0] not in cal:
            continue
        m, key = match_pesretro(fd_dict(v), idx, sc, rows, allv)
        if m:
            pairs.append((v[6], v[7], v[3], m['ovr'], cal[v[0]][3], key))
    diffs = [p[3] - p[4] for p in pairs]
    n = len(pairs)
    mean = sum(diffs) / n if n else 0.0
    mae_direct = sum(abs(d) for d in diffs) / n if n else 0.0
    # OLS FD_cal = a + b * pesretro
    xs = [p[3] for p in pairs]; ys = [p[4] for p in pairs]
    mx = sum(xs) / n; my = sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    a = my - b * mx
    mae_ols = sum(abs((a + b * x) - y) for x, y in zip(xs, ys)) / n if n else 0.0
    mae_shift = sum(abs((x + round(-mean)) - y) for x, y in zip(xs, ys)) / n if n else 0.0
    print(f'VALIDATION pairs={n} pesretro-FDcal mean={mean:+.2f} median={sorted(diffs)[n//2] if n else 0:+.0f} '
          f'MAE_direct={mae_direct:.2f} OLS a={a:.2f} b={b:.3f} MAE_ols={mae_ols:.2f} '
          f'shift={round(-mean):+d} MAE_shift={mae_shift:.2f}')
    for p in sorted(pairs, key=lambda p: abs(p[3] - p[4]), reverse=True)[:15]:
        print(f'  OUTLIER {p[0]} ({p[1]}, {p[2]}): pesretro={p[3]} fd_cal={p[4]} diff={p[3]-p[4]:+d} [{p[5]}]')
    # --- dry-run / apply on the TRUE pending only: versions with NO
    # calibration line at all. (715 versions have method FD-v0.2 but DO
    # have a calibration line with ovr_changed=0 — an earlier source
    # already claimed them; never overwrite those.)
    conv = lambda o: max(48, min(94, round(a + b * o)))
    matched = []; changed = 0
    for v in allv:
        if v[5] != 'FD-v0.2' or v[0] in cal:
            continue
        m, key = match_pesretro(fd_dict(v), idx, sc, rows, allv)
        if not m:
            continue
        new = conv(m['ovr'])
        matched.append([v[6], v[8], v[3], v[4], m['ovr'], new, key])
        if new != v[4]:
            changed += 1
    print(f'DRYRUN matched={len(matched)} changed={changed} unchanged={len(matched)-changed}')
    by_club = collections.Counter(x[1] for x in matched)
    print('by_club:', dict(by_club.most_common()))
    for x in matched:
        print(f'  MATCH {x[0]} ({x[1]}, {x[2]}): FD {x[3]} -> pesretro {x[4]} -> FD {x[5]} [{x[6]}]')
    if not apply:
        print('DRY RUN ONLY — no DB write. Re-run with --apply to apply.')
        return
    for v in allv:
        if v[5] != 'FD-v0.2' or v[0] in cal:
            continue
        m, key = match_pesretro(fd_dict(v), idx, sc, rows, allv)
        if not m:
            continue
        new = conv(m['ovr'])
        ch = 1 if new != v[4] else 0
        new_ovr = v[4]
        if ch:
            new_ovr, values = ratings.estimate_target(v[3], new)
            db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',
                       (new_ovr, 'PesRetro-calibrated', v[0]))
            for at, val in zip(ratings.ATTR, values):
                db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?',
                           (val, v[0], at))
        db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                   (v[0], 'PesRetro', m['id'], m['ovr'], new_ovr, v[4], None, m['club'],
                    key + ' (base %d -> %d)' % (m['ovr'], new), ch))
    db.commit()
    out = {'validation_pairs': n, 'validation_mean': round(mean, 2), 'validation_mae_direct': round(mae_direct, 2),
           'ols_a': round(a, 2), 'ols_b': round(b, 3), 'ols_mae': round(mae_ols, 2),
           'matched': len(matched), 'changed': changed, 'by_club': dict(by_club), 'matches': matched}
    (ROOT / 'pesretro_r17_report.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('APPLIED. Report: pesretro_r17_report.json')


if __name__ == '__main__':
    main()
