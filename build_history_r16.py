#!/usr/bin/env python3
"""Build history_r16_resolutions.json (FD round 16) from the input file
plus the research decisions recorded in history_r16_working.md.

- linked: only on matching full DOB or strong corroboration. None met
  the bar in this round -> 0.
- rejected: only when BOTH sides identified and differ -> 6.
- still_pending: every other entry (focus cases researched in round 16
  carry their research outcome; non-focus cases keep their original
  reason).

Does NOT touch any SQLite database. Run: python3 build_history_r16.py
"""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
IN_PATH = BASE / "history_unlinked_pending.json"
OUT_PATH = BASE / "history_r16_resolutions.json"

# history_id -> reason (both sides identified, different people)
REJECTED = {
    "Q2094185": "history QID is British actor/singer born 18 Apr 1976 in Ilford; "
                "candidate Q17712339 is footballer born 1 May 1994 — different people",
    "Q2299139": "history QID is Marvel fictional character Uncle Ben; "
                "candidate Q994163 is footballer — different people",
    "Q65621774": "history QID is Austrian ichthyologist; "
                 "candidate Q1082299 is German footballer born 22 Sep 1981 — different people",
    "Q1342300": "history QID is American basketball player/coach born 1 Apr 1965 in Brooklyn; "
                "candidate Q6768218 is English footballer born 30 Sep 1977 in Leeds — different people",
    "Q2526170": "history QID is Croatian basketball player born 8 Apr 1994 in Sibenik; "
                "candidate Q43379383 is footballer born 30 May 1997 in Cento, Italy — different people",
    "Q64515469": "history QID is Korean actor Lee Jae-wook; "
                 "candidate Q117133775 is South Korean footballer born 9 Mar 2001 — different people",
}

# history_id -> research outcome for FOCUS cases (118 name_match +
# 31 dob_unknown) that stay pending. The output reason is
# "<original_reason>: <outcome>".
FOCUS_PENDING = {
    # ---- name_match_but_not_corroborated, Q-candidate, candidate verified, history not
    "Q3838134": "candidate_verified_history_unverified",   # Luca Franchini
    "Q120726": "candidate_verified_history_unverified",    # Don Anding
    "Q5258931": "candidate_verified_history_unverified",   # Dennis Schmitt
    "Q1851455": "candidate_verified_history_unverified",   # Stefano Bonomo
    "Q26701442": "candidate_verified_history_unverified",  # Joao Mario
    "Q139940162": "candidate_verified_history_unverified", # Tiago Silva
    "Q140658309": "candidate_verified_history_unverified", # Alexander Robinson
    "Q142102052": "candidate_verified_history_unverified", # Gabi
    "Q141260783": "candidate_verified_history_unverified", # Jose Parodi
    "Q140533453": "candidate_verified_history_unverified", # Benat de Jesus
    "Q141306669": "candidate_verified_history_unverified", # Victor Sanchez
    "Q139022904": "candidate_verified_history_unverified", # Edenilson
    "Q140329624": "candidate_verified_history_unverified", # Angel Obando
    "Q140128208": "candidate_verified_history_unverified", # Vladimir Fedotov
    "Q19667913": "candidate_verified_history_unverified",  # Nicolas Gabriel Sanchez
    "Q707158": "candidate_verified_history_unverified",    # Nathan Jones
    "Q1418572": "candidate_verified_history_unverified",   # Daniel Bruckner
    # ---- name_match, history verified (non-footballer), candidate not
    "Q2315329": "history_is_olympic_shooter_candidate_unverified",        # Francesco D'Aniello
    "Q685898": "history_is_artist_candidate_unverified",                  # Christoph Buchel
    "Q363981": "history_is_basketball_coach_candidate_unverified",        # Henrik Dettmann
    "Q18097518": "history_is_fiba_secretary_general_candidate_unverified",# Patrick Baumann
    "Q616919": "history_is_politician_candidate_unverified",              # Paul Murphy
    "Q356871": "history_is_mma_fighter_candidate_unverified",             # Anderson Silva
    "Q3093952": "history_is_singer_candidate_unverified",                 # Gabriel Rios
    "Q473425": "history_is_luger_candidate_unverified",                   # Thomas Rudolph
    # ---- name_match, history verified (footballer), candidate not
    "Q141305899": "history_verified_candidate_unverified",  # Alejandro Cardenas
    "Q141496136": "history_verified_candidate_unverified",  # Ignas Venckus
    "Q141253360": "history_verified_candidate_unverified",  # Tyler Martin
    # ---- name_match, neither QID verified
    "Q4598156": "neither_qid_verified",   # Adam Hardy
    "Q4717521": "neither_qid_verified",   # Alex Morris
    "Q1960154": "neither_qid_verified",   # Gary Tierney
    "Q6037541": "neither_qid_verified",   # Murat Ozkan
    "Q5997541": "neither_qid_verified",   # Ibrahim Ozturk
    "Q97188810": "neither_qid_verified",  # David Trivunic
    "Q119173276": "neither_qid_verified", # Serdar Yildirim
    "Q139446026": "neither_qid_verified", # Odel Offiah
    "Q141470026": "neither_qid_verified", # Gian Nardelli
    "Q141385556": "neither_qid_verified", # Aleksandar Bozhilov
    "Q131541941": "neither_qid_verified", # Ahmet Aslan
    "Q141494386": "neither_qid_verified", # Jayder Asprilla
    "Q140318368": "neither_qid_verified", # Juan Munoz
    "Q141494402": "neither_qid_verified", # Filipe Almeida
    "Q141302693": "neither_qid_verified", # Franco Rossi
    "Q141494194": "neither_qid_verified", # Matias Espindola
    "Q140460559": "neither_qid_verified", # Mathias Tomas
    "Q138508791": "neither_qid_verified", # Luca Klimowicz
    "Q140160886": "neither_qid_verified", # Stepan Langer
    "Q141505233": "neither_qid_verified", # Rokas Filipavicius
    "Q141496074": "neither_qid_verified", # Matas Ramanauskas
    "Q141496077": "neither_qid_verified", # Martin Ruskov
    "Q141593061": "neither_qid_verified", # Ivan Medina
    "Q141775575": "neither_qid_verified", # Luke Mitchell
    "Q139986016": "neither_qid_verified", # Tarek Alaa
    # ---- name_match, ambiguous (multiple players with the name)
    "Q19661418": "ambiguous_multiple_players",  # Park Sang-Hyeon
    "Q21448995": "ambiguous_multiple_players",  # Denner
    "Q2624417": "ambiguous_multiple_players",   # Rene
    "Q10332286": "ambiguous_multiple_players",  # Morato
    "Q107521279": "ambiguous_multiple_players", # Mohammed Hilal
    "Q109479576": "ambiguous_multiple_players", # Welinton
    "Q5413053": "ambiguous_multiple_players",   # Cheikh Fall
    "Q782057": "ambiguous_multiple_players",    # Nicolas Oliveira
    "Q125761309": "ambiguous_multiple_players", # Breno
    "Q140727021": "ambiguous_multiple_players", # Ivan Milicevic
    "Q131516044": "ambiguous_multiple_players", # Victor Hugo
    "Q141496726": "ambiguous_multiple_players", # Sekou Gassama
    "Q141752225": "ambiguous_multiple_players", # Mahmoud Salah
    "Q139892525": "ambiguous_multiple_players", # Jorge Dominguez
    "Q139072797": "ambiguous_multiple_players", # Gilberto dos Santos
    "Q141900624": "ambiguous_multiple_players", # Andres Gonzalez
    "Q135012264": "ambiguous_multiple_players", # Mohamed Hamdi
    "Q139736272": "ambiguous_multiple_players", # Aleksandr Morozov
    "Q141098098": "ambiguous_multiple_players", # Stefan Golubovic
    "Q140278446": "ambiguous_multiple_players", # Razvan Radu
    "Q138989518": "ambiguous_multiple_players", # Nazar Voloshyn
    "Q140753318": "ambiguous_multiple_players", # Wallace
    "Q139806692": "ambiguous_multiple_players", # Rodrigo Freitas
    "Q140753334": "ambiguous_multiple_players", # Andres Rodriguez
    # ---- name_match, reep candidate (not verifiable via Wikidata/web)
    "Q352721": "reep_candidate_unverifiable",     # Adailton
    "Q5605986": "reep_candidate_unverifiable",    # Greg McDermott
    "Q51458123": "reep_candidate_unverifiable",   # Lewis Walters
    "Q113459684": "reep_candidate_unverifiable",  # Tyree Wilson
    "Q140705183": "reep_candidate_unverifiable",  # Eldin Lolic
    "Q141321308": "reep_candidate_unverifiable",  # Andro Babic
    "Q139769549": "reep_candidate_unverifiable",  # Eran Tuypens
    "Q141491627": "reep_candidate_unverifiable",  # Amir Ismail
    "Q134396101": "reep_candidate_unverifiable",  # Vladimir Perisic
    "Q139785191": "reep_candidate_unverifiable",  # Dani Martinez
    "Q139254453": "reep_candidate_unverifiable",  # Paul Mendy
    "Q139889187": "reep_candidate_unverifiable",  # Toumani Diakite
    "Q141185116": "reep_candidate_unverifiable",  # Luca Szimionas
    "Q139742616": "reep_candidate_unverifiable",  # Kevon Gray
    "Q141500664": "reep_candidate_unverifiable",  # Gilles van der Wal
    "Q139906474": "reep_candidate_unverifiable",  # Lluc Castell
    "Q138993965": "reep_candidate_unverifiable",  # Jose Antonio Morante
    "Q141494161": "reep_candidate_unverifiable",  # Cameron Bragg
    "Q141169429": "reep_candidate_unverifiable",  # Emanuele Lulli
    "Q139897262": "reep_candidate_unverifiable",  # Isa Prins
    "Q139761288": "reep_candidate_unverifiable",  # James Lester
    "Q136496970": "reep_candidate_unverifiable",  # Kadir Barria
    "Q131341707": "reep_candidate_unverifiable",  # Hugo Solozabal
    "Q140626969": "reep_candidate_unverifiable",  # Aleks Zekovic
    "Q139588143": "reep_candidate_unverifiable",  # Sven Sunta
    "Q140069463": "reep_candidate_unverifiable",  # Ada Yuzgec
    "Q139268857": "reep_candidate_unverifiable",  # Tino Jukic
    "Q141640867": "reep_candidate_unverifiable",  # Amit Ohana
    "Q142102450": "reep_candidate_unverifiable",  # Samu
    "Q140793015": "reep_candidate_unverifiable",  # Yoav Koren
    "Q141505238": "reep_candidate_unverifiable",  # Matej Mamic
    "Q141436007": "reep_candidate_unverifiable",  # Anes Masic
    "Q140855718": "reep_candidate_unverifiable",  # Dominik Drobnic
    "Q141505290": "reep_candidate_unverifiable",  # Gergo Bodnar
    "Q1713423": "reep_candidate_unverifiable",    # Shpetim Idrizi
    # ---- dob_unknown
    "Q6589174": "history_identity_not_verified",                  # Marcus Winqvist
    "Q114577684": "neither_qid_verified",                         # Kamel Larbi
    "Q119167281": "neither_qid_verified",                         # Ali Bilgin
    "Q3441140": "candidate_verified_history_unverified",          # Romaric
    "Q5993000": "candidate_verified_history_unverified",          # Harun Tekin
    "Q4629550": "candidate_verified_history_unverified",          # Josh Janniere
    "Q96388176": "candidate_verified_history_unverified",         # Bilal Moumen
    "Q122681814": "candidate_verified_history_unverified",        # Federico Santander
    "Q28375976": "ambiguous_multiple_players",                   # Henrique Miranda
    "Q50824463": "candidate_verified_history_unverified",         # Jose Rojas
    "Q130660452": "candidate_verified_history_unverified",        # Will Bates
    "Q16155073": "candidate_verified_history_unverified",         # Kingsley Bryce
    "Q97927737": "neither_qid_verified",                         # Sebastian Salazar
    "Q135110608": "neither_qid_verified",                        # Raul Caceres
    "Q81989": "ambiguous_multiple_players",                      # Gabriel
    "Q1851470": "history_verified_candidate_unverified",          # Colin Bonner
    "Q5225992": "candidate_verified_history_unverified",          # Darwin Jones
    "Q117321337": "candidate_verified_history_unverified",        # Diego Rubio
    "Q21042790": "ambiguous_multiple_players",                   # Jailson
    "Q398140": "ambiguous_multiple_players",                     # Luis Suarez
    "Q124412381": "candidate_verified_history_unverified",        # Flavio Ramos
    "Q5437800": "candidate_partly_verified_history_unverified_ambiguous",  # Fatih Ozturk
    "Q348946": "ambiguous_multiple_players",                     # Renato
    "Q1301645": "neither_qid_verified",                         # Victor Bezerra
    "Q138867052": "ambiguous_multiple_players",                  # Diego Plaza
    "Q23620205": "ambiguous_multiple_players",                   # Matija Popovic
    "Q16471351": "ambiguous_multiple_players",                   # Rodrigues
    "Q7029823": "candidate_verified_history_unverified",          # Nicolas Stefanelli
    "Q27792030": "ambiguous_multiple_players",                   # Mohamed Sadek
    "Q116734408": "neither_qid_verified",                        # Momodou Sarr
    "Q1656005": "candidate_partly_verified_history_unverified_ambiguous",  # Ibrahim Sissoko
}


def main() -> int:
    data = json.loads(IN_PATH.read_text(encoding="utf-8"))
    people = data["people"]
    assert data["total"] == 964, data["total"]
    assert len(people) == 964, len(people)
    assert data["by_reason"] == {
        "name_match_but_not_corroborated": 118,
        "ambiguous_name": 67,
        "no_base_name_match": 714,
        "dob_differs": 33,
        "dob_unknown": 31,
        "duplicate_qid_review": 1,
    }, data["by_reason"]

    by_id = {p["history_id"]: p for p in people}
    assert len(by_id) == 964, "duplicate history_id in input"

    # Focus coverage checks: every focus id must exist in the input and
    # the focus sets must cover exactly the 118 + 31 focus cases.
    focus_ids = set(REJECTED) | set(FOCUS_PENDING)
    assert len(focus_ids) == 149, len(focus_ids)
    missing = focus_ids - set(by_id)
    assert not missing, f"focus ids missing from input: {missing}"
    name_match_ids = {p["history_id"] for p in people
                      if p["reason"] == "name_match_but_not_corroborated"}
    dob_unknown_ids = {p["history_id"] for p in people
                       if p["reason"] == "dob_unknown"}
    assert focus_ids == name_match_ids | dob_unknown_ids, (
        "focus set != name_match + dob_unknown sets; "
        f"extra={focus_ids - (name_match_ids | dob_unknown_ids)}, "
        f"uncovered={(name_match_ids | dob_unknown_ids) - focus_ids}")

    linked, rejected, still_pending = [], [], []
    for p in people:
        hid, name, reason = p["history_id"], p["name"], p["reason"]
        if hid in REJECTED:
            rejected.append({"history_id": hid, "name": name,
                             "reason": REJECTED[hid]})
        elif hid in FOCUS_PENDING:
            still_pending.append({"history_id": hid, "name": name,
                                  "reason": f"{reason}: {FOCUS_PENDING[hid]}"})
        else:
            # Non-focus cases (714 no_base_name_match, 67 ambiguous_name,
            # 33 dob_differs, 1 duplicate_qid_review): not researched in
            # this round; keep the original reason.
            still_pending.append({"history_id": hid, "name": name,
                                  "reason": reason})

    out = {"linked": linked, "rejected": rejected,
           "still_pending": still_pending}

    # Full accounting validation
    assert len(linked) == 0
    assert len(rejected) == 6
    assert len(still_pending) == 958
    all_ids = ([e["history_id"] for e in linked]
               + [e["history_id"] for e in rejected]
               + [e["history_id"] for e in still_pending])
    assert len(all_ids) == 964 and len(set(all_ids)) == 964
    assert set(all_ids) == set(by_id)

    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print(f"wrote {OUT_PATH}")
    print(f"linked={len(linked)} rejected={len(rejected)} "
          f"still_pending={len(still_pending)} total={len(all_ids)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
