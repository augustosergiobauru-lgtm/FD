"""Corte das 457 versões sem evidência (2026/27) — opção 4, aprovado pelo
usuário em 2026-12-09.

Alvos: TODAS as versões 2026/27 que NÃO têm linha em version_calibration
(sem evidência em FC26, FC27, FC25, eFootball, pesdb, PES 2021, PesRetro,
Top5 ou FC24). Total recalculado no banco antes do corte: 457, conferido
contra os relatórios das rodadas 18-20 (461 após a r19, menos 4 aplicados
na r20). O script aborta se houver qualquer divergência.

Distribuição esperada por OVR: 73:329, 66:66, 64:31, 75:31.
Maiores blocos: Santos FC 11, Mirassol 8, Sanfrecce 6, Vissel 6,
Grêmio 6, Seattle 5, e 4 cada: Yokohama, QPR, Newcastle Jets, Kawasaki,
Bayern, Cruz Azul, Coritiba, Atlanta, Aston Villa, Al Shabab.
277 clubes tocados no total; nenhum time inteiro é removido: as versões
calibradas dos mesmos clubes FICAM (13.111).

Escopo — SOMENTE 2026/27:
- fd_ratings.sqlite: apaga as 457 versões e seus dependentes
  (attributes, version_playstyles, facecard_queue; version_calibration
  é zero para elas, verificado; career_playstyle_progress é zero).
  club_ratings dos clubes tocados é recalculado a partir das versões que
  ficam (mesma regra de ratings.py: top 11, só insere se houver 11).
- fd_history.sqlite: apaga as linhas de squads dessas 457 pessoas
  nesses clubes em 2026/27. NÃO apaga club_seasons (os clubes ficam,
  com os demais jogadores), clubs, people, competitions nem outras
  temporadas.
- fd_performance.sqlite: apaga evidence dessas versões (por version_id).
- fd.sqlite (base Reep/OpenFootball) não é tocado.

Reprodutibilidade: excluded_versions.json é ESTENDIDO (não recriado):
as 221 triplas do corte anterior ficam e as 457 novas são acrescentadas
(678 no total). enrich.py pula essas linhas de squad num rebuild e
ratings.py pula essas versões — sem squads, não há versão; com o guarda
duplo, nem se o squad voltar.

Uso: python cut_versions_457.py [--dry-run]
Saída: cut_versions_457_report.json com contagens.
"""
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"
EXPECTED_TOTAL = 457
EXPECTED_OVR = {73: 329, 66: 66, 64: 31, 75: 31}
# maiores blocos conferidos contra CALIBRATION.md (rodada 20)
EXPECTED_TOP = {
    "Santos FC": 11, "Mirassol Futebol Clube": 8,
    "Sanfrecce Hiroshima": 6, "Vissel Kobe": 6, "Grêmio FBPA": 6,
    "Seattle Sounders FC": 5,
    "Yokohama F. Marinos": 4, "Queens Park Rangers F.C.": 4,
    "Newcastle Jets FC": 4, "Kawasaki Frontale": 4,
    "FC Bayern Munich": 4, "Cruz Azul": 4,
    "Coritiba Foot Ball Club": 4, "Atlanta United FC": 4,
    "Aston Villa F.C.": 4, "Al Shabab Club": 4,
}


def ph(n):
    return ",".join("?" * n)


def stars(ovr):
    return max(1, min(5, 1 + sum(ovr >= x for x in (60, 68, 76, 84))))


def cut(dry_run=False):
    report = {"season": SEASON, "scope": "only 457 no-evidence versions in 2026/27",
              "dry_run": dry_run}
    h = sqlite3.connect(ROOT / "fd_history.sqlite")
    r = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    p = sqlite3.connect(ROOT / "fd_performance.sqlite")
    r.execute("ATTACH DATABASE ? AS base", ((ROOT / "fd.sqlite").resolve().as_uri() + "?mode=ro",))
    for db in (h, r, p):
        db.execute("PRAGMA foreign_keys=ON")

    def count(db, sql, args=()):
        return db.execute(sql, args).fetchone()[0]

    # --- alvos: todas as versões 2026/27 sem linha em version_calibration ---
    r.execute("CREATE TEMP TABLE cut_vids AS SELECT id, person_id, club_id, position, overall "
              "FROM versions WHERE season=? AND NOT EXISTS "
              "(SELECT 1 FROM version_calibration vc WHERE vc.version_id=versions.id)",
              [SEASON])
    total = count(r, "SELECT count(*) FROM cut_vids")
    assert total == EXPECTED_TOTAL, f"total alvo {total} != {EXPECTED_TOTAL}"
    ovr_dist = dict(r.execute("SELECT overall, count(*) FROM cut_vids GROUP BY overall").fetchall())
    assert ovr_dist == EXPECTED_OVR, f"distribuição OVR {ovr_dist} != {EXPECTED_OVR}"
    # clubes por título + conferência dos maiores blocos
    club_titles = {cid: t for cid, t in h.execute("SELECT id, title FROM clubs")}
    per_club_counts = Counter()
    for (cid,) in r.execute("SELECT club_id FROM cut_vids"):
        per_club_counts[cid] += 1
    for title, expected in EXPECTED_TOP.items():
        cid = h.execute("SELECT id FROM clubs WHERE title=?", (title,)).fetchone()[0]
        assert per_club_counts[cid] == expected, f"{title}: {per_club_counts[cid]} != {expected}"
    assert len(per_club_counts) == 277, f"clubes tocados {len(per_club_counts)} != 277"

    per_club = {}
    for cid in sorted(per_club_counts, key=lambda c: (-per_club_counts[c], club_titles.get(c, c))):
        rows = r.execute("SELECT person_id, position, overall FROM cut_vids WHERE club_id=?",
                         (cid,)).fetchall()
        names = []
        for pid, pos, ovr in rows:
            nm = r.execute("SELECT name FROM base.people WHERE id=?", (pid,)).fetchone()
            if not nm:
                nm = h.execute("SELECT name FROM people WHERE id=?", (pid,)).fetchone()
            assert nm, f"sem nome em nenhuma base: {pid}"
            names.append((nm[0], pos, ovr))
        per_club[club_titles.get(cid, cid)] = {
            "club_id": cid, "removed": len(rows),
            "calibrated_kept": count(r, "SELECT count(*) FROM versions v WHERE v.season=? AND v.club_id=? AND EXISTS (SELECT 1 FROM version_calibration vc WHERE vc.version_id=v.id)", [SEASON, cid]),
            "players": sorted(names)}
    report["per_club"] = per_club
    cut_ids = [x[0] for x in r.execute("SELECT id FROM cut_vids").fetchall()]

    before = {
        "versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=?", [SEASON]),
        "distinct_players_2026_27": count(r, "SELECT count(DISTINCT person_id) FROM versions WHERE season=?", [SEASON]),
        "calibration_rows_2026_27": count(r, "SELECT count(*) FROM version_calibration vc JOIN versions v ON v.id=vc.version_id WHERE v.season=?", [SEASON]),
        "calibrated_versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=? AND method!='FD-v0.2'", [SEASON]),
        "fd_v02_versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'", [SEASON]),
        "no_evidence_2026_27": count(r, "SELECT count(*) FROM versions v WHERE v.season=? AND NOT EXISTS (SELECT 1 FROM version_calibration vc WHERE vc.version_id=v.id)", [SEASON]),
        "approved_playstyles_2026_27": count(r, "SELECT count(*) FROM version_playstyles s JOIN versions v ON v.id=s.version_id WHERE v.season=? AND s.approved=1", [SEASON]),
        "squads_2026_27": count(h, "SELECT count(*) FROM squads WHERE season=?", [SEASON]),
        "club_seasons_2026_27": count(h, "SELECT count(*) FROM club_seasons WHERE season=?", [SEASON]),
        "evidence_2026_27": count(p, "SELECT count(*) FROM evidence WHERE season=?", [SEASON]),
    }
    report["before"] = before
    removed = {
        "versions_2026_27": total,
        "clubs_touched": len(per_club_counts),
        "calibrated_versions_removed": 0,  # por construção: nenhuma tem calibração
        "attributes": count(r, "SELECT count(*) FROM attributes a JOIN cut_vids c ON c.id=a.version_id"),
        "version_playstyles": count(r, "SELECT count(*) FROM version_playstyles s JOIN cut_vids c ON c.id=s.version_id"),
        "approved_playstyles": count(r, "SELECT count(*) FROM version_playstyles s JOIN cut_vids c ON c.id=s.version_id WHERE s.approved=1"),
        "version_calibration": count(r, "SELECT count(*) FROM version_calibration vc JOIN cut_vids c ON c.id=vc.version_id"),
        "facecard_queue": count(r, "SELECT count(*) FROM facecard_queue f JOIN cut_vids c ON c.id=f.version_id"),
        "career_playstyle_progress": count(r, "SELECT count(*) FROM career_playstyle_progress x JOIN cut_vids c ON c.id=x.version_id"),
        "evidence_2026_27": count(p, f"SELECT count(*) FROM evidence WHERE version_id IN ({ph(total)})", cut_ids),
        "club_ratings_recomputed": 0,
        "distinct_players_only_in_cut": 0,
        "distinct_players_also_in_kept": 0,
        "squads_2026_27": 0,
    }
    h.execute("CREATE TEMP TABLE cut_pc(person_id TEXT, club_id TEXT)")
    h.executemany("INSERT INTO cut_pc VALUES (?,?)",
                  r.execute("SELECT person_id, club_id FROM cut_vids").fetchall())
    removed["squads_2026_27"] = count(h, "SELECT count(*) FROM squads s WHERE s.season=? AND EXISTS (SELECT 1 FROM cut_pc c WHERE c.person_id=s.person_id AND c.club_id=s.club_id)", [SEASON])
    cut_persons = {x[0] for x in h.execute("SELECT DISTINCT person_id FROM cut_pc")}
    kept_persons = {x[0] for x in r.execute("SELECT DISTINCT person_id FROM versions WHERE season=? AND id NOT IN (SELECT id FROM cut_vids)", [SEASON])}
    removed["distinct_players_only_in_cut"] = len(cut_persons - kept_persons)
    removed["distinct_players_also_in_kept"] = len(cut_persons & kept_persons)
    assert removed["version_calibration"] == 0, "alvo com calibração! abortar"
    assert removed["attributes"] == total * 8, f"atributos {removed['attributes']} != {total*8}"
    assert removed["facecard_queue"] == total
    assert removed["squads_2026_27"] == total, f"squads {removed['squads_2026_27']} != {total}"
    report["removed"] = removed

    # --- excluded_versions.json: ESTENDER (221 existentes + 457 novas) ---
    excl_path = ROOT / "excluded_versions.json"
    existing = json.loads(excl_path.read_text(encoding="utf-8"))
    assert len(existing["versions"]) == 221, f"excluded_versions.json tem {len(existing['versions'])} != 221"
    existing_keys = {(v["person_id"], v["club_id"], v["season"]) for v in existing["versions"]}
    rows = r.execute("SELECT c.person_id, c.club_id, c.position, c.overall FROM cut_vids c ORDER BY c.club_id, c.person_id").fetchall()
    name_of = {}
    for pid, cid, pos, ovr in rows:
        nm = r.execute("SELECT name FROM base.people WHERE id=?", (pid,)).fetchone()
        if not nm:
            nm = h.execute("SELECT name FROM people WHERE id=?", (pid,)).fetchone()
        name_of[pid] = nm[0]
    new_versions = [{"person_id": pid, "club_id": cid, "club": club_titles.get(cid, cid),
                     "name": name_of[pid], "position": pos, "overall": ovr, "season": SEASON}
                    for pid, cid, pos, ovr in rows]
    assert len(new_versions) == 457
    assert not ({(v["person_id"], v["club_id"], v["season"]) for v in new_versions} & existing_keys), \
        "sobreposição com o corte das 221!"
    assert len({(v["person_id"], v["club_id"]) for v in new_versions}) == 457
    if not dry_run:
        existing["reason"] = ("678 versões 2026/27 sem evidência em nenhuma base acessível, aprovadas "
                              "para remoção pelo usuário em 2026-12-09: 221 no corte das 221 e 457 no "
                              "corte final (opção 4). Só essas triplas (pessoa, clube, temporada); as "
                              "versões calibradas dos mesmos clubes ficam.")
        existing["scope"] = ("Somente a temporada 2026/27. Só saem essas versões e suas linhas de squad; "
                             "clubes e pessoas continuam no cadastro e nas outras temporadas.")
        existing["versions"] = existing["versions"] + new_versions
        excl_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")

    if not dry_run:
        # --- ratings (dependentes primeiro) ---
        r.execute("DELETE FROM version_playstyles WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM attributes WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM version_calibration WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM facecard_queue WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM career_playstyle_progress WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM versions WHERE id IN (SELECT id FROM cut_vids)")
        # club_ratings: recalcular para os clubes tocados a partir do que ficou
        clubs = sorted(per_club_counts)
        old_ratings = {cid: r.execute("SELECT overall, stars FROM club_ratings WHERE club_id=? AND season=?", (cid, SEASON)).fetchone() for cid in clubs}
        r.execute(f"DELETE FROM club_ratings WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs])
        recomputed = 0
        for cid in clubs:
            vals = [x[0] for x in r.execute("SELECT overall FROM versions WHERE club_id=? AND season=? ORDER BY overall DESC LIMIT 11", (cid, SEASON))]
            if len(vals) == 11:
                o = round(sum(vals) / 11)
                r.execute("INSERT INTO club_ratings VALUES (?,?,?,?,?)", (cid, SEASON, o, stars(o), len(vals)))
                recomputed += 1
        removed["club_ratings_recomputed"] = recomputed
        removed["club_ratings_had_before"] = {club_titles.get(cid, cid): old_ratings[cid] for cid in clubs if old_ratings[cid]}
        removed["club_ratings_now_missing"] = [club_titles.get(cid, cid) for cid in clubs
                                                if old_ratings[cid] and not r.execute("SELECT 1 FROM club_ratings WHERE club_id=? AND season=?", (cid, SEASON)).fetchone()]
        r.commit()
        # --- history: só as linhas de squad dessas pessoas nesses clubes ---
        h.execute("DELETE FROM squads WHERE season=? AND EXISTS (SELECT 1 FROM cut_pc c WHERE c.person_id=squads.person_id AND c.club_id=squads.club_id)", [SEASON])
        h.commit()
        # --- performance ---
        p.execute(f"DELETE FROM evidence WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        p.commit()

    after = {
        "versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=?", [SEASON]),
        "distinct_players_2026_27": count(r, "SELECT count(DISTINCT person_id) FROM versions WHERE season=?", [SEASON]),
        "calibrated_versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=? AND method!='FD-v0.2'", [SEASON]),
        "fd_v02_versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'", [SEASON]),
        "approved_playstyles_2026_27": count(r, "SELECT count(*) FROM version_playstyles s JOIN versions v ON v.id=s.version_id WHERE v.season=? AND s.approved=1", [SEASON]),
        "squads_2026_27": count(h, "SELECT count(*) FROM squads WHERE season=?", [SEASON]),
        "club_seasons_2026_27": count(h, "SELECT count(*) FROM club_seasons WHERE season=?", [SEASON]),
        "evidence_2026_27": count(p, "SELECT count(*) FROM evidence WHERE season=?", [SEASON]),
        "versions_other_seasons": count(r, "SELECT count(*) FROM versions WHERE season!=?", [SEASON]),
        "squads_other_seasons": count(h, "SELECT count(*) FROM squads WHERE season!=?", [SEASON]),
        "integrity": {a: db.execute("PRAGMA quick_check").fetchone()[0]
                      for a, db in (("history", h), ("ratings", r), ("performance", p))},
        "foreign_key_errors": {a: len(db.execute("PRAGMA foreign_key_check").fetchall())
                               for a, db in (("history", h), ("ratings", r), ("performance", p))},
    }
    report["after"] = after
    if after["versions_2026_27"]:
        report["after"]["calibrated_percent_calibration_rows"] = round(
            100 * count(r, "SELECT count(*) FROM version_calibration vc JOIN versions v ON v.id=vc.version_id WHERE v.season=?", [SEASON]) / after["versions_2026_27"], 2)
        report["after"]["calibrated_percent_method"] = round(
            100 * after["calibrated_versions_2026_27"] / after["versions_2026_27"], 2)
    report["after"]["no_evidence_2026_27"] = count(
        r, "SELECT count(*) FROM versions v WHERE v.season=? AND NOT EXISTS (SELECT 1 FROM version_calibration vc WHERE vc.version_id=v.id)", [SEASON])
    report["after"]["calibration_rows_2026_27"] = count(
        r, "SELECT count(*) FROM version_calibration vc JOIN versions v ON v.id=vc.version_id WHERE v.season=?", [SEASON])

    for db in (h, r, p):
        db.close()
    (ROOT / "cut_versions_457_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("before", "removed", "after")}, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    cut(dry_run="--dry-run" in sys.argv)
