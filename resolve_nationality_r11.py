"""Resolve the 2 pending 2026/27 squad nationalities (round 11, 2026-12-10).

Evidence gathered this round (Wikidata API + Wikipedia + club/official sources):

- Victor Sanchez (Q141306669) -> ESP (RESOLVED):
  Wikidata Q141306669: P19 Seville, P569 2002-05-21, no P27, sitelinks
  enwiki "Victor Sanchez (footballer, born 2002)" / eswiki
  "Victor Sanchez Morales". es.wikipedia: "Victor Sanchez Morales
  (Sevilla, Espana, 21 de mayo de 2002) ... es un futbolista espanol
  que juega como delantero centro en el Cordoba Club de Futbol, de la
  Segunda Division de Espana", dorsal 15, debut 16 Aug 2026.
  Cordoba CF official site (cordobacf.com, 2 Feb 2026) confirms the
  signing. History squad row matches exactly: Cordoba CF (Q10499),
  FW, shirt 15, 2026/27. Code ESP follows the squad-table convention
  (ESP is the code used for Spain in squads, 793 rows in 2026/27).

- Brooklyn Ezeh (Q106766052) -> STAYS PENDING (dual, uncapped):
  Wikidata P27 = Germany (Q183) + Nigeria (Q1033); P19 Hamburg;
  P569 2001-06-23. Born in Hamburg to Nigerian parents; Wikipedia lead
  calls him "a German professional footballer"; BeSoccer lists
  nationality Germany with Nigeria as "other nationality"; contemporary
  reporting (soccernet.ng, Jun 2023) says he was "yet to represent
  either Nation on any level internationally". Reep base says NGA,
  history other-season rows say GER. No senior or youth cap for either
  nation found, so there is no sporting nationality to choose: the
  dual-uncapped rule from round 9 still applies. NOT guessed.

Applies to fd_history.sqlite only: fills the NULL 2026/27 squad row
for Victor Sanchez with 'ESP' and nationality_source='wikidata'.
Idempotent. Updates wikidata_nationality_evidence.json and
nationality_pending.json.
"""
import json
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent

EVIDENCE = {
    "person_id": "Q141306669",
    "name": "Víctor Sánchez",
    "code": "ESP",
    "method": "wikidata_p19_p569_plus_wikipedia_and_club",
    "evidence": (
        "Wikidata Q141306669: P19 Seville, P569 2002-05-21, sitelinks "
        "enwiki 'Víctor Sánchez (footballer, born 2002)' / eswiki "
        "'Victor Sánchez Morales'. es.wikipedia: 'Víctor Sánchez Morales "
        "(Sevilla, España, 21 de mayo de 2002) ... es un futbolista "
        "español que juega como delantero centro en el Córdoba Club de "
        "Fútbol, de la Segunda División de España', dorsal 15. Córdoba "
        "CF official site (cordobacf.com, 2 Feb 2026) confirms the "
        "signing. History squad row matches exactly: Córdoba CF "
        "(Q10499), FW, shirt 15, 2026/27."
    ),
}

EZEH_NOTE = (
    "dual confirmada (Wikidata P27 DEU+NGA), sem selecao (uncapped); "
    "nao ha nacionalidade esportiva para escolher. "
    "Round 11 (2026-12-10) re-checked: born Hamburg (P19), Wikipedia "
    "lead 'German professional footballer', BeSoccer primary nationality "
    "Germany / other Nigeria, soccernet.ng Jun 2023 'yet to represent "
    "either Nation on any level internationally'; Reep base NGA vs "
    "history other-season rows GER. No cap for either nation found, "
    "so the dual-uncapped rule still applies; not guessed."
)


def main():
    db = sqlite3.connect(ROOT / "fd_history.sqlite")
    cur = db.execute(
        "UPDATE squads SET nationality=?, nationality_source='wikidata' "
        "WHERE person_id=? AND season='2026/27' "
        "AND (nationality IS NULL OR trim(nationality)='')",
        (EVIDENCE["code"], EVIDENCE["person_id"]),
    )
    updated = cur.rowcount
    db.commit()
    db.close()
    print(f"squad rows updated={updated}")

    ev_path = ROOT / "wikidata_nationality_evidence.json"
    ev = json.loads(ev_path.read_text(encoding="utf-8"))
    ev.setdefault("resolved", [])
    if not any(r.get("person_id") == EVIDENCE["person_id"] for r in ev["resolved"]):
        ev["resolved"].append(EVIDENCE)
    still = []
    for p in ev.get("still_pending", []):
        if p.get("person_id") == "Q106766052":
            p = {**p, "note": EZEH_NOTE}
        still.append(p)
    ev["still_pending"] = still
    ev["evidence"] = ev.get("evidence", []) + [EVIDENCE]
    ev_path.write_text(json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")

    pending_path = ROOT / "nationality_pending.json"
    pending = json.loads(pending_path.read_text(encoding="utf-8"))
    people = []
    for p in pending["people"]:
        if p.get("person_id") == EVIDENCE["person_id"]:
            continue
        if p.get("person_id") == "Q106766052":
            p = {**p, "note": EZEH_NOTE}
        people.append(p)
    by_reason = {}
    for p in people:
        by_reason[p["reason"]] = by_reason.get(p["reason"], 0) + 1
    pending_path.write_text(
        json.dumps({"total": len(people), "by_reason": by_reason, "people": people},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"resolved Victor Sanchez -> ESP; still_pending={len(people)} by_reason={by_reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
