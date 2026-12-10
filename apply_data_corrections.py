"""Aplica data_corrections.json em fd.sqlite (tabela people) e em
raw/people.csv (fonte Reep lida por build.py), para que um rebuild
reproduza os mesmos valores corrigidos. Idempotente: rodar de novo nao
muda nada. Uso: /tmp/venv-fd/bin/python apply_data_corrections.py"""
import csv
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
FIELD_MAP = {"birth_date": "date_of_birth", "nationality": "nationality"}


def main():
    corrections = json.loads((HERE / "data_corrections.json").read_text())
    db = sqlite3.connect(str(HERE / "fd.sqlite"))
    applied_db = 0
    for c in corrections["corrections"]:
        cur = db.execute(
            f"UPDATE people SET {c['field']}=? WHERE wikidata=? AND {c['field']}=?",
            (c["new"], c["wikidata"], c["old"]),
        )
        if cur.rowcount:
            applied_db += 1
            print(f"DB  {c['wikidata']} {c['name']}: {c['field']} {c['old']} -> {c['new']}")
        else:
            have = db.execute(
                f"SELECT {c['field']} FROM people WHERE wikidata=?", (c["wikidata"],)
            ).fetchone()
            print(f"DB  {c['wikidata']} {c['name']}: ja esta {have[0] if have else None} (nada a fazer)")
    db.commit()
    print(f"DB: {applied_db} correcao(oes) aplicada(s)")

    csv_path = HERE / "raw" / "people.csv"
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    by_qid = {c["wikidata"]: c for c in corrections["corrections"]}
    applied_csv = 0
    for row in rows:
        c = by_qid.get(row.get("key_wikidata"))
        if not c:
            continue
        col = FIELD_MAP[c["field"]]
        if row[col] == c["old"]:
            row[col] = c["new"]
            applied_csv += 1
            print(f"CSV {c['wikidata']} {c['name']}: {col} {c['old']} -> {c['new']}")
    if applied_csv:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows(rows)
    print(f"CSV: {applied_csv} correcao(oes) aplicada(s)")


if __name__ == "__main__":
    main()
