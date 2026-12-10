"""Corrige os 191 treinadores famosos para a formação REAL no banco
(ampliação do motor, 10/12/2026, decisão do Augusto).

Antes da ampliação o motor só aceitava 4-4-2/4-3-3/3-5-2, então a
formação gravada era a aproximação e a real ficava só em
coach_formations_evidence.json. Agora o motor aceita 19 formações,
incluindo todas as formações reais dos 191 (4-2-3-1, 3-4-2-1, 3-4-3,
3-4-1-2, 3-3-3-1, 5-3-2, 4-3-1-2 etc.), então a real passa a ser a
gravada em coaches.formation e coach_profiles.formation.

Não muda quem já estava exato, não inventa formação nova, não toca em
OVR/jogadores/ligas/facecards/nacionalidade/histórico.
Dry-run por padrão; rode com --apply.
"""
import json, pathlib, sqlite3, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from match import FORMATIONS  # noqa: E402

NOTE = "Formação real aplicada após ampliação do motor (10/12/2026); antes aproximada para {old}."

def main():
    dry = "--apply" not in sys.argv
    evidence = json.loads((ROOT / "coach_formations_evidence.json").read_text(encoding="utf-8"))
    changed = []
    for e in evidence:
        real, motor = e["formacao_real"], e["formacao_motor"]
        if real == motor:
            continue
        if real not in FORMATIONS:
            raise ValueError(f"formação real fora do motor: {e['nome']} {real}")
        changed.append(e)
    print(f"treinadores com formação a corrigir para a real: {len(changed)}")
    print("por formação real:", dict(Counter(e["formacao_real"] for e in changed)))
    if dry:
        print("dry-run: nada aplicado. Rode com --apply.")
        for e in changed[:10]:
            print(f"  {e['nome']}: {e['formacao_motor']} -> {e['formacao_real']}")
        return
    report_list = [{"person_id": e["person_id"], "nome": e["nome"],
                    "antes": e["formacao_motor"],
                    "formacao_real": e["formacao_real"]} for e in changed]
    with sqlite3.connect(ROOT / "fd.sqlite") as base, \
         sqlite3.connect(ROOT / "fd_ratings.sqlite") as ratings:
        coaches = {r[0] for r in base.execute("SELECT person_id FROM coaches")}
        for e in changed:
            pid = e["person_id"]
            assert pid in coaches, f"{pid} {e['nome']} não está em coaches"
            old = e["formacao_motor"]
            base.execute("UPDATE coaches SET formation=? WHERE person_id=?",
                         (e["formacao_real"], pid))
            ratings.execute(
                "UPDATE coach_profiles SET formation=? WHERE person_id=?",
                (e["formacao_real"], pid))
            if ratings.execute("SELECT changes()").fetchone()[0] == 0:
                raise ValueError(f"coach_profiles sem linha para {pid} {e['nome']}")
            e["formacao_motor"] = e["formacao_real"]
            obs = e.get("observacao") or ""
            e["observacao"] = (obs + " | " if obs else "") + NOTE.format(old=old)
        base.commit(); ratings.commit()
    (ROOT / "coach_formations_evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    # Arquivos brutos dos lotes: formacao_motor passa a ser a real também,
    # para não divergirem do consolidado.
    for f in ["raw/formacoes_lote1_inglaterra_franca.json",
              "raw/formacoes_lote2_espanha_italia_alemanha.json",
              "raw/formacoes_lote3_brasil_portugal_holanda_mexico_mls.json",
              "raw/formacoes_lote4_historicos.json"]:
        p = ROOT / f
        data = json.loads(p.read_text(encoding="utf-8"))
        for e in data:
            if e.get("formacao_real") in FORMATIONS:
                e["formacao_motor"] = e["formacao_real"]
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    report = {"corrigidos": len(changed),
              "por_formacao_real": dict(Counter(e["formacao_real"] for e in changed)),
              "lista": report_list}
    (ROOT / "expand_formations_motor_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"aplicados: {len(changed)}")

if __name__ == "__main__":
    main()
