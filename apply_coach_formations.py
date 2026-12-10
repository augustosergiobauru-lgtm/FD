"""Aplica formações de treinadores famosos com fonte (rodada formações, 10/12/2026).

Regras:
- Só entra quem tem person_id em fd.sqlite coaches E fonte com URL.
- Excluídos: provisórios do lote 1, pendentes sem fonte, person_id nulo/ambíguo,
  e IDs validados como pessoa errada (Niko Kovac: IDs do banco são de 2005, o
  treinador n. 1971 não existe no banco; Míchel Q558689: n. 1963, outro Míchel).
- Incluídos após validação no banco (os lotes diziam "sem person_id", mas existem):
  Tite Q40652 (n. 1961) e Quique Sánchez Flores Q352313 (n. 1965).
- Conflitos entre lotes, decisão documentada em coach_formations_evidence.json:
  ten Hag -> 4-2-3-1 (Man Utd/Leverkusen, lote 1); Xabi Alonso -> 3-4-2-1
  (Leverkusen, lote 1); Marco Rose -> 4-4-2 (lote 2); Jorge Jesus -> 4-2-3-1
  (lote 3); Adi Hütter -> 4-2-3-1 real (motor 4-4-2 nos dois lotes);
  Rúben Amorim -> 3-4-2-1 (lotes 1 e 3); Matthias Jaissle -> 4-2-3-1
  (declaração do próprio, lote 4).
- formation gravada no banco é a formação REAL (que é também do motor,
  desde a ampliação de 10/12/2026 para 19 formações); antes da ampliação
  era a aproximação (4-4-2/4-3-3/3-5-2) e a real ficava só na evidência.
  coach_profiles.status -> 'reviewed' só nos definidos; resto continua
  'pending_review'. Demais treinadores: formação sorteada aleatoriamente
  na hora do jogo entre TODAS as formações do motor (decisão Augusto
  07/12/2026).
"""
import json, pathlib, sqlite3, sys
ROOT = pathlib.Path(__file__).resolve().parent
ENGINE = {"4-4-2", "4-3-3", "3-5-2", "4-2-3-1", "4-1-4-1", "4-2-2-2",
          "4-1-2-1-2", "3-4-3", "3-4-2-1", "3-4-1-2", "3-3-3-1",
          "5-3-2", "5-4-1", "5-2-3", "4-5-1", "4-4-1-1", "3-6-1",
          "4-3-2-1", "4-3-1-2"}
FILES = [
    "raw/formacoes_lote1_inglaterra_franca.json",
    "raw/formacoes_lote2_espanha_italia_alemanha.json",
    "raw/formacoes_lote3_brasil_portugal_holanda_mexico_mls.json",
    "raw/formacoes_lote4_historicos.json",
]
# person_id -> (formacao_real, formacao_motor, filosofia, fonte_url, observacao)
OVERRIDE = {
    "Q2844569": ("4-2-3-1", "4-4-2", "Posse de bola, pressão alta", "https://www.sportsdunia.com/football-analysis/erik-ten-hag-tactics-manager", "Conflito lotes 1 (4-2-3-1) x 3 (4-3-3); mantido 4-2-3-1, o mais usado no Man Utd/Leverkusen."),
    "Q208104": ("3-4-2-1", "3-5-2", "Posse de bola, alas/wing-backs", "https://dot-score.com/en/coach/9dn1m1ghg5xmoep/xabi-alonso", "Conflito lotes 1 (3-4-2-1) x 2 (3-4-3); motor 3-5-2 nos dois."),
    "Q542990": ("4-4-2", "4-4-2", "Pressão alta/contra-pressão, transições verticais rápidas", "https://www.fantasyfootballscout.co.uk/2026/06/29/what-can-fpl-managers-expect-from-bournemouth-boss-marco-rose", "Conflito lote 1 provisório (4-2-3-1) x lote 2 (4-4-2); mantido lote 2."),
    "Q527550": ("4-2-3-1", "4-4-2", "pressão alta, intensidade, passes verticais rápidos", "https://www.sportsdunia.com/football-analysis/jorge-jesus-tactics", "Conflito lote 3 (4-2-3-1) x lote 4 (4-4-2); motor 4-4-2 nos dois."),
    "Q362506": ("4-2-3-1", "4-4-2", "Pressão alta e intensa, domínio do meio-campo", "https://www.2dareis2do.co.uk/news/who-adi-hutter-former-monaco-boss-linked-tottenham-hotspur-position", "Lote 1: 4-2-3-1; lote 2: 4-4-2 no Frankfurt; motor 4-4-2 nos dois."),
    "Q368682": ("3-4-2-1", "3-5-2", "posse de bola, pressão alta", "https://champsquads.com/2026/12/01/ruben-amorim/", "Lotes 1 e 3: 3-4-2-1; lote 2: 3-4-3; motor 3-5-2 em todos."),
    "Q690028": ("4-2-3-1", "4-4-2", "pressão alta e transições ofensivas", "https://www.transfermarkt.co.uk/matthias-jaissle/profil/trainer/45555/sort/points", "Lote 1: 4-4-2 losango; lote 4: 4-2-3-1, declaração do próprio no Al-Ahli; motor 4-4-2 nos dois."),
}
# Adições validadas no banco que os lotes marcaram como sem person_id
EXTRA = [
    {"nome": "Tite", "person_id": "Q40652", "formacao_real": "4-2-3-1", "formacao_motor": "4-4-2", "filosofia": "solidez defensiva, circulação rápida", "fonte_url": "https://learning.coachesvoice.com/world-cup-brazil-tite-neymar/", "observacao": "Lote 3 dizia sem person_id, mas Q40652 (n. 1961) existe em coaches."},
    {"nome": "Quique Sánchez Flores", "person_id": "Q352313", "formacao_real": "5-3-2", "formacao_motor": "4-4-2", "filosofia": "Compacto e pragmático, contra-ataques, presença na área", "fonte_url": "https://nigeriasport.ng/news/elche-alaves-tactical-analysis-la-liga", "observacao": "Lote 2 dizia sem person_id, mas Q352313 (n. 1965) existe em coaches."},
]
EXCLUDE_IDS = {
    # provisórios lote 1 (fonte fraca/única)
    "Q2410614", "Q3082153", "Q123584452", "Q1444714", "Q111889218", "Q136368685",
    "Q131452135",  # Hugo Oliveira: provisório + ambiguidade
    # pendentes sem fonte
    "Q316704", "Q2833638", "Q121891089", "Q3189545", "Q456652", "Q105071491",
    "Q2180092", "Q131143401", "Q877918", "Q19607020",
    # person_id validado como pessoa errada / ausente como treinador
    "Q135424962",  # Niko Kovac n. 2005; o treinador n. 1971 não existe no banco
    "Q558689",  # Míchel n. 1963; o treinador do Girona é Míchel Sánchez n. 1975
}
EXCLUDE_NAMES = {"Niko Kovac", "Míchel"}

def load():
    out = {}
    for f in FILES:
        data = json.loads((ROOT / f).read_text(encoding="utf-8"))
        for e in data:
            pid = e.get("person_id")
            if not pid or pid in EXCLUDE_IDS or e.get("nome") in EXCLUDE_NAMES:
                continue
            if e.get("status") in ("pendente", "provisorio"):
                continue
            if not e.get("formacao_motor") or not e.get("fonte_url"):
                continue
            # Motor ampliado (10/12/2026): a formação gravada é a real, não
            # mais a aproximação antiga. Sem isso um re-run reverteria os
            # 191 para 4-4-2/4-3-3/3-5-2.
            if e.get("formacao_real") in ENGINE:
                e = dict(e, formacao_motor=e["formacao_real"])
            if pid in OVERRIDE:
                real, motor, phil, url, obs = OVERRIDE[pid]
                e = dict(e, formacao_real=real, formacao_motor=motor,
                         filosofia=phil, fonte_url=url, observacao=obs)
            if pid in out:
                # mescla: não perde filosofia/fonte de lote posterior
                old = out[pid]
                if not old.get("filosofia") and e.get("filosofia"):
                    old["filosofia"] = e["filosofia"]
                if e.get("observacao"):
                    old["observacao"] = (old.get("observacao") or "") + " | " + e["observacao"]
            else:
                out[pid] = e
    for e in EXTRA:
        out[e["person_id"]] = e
    return out

def main():
    dry = "--apply" not in sys.argv
    entries = load()
    with sqlite3.connect(ROOT / "fd.sqlite") as base, \
         sqlite3.connect(ROOT / "fd_ratings.sqlite") as ratings:
        coaches = {r[0] for r in base.execute("SELECT person_id FROM coaches")}
        people = {r[0]: r[1] for r in base.execute("SELECT id, name FROM people")}
        valid, invalid = [], []
        for pid, e in sorted(entries.items(), key=lambda kv: kv[1]["nome"]):
            if pid not in coaches:
                invalid.append((pid, e["nome"], "não está na tabela coaches"))
            elif e["formacao_motor"] not in ENGINE:
                invalid.append((pid, e["nome"], "formação do motor inválida"))
            else:
                valid.append((pid, e))
        print(f"validados: {len(valid)} | rejeitados na validação: {len(invalid)}")
        for pid, name, why in invalid:
            print(f"  REJEITADO {pid} {name}: {why}")
        if dry:
            print("dry-run: nada aplicado. Rode com --apply.")
            return
        for pid, e in valid:
            base.execute("UPDATE coaches SET formation=?, philosophy=? WHERE person_id=?",
                         (e["formacao_motor"], e.get("filosofia"), pid))
            ratings.execute(
                "INSERT INTO coach_profiles(person_id, formation, philosophy, status) "
                "VALUES (?,?,?,'reviewed') ON CONFLICT(person_id) DO UPDATE SET "
                "formation=excluded.formation, philosophy=excluded.philosophy, status='reviewed'",
                (pid, e["formacao_motor"], e.get("filosofia")))
        base.commit(); ratings.commit()
        print(f"aplicados: {len(valid)}")
        # arquivo de evidência consolidado
        evidence = [
            {"person_id": pid, "nome": e["nome"], "nome_banco": people.get(pid),
             "formacao_real": e["formacao_real"], "formacao_motor": e["formacao_motor"],
             "filosofia": e.get("filosofia"), "fonte_url": e["fonte_url"],
             "observacao": e.get("observacao"), "clube": e.get("clube")}
            for pid, e in valid
        ]
        (ROOT / "coach_formations_evidence.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
        from collections import Counter
        print("por formação do motor:", dict(Counter(e["formacao_motor"] for _, e in valid)))
        print("com filosofia:", sum(1 for _, e in valid if e.get("filosofia")))
        print("coaches com formação (fd.sqlite):",
              base.execute("SELECT count(*) FROM coaches WHERE formation IS NOT NULL").fetchone()[0])
        print("coach_profiles reviewed (fd_ratings):",
              ratings.execute("SELECT count(*) FROM coach_profiles WHERE status='reviewed'").fetchone()[0])

if __name__ == "__main__":
    main()
