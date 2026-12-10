"""Round 17b — Top-5 leagues GitHub dataset (m-mahadi/top5-football-dataset)
OVR calibration for the European reserves/youth still FD-v0.2.

Source: https://github.com/m-mahadi/top5-football-dataset
File: raw/top5_player_seasons.csv (5,693 player-seasons, 2024/25 + 2025/26,
Premier/La Liga/Serie A/Bundesliga/Ligue 1; SoFIFA FC26 attributes).
Only the 2025/26 season rows are used (latest), and only fifa_overall_rating
— the same EA FC26 scale as the existing FC26 source, so OVR is used
directly (validated in dry-run against already-calibrated FD versions).
Same safe matcher as rounds 4/5/15/17 (name+club+compatible position,
unique, nationality tiebreak, FD-side uniqueness guards).
Usage: python3 calibrate_r17b_top5.py [--apply]
"""
import collections, csv, json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from calibrate_ratings import (  # noqa: E402
    NAME_ALIASES, _short_row, build_short_index, match_short_source,
    norm_club, norm_name, normalize_code,
)
import ratings  # noqa: E402

POSMAP = {'GK': 'GK', 'DF': 'DF', 'MF': 'MF', 'FW': 'FW'}


def load_top5(path):
    out = []
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if (r.get('season_label') or '') != '2025/26':
                continue
            ovr = r.get('fifa_overall_rating')
            if not ovr:
                continue
            pos = (r.get('pos') or '').strip().split(',')[0].strip()
            broad = POSMAP.get(pos)
            if not broad:
                continue
            out.append(_short_row(
                r['player'], False, r['team'], broad, int(float(ovr)),
                'top5:' + norm_club(r['team']) + ':' + norm_name(r['player']),
                r['team'], 'https://github.com/m-mahadi/top5-football-dataset',
                None))
    return out


def main():
    apply = '--apply' in sys.argv
    db = sqlite3.connect(ROOT / 'fd_ratings.sqlite')
    db.execute('ATTACH DATABASE ? AS history', (str(ROOT / 'fd_history.sqlite'),))
    db.execute('ATTACH DATABASE ? AS base', (str(ROOT / 'fd.sqlite'),))
    rows = load_top5(ROOT / 'raw/top5_player_seasons.csv')
    idx = build_short_index(rows)
    allv = list(db.execute("""SELECT v.id,v.person_id,v.club_id,v.position,v.overall,v.method,
        COALESCE(NULLIF(bp.name,''),p.name),p.name AS hist_name,c.title,s.nationality,bp.birth_date FROM versions v
        JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
        LEFT JOIN history.squads s ON s.person_id=v.person_id AND s.club_id=v.club_id AND s.season=v.season
        LEFT JOIN base.people bp ON bp.id=v.person_id
        WHERE v.season='2026/27'"""))
    fd_first = collections.Counter(); fd_rest = collections.Counter(); fd_suffix = collections.Counter()
    for _vid, _pid, _club, _pos, _ovr, _method, _name, _hist, _title, _nat, _bdate in allv:
        toks = norm_name(_name).split(); clubn = norm_club(_title)
        if toks:
            fd_first[(clubn, toks[0])] += 1
            if len(toks) >= 2:
                fd_rest[(clubn, ' '.join(toks[1:]), toks[0][0])] += 1
                for k in range(2, len(toks) + 1):
                    fd_suffix[(clubn, tuple(toks[-k:]))] += 1
    sc = (fd_first, fd_rest, fd_suffix)

    def fd_dict(v):
        vid, pid, club, pos, ovr, method, name, hist_name, title, nat, bdate = v
        if not norm_name(name or ''):
            name = hist_name
        fd_year = int(bdate[:4]) if bdate and bdate[:4].isdigit() else None
        names = {norm_name(name)}
        for n in list(names):
            names |= NAME_ALIASES.get(n, set())
        return {'names': names, 'club': norm_club(title), 'pos': pos,
                'nat': normalize_code(nat) if nat else None, 'birth_year': fd_year}

    cal = {r[0]: r for r in db.execute(
        'SELECT version_id, source, fc_overall, fd_overall FROM version_calibration')}
    pairs = []
    for v in allv:
        if v[0] not in cal:
            continue
        m, key = match_short_source(fd_dict(v), idx, sc, 'Top5')
        if m:
            pairs.append((v[6], v[7], v[3], m['ovr'], cal[v[0]][3], key))
    diffs = [p[3] - p[4] for p in pairs]
    n = len(pairs)
    print(f'VALIDATION pairs={n} top5-FDcal mean={sum(diffs)/n:+.2f}' if n else 'VALIDATION pairs=0',
          f' MAE={sum(abs(d) for d in diffs)/n:.2f}' if n else '')
    for p in sorted(pairs, key=lambda p: abs(p[3] - p[4]), reverse=True)[:10]:
        print(f'  OUTLIER {p[0]} ({p[1]}, {p[2]}): top5={p[3]} fd_cal={p[4]} diff={p[3]-p[4]:+d}')
    matched = []; changed = 0
    for v in allv:
        if v[5] != 'FD-v0.2' or v[0] in cal:
            continue
        m, key = match_short_source(fd_dict(v), idx, sc, 'Top5')
        if not m:
            continue
        new = max(48, min(94, m['ovr']))
        matched.append([v[6], v[8], v[3], v[4], m['ovr'], new, key])
        if new != v[4]:
            changed += 1
    print(f'DRYRUN matched={len(matched)} changed={changed} unchanged={len(matched)-changed}')
    print('by_club:', dict(collections.Counter(x[1] for x in matched).most_common()))
    for x in matched:
        print(f'  MATCH {x[0]} ({x[1]}, {x[2]}): FD {x[3]} -> top5 {x[4]} -> FD {x[5]} [{x[6]}]')
    if not apply:
        print('DRY RUN ONLY — no DB write. Re-run with --apply to apply.')
        return
    for v in allv:
        if v[5] != 'FD-v0.2' or v[0] in cal:
            continue
        m, key = match_short_source(fd_dict(v), idx, sc, 'Top5')
        if not m:
            continue
        new = max(48, min(94, m['ovr']))
        ch = 1 if new != v[4] else 0
        new_ovr = v[4]
        if ch:
            new_ovr, values = ratings.estimate_target(v[3], new)
            db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',
                       (new_ovr, 'Top5-calibrated', v[0]))
            for at, val in zip(ratings.ATTR, values):
                db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?',
                           (val, v[0], at))
        db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                   (v[0], 'Top5', m['id'], m['ovr'], new_ovr, v[4], None, m['club'],
                    key + ' (FC26 SoFIFA via top5, base %d)' % m['ovr'], ch))
    db.commit()
    out = {'validation_pairs': n, 'matched': len(matched), 'changed': changed,
           'by_club': dict(collections.Counter(x[1] for x in matched)), 'matches': matched}
    (ROOT / 'top5_r17b_report.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('APPLIED. Report: top5_r17b_report.json')


if __name__ == '__main__':
    main()
