"""Resolve unlinked history people (round 10, 2026-12-08) with Wikidata
P569 (date of birth) as the corroboration, using the same rule the
project already uses in enrich.py (step 2b) and in
history_link_evidence.json:

- history person's Wikidata P569 must be day-precision (precision 11)
  and equal the Reep base person's birth_date (a real YYYY-MM-DD);
- names must be exactly equal (history.people.name == catalog.people.name);
- exactly one base candidate may qualify (ambiguous names stay pending
  unless a single candidate's DOB matches);
- the base person's wikidata field must be NULL (or equal to the history
  QID) — a base person that already carries a different Wikidata QID is
  a duplicate-item case needing a Wikidata merge first, and is never
  linked here (same gate as enrich.py step 2b; all 121 existing evidence
  links have base wikidata NULL).

Deliberately NOT used: comparing the history QID's P569 with the
candidate QID's P569 (Wikidata-vs-Wikidata) — that is the duplicate-item
pattern flagged in the Chatzigiovanis review, so it stays pending.
The duplicate_qid_review case (Anastasios Chatzigiovanis) is never
linked here. The 714 no_base_name_match cases have no candidate at all
and stay pending (they need a name-variant source or manual review).

Applies directly to fd_history.sqlite (UPDATE people SET catalog_id,
link_source='dob_verified') and appends the links to
history_link_evidence.json so a future enrich.py rebuild reproduces
them. Idempotent: only rows with catalog_id IS NULL are updated.
Raw API responses: ../fd-cal5-work/wikidata_hist_raw.json (not pushed).
"""
import json, pathlib, re, sqlite3, sys, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
API = "https://www.wikidata.org/w/api.php"
UA = {"User-Agent": "FD-database-calibration/1.0 (personal project)"}
RAW_PATH = ROOT.parent / "fd-cal5-work" / "wikidata_hist_raw.json"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ELIGIBLE = {"name_match_but_not_corroborated", "dob_unknown",
            "dob_differs", "ambiguous_name"}


def wbget(ids):
    params = {"action": "wbgetentities", "ids": "|".join(ids),
              "props": "claims", "format": "json", "formatversion": "2"}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001 - retry transient failures
            if attempt == 2:
                raise
            print(f"  retry {attempt + 1} after {e}", file=sys.stderr)
            time.sleep(5)


def p569_day(ent):
    """Return the P569 date (YYYY-MM-DD) only at day precision, else None."""
    for claim in (ent.get("claims") or {}).get("P569", []):
        try:
            val = claim["mainsnak"]["datavalue"]["value"]
            if val.get("precision") == 11 and DATE_RE.match(val["time"][1:11]):
                return val["time"][1:11]
        except (KeyError, TypeError):
            continue
    return None


def main():
    pending = json.loads((ROOT / "history_unlinked_pending.json").read_text(encoding="utf-8"))
    people = [p for p in pending["people"] if p["reason"] in ELIGIBLE]
    qids = [p["history_id"] for p in people]
    raw = {}
    for i in range(0, len(qids), 50):
        batch = qids[i:i + 50]
        raw.update(wbget(batch).get("entities", {}))
        print(f"fetched {i + len(batch)}/{len(qids)}")
        time.sleep(1)
    RAW_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")

    db = sqlite3.connect(ROOT / "fd_history.sqlite")
    db.execute("ATTACH DATABASE ? AS base", (str(ROOT / "fd.sqlite"),))
    evidence = json.loads((ROOT / "history_link_evidence.json").read_text(encoding="utf-8"))
    linked, skipped = [], {}
    for p in people:
        dob = p569_day(raw.get(p["history_id"], {}))
        if not dob:
            skipped["no_day_precision_p569"] = skipped.get("no_day_precision_p569", 0) + 1
            continue
        hrow = db.execute("SELECT name FROM people WHERE id=?", (p["history_id"],)).fetchone()
        if not hrow:
            skipped["history_person_missing"] = skipped.get("history_person_missing", 0) + 1
            continue
        matches = []
        for cand in p.get("base_candidates", []):
            brow = db.execute(
                "SELECT name,birth_date,wikidata FROM base.people WHERE id=?", (cand,)).fetchone()
            if not brow:
                continue
            bname, bdob, bwiki = brow
            # Same gate as enrich.py step 2b: a base person that already
            # carries a Wikidata QID different from the history QID is a
            # duplicate-item case (needs a Wikidata merge first) and is
            # never linked here. All 121 existing evidence links have
            # base wikidata NULL.
            if bname == hrow[0] and bdob == dob and (bwiki is None or bwiki == p["history_id"]):
                matches.append((cand, bdob))
        if len(matches) != 1:
            key = "ambiguous_after_dob" if len(matches) > 1 else "dob_no_match"
            skipped[key] = skipped.get(key, 0) + 1
            continue
        cand, bdob = matches[0]
        cur = db.execute(
            "UPDATE people SET catalog_id=?, link_source='dob_verified' "
            "WHERE id=? AND catalog_id IS NULL", (cand, p["history_id"]))
        if cur.rowcount:
            linked.append({"history_id": p["history_id"], "catalog_id": cand,
                           "name": hrow[0], "birth_date": bdob,
                           "method": "dob_verified",
                           "evidence": "Reep birth_date == Wikidata P569 "
                                       "(day precision) for history QID; "
                                       "exact name match; single candidate"})
        else:
            skipped["already_linked"] = skipped.get("already_linked", 0) + 1
    evidence["links"].extend(linked)
    (ROOT / "history_link_evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    db.commit()
    linked_ids = {x["history_id"] for x in linked}
    remaining = [p for p in pending["people"] if p["history_id"] not in linked_ids]
    by_reason = {}
    for p in remaining:
        by_reason[p["reason"]] = by_reason.get(p["reason"], 0) + 1
    (ROOT / "history_unlinked_pending.json").write_text(
        json.dumps({"total": len(remaining), "by_reason": by_reason,
                    "people": remaining}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    db.close()
    print(f"linked={len(linked)} skipped={skipped} still_pending={len(remaining)} "
          f"by_reason={by_reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
