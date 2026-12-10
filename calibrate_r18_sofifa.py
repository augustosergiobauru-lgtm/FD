"""Round 18 — Sofifa / FUTBIN / FUT.GG web verification + relaxed re-match (2026-12-09).

Calibrates the 604 versions of season 2026/27 with no row in
version_calibration, player by player.

Two evidence sets (web wins on overlap by version_id):

1. Web-confirmed rows: raw/sofifa_r18.csv (79 rows). Each row was checked
   on a public Sofifa FC27/FC26 page (official DB only — "Customized"
   user-edited copies were rejected) or on an official-DB mirror
   (CMTracker / FIFACM / fafifa / FCRadar, all mirroring the FC27 DB).
   FC27 scale = FC26 scale (validated round 7: FC27-FC26 mean +0.88,
   median 0, MAE 1.83 over 4,206 overlaps) — OVR used directly, no
   shift, clamp [48, 94]. One row is FC26 (Guido Della Rovere, no FC27
   card found). Source labels kept in the match_key + URL.

2. Relaxed re-match: /tmp/relaxed_r18b_matches.csv (60 rows) — club
   ignored, name + DOB + nationality, tier 1 (exact name) / tier 2
   (ordered subsequence, >=2 tokens on both sides), globally unique
   per source id. Verified one by one on the web / in the source
   files before applying (see CALIBRATION.md round 18). Three rows
   were REJECTED and are excluded here:
   - b9fe4f11a50ba99320cf4e3c Alejandro Cardenas -> Alex Lozano
     (R. Sporting / Getafe B; FD club Club America is a different
     person or an FD club error; never played for America).
   - f7ae0f4fc7ca7837d3ed62b1 Oumar Konate -> Cheick Oumar Konate
     (FC25 id 274463: RB, Mali, b. ~2004, Laval; FD is the Monaco FW
     b. 2007-05-05, Ivory Coast — different person).
   - 1a68f6e7f7f146c9800fd008 Antonio David Moreno Moreno -> the
     Romanian namesake at Cesena (FC27full id 72848, LB, b. 2004);
     the real Antonio David has a WEB row instead (FC27 60, Albacete).
   Plus the Adewumi exception: Oluwaseun Adewumi (Q112112780) has TWO
   FD versions (Burnley FW, Hertha BSC MF) matching the same FC25 id
   74864 (OVR 57 -> FD 58) — same person, both versions are kept.

Conversions: FC26/FC27 direct (clamp [48,94]); FC25 via
calibrate_ratings.fc25_to_fd (+1, clamp). OVR update uses
ratings.estimate_target(pos, converted), same as rounds 17/17b.
Only versions with NO version_calibration row and method FD-v0.2 are
touched; nothing is overwritten, nothing is deleted, main untouched.

Usage: python3 calibrate_r18_sofifa.py [--apply]
Without --apply: dry-run only, no DB write.
"""
import collections, csv, json, re, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from calibrate_ratings import fc25_to_fd, norm_club  # noqa: E402
import ratings  # noqa: E402

EXCLUDE_RELAXED = {
    'b9fe4f11a50ba99320cf4e3c',  # Lozano: wrong person
    'f7ae0f4fc7ca7837d3ed62b1',  # Konate: wrong person (Cheick Oumar)
    '1a68f6e7f7f146c9800fd008',  # Antonio David: Romanian namesake; web row wins
}

ADEWUMI = [
    ('c7845d7972ce05a973332d80', 'Burnley F.C.'),
    ('59ca7875db68be9e6aaa8379', 'Hertha BSC'),
]


def clamp(o):
    return max(48, min(94, o))


def _src_names():
    """id -> display name for each local source file (for fc_name)."""
    names = {}
    with open(ROOT / 'raw/fc26_players.csv', encoding='utf-8') as f:
        for r in csv.reader(f):
            if len(r) >= 5 and r[0].isdigit():
                names[('FC26', r[0])] = (r[3] + ' ' + r[4]).strip()
    with open(ROOT / 'raw/fc27_full_players.csv', encoding='utf-8') as f:
        for r in csv.reader(f):
            if len(r) >= 5 and r[0].isdigit():
                names[('FC27', r[0])] = (r[2] + ' ' + r[3]).strip()
    with open(ROOT / 'raw/fc25_sofifa.csv', encoding='utf-8') as f:
        for r in csv.reader(f):
            if len(r) >= 9 and r[8].isdigit():
                names[('FC25', r[8])] = r[0].strip()
    return names


def load_web(path):
    out = []
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            src = r['source']
            ed = 'FC27' if src.startswith('FC27') else 'FC26'
            ovr = int(r['src_ovr'])
            m = re.search(r'/player/(\d+)/', r['url'] or '')
            out.append({
                'version_id': r['version_id'], 'edition': ed,
                'fc_id': m.group(1) if m else None,
                'fc_overall': clamp(ovr), 'fc_name': r['src_name'],
                'fc_club': norm_club(r['src_club']),
                'match_key': 'web %s %s (base %d -> %d)' % (
                    src, r['url'], ovr, clamp(ovr)),
                'kind': 'web', 'src_ovr': ovr,
            })
    return out


def load_relaxed(path, names):
    out = []
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            vid = r['version_id']
            if vid in EXCLUDE_RELAXED:
                continue
            src = r['source']
            ovr = int(r['src_ovr'])
            if src == 'FC25':
                ed, conv = 'FC25', fc25_to_fd(ovr)
                fc_id = 'sofifa-' + r['src_id']
                fc_club = r['src_club']  # league code, as in prior FC25 rows
            elif src == 'FC27full':
                ed, conv = 'FC27', clamp(ovr)
                fc_id = r['src_id']
                fc_club = norm_club(r['src_club'])
            else:
                ed, conv = 'FC26', clamp(ovr)
                fc_id = r['src_id']
                fc_club = norm_club(r['src_club'])
            out.append({
                'version_id': vid, 'edition': ed, 'fc_id': fc_id,
                'fc_overall': conv,
                'fc_name': names.get((ed, r['src_id'])),
                'fc_club': fc_club,
                'match_key': 'relaxed tier %s %s id %s (base %d -> %d)' % (
                    r['tier'], src, r['src_id'], ovr, conv),
                'kind': 'relaxed', 'src_ovr': ovr,
            })
    for vid, _club in ADEWUMI:
        out.append({
            'version_id': vid, 'edition': 'FC25', 'fc_id': 'sofifa-74864',
            'fc_overall': 58, 'fc_name': 'Oluwaseun Adewumi',
            'fc_club': 'SCO-L1',
            'match_key': 'relaxed tier 1 FC25 id 74864, two FD versions '
                         'same person (base 57 -> 58)',
            'kind': 'relaxed', 'src_ovr': 57,
        })
    return out


def main():
    apply = '--apply' in sys.argv
    db = sqlite3.connect(ROOT / 'fd_ratings.sqlite')
    names = _src_names()
    web = load_web(ROOT / 'raw/sofifa_r18.csv')
    relaxed = load_relaxed('/tmp/relaxed_r18b_matches.csv', names)
    # web wins on overlap by version_id
    cands = {}
    for c in relaxed:
        cands[c['version_id']] = c
    overlap = []
    for c in web:
        if c['version_id'] in cands:
            overlap.append(c['version_id'])
        cands[c['version_id']] = c
    print(f'WEB rows={len(web)} RELAXED rows={len(relaxed)} '
          f'overlap(web wins)={len(overlap)} {sorted(overlap)}')
    print(f'TOTAL candidates={len(cands)}')

    vers = {r[0]: r for r in db.execute(
        "SELECT id, person_id, club_id, position, overall, method "
        "FROM versions WHERE season='2026/27'")}
    cal = {r[0] for r in db.execute('SELECT version_id FROM version_calibration')}
    import sqlite3 as _s
    hdb = _s.connect(ROOT / 'fd_history.sqlite')
    club_title = {r[0]: r[1] for r in hdb.execute('SELECT id, title FROM clubs')}
    hdb.close()

    matched, changed = [], 0
    skipped = []
    for vid, c in sorted(cands.items()):
        v = vers.get(vid)
        if v is None:
            skipped.append((vid, 'not in 2026/27 versions'))
            continue
        if v[5] != 'FD-v0.2' or vid in cal:
            skipped.append((vid, 'already calibrated / method=%s' % v[5]))
            continue
        new_ovr, _vals = ratings.estimate_target(v[3], c['fc_overall'])
        matched.append([vid, club_title.get(v[2], v[2]), v[3], v[4],
                        c['fc_overall'], new_ovr, c['edition'], c['kind'],
                        c['match_key']])
        if new_ovr != v[4]:
            changed += 1
    print(f'DRYRUN matched={len(matched)} changed={changed} '
          f'unchanged={len(matched) - changed} skipped={len(skipped)}')
    for s in skipped:
        print(f'  SKIP {s[0]}: {s[1]}')
    by_club = collections.Counter(x[1] for x in matched)
    by_ed = collections.Counter((x[6], x[7]) for x in matched)
    print('by_club:', dict(by_club.most_common()))
    print('by_edition/kind:', dict(by_ed.most_common()))
    for x in matched:
        print(f"  MATCH {x[0]} ({x[1]}, {x[2]}): FD {x[3]} -> {x[6]} "
              f"{x[4]} -> FD {x[5]} [{x[8]}]")
    if not apply:
        print('DRY RUN ONLY — no DB write. Re-run with --apply to apply.')
        return
    for x in matched:
        vid, _club, pos, old, _fc, new_ovr, ed, _kind, key = x
        c = cands[vid]
        ch = 1 if new_ovr != old else 0
        fd_ovr = old
        if ch:
            fd_ovr, values = ratings.estimate_target(pos, new_ovr)
            db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',
                       (fd_ovr, ed + '-calibrated', vid))
            for at, val in zip(ratings.ATTR, values):
                db.execute('UPDATE attributes SET value=? WHERE version_id=? '
                           'AND attribute=?', (val, vid, at))
        db.execute('INSERT OR REPLACE INTO version_calibration VALUES '
                   '(?,?,?,?,?,?,?,?,?,?)',
                   (vid, ed, c['fc_id'], c['fc_overall'], fd_ovr, old,
                    c['fc_name'], c['fc_club'], key, ch))
    db.commit()
    out = {'matched': len(matched), 'changed': changed,
           'unchanged': len(matched) - changed,
           'by_club': dict(by_club),
           'by_edition_kind': {'%s/%s' % k: v for k, v in by_ed.items()},
           'overlap_web_wins': sorted(overlap),
           'skipped': skipped, 'matches': matched}
    (ROOT / 'sofifa_r18_report.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('APPLIED. Report: sofifa_r18_report.json')


if __name__ == '__main__':
    main()
