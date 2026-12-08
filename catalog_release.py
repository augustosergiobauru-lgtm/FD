"""Offline catalog coverage: explicit denominators, no fabricated facts."""
from collections import Counter
from pathlib import Path
import json
from manager import PACKS, rarity
from special_packs import PACKS as SPECIAL
from real_catalog import RealCatalog
from player_profiles import apply_profiles
from season_metadata import add_metadata, award_prior
from performance_ratings import apply
from crest_catalog import queue
from historical_review_v2 import build as historical_review
from review_individuals import review
from offline_catalog import build as build_offline_catalog
from style_evidence import apply as apply_styles
from curated_special import build as build_special

def metric(n, total):
    return {"count": n, "total": total, "percent": round(100*n/total, 2) if total else None}

def coverage(cards, metadata):
    n=len(cards)
    pools=Counter(rarity(c["ovr"]) for c in cards)
    return {
        "cards":n,
        "distinct_players":len({c["person_id"] for c in cards}),
        "nationality":metric(sum(bool(c.get("nation")) for c in cards),n),
        "league":metric(sum(bool(c.get("league")) for c in cards),n),
        "birth_date":metric(sum("birth_date" in c.get("profile",{}) for c in cards),n),
        "height":metric(sum("height_cm" in c.get("profile",{}) for c in cards),n),
        "detailed_position":metric(sum("position_detail" in c.get("profile",{}) for c in cards),n),
        "performance_estimate":metric(sum("performance_estimate" in c for c in cards),n),
        "award_estimate":metric(sum("award_estimate" in c for c in cards),n),
        "approved_styles":metric(sum(bool(c.get("styles")) for c in cards),n),
        "clubs":len(metadata["clubs"]),
        "competitions":len(metadata["competitions"]),
        "stadium_capacity":metric(sum(bool(c.get("capacity")) for c in metadata["clubs"].values()),len(metadata["clubs"])),
        "rarity_pools":dict(sorted(pools.items())),
        "regular_packs":{name:{"price":price,"quantity":qty,"odds":odds,"available":all(pools[k]>0 for k in odds)}
                         for name,(price,qty,odds) in PACKS.items()},
        "special_pack_definitions":len(SPECIAL),
    }

def run(root, season, output, as_of="2026-12-08"):
    root=Path(root)
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    ratings=root/"fd_ratings.sqlite"
    history=root/"fd_history.sqlite"
    catalog=RealCatalog(ratings,history)
    try:
        cards=sorted(catalog.cards(season),key=lambda c:c["id"])
        if not cards: raise ValueError("empty season")
        metadata=add_metadata(cards,history,ratings,season)
        before=coverage(cards,metadata)
        apply_profiles(cards,root/"raw/people.csv",root/"sources.json")
        apply(cards,season,root/"fd_performance.sqlite")
        award_prior(cards,ratings,season,as_of)
        apply_styles(cards,root/"style_evidence.json")
        after=coverage(cards,metadata)
    finally:
        catalog.close()
    crests=queue(history,season)
    legends=historical_review(ratings,history,root/"fd.sqlite")
    specials=build_special(root,legends['cards'])
    approved_versions={c.get('source_version_id'):c for c in specials if c.get('source_version_id')}
    approved_icons={c['person_id']:c for c in specials if c['kind']=='icon'}
    for item in legends['cards']:
        approved=approved_versions.get(item['source_version_id'])
        if approved:
            item.update(approved=True,kind=approved['kind'],review_status='approved_text_only',
                        review_source=approved['evidence'],facecard=None)
    for item in legends['nominations']:
        approved=approved_icons.get(item['person_id'])
        if approved:
            item.update(approved=True,ovr=approved['ovr'],season=approved['era'],
                        review_status='approved_text_only',review_source=approved['evidence'],
                        facecard=None)
    legends['approved_cards']=specials
    legends['review_only']=False
    individual=review(root,season,as_of)
    report={"season":season,"as_of":as_of,"comparison":"balanced base adapter vs attributed performance, awards and curated styles", "before":before,"after":after,
            "coach_review_candidates":len(individual["coach_candidates"]),
            "scoring_review_candidates":len(individual["scoring_candidates"]),
            "crest_review_entries":len(crests["entries"]),
            "approved_crests":0,"historical_candidates":len(legends["cards"]),
            "icon_nominations":len(legends["nominations"]),
            "approved_special_cards":len(specials),
            "approved_special_by_kind":dict(sorted(Counter(c['kind'] for c in specials).items())),
            "release_ready":False,
            "note":"FD gameplay estimates, not EA/FUTBIN ratings. Nine curated specials use source citations and text placeholders; crests remain pending."}
    report["offline_database"] = build_offline_catalog(
        output/"fd_manager.sqlite", root, season, as_of, cards, metadata, individual, crests, legends, specials)
    for filename,payload in (
        ("manager_catalog.json",{"schema":1,"season":season,"provisional":True,"cards":cards+specials,**metadata}),
        ("individual_review.json",individual), ("crest_review.json",crests),("historical_review.json",legends),("coverage.json",report)):
        (output/filename).write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    return report

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--root",default=".")
    p.add_argument("--season",default="2026/27")
    p.add_argument("--output",required=True)
    p.add_argument("--as-of",default="2026-12-08")
    print(json.dumps(run(**vars(p.parse_args())),ensure_ascii=False,indent=2))
