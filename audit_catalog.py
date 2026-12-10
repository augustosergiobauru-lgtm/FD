"""Read-only reproducible FD data quality audit; no fabricated missing data."""
import argparse
import json
import sqlite3
from pathlib import Path

def audit(root, season):
    root = Path(root)
    db = sqlite3.connect(":memory:", uri=True)
    try:
        for alias, filename in (("base","fd.sqlite"),("history","fd_history.sqlite"),
                                ("ratings","fd_ratings.sqlite"),("performance","fd_performance.sqlite")):
            db.execute(f"ATTACH DATABASE ? AS {alias}", ((root / filename).resolve().as_uri()+"?mode=ro",))
        def count(sql, args=()):
            return db.execute(sql,args).fetchone()[0]
        integrity = {a: {"check":db.execute(f"PRAGMA {a}.quick_check").fetchone()[0],
                         "foreign_key_errors":len(db.execute(f"PRAGMA {a}.foreign_key_check").fetchall())}
                     for a in ("base","history","ratings","performance")}
        totals = {key:count("SELECT count(*) FROM "+table) for key,table in {
            "player_identities":"base.players","coach_identities":"base.coaches",
            "stadiums":"base.stadiums","clubs":"base.clubs","leagues":"base.leagues",
            "season_versions":"ratings.versions","attributes":"ratings.attributes",
            "coach_profiles":"ratings.coach_profiles","facecard_queue":"ratings.facecard_queue"}.items()}
        current = {key:count(sql,(season,)) for key,sql in {
            "cards":"SELECT count(*) FROM ratings.versions WHERE season=?",
            "distinct_players":"SELECT count(DISTINCT person_id) FROM ratings.versions WHERE season=?",
            "performance_rows_unverified":"SELECT count(*) FROM ratings.versions v JOIN performance.evidence e ON e.version_id=v.id WHERE v.season=? AND e.confidence='unverified_source'",
            "performance_rows_verified":"SELECT count(*) FROM ratings.versions v JOIN performance.evidence e ON e.version_id=v.id WHERE v.season=? AND e.confidence='verified'",
            "award_supported":"SELECT count(*) FROM ratings.versions WHERE season=? AND confidence='award_supported'",
            "approved_playstyle_links":"SELECT count(*) FROM ratings.version_playstyles s JOIN ratings.versions v ON v.id=s.version_id WHERE v.season=? AND s.approved=1",
            "missing_nationality":"SELECT count(*) FROM ratings.versions v WHERE v.season=? AND NOT EXISTS (SELECT 1 FROM history.squads s WHERE s.person_id=v.person_id AND s.club_id=v.club_id AND s.season=v.season AND s.nationality IS NOT NULL AND trim(s.nationality)!='')",
        }.items()}
        quality = {key:count(sql) for key,sql in {
            "orphan_person_versions":"SELECT count(*) FROM ratings.versions v LEFT JOIN history.people p ON p.id=v.person_id WHERE p.id IS NULL",
            "orphan_club_versions":"SELECT count(*) FROM ratings.versions v LEFT JOIN history.clubs c ON c.id=v.club_id WHERE c.id IS NULL",
            "versions_without_eight_attributes":"SELECT count(*) FROM ratings.versions v LEFT JOIN (SELECT version_id,count(*) n FROM ratings.attributes GROUP BY version_id) a ON a.version_id=v.id WHERE coalesce(a.n,0)!=8",
            "coach_profiles_with_formation":"SELECT count(*) FROM ratings.coach_profiles WHERE formation IS NOT NULL AND trim(formation)!=''",
            "facecard_paths_present":"SELECT count(*) FROM ratings.facecard_queue WHERE asset_path IS NOT NULL AND trim(asset_path)!=''",
            "history_people_unlinked":"SELECT count(*) FROM history.people WHERE catalog_id IS NULL",
        }.items()}
        calibrated=count("SELECT count(*) FROM ratings.version_calibration")
        fc_cal=count("SELECT count(*) FROM ratings.version_calibration WHERE source='FC26'")
        ef_cal=count("SELECT count(*) FROM ratings.version_calibration WHERE source='eFootball'")
        pb_cal=count("SELECT count(*) FROM ratings.version_calibration WHERE source='pesdb'")
        f25_cal=count("SELECT count(*) FROM ratings.version_calibration WHERE source='FC25'")
        f27_cal=count("SELECT count(*) FROM ratings.version_calibration WHERE source='FC27'")
        p21_cal=count("SELECT count(*) FROM ratings.version_calibration WHERE source='PES2021'")
        pr_cal=count("SELECT count(*) FROM ratings.version_calibration WHERE source='PesRetro'")
        t5_cal=count("SELECT count(*) FROM ratings.version_calibration WHERE source='Top5'")
        season_cards=count("SELECT count(*) FROM ratings.versions WHERE season=?",(season,))
        perf_verified=count("SELECT count(*) FROM ratings.versions v JOIN performance.evidence e ON e.version_id=v.id WHERE v.season=? AND e.confidence='verified'",(season,))
        perf_unverified=count("SELECT count(*) FROM ratings.versions v JOIN performance.evidence e ON e.version_id=v.id WHERE v.season=? AND e.confidence='unverified_source'",(season,))
        return {"season":season,"integrity":integrity,"totals":totals,"season_coverage":current,"quality":quality,
                "release_ready":False,"note":f"Integrity is not factual completeness. Performance: {perf_verified} rows verified against FBref (2026-12-10), {perf_unverified} still unverified; {fc_cal} FC26-calibrated, {ef_cal} eFootball-calibrated, {pb_cal} pesdb-calibrated, {f25_cal} FC25-calibrated, {f27_cal} FC27-calibrated, {p21_cal} PES2021-calibrated, {pr_cal} PesRetro-calibrated and {t5_cal} Top5-calibrated of {season_cards} season ratings (see CALIBRATION.md), the rest are provisional FD estimates; facecards deferred."}
    finally:
        db.close()

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--root",default=".")
    p.add_argument("--season",default="2026/27")
    args=p.parse_args()
    print(json.dumps(audit(args.root,args.season),ensure_ascii=False,indent=2))
