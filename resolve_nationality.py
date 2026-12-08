"""Resolve pending squad nationalities (round 9, 2026-12-08) with Wikidata
P27 (country of citizenship) as the arbitrator.

Rules (never guess; dual nationality stays pending):
- no_evidence: resolve only when Wikidata P27 normalises to exactly one
  code (via nation_codes.normalize_code; 'United Kingdom' -> None is
  ambiguous and stays pending).
- conflict_hist_vs_base / conflicting_other_seasons: resolve only when
  Wikidata P27 is a single code that agrees with one of the conflicting
  sides (history other-seasons codes or the Reep base code).
- Otherwise the person stays in nationality_pending.json with an
  updated reason (wikidata_no_p27 / wikidata_dual / wikidata_unmapped /
  wikidata_no_agreement).

Applies to fd_history.sqlite: fills NULL 2026/27 squad rows with the
decided code and nationality_source='wikidata'. Idempotent: a person
whose 2026/27 rows already have a nationality is skipped.

Evidence: wikidata_nationality_evidence.json (processed P27 per person).
Raw API responses are saved next to this script's logs in
../fd-cal5-work/wikidata_nat_raw.json (not pushed).
"""
import json, pathlib, sqlite3, sys, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from nation_codes import normalize_code

API = "https://www.wikidata.org/w/api.php"
UA = {"User-Agent": "FD-database-calibration/1.0 (personal project; contact: augustosergiobauru-lgtm)"}
RAW_PATH = ROOT.parent / "fd-cal5-work" / "wikidata_nat_raw.json"


def wbget(ids, props="claims|labels", languages="en"):
    params = {
        "action": "wbgetentities", "ids": "|".join(ids), "props": props,
        "languages": languages, "languagefallback": "1", "format": "json",
        "formatversion": "2",
    }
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


def main():
    pending = json.loads((ROOT / "nationality_pending.json").read_text(encoding="utf-8"))
    people = pending["people"]
    qids = [p["person_id"] for p in people]
    raw = {}
    for i in range(0, len(qids), 50):
        batch = qids[i:i + 50]
        data = wbget(batch)
        raw.update(data.get("entities", {}))
        print(f"fetched {len(batch)} entities ({i + len(batch)}/{len(qids)})")
        time.sleep(1)
    RAW_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")

    # Country QIDs -> English labels (second call, batched).
    country_qids = set()
    for ent in raw.values():
        for claim in (ent.get("claims") or {}).get("P27", []):
            try:
                country_qids.add(claim["mainsnak"]["datavalue"]["value"]["id"])
            except (KeyError, TypeError):
                pass
    labels = {}
    for i in range(0, len(country_qids), 50):
        batch = sorted(country_qids)[i:i + 50]
        data = wbget(batch, props="labels")
        for qid, ent in data.get("entities", {}).items():
            labels[qid] = (ent.get("labels") or {}).get("en", {}).get("value")
        time.sleep(1)

    evidence, resolved, still = [], [], []
    for p in people:
        ent = raw.get(p["person_id"], {})
        countries = []
        for claim in (ent.get("claims") or {}).get("P27", []):
            try:
                cq = claim["mainsnak"]["datavalue"]["value"]["id"]
            except (KeyError, TypeError):
                continue
            label = labels.get(cq)
            code = normalize_code(label) if label else None
            countries.append({"qid": cq, "label": label, "code": code})
        codes = {c["code"] for c in countries if c["code"]}
        evidence.append({"person_id": p["person_id"], "name": p["name"],
                         "reason_before": p["reason"], "p27": countries,
                         "codes": sorted(codes)})
        decision, new_reason = None, None
        if not countries:
            new_reason = "wikidata_no_p27"
        elif not codes:
            new_reason = "wikidata_unmapped"
        elif len(codes) > 1:
            new_reason = "wikidata_dual"
        else:
            code = next(iter(codes))
            if p["reason"] == "no_evidence":
                decision = code
            else:
                sides = set(p.get("other_seasons") or [])
                if p.get("reep_base"):
                    sides.add(p["reep_base"])
                if code in sides:
                    decision = code
                else:
                    new_reason = "wikidata_no_agreement"
        if decision:
            resolved.append({"person_id": p["person_id"], "name": p["name"],
                             "code": decision, "reason_before": p["reason"]})
        else:
            still.append({**p, "reason": new_reason or p["reason"],
                          "wikidata_codes": sorted(codes)})

    db = sqlite3.connect(ROOT / "fd_history.sqlite")
    applied = 0
    for r in resolved:
        cur = db.execute(
            "UPDATE squads SET nationality=?, nationality_source='wikidata' "
            "WHERE person_id=? AND season='2026/27' "
            "AND (nationality IS NULL OR trim(nationality)='')",
            (r["code"], r["person_id"]))
        applied += cur.rowcount
    db.commit()
    db.close()

    (ROOT / "wikidata_nationality_evidence.json").write_text(
        json.dumps({"resolved": resolved, "still_pending": still,
                    "evidence": evidence},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    by_reason = {}
    for p in still:
        by_reason[p["reason"]] = by_reason.get(p["reason"], 0) + 1
    (ROOT / "nationality_pending.json").write_text(
        json.dumps({"total": len(still), "by_reason": by_reason,
                    "people": [{k: v for k, v in p.items()
                                if k != "wikidata_codes"} | (
                        {"wikidata_codes": p["wikidata_codes"]}
                        if p.get("wikidata_codes") else {}) for p in still]},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"resolved={len(resolved)} squad rows updated={applied} "
          f"still_pending={len(still)} by_reason={by_reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
