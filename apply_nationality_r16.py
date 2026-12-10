"""Aplica as resolucoes de nacionalidade da rodada 16 (2026-12-09).

Fonte: nationality_r16_resolutions.json (pesquisa do subagente, com
evidencia Wikipedia por pessoa). Regras:
- resolved (13): nacionalidade unica confirmada -> aplica o codigo.
- dual_confirmed com sporting_code_or_null (21): dupla cidadania
  confirmada; o FD guarda uma unica nacionalidade por pessoa, por isso
  aplica a nacionalidade esportiva (a selecao que o jogador defende).
  A lista completa de cidadanias fica registrada em
  nationality_r16_applied.json, nao se perde.
- dual sem sporting (Brooklyn Ezeh, DEU/NGA, sem caps) e o ambiguo
  Victor Sanchez ficam pendentes — nao ha como escolher sem inventar.

Aplica em fd_history.sqlite (squads 2026/27 com nacionalidade NULL,
nationality_source='wikipedia'), idempotente. Atualiza
nationality_pending.json (36 -> 2) e remove do
history_unlinked_pending.json os 6 casos rejeitados na rodada 16
(history QID nao e jogador de futebol — ictiologo, jogador de
basquete, personagem Marvel, ator — ver history_r16_resolutions.json),
964 -> 958. Nao toca em mais nada.
Uso: /tmp/venv-fd/bin/python apply_nationality_r16.py"""
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent


def main():
    resolutions = json.loads((HERE / "nationality_r16_resolutions.json").read_text())
    pending = json.loads((HERE / "nationality_pending.json").read_text())
    pending_ids = {p["person_id"] for p in pending["people"]}
    to_apply = []
    for r in resolutions["resolved"]:
        assert r["person_id"] in pending_ids, r
        to_apply.append({"person_id": r["person_id"], "name": r["name"],
                         "code": r["nationality_code"], "kind": "single",
                         "codes": [r["nationality_code"]],
                         "evidence": r["evidence"], "source_url": r.get("source_url")})
    for d in resolutions["dual_confirmed"]:
        assert d["person_id"] in pending_ids, d
        code = d.get("sporting_code_or_null")
        if not code:
            print(f"SKIP (sem selecao): {d['name']} {d['person_id']} {d['codes']}")
            continue
        to_apply.append({"person_id": d["person_id"], "name": d["name"],
                         "code": code, "kind": "dual_sporting",
                         "codes": d["codes"], "evidence": d["evidence"],
                         "source_url": None})
    assert len(to_apply) == 34, len(to_apply)

    db = sqlite3.connect(HERE / "fd_history.sqlite")
    rows_updated = 0
    for r in to_apply:
        cur = db.execute(
            "UPDATE squads SET nationality=?, nationality_source='wikipedia' "
            "WHERE person_id=? AND season='2026/27' "
            "AND (nationality IS NULL OR trim(nationality)='')",
            (r["code"], r["person_id"]))
        rows_updated += cur.rowcount
        have = db.execute(
            "SELECT count(*) FROM squads WHERE person_id=? AND season='2026/27'",
            (r["person_id"],)).fetchone()[0]
        print(f"{r['person_id']} {r['name']}: {r['code']} ({r['kind']}) "
              f"linhas 2026/27={have} atualizadas={cur.rowcount}")
    db.commit()
    db.close()
    print(f"aplicadas={len(to_apply)} linhas de elenco atualizadas={rows_updated}")

    still = []
    for p in pending["people"]:
        if p["person_id"] == "Q106766052":  # Brooklyn Ezeh, DEU/NGA, sem caps
            still.append({**p, "reason": "wikidata_dual",
                          "wikidata_codes": ["DEU", "NGA"],
                          "note": "dual confirmada, sem selecao (uncapped); "
                                  "nao ha nacionalidade esportiva para escolher"})
        elif p["person_id"] == "Q141306669":  # Victor Sanchez, ambiguo
            still.append({**p, "reason": "ambiguous_name",
                          "note": "multiplos jogadores chamados Victor Sanchez; "
                                  "identidade QID nao corroborada"})
    assert len(still) == 2, len(still)
    by_reason = {}
    for p in still:
        by_reason[p["reason"]] = by_reason.get(p["reason"], 0) + 1
    (HERE / "nationality_pending.json").write_text(
        json.dumps({"total": 2, "by_reason": by_reason, "people": still},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    (HERE / "nationality_r16_applied.json").write_text(
        json.dumps({"applied": to_apply, "still_pending": still},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print("nationality_pending.json: total 36 -> 2")

    # Historico: os 6 rejeitados nao sao jogadores — saem da lista.
    hrej = json.loads((HERE / "history_r16_resolutions.json").read_text())
    rejected_ids = {r["history_id"] for r in hrej["rejected"]}
    hpend = json.loads((HERE / "history_unlinked_pending.json").read_text())
    kept = [p for p in hpend["people"] if p["history_id"] not in rejected_ids]
    assert len(hpend["people"]) - len(kept) == 6, "esperava remover 6"
    by_reason = {}
    for p in kept:
        by_reason[p["reason"]] = by_reason.get(p["reason"], 0) + 1
    (HERE / "history_unlinked_pending.json").write_text(
        json.dumps({"total": len(kept), "by_reason": by_reason, "people": kept},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"history_unlinked_pending.json: total 964 -> {len(kept)}")


if __name__ == "__main__":
    main()
