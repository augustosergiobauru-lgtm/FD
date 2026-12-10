"""Atualiza calibration_report.json depois da rodada 18 (2026-12-09):
Sofifa/FUTBIN/FUT.GG — verificação web jogador por jogador + re-match
relaxado dos 604 restantes.

Não re-roda a calibração; só ajusta o relatório para refletir o banco:

- ovr_unmatched e pending_by_club recalculados do banco.
- cumulative: ovr_matched_total e still_fd_v02 recalculados; totais
  fc26/fc27/fc25 por fonte; subseq total recalculado (o tier
  name-subsequence da rodada 17 entra no LIKE).
- Novas chaves sofifa_* com os números da rodada.
"""
import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"


def main():
    r18 = json.loads((ROOT / "sofifa_r18_report.json").read_text(encoding="utf-8"))
    report = json.loads((ROOT / "calibration_report.json").read_text(encoding="utf-8"))
    db = sqlite3.connect(ROOT / "fd_ratings.sqlite")

    def count(sql, args=()):
        return db.execute(sql, args).fetchone()[0]

    report["ovr_unmatched"] = count(
        "SELECT count(*) FROM versions v WHERE v.season=? AND NOT EXISTS "
        "(SELECT 1 FROM version_calibration vc WHERE vc.version_id=v.id)",
        [SEASON])
    cum = report["cumulative"]
    cum["ovr_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=?", [SEASON])
    cum["fc26_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='FC26'",
        [SEASON])
    cum["fc27ovr_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='FC27'",
        [SEASON])
    cum["fc25_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='FC25'",
        [SEASON])
    cum["subseq_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.match_key LIKE '%subsequence%'",
        [SEASON])
    cum["still_fd_v02"] = count(
        "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'",
        [SEASON])

    with open(ROOT / "raw" / "sofifa_r18.csv", encoding="utf-8") as f:
        web_rows = list(csv.DictReader(f))
    report["sofifa_rows"] = len(web_rows)
    report["sofifa_matched"] = r18["matched"]
    report["sofifa_changed"] = r18["changed"]
    report["sofifa_unchanged"] = r18["matched"] - r18["changed"]
    report["sofifa_matches"] = r18["matches"]
    report["sofifa_by_club"] = r18["by_club"]
    report["sofifa_by_edition_kind"] = r18["by_edition_kind"]
    report["sofifa_web_rows"] = len(web_rows)
    report["sofifa_relaxed_rows"] = 59
    report["sofifa_overlap_web_wins"] = r18["overlap_web_wins"]

    db.execute("ATTACH DATABASE ? AS history", ((ROOT / "fd_history.sqlite").resolve().as_uri() + "?mode=ro",))
    pending = db.execute(
        "SELECT history.clubs.title, count(*) FROM versions v "
        "JOIN history.clubs ON history.clubs.id=v.club_id "
        "WHERE v.season=? AND NOT EXISTS (SELECT 1 FROM version_calibration vc "
        "WHERE vc.version_id=v.id) GROUP BY history.clubs.title "
        "ORDER BY count(*) DESC LIMIT 30", [SEASON]).fetchall()
    report["pending_by_club"] = [[t, n] for t, n in pending]

    db.close()
    (ROOT / "calibration_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ovr_unmatched:", report["ovr_unmatched"])
    print("cumulative:", json.dumps(cum, ensure_ascii=False))
    print("pending_by_club top10:", report["pending_by_club"][:10])


if __name__ == "__main__":
    main()
