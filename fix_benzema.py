"""Correção Benzema/Adeyemi (2026-12-10) — erro de identidade no fd.sqlite.

O QUE ERA O ERRO
---------------
- Q56424307 estava gravado em fd.sqlite people como "Karim Benzema".
  Na verdade Q56424307 é KARIM ADEYEMI (Wikidata label "Karim Adeyemi",
  DOB 2002-01-18, alemão). O nome errado veio da fonte Reep (só o
  primeiro nome "Karim" coincide com o Benzema de verdade).
- O clube estava CERTO: Adeyemi foi vendido do Borussia Dortmund para o
  FC Barcelona em 24/07/2026 por 22M EUR, contrato até 2031 (Reuters).
  A versão 2026/27 em Barcelona (OVR 81, FC26-calibrated, fc_id 251852)
  é do Adeyemi, não do Benzema.
- A linha de performance (16 jogos, 2 gols) também estava CERTA:
  FBref Barcelona Standard Stats 2026-27 mostra Karim Adeyemi com
  16 MP, 2 gols e 3 assistências. O grupo A tinha marcado "no_evidence"
  por engano. Aqui ela é marcada como verificada, com assistências=3.
- O Benzema de verdade é Q1912 (DOB 1987-12-19, França). Ele NÃO tem
  versão em 2025/26 nem 2026/27 no catálogo: jogou no Al-Ittihad até
  02/02/2026, quando rescindiu e foi para o Al-Hilal (contrato de 1,5
  ano, até fim da temporada 2026/27). FC27 o traz no Al Hilal com
  OVR 82 (raw/fc27_full_players.csv, snapshot 12-09-2026). Incluir a
  carta dele em 2026/27 é trabalho novo (nova versão + calibração) e
  NÃO foi feito aqui — fica registrado como pendência.

OUTRAS CORREÇÕES DE IDENTIDADE (mesma checagem nas 102 linhas sem
verificação de 2026/27, nomes conferidos no Wikidata):
- Q119454675 "Jostin Banegas" -> "Manuel Ángel" (Wikidata label,
  DOB 2004-03-15, Espanha; fd.sqlite tinha nome e DOB certos, só o
  nome estava errado).
- Q112570858 "Noel Aseko" -> "Noël Aséko" (Wikidata label).
- 4 pessoas existiam em versions/history mas NÃO em fd.sqlite people:
  Q140685654 Albert Millgramm (2004-11-12, Alemanha),
  Q139571248 Raphael Canut (2009-03-31, Dinamarca),
  Q140311510 Oscar Fryer (2006-04-16, Austrália),
  Q140607859 Mohamed Iyadh Riahi (2005-12-21, Tunísia).
  Linhas people + players criadas com source_id 'reep'.
- Os outros 15 nomes divergentes entre fd.sqlite e fd_history nas 102
  linhas NÃO foram alterados: o Wikidata concorda com o fd.sqlite
  (ex.: Darío Yutronic, Lamine Dabo, João Victor Tornich); o nome do
  histórico é só o nome curto/apelido da página da Wikipedia.
- Nenhum outro caso de jogador no clube errado foi encontrado nas 102
  linhas. O restante segue sem verificação porque o jogador não aparece
  na tabela do FBref do clube (reservas, 0 jogos, ou fora do elenco).

Uso: python3 fix_benzema.py [--apply]  (dry-run por padrão)
"""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FBREF_BARCA = "https://fbref.com/en/squads/206d90db/Barcelona-Stats"

NAME_FIXES = [
    # (person_id, nome_correto, full_name, evidência)
    ("Q56424307", "Karim Adeyemi", "Karim-David Adeyemi",
     "Wikidata Q56424307 label 'Karim Adeyemi', DOB 2002-01-18, German; "
     "transferência Dortmund->Barcelona 24/07/2026 Reuters"),
    ("Q119454675", "Manuel Ángel", None,
     "Wikidata Q119454675 label 'Manuel Ángel', DOB 2004-03-15, Spain"),
    ("Q112570858", "Noël Aséko", None,
     "Wikidata Q112570858 label 'Noël Aséko', DOB 2005-11-22, Equatorial Guinea"),
]

MISSING_PEOPLE = [
    # (person_id, name, birth_date, nationality, players.position)
    ("Q140685654", "Albert Millgramm", "2004-11-12", "Germany", "FW"),
    ("Q139571248", "Raphael Canut", "2009-03-31", "Denmark", "DF"),
    ("Q140311510", "Oscar Fryer", "2006-04-16", "Australia", "FW"),
    ("Q140607859", "Mohamed Iyadh Riahi", "2005-12-21", "Tunisia", "DF"),
]


def main(apply: bool):
    report = {"name_fixes": [], "missing_people_added": [],
              "performance_verified": [], "unchanged": {}}

    base = sqlite3.connect(ROOT / "fd.sqlite")
    for pid, name, full, ev in NAME_FIXES:
        old = base.execute(
            "SELECT name FROM people WHERE id=?", (pid,)).fetchone()
        report["name_fixes"].append(
            {"person_id": pid, "old_name": old[0] if old else None,
             "new_name": name, "evidence": ev})
        if apply:
            base.execute(
                "UPDATE people SET name=?, full_name=? WHERE id=?",
                (name, full, pid))
    for pid, name, dob, nat, pos in MISSING_PEOPLE:
        exists = base.execute(
            "SELECT 1 FROM people WHERE id=?", (pid,)).fetchone()
        report["missing_people_added"].append(
            {"person_id": pid, "name": name, "birth_date": dob,
             "nationality": nat, "position": pos,
             "already_existed": bool(exists)})
        if apply and not exists:
            base.execute(
                "INSERT INTO people(id, wikidata, name, full_name, birth_date,"
                " nationality, height_cm, source_id) VALUES (?,?,?,?,?,?,NULL,'reep')",
                (pid, pid, name, None, dob, nat))
            base.execute(
                "INSERT INTO players(person_id, position) VALUES (?,?)",
                (pid, pos))
    if apply:
        base.commit()
    report["unchanged"]["fd_people_count"] = base.execute(
        "SELECT count(*) FROM people").fetchone()[0]
    report["unchanged"]["fd_players_count"] = base.execute(
        "SELECT count(*) FROM players").fetchone()[0]
    base.close()

    perf = sqlite3.connect(ROOT / "fd_performance.sqlite")
    row = perf.execute(
        "SELECT apps, goals, assists, confidence FROM evidence "
        "WHERE version_id='cd650cafb4c6311144f1947b'").fetchone()
    report["performance_verified"].append({
        "version_id": "cd650cafb4c6311144f1947b",
        "person_id": "Q56424307", "player": "Karim Adeyemi",
        "club": "FC Barcelona", "season": "2026/27",
        "before": {"apps": row[0], "goals": row[1], "assists": row[2],
                   "confidence": row[3]},
        "after": {"apps": 16, "goals": 2, "assists": 3,
                  "confidence": "verified"},
        "source": FBREF_BARCA,
        "note": "FBref Standard Stats 2026-2027 Barcelona: Adeyemi 16 MP, "
                "6 starts, 621 min, 2 Gls, 3 Ast. O grupo A tinha marcado "
                "no_evidence por engano."})
    if apply:
        perf.execute(
            "UPDATE evidence SET apps=16, goals=2, assists=3, "
            "confidence='verified', verified_source=?, verified_at='2026-12-10' "
            "WHERE version_id='cd650cafb4c6311144f1947b'", (FBREF_BARCA,))
        perf.commit()
    report["unchanged"]["perf_unverified_2026_27"] = perf.execute(
        "SELECT count(*) FROM evidence WHERE season='2026/27' "
        "AND confidence='unverified_source'").fetchone()[0]
    report["unchanged"]["perf_verified_2026_27"] = perf.execute(
        "SELECT count(*) FROM evidence WHERE season='2026/27' "
        "AND confidence='verified'").fetchone()[0]
    perf.close()

    if apply:
        manifest = json.loads(
            (ROOT / "performance_verification.json").read_text())
        for r in manifest["rows"]:
            if r.get("version_id") == "cd650cafb4c6311144f1947b":
                r["verdict"] = "verified"
                r["apps"] = 16
                r["goals"] = 2
                r["assists"] = 3
                r["note"] = ("Nome corrigido: Karim Adeyemi (não Benzema). "
                             "FBref confirma 16 MP, 2 gols, 3 assistências.")
        st = manifest["stats"]
        st["verified"] += 1
        st["no_evidence"] -= 1
        st["assists_filled"] += 1
        st["remaining_unverified_2026_27"] -= 1
        st["verified_2026_27"] += 1
        (ROOT / "performance_verification.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2))
        report["manifest_updated"] = True

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    rep = main(args.apply)
    if args.apply:
        (ROOT / "benzema_fix_report.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=2))
