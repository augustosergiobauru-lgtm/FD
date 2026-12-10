"""Corte das 221 versões sem evidência (2026/27) — aprovado pelo usuário em 2026-12-09.

Alvos: SÓ as versões 2026/27 dos 40 times listados abaixo que NÃO têm
linha em version_calibration (sem evidência em FC26, FC27, FC25,
eFootball, pesdb ou PES 2021). Total verificado: 221, conferido nome a
nome contra workspace/goals/jogo-fd-para-android/files/falta-calibrar-882.md
(o script aborta se houver qualquer divergência).

NÃO é corte de time inteiro: os 40 times têm 973 versões em 2026/27;
as 752 já calibradas FICAM. Só saem as 221 sem evidência.

Escopo — SOMENTE 2026/27:
- fd_ratings.sqlite: apaga as 221 versões e seus dependentes
  (attributes, version_playstyles, facecard_queue; version_calibration
  é zero para elas, verificado; career_playstyle_progress é zero).
  club_ratings dos 40 clubes é recalculado a partir das versões que
  ficam (mesma regra de ratings.py: top 11, só insere se houver 11).
- fd_history.sqlite: apaga as linhas de squads dessas 221 pessoas
  nesses clubes em 2026/27. NÃO apaga club_seasons (os clubes ficam,
  com os demais jogadores), clubs, people, competitions nem outras
  temporadas.
- fd_performance.sqlite: apaga evidence dessas versões (por version_id).
- fd.sqlite (base Reep/OpenFootball) não é tocado.

Reprodutibilidade: excluded_versions.json guarda as 221 triplas
(person_id, club_id, season) com nome/posição/OVR. enrich.py pula
essas linhas de squad num rebuild e ratings.py pula essas versões —
sem squads, não há versão; com o guarda duplo, nem se o squad voltar.

Uso: python cut_versions_221.py [--dry-run]
Saída: cut_versions_221_report.json com contagens.
"""
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"
# nome exato (hist.clubs.title) -> sem evidência esperado
EXPECTED = {
    "S.C.U. Torreense": 16, "Deportivo Pasto": 12,
    "Chongqing Tonglianglong F.C.": 11, "CE Sabadell FC": 10,
    "FC Machida Zelvia": 9, "V-Varen Nagasaki": 9,
    "Associação Chapecoense de Futebol": 8, "CFR Cluj": 8,
    "Auckland FC": 7, "Kashiwa Reysol": 7, "RAAL La Louvière": 7,
    "Wuhan Three Towns F.C.": 7, "ASC Oțelul Galați": 6,
    "Boyacá Chicó F.C.": 6, "Club Puebla": 6, "Llaneros F.C.": 6,
    "Qingdao West Coast F.C.": 6, "FC Voluntari": 5,
    "Shandong Taishan F.C.": 5, "Atlético San Luis": 4,
    "Avispa Fukuoka": 4, "Beijing Guoan F.C.": 4, "FC Südtirol": 4,
    "Liaoning Tieren F.C.": 4, "Qingdao Hainiu F.C.": 4,
    "SV Zulte Waregem": 4, "Abha Club": 3, "Al-Fayha Club": 3,
    "Al-Hazem FC": 3, "Chengdu Rongcheng F.C.": 3,
    "Dalian Yingbo F.C.": 3, "Djurgårdens IF Fotboll": 3,
    "FC Rapid București": 3, "Gimcheon Sangmu FC": 3, "Gwangju FC": 3,
    "Sepsi OSK Sfântu Gheorghe": 3, "Shanghai Shenhua F.C.": 3,
    "Shenzhen Peng City F.C.": 3, "Yunnan Yukun F.C.": 3,
    "Zhejiang Professional F.C.": 3,
}
MD_PATH = (ROOT / "../../files/falta-calibrar-882.md").resolve()


def ph(n):
    return ",".join("?" * n)


def load_md():
    sections, cur = {}, None
    for line in MD_PATH.read_text(encoding="utf-8").splitlines():
        m = re.match(r"### (.+) \(.+\) — (\d+)$", line)
        if m:
            cur, sections[cur] = m.group(1), []
        elif line.startswith("- ") and cur:
            mm = re.match(r"- (.+) — (GK|DF|MF|FW) — OVR (\d+)$", line)
            if mm:
                sections[cur].append((mm.group(1), mm.group(2), int(mm.group(3))))
    return sections


def stars(ovr):
    return max(1, min(5, 1 + sum(ovr >= x for x in (60, 68, 76, 84))))


def cut(dry_run=False):
    report = {"season": SEASON, "scope": "only 221 no-evidence versions in 40 clubs",
              "dry_run": dry_run}
    h = sqlite3.connect(ROOT / "fd_history.sqlite")
    r = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    p = sqlite3.connect(ROOT / "fd_performance.sqlite")
    r.execute("ATTACH DATABASE ? AS base", ((ROOT / "fd.sqlite").resolve().as_uri() + "?mode=ro",))
    for db in (h, r, p):
        db.execute("PRAGMA foreign_keys=ON")

    def count(db, sql, args=()):
        return db.execute(sql, args).fetchone()[0]

    # --- alvos: clubes por título + versões sem calibração ---
    club_ids = {}
    for title in EXPECTED:
        row = h.execute("SELECT id FROM clubs WHERE title=?", (title,)).fetchone()
        assert row, f"clube não encontrado: {title}"
        club_ids[title] = row[0]
    clubs = sorted(club_ids.values())
    # tabela temporária com as versões-alvo (uma única vez)
    r.execute("CREATE TEMP TABLE cut_vids AS SELECT id, person_id, club_id, position, overall "
              "FROM versions WHERE season=? AND club_id IN (%s) AND NOT EXISTS "
              "(SELECT 1 FROM version_calibration vc WHERE vc.version_id=versions.id)"
              % ph(len(clubs)), [SEASON, *clubs])
    # --- verificação contra a lista aprovada (falta-calibrar-882.md) ---
    md = load_md()
    per_club, mismatches = {}, []
    for title, cid in club_ids.items():
        rows = r.execute("SELECT person_id, position, overall FROM cut_vids WHERE club_id=?",
                         (cid,)).fetchall()
        names = []
        for pid, pos, ovr in rows:
            nm = r.execute("SELECT name FROM base.people WHERE id=?", (pid,)).fetchone()
            if not nm:
                nm = h.execute("SELECT name FROM people WHERE id=?", (pid,)).fetchone()
            names.append((nm[0], pos, ovr))
        per_club[title] = {"club_id": cid, "removed": len(rows),
                           "calibrated_kept": count(r, "SELECT count(*) FROM versions v WHERE v.season=? AND v.club_id=? AND EXISTS (SELECT 1 FROM version_calibration vc WHERE vc.version_id=v.id)", [SEASON, cid]),
                           "players": sorted(names)}
        if sorted(names) != sorted(md.get(title, [])):
            mismatches.append(title)
        if len(rows) != EXPECTED[title]:
            mismatches.append(f"{title}: esperado {EXPECTED[title]}, achado {len(rows)}")
    total = count(r, "SELECT count(*) FROM cut_vids")
    assert total == 221, f"total alvo {total} != 221"
    assert not mismatches, f"divergência com falta-calibrar-882.md: {mismatches}"
    report["per_club"] = per_club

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
        "clubs_touched": len(clubs),
        "calibrated_versions_removed": 0,  # por construção: nenhuma tem calibração
        "attributes": count(r, "SELECT count(*) FROM attributes a JOIN cut_vids c ON c.id=a.version_id"),
        "version_playstyles": count(r, "SELECT count(*) FROM version_playstyles s JOIN cut_vids c ON c.id=s.version_id"),
        "approved_playstyles": count(r, "SELECT count(*) FROM version_playstyles s JOIN cut_vids c ON c.id=s.version_id WHERE s.approved=1"),
        "version_calibration": count(r, "SELECT count(*) FROM version_calibration vc JOIN cut_vids c ON c.id=vc.version_id"),
        "facecard_queue": count(r, "SELECT count(*) FROM facecard_queue f JOIN cut_vids c ON c.id=f.version_id"),
        "career_playstyle_progress": count(r, "SELECT count(*) FROM career_playstyle_progress x JOIN cut_vids c ON c.id=x.version_id"),
        "squads_2026_27": count(h, "SELECT count(*) FROM squads s WHERE s.season=? AND EXISTS (SELECT 1 FROM cut_vids c WHERE c.person_id=s.person_id AND c.club_id=s.club_id)", [SEASON]) if False else 0,
        "evidence_2026_27": count(p, f"SELECT count(*) FROM evidence e WHERE e.version_id IN ({ph(total)})", [x[0] for x in r.execute("SELECT id FROM cut_vids").fetchall()]),
        "club_ratings_recomputed": 0,
        "distinct_players_only_in_cut": 0,
        "distinct_players_also_in_kept": 0,
    }
    # squads: espelhar as triplas alvo no history (cut_vids é temp do ratings)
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
    report["removed"] = removed

    # --- excluded_versions.json (para rebuild não trazer de volta) ---
    rows = r.execute("SELECT c.person_id, c.club_id, c.position, c.overall FROM cut_vids c ORDER BY c.club_id, c.person_id").fetchall()
    id_to_title = {v: k for k, v in club_ids.items()}
    name_of = {}
    for pid, cid, pos, ovr in rows:
        nm = r.execute("SELECT name FROM base.people WHERE id=?", (pid,)).fetchone()
        if not nm:
            nm = h.execute("SELECT name FROM people WHERE id=?", (pid,)).fetchone()
        name_of[pid] = nm[0]
    excluded = {"approved": "2026-12-09",
                "reason": "221 versões 2026/27 sem evidência em nenhuma base acessível, aprovadas para remoção pelo usuário em 2026-12-09. Só essas triplas (pessoa, clube, temporada); as versões calibradas dos mesmos 40 clubes ficam.",
                "scope": "Somente a temporada 2026/27. Só saem essas versões e suas linhas de squad; clubes e pessoas continuam no cadastro e nas outras temporadas.",
                "versions": [{"person_id": pid, "club_id": cid, "club": id_to_title[cid],
                              "name": name_of[pid], "position": pos, "overall": ovr, "season": SEASON}
                             for pid, cid, pos, ovr in rows]}
    assert len(excluded["versions"]) == 221
    assert len({(v["person_id"], v["club_id"]) for v in excluded["versions"]}) == 221
    if not dry_run:
        (ROOT / "excluded_versions.json").write_text(
            json.dumps(excluded, ensure_ascii=False, indent=2), encoding="utf-8")

    if not dry_run:
        # --- ratings (dependentes primeiro) ---
        r.execute("DELETE FROM version_playstyles WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM attributes WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM version_calibration WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM facecard_queue WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM career_playstyle_progress WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM versions WHERE id IN (SELECT id FROM cut_vids)")
        # club_ratings: recalcular para os 40 clubes a partir do que ficou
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
        removed["club_ratings_had_before"] = {id_to_title[cid]: old_ratings[cid] for cid in clubs if old_ratings[cid]}
        r.commit()
        # --- history: só as linhas de squad dessas pessoas nesses clubes ---
        h.execute("DELETE FROM squads WHERE season=? AND EXISTS (SELECT 1 FROM cut_pc c WHERE c.person_id=squads.person_id AND c.club_id=squads.club_id)", [SEASON])
        h.commit()
        # --- performance ---
        cut_ids = [x[0] for x in r.execute("SELECT id FROM cut_vids").fetchall()]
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
    (ROOT / "cut_versions_221_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    cut(dry_run="--dry-run" in sys.argv)
