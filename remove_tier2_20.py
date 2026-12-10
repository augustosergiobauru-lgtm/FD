"""Remoção dos 20 da Tier 2 (decisão do Augusto, 2026-12-10 05:26 -03).

Alvos: Stefan Effenberg, Gordon Banks, Denis Law, Frank Rijkaard,
Omar Sívori, Josef Masopust, Flórián Albert, Matthias Sammer,
Günter Netzer, Gaetano Scirea, Sepp Maier, Sándor Kocsis,
László Kubala, Jimmy Greaves, Just Fontaine, Giacinto Facchetti,
Gigi Riva, Jean Tigana, Alain Giresse, Allan Simonsen.
QIDs validados contra fd.sqlite (nome + data de nascimento, exato).

Achado: só o Effenberg tem versões (4, 2000/01-2002/03, Bayern/Wolfsburg).
Os outros 19 têm 0 versões em todas as temporadas — nunca entraram no
catálogo jogável. Nenhum tem versão 2026/27, calibração ou PlayStyle.
Remoção: 4 versões + dependentes + 4 squads + 3 linhas de performance,
4 triplas em excluded_versions.json (guarda de rebuild).
Preservado de propósito, como nos cortes anteriores: as 20 pessoas ficam
no cadastro fd.sqlite (players/coaches), 16 perfis de treinador, 9
coach_tenures e 5 coach_profiles intactos — apagar identidade quebraria
o histórico de técnicos. Nenhum está em special_evidence.json (30 Ícones
aprovados intactos).

Uso: python remove_tier2_20.py [--dry-run]
Saída: remove_tier2_20_report.json
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

REMOVE = {
    "Stefan Effenberg": "Q44522", "Gordon Banks": "Q213879",
    "Denis Law": "Q233565", "Frank Rijkaard": "Q169098",
    "Omar Sívori": "Q220700", "Josef Masopust": "Q223158",
    "Flórián Albert": "Q201534", "Matthias Sammer": "Q57183",
    "Günter Netzer": "Q44326", "Gaetano Scirea": "Q299608",
    "Sepp Maier": "Q44194", "Sándor Kocsis": "Q295265",
    "László Kubala": "Q295732", "Jimmy Greaves": "Q297271",
    "Just Fontaine": "Q192749", "Giacinto Facchetti": "Q219390",
    "Gigi Riva": "Q276026", "Jean Tigana": "Q295559",
    "Alain Giresse": "Q312170", "Allan Simonsen": "Q153463",
}
QIDS = sorted(REMOVE.values())


def ph(n):
    return ",".join("?" * n)


def stars(ovr):
    return max(1, min(5, 1 + sum(ovr >= x for x in (60, 68, 76, 84))))


def cut(dry_run=False):
    report = {"date": "2026-12-10", "decision": "Augusto 2026-12-10 05:26 -03",
              "scope": "20 Tier 2: todas as versoes de jogador, todas as temporadas; pessoas e carreira de treinador preservadas",
              "dry_run": dry_run}
    base = sqlite3.connect((ROOT / "fd.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    h = sqlite3.connect(ROOT / "fd_history.sqlite")
    r = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    p = sqlite3.connect(ROOT / "fd_performance.sqlite")
    for db in (h, r, p):
        db.execute("PRAGMA foreign_keys=ON")

    def count(db, sql, args=()):
        return db.execute(sql, args).fetchone()[0]

    validated = {}
    for name, qid in REMOVE.items():
        row = base.execute("SELECT name, birth_date FROM people WHERE id=?", (qid,)).fetchone()
        assert row, f"QID não encontrado: {name} {qid}"
        assert row[0] == name, f"nome diverge: {name} vs {row[0]} ({qid})"
        validated[name] = {"qid": qid, "db_name": row[0], "birth_date": row[1]}
    report["validated_qids"] = validated

    r.execute(f"CREATE TEMP TABLE cut_vids AS SELECT id, person_id, club_id, season, position, overall "
              f"FROM versions WHERE person_id IN ({ph(len(QIDS))})", QIDS)
    total = count(r, "SELECT count(*) FROM cut_vids")
    assert total == 4, f"total alvo {total} != 4"
    assert count(r, "SELECT count(*) FROM cut_vids WHERE season='2026/27'") == 0
    assert count(r, "SELECT count(*) FROM version_calibration vc JOIN cut_vids c ON c.id=vc.version_id") == 0
    assert count(r, "SELECT count(*) FROM version_playstyles s JOIN cut_vids c ON c.id=s.version_id") == 0
    cut_ids = [x[0] for x in r.execute("SELECT id FROM cut_vids").fetchall()]

    club_titles = {cid: t for cid, t in h.execute("SELECT id, title FROM clubs")}
    per_player = {}
    for name, qid in sorted(REMOVE.items()):
        rows = r.execute("SELECT club_id, season, position, overall FROM cut_vids WHERE person_id=? ORDER BY season", (qid,)).fetchall()
        per_player[name] = {"qid": qid, "versions_removed": len(rows),
                            "seasons": sorted({s for _, s, _, _ in rows}),
                            "clubs": sorted({club_titles.get(c, c) for c, _, _, _ in rows})}
    report["per_player"] = per_player

    before = {
        "versions_total": count(r, "SELECT count(*) FROM versions"),
        "versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season='2026/27'"),
        "distinct_players_total": count(r, "SELECT count(DISTINCT person_id) FROM versions"),
        "attributes_total": count(r, "SELECT count(*) FROM attributes"),
        "squads_total": count(h, "SELECT count(*) FROM squads"),
        "evidence_total": count(p, "SELECT count(*) FROM evidence"),
        "facecard_queue_total": count(r, "SELECT count(*) FROM facecard_queue"),
    }
    report["before"] = before
    removed = {
        "versions": total,
        "versions_2026_27": 0,
        "attributes": count(r, f"SELECT count(*) FROM attributes WHERE version_id IN ({ph(len(cut_ids))})", cut_ids),
        "version_playstyles": 0,
        "version_calibration": 0,
        "facecard_queue": count(r, f"SELECT count(*) FROM facecard_queue WHERE version_id IN ({ph(len(cut_ids))})", cut_ids),
        "career_playstyle_progress": count(r, f"SELECT count(*) FROM career_playstyle_progress WHERE version_id IN ({ph(len(cut_ids))})", cut_ids),
        "squads": count(h, f"SELECT count(*) FROM squads WHERE person_id IN ({ph(len(QIDS))})", QIDS),
        "evidence": count(p, f"SELECT count(*) FROM evidence WHERE version_id IN ({ph(len(cut_ids))})", cut_ids),
    }
    assert removed["attributes"] == total * 8
    assert removed["facecard_queue"] == total
    assert removed["squads"] == total, f"squads {removed['squads']} != {total}"
    report["removed"] = removed

    rows = r.execute("SELECT person_id, club_id, season, position, overall FROM cut_vids ORDER BY person_id, season").fetchall()
    name_of = {qid: base.execute("SELECT name FROM people WHERE id=?", (qid,)).fetchone()[0] for qid in QIDS}
    new_entries = [{"person_id": pid, "club_id": cid, "club": club_titles.get(cid, cid),
                    "name": name_of[pid], "position": pos, "overall": ovr, "season": season}
                   for pid, cid, season, pos, ovr in rows]
    assert len(new_entries) == 4
    excluded = json.loads((ROOT / "excluded_versions.json").read_text(encoding="utf-8"))
    existing = {(v["person_id"], v["club_id"], v["season"]) for v in excluded["versions"]}
    assert not any((e["person_id"], e["club_id"], e["season"]) in existing for e in new_entries), "tripla já excluída"
    report["excluded_versions_before"] = len(excluded["versions"])
    if not dry_run:
        excluded["versions"].extend(new_entries)
        excluded["reason"] = (excluded["reason"] + " + 4 versoes historicas do Stefan Effenberg (os outros 19 da Tier 2 nao tinham versao) removidas por decisao do Augusto em 2026-12-10; pessoas e carreira de treinador preservadas.")
        (ROOT / "excluded_versions.json").write_text(json.dumps(excluded, ensure_ascii=False, indent=2), encoding="utf-8")
    report["excluded_versions_after"] = len(excluded["versions"])

    if not dry_run:
        r.execute(f"DELETE FROM version_playstyles WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        r.execute(f"DELETE FROM attributes WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        r.execute(f"DELETE FROM version_calibration WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        r.execute(f"DELETE FROM facecard_queue WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        r.execute(f"DELETE FROM career_playstyle_progress WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        touched = sorted({(c, s) for c, s in r.execute("SELECT club_id, season FROM cut_vids").fetchall()})
        r.execute(f"DELETE FROM versions WHERE id IN ({ph(len(cut_ids))})", cut_ids)
        recomputed, dropped = 0, 0
        for cid, season in touched:
            r.execute("DELETE FROM club_ratings WHERE club_id=? AND season=?", (cid, season))
            vals = [x[0] for x in r.execute("SELECT overall FROM versions WHERE club_id=? AND season=? ORDER BY overall DESC LIMIT 11", (cid, season))]
            if len(vals) == 11:
                o = round(sum(vals) / 11)
                r.execute("INSERT INTO club_ratings VALUES (?,?,?,?,?)", (cid, season, o, stars(o), len(vals)))
                recomputed += 1
            else:
                dropped += 1
        removed["club_ratings_recomputed"] = recomputed
        removed["club_ratings_dropped_lt11"] = dropped
        r.commit()
        h.execute(f"DELETE FROM squads WHERE person_id IN ({ph(len(QIDS))})", QIDS)
        h.commit()
        p.execute(f"DELETE FROM evidence WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        p.commit()

    after = {
        "versions_total": count(r, "SELECT count(*) FROM versions"),
        "versions_2026_27": count(r, "SELECT count(*) FROM versions WHERE season='2026/27'"),
        "distinct_players_total": count(r, "SELECT count(DISTINCT person_id) FROM versions"),
        "attributes_total": count(r, "SELECT count(*) FROM attributes"),
        "squads_total": count(h, "SELECT count(*) FROM squads"),
        "evidence_total": count(p, "SELECT count(*) FROM evidence"),
        "facecard_queue_total": count(r, "SELECT count(*) FROM facecard_queue"),
        "integrity": {a: db.execute("PRAGMA quick_check").fetchone()[0]
                      for a, db in (("history", h), ("ratings", r), ("performance", p))},
        "foreign_key_errors": {a: len(db.execute("PRAGMA foreign_key_check").fetchall())
                               for a, db in (("history", h), ("ratings", r), ("performance", p))},
        "coaches_preserved": count(base, f"SELECT count(*) FROM coaches WHERE person_id IN ({ph(len(QIDS))})", QIDS),
        "coach_tenures_preserved": count(h, f"SELECT count(*) FROM coach_tenures WHERE person_id IN ({ph(len(QIDS))})", QIDS),
        "coach_profiles_preserved": count(r, f"SELECT count(*) FROM coach_profiles WHERE person_id IN ({ph(len(QIDS))})", QIDS),
    }
    report["after"] = after
    for db in (base, h, r, p):
        db.close()
    (ROOT / "remove_tier2_20_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    cut(dry_run="--dry-run" in sys.argv)
