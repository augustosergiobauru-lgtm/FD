"""Atualiza calibration_report.json depois da rodada 19 (2026-12-09):
eFootball / pesdb dos 473 restantes.

Não re-roda a calibração; só ajusta o relatório para refletir o banco:

- ovr_unmatched e pending_by_club recalculados do banco.
- cumulative: ovr_matched_total e still_fd_v02 recalculados; totais
  por fonte (FC26/FC27/FC25/eFootball/pesdb).
- Novas chaves efootball_r19_* com os números da rodada.
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"


def main():
    r19 = json.loads((ROOT / "efootball_r19_report.json").read_text(encoding="utf-8"))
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
    cum["subseq_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.match_key LIKE '%subsequence%'",
        [SEASON])
    cum["still_fd_v02"] = count(
        "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'",
        [SEASON])

    report["efootball_r19_matched"] = r19["matched"]
    report["efootball_r19_changed"] = r19["changed"]
    report["efootball_r19_unchanged"] = r19["matched"] - r19["changed"]
    report["efootball_r19_matches"] = r19["matches"]
    report["efootball_r19_by_club"] = r19["by_club"]
    report["efootball_r19_by_source"] = r19["by_source"]
    report["efootball_r19_formula"] = r19["formula"]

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
