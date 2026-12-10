"""Corte de Rússia, Emirados, Remo, Tchéquia e Grécia do banco FD (2026/27).

Aprovado pelo usuário em 2026-12-08; alvos em excluded_competitions.json
(competitions) e excluded_clubs.json (clube único).

Escopo — SOMENTE 2026/27:
- Competições cortadas inteiras: RUS-L1, ARE-L1, CZE-L1, GRC-L1.
- Clube cortado sozinho: Clube do Remo (Q2552872), que joga o BRA-SA —
  os demais clubes brasileiros ficam.
- fd_history.sqlite: apaga squads e club_seasons dos alvos em 2026/27.
  NÃO apaga competitions, clubs, people nem coach_tenures, e NÃO toca
  em nenhuma outra temporada. Clubes e pessoas continuam no cadastro;
  só saem do elenco 2026/27. Jogadores que também jogam em liga
  mantida em 2026/27 (13 pessoas) mantêm a pessoa e a versão da liga
  mantida.
- fd_ratings.sqlite: apaga as versões 2026/27 dos clubes cortados e
  suas linhas dependentes (attributes, version_playstyles,
  version_calibration, facecard_queue) e os club_ratings 2026/27
  desses clubes.
- fd_performance.sqlite: apaga as linhas de evidence 2026/27 desses
  clubes.
- fd.sqlite (base Reep/OpenFootball) não é tocado.

Reprodutibilidade: enrich.py lê excluded_competitions.json (competições)
e excluded_clubs.json (clubes) e pula club_seasons/squads 2026/27
desses alvos num rebuild; ratings.py constrói as versões a partir
dos squads — sem squads, não há versão.

Desempenho: as versões-alvo vão para uma tabela temporária cut_vids
uma única vez; todas as contagens e deletes usam JOIN contra ela,
em vez de listas IN com 1.414 literais repetidas em cada consulta.

Uso: python cut_leagues_rus_are_remo_cze_grc.py [--dry-run]
Saída: cut_leagues_rus_are_remo_cze_grc_report.json com contagens.
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"
CUT_COMPETITIONS = ["RUS-L1", "ARE-L1", "CZE-L1", "GRC-L1"]
CUT_CLUBS = ["Q2552872"]  # Clube do Remo


def ph(n):
    return ",".join("?" * n)


def cut(dry_run=False):
    report = {
        "season": SEASON,
        "cut_competitions": CUT_COMPETITIONS,
        "cut_clubs": CUT_CLUBS,
        "dry_run": dry_run,
    }

    h = sqlite3.connect(ROOT / "fd_history.sqlite")
    r = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    p = sqlite3.connect(ROOT / "fd_performance.sqlite")
    for db in (h, r, p):
        db.execute("PRAGMA foreign_keys=ON")

    # Clubes alvo: os das competições cortadas + o Remo. Nenhum deles
    # joga outra competição em 2026/27 (verificado antes do corte), e
    # o Remo só joga o BRA-SA — os demais brasileiros ficam.
    clubs = sorted({c[0] for c in h.execute(
        f"SELECT DISTINCT club_id FROM club_seasons WHERE season=? AND competition IN ({ph(len(CUT_COMPETITIONS))})",
        [SEASON, *CUT_COMPETITIONS])} | set(CUT_CLUBS))
    club_names = {cid: h.execute("SELECT title FROM clubs WHERE id=?", (cid,)).fetchone()[0]
                  for cid in clubs}
    # Tabela temporária com as versões-alvo (uma única vez).
    r.execute("CREATE TEMP TABLE cut_vids AS SELECT id FROM versions "
              "WHERE season=? AND club_id IN (%s)" % ph(len(clubs)),
              [SEASON, *clubs])

    def count(db, sql, args=()):
        return db.execute(sql, args).fetchone()[0]

    def per_target():
        out = {}
        for code in CUT_COMPETITIONS:
            cs = [c[0] for c in h.execute(
                "SELECT DISTINCT club_id FROM club_seasons WHERE season=? AND competition=?",
                [SEASON, code])]
            out[code] = {
                "clubs": len(cs),
                "club_names": sorted(club_names.get(c, c) for c in cs),
                "versions": count(r, f"SELECT count(*) FROM versions WHERE season=? AND club_id IN ({ph(len(cs))})", [SEASON, *cs]),
                "squads": count(h, "SELECT count(*) FROM squads WHERE season=? AND competition=?", [SEASON, code]),
            }
        out["Clube do Remo (Q2552872)"] = {
            "clubs": 1,
            "club_names": ["Clube do Remo"],
            "versions": count(r, "SELECT count(*) FROM versions WHERE season=? AND club_id=?", [SEASON, "Q2552872"]),
            "squads": count(h, "SELECT count(*) FROM squads WHERE season=? AND club_id=?", [SEASON, "Q2552872"]),
        }
        return out

    report["per_target"] = per_target()
    before = {
        "versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=?", [SEASON]),
        "distinct_players_2026_27": count(r, "SELECT count(DISTINCT person_id) FROM versions WHERE season=?", [SEASON]),
        "calibration_rows_2026_27": count(r, "SELECT count(*) FROM version_calibration vc JOIN versions v ON v.id=vc.version_id WHERE v.season=?", [SEASON]),
        "calibrated_versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=? AND method!='FD-v0.2'", [SEASON]),
        "fd_v02_versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'", [SEASON]),
        "approved_playstyles_2026_27": count(r, "SELECT count(*) FROM version_playstyles s JOIN versions v ON v.id=s.version_id WHERE v.season=? AND s.approved=1", [SEASON]),
        "squads_2026_27": count(h, "SELECT count(*) FROM squads WHERE season=?", [SEASON]),
        "club_seasons_2026_27": count(h, "SELECT count(*) FROM club_seasons WHERE season=?", [SEASON]),
        "evidence_2026_27": count(p, "SELECT count(*) FROM evidence WHERE season=?", [SEASON]),
    }
    report["before"] = before
    report["removed"] = {
        "competitions": len(CUT_COMPETITIONS),
        "clubs_2026_27": len(clubs),
        "versions_2026_27": count(r, "SELECT count(*) FROM cut_vids"),
        "squads_2026_27": count(h, f"SELECT count(*) FROM squads WHERE season=? AND (competition IN ({ph(len(CUT_COMPETITIONS))}) OR club_id IN ({ph(len(CUT_CLUBS))}))", [SEASON, *CUT_COMPETITIONS, *CUT_CLUBS]),
        "club_seasons_2026_27": count(h, f"SELECT count(*) FROM club_seasons WHERE season=? AND (competition IN ({ph(len(CUT_COMPETITIONS))}) OR club_id IN ({ph(len(CUT_CLUBS))}))", [SEASON, *CUT_COMPETITIONS, *CUT_CLUBS]),
        "attributes": count(r, "SELECT count(*) FROM attributes a JOIN cut_vids c ON c.id=a.version_id"),
        "version_playstyles": count(r, "SELECT count(*) FROM version_playstyles s JOIN cut_vids c ON c.id=s.version_id"),
        "approved_playstyles": count(r, "SELECT count(*) FROM version_playstyles s JOIN cut_vids c ON c.id=s.version_id WHERE s.approved=1"),
        "version_calibration": count(r, "SELECT count(*) FROM version_calibration vc JOIN cut_vids c ON c.id=vc.version_id"),
        "version_calibration_by_source": {s: count(r, "SELECT count(*) FROM version_calibration vc JOIN cut_vids c ON c.id=vc.version_id WHERE vc.source=?", [s]) for s in ("FC26", "FC27", "FC25", "eFootball", "pesdb")},
        "facecard_queue": count(r, "SELECT count(*) FROM facecard_queue f JOIN cut_vids c ON c.id=f.version_id"),
        "club_ratings_2026_27": count(r, f"SELECT count(*) FROM club_ratings WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs]),
        "evidence_2026_27": count(p, f"SELECT count(*) FROM evidence WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs]),
        "distinct_players_only_in_cut": 0,
        "distinct_players_also_in_kept": 0,
    }
    cut_persons = {x[0] for x in h.execute(
        f"SELECT DISTINCT person_id FROM squads WHERE season=? AND (competition IN ({ph(len(CUT_COMPETITIONS))}) OR club_id IN ({ph(len(CUT_CLUBS))}))",
        [SEASON, *CUT_COMPETITIONS, *CUT_CLUBS])}
    kept_persons = {x[0] for x in h.execute(
        f"SELECT DISTINCT person_id FROM squads WHERE season=? AND competition NOT IN ({ph(len(CUT_COMPETITIONS))}) AND club_id NOT IN ({ph(len(CUT_CLUBS))})",
        [SEASON, *CUT_COMPETITIONS, *CUT_CLUBS])}
    report["removed"]["distinct_players_only_in_cut"] = len(cut_persons - kept_persons)
    report["removed"]["distinct_players_also_in_kept"] = len(cut_persons & kept_persons)

    if not dry_run:
        # --- ratings (dependentes primeiro) ---
        r.execute("DELETE FROM version_playstyles WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM attributes WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM version_calibration WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute("DELETE FROM facecard_queue WHERE version_id IN (SELECT id FROM cut_vids)")
        r.execute(f"DELETE FROM versions WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs])
        r.execute(f"DELETE FROM club_ratings WHERE season=? AND club_id IN ({ph(len(clubs))})", [SEASON, *clubs])
        r.commit()
        # --- history ---
        h.execute(f"DELETE FROM squads WHERE season=? AND (competition IN ({ph(len(CUT_COMPETITIONS))}) OR club_id IN ({ph(len(CUT_CLUBS))}))", [SEASON, *CUT_COMPETITIONS, *CUT_CLUBS])
        h.execute(f"DELETE FROM club_seasons WHERE season=? AND (competition IN ({ph(len(CUT_COMPETITIONS))}) OR club_id IN ({ph(len(CUT_CLUBS))}))", [SEASON, *CUT_COMPETITIONS, *CUT_CLUBS])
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
    cal_rows = count(r, "SELECT count(*) FROM version_calibration vc JOIN versions v ON v.id=vc.version_id WHERE v.season=?", [SEASON])
    report["after"]["calibration_rows_2026_27"] = cal_rows
    if after["versions_2026_27"]:
        report["after"]["calibrated_percent_calibration_rows"] = round(
            100 * cal_rows / after["versions_2026_27"], 2)
    report["after"]["no_evidence_2026_27"] = count(
        r, "SELECT count(*) FROM versions v WHERE v.season=? AND NOT EXISTS (SELECT 1 FROM version_calibration vc WHERE vc.version_id=v.id)", [SEASON])

    for db in (h, r, p):
        db.close()
    (ROOT / "cut_leagues_rus_are_remo_cze_grc_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    cut(dry_run="--dry-run" in sys.argv)
