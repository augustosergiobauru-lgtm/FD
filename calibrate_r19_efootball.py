"""Round 19 — eFootball / pesdb calibration of the remaining 473 (2026-12-09).

Calibrates 12 versions of season 2026/27 with no row in
version_calibration, from eFootball base cards (efootballdb.com team
pages, fresh 2026-12-09) and pesdb.net Standard base cards.

REFIT FORMULA (this round only): the old conversion
FD = round(-21.78 + 1.329 * eFoot) was revalidated on 56
identity-verified pairs (eFootball/pesdb rows matched to versions
already calibrated by FC26/FC27, an independent source):
MAE 3.14, bias +2.54 (old formula systematically overestimates).
Trimmed OLS (|res| <= 5, n=49, outliers removed): FD = -20.94 +
1.291 * eFoot (MAE 2.37, bias +1.96); full OLS (n=56): -19.68 +
1.265 * eFoot. This round adopts the trimmed refit:
    FD = round(-20.94 + 1.291 * eFoot_base), clamp [48, 94]
for BOTH eFootball and pesdb rows (pesdb Standard = same eFootball
base scale). The ~250 eFootball calibrations from earlier rounds keep
the old formula (never overwritten); r19 rows sit ~2 OVR below what
the old formula would give — see CALIBRATION.md round 19.

Matches (12): 10 straight matcher matches on the r19 raw files, 2
manual adjudications (documented in MATCHES + CALIBRATION.md):
- Yuta Arai: pesdb has 2 rows (FC Tokyo RMF 65 / Tokyo Verdy LMF
  68); the FC Tokyo row was EXCLUDED from the r19 file after strict
  club adjudication, so the r19 file alone resolves Tokyo Verdy
  LMF 68 automatically.
- Wallisson: eFootball lists him at Coritiba CMF 70, but he
  transferred Coritiba -> Mirassol on 31/07/2026 (contract to Dec
  2027, 11 Serie A apps for Mirassol in 2026); FD club Mirassol is
  correct, the source club is a stale snapshot.
- Riquelme: FD single-token name = Diogo Riquelme (DOB 2005-04-23
  exact, "known as Diogo Riquelme or just Riquelme", Athletico
  Paranaense midfielder), eFootball CMF 64.
- Joao Pedro (Santos GK): raw/efootball_base.csv lists him as CF
  64; the fresh team page (2026-12-09) lists him as GK 64 — the
  r19 row corrects the position; base OVR unchanged.

Only versions with NO version_calibration row and method FD-v0.2 are
touched; nothing is overwritten, nothing is deleted, main untouched.

Usage: python3 calibrate_r19_efootball.py [--apply]
Without --apply: dry-run only, no DB write.
"""
import collections, csv, json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from calibrate_ratings import (  # noqa: E402
    load_efootball, load_pesdb, build_short_index, match_efootball,
    match_pesdb, norm_name, norm_club, NAME_ALIASES, normalize_code)
import ratings  # noqa: E402

# trimmed refit (see module docstring); old formula kept for comparison
REFIT_A, REFIT_B = -20.94, 1.291
OLD_A, OLD_B = -21.78, 1.329


def clamp(o):
    return max(48, min(94, o))


def convert(base):
    return clamp(round(REFIT_A + REFIT_B * base))


def convert_old(base):
    return clamp(round(OLD_A + OLD_B * base))


# version_id, FD name, FD club title, source, base OVR, fc_id, fc_club(norm), match_key, auto?
MATCHES = [
    ('b38cf6b97e5ef8be016d5b9f', 'JD Gunn', 'New England Revolution',
     'eFootball', 65, 'efootballdb-team-4157', 'new england revolution',
     'name+club+position (eFootball base) (base 65)', True),
    ('626a1844a8da6236a2cfbcee', 'Gustavinho', 'Red Bull Bragantino',
     'eFootball', 69, 'efootballdb-team-2459', 'red bull bragantino',
     'name+club+position (eFootball base) (base 69)', True),
    ('e427adf8aa0c7f8780e6cc7b', 'Vinicius Pereira', 'Red Bull Bragantino',
     'eFootball', 70, 'efootballdb-team-2459', 'red bull bragantino',
     'name+club+position (eFootball base) (base 70)', True),
    ('fb438543fe39a375a0cdf38c', 'Kashif Bangnagande', 'FC Tokyo',
     'pesdb', 70, 'pesdb-team-fc-tokyo', 'fc tokyo',
     'name+club+position (pesdb base) (base 70)', True),
    ('0fa069cf7966616afba1f12a', 'Yuta Arai', 'Tokyo Verdy',
     'pesdb', 68, 'pesdb-team-tokyo-verdy', 'tokyo verdy',
     'manual adjudication: pesdb has 2 Yuta Arai rows (FC Tokyo RMF 65 '
     '/ Tokyo Verdy LMF 68); FC Tokyo row excluded from r19 file after '
     'strict club adjudication, r19 file resolves Tokyo Verdy LMF 68 '
     '(base 68)', True),
    ('4144a6d3b549c5ea407c3dd6', 'João Pedro', 'Santos FC',
     'eFootball', 64, 'efootballdb-team-1254', 'santos',
     'name+club+position (eFootball base) (base 64); raw file listed him '
     'as CF, fresh team page 2026-12-09 lists GK — position corrected', True),
    ('1afaabe6d79603c4e5683f32', 'Erik Lima', 'Vissel Kobe',
     'eFootball', 71, 'efootballdb-team-158', 'vissel kobe',
     'name+club+position (eFootball base) (base 71); id=158 is the '
     'current Vissel page (id=16542 is the older duplicate, no Erik Lima)',
     True),
    ('e8984addf8a0e9618ae16bd8', 'Sho Omori', 'Kashima Antlers',
     'eFootball', 68, 'efootballdb-team-146', 'kashima antlers',
     'name+club+position (eFootball base) (base 68); source name '
     '"Omori Sho" LB', True),
    ('24711db9db6ec28c4e494fb7', 'Hinata Kida', 'JEF United Chiba',
     'pesdb', 68, 'pesdb-team-jef-united-chiba', 'jef united chiba',
     'name+club+position (pesdb base) (base 68); source name '
     '"Kida Hinata" DMF', True),
    ('922320795b69813b12d8b4f6', 'Yusei Toshida', 'Gamba Osaka',
     'pesdb', 67, 'pesdb-team-gamba-osaka', 'gamba osaka',
     'name+club+position (pesdb base) (base 67); source name '
     '"Toshida Yusei" CF', True),
    ('53bbbbe7f2297d0ff55fb4cc', 'Wallisson', 'Mirassol Futebol Clube',
     'eFootball', 70, 'efootballdb-team-1931', 'mirassol futebol clube',
     'manual adjudication: eFootball lists Wallisson at Coritiba CMF 70; '
     'transfer Coritiba -> Mirassol 31/07/2026 confirmed (contract to Dec '
     '2027, Serie A apps for Mirassol), FD club correct, source club stale '
     '(base 70)', False),
    ('7beb034a1e29a87aa0aa5870', 'Riquelme', 'Club Athletico Paranaense',
     'eFootball', 64, 'efootballdb-team-1930', 'club athletico paranaense',
     'manual adjudication: FD "Riquelme" = Diogo Riquelme, DOB 2005-04-23 '
     'exact, "known as Diogo Riquelme or just Riquelme", Athletico '
     'midfielder; eFootball CMF 64 (base 64)', False),
]

EXPECTED = {  # version_id -> refit FD OVR (guard against typos)
    'b38cf6b97e5ef8be016d5b9f': 63, '626a1844a8da6236a2cfbcee': 68,
    'e427adf8aa0c7f8780e6cc7b': 69, 'fb438543fe39a375a0cdf38c': 69,
    '0fa069cf7966616afba1f12a': 67, '4144a6d3b549c5ea407c3dd6': 62,
    '1afaabe6d79603c4e5683f32': 71, 'e8984addf8a0e9618ae16bd8': 67,
    '24711db9db6ec28c4e494fb7': 67, '922320795b69813b12d8b4f6': 66,
    '53bbbbe7f2297d0ff55fb4cc': 69, '7beb034a1e29a87aa0aa5870': 62,
}


def main():
    apply = '--apply' in sys.argv
    db = sqlite3.connect(ROOT / 'fd_ratings.sqlite')
    hdb = sqlite3.connect(ROOT / 'fd_history.sqlite')
    club_title = {r[0]: r[1] for r in hdb.execute('SELECT id, title FROM clubs')}
    hdb.close()
    fdb = sqlite3.connect(ROOT / 'fd.sqlite')
    people = {r[0]: (r[1], r[2], r[3])
              for r in fdb.execute('SELECT id,name,birth_date,nationality FROM people')}
    fdb.close()
    vers = {r[0]: r for r in db.execute(
        "SELECT id, person_id, club_id, position, overall, method "
        "FROM versions WHERE season='2026/27'")}
    cal = {r[0] for r in db.execute('SELECT version_id FROM version_calibration')}

    # FD-side uniqueness counters (as in calibrate_ratings main)
    allv = list(db.execute(
        "SELECT v.id,v.person_id,v.club_id,v.position FROM versions v "
        "WHERE v.season='2026/27'"))
    fd_first, fd_rest, fd_suffix = (collections.Counter(),
                                    collections.Counter(), collections.Counter())
    for vid, pid, club, pos in allv:
        name, dob, nat = people.get(pid, ('?', '?', '?'))
        toks = norm_name(name).split()
        cn = norm_club(club_title.get(club, club))
        if toks:
            fd_first[(cn, toks[0])] += 1
            if len(toks) >= 2:
                fd_rest[(cn, ' '.join(toks[1:]), toks[0][0])] += 1
                for k in range(2, len(toks) + 1):
                    fd_suffix[(cn, tuple(toks[-k:]))] += 1
    counters = (fd_first, fd_rest, fd_suffix)

    # matcher verification on the r19 raw files only
    efoot_rows = load_efootball(ROOT / 'raw/efootball_r19.csv')
    pesdb_rows = load_pesdb(ROOT / 'raw/pesdb_r19.csv')
    efoot_idx = build_short_index(efoot_rows)
    pesdb_idx = build_short_index(pesdb_rows)

    matched, changed, skipped = [], 0, []
    for vid, name, club, src, base, fc_id, fc_club, key, auto in MATCHES:
        v = vers.get(vid)
        if v is None:
            skipped.append((vid, 'not in 2026/27 versions'))
            continue
        if v[5] != 'FD-v0.2' or vid in cal:
            skipped.append((vid, 'already calibrated / method=%s' % v[5]))
            continue
        pname, dob, nat = people.get(v[1], ('?', '?', '?'))
        assert pname == name, (vid, pname, name)
        assert norm_club(club_title.get(v[2], v[2])) == norm_club(club), (vid, club)
        names = {norm_name(pname)} - {''}
        for _n in list(names):
            names |= NAME_ALIASES.get(_n, set())
        fd = {'names': names, 'club': norm_club(club), 'pos': v[3],
              'nat': normalize_code(nat) if nat else None}
        matcher = match_efootball if src == 'eFootball' else match_pesdb
        idx = efoot_idx if src == 'eFootball' else pesdb_idx
        m, mkey = matcher(fd, idx, counters)
        if auto:
            assert m is not None, (vid, name, 'matcher did not resolve')
            assert m['ovr'] == base, (vid, name, m['ovr'], base)
            print(f'  AUTO-OK {name} ({club}): {mkey} base {base}')
        else:
            assert m is None, (vid, name, 'matcher unexpectedly resolved', m)
            print(f'  MANUAL-OK {name} ({club}): matcher correctly refuses, '
                  f'adjudication applies base {base}')
        conv = convert(base)
        assert conv == EXPECTED[vid], (vid, conv, EXPECTED[vid])
        new_ovr, _vals = ratings.estimate_target(v[3], conv)
        matched.append([vid, club, v[3], v[4], base, conv, convert_old(base),
                        new_ovr, src, key])
        if new_ovr != v[4]:
            changed += 1
    print(f'DRYRUN matched={len(matched)} changed={changed} '
          f'unchanged={len(matched) - changed} skipped={len(skipped)}')
    for s in skipped:
        print(f'  SKIP {s[0]}: {s[1]}')
    by_club = collections.Counter(x[1] for x in matched)
    by_src = collections.Counter(x[8] for x in matched)
    print('by_club:', dict(by_club.most_common()))
    print('by_source:', dict(by_src))
    for x in matched:
        print(f"  MATCH {x[0]} ({x[1]}, {x[2]}): FD {x[3]} -> {x[8]} "
              f"base {x[4]} -> refit {x[5]} (old {x[6]}) -> FD {x[7]} [{x[9]}]")
    if not apply:
        print('DRY RUN ONLY — no DB write. Re-run with --apply to apply.')
        return
    for x in matched:
        vid, _club, pos, old, _base, conv, _oldf, new_ovr, src, key = x
        _v, _n, _c, _s, _b, fc_id, fc_club, _k, _a = next(
            m for m in MATCHES if m[0] == vid)
        ch = 1 if new_ovr != old else 0
        fd_ovr = old
        if ch:
            fd_ovr, values = ratings.estimate_target(pos, new_ovr)
            db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',
                       (fd_ovr, src + '-calibrated', vid))
            for at, val in zip(ratings.ATTR, values):
                db.execute('UPDATE attributes SET value=? WHERE version_id=? '
                           'AND attribute=?', (val, vid, at))
        db.execute('INSERT OR REPLACE INTO version_calibration VALUES '
                   '(?,?,?,?,?,?,?,?,?,?)',
                   (vid, src, fc_id, conv, fd_ovr, old,
                    None, fc_club, key, ch))
    db.commit()
    out = {'matched': len(matched), 'changed': changed,
           'unchanged': len(matched) - changed,
           'by_club': dict(by_club), 'by_source': dict(by_src),
           'formula': 'FD = round(-20.94 + 1.291 * eFoot_base), clamp [48,94] '
                      '(trimmed refit r19; old: -21.78 + 1.329)',
           'skipped': skipped, 'matches': matched}
    (ROOT / 'efootball_r19_report.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('APPLIED. Report: efootball_r19_report.json')


if __name__ == '__main__':
    main()
