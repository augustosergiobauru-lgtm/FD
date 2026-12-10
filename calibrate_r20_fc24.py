"""Round 20 — FC24 calibration of the remaining 461 (2026-12-09).

Dataset: EA Sports FC 24 Complete Player Dataset (Kaggle, via the public
Hugging Face mirror Belkin7/fifa24-player-values, file male_players.csv):
180,021 rows, 109 columns, 10 editions FIFA 15 (v15) to FC 24 (v24),
update 2.0. Downloaded WITHOUT login/credential from
https://huggingface.co/datasets/Belkin7/fifa24-player-values/resolve/main/male_players.csv
sha256 fd788f7809a62e9715f0cfa4e45c92a97dd716bd6d64dc48a71a0e86369a0a7e
(raw/fc24_male_players.csv). Kaggle itself was NOT used (login required).

SCALE VALIDATION (FC24 v24 vs FC26, same SoFIFA player_id, n=10,560):
FC26-FC24 mean +1.34, median +1, MAE 2.76; by FC24 OVR band:
48-59 +4.22, 60-64 +2.45, 65-69 +1.14, 70-74 +0.01, 75-79 -0.35,
80-89 -1.01. Same EA scale, so OVR is used DIRECTLY, clamp [48,94],
as in rounds 7/18 (FC27 direct, mean +0.88). No shift: the drift is
age/time drift (young low-rated players rise), not a scale difference,
and a band shift fitted on FC26 survivors would overrate the
non-survivors this round is matching.

MATCH RULE (strict, per task): name + club + broad position, with
nationality and/or DOB as tiebreakers; latest edition row where the
player is at the FD club; globally unique per version. Pass 1 = exact
normalized name; pass 2 = ordered-subsequence name (>=2 tokens, or
single token + exact DOB), same club/position/nat/DOB rules.
A CJK-name trap was found and fixed in exploration: CJK/Korean/
Japanese long_names normalise to '' and '' is a subsequence of
everything — those rows can never be a name match.

RESULT: 461 pending -> 4 applied, 457 remain.
Applied (all OVR changed, all FD 73 -> FC24 OVR):
- Aleksandar Paloevic (FC Seoul FW): v24 OVR 71, DOB+nat exact.
  Trajectory v19-v24: 70,69,70,70,67,71 — stable, latest edition.
- Habib Al-Wotayan (Al Fateh SC GK): v21 OVR 59 at Al Fateh, DOB+nat
  exact. Trajectory 48,56,56,56,59,61,60,60; later editions at Al
  Hilal 60-61 corroborate the level.
- Darwin Lopez (Jaguares de Cordoba FW): v20 OVR 65 at Jaguares,
  DOB+nat exact. Trajectory v16-v20: 63,63,66,65,65 — flat 5 editions.
- Mauricio Duarte (Cucuta Deportivo DF): v20 OVR 68 at Cucuta,
  DOB+nat exact; v21 at Defensa y Justicia 69 corroborates.
HELD BACK (identity match is safe, OVR NOT applied — anachronism
without corroboration, single-edition youth snapshot, see
CALIBRATION.md round 20):
- Efe Arda Koyuncu (Istanbul Basaksehir DF): only v23, age 16, OVR 56.
- Jack Panayotou (New England Revolution MF): only v24, age 19, OVR 53.
Both stay pending; a future round with a newer source can decide.

Why so few: 416 of the 461 names do not exist in FC24 at all — mostly
players born 2004-2009 who debuted after FC24 (Sep 2023), plus
Brasileirao/J-League youth (no J-League in v24; J-League only in
v17-v22, Brasileirao in all editions but the pending Santos/Gremio
players are post-2023 youth absent from the FC24 squads). 40 more exist
under the same name but at a different club (transfers) and are
correctly excluded by the club rule; 2 are position conflicts.

Only versions with NO version_calibration row and method FD-v0.2 are
touched; nothing is overwritten, nothing is deleted, main untouched.

Usage: python3 calibrate_r20_fc24.py [--apply]
Without --apply: dry-run only, no DB write.
"""
import collections, csv, json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from calibrate_ratings import norm_name, norm_club, NAME_ALIASES  # noqa: E402
from nation_codes import normalize_code  # noqa: E402
import ratings  # noqa: E402


def clamp(o):
    return max(48, min(94, o))


# version_id, FD name, FD club title, FC24 player_id, edition, FC24 OVR,
# FC24 club (raw), match_key, auto?
MATCHES = [
    ('913f212abe2bd78e63a8fe14', 'Aleksandar Paločević', 'FC Seoul',
     '244582', '24', 71, 'Seoul',
     'name+club+position (FC24 v24, DOB+nat exact; trajectory v19-v24 70,69,70,70,67,71)', True),
    ('6e90f018338e69988ccf1e03', 'Habib Al-Wotayan', 'Al Fateh SC',
     '230765', '21', 59, 'Al Fateh',
     'name-subseq+club+position (FC24 v21 at club, DOB+nat exact; later Al Hilal 60-61 corroborate)', True),
    ('7a8eb392e05b13e56487c2b0', 'Darwin López', 'Jaguares de Córdoba',
     '214445', '20', 65, 'Jaguares de Córdoba Fútbol Club',
     'name-subseq+club+position (FC24 v20 at club, DOB+nat exact; trajectory v16-v20 63,63,66,65,65)', True),
    ('c2cfccfbf85ef93fcc7404fa', 'Mauricio Duarte', 'Cúcuta Deportivo',
     '214563', '20', 68, 'Cúcuta Deportivo',
     'name-subseq+club+position (FC24 v20 at club, DOB+nat exact; v21 Defensa y Justicia 69 corroborates)', True),
]

EXPECTED = {  # version_id -> FC24 OVR (guard against typos)
    '913f212abe2bd78e63a8fe14': 71,
    '6e90f018338e69988ccf1e03': 59,
    '7a8eb392e05b13e56487c2b0': 65,
    'c2cfccfbf85ef93fcc7404fa': 68,
}

# Identity-safe but OVR held back (single-edition youth snapshot, no corroboration).
HELD_BACK = [
    ('38896626b0938c7fb5d60e55', 'Efe Arda Koyuncu', 'İstanbul Başakşehir F.K.',
     '268906', '23', 56, 'only v23, age 16, OVR 56; no later edition, absent from FC26/FC27'),
    ('9c71396edc2b18e7ffc8343d', 'Jack Panayotou', 'New England Revolution',
     '273555', '24', 53, 'only v24, age 19, OVR 53; absent from FC26/FC27'),
]


def load_fc24_rows():
    """player_id -> {edition: row} for the matched ids only, read from raw file."""
    wanted = {m[3] for m in MATCHES} | {h[3] for h in HELD_BACK}
    out = collections.defaultdict(dict)
    with open(ROOT / 'raw/fc24_male_players.csv', newline='', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            if r['player_id'] in wanted:
                out[r['player_id']][r['fifa_version']] = r
    return out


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

    fc24 = load_fc24_rows()
    matched, changed, skipped = [], 0, []
    for vid, name, club, fpid, edition, ovr, fc_club, key, auto in MATCHES:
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
        # verify the FC24 row itself in the raw file
        row = fc24.get(fpid, {}).get(edition + '.0')
        assert row is not None, (vid, 'FC24 row missing')
        assert int(row['overall']) == ovr, (vid, row['overall'], ovr)
        assert norm_club(row['club_name']) == norm_club(fc_club), (vid, row['club_name'])
        if dob:
            assert row['dob'] == dob, (vid, row['dob'], dob)
        if nat:
            assert normalize_code(row['nationality_name']) == normalize_code(nat), \
                (vid, row['nationality_name'], nat)
        conv = clamp(ovr)
        assert conv == EXPECTED[vid], (vid, conv, EXPECTED[vid])
        new_ovr, _vals = ratings.estimate_target(v[3], conv)
        matched.append([vid, club, v[3], v[4], fpid, edition, ovr, conv,
                        new_ovr, 'FC24', key])
        if new_ovr != v[4]:
            changed += 1
    # held-back identities must still be pending and uncalibrated
    for vid, name, club, fpid, edition, ovr, why in HELD_BACK:
        v = vers.get(vid)
        assert v is not None and v[5] == 'FD-v0.2' and vid not in cal, (vid, 'held-back not pending')
        row = fc24.get(fpid, {}).get(edition + '.0')
        assert row is not None and int(row['overall']) == ovr, (vid, 'held-back row mismatch')
        print(f'  HELD-BACK {name} ({club}): FC24 v{edition} OVR {ovr} — {why}')
    print(f'DRYRUN matched={len(matched)} changed={changed} '
          f'unchanged={len(matched) - changed} skipped={len(skipped)}')
    for s in skipped:
        print(f'  SKIP {s[0]}: {s[1]}')
    by_club = collections.Counter(x[1] for x in matched)
    print('by_club:', dict(by_club.most_common()))
    for x in matched:
        print(f"  MATCH {x[0]} ({x[1]}, {x[2]}): FD {x[3]} -> FC24 id {x[4]} "
              f"v{x[5]} OVR {x[6]} -> FD {x[8]} [{x[10]}]")
    if not apply:
        print('DRY RUN ONLY — no DB write. Re-run with --apply to apply.')
        return
    for x in matched:
        vid, _club, pos, old, fpid, edition, _ovr, conv, new_ovr, src, key = x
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
                   (vid, src, fpid, conv, fd_ovr, old,
                    None, norm_club(_club), key, ch))
    db.commit()
    out = {'matched': len(matched), 'changed': changed,
           'unchanged': len(matched) - changed,
           'by_club': dict(by_club), 'by_source': {'FC24': len(matched)},
           'formula': 'FD OVR = FC24 overall directly, clamp [48,94] '
                      '(same EA scale; validated vs FC26 n=10560: mean +1.34, '
                      'median +1, MAE 2.76; no shift)',
           'skipped': skipped,
           'held_back': [[h[0], h[1], h[2], h[3], h[4], h[5], h[6]] for h in HELD_BACK],
           'matches': matched}
    (ROOT / 'fc24_r20_report.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('APPLIED. Report: fc24_r20_report.json')


if __name__ == '__main__':
    main()
