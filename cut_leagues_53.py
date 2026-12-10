"""Corte das 53 ligas sem expressão do banco FD (temporada 2026/27).

Aprovado pelo usuário em 2026-12-08; lista em excluded_competitions.json.

Escopo — SOMENTE 2026/27:
- fd_history.sqlite: apaga squads e club_seasons dessas competições em
  2026/27. NÃO apaga competitions, clubs, people nem coach_tenures, e
  NÃO toca em nenhuma outra temporada: as 53 competições têm 11.152
  club_seasons e 27.604 squads em outras temporadas, que são histórico
  e ficam. Clubes e pessoas continuam no cadastro; só saem do elenco
  2026/27. Jogadores que também jogam em liga mantida em 2026/27
  (75 pessoas) mantêm a pessoa e a versão da liga mantida.
- fd_ratings.sqlite: apaga as versões 2026/27 dos clubes cortados e
  suas linhas dependentes (attributes, version_playstyles,
  version_calibration, facecard_queue) e os club_ratings 2026/27
  desses clubes.
- fd_performance.sqlite: apaga as linhas de evidence 2026/27 desses
  clubes.
- fd.sqlite (base Reep/OpenFootball) não é tocado: seasons e
  player_versions estão vazios e leagues/clubs são o cadastro base.

O corte é reproduzível: enrich.py lê excluded_competitions.json e
pula club_seasons/squads 2026/27 dessas competições num rebuild, e
ratings.py constrói as versões a partir dos squads — sem squads,
não há versão.

Uso: python cut_leagues_53.py [--dry-run]
Saída: cut_leagues_53_report.json com contagens antes/depois.
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"


def load_cut():
    data = json.loads((ROOT / "excluded_competitions.json").read_text(encoding="utf-8"))
    codes = [c["code"] for c in data["competitions"]]
    assert len(codes) == 53 and len(set(codes)) == 53, "a lista tem que ter 53 códigos únicos"
    return codes


def ph(n):
    return ",".join("?" * n)


def cut(dry_run=False):
    codes = load_cut()
    report = {"season": SEASON, "cut_competitions": codes, "dry_run": dry_run}

    h = sqlite3.connect(ROOT / "fd_history.sqlite")
    r = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    p = sqlite3.connect(ROOT / "fd_performance.sqlite")
    for db in (h, r, p):
        db.execute("PRAGMA foreign_keys=ON")

    # Clubes que jogam as ligas cortadas em 2026/27 (nenhum deles joga
    # liga mantida em 2026/27 — verificado antes do corte).
    clubs = [c[0] for c in h.execute(
        f"SELECT DISTINCT club_id FROM club_seasons WHERE season=? AND competition IN ({ph(len(codes))})",
        [SEASON, *codes])]
    vids = [v[0] for v in r.execute(
        f"SELECT id FROM versions WHERE season=? AND club_id IN ({ph(len(clubs))})",
        [SEASON, *clubs])]

    def count(db, sql, args=()):
        return db.execute(sql, args).fetchone()[0]

    before = {
        "versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=?", [SEASON]),
        "distinct_players_2026_27": count(r, "SELECT count(DISTINCT person_id) FROM versions WHERE season=?", [SEASON]),
        "calibration_rows_2026_27": count(r, f"SELECT count(*) FROM version_calibration WHERE version_id IN ({ph(len(vids))})", vids),
        "calibrated_versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=? AND method!='FD-v0.2'", [SEASON]),
        "fd_v02_versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'", [SEASON]),
        "approved_playstyles_2026_27": count(r, "SELECT count(*) FROM version_playstyles s JOIN versions v ON v.id=s.version_id WHERE v.season=? AND s.approved=1", [SEASON]),
        "squads_2026_27": count(h, "SELECT count(*) FROM squads WHERE season=?", [SEASON]),
        "club_seasons_2026_27": count(h, "SELECT count(*) FROM club_seasons WHERE season=?", [SEASON]),
        "competitions_total": count(h, "SELECT count(*) FROM competitions"),
        "evidence_2026_27": count(p, "SELECT count(*) FROM evidence WHERE season=?", [SEASON]),
    }
    report["before"] = before
    report["removed"] = {
        "competitions": len(codes),
        "clubs_2026_27": len(clubs),
        "versions_2026_27": len(vids),
        "squads_2026_27": count(h, f"SELECT count(*) FROM squads WHERE season=? AND competition IN ({ph(len(codes))})", [SEASON, *codes]),
        "club_seasons_2026_27": count(h, f"SELECT count(*) FROM club_seasons WHERE season=? AND competition IN ({ph(len(codes))})", [SEASON, *codes]),
        "attributes": count(r, f"SELECT count(*) FROM attributes WHERE version_id IN ({ph(len(vids))})", vids),
        "version_playstyles": count(r, f"SELECT count(*) FROM version_playstyles WHERE version_id IN ({ph(len(vids))})", vids),
        "approved_playstyles": count(r, f"SELECT count(*) FROM version_playstyles WHERE version_id IN ({ph(len(vids))}) AND approved=1", vids),
        "version_calibration": count(r, f"SELECT count(*) FROM version_calibration WHERE version_id IN ({ph(len(vids))})", vids),
        "facecard_queue": count(r, f"SELECT count(*) FROM facecard_queue WHERE version_id IN ({ph(len(vids))})", vids),
        "club_ratings_2026_27": count(r, f"SELECT count(*) FROM club_ratings WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs]),
        "evidence_2026_27": count(p, f"SELECT count(*) FROM evidence WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs]),
        "distinct_players_only_in_cut": 0,  # preenchido abaixo
    }
    cut_persons = {x[0] for x in h.execute(
        f"SELECT DISTINCT person_id FROM squads WHERE season=? AND competition IN ({ph(len(codes))})", [SEASON, *codes])}
    kept_persons = {x[0] for x in h.execute(
        f"SELECT DISTINCT person_id FROM squads WHERE season=? AND competition NOT IN ({ph(len(codes))})", [SEASON, *codes])}
    report["removed"]["distinct_players_only_in_cut"] = len(cut_persons - kept_persons)
    report["removed"]["distinct_players_also_in_kept"] = len(cut_persons & kept_persons)

    if not dry_run:
        # --- ratings (dependentes primeiro) ---
        r.execute(f"DELETE FROM version_playstyles WHERE version_id IN ({ph(len(vids))})", vids)
        r.execute(f"DELETE FROM attributes WHERE version_id IN ({ph(len(vids))})", vids)
        r.execute(f"DELETE FROM version_calibration WHERE version_id IN ({ph(len(vids))})", vids)
        r.execute(f"DELETE FROM facecard_queue WHERE version_id IN ({ph(len(vids))})", vids)
        r.execute(f"DELETE FROM versions WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs])
        r.execute(f"DELETE FROM club_ratings WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs])
        r.commit()
        # --- history ---
        h.execute(f"DELETE FROM squads WHERE season=? AND competition IN ({ph(len(codes))})", [SEASON, *codes])
        h.execute(f"DELETE FROM club_seasons WHERE season=? AND competition IN ({ph(len(codes))})", [SEASON, *codes])
        h.commit()
        # --- performance ---
        p.execute(f"DELETE FROM evidence WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs])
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
        report["after"]["calibrated_percent_method"] = round(
            100 * after["calibrated_versions_2026_27"] / after["versions_2026_27"], 2)
    # % calibrada no critério do CALIBRATION.md (linhas de version_calibration
    # das versões 2026/27, incluindo as que ficaram com OVR igual ao simulado)
    cal_rows = count(r, "SELECT count(*) FROM version_calibration vc JOIN versions v ON v.id=vc.version_id WHERE v.season=?", [SEASON])
    report["after"]["calibration_rows_2026_27"] = cal_rows
    if after["versions_2026_27"]:
        report["after"]["calibrated_percent_calibration_rows"] = round(
            100 * cal_rows / after["versions_2026_27"], 2)

    for db in (h, r, p):
        db.close()
    (ROOT / "cut_leagues_53_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    cut(dry_run="--dry-run" in sys.argv)
