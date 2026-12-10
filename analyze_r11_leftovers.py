"""Analysis-only: inspect round-11 leftovers for any further safe link.

- ambiguous_after_dob: show qualified candidates + club/season overlap.
- dob_no_name_match: show DOB-mates that share a club+season (or
  position+nationality) with the history person -- a strong signal
  that would justify a manual review, not an automatic link.
Read-only: touches no DB, writes only stdout.
"""
import json
import pathlib
import re
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from resolve_history_links_r11 import (  # noqa: E402
    broad_position, canon_nation, norm_text, p569_day)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def main():
    raw = json.loads((ROOT.parent / "fd-cal5-work" / "wikidata_hist_r11_raw.json").read_text())
    pending = json.loads((ROOT / "history_unlinked_pending.json").read_text())
    # NOTE: pending list is the post-round-11 remainder.
    hdb = sqlite3.connect(ROOT / "fd_history.sqlite")
    hist = {}
    for pid, pos, nat, club, season in hdb.execute(
            "SELECT person_id,position,nationality,club_id,season FROM squads"):
        h = hist.setdefault(pid, {"positions": set(), "nations": set(), "club_seasons": set()})
        if pos:
            h["positions"].add(pos)
        if nat:
            h["nations"].add(nat)
        h["club_seasons"].add((club, season))
    hname = {r[0]: r[1] for r in hdb.execute("SELECT id,name FROM people")}
    hdb.close()

    bdb = sqlite3.connect(ROOT / "fd.sqlite")
    rdb = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    by_dob = {}
    for pid, name, full_name, bdob, nat, wiki in bdb.execute(
            "SELECT id,name,full_name,birth_date,nationality,wikidata FROM people "
            "WHERE birth_date IS NOT NULL AND trim(birth_date)!=''"):
        if not DATE_RE.match(bdob or ""):
            continue
        by_dob.setdefault(bdob, []).append({
            "id": pid, "name": name, "full_name": full_name, "nationality": nat,
            "wikidata": wiki, "name_norm": norm_text(name),
            "full_norm": norm_text(full_name) if full_name else "",
            "pos": None, "club_seasons": set()})
    by_id = {}
    for rows in by_dob.values():
        for r in rows:
            by_id[r["id"]] = r
    for pid, club, season, pos in rdb.execute(
            "SELECT person_id,club_id,season,position FROM versions"):
        r = by_id.get(pid)
        if r is None:
            continue
        r["club_seasons"].add((club, season))
        if r["pos"] is None:
            r["pos"] = broad_position(pos)
    for pid, pos in bdb.execute("SELECT person_id,position FROM players"):
        r = by_id.get(pid)
        if r is not None and r["pos"] is None:
            r["pos"] = broad_position(pos)
    bdb.close()
    rdb.close()

    report = json.loads((ROOT / "history_r11_report.json").read_text())
    print("=== round-11 skipped breakdown ===")
    print(report["skipped"])

    # Recompute ambiguous cases from the pre-apply report is not possible
    # (pending list no longer has them marked); instead recompute for all
    # remaining people: find those with >=2 qualified candidates.
    print("\n=== remaining people with >=2 qualified DOB+name candidates ===")
    n_amb = 0
    for p in pending["people"]:
        qid = p["history_id"]
        ent = raw.get(qid, {})
        dob = p569_day(ent)
        if not dob:
            continue
        h = hist.get(qid, {"positions": set(), "nations": set(), "club_seasons": set()})
        hpos = {broad_position(x) for x in h["positions"]} - {None}
        hnat = {canon_nation(x) for x in h["nations"]} - {None}
        hn = norm_text(p["name"])
        htoks = set(hn.split())
        aliases = set()
        for la in (ent.get("aliases") or {}).values():
            for a in la:
                aliases.add(norm_text(a.get("value", "")))
        aliases.discard("")
        qual = []
        for c in by_dob.get(dob, []):
            if c["wikidata"] is not None and c["wikidata"] != qid:
                continue
            tier = None
            if c["name_norm"] == hn or (c["full_norm"] and c["full_norm"] == hn):
                tier = 1
            elif c["name_norm"] in aliases or (c["full_norm"] and c["full_norm"] in aliases):
                tier = 2
            else:
                ctoks = set((c["full_norm"] or c["name_norm"]).split())
                if htoks and ctoks and (htoks <= ctoks or ctoks <= htoks):
                    tier = 3
            if tier is None:
                continue
            if c["pos"] and hpos and c["pos"] not in hpos:
                continue
            bnat = canon_nation(c["nationality"])
            if bnat and hnat and bnat not in hnat:
                continue
            overlap = sorted(h["club_seasons"] & c["club_seasons"])
            qual.append((tier, c["id"], c["name"], c["pos"], bnat, overlap))
        if len(qual) > 1:
            n_amb += 1
            print(f"{qid} {p['name']} dob={dob} hist_pos={sorted(hpos)} hist_nat={sorted(hnat)}")
            for q in qual:
                print(f"   tier={q[0]} base={q[1]} '{q[2]}' pos={q[3]} nat={q[4]} overlap={q[5]}")
    print(f"total ambiguous now: {n_amb}")

    print("\n=== dob_no_name_match with club+season overlap (manual-review candidates) ===")
    n_ov = 0
    for p in pending["people"]:
        qid = p["history_id"]
        ent = raw.get(qid, {})
        dob = p569_day(ent)
        if not dob:
            continue
        h = hist.get(qid, {"positions": set(), "nations": set(), "club_seasons": set()})
        hpos = {broad_position(x) for x in h["positions"]} - {None}
        hnat = {canon_nation(x) for x in h["nations"]} - {None}
        hn = norm_text(p["name"])
        for c in by_dob.get(dob, []):
            if c["wikidata"] is not None and c["wikidata"] != qid:
                continue
            overlap = sorted(h["club_seasons"] & c["club_seasons"])
            if not overlap:
                continue
            # name already known not to match (else it would have linked)
            bnat = canon_nation(c["nationality"])
            pos_ok = (not c["pos"] or not hpos or c["pos"] in hpos)
            nat_ok = (not bnat or not hnat or bnat in hnat)
            n_ov += 1
            print(f"{qid} '{p['name']}' dob={dob} hist_pos={sorted(hpos)} hist_nat={sorted(hnat)} "
                  f"vs base={c['id']} '{c['name']}' pos={c['pos']} nat={bnat} "
                  f"pos_ok={pos_ok} nat_ok={nat_ok} overlap={overlap}")
    print(f"total with club overlap: {n_ov}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
