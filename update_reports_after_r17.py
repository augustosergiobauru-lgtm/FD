"""Atualiza calibration_report.json depois da rodada 17 (2026-12-09):
Pes Retro Stats (Brasileirão) + Top-5 ligas GitHub.

Não re-roda a calibração; só ajusta o relatório para refletir o banco:

- ovr_unmatched e pending_by_club recalculados do banco.
- cumulative: ovr_matched_total e still_fd_v02 recalculados; novos
  totais pesretro_matched_total e top5_matched_total; subseq total
  recalculado (o tier name-subsequence da rodada 17 entra no LIKE).
- Novas chaves pesretro_* e top5_* com os números da rodada.
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"


def main():
    pr = json.loads((ROOT / "pesretro_r17_report.json").read_text(encoding="utf-8"))
    t5 = json.loads((ROOT / "top5_r17b_report.json").read_text(encoding="utf-8"))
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
    cum["pesretro_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='PesRetro'",
        [SEASON])
    cum["top5_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.source='Top5'",
        [SEASON])
    cum["subseq_matched_total"] = count(
        "SELECT count(*) FROM version_calibration vc JOIN versions v "
        "ON v.id=vc.version_id WHERE v.season=? AND vc.match_key LIKE '%subsequence%'",
        [SEASON])
    cum["still_fd_v02"] = count(
        "SELECT count(*) FROM versions WHERE season=? AND method='FD-v0.2'",
        [SEASON])

    report["pesretro_rows"] = sum(1 for _ in open(ROOT / "raw" / "pesretro_base.csv")) - 1
    report["pesretro_matched"] = pr["matched"]
    report["pesretro_changed"] = pr["changed"]
    report["pesretro_unchanged"] = pr["matched"] - pr["changed"]
    report["pesretro_matches"] = pr["matches"]
    report["pesretro_by_club"] = pr["by_club"]
    import csv as _csv
    with open(ROOT / "raw" / "top5_player_seasons.csv", encoding="utf-8") as f:
        _r = _csv.DictReader(f)
        _rows = [row for row in _r if row.get("season_label") == "2025/26"]
    report["top5_rows"] = len(_rows)
    report["top5_matched"] = t5["matched"]
    report["top5_changed"] = t5["changed"]
    report["top5_unchanged"] = t5["matched"] - t5["changed"]
    report["top5_matches"] = t5["matches"]
    report["top5_by_club"] = t5["by_club"]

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
