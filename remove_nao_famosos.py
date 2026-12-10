"""Remoção dos 30 não-famosos (decisão do Augusto, 2026-12-10).

Alvos: os 30 nomes restantes da primeira lista de não-famosos (45 nomes,
mensagem 04:50:34), depois que 15 foram movidos para Herói. Todos os 45
QIDs foram validados contra fd.sqlite (nome + data de nascimento).

Achado central: NENHUM dos 30 tem versão em 2026/27 — só versões
históricas (2000/01–2020/21), 249 no total. Seguir só o padrão dos
cortes 221/457 (só 2026/27) removeria ZERO versões e não cumpriria a
ordem do Augusto ("tira ... até do banco de dados"). Por isso o corte
aqui é de TODAS as temporadas desses 30, no mesmo mecanismo dos cortes
anteriores (versões + dependentes + squads + performance), mas:

- fd.sqlite (base Reep/OpenFootball) NÃO é tocado: as 30 pessoas ficam
  no cadastro (players), assim como nos cortes anteriores.
- NÃO apaga identidade de treinador: 16 dos 30 também são treinadores
  (coaches em fd.sqlite, 7 coach_tenures, 4 coach_profiles). coach_tenures
  e coach_profiles ficam intactos — só saem as versões de JOGADOR e as
  linhas de squad como jogador.
- Nenhum dos 30 é titular em 2026/27 nem tem versão calibrada
  (version_calibration = 0, version_playstyles = 0) — nenhum aviso
  de titular importante se aplica.
- Nenhum dos 30 está em special_evidence.json.

Guarda: as 249 triplas (person_id, club_id, season) são acrescentadas a
excluded_versions.json. ratings.py já filtra por (person, club, season),
então um rebuild não recria essas versões. enrich.py só filtra 2026/27,
mas sem versão no ratings o squad sozinho não vira carta.

Uso: python remove_nao_famosos.py [--dry-run]
Saída: remove_nao_famosos_report.json
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

REMOVE = {
    "Theodoros Zagorakis": "Q296452", "Yıldıray Baştürk": "Q76322",
    "Andreas Köpke": "Q154856", "Bodo Illgner": "Q833002",
    "Iván Helguera": "Q296975", "Olaf Thon": "Q366493",
    "Thomas Häßler": "Q155911", "Enzo Scifo": "Q221432",
    "Predrag Mijatović": "Q237964", "Stefan Reuter": "Q327285",
    "Sami Hyypiä": "Q192840", "Samuel Kuffour": "Q951342",
    "Vincent Candela": "Q299624", "Traianos Dellas": "Q313722",
    "Antonios Nikopolidis": "Q221138",
    "Jimmy Floyd Hasselbaink": "Q223176", "Ebbe Sand": "Q313913",
    "Emmanuel Olisadebe": "Q354346", "Rubén Baraja": "Q299488",
    "Damiano Tommasi": "Q350271", "Nihat Kahveci": "Q284359",
    "Juan Carlos Valerón": "Q311089", "Bernd Schneider": "Q152458",
    "Yuri Zhirkov": "Q184261", "Simon Kjær": "Q208638",
    "Roy Makaay": "Q152725", "Aggelos Charisteas": "Q109417",
    "Hasan Şaş": "Q313474", "Eric Carrière": "Q288053",
    "Vicente Rodríguez": "Q296180",
}
QIDS = sorted(REMOVE.values())


def ph(n):
    return ",".join("?" * n)


def stars(ovr):
    return max(1, min(5, 1 + sum(ovr >= x for x in (60, 68, 76, 84))))


def cut(dry_run=False):
    report = {"date": "2026-12-10", "decision": "Augusto 2026-12-10 04:54 -03",
              "scope": "30 nao-famosos: todas as versoes de jogador, todas as temporadas; pessoas e carreira de treinador preservadas",
              "dry_run": dry_run}
    base = sqlite3.connect((ROOT / "fd.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    h = sqlite3.connect(ROOT / "fd_history.sqlite")
    r = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    p = sqlite3.connect(ROOT / "fd_performance.sqlite")
    for db in (h, r, p):
        db.execute("PRAGMA foreign_keys=ON")

    def count(db, sql, args=()):
        return db.execute(sql, args).fetchone()[0]

    # --- validação dos QIDs (nome + DOB) ---
    validated = {}
    for name, qid in REMOVE.items():
        row = base.execute("SELECT name, birth_date FROM people WHERE id=?", (qid,)).fetchone()
        assert row, f"QID não encontrado: {name} {qid}"
        validated[name] = {"qid": qid, "db_name": row[0], "birth_date": row[1]}
    report["validated_qids"] = validated

    # --- alvos ---
    r.execute(f"CREATE TEMP TABLE cut_vids AS SELECT id, person_id, club_id, season, position, overall "
              f"FROM versions WHERE person_id IN ({ph(len(QIDS))})", QIDS)
    total = count(r, "SELECT count(*) FROM cut_vids")
    assert total == 249, f"total alvo {total} != 249"
    assert count(r, "SELECT count(*) FROM cut_vids WHERE season='2026/27'") == 0, "há versão 2026/27 inesperada"
    assert count(r, "SELECT count(*) FROM version_calibration vc JOIN cut_vids c ON c.id=vc.version_id") == 0, "alvo com calibração!"
    assert count(r, "SELECT count(*) FROM version_playstyles s JOIN cut_vids c ON c.id=s.version_id") == 0, "alvo com playstyle!"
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
    assert removed["attributes"] == total * 8, f"atributos {removed['attributes']} != {total*8}"
    assert removed["facecard_queue"] == total
    assert removed["squads"] == total, f"squads {removed['squads']} != {total}"
    report["removed"] = removed

    # --- triplas para excluded_versions.json (guarda de rebuild) ---
    rows = r.execute("SELECT person_id, club_id, season, position, overall FROM cut_vids ORDER BY person_id, season").fetchall()
    name_of = {qid: base.execute("SELECT name FROM people WHERE id=?", (qid,)).fetchone()[0] for qid in QIDS}
    new_entries = [{"person_id": pid, "club_id": cid, "club": club_titles.get(cid, cid),
                    "name": name_of[pid], "position": pos, "overall": ovr, "season": season}
                   for pid, cid, season, pos, ovr in rows]
    assert len(new_entries) == 249
    excluded = json.loads((ROOT / "excluded_versions.json").read_text(encoding="utf-8"))
    existing = {(v["person_id"], v["club_id"], v["season"]) for v in excluded["versions"]}
    assert not any((e["person_id"], e["club_id"], e["season"]) in existing for e in new_entries), "tripla já excluída"
    report["excluded_versions_before"] = len(excluded["versions"])
    if not dry_run:
        excluded["versions"].extend(new_entries)
        excluded["reason"] = (excluded["reason"] + " + 249 versoes historicas (todas as temporadas) dos 30 nao-famosos removidos por decisao do Augusto em 2026-12-10; pessoas e carreira de treinador preservadas.")
        (ROOT / "excluded_versions.json").write_text(json.dumps(excluded, ensure_ascii=False, indent=2), encoding="utf-8")
    report["excluded_versions_after"] = len(excluded["versions"])

    if not dry_run:
        # --- ratings (dependentes primeiro) ---
        r.execute(f"DELETE FROM version_playstyles WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        r.execute(f"DELETE FROM attributes WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        r.execute(f"DELETE FROM version_calibration WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        r.execute(f"DELETE FROM facecard_queue WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        r.execute(f"DELETE FROM career_playstyle_progress WHERE version_id IN ({ph(len(cut_ids))})", cut_ids)
        # club_ratings: recalcular (club, season) tocados a partir do que fica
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
        # --- history: só as linhas de squad como jogador ---
        h.execute(f"DELETE FROM squads WHERE person_id IN ({ph(len(QIDS))})", QIDS)
        h.commit()
        # --- performance ---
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
                      for a, db in (( "history", h), ("ratings", r), ("performance", p))},
        "foreign_key_errors": {a: len(db.execute("PRAGMA foreign_key_check").fetchall())
                               for a, db in (("history", h), ("ratings", r), ("performance", p))},
        "coaches_preserved": count(base, f"SELECT count(*) FROM coaches WHERE person_id IN ({ph(len(QIDS))})", QIDS),
        "coach_tenures_preserved": count(h, f"SELECT count(*) FROM coach_tenures WHERE person_id IN ({ph(len(QIDS))})", QIDS),
        "coach_profiles_preserved": count(r, f"SELECT count(*) FROM coach_profiles WHERE person_id IN ({ph(len(QIDS))})", QIDS),
    }
    report["after"] = after
    for db in (base, h, r, p):
        db.close()
    (ROOT / "remove_nao_famosos_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    cut(dry_run="--dry-run" in sys.argv)
