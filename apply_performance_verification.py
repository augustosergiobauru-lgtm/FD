"""Consolida a verificação de performance 2026/27 (rodada performance, 10/12/2026).

Lê os 3 CSVs de verificação em performance_verify/ (grupos A, B, C),
aplica correções e marca linhas verificadas em fd_performance.sqlite.

- verified / not_applicable (apps=0 confirmado): confidence='verified',
  assists preenchido quando a fonte traz, valores de apps/goals mantidos.
- corrected: apps/goals substituídos pelos valores da fonte, assists
  preenchido quando a fonte traz, confidence='verified'.
- no_evidence: nada muda, continua 'unverified_source'.
- Linhas com version_id inexistente no evidence são descartadas e
  registradas no relatório (ex: Mimović, version_id com dígito cortado).

Uso: python apply_performance_verification.py [--apply]  (dry-run por padrão)
"""
import argparse
import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERIFY_DATE = "2026-12-10"
FILES = [
    "performance_verify/grupo_a_top5.csv",
    "performance_verify/grupo_b_americas_iberia.csv",
    "performance_verify/grupo_c_resto.csv",
]


def load_rows():
    rows = []
    for f in FILES:
        with open(ROOT / f, encoding="utf-8", newline="") as fh:
            rows += list(csv.DictReader(fh))
    return rows


def main(apply):
    rows = load_rows()
    db = sqlite3.connect(ROOT / "fd_performance.sqlite")
    try:
        ev = {r[0]: r for r in db.execute(
            "SELECT version_id, apps, goals, assists, confidence FROM evidence WHERE season='2026/27'")}
        cols = [c[1] for c in db.execute("PRAGMA table_info(evidence)")]
        if apply and "verified_source" not in cols:
            db.execute("ALTER TABLE evidence ADD COLUMN verified_source TEXT")
            db.execute("ALTER TABLE evidence ADD COLUMN verified_at TEXT")
        stats = {"total_csv": len(rows), "verified": 0, "corrected": 0,
                 "not_applicable": 0, "no_evidence": 0, "discarded": [],
                 "assists_filled": 0, "apps_changed": 0, "goals_changed": 0}
        manifest = []
        for r in rows:
            vid = r["version_id"]
            verdict = r["verdict"]
            if vid not in ev:
                stats["discarded"].append(
                    {"version_id": vid, "player": r.get("player") or r.get("person_name"),
                     "verdict": verdict, "reason": "version_id sem linha em evidence 2026/27"})
                continue
            if verdict == "verified" and (
                    r["apps_fd"] != r["apps_fonte"] or r["goals_fd"] != r["goals_fonte"]):
                # Rótulo errado no CSV, fonte diverge: tratar como correção.
                verdict = "corrected"
            entry = {"version_id": vid, "verdict": verdict,
                     "source": r["source"], "verified_at": VERIFY_DATE}
            if verdict in ("verified", "corrected", "not_applicable"):
                old_apps, old_goals = ev[vid][1], ev[vid][2]
                new_apps = int(r["apps_fonte"]) if verdict == "corrected" else old_apps
                new_goals = int(r["goals_fonte"]) if verdict == "corrected" else old_goals
                assists = r["assists_fonte"].strip()
                new_assists = int(assists) if assists not in ("", "None") else ev[vid][3]
                if verdict == "corrected":
                    stats["corrected"] += 1
                    if new_apps != old_apps:
                        stats["apps_changed"] += 1
                    if new_goals != old_goals:
                        stats["goals_changed"] += 1
                elif verdict == "verified":
                    stats["verified"] += 1
                else:
                    stats["not_applicable"] += 1
                if ev[vid][3] is None and new_assists is not None:
                    stats["assists_filled"] += 1
                entry.update({"apps": new_apps, "goals": new_goals, "assists": new_assists})
                if apply:
                    db.execute(
                        "UPDATE evidence SET apps=?, goals=?, assists=?, "
                        "confidence='verified', verified_source=?, verified_at=? "
                        "WHERE version_id=?",
                        (new_apps, new_goals, new_assists, r["source"], VERIFY_DATE, vid))
            else:  # no_evidence
                stats["no_evidence"] += 1
                entry.update({"apps": ev[vid][1], "goals": ev[vid][2], "assists": ev[vid][3]})
            manifest.append(entry)
        if apply:
            db.commit()
        remaining = db.execute(
            "SELECT count(*) FROM evidence WHERE season='2026/27' "
            "AND confidence='unverified_source'").fetchone()[0]
        verified_total = db.execute(
            "SELECT count(*) FROM evidence WHERE season='2026/27' "
            "AND confidence='verified'").fetchone()[0]
        stats["remaining_unverified_2026_27"] = remaining
        stats["verified_2026_27"] = verified_total
        stats["integrity"] = db.execute("PRAGMA integrity_check").fetchone()[0]
        stats["fk_errors"] = len(db.execute("PRAGMA foreign_key_check").fetchall())
        report = {"date": VERIFY_DATE, "stats": stats, "rows": manifest}
        (ROOT / "performance_verification.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        (ROOT / "performance_verification_report.json").write_text(
            json.dumps({"date": VERIFY_DATE, "stats": stats}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        print(json.dumps({"date": VERIFY_DATE, "stats": stats}, ensure_ascii=False, indent=2))
        return stats
    finally:
        db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true")
    main(p.parse_args().apply)
