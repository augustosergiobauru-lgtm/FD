"""Carta do Karim Benzema 2026/27 no Al-Hilal (2026-12-10) — inclusão aprovada.

O QUE ERA O BURACO
-----------------
- O Benzema de verdade é Q1912 (DOB 1987-12-19, França). Ele tinha versões
  até 2024/25 (Al-Ittihad, OVR 73 FD-v0.2) e NENHUMA carta em 2025/26 nem
  2026/27: o histórico (fd_history.squads) para nele em 2024/25, porque a
  fonte OpenFootball/Reep não trouxe a transferência.
- Transferência confirmada: Reuters 02/02/2026, "Benzema moves to
  Al-Hilal following Al-Ittihad departure" — rescisão com o Al-Ittihad e
  contrato de 1,5 ano com o Al-Hilal, até o fim da temporada 2026/27
  (https://www.reuters.com/sports/soccer/benzema-moves-al-hilal-following-al-ittihad-departure-2026-02-02/).
- FC27 local (raw/fc27_full_players.csv, snapshot 12-09-2026, EA public
  ratings API via GitHub LakshmiKanth11/EA_FC_ANALYSIS) já o traz no
  Al Hilal com OVR 82: player_id 165153, ST, França, DOB 19-12-1987,
  PlayStyles "Finesse Shot, Precision Header, Low Driven Shot,
  Gamechanger, Incisive Pass, First Touch". Idade no snapshot: 38 anos
  (1987 passa no age-check do FC27full).

O QUE É CRIADO (só a carta 2026/27, nada de 2025/26)
----------------------------------------------------
- Linha de elenco em fd_history.squads (2026/27, SAU-PL, Q73965 Al Hilal
  SFC, Q1912, FW, França) — sem ela, um rebuild a partir do histórico
  apagaria a carta. O Al-Hilal JÁ existe em 2026/27 no catálogo (24
  versões, SAU-PL nível 1); nada de clube/liga precisou ser criado.
  Camisa 90 (Transfermarkt e SportPesa). Proveniência: source_title
  'Al Hilal SFC' e source_revid 1384278934, os mesmos das outras 24
  linhas do Al-Hilal (correção em fix_benzema_provenance.py — a primeira
  versão da linha tinha source_revid NULL e quebrava
  test_history.test_provenance; a evidência da transferência em si é a
  Reuters, registrada no relatório da carta).
- Versão em fd_ratings.versions com o MESMO id determinístico que o
  build geraria: sha256("Q1912|Q73965|2026/27")[:24] = 7211facc06695ba47d6f399f.
  OVR 82, método 'FC27-calibrated', raridade gold, confidence prior_only
  (o Ballon d'Or dele é de 2022, não vale para 2026/27).
- Atributos pelo método do projeto, ratings.estimate_target('FW', 82):
  pace 82, finishing 85, passing 77, dribbling 82, defending 52,
  physical 77, mentality 77, goalkeeping 32. NÃO foram copiados os
  números crus do FC27 (pace 69 etc.) — o projeto só usa o OVR da fonte
  e deriva os 8 atributos pelo estimate_target, como todas as outras
  cartas calibradas (ex.: Q3945419, FW 82, tem exatamente estes valores).
  OVR "antigo" registrado na calibração é 73, o estimate_target('FW',73)
  que a carta teria como FD-v0.2 na SAU-PL (liga forte, nível 1).
- version_calibration: source 'FC27', fc_id '165153', fc_overall 82,
  fd_overall 82, old_overall 73, ovr_changed 1, match_key
  'name+club+position (FC27 full; age-checked) — manual Benzema card
  2026-12-10'.
- PlayStyles do FC27full (coluna playstyles do CSV): Finesse Shot→curve,
  Precision Header→header, Low Driven Shot→clinical, Gamechanger→
  comeback, Incisive Pass→vision, First Touch→first_touch — todos nível 2
  (base, sem '+'), approved=1, com evidência JSON no formato das demais
  cartas. DESVIO DOCUMENTADO: o loader load_fc27_full ignora a coluna
  playstyles, por isso as cartas FC27full normalmente NÃO têm estilos
  (ex.: Q22278509, Al-Hilal, 0 estilos); aqui a coluna EXISTE e a tarefa
  pediu os PlayStyles do FC27, então eles foram usados com o mapeamento
  EA_TO_FD de calibrate_ratings.py.
- facecard_queue: linha pendente, como todas as versões (facecards
  seguem excluídas do trabalho — só a fila, sem arte).

O QUE NÃO FOI FEITO
-------------------
- 2025/26 (meio Al-Ittihad, meio Al-Hilal): fora do escopo aprovado,
  segue sem carta. É um buraco conhecido.
- Linha de performance (fd_performance.sqlite): não criada — a evidência
  de performance vem do parquet OpenFootball, não do FC27; a carta fica
  sem linha de performance, como outras 9.056 versões de 2026/27.
- club_ratings do Al-Hilal: NÃO recalculado — ele já estava defasado
  (73, calculado sobre os OVRs FD-v0.2 antes da calibração) e nenhuma
  rodada de calibração o atualiza; manter o comportamento existente.
- Nenhuma outra carta, OVR, liga, facecard, escudo ou formação tocada.

Uso: python3 add_benzema_card.py [--apply]  (dry-run por padrão)
"""
import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import ratings  # noqa: E402

PERSON_ID = "Q1912"
CLUB_ID = "Q73965"  # Al Hilal SFC
SEASON = "2026/27"
COMPETITION = "SAU-PL"
POSITION = "FW"
FC_ID = "165153"
FC_OVR = 82
TARGET_OVR = 82
REUTERS_URL = ("https://www.reuters.com/sports/soccer/benzema-moves-al-hilal-"
               "following-al-ittihad-departure-2026-02-02/")
VERSION_ID = hashlib.sha256(f"{PERSON_ID}|{CLUB_ID}|{SEASON}".encode()).hexdigest()[:24]

# EA PlayStyle (coluna playstyles do FC27full) -> FD style id (EA_TO_FD).
STYLES = [
    ("Finesse Shot", "curve"),
    ("Precision Header", "header"),
    ("Low Driven Shot", "clinical"),
    ("Gamechanger", "comeback"),
    ("Incisive Pass", "vision"),
    ("First Touch", "first_touch"),
]
MATCH_KEY = "name+club+position (FC27 full; age-checked) — manual Benzema card 2026-12-10"


def main(apply: bool):
    new_ovr, values = ratings.estimate_target(POSITION, TARGET_OVR)
    old_ovr, _old_values = ratings.estimate_target(POSITION, 73)
    assert new_ovr == 82 and old_ovr == 73, (new_ovr, old_ovr)
    assert VERSION_ID == "7211facc06695ba47d6f399f"
    attrs = dict(zip(ratings.ATTR, values))
    report = {
        "player": "Karim Benzema", "person_id": PERSON_ID,
        "club": "Al Hilal SFC", "club_id": CLUB_ID, "season": SEASON,
        "position": POSITION, "version_id": VERSION_ID,
        "ovr": new_ovr, "old_ovr_fd_v02": old_ovr, "method": "FC27-calibrated",
        "rarity": ratings.rarity(new_ovr), "attributes": attrs,
        "fc_source": {"file": "raw/fc27_full_players.csv", "player_id": FC_ID,
                      "ovr": FC_OVR, "snapshot": "2026-09-12",
                      "transfer_evidence": REUTERS_URL},
        "playstyles": [{"ea": ea, "fd": fd, "level": 2} for ea, fd in STYLES],
        "checks": {}, "applied": apply,
    }

    # ---- pré-condições (falham alto em dry-run e em apply) ----
    base = sqlite3.connect(ROOT / "fd.sqlite")
    person = base.execute(
        "SELECT name, birth_date, nationality FROM people WHERE id=?",
        (PERSON_ID,)).fetchone()
    report["checks"]["base_person"] = person
    assert person == ("Karim Benzema", "1987-12-19", "France"), person
    base.close()

    hist = sqlite3.connect(ROOT / "fd_history.sqlite")
    hp = hist.execute(
        "SELECT name, catalog_id FROM people WHERE id=?", (PERSON_ID,)).fetchone()
    report["checks"]["history_person"] = hp
    assert hp == ("Karim Benzema", "Q1912"), hp
    cs = hist.execute(
        "SELECT 1 FROM club_seasons WHERE season=? AND competition=? AND club_id=?",
        (SEASON, COMPETITION, CLUB_ID)).fetchone()
    report["checks"]["club_season_exists"] = bool(cs)
    assert cs, "Al-Hilal 2026/27 SAU-PL não está em club_seasons"
    sq = hist.execute(
        "SELECT 1 FROM squads WHERE person_id=? AND club_id=? AND season=?",
        (PERSON_ID, CLUB_ID, SEASON)).fetchone()
    report["checks"]["squad_row_already_exists"] = bool(sq)
    assert not sq, "já existe linha de elenco Benzema/Al-Hilal 2026/27"
    excluded = json.loads((ROOT / "excluded_versions.json").read_text(encoding="utf-8"))
    report["checks"]["excluded"] = any(
        v["person_id"] == PERSON_ID and v["club_id"] == CLUB_ID and v["season"] == SEASON
        for v in excluded["versions"])
    assert not report["checks"]["excluded"], "tripla está em excluded_versions.json"

    db = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    before_cards = db.execute(
        "SELECT count(*) FROM versions WHERE season=?", (SEASON,)).fetchone()[0]
    before_hilal = db.execute(
        "SELECT count(*) FROM versions WHERE club_id=? AND season=?",
        (CLUB_ID, SEASON)).fetchone()[0]
    before_styles = db.execute(
        "SELECT count(*) FROM version_playstyles WHERE approved=1").fetchone()[0]
    existing = db.execute(
        "SELECT 1 FROM versions WHERE id=? OR (person_id=? AND club_id=? AND season=?)",
        (VERSION_ID, PERSON_ID, CLUB_ID, SEASON)).fetchone()
    report["checks"]["version_already_exists"] = bool(existing)
    assert not existing, "versão já existe"
    report["before"] = {"cards_2026_27": before_cards, "hilal_2026_27": before_hilal,
                        "approved_playstyle_links_total": before_styles}

    if apply:
        hist.execute(
            "INSERT INTO squads(season, competition, club_id, person_id, shirt_number,"
            " position, nationality, nationality_source, stint, source_lang,"
            " source_title, source_revid) VALUES (?,?,?,?,90,?,?,?,'unknown','en',?,1384278934)",
            (SEASON, COMPETITION, CLUB_ID, PERSON_ID, POSITION, "France", "reuters",
             "Al Hilal SFC"))
        hist.commit()
        db.execute(
            "INSERT INTO versions VALUES (?,?,?,?,?,?,?,?,?,?)",
            (VERSION_ID, PERSON_ID, CLUB_ID, SEASON, POSITION, new_ovr,
             ratings.rarity(new_ovr), "prior_only", "FC27-calibrated", None))
        db.executemany(
            "INSERT INTO attributes VALUES (?,?,?)",
            [(VERSION_ID, a, v) for a, v in zip(ratings.ATTR, values)])
        db.execute("INSERT INTO facecard_queue(version_id) VALUES (?)", (VERSION_ID,))
        db.execute(
            "INSERT INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)",
            (VERSION_ID, "FC27", FC_ID, FC_OVR, new_ovr, old_ovr, None,
             "al hilal", MATCH_KEY, 1))
        for ea, fd_style in STYLES:
            ev = json.dumps(
                {"source": "FC27", "fc_id": FC_ID, "ea_style": ea,
                 "fd_style": fd_style, "level": 2, "match": MATCH_KEY},
                ensure_ascii=False)
            db.execute(
                "INSERT INTO version_playstyles VALUES (?,?,?,?,1)",
                (VERSION_ID, fd_style, 2, ev))
        db.commit()
        report["after"] = {
            "cards_2026_27": db.execute(
                "SELECT count(*) FROM versions WHERE season=?", (SEASON,)).fetchone()[0],
            "hilal_2026_27": db.execute(
                "SELECT count(*) FROM versions WHERE club_id=? AND season=?",
                (CLUB_ID, SEASON)).fetchone()[0],
            "approved_playstyle_links_total": db.execute(
                "SELECT count(*) FROM version_playstyles WHERE approved=1").fetchone()[0],
            "benzema_attributes_rows": db.execute(
                "SELECT count(*) FROM attributes WHERE version_id=?", (VERSION_ID,)).fetchone()[0],
            "benzema_styles_rows": db.execute(
                "SELECT count(*) FROM version_playstyles WHERE version_id=?", (VERSION_ID,)).fetchone()[0],
            "benzema_calibration_rows": db.execute(
                "SELECT count(*) FROM version_calibration WHERE version_id=?", (VERSION_ID,)).fetchone()[0],
            "squad_rows": hist.execute(
                "SELECT count(*) FROM squads WHERE person_id=? AND club_id=? AND season=?",
                (PERSON_ID, CLUB_ID, SEASON)).fetchone()[0],
        }
    hist.close()
    db.close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    rep = main(args.apply)
    if args.apply:
        (ROOT / "benzema_card_report.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=2))
