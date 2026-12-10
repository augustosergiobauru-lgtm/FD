"""Atualiza calibration_report.json depois do corte das 457 versões sem
evidência (2026/27), opção 4, aprovado pelo usuário em 2026-12-09.

O corte em si está em cut_versions_457.py; este script só ajusta o
relatório para refletir o banco cortado, sem re-rodar a calibração:

- Totais 2026/27 e cumulativos recalculados a partir do banco.
- pending_ovr_75plus filtrado só pelas 457 triplas cortadas
  (person_id + clube), não pelo clube inteiro — as versões calibradas
  dos mesmos clubes ficam e não são tocadas.
- pending_by_club recalculado do banco (versões sem linha de
  calibração, top 30) — fica vazio, pois não resta nenhuma.
- Listas de matches/divergências e contadores por rodada não mudam:
  nenhuma versão cortada tinha linha de calibração.
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEASON = "2026/27"


def main():
    cut = json.loads((ROOT / "cut_versions_457_report.json").read_text(encoding="utf-8"))
    # As 457 triplas novas = excluded atual (678) menos o backup pré-corte (221).
    current_excl = json.loads((ROOT / "excluded_versions.json").read_text(encoding="utf-8"))["versions"]
    backup_excl = json.loads((ROOT / "../fd-backup-cut-457/excluded_versions.json").read_text(encoding="utf-8"))["versions"]
    backup_keys = {(v["person_id"], v["club_id"]) for v in backup_excl}
    assert len(current_excl) == 678 and len(backup_excl) == 221
    cut_person_club = {(v["person_id"], v["club"]) for v in current_excl
                       if (v["person_id"], v["club_id"]) not in backup_keys}
    assert len(cut_person_club) == 457, f"triplas novas {len(cut_person_club)} != 457"
    report = json.loads((ROOT / "calibration_report.json").read_text(encoding="utf-8"))
    db = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    h = sqlite3.connect(ROOT / "fd_history.sqlite")

    def count(sql, args=()):
        return db.execute(sql, args).fetchone()[0]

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

    before_pending75 = len(report["pending_ovr_75plus"])
    report["pending_ovr_75plus"] = [row for row in report["pending_ovr_75plus"]
                                    if (row[0], row[2]) not in cut_person_club]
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
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("versions_total:", report["versions_total"])
    print("ovr_unmatched:", report["ovr_unmatched"])
    print("cumulative:", json.dumps(cum, ensure_ascii=False))
    print("pending_ovr_75plus:", before_pending75, "->", len(report["pending_ovr_75plus"]))
    print("pending_by_club:", report["pending_by_club"])


if __name__ == "__main__":
    main()
