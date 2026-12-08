"""Exact-QID supplemental Reep profile data; no inferred ability ratings."""
import csv
import hashlib
import json
import re
from datetime import date
from collections import defaultdict
from pathlib import Path

ROLES={"Goalkeeper":"GK","Centre-Back":"DF","Right-Back":"DF","Left-Back":"DF",
       "Central Midfield":"MF","Defensive Midfield":"MF","Attacking Midfield":"MF",
       "Right Midfield":"MF","Left Midfield":"MF","Centre-Forward":"FW",
       "Left Winger":"FW","Right Winger":"FW","Second Striker":"FW"}

def apply_profiles(cards, source, manifest):
    source=Path(source)
    expected=json.loads(Path(manifest).read_text())["reep"]
    if hashlib.sha256(source.read_bytes()).hexdigest()!=expected["sha256"]:
        raise ValueError("Reep digest mismatch")
    ids={c["person_id"] for c in cards}
    evidence=defaultdict(lambda: defaultdict(set))
    with source.open(encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            qid=row["key_wikidata"]
            if qid not in ids or not re.fullmatch(r"Q[0-9]+",qid): continue
            born=row.get("date_of_birth","").strip()
            try:
                if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",born):
                    date.fromisoformat(born); evidence[qid]["birth_date"].add(born)
            except ValueError: pass
            h=row["height_cm"].strip()
            if re.fullmatch(r"[0-9]+(?:\.0+)?",h) and 140<=float(h)<=220: evidence[qid]["height_cm"].add(int(float(h)))
            pos=row["position_detail"].strip()
            if pos in ROLES: evidence[qid]["position_detail"].add(pos)
    counts={"height_cm":0,"position_detail":0,"position_conflict":0}
    for card in cards:
        fields=evidence.get(card["person_id"],{})
        profile={}
        births=fields.get("birth_date",set())
        if len(births)==1: profile["birth_date"]=next(iter(births))
        heights=fields.get("height_cm",set())
        if len(heights)==1:
            profile["height_cm"]=next(iter(heights));counts["height_cm"]+=1
        positions=fields.get("position_detail",set())
        if len(positions)==1:
            pos=next(iter(positions))
            if ROLES[pos]==card["position"]:
                profile["position_detail"]=pos;counts["position_detail"]+=1
            else: counts["position_conflict"]+=1
        elif positions: counts["position_conflict"]+=1
        if profile:
            profile["source"]="Reep CC0"
            profile["revision"]=expected["revision"]
            profile["status"]="undated_profile_not_season_verified"
            card["profile"]=profile
    return counts
