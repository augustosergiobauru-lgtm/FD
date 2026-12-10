"""Remoção da 2ª lista de Ícones (nomes pré-2000) — aprovado por Augusto em 2026-12-10.

MANTER como Ícone (13, criados em outra tarefa — NÃO tocados aqui):
Gerson, Lineker, Rush, Djalma Santos, Valderrama, Ademir, Vavá, Tostão,
Clodoaldo, Domingos da Guia, Leônidas, Dunga, Brian Laudrup.

REMOVER (60): os nomes abaixo saem da lista de candidatos a Ícone e, no
banco, do catálogo jogável — seguindo o padrão dos cortes anteriores
(remover versões; NÃO apagar identidade/histórico da base).

Achado verificado antes de aplicar (ver remove_icones2_report.json):
todos os 60 têm 0 versões em fd_ratings.sqlite (todas as temporadas,
inclusive 2026/27), 0 linhas de squad em fd_history.sqlite e 0 linhas
de performance. Ou seja, nenhum deles jamais entrou no catálogo jogável:
não há carta, elenco ou performance para apagar, e nada é acrescentado
a excluded_versions.json (que só guarda triplas pessoa/clube/temporada
de versões 2026/27 removidas — não há tripla aqui).

Eles só existem como identidade na base fd.sqlite (people/players, 60;
coaches, 44 — 22 linhas de coach_tenures os referenciam como técnicos).
Apagar essas identidades quebraria o histórico de técnicos e a base
Reep/OpenFootball, que os cortes anteriores nunca tocaram. Por isso a
identidade fica — a remoção efetiva é: fora da lista de candidatos a
Ícone (arquivo .md) e fora de qualquer geração futura de candidatos
(historical_candidates.py só propõe quem tem versão com award_supported;
com 0 versões, eles não podem ser re-propostos).

Uso: python remove_icones2.py [--dry-run]
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIST_PATH = (ROOT / "../../files/lista-completa-icones.md").resolve()

# nome -> (QID, DOB) validados contra fd.sqlite people (nome + birth_date)
REMOVE = {
    "Uwe Seeler": ("Q44470", "1936-11-05"),
    "Johan Neeskens": ("Q233819", "1951-09-15"),
    "Rob Rensenbrink": ("Q311393", "1947-07-03"),
    "Gunnar Nordahl": ("Q110111", "1921-10-19"),
    "Nils Liedholm": ("Q312633", "1922-10-08"),
    "Peter Shilton": ("Q244799", "1949-09-18"),
    "Sandro Mazzola": ("Q314856", "1942-11-08"),
    "Luis Suárez Miramontes": ("Q270367", "1935-05-02"),
    "Paco Gento": ("Q493081", "1933-10-21"),
    "Dragan Džajić": ("Q297357", "1946-05-30"),
    "Fritz Walter": ("Q22717", "1920-10-31"),
    "Helmut Rahn": ("Q60691", "1929-08-16"),
    "John Charles": ("Q312404", "1931-12-27"),
    "Tom Finney": ("Q352338", "1922-04-05"),
    "Juan Alberto Schiaffino": ("Q332064", "1925-07-28"),
    "Zizinho": ("Q207085", "1921-09-14"),
    "Paul Breitner": ("Q44458", "1951-09-05"),
    "Berti Vogts": ("Q828203", "1946-12-30"),
    "Wolfgang Overath": ("Q44688", "1943-09-29"),
    "Andreas Brehme": ("Q159045", "1960-11-09"),
    "Rudi Völler": ("Q44464", "1960-04-13"),
    "Pierre Littbarski": ("Q47516", "1960-04-16"),
    "Dominique Rocheteau": ("Q433193", "1955-01-14"),
    "Marius Trésor": ("Q313405", "1950-01-15"),
    "Maxime Bossis": ("Q472740", "1955-06-25"),
    "Jan Ceulemans": ("Q312618", "1957-02-28"),
    "Paul Van Himst": ("Q362322", "1943-10-02"),
    "Eric Gerets": ("Q363141", "1954-05-18"),
    "Nándor Hidegkuti": ("Q166035", "1922-03-03"),
    "József Bozsik": ("Q318752", "1925-11-28"),
    "Paulo César Caju": ("Q552922", "1949-06-16"),
    "Bryan Robson": ("Q296583", "1957-01-11"),
    "Glenn Hoddle": ("Q296666", "1957-10-27"),
    "Chris Waddle": ("Q352878", "1960-12-14"),
    "Geoff Hurst": ("Q212738", "1941-12-08"),
    "Alan Ball": ("Q310058", "1945-05-12"),
    "Martin Peters": ("Q505028", "1943-11-08"),
    "Jimmy Johnstone": ("Q454251", "1944-09-30"),
    "Billy McNeill": ("Q526300", "1940-03-02"),
    "Karlheinz Förster": ("Q62091", "1958-07-25"),
    "Guido Buchwald": ("Q77305", "1961-01-24"),
    "Hans-Peter Briegel": ("Q437341", "1955-10-11"),
    "Felix Magath": ("Q153293", "1953-07-26"),
    "Bernd Schuster": ("Q44389", "1959-12-22"),
    "Toni Schumacher": ("Q157847", "1954-03-06"),
    "Jean-Marie Pfaff": ("Q155065", "1953-12-04"),
    "Michel Preud'homme": ("Q315992", "1959-01-24"),
    "Franky Van der Elst": ("Q312619", "1961-04-30"),
    "Ludo Coeck": ("Q1381542", "1955-09-25"),
    "René Vandereycken": ("Q1347154", "1953-07-22"),
    "Morten Olsen": ("Q310103", "1949-08-14"),
    "Preben Elkjær": ("Q167393", "1957-09-11"),
    "Henrik Larsen": ("Q718900", "1966-05-17"),
    "John Sivebæk": ("Q514329", "1961-10-25"),
    "Billy Wright": ("Q223234", "1924-02-06"),
    "Nat Lofthouse": ("Q351978", "1925-08-27"),
    "Johnny Rep": ("Q313382", "1951-11-25"),
    "Telmo Zarra": ("Q312408", "1921-01-20"),
    "José Santamaría": ("Q503248", "1929-07-31"),
    "Alcides Ghiggia": ("Q352611", "1926-11-22"),
}

KEPT = ["Gerson", "Lineker", "Rush", "Djalma Santos", "Valderrama", "Ademir",
        "Vavá", "Tostão", "Clodoaldo", "Domingos da Guia", "Leônidas", "Dunga",
        "Brian Laudrup"]


def run(dry_run=False):
    report = {"date": "2026-12-10", "dry_run": dry_run,
              "kept_icons": KEPT, "removed_count": len(REMOVE)}
    base = sqlite3.connect(f"file:{ROOT/'fd.sqlite'}?mode=ro", uri=True)
    hist = sqlite3.connect(f"file:{ROOT/'fd_history.sqlite'}?mode=ro", uri=True)
    rat = sqlite3.connect(f"file:{ROOT/'fd_ratings.sqlite'}?mode=ro", uri=True)
    perf = sqlite3.connect(f"file:{ROOT/'fd_performance.sqlite'}?mode=ro", uri=True)
    ev = json.loads((ROOT / "special_evidence.json").read_text(encoding="utf-8"))
    icon_qids = {i["person_id"] for i in ev.get("icons", [])}

    verified, problems = [], []
    for name, (qid, dob) in sorted(REMOVE.items()):
        row = base.execute(
            "SELECT name, birth_date FROM people WHERE id=?", (qid,)).fetchone()
        if not row:
            problems.append(f"{name} {qid}: sem identidade na base")
            continue
        if row[1] != dob:
            problems.append(f"{name} {qid}: DOB {row[1]} != {dob}")
        counts = {
            "versions_all": rat.execute(
                "SELECT count(*) FROM versions WHERE person_id=?", (qid,)).fetchone()[0],
            "versions_2026_27": rat.execute(
                "SELECT count(*) FROM versions WHERE person_id=? AND season='2026/27'",
                (qid,)).fetchone()[0],
            "squads": hist.execute(
                "SELECT count(*) FROM squads WHERE person_id=?", (qid,)).fetchone()[0],
            "performance": perf.execute(
                "SELECT count(*) FROM evidence WHERE person_id=?", (qid,)).fetchone()[0],
            "players_row": base.execute(
                "SELECT count(*) FROM players WHERE person_id=?", (qid,)).fetchone()[0],
            "coaches_row": base.execute(
                "SELECT count(*) FROM coaches WHERE person_id=?", (qid,)).fetchone()[0],
            "coach_tenures": hist.execute(
                "SELECT count(*) FROM coach_tenures WHERE person_id=?", (qid,)).fetchone()[0],
        }
        if counts["versions_all"] or counts["squads"] or counts["performance"]:
            problems.append(f"{name} {qid}: tem dados jogáveis {counts} — abortar")
        if qid in icon_qids:
            problems.append(f"{name} {qid}: já é Ícone aprovado — abortar")
        verified.append({"name": name, "person_id": qid, "dob": dob,
                         "base_name": row[0], **counts})
    assert not problems, f"problemas de validação: {problems}"
    report["verified"] = verified
    report["totals"] = {
        "versions_removed": 0, "squads_removed": 0, "performance_removed": 0,
        "identities_kept_in_base": len(verified),
        "coach_tenures_referencing_them_kept": sum(v["coach_tenures"] for v in verified),
    }

    # --- lista de candidatos (.md): só a linha do Tier 2 sem versão ainda
    # traz 16 desses 60 nomes; os outros 44 já saíram quando o Tier 3 foi
    # removido do arquivo em 2026-12-10.
    text = LIST_PATH.read_text(encoding="utf-8")
    present = [v["name"] for v in verified if v["name"] in text]
    report["in_candidate_list_before"] = present
    assert len(present) == 16, f"esperava 16 nomes no arquivo, achei {len(present)}: {present}"
    new_text = text
    for name in present:
        # remover o token "Nome 90, " ou ", Nome 89." no fim da lista
        new_text = new_text.replace(f"{name} 90, ", "").replace(f"{name} 89, ", "")
        new_text = new_text.replace(f", {name} 89.", ".")
    # limpar dupla vírgula / espaço que possa sobrar
    new_text = new_text.replace(", ,", ",").replace("  ", " ")
    still = [v["name"] for v in verified if v["name"] in new_text]
    assert not still, f"nomes ainda no arquivo: {still}"
    report["in_candidate_list_after"] = []
    report["list_note"] = ("Tier 2 sem versão: removidos 16 nomes; os outros 44 já "
                           "não estavam no arquivo (Tier 3 removido antes).")
    if not dry_run:
        LIST_PATH.write_text(new_text, encoding="utf-8")

    # --- auditoria (só leitura; não reescreve audit_catalog_report.json
    # para não disputar o arquivo com a tarefa paralela da 1ª lista)
    import audit_catalog
    audit = audit_catalog.audit(ROOT, "2026/27")
    report["audit"] = {
        "cards_2026_27": audit["season_coverage"]["cards"],
        "distinct_players_2026_27": audit["season_coverage"]["distinct_players"],
        "integrity": audit["integrity"],
        "release_ready": audit["release_ready"],
        "icons_in_special_evidence": len(ev.get("icons", [])),
    }
    (ROOT / "remove_icones2_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run(dry_run="--dry-run" in sys.argv)
