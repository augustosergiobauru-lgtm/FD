"""Correção da proveniência da linha de elenco do Benzema (2026-12-10).

O add_benzema_card.py inseriu a linha de elenco com source_revid NULL,
o que quebrou test_history.test_provenance (toda linha de squads precisa
de source_revid, source_title e source_lang não nulos — 1 linha fora).

Correção, sem inventar nada:
- source_title 'Al Hilal SFC' e source_revid 1384278934: OS MESMOS valores
  que o pipeline OpenFootball registrou para as outras 24 linhas de elenco
  do Al-Hilal 2026/27 e para a linha de club_seasons do clube. A revisão é
  posterior à transferência (revid 1.372.330.059 é de 31/08/2026; esta é
  1.384.278.934, portanto de depois disso — meses depois de Benzema chegar
  em 02/02/2026), então a página do clube nessa revisão lista o elenco
  atual com ele. A evidência da transferência em si continua sendo a
  Reuters (02/02/2026), registrada no relatório da carta.
- shirt_number 90: verificado em duas fontes independentes —
  Transfermarkt (squad Al-Hilal, #90 Karim Benzema, centre-forward) e
  SportPesa (Al Hilal squad 2026, #90 Karim Benzema, 38, France).
  Antes estava NULL (número não verificado na hora da criação).
- nationality_source continua 'reuters' e source_lang 'en'.

Uso: python3 fix_benzema_provenance.py [--apply]  (dry-run por padrão)
"""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REVID = 1384278934
TITLE = "Al Hilal SFC"
SHIRT = 90


def main(apply: bool):
    hist = sqlite3.connect(ROOT / "fd_history.sqlite")
    row = hist.execute(
        "SELECT id, shirt_number, source_title, source_revid FROM squads "
        "WHERE person_id='Q1912' AND club_id='Q73965' AND season='2026/27'"
    ).fetchone()
    assert row is not None, "linha de elenco do Benzema não encontrada"
    sid, old_shirt, old_title, old_revid = row
    siblings = hist.execute(
        "SELECT DISTINCT source_title, source_revid FROM squads "
        "WHERE club_id='Q73965' AND season='2026/27' AND person_id!='Q1912'"
    ).fetchall()
    report = {
        "squad_row_id": sid,
        "before": {"shirt_number": old_shirt, "source_title": old_title,
                   "source_revid": old_revid},
        "after": {"shirt_number": SHIRT, "source_title": TITLE,
                  "source_revid": REVID},
        "sibling_provenance": siblings,
        "applied": apply,
    }
    assert siblings == [(TITLE, REVID)], siblings
    assert old_revid is None, old_revid  # só corrige o NULL; não sobrescreve dado bom
    if apply:
        hist.execute(
            "UPDATE squads SET shirt_number=?, source_title=?, source_revid=? "
            "WHERE id=?", (SHIRT, TITLE, REVID, sid))
        hist.commit()
        report["provenance_null_rows_after"] = hist.execute(
            "SELECT count(*) FROM squads WHERE source_revid IS NULL "
            "OR source_title IS NULL OR source_lang IS NULL").fetchone()[0]
    hist.close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    rep = main(args.apply)
    if args.apply:
        (ROOT / "benzema_provenance_fix_report.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=2))
