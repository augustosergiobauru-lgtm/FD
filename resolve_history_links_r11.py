"""Resolve unlinked history people (round 11, 2026-12-10).

Extends round 10 (resolve_history_links.py), which only checked the
listed base_candidates with exact-name + Wikidata P569. Round 11 adds:

- DOB-indexed search over ALL base people (not just listed candidates),
  so name-variant cases (mononyms, accent differences, full vs short
  names) can be found;
- accent-normalized name equality, Wikidata alias matches, and
  token-subset name matches (e.g. history "Cribari" vs base
  "Emerson Cribari"), all still gated on exact DOB equality;
- position / nationality non-conflict checks (a candidate whose broad
  position or nationality clearly conflicts is rejected);
- club+season overlap (base fd_ratings versions vs history squads)
  recorded as supporting evidence when present.

Hard rules (same as round 10, never relaxed):
- a link REQUIRES history QID P569 at day precision == base birth_date;
- exactly one qualifying base candidate (ambiguous stays pending);
- base wikidata must be NULL or == history QID (a base row carrying a
  different QID is a duplicate-item case, never linked here);
- the duplicate_qid_review case (Anastasios Chatzigiovanis,
  Q140224155) is NEVER linked;
- dob_differs cases are not linked to the differing candidate (a
  different DOB means a different person); a dob_differs person can
  only link to a DIFFERENT base row found by the DOB index;
- dob_unknown (base birth_date NULL) cannot be DOB-verified and stays
  pending unless a different base row matches by DOB.
- AMBIGUOUS TIE-BREAK (round 11b): when several qualified candidates
  share the SAME normalized name and the SAME DOB, they are duplicate
  base rows for one person (one data-bearing row + bare stubs), not
  different people. The link goes to the single candidate that
  strictly dominates: matching position/nationality corroboration, or
  (failing that) the only row carrying any data while the others are
  bare stubs. A tie on the top score stays ambiguous. The duplicate-row
  situation is recorded in the evidence string.

Links use link_source='dob_verified' (the only value test_history.py
allows besides NULL) and are appended to history_link_evidence.json.

Usage: python3 resolve_history_links_r11.py [--apply] [--refetch]
Default is dry-run: computes matches, writes history_r11_report.json,
changes nothing. --apply performs the DB updates and rewrites
history_unlinked_pending.json. --refetch re-downloads Wikidata raw
data (default reuses ../fd-cal5-work/wikidata_hist_r11_raw.json).
"""
import json
import pathlib
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
API = "https://www.wikidata.org/w/api.php"
UA = {"User-Agent": "FD-database-calibration/1.0 (personal project)"}
RAW_PATH = ROOT.parent / "fd-cal5-work" / "wikidata_hist_r11_raw.json"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
QID_RE = re.compile(r"^Q\d+$")

NEVER_LINK = {"Q140224155"}  # Anastasios Chatzigiovanis, duplicate QID

# FIFA trigram -> canonical country key (lowercase English name).
FIFA = {
    "ALB": "albania", "ALG": "algeria", "AND": "andorra", "ANG": "angola",
    "ARG": "argentina", "ARM": "armenia", "ARU": "aruba", "ASA": "american samoa",
    "ATG": "antigua and barbuda", "AUS": "australia", "AUT": "austria",
    "AZE": "azerbaijan", "BAH": "bahamas", "BHR": "bahrain", "BAN": "bangladesh",
    "BRB": "barbados", "BLR": "belarus", "BEL": "belgium", "BLZ": "belize",
    "BEN": "benin", "BER": "bermuda", "BHU": "bhutan", "BOL": "bolivia",
    "BIH": "bosnia and herzegovina", "BOT": "botswana", "BRA": "brazil",
    "BRU": "brunei", "BUL": "bulgaria", "BFA": "burkina faso", "BDI": "burundi",
    "CAM": "cambodia", "CMR": "cameroon", "CAN": "canada", "CPV": "cape verde",
    "CAY": "cayman islands", "CTA": "central african republic", "CHA": "chad",
    "CHI": "chile", "CHN": "china", "COL": "colombia", "COM": "comoros",
    "CGO": "congo", "COD": "dr congo", "COK": "cook islands", "CRC": "costa rica",
    "CRO": "croatia", "CUB": "cuba", "CUW": "curacao", "CYP": "cyprus",
    "CZE": "czech republic", "DEN": "denmark", "DJI": "djibouti",
    "DMA": "dominica", "DOM": "dominican republic", "ECU": "ecuador",
    "EGY": "egypt", "SLV": "el salvador", "ENG": "england", "EQG": "equatorial guinea",
    "ERI": "eritrea", "EST": "estonia", "SWZ": "eswatini", "ETH": "ethiopia",
    "FRO": "faroe islands", "FIJ": "fiji", "FIN": "finland", "FRA": "france",
    "GAB": "gabon", "GAM": "gambia", "GEO": "georgia", "GER": "germany",
    "DEU": "germany", "GHA": "ghana", "GIB": "gibraltar", "GRE": "greece",
    "GRN": "grenada", "GUM": "guam", "GUA": "guatemala", "GUI": "guinea",
    "GNB": "guinea-bissau", "GUY": "guyana", "HAI": "haiti", "HON": "honduras",
    "HKG": "hong kong", "HUN": "hungary", "ISL": "iceland", "IND": "india",
    "IDN": "indonesia", "IRN": "iran", "IRQ": "iraq", "IRL": "ireland",
    "ISR": "israel", "ITA": "italy", "CIV": "ivory coast", "JAM": "jamaica",
    "JPN": "japan", "JOR": "jordan", "KAZ": "kazakhstan", "KEN": "kenya",
    "KIR": "kiribati", "PRK": "north korea", "KOR": "south korea",
    "KOS": "kosovo", "KUW": "kuwait", "KGZ": "kyrgyzstan", "LAO": "laos",
    "LVA": "latvia", "LIB": "lebanon", "LES": "lesotho", "LBR": "liberia",
    "LBY": "libya", "LIE": "liechtenstein", "LTU": "lithuania",
    "LUX": "luxembourg", "MAC": "macao", "MAD": "madagascar", "MWI": "malawi",
    "MAS": "malaysia", "MDV": "maldives", "MLI": "mali", "MLT": "malta",
    "MTN": "mauritania", "MRI": "mauritius", "MEX": "mexico", "MDA": "moldova",
    "MNG": "mongolia", "MNE": "montenegro", "MSR": "montserrat",
    "MAR": "morocco", "MOZ": "mozambique", "MYA": "myanmar", "NAM": "namibia",
    "NEP": "nepal", "NED": "netherlands", "NCL": "new caledonia",
    "NZL": "new zealand", "NCA": "nicaragua", "NIG": "niger", "NGA": "nigeria",
    "NIR": "northern ireland", "MKD": "north macedonia", "NOR": "norway",
    "OMA": "oman", "PAK": "pakistan", "PLE": "palestine", "PAN": "panama",
    "PNG": "papua new guinea", "PAR": "paraguay", "PER": "peru",
    "PHI": "philippines", "POL": "poland", "POR": "portugal",
    "PUR": "puerto rico", "QAT": "qatar", "ROU": "romania", "RUS": "russia",
    "RWA": "rwanda", "SKN": "saint kitts and nevis", "LCA": "saint lucia",
    "SAM": "samoa", "SMR": "san marino", "STP": "sao tome and principe",
    "KSA": "saudi arabia", "SCO": "scotland", "SEN": "senegal",
    "SRB": "serbia", "SEY": "seychelles", "SLE": "sierra leone",
    "SIN": "singapore", "SVK": "slovakia", "SVN": "slovenia",
    "SOL": "solomon islands", "SOM": "somalia", "RSA": "south africa",
    "SSD": "south sudan", "ESP": "spain", "SRI": "sri lanka", "SDN": "sudan",
    "SUR": "suriname", "SWE": "sweden", "CHE": "switzerland", "SYR": "syria",
    "TAH": "tahiti", "TPE": "chinese taipei", "TJK": "tajikistan",
    "TAN": "tanzania", "THA": "thailand", "TLS": "timor-leste", "TOG": "togo",
    "TGA": "tonga", "TRI": "trinidad and tobago", "TUN": "tunisia",
    "TUR": "turkey", "TKM": "turkmenistan", "TCA": "turks and caicos islands",
    "TUV": "tuvalu", "UGA": "uganda", "UKR": "ukraine", "UAE": "united arab emirates",
    "USA": "united states", "URU": "uruguay", "UZB": "uzbekistan",
    "VAN": "vanuatu", "VEN": "venezuela", "VIE": "vietnam",
    "VGB": "british virgin islands", "VIR": "us virgin islands",
    "WAL": "wales", "YEM": "yemen", "ZAM": "zambia", "ZIM": "zimbabwe",
    "SCO": "scotland", "HOL": "netherlands", "FRG": "germany",
    "GDR": "german democratic republic", "URS": "soviet union",
    "YUG": "yugoslavia", "TCH": "czechoslovakia",
}
NAME_ALIAS = {
    "kingdom of the netherlands": "netherlands",
    "nederland": "netherlands",
    "belgie": "belgium",
    "belgique": "belgium",
    "united kingdom of great britain and ireland": "united kingdom",
    "united kingdom": "united kingdom",
    "great britain": "united kingdom",
    "united states of america": "united states",
    "peoples republic of china": "china",
    "republic of china": "china",
    "korea republic": "south korea",
    "korea dpr": "north korea",
    "czechia": "czech republic",
    "republic of ireland": "ireland",
    "england": "england",
    "vlag van nederland": "netherlands",
    "vlag van belgie": "belgium",
}


def norm_text(s):
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.casefold()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def canon_nation(raw):
    if not raw:
        return None
    v = raw.strip()
    if re.fullmatch(r"[A-Z]{3}", v):
        return FIFA.get(v)
    key = norm_text(v)
    key = re.sub(r"^(kingdom of|republic of|peoples republic of)\s+", "", key)
    return NAME_ALIAS.get(key, key or None)


GK_TOK = {"goalkeeper", "goaltender", "portero", "keeper", "arquer", "torwart"}
DF_TOK = {"defender", "back", "libero", "stopper", "sweeper", "defensa",
          "defensor", "defence", "defense"}
MF_TOK = {"midfielder", "midfield", "half", "playmaker", "medio", "volante"}
FW_TOK = {"forward", "striker", "attacker", "winger", "wing", "delantero",
          "delantero centro", "centroavante", "atacante"}


def broad_position(pos):
    if not pos:
        return None
    p = (pos or "").strip().upper()
    if p in ("GK", "DF", "MF", "FW"):
        return p
    toks = set(norm_text(pos).split())
    if toks & GK_TOK:
        return "GK"
    if toks & DF_TOK:
        return "DF"
    if toks & MF_TOK:
        return "MF"
    if toks & FW_TOK:
        return "FW"
    return None


def disambiguate_duplicates(qualified, hpos, hnat):
    """Tie-break for duplicate base rows: all qualified candidates share
    the same normalized name and DOB. Returns the winning candidate
    dict, or None if the tie cannot be broken safely.

    Score: +2 position matches history squads, +2 nationality matches,
    +1 per filled field (nationality, height, full_name). Link only if
    the top score is unique AND the winner either corroborates
    (pos/nat match) or is the only row carrying any data while the
    others are bare stubs.
    """
    names = {c["name_norm"] for _, c in qualified}
    if len(names) != 1:
        return None

    def data_fields(c):
        n = 0
        if c["nationality"]:
            n += 1
        if c.get("height"):
            n += 1
        if c["full_norm"]:
            n += 1
        if c["club_seasons"]:
            n += 1
        return n

    scored = []
    for tier, c in qualified:
        s = 0
        corroborates = False
        if c["pos"] and hpos and c["pos"] in hpos:
            s += 2
            corroborates = True
        bnat = canon_nation(c["nationality"])
        if bnat and hnat and bnat in hnat:
            s += 2
            corroborates = True
        s += data_fields(c)
        scored.append((s, corroborates, data_fields(c), c))
    scored.sort(key=lambda t: t[0], reverse=True)
    top = scored[0]
    if len(scored) > 1 and scored[1][0] == top[0]:
        return None
    if top[1]:
        return top[3]
    if top[2] > 0 and all(s[2] == 0 for s in scored[1:]):
        return top[3]
    return None


def wbget(ids):
    params = {"action": "wbgetentities", "ids": "|".join(ids),
              "props": "claims|labels|aliases", "languages": "en|de|es|fr|pt|it|nl",
              "format": "json", "formatversion": "2"}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                raise
            print(f"  retry {attempt + 1} after {e}", file=sys.stderr)
            time.sleep(5)


def p569_day(ent):
    for claim in (ent.get("claims") or {}).get("P569", []):
        try:
            val = claim["mainsnak"]["datavalue"]["value"]
            if val.get("precision") == 11 and DATE_RE.match(val["time"][1:11]):
                return val["time"][1:11]
        except (KeyError, TypeError):
            continue
    return None


def fetch_raw(qids, refetch):
    if RAW_PATH.exists() and not refetch:
        print(f"reusing raw {RAW_PATH}")
        return json.loads(RAW_PATH.read_text(encoding="utf-8"))
    raw = {}
    for i in range(0, len(qids), 50):
        batch = qids[i:i + 50]
        raw.update(wbget(batch).get("entities", {}))
        print(f"fetched {i + len(batch)}/{len(qids)}")
        time.sleep(1)
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    RAW_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    return raw


def main():
    apply = "--apply" in sys.argv
    refetch = "--refetch" in sys.argv
    pending = json.loads((ROOT / "history_unlinked_pending.json").read_text(encoding="utf-8"))
    listed = {p["history_id"]: p for p in pending["people"]}

    hdb = sqlite3.connect(ROOT / "fd_history.sqlite")
    unlinked = [r[0] for r in hdb.execute(
        "SELECT id FROM people WHERE catalog_id IS NULL ORDER BY id").fetchall()]
    extra = [qid for qid in unlinked if qid not in listed]
    print(f"unlinked in db={len(unlinked)} listed={len(listed)} extra={len(extra)}: {extra}")

    work = [qid for qid in unlinked if qid not in NEVER_LINK and QID_RE.match(qid)]
    non_qid = [qid for qid in unlinked if not QID_RE.match(qid)]
    print(f"work set={len(work)} skipped never-link={len(unlinked) - len(work) - len(non_qid)} non-qid={non_qid}")

    raw = fetch_raw(work, refetch)

    # ---- base indexes ----
    bdb = sqlite3.connect(ROOT / "fd.sqlite")
    rdb = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    by_dob = {}
    for pid, name, full_name, bdob, nat, wiki, height in bdb.execute(
            "SELECT id,name,full_name,birth_date,nationality,wikidata,height_cm FROM people "
            "WHERE birth_date IS NOT NULL AND trim(birth_date)!=''"):
        if not DATE_RE.match(bdob or ""):
            continue
        by_dob.setdefault(bdob, []).append({
            "id": pid, "name": name, "full_name": full_name, "nationality": nat,
            "wikidata": wiki, "height": height, "name_norm": norm_text(name),
            "full_norm": norm_text(full_name) if full_name else "",
            "pos": None, "club_seasons": set()})
    # attach positions/club-seasons to the dob-indexed rows via a lookup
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
    # fallback position from players.position free text
    for pid, pos in bdb.execute("SELECT person_id,position FROM players"):
        r = by_id.get(pid)
        if r is not None and r["pos"] is None:
            r["pos"] = broad_position(pos)
    bdb.close()
    rdb.close()

    # ---- history squads per person ----
    hist = {}
    for pid, pos, nat, club, season in hdb.execute(
            "SELECT person_id,position,nationality,club_id,season FROM squads"):
        h = hist.setdefault(pid, {"positions": set(), "nations": set(), "club_seasons": set()})
        if pos:
            h["positions"].add(pos)
        if nat:
            h["nations"].add(nat)
        h["club_seasons"].add((club, season))
    hdb.close()

    linked, skipped, shared = [], {}, []
    claimed_base = {}
    remaining = []
    for p in pending["people"]:
        if p["history_id"] in NEVER_LINK:
            remaining.append(p)
            skipped["duplicate_qid_review"] = skipped.get("duplicate_qid_review", 0) + 1
            continue
        ent = raw.get(p["history_id"], {})
        dob = p569_day(ent)
        hname = p["name"]
        hname_norm = norm_text(hname)
        hname_toks = set(hname_norm.split())
        aliases = set()
        for lang_alias in (ent.get("aliases") or {}).values():
            for a in lang_alias:
                aliases.add(norm_text(a.get("value", "")))
        aliases.discard("")
        if not dob:
            remaining.append(p)
            skipped["no_day_precision_p569"] = skipped.get("no_day_precision_p569", 0) + 1
            continue
        cands = by_dob.get(dob, [])
        if not cands:
            remaining.append(p)
            skipped["no_base_person_with_dob"] = skipped.get("no_base_person_with_dob", 0) + 1
            continue
        h = hist.get(p["history_id"], {"positions": set(), "nations": set(), "club_seasons": set()})
        hpos = {broad_position(x) for x in h["positions"]} - {None}
        hnat = {canon_nation(x) for x in h["nations"]} - {None}
        qualified = []
        for c in cands:
            if c["wikidata"] is not None and c["wikidata"] != p["history_id"]:
                continue
            tier = None
            if c["name_norm"] == hname_norm or (c["full_norm"] and c["full_norm"] == hname_norm):
                tier = 1
            elif c["name_norm"] in aliases or (c["full_norm"] and c["full_norm"] in aliases):
                tier = 2
            else:
                ctoks = set((c["full_norm"] or c["name_norm"]).split())
                if hname_toks and ctoks and (hname_toks <= ctoks or ctoks <= hname_toks):
                    tier = 3
            if tier is None:
                continue
            # non-conflict checks (reject only on clear conflict)
            if c["pos"] and hpos and c["pos"] not in hpos:
                continue
            bnat = canon_nation(c["nationality"])
            if bnat and hnat and bnat not in hnat:
                continue
            qualified.append((tier, c))
        qualified.sort(key=lambda t: t[0])
        dup_note = ""
        if len(qualified) > 1:
            winner = disambiguate_duplicates(qualified, hpos, hnat)
            if winner is not None:
                tier = min(t[0] for t in qualified if t[1] is winner)
                qualified = [(tier, winner)]
                dup_note = ("duplicate base rows share name+DOB; linked the "
                            "data-bearing row (see disambiguate_duplicates)")
            else:
                remaining.append(p)
                skipped["ambiguous_after_dob"] = skipped.get("ambiguous_after_dob", 0) + 1
                continue
        if len(qualified) != 1:
            remaining.append(p)
            key = "ambiguous_after_dob" if len(qualified) > 1 else "dob_no_name_match"
            skipped[key] = skipped.get(key, 0) + 1
            continue
        tier, c = qualified[0]
        overlap = sorted(h["club_seasons"] & c["club_seasons"])
        ev_bits = [
            f"Reep birth_date {dob} == Wikidata P569 (day precision) for history QID",
            f"name tier {tier} (history '{hname}' vs base '{c['name']}')",
        ]
        if c["pos"] and hpos:
            ev_bits.append(f"position {c['pos']} matches history squads")
        if canon_nation(c["nationality"]) and hnat:
            ev_bits.append(f"nationality {canon_nation(c['nationality'])} matches history squads")
        if overlap:
            ev_bits.append(f"club+season overlap: {overlap}")
        if dup_note:
            ev_bits.append(dup_note)
        rec = {"history_id": p["history_id"], "catalog_id": c["id"], "name": hname,
               "birth_date": dob, "method": "dob_verified",
               "evidence": "; ".join(ev_bits)}
        if c["id"] in claimed_base:
            rec["shared_base_with"] = claimed_base[c["id"]]
            shared.append(rec)
        claimed_base[c["id"]] = p["history_id"]
        linked.append(rec)

    # the 6 extra unlinked people not in the curated list: resolve the same way
    for qid in extra:
        if qid in NEVER_LINK or not QID_RE.match(qid):
            continue
        hrow_name = None
        hdb2 = sqlite3.connect(ROOT / "fd_history.sqlite")
        row = hdb2.execute("SELECT name FROM people WHERE id=?", (qid,)).fetchone()
        hdb2.close()
        hname = row[0] if row else qid
        ent = raw.get(qid, {})
        dob = p569_day(ent)
        if not dob:
            remaining.append({"history_id": qid, "name": hname,
                              "reason": "not_in_curated_list_no_p569", "base_candidates": []})
            skipped["extra_no_day_precision_p569"] = skipped.get("extra_no_day_precision_p569", 0) + 1
            continue
        hname_norm = norm_text(hname)
        hname_toks = set(hname_norm.split())
        aliases = set()
        for lang_alias in (ent.get("aliases") or {}).values():
            for a in lang_alias:
                aliases.add(norm_text(a.get("value", "")))
        aliases.discard("")
        h = hist.get(qid, {"positions": set(), "nations": set(), "club_seasons": set()})
        hpos = {broad_position(x) for x in h["positions"]} - {None}
        hnat = {canon_nation(x) for x in h["nations"]} - {None}
        qualified = []
        for c in by_dob.get(dob, []):
            if c["wikidata"] is not None and c["wikidata"] != qid:
                continue
            tier = None
            if c["name_norm"] == hname_norm or (c["full_norm"] and c["full_norm"] == hname_norm):
                tier = 1
            elif c["name_norm"] in aliases or (c["full_norm"] and c["full_norm"] in aliases):
                tier = 2
            else:
                ctoks = set((c["full_norm"] or c["name_norm"]).split())
                if hname_toks and ctoks and (hname_toks <= ctoks or ctoks <= hname_toks):
                    tier = 3
            if tier is None:
                continue
            if c["pos"] and hpos and c["pos"] not in hpos:
                continue
            bnat = canon_nation(c["nationality"])
            if bnat and hnat and bnat not in hnat:
                continue
            qualified.append((tier, c))
        qualified.sort(key=lambda t: t[0])
        if len(qualified) != 1:
            remaining.append({"history_id": qid, "name": hname,
                              "reason": "not_in_curated_list_unresolved", "base_candidates": []})
            skipped["extra_unresolved"] = skipped.get("extra_unresolved", 0) + 1
            continue
        tier, c = qualified[0]
        overlap = sorted(h["club_seasons"] & c["club_seasons"])
        ev_bits = [f"Reep birth_date {dob} == Wikidata P569 (day precision) for history QID",
                   f"name tier {tier} (history '{hname}' vs base '{c['name']}')"]
        if c["pos"] and hpos:
            ev_bits.append(f"position {c['pos']} matches history squads")
        if canon_nation(c["nationality"]) and hnat:
            ev_bits.append(f"nationality {canon_nation(c['nationality'])} matches history squads")
        if overlap:
            ev_bits.append(f"club+season overlap: {overlap}")
        rec = {"history_id": qid, "catalog_id": c["id"], "name": hname,
               "birth_date": dob, "method": "dob_verified",
               "evidence": "; ".join(ev_bits) + "; extra: was not in curated pending list"}
        linked.append(rec)

    by_reason = {}
    for p in remaining:
        by_reason[p["reason"]] = by_reason.get(p["reason"], 0) + 1
    report = {"linked": linked, "linked_count": len(linked),
              "shared_base": shared, "skipped": skipped,
              "still_pending": len(remaining), "by_reason": by_reason,
              "remaining_sample": remaining[:10]}
    (ROOT / "history_r11_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"linked={len(linked)} shared_base={len(shared)} skipped={skipped} "
          f"still_pending={len(remaining)} by_reason={by_reason}")

    if not apply:
        print("DRY RUN - no DB changes. Re-run with --apply to link.")
        return 0

    db = sqlite3.connect(ROOT / "fd_history.sqlite")
    applied = 0
    for rec in linked:
        cur = db.execute(
            "UPDATE people SET catalog_id=?, link_source='dob_verified' "
            "WHERE id=? AND catalog_id IS NULL", (rec["catalog_id"], rec["history_id"]))
        applied += cur.rowcount
    db.commit()
    db.close()
    print(f"applied={applied}")

    ev = json.loads((ROOT / "history_link_evidence.json").read_text(encoding="utf-8"))
    ev.setdefault("links", [])
    have = {x["history_id"] for x in ev["links"]}
    ev["links"].extend([r for r in linked if r["history_id"] not in have])
    (ROOT / "history_link_evidence.json").write_text(
        json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "history_unlinked_pending.json").write_text(
        json.dumps({"total": len(remaining), "by_reason": by_reason, "people": remaining},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"evidence + pending list updated; still_pending={len(remaining)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
