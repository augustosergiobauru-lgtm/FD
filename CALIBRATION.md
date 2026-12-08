# Calibração FD — passos 2 e 3 (branch `calibracao-passo-2-3`)

Base FD (OpenFootball/Reep) **não foi substituída**. Os passos abaixo só
completam e calibram o que já existia, com evidência. Nada foi inventado:
o que não tinha evidência segura ficou nulo/pendente e está listado em
`nationality_pending.json` e `history_unlinked_pending.json`.

## Passo 2a — nacionalidades faltantes: 580 → 100

`enrich.py` passou a preencher a nacionalidade de um `squads` sem valor
somente quando há evidência no próprio repo:

- `other_season`: a pessoa tem exatamente **um** código normalizado
  distinto em outras temporadas, e a base Reep, quando presente, concorda;
- `reep_base`: nenhuma outra temporada tem nacionalidade, e a base Reep
  dá um único código sem ambiguidade.

A normalização está em `nation_codes.py` (códigos FIFA onde existem,
senão ISO alpha-3; `United Kingdom`/GBR é ambíguo — ENG/SCO/WAL/NIR —
e nunca vira código). Valores existentes **não** foram reescritos; a
origem fica em `squads.nationality_source` (`ofb` / `other_season` /
`reep_base`).

Resultado (auditoria `2026/27`): **480 versões resolvidas, 100 pendentes.**

| Origem | Linhas de elenco preenchidas (todas as temporadas) |
|---|---|
| other_season | 4.100 |
| reep_base | 717 |

Pendentes (100 pessoas, ver `nationality_pending.json`):

| Motivo | Pessoas |
|---|---|
| sem evidência em nenhuma fonte | 70 |
| conflito: outra temporada x base Reep | 16 |
| conflito: várias nacionalidades em outras temporadas | 14 |

Os conflitos são, em geral, jogadores com dupla nacionalidade
(ex.: Obed Vargas MEX/USA, Elias Saad DEU/TUN) — não dá para adivinhar.

## Passo 2b — pessoas do histórico sem link: 1.247 → 1.126

`enrich.py` passou a ligar somente os pares de
`history_link_evidence.json`, verificados de novo a cada build
(nome, `birth_date` da base Reep, `wikidata` da base nulo). A regra é
estrita: nome + posição + nacionalidade **não bastam** — 37 candidatos
com esses três iguais tinham datas de nascimento diferentes e são
pessoas diferentes (ex.: Laurent Pichon, Daniel Graf, Martin Fischer).
O link fica em `people.catalog_id` com `people.link_source='dob_verified'`
(`test_history.py` só aceita esse caso além do QID exato).

Resultado: **121 ligados, 1.126 pendentes.**

Pendentes (ver `history_unlinked_pending.json`):

| Motivo | Pessoas |
|---|---|
| nenhum nome igual na base | 714 |
| nome igual, mas posição/nacionalidade não corroboram | 258 |
| nome ambíguo (várias pessoas com o mesmo nome) | 85 |
| data de nascimento diferente (pessoa diferente) | 37 |
| data de nascimento desconhecida de um dos lados | 31 |
| QID duplicado no Wikidata, precisa de revisão manual | 1 |

O caso de QID duplicado é Anastasios Chatzigiovanis (Q140224155 x
Q28474392, mesma data de nascimento 1997-05-31): **não** foi ligado,
pois ligá-lo quebraria `test_links`. Precisa de merge no Wikidata,
não de mudança de código.

## Passo 3 — calibração com FC 26 (OVR) e FC 27 (PlayStyles)

Script `calibrate_ratings.py`, fontes pinadas em `fc_sources.json`
(URL + sha256; os CSVs ficam em `raw/`, fora do git):

- **FC 26** — Hugging Face `Kishohar/footballIQ`, `ea_fc26_players.csv`,
  16.228 jogadores: só ajusta o **OVR**.
- **FC 27** — Kaggle `dahipoomjj/ea-fc-27-player-ratings-and-detailed-in-game-stats`,
  9.962 jogadores: traz **PlayStyles**; FC 26 é o fallback.

Correspondência segura: nome normalizado + clube normalizado + posição
ampla (GK/DF/MF/FW), com nacionalidade como desempate; precisa ser
**única**. Sem correspondência única, a versão fica como está.
Cartas especiais (`method != FD-v0.2`) nunca são tocadas. O OVR
calibrado usa a fórmula existente `ratings.estimate_target(pos, ovr)`
e fica registrado em `versions.method='FC26-calibrated'` e na tabela
`version_calibration` (origem, id FC, OVR FC, OVR FD anterior e novo).
PlayStyles usam só equivalências semânticas claras EA → FD
(`EA_TO_FD` no script; nível 3 para PlayStyle+, 2 para base),
respeitando posição (estilos de goleiro só para GK) e com evidência
gravada em `version_playstyles.evidence`. `RealCatalog.cards()` passou
a carregar essa evidência como `style_provenance`, para o catálogo
offline continuar funcionando.

Resultado (temporada 2026/27, 22.499 versões):

| | |
|---|---|
| OVR com correspondência única FC 26 | 3.451 (15,3%) |
| OVR alterado | 3.258 |
| OVR igual ao da simulação FD | 193 |
| OVR sem correspondência | 19.048 |
| Diferença FC26 − FD: média −2,48, mediana −2, mín −25, máx +16 | |
| Versões com PlayStyles novos | 3.717 |
| Linhas de PlayStyle aprovadas | 9.194 |
| — via FC 27 | 3.339 versões |
| — via FC 26 (fallback) | 1.732 versões |
| Estilos sem equivalente FD (não adivinhados) | Pinged Pass, Slide Tackle, Far Throw, Long Throw, Footwork, Enforcer |
| Estilos pulados por incompatibilidade de posição | 383 |

Pendentes de calibração: 19.048 versões sem correspondência segura —
esperado, pois FC 26/27 cobrem só as principais ligas e o FD tem
1.174 clubes. Entre as versões com OVR ≥ 75 (o teto da simulação FD),
1.662 seguem sem correspondência (ver `calibration_report.json`,
`pending_ovr_75plus`). Nenhuma versão ficou ambígua (0).

## Auditoria depois dos passos 2 + 3

`python audit_catalog.py --season 2026/27` (ver `audit_catalog_report.json`;
números atualizados depois da calibração 2, abaixo):

- `missing_nationality`: 580 → **100**
- `history_people_unlinked`: 1.247 → **1.126**
- `approved_playstyle_links`: 0 → **14.648**
- integridade ok em todas as bases, 0 erros de chave estrangeira
- `release_ready`: **false** (facecards adiados, fonte de performance
  não verificada, notas restantes são estimativas FD)

## Calibração 2 — aliases de clube + fallback por nome (08/12/2026, mesma branch)

O passo 3 tinha calibrado só 3.451 de 22.499 versões (15,3%). O teste do
Augusto mostrou o sintoma: **0 de 33 jogadores do Corinthians 2026/27**
calibrados, todos em OVR 73 Prata. A investigação encontrou **duas**
causas, não uma:

1. **Nomes de clube diferentes.** `norm_club()` não batia
   "SC Corinthians Paulista" com "Corinthians", "Inter Milan" com
   "Lombardia" (nome falso da EA), "AC Milan" com "Milano", "SS Lazio"
   com "Latium", "Atalanta BC" com "Bergamo", "Seattle Sounders FC" com
   "Sounders", "Newcastle United" com "Newcastle Utd", etc. A análise
   empírica (`/tmp/alias_analysis.py`) achou 156 pares de clubes com
   ≥3 jogadores de nome completo concordando — e 2 armadilhas que foram
   **excluídas**: aglomerados de transferência sem token em comum
   ("atlanta united" → "river plate", "sudtirol" → "juve stabia") e
   alvos degenerados ("gijon" → "r", "la coruna" → "").
   Correção em `calibrate_ratings.py`: tabela `CLUB_CANON` (152 aliases),
   remoção de parênteses ("(football)", "(Chile)"), `utd`→`united`,
   `munchen`→`munich`, e `clubs_equal()` (subconjunto de tokens, só para
   tokens distintivos — "rapid"/"union" genéricos nunca fundem clubes).
   A correspondência passou a usar índice por (nome, posição), em vez de
   varrer o arquivo FC inteiro por versão.
2. **O FC 26/27 não tem o Brasileirão.** O arquivo FC 26 não tem
   **nenhuma** linha de Corinthians, Palmeiras, Flamengo, Santos,
   Grêmio ou qualquer clube da Série A — só as copas Libertadores/
   Sudamericana. O FC 27 também não tem. Por isso o Corinthians **não
   pode** ser calibrado com FC 26/27: dos 33 jogadores, só 4 existem no
   FC 26 em outros clubes (Lingard no FC Seoul, Labyad no Dalian
   Yingbo, Pedro Milans no Peñarol, João Pedro no Radomiak Radom) e
   foram calibrados pelo fallback abaixo. Os outros 29 não existem em
   nenhum dos dois arquivos. Para calibrá-los falta outra fonte
   (ex.: base FC 25 do Sofifa, que inclui o Brasileirão — download no
   Kaggle exige autenticação; ou raspagem do Sofifa FC 26 completo).

**Fallback por nome (novo, só para quem não bateu pelo clube):** aceita
somente nome completo (≥2 tokens) **único** em (nome, posição) no FC,
com nacionalidade concordando quando conhecida e **ano de nascimento
igual quando conhecido dos dois lados** (base Reep × birthdate do FC 26).
Na simulação prévia: 3.279 aceitos, 3.260 com data de nascimento
verificada igual, 118 rejeitados por nacionalidade diferente (pessoas
diferentes com o mesmo nome — a trava funciona). Nomes de um token só
("Gabriel", "Matheus") nunca entram no fallback. A origem fica em
`version_calibration.match_key` =
`name+position+nationality+DOB (club differs)`.

Resultado acumulado (temporada 2026/27, 22.499 versões):

| | Passo 3 | Depois da calibração 2 |
|---|---|---:|
| OVR com correspondência FC 26 | 3.451 (15,3%) | **8.262 (36,7%)** |
| OVR alterado | 3.258 | **7.768 com OVR novo (+ 494 já iguais)** |
| Versões com PlayStyles novos | 3.717 | **+ 1.552 nesta rodada (14.648 links aprovados no total)** |
| Ainda sem correspondência (FD-v0.2) | 19.048 | **14.731** |
| Pendentes com OVR ≥ 75 | 1.662 | **908** |

Corinthians 2026/27: 33 jogadores, 4 calibrados (Lingard 74, Labyad 71,
Pedro Milans 70, João Pedro 64 — todos com data de nascimento verificada),
**29 ainda em OVR 73** por não existirem no FC 26/27. Os clubes mais
afetados pelo que sobrou são os de ligas ausentes do FC 26/27:
Johor Darul Ta'zim (58), Santos (49), Remo (45), Kashiwa Reysol (41),
Vissel Kobe (38), Mamelodi Sundowns (36), Grêmio (36), Vitória (34).
Ver `calibration_report.json` (`pending_by_club`, `corinthians`).

Nota sobre Harry Kane no catálogo offline (corrigido 08/12/2026): a base
FC26 dele é 89, e o `award_2026.json` (vitória no Ballon d'Or 2026,
verificada na imprensa em 26/10/2026) dava +14, levando o OVR do
catálogo a 99 — exagero confirmado pelo Augusto. O boost foi reduzido
para +3 (rank 1), +2 (rank 2–3) e +1 (rank 4–10), mesma escala para o
boost de temporada anterior, e o OVR final após qualquer boost de
premiação passou a ser capado em 94 para todos os jogadores
(`season_metadata.py: award_prior`). Depois da correção: Kane 94,
Haaland 94, Mbappé 94, Yamal 82, Messi 87; nenhum OVR acima de 94 no
catálogo. O teste `test_offline_catalog.py` foi atualizado de 99/98
para 94/94 com esse comentário.

## Calibração 3 — posições compatíveis (08/12/2026, mesma branch)

O teste do Augusto mostrou o sintoma: **Michael Olise 75 em 2026/27
no Bayern, mas 80 em 2024/25** — caiu sem motivo. A investigação
achou a causa no `calibrate_ratings.py`: a correspondência usava a
chave (nome, posição ampla), e o Olise está como **FW** no FD e como
**MF** (RM) no FC 26 (OVR 86). Pontas e alas vivem na fronteira
MF/FW e laterais na DF/MF, então a posição travava o encontro da
mesma pessoa. O problema era sistêmico, não só do Olise: a
distribuição de OVR 2026/27 tinha picos em 64 (6.571 versões) e 73
(6.695) — o alvo da simulação por banda de liga — e 192 clubes com
11+ versões tinham **todas** o mesmo OVR (ex.: Corinthians todo 73,
Kashiwa Reysol 41 jogadores todos 73). Ao todo, 13.924 quedas de
≥5 pontos entre temporadas consecutivas no banco inteiro, quase
todas por mudança de banda de liga na simulação (ex.: 75 → 66 ao
cair de liga top para segunda divisão), não por queda real do
jogador.

Correção em `calibrate_ratings.py` (nada de nota inventada):

- `match_idx()`: se a posição exata não acha correspondência única
  de clube, tenta posições compatíveis (DF↔MF, MF↔FW; GK só GK),
  com desempate por nacionalidade. A origem fica em
  `version_calibration.match_key='name+club+compatible_position'`.
- `match_fallback()`: a busca por nome agora varre todas as posições
  (antes só a do FD), mantidas as travas — nome completo único,
  nacionalidade concordando e ano de nascimento igual quando
  conhecidos. Chave registrada como
  `name+nationality+DOB (club/position differ)`.
- OVR continua vindo só do FC 26; a posição só serve para achar a
  mesma pessoa, nunca para inventar nota.

Resultado desta rodada (temporada 2026/27, 22.499 versões):

| | Antes (calib. 2) | Depois (calib. 3) |
|---|---|---:|
| OVR com correspondência FC 26 | 8.262 (36,7%) | **9.437 (41,9%)** |
| OVR alterado nesta rodada | — | **1.105** (+563 já iguais) |
| Links de PlayStyle aprovados | 14.648 | **16.796** (+2.148) |
| Ainda sem correspondência (FD-v0.2) | 14.731 | **13.626** |
| Pendentes com OVR ≥ 75 | 908 | **683** |
| Clubes uniformes (11+ versões, mesmo OVR) | 192 | **180** |

Olise: **75 → 86** em 2026/27 (Bayern, FW), FC 26 OVR 86, chave
`name+club+compatible_position`. A queda 80 (2024/25) → 75 era da
simulação por banda; o 80 de 2024/25 vinha de boost de premiação
naquela temporada. As temporadas antigas continuam sendo estimativas
FD por banda de liga — o FC 26 é um retrato atual e não pode calibrar
o passado sem anacronismo; a calibração cobre a temporada jogável
2026/27.

Casos corrigidos nesta rodada (top 20 por |novo − antigo|): David
Vazquez 73→49, Gbato Seloh Samuel 73→49, Gustavo Caraballo 73→50,
Connor Allan 73→52, Eric Klein 73→53, Riyad Mahrez 64→84, Julian
Hall 73→54, Kaito Matsuzawa 73→55, Mykhi Joyner 73→55, Orseer Achihi
73→55, Mohamed Salah 73→91, Saif Rajab 73→56, Jarrod Bowen 66→83,
Anderson Talisca 64→81, Calvin Harris 73→57, Kristian Fletcher
73→57, Taha Habroune 73→57, Tristan Brown 73→57, Finn Yeats 73→57,
Ruben Müller 75→59. Os três nomes grandes (Salah, Mahrez, Talisca)
foram conferidos: mesmo nome, mesma nacionalidade e mesma data de
nascimento nos dois lados — é a mesma pessoa num clube diferente
entre os dois retratos (o elenco FD 2026/27 traz Salah no Trabzonspor,
Mahrez no Al-Shamal e Talisca no Al Jazira). Ao todo, 1.379 versões
têm correção ≥10 pontos e 4.654 têm correção ≥5 (acumulado).

Ainda pendente: **13.626 versões sem correspondência**, quase todas de
ligas ausentes do FC 26/27 — Brasileirão (Corinthians segue com 29 de
33 em 73), J-League, e outras. A base FC 25 do Sofifa tem o
Brasileirão, mas o download no Kaggle exige login do Augusto
(tentativa sem login retorna 302 para a página de login) — sem isso,
não há como calibrar esses jogadores sem inventar nota. Clubes mais
afetados: Johor Darul Ta'zim (58), Santos (49), Remo (45), Kashiwa
Reysol (41), Vissel Kobe (38), Mamelodi Sundowns (36), Al Ahly (33),
Vitória (33), Gamba Osaka (33), JEF United Chiba (32).

## Como reproduzir

```sh
python fetch.py && python build.py && python -m unittest -v test_build
python enrich.py && python ratings.py && python playstyles.py
python performance_evidence.py fd_ratings.sqlite raw/ofb fd_performance.sqlite
python calibrate_ratings.py
python catalog_release.py --output /tmp/fd-release --as-of 2026-12-08
python -m unittest discover -v
python audit_catalog.py --season 2026/27
```

Os arquivos FC 26/27 precisam estar em `raw/fc26_players.csv` e
`raw/fc27_players_database.csv` (ver `fc_sources.json` para URLs e
sha256). `calibrate_ratings.py` não baixa nada.
