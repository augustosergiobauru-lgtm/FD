"""Atualiza calibration_report.json depois do corte de Rússia, Emirados,
Remo, Tchéquia e Grécia (2026/27).

O corte em si está em cut_leagues_rus_are_remo_cze_grc.py; este script
só ajusta o relatório para refletir o banco cortado, sem re-rodar a
calibração:

- Totais 2026/27 e cumulativos são recalculados a partir do banco
  (linhas de version_calibration restantes por fonte, etc.).
- Listas de matches/divergências são filtradas pelos clubes cortados
  (o nome do clube é o índice 1 em todas elas).
- pending_by_club é recalculado do banco (versões sem linha de
  calibração, top 30).
- divergence_resolutions NÃO é filtrado: são registros históricos de
  decisões (24, 8 aplicadas) e os testes os fixam; nenhum deles é de
  clube cortado.
- Contadores por rodada (ovr_matched, efootball_matched etc.) também
  não mudam: descrevem a última rodada de calibração, não o estado
  atual do banco.
"""
import json
import sqlite3
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"

CUT_REPORT = json.loads(
    (ROOT / "cut_leagues_rus_are_remo_cze_grc_report.json").read_text(encoding="utf-8"))
REMOVED_CLUBS = set()
for v in CUT_REPORT["per_target"].values():
    REMOVED_CLUBS.update(v["club_names"])
REMOVED_LEAGUES = {"RUS-L1", "ARE-L1", "CZE-L1", "GRC-L1"}


def main():
    report = json.loads((ROOT / "calibration_report.json").read_text(encoding="utf-8"))
    db = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    h = sqlite3.connect(ROOT / "fd_history.sqlite")

    def count(sql, args=()):
        return db.execute(sql, args).fetchone()[0]

    # --- totais recalculados do banco ---
    report["versions_total"] = count(
        "SELECT count(*) FROM versions WHERE season=?", [SEASON])
    report["ovr_unmatched"] = count(
        "SELECT count(*) FROM versions v WHERE v.season=? AND NOT EXISTS "
        "(SELECT 1 FROM version_calibration vc WHERE vc.version_id=v.id)",
        [SEASON])
    cum = report["cumulative"]
    cum["ovr_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=?", [SEASON])
    cum["approved_playstyle_links_total"] = count(
        "SELECT count(*) FROM version_playstyles s JOIN versions v "
        "ON v.id=s.version_id WHERE v.season=? AND s.approved=1", [SEASON])
    for key, source in (("fc26_matched_total", "FC26"),
                        ("efootball_matched_total", "eFootball"),
                        ("pesdb_matched_total", "pesdb"),
                        ("fc25_matched_total", "FC25"),
                        ("fc27ovr_matched_total", "FC27")):
        cum[key] = count(
            "SELECT count(*) FROM version_calibration vc JOIN versions v "
            "ON v.id=vc.version_id WHERE v.season=? AND vc.source=?",
            [SEASON, source])
    cum["fc27full_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='FC27' "
        "AND vc.match_key LIKE '%FC27 full%'", [SEASON])
    cum["subseq_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.match_key LIKE '%subsequence%'",
        [SEASON])
    cum["still_fd_v02"] = count(
        "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'",
        [SEASON])

    # --- deltas recalculados do banco ---
    for key, source in (("ovr_delta_fc26_minus_fd", "FC26"),
                        ("ovr_delta_efootball_minus_fd", "eFootball"),
                        ("ovr_delta_pesdb_minus_fd", "pesdb"),
                        ("ovr_delta_fc27_minus_fd", "FC27"),
                        ("ovr_delta_fc25_minus_fd", "FC25")):
        deltas = [r[0] - r[1] for r in db.execute(
            "SELECT fc_overall, old_overall FROM version_calibration "
            "WHERE source=?", [source])]
        report[key] = {"mean": round(statistics.mean(deltas), 2),
                       "median": statistics.median(deltas),
                       "min": min(deltas), "max": max(deltas)}

    # --- listas filtradas pelos clubes cortados (clube = índice 1) ---
    for key in ("efootball_matches", "efootball_single_token_matches",
                "efootball_divergences", "pesdb_matches",
                "pesdb_single_token_matches", "pesdb_divergences",
                "fc25_matches", "fc27ovr_matches", "fc27full_matches",
                "subseq_matches", "r13_matches", "fallback_sample"):
        if key in report:
            report[key] = [row for row in report[key]
                           if len(row) < 2 or row[1] not in REMOVED_CLUBS]

    # --- agregados recompostos das listas filtradas ---
    def by_club(rows):
        return [[club, n] for club, n in
                Counter(r[1] for r in rows).most_common()]

    report["efootball_by_club"] = by_club(report["efootball_matches"])
    report["pesdb_by_club"] = by_club(report["pesdb_matches"])
    report["fc27ovr_by_club"] = by_club(report["fc27ovr_matches"])
    report["fc27full_by_club"] = by_club(report["fc27full_matches"])
    # fc25_by_league: liga via club_seasons 2026/27 do clube.
    league_of = {}
    for club_id, comp in h.execute(
            "SELECT club_id, competition FROM club_seasons WHERE season=?",
            [SEASON]):
        league_of[club_id] = comp
    club_to_id = {t: i for i, t in h.execute("SELECT id, title FROM clubs")}
    fc25_leagues = Counter()
    for row in report["fc25_matches"]:
        cid = club_to_id.get(row[1])
        if cid and league_of.get(cid):
            fc25_leagues[league_of[cid]] += 1
    report["fc25_by_league"] = [[lg, n] for lg, n in fc25_leagues.most_common()]
    report["r13_by_source"] = [[s, n] for s, n in
                               Counter(r[6] for r in report["r13_matches"]).most_common()]

    # --- pendências recalculadas ---
    report["pending_ovr_75plus"] = [row for row in report["pending_ovr_75plus"]
                                    if row[2] not in REMOVED_CLUBS]
    db.execute("ATTACH DATABASE ? AS history", ((ROOT / "fd_history.sqlite").resolve().as_uri() + "?mode=ro",))
    pending = db.execute(
        "SELECT history.clubs.title, count(*) FROM versions v "
        "JOIN history.clubs ON history.clubs.id=v.club_id "
        "WHERE v.season=? AND NOT EXISTS (SELECT 1 FROM version_calibration vc "
        "WHERE vc.version_id=v.id) GROUP BY history.clubs.title "
        "ORDER BY count(*) DESC LIMIT 30", [SEASON]).fetchall()
    report["pending_by_club"] = [[t, n] for t, n in pending]

    db.close()
    h.close()
    (ROOT / "calibration_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("versions_total:", report["versions_total"])
    print("ovr_unmatched:", report["ovr_unmatched"])
    print("cumulative:", json.dumps(cum, ensure_ascii=False))
    print("pending_ovr_75plus:", len(report["pending_ovr_75plus"]))
    print("pending_by_club top10:", report["pending_by_club"][:10])


if __name__ == "__main__":
    main()
