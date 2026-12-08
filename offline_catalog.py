"""Build a compact, attributed SQLite catalog alongside the Godot JSON export.

Season cards are playable simulation estimates. Identity/reference records and
review candidates have separate tables so pending artwork or historical cards
cannot accidentally enter the playable pack pools.
"""

import json
import os
import sqlite3
from collections import Counter
from pathlib import Path

from manager import PACKS, rarity
from match import FORMATIONS
from playstyles import STYLES
from ratings import ATTR
from special_packs import PACKS as SPECIAL_PACKS


SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE sources(id TEXT PRIMARY KEY, url TEXT NOT NULL, license TEXT NOT NULL,
  content_sha256 TEXT NOT NULL);
CREATE TABLE source_clubs(id TEXT PRIMARY KEY, name TEXT NOT NULL, country TEXT,
  source_id TEXT NOT NULL REFERENCES sources(id));
CREATE TABLE source_leagues(id TEXT PRIMARY KEY, name TEXT NOT NULL, country TEXT, code TEXT,
  source_id TEXT NOT NULL REFERENCES sources(id));
CREATE TABLE stadiums(id TEXT PRIMARY KEY, name TEXT NOT NULL, country TEXT, city TEXT,
  capacity INTEGER CHECK(capacity>0), source_id TEXT NOT NULL REFERENCES sources(id));
CREATE TABLE clubs(id TEXT PRIMARY KEY, name TEXT NOT NULL, country TEXT, city TEXT,
  stadium_name TEXT, capacity INTEGER CHECK(capacity>0),
  source_id TEXT NOT NULL REFERENCES sources(id));
CREATE TABLE competitions(code TEXT PRIMARY KEY, name TEXT, country TEXT, level INTEGER,
  source_id TEXT NOT NULL REFERENCES sources(id));
CREATE TABLE players(id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE versions(id TEXT PRIMARY KEY, player_id TEXT NOT NULL REFERENCES players(id),
  club_id TEXT NOT NULL REFERENCES clubs(id), competition_code TEXT REFERENCES competitions(code),
  season TEXT NOT NULL, position TEXT NOT NULL CHECK(position IN ('GK','DF','MF','FW')),
  overall INTEGER NOT NULL CHECK(overall BETWEEN 1 AND 99),
  rarity TEXT NOT NULL CHECK(rarity IN ('bronze','silver','gold','elite')),
  rating_status TEXT NOT NULL CHECK(rating_status='simulation_estimate'),
  identity_status TEXT NOT NULL, nation TEXT, nation_source TEXT,
  birth_date TEXT, height_cm INTEGER CHECK(height_cm BETWEEN 140 AND 220),
  position_detail TEXT, profile_source TEXT, shirt_number INTEGER CHECK(shirt_number BETWEEN 1 AND 99),
  performance_estimate TEXT, award_estimate TEXT, UNIQUE(player_id,club_id,season));
CREATE TABLE attributes(version_id TEXT NOT NULL REFERENCES versions(id),
  name TEXT NOT NULL CHECK(name IN ('pace','finishing','passing','dribbling','defending','physical','mentality','goalkeeping')),
  value INTEGER NOT NULL CHECK(value BETWEEN 1 AND 99),
  status TEXT NOT NULL CHECK(status='simulation_estimate'), PRIMARY KEY(version_id,name));
CREATE TABLE roster_pages(version_id TEXT NOT NULL REFERENCES versions(id), language TEXT NOT NULL,
  title TEXT NOT NULL, revision INTEGER NOT NULL, PRIMARY KEY(version_id,language,title,revision));
CREATE TABLE coaches(id TEXT PRIMARY KEY, name TEXT NOT NULL, formation TEXT,
  tactics_status TEXT NOT NULL DEFAULT 'pending_review');
CREATE TABLE coach_tenures(coach_id TEXT NOT NULL REFERENCES coaches(id),
  club_id TEXT NOT NULL REFERENCES clubs(id), start_date TEXT NOT NULL, end_date TEXT NOT NULL,
  PRIMARY KEY(coach_id,club_id,start_date,end_date));
CREATE TABLE historical_tactics(coach_id TEXT NOT NULL REFERENCES coaches(id),
  club_id TEXT NOT NULL REFERENCES clubs(id), season TEXT NOT NULL,
  formation TEXT NOT NULL, philosophy TEXT NOT NULL, source_url TEXT NOT NULL,
  engine_supported INTEGER NOT NULL CHECK(engine_supported IN (0,1)),
  status TEXT NOT NULL CHECK(status='documented_historical'),
  PRIMARY KEY(coach_id,club_id,season,formation));
CREATE TABLE playstyles(id TEXT PRIMARY KEY, category TEXT NOT NULL, label TEXT NOT NULL,
  event TEXT NOT NULL, beneficiary TEXT NOT NULL, base REAL NOT NULL);
CREATE TABLE approved_playstyles(version_id TEXT NOT NULL REFERENCES versions(id),
  style_id TEXT NOT NULL REFERENCES playstyles(id), level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 3),
  evidence TEXT NOT NULL, PRIMARY KEY(version_id,style_id));
CREATE TABLE special_cards(id TEXT PRIMARY KEY, person_id TEXT NOT NULL, name TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('icon','hero','historical')),
  era TEXT NOT NULL, club_id TEXT REFERENCES clubs(id), position TEXT NOT NULL,
  overall INTEGER NOT NULL CHECK(overall BETWEEN 85 AND 99),
  nation TEXT, source_version_id TEXT, evidence_url TEXT NOT NULL,
  rating_status TEXT NOT NULL CHECK(rating_status='simulation_estimate'),
  facecard TEXT);
CREATE TABLE special_attributes(card_id TEXT NOT NULL REFERENCES special_cards(id),
  name TEXT NOT NULL, value INTEGER NOT NULL CHECK(value BETWEEN 1 AND 99),
  PRIMARY KEY(card_id,name));
CREATE TABLE special_playstyles(card_id TEXT NOT NULL REFERENCES special_cards(id),
  style_id TEXT NOT NULL REFERENCES playstyles(id), level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 3),
  PRIMARY KEY(card_id,style_id));
CREATE TABLE proposed_playstyles(source_version_id TEXT NOT NULL, person_id TEXT NOT NULL,
  club_id TEXT NOT NULL REFERENCES clubs(id), season TEXT NOT NULL,
  style_id TEXT NOT NULL REFERENCES playstyles(id), level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 3),
  source_url TEXT NOT NULL, rationale TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status='editorial_candidate'),
  PRIMARY KEY(source_version_id,style_id));
CREATE TABLE packs(id TEXT PRIMARY KEY, price INTEGER NOT NULL CHECK(price>=0),
  quantity INTEGER NOT NULL CHECK(quantity>0), category TEXT NOT NULL,
  available INTEGER NOT NULL CHECK(available IN (0,1)), unavailable_reason TEXT);
CREATE TABLE pack_odds(pack_id TEXT NOT NULL REFERENCES packs(id), rarity TEXT NOT NULL,
  weight INTEGER NOT NULL CHECK(weight>0), min_overall INTEGER, max_overall INTEGER,
  PRIMARY KEY(pack_id,rarity));
CREATE TABLE crest_review(kind TEXT NOT NULL, entity_id TEXT NOT NULL, from_year INTEGER NOT NULL DEFAULT 0,
  to_year INTEGER, source_url TEXT, rights_status TEXT NOT NULL,
  license TEXT, author TEXT, rights_evidence TEXT, sha256 TEXT, asset_path TEXT,
  PRIMARY KEY(kind,entity_id,from_year),
  CHECK((rights_status='approved' AND coalesce(source_url LIKE 'https://%',0)
    AND coalesce(length(license),0)>0 AND coalesce(length(author),0)>0
    AND coalesce(length(rights_evidence),0)>0 AND coalesce(length(sha256),0)=64
    AND coalesce(length(asset_path),0)>0)
    OR (rights_status!='approved' AND asset_path IS NULL)));
CREATE TABLE special_review(id TEXT PRIMARY KEY, kind TEXT NOT NULL, person_id TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status='pending_review'), details TEXT NOT NULL);
CREATE TABLE candidate_review(kind TEXT NOT NULL, entity_id TEXT NOT NULL, details TEXT NOT NULL,
  PRIMARY KEY(kind,entity_id));
CREATE INDEX versions_club ON versions(club_id,season);
CREATE INDEX versions_player ON versions(player_id,season);
CREATE INDEX versions_rarity ON versions(rarity,overall);
CREATE INDEX roster_source ON roster_pages(language,title,revision);
"""


def build(output, root, season, as_of, cards, metadata, reviews, crests, historical, specials):
    """Create a release database atomically; reject missing source joins and broken odds."""
    output, root = Path(output), Path(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(output.suffix + ".tmp")
    if temp.exists():
        temp.unlink()
    db = sqlite3.connect(temp, uri=True)
    try:
        db.executescript(SCHEMA)
        for alias, filename in (("base", "fd.sqlite"), ("history", "fd_history.sqlite"),
                                ("ratings", "fd_ratings.sqlite")):
            db.execute(f"ATTACH DATABASE ? AS {alias}", ((root / filename).resolve().as_uri() + "?mode=ro",))
        manifest = json.loads((root / "sources.json").read_text(encoding="utf-8"))
        source_rows = [(key, value["url"], "CC0 1.0", value["sha256"])
                       for key, value in manifest.items()]
        ofb = dict(db.execute("SELECT key,value FROM history.metadata"))
        source_rows.append(("ofb", ofb["source"], ofb["license"], ofb["sha256"]))
        db.executemany("INSERT INTO sources VALUES (?,?,?,?)", source_rows)
        db.executemany("INSERT INTO metadata VALUES (?,?)", [
            ("schema", "2"), ("season", season), ("as_of", as_of),
            ("ratings", "provisional FD simulation; not measured player ability"),
            ("rosters", "attributed historical snapshots; active status unverified"),
            ("artwork", "verified text-only special cards may play without facecards; crests pending")])
        db.execute("INSERT INTO source_clubs SELECT id,name,country,'clubs' FROM base.clubs")
        db.execute("INSERT INTO source_leagues SELECT id,name,country,code,'leagues' FROM base.leagues")
        db.execute("INSERT INTO stadiums SELECT id,name,country,city,capacity,'clubs' FROM base.stadiums")
        db.executemany("INSERT INTO clubs VALUES (?,?,?,?,?,?,?)", [
            (cid, c["name"], c["country"], c["city"], c["stadium"], c["capacity"], "ofb")
            for cid, c in sorted(metadata["clubs"].items())])
        db.executemany("INSERT INTO competitions VALUES (?,?,?,?,?)", [
            (code, c["name"], c["country"], c["level"], "ofb")
            for code, c in sorted(metadata["competitions"].items())])
        db.executemany("INSERT OR IGNORE INTO players VALUES (?,?)", [
            (c["person_id"], c["name"]) for c in cards])
        for c in cards:
            if set(c["attributes"]) != set(ATTR) or c["ovr"] != int(c["ovr"]):
                raise ValueError("incomplete player attributes or rating")
            profile = c.get("profile", {})
            db.execute("INSERT INTO versions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                c["id"], c["person_id"], c["club"], c.get("league"), season,
                c["position"], c["ovr"], rarity(c["ovr"]), "simulation_estimate",
                c["confidence"], c.get("nation"), c.get("nation_source"),
                profile.get("birth_date"), profile.get("height_cm"), profile.get("position_detail"),
                profile.get("source"), c.get("shirt_number"),
                json.dumps(c["performance_estimate"]) if "performance_estimate" in c else None,
                json.dumps(c["award_estimate"]) if "award_estimate" in c else None))
            db.executemany("INSERT INTO attributes VALUES (?,?,?,'simulation_estimate')", [
                (c["id"], key, c["attributes"][key]) for key in ATTR])
        db.execute("""INSERT INTO roster_pages
            SELECT DISTINCT v.id,s.source_lang,s.source_title,s.source_revid
            FROM versions v JOIN history.squads s ON s.person_id=v.player_id
            AND s.club_id=v.club_id AND s.season=v.season""")
        with_sources = db.execute("SELECT count(DISTINCT version_id) FROM roster_pages").fetchone()[0]
        if with_sources != len(cards):
            raise ValueError(f"roster provenance missing for {len(cards) - with_sources} versions")
        db.execute("""INSERT INTO coaches(id,name) SELECT r.person_id,h.name
            FROM ratings.coach_profiles r JOIN history.people h ON h.id=r.person_id""")
        db.execute("""INSERT OR IGNORE INTO coach_tenures
            SELECT t.person_id,t.club_id,t.start_date,t.end_date FROM history.coach_tenures t
            JOIN coaches c ON c.id=t.person_id JOIN clubs b ON b.id=t.club_id""")
        db.executemany("INSERT INTO playstyles VALUES (?,?,?,?,?,?)", STYLES)
        curated = json.loads((root / "curated_evidence.json").read_text(encoding="utf-8"))
        for item in curated["coach_profiles"]:
            pid, cid, period = item["person_id"], item["club_id"], item["season"]
            if item["status"] != "documented_historical" or not item["source"].startswith("https://"):
                raise ValueError("unreviewed tactical evidence")
            if not db.execute("""SELECT 1 FROM history.coach_tenures
                WHERE person_id=? AND club_id=? LIMIT 1""", (pid, cid)).fetchone():
                raise ValueError("coach evidence does not match tenure")
            if not db.execute("""SELECT 1 FROM history.club_seasons
                WHERE club_id=? AND season=? LIMIT 1""", (cid, period)).fetchone():
                raise ValueError("coach evidence does not match club season")
            for formation in item["formations"]:
                db.execute("INSERT INTO historical_tactics VALUES (?,?,?,?,?,?,?,?)", (
                    pid, cid, period, formation, item["philosophy"], item["source"],
                    int(formation in FORMATIONS), item["status"]))
        for item in curated["player_styles"]:
            row = db.execute("""SELECT person_id,club_id,season FROM ratings.versions
                WHERE id=?""", (item["version_id"],)).fetchone()
            if row != (item["person_id"], item["club_id"], item["season"]):
                raise ValueError("style evidence does not match historical version")
            if item["status"] != "editorial_candidate" or not item["source"].startswith("https://"):
                raise ValueError("unreviewed player style")
            db.execute("INSERT INTO proposed_playstyles VALUES (?,?,?,?,?,?,?,?,?)", (
                item["version_id"], item["person_id"], item["club_id"], item["season"],
                item["style"], item["level"], item["source"], item["rationale"], item["status"]))
        db.executemany("INSERT INTO approved_playstyles VALUES (?,?,?,?)", [
            (c['id'],style,level,json.dumps(c['style_provenance'][style]))
            for c in cards for style,level in c['styles'].items()])
        for c in specials:
            if not c['approved'] or not c['evidence'].startswith('https://') or len(c['attributes'])!=8:
                raise ValueError('special approval missing evidence')
            db.execute("INSERT INTO special_cards VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                c['id'],c['person_id'],c['name'],c['kind'],c['era'],c['club'],c['position'],
                c['ovr'],c['nation'],c.get('source_version_id'),c['evidence'],c['rating_status'],c['facecard']))
            db.executemany("INSERT INTO special_attributes VALUES (?,?,?)", [
                (c['id'],key,value) for key,value in c['attributes'].items()])
            db.executemany("INSERT INTO special_playstyles VALUES (?,?,?)", [
                (c['id'],key,level) for key,level in c['styles'].items()])
        pools = Counter(rarity(c["ovr"]) for c in cards)
        thresholds = {"bronze": (1, 64), "silver": (65, 74), "gold": (75, 84), "elite": (85, 99)}
        for name, (price, count, odds) in PACKS.items():
            if sum(odds.values()) != 100: raise ValueError("pack odds do not sum to 100")
            missing = [kind for kind in odds if not pools[kind]]
            db.execute("INSERT INTO packs VALUES (?,?,?,?,?,?)", (
                name, price, count, "regular", int(not missing),
                "missing pool: " + ", ".join(missing) if missing else None))
            db.executemany("INSERT INTO pack_odds VALUES (?,?,?,?,?)", [
                (name, kind, weight, *thresholds[kind]) for kind, weight in odds.items()])
        for name, (price, odds) in SPECIAL_PACKS.items():
            if sum(odds.values()) != 100: raise ValueError("special pack odds do not sum to 100")
            special_pool=Counter(c['kind'] for c in specials)
            missing=[kind for kind in odds if not special_pool[kind]]
            db.execute("INSERT INTO packs VALUES (?,?,?,?,?,?)", (
                name, price, 1, "special", int(not missing),
                'missing pool: '+', '.join(missing) if missing else None))
            db.executemany("INSERT INTO pack_odds VALUES (?,?,?,NULL,NULL)", [
                (name, kind, weight) for kind, weight in odds.items()])
        db.executemany("""INSERT INTO crest_review(kind,entity_id,from_year,rights_status)
            VALUES (?,?,0,?)""", [
            (c["kind"], c["id"], c["status"]) for c in crests["entries"]])
        for item in json.loads((root / "crest_sources.json").read_text(encoding="utf-8")):
            db.execute("""INSERT INTO crest_review(kind,entity_id,from_year,to_year,source_url,rights_status)
                VALUES (?,?,?,?,?,?)
                ON CONFLICT(kind,entity_id,from_year) DO UPDATE SET
                to_year=excluded.to_year,source_url=excluded.source_url,
                rights_status=excluded.rights_status""", (
                item["kind"], item["id"], item.get("from_year") or 0,
                item.get("to_year"), item["source"], item["status"]))
        approved_versions={c.get('source_version_id') for c in specials}
        approved_people={c['person_id'] for c in specials if c['kind']=='icon'}
        db.executemany("INSERT INTO special_review VALUES (?,?,?,?,?)", [
            (item["id"], "historical", item["person_id"], "pending_review", json.dumps(item, ensure_ascii=False))
            for item in historical["cards"] if item['source_version_id'] not in approved_versions] + [
            ("icon:" + item["person_id"], "icon", item["person_id"], "pending_review", json.dumps(item, ensure_ascii=False))
            for item in historical["nominations"] if item['person_id'] not in approved_people])
        db.executemany("INSERT INTO candidate_review VALUES (?,?,?)", [
            ("coach", f'{c["person_id"]}:{c["club_id"]}:{c["start_date"]}', json.dumps(c, ensure_ascii=False))
            for c in reviews["coach_candidates"]] + [
            ("scoring", c["version_id"], json.dumps(c, ensure_ascii=False))
            for c in reviews["scoring_candidates"]])
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("invalid release database")
        counts = {key: db.execute("SELECT count(*) FROM " + table).fetchone()[0] for key, table in {
            "players": "players", "versions": "versions", "attributes": "attributes",
            "roster_pages": "roster_pages", "coaches": "coaches",
            "clubs": "clubs", "competitions": "competitions", "stadiums": "stadiums",
            "base_clubs": "source_clubs", "base_leagues": "source_leagues",
            "playstyle_definitions": "playstyles", "approved_playstyles": "approved_playstyles",
            "special_cards": "special_cards", "special_attributes": "special_attributes",
            "special_playstyles": "special_playstyles",
            "documented_historical_tactics": "historical_tactics",
            "proposed_playstyles": "proposed_playstyles",
            "packs": "packs", "available_packs": "packs WHERE available=1",
            "crest_candidates": "crest_review", "special_candidates": "special_review"}.items()}
        if counts["versions"] != len(cards) or counts["attributes"] != 8 * len(cards):
            raise ValueError("release card count mismatch")
        db.commit()
    except Exception:
        db.close()
        temp.unlink(missing_ok=True)
        raise
    else:
        db.close()
        os.replace(temp, output)
        return {"file": output.name, **counts, "integrity": "ok", "foreign_key_errors": 0}
