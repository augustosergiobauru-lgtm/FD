"""Atualiza calibration_report.json depois da rodada 20 (2026-12-09):
FC24 dos 461 restantes.

Não re-roda a calibração; só ajusta o relatório para refletir o banco:
- ovr_unmatched e pending_by_club recalculados do banco.
- cumulative: ovr_matched_total e still_fd_v02 recalculados; totais
  por fonte (FC26/FC27/FC25/eFootball/pesdb/FC24).
- Novas chaves fc24_r20_* com os números da rodada.
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"


def main():
    r20 = json.loads((ROOT / "fc24_r20_report.json").read_text(encoding="utf-8"))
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
    cum["efootball_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='eFootball'",
        [SEASON])
    cum["pesdb_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='pesdb'",
        [SEASON])
    cum["fc24_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='FC24'",
        [SEASON])
    cum["subseq_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.match_key LIKE '%subsequence%'",
        [SEASON])
    cum["still_fd_v02"] = count(
        "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'",
        [SEASON])

    report["fc24_r20_matched"] = r20["matched"]
    report["fc24_r20_changed"] = r20["changed"]
    report["fc24_r20_unchanged"] = r20["matched"] - r20["changed"]
    report["fc24_r20_matches"] = r20["matches"]
    report["fc24_r20_by_club"] = r20["by_club"]
    report["fc24_r20_by_source"] = r20["by_source"]
    report["fc24_r20_formula"] = r20["formula"]
    report["fc24_r20_held_back"] = r20["held_back"]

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
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("calibration_report.json updated: ovr_unmatched=%s matched_total=%s "
          "fc24_total=%s still_fd_v02=%s" % (
              report["ovr_unmatched"], cum["ovr_matched_total"],
              cum["fc24_matched_total"], cum["still_fd_v02"]))


if __name__ == "__main__":
    main()
