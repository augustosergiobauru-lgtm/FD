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

## Auditoria depois dos passos 2 + 3 e da calibração 4

`python audit_catalog.py --season 2026/27` (ver `audit_catalog_report.json`;
números atualizados depois da calibração 2 e da calibração 4, abaixo):

- `missing_nationality`: 580 → **100**
- `history_people_unlinked`: 1.247 → **1.126**
- `approved_playstyle_links`: 0 → **16.796**
- OVR com correspondência: 3.451 (início) → **9.687** (9.437 FC 26 + 250
  eFootball), de 22.499; ainda FD-v0.2: **13.397**
- Clubes uniformes (11+ versões, mesmo OVR): 192 → **179** (os clubes
  brasileiros já eram quase todos não-uniformes desde a calibração 3,
  via fallback de jogadores em clubes estrangeiros)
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
Vitória (33), Gamba Osaka (33), JEF United Chiba (32). **Atualização:
a calibração 4 (abaixo) resolveu o Brasileirão com o eFootball — o
FC 25 não foi mais necessário para esses clubes.**

## Calibração 4 — eFootball, cartas base (08/12/2026, mesma branch)

O FC 26/27 não tem Brasileirão, J-League e outras ligas: 13.626
versões seguiam FD-v0.2. O banco de dados do eFootball (Konami) tem o
Brasileirão, então suas cartas **base** foram usadas como segunda fonte
de calibração — nunca POTM / especial / evento (OVR 90–93 inflado).
Fonte pinada em `raw/efootball_base.csv` (418 linhas, 14 clubes da
Série A, coletados em 08/12/2026 das páginas de time do
efootballdb.com; ver `fc_sources.json` — sem sha256, pois a coleta foi
via navegador, com data e URLs pinadas). Só versões ainda FD-v0.2
foram tocadas; versões FC26-calibradas nunca são sobrescritas.

**Conversão de escala.** O OVR do eFootball não é copiado direto: foi
ajustado por regressão linear (OLS aparada) sobre os jogadores
presentes nas duas bases (n=56, FC26 = **−21,78 + 1,329 × eFoot**,
R²=0,815, MAE 1,50, máx|res| 3,2; faixa do ajuste eFoot 71–85, então
valores abaixo de 71 são extrapolação — registrado, não escondido) e
limitado a [48, 94] (94 = teto do boost de premiação). O OVR
convertido é o alvo passado a `ratings.estimate_target()`; fica
registrado em `versions.method='eFootball-calibrated'` e na tabela
`version_calibration` (origem `eFootball`, `fc_id`
`efootballdb-team-<id>`, `fc_overall` = OVR convertido, `match_key`
com o OVR base entre parênteses). O eFootball não traz PlayStyles.

**Correspondência segura** (nome + clube + posição, com posições
compatíveis DF↔MF, MF↔FW, como na calibração 3), em três níveis:

1. nome normalizado exato + clube + posição (201 versões);
2. nome FD de um token só: o token é o primeiro token de **exatamente
   um** jogador do eFootball naquele clube (ex.: FD `Gabriel` →
   `Gabriel Paulista`, com data de nascimento 1990-11-26 confirmando;
   FD `Neymar` → `Neymar Jr`; FD `Emerson` → `Emerson Royal`).
   Rejeitado quando o token é compartilhado (FD `André` no
   Corinthians: Ramalho, Carrillo e Luís; FD `Matheus`: Bidu, Pereira
   e Donelli; FD `Hugo` não precisou — o eFootball tem um `Hugo`
   próprio, além de `Hugo Souza`, e bateu exato);
3. nome FD completo + nome eFootball de um token só = último token do
   FD, único naquele clube (ex.: FD `Guilherme Arana` → `Arana`, FD
   `Giorgian de Arrascaeta` → `Arrascaeta`, FD `Lucas Paquetá` →
   `Paquetá` — este só aparece nas divergências, abaixo).

Sem correspondência única, a versão fica como está.

**Clubes que NÃO puderam ser usados.** Palmeiras, Cruzeiro,
Botafogo, Coritiba, Internacional e RB Bragantino servem snapshots
obsoletos no efootballdb (rastreados em 16–17/11/2026, OVRs ~10 abaixo
da escala fresca — reabrir devolve a mesma cópia em cache); o elenco
do Remo no eFootball é fictício (nomes inventados como `Batatinha
Delfim`), então nenhum jogador real casa. Fallback documentado para
os obsoletos: cartas Standard jogador a jogador no pesdb.net (não
feito nesta rodada). As páginas de time do pesmaster **não** foram
usadas: os OVRs delas ficam ~3–4 acima da base do efootballdb para os
mesmos jogadores (ex.: Hugo Souza 80 no pesmaster, 76 no efootballdb).
Santos, Fluminense e Athletico-PR vieram de snippets do índice de
busca das URLs literais do efootballdb (não de abertura fresca) —
reverificar na próxima atualização.

Resultado desta rodada (temporada 2026/27, 22.499 versões):

| | Antes (calib. 3) | Depois (calib. 4) |
|---|---|---:|
| OVR com correspondência (FC 26 + eFootball) | 9.437 (41,9%) | **9.687 (43,1%)** |
| — via eFootball nesta rodada | — | **250 (229 com OVR alterado, 21 iguais)** |
| Ainda sem correspondência nenhuma | 13.062 | **12.813** |
| Ainda FD-v0.2 (método) | 13.626 | **13.397** |
| Pendentes com OVR ≥ 75 | 683 | **683** (nenhum era do Brasileirão — todos tinham 73) |
| Diferença eFootball-convertido − FD: média +0,78, mediana +1, mín −11, máx +9 | | |

Calibrados por clube nesta rodada: Santos 31, Fluminense 28, Flamengo
22, Bahia 22, Athletico Paranaense 21, Vasco 20, Corinthians 20, São
Paulo 19, Chapecoense 18, Grêmio 16, Mirassol 15, Vitória 12,
Atlético-MG 6. Remo 0 (elenco fictício).

**Corinthians 2026/27: 33 jogadores, 21 com OVR novo ou confirmado
nesta rodada** (17 com OVR alterado via eFootball + 4 já calibrados
via FC). Novos OVRs: Memphis Depay 81, Hugo Souza 79, Rodrigo Garro
79, Yuri Alberto 78, Allan 77, Gabriel 77, André Carrillo 75, Breno
Bidon 75, Gustavo Henrique 75, Matheus Bidu 75, Matheuzinho 75,
Raniele 75, André Ramalho 74, Hugo 74, Vitinho 74, Charles 71, Felipe
Longo 69. Seguem FD-v0.2 (12): 8 sem correspondência (Luiz Gustavo,
Kayke, Gui Negão, Dieguinho, André, João Vitor, Iago Machado,
Matheus), 3 com linha eFootball de OVR igual a 73 (Alex Santana,
Fabrizio Angileri, Pedro Raul) e 1 com linha FC de OVR igual a 73
(Kaio César — o eFootball diria 74).

**Divergências FC × eFootball (21, só auditoria — o valor FC foi
mantido, nada sobrescrito).** O eFootball cobre o jogador no clube
atual do FD; o FC veio do fallback (outro clube). As maiores (≥5):
Román Gómez (Bahia) FC 64 × eFootball 74, Franco Rossi (Chapecoense)
62 × 71, Dylan Borrero (Chapecoense) 64 × 73, João Pedro
(Corinthians) 64 × 69, Rodrigo Castillo (Fluminense) 72 × 77. As
outras: Gabriel Pereira 74 × 77, Alan Lescano 73 × 77, Kaio César
73 × 74, Julián Millán 73 × 75, André Luis 73 × 75, Anthony Valencia
67 × 71, Alejandro García 68 × 71, Alan Saldivia 72 × 74, Claudio
Spinelli 70 × 73, Lucas Paquetá 80 × 81, Facundo Colidio 76 × 77,
Marino Hinestroza 72 × 73, Jesse Lingard 74 × 75, Zakaria Labyad
71 × 73, Pedro Milans 70 × 71, Christian Oliva 72 × 70 (único caso em
que o eFootball é menor). Ver `calibration_report.json`
(`efootball_divergences`). Se o Augusto preferir o eFootball nesses
casos, é decisão dele — o código não troca sozinho.

**Quirk pré-existente, sem ação:** a linha FC de Mathias Jørgensen
(Blackburn, FC 66 = FD 66, sem alteração) não volta a casar desde a
calibração 3: o FC 26 tem dois Mathias Jørgensen (Zanka, 1990, CB; e
o do Bodø/Glimt, 2000, LW), e o fallback da calibração 3 passou a
varrer todas as posições, então o nome deixou de ser único. O OVR é
idêntico de qualquer jeito (66), então nada foi alterado.

Ainda pendente: **12.813 versões sem correspondência**, quase todas de
ligas ausentes do FC 26/27 e do eFootball usado aqui — J-League,
Rússia, México, etc., mais os clubes brasileiros de snapshot obsoleto
e o Remo. Clubes mais afetados: Johor Darul Ta'zim (58), Remo (45),
Kashiwa Reysol (41), Vissel Kobe (38), Mamelodi Sundowns (36), Al
Ahly (33), Gamba Osaka (33), JEF United Chiba (32), Machida Zelvia
(32), RB Bragantino (31).

## Calibração 5 — J-League + brasileiros de snapshot obsoleto (2026-12-08)

**Resultado: 373 versões casadas nesta rodada (332 com OVR alterado,
41 com OVR convertido igual ao FD 73 — o método fica FD-v0.2, mas a
linha de calibração registra a evidência).** FD-v0.2 em 2026/27:
13.397 → 13.065; sem correspondência: 12.813 → 12.461. Nenhum valor
FC foi sobrescrito; nenhuma carta especial, facecard, README, formação
ou pack foi tocado. Testes: 61/61 passando; auditoria
(`audit_catalog.py --season 2026/27`) com integridade ok e 0 erros de
chave estrangeira em base/history/ratings/performance. Totais
acumulados: 9.437 FC26 + 307 eFootball + 295 pesdb = 10.039 de 22.499.

**Por liga (casados / com OVR alterado).**
- J-League: **303 casados, 285 com OVR alterado** (572 pendentes →
  287). Por clube (alterados): Tokyo Verdy 23, Avispa Fukuoka 21,
  Kashima Antlers 20, Kyoto Sanga 19, Shimizu S-Pulse 18, JEF United
  Chiba 17, Fagiano Okayama 17, FC Tokyo 16, Nagoya Grampus 16, Gamba
  Osaka 15, Mito HollyHock 15, Cerezo Osaka 15, Kashiwa Reysol 14,
  Vissel Kobe 12, Yokohama F. Marinos 11, FC Machida Zelvia 9,
  Kawasaki Frontale 9, V-Varen Nagasaki 8, Sanfrecce Hiroshima 6,
  Urawa Red Diamonds 4.
- Brasileiros de snapshot obsoleto: **40 casados, 38 com OVR
  alterado** — Coritiba 14 (página fresca do efootballdb, id=1931),
  RB Bragantino 9, Internacional 8, Palmeiras 5, Cruzeiro 4,
  Botafogo 0. Restam pendentes: Remo 45, Cruzeiro 26, Bragantino 23,
  Palmeiras 20, Botafogo 20, Internacional 15, Coritiba 15.
- Bônus dos novos tiers do matcher: **9 calibrações novas em clubes
  da rodada 4** que a rodada 4 não tinha casado por causa dos nomes
  curtos — Max Alves (Chapecoense, base 69), Jamerson Bahia (Vitória,
  72), Andrés Gómez (Vasco, 74, sufixo), Evertton Araújo (Flamengo,
  72), Nicolas Bosshardt (São Paulo, 65), Rubens Ricoldi (Chapecoense,
  68), Marlon Xavier (Grêmio, 73), Kevin Viveros (Athletico-PR, 74,
  expansão de inicial) e Edu Ribeiro (Vitória, 68). As outras 21
  linhas eFootball nesses clubes são re-confirmações de linhas da
  rodada 4 com OVR convertido igual a 73 (método continua FD-v0.2).

**Fonte.** pesdb.net (cartas Standard) virou a fonte única da
J-League: pesdb é carta base do eFootball, mesma escala do
efootballdb base (±1–2), e os snippets do efootballdb estavam
truncados/sem índice para vários clubes. `raw/pesdb_base.csv`: 373
linhas, 21 clubes. `raw/efootball_base.csv`: 469 linhas, 21 clubes
(+51: 37 da J-League e 14 do Coritiba). Regras de coleta R1–R5 (ver
`fc_sources.json`): R1 OVR da página do jogador Standard é ouro; R2
a página do time (featured=0) é a lista base; R3 em listas globais
vale o MENOR OVR não-especial nos crawls mais recentes (o mais
recente vence em divergência); R4 especiais (≥78 com marcador
Trending/POTM/Epic/Highlight, ou 83–93 num jogador mediano) nunca
são usados; R5 uma linha por (jogador, clube). Os snapshots do pesdb
são crawls de ~fev–jul/2026 (idades ~1 ano menores, deriva de OVR
±1–2, dentro do MAE 1,50 da conversão). Páginas de time verbatim
usadas: FC Tokyo, Cerezo Osaka, Kashima Antlers, Mito HollyHock,
Shimizu S-Pulse, Tokyo Verdy, Yokohama F. Marinos, Fagiano Okayama,
JEF United Chiba, Kyoto Sanga FC (ver `pesdb_team_url` no CSV).

**Fórmula: a da rodada 4 foi MANTIDA.** Validação direta
(identidade verificada, mesma lógica da auditoria de divergências):
n=21 pares FC26 × eFootball, MAE 3,38, viés −3,19, max|res| 10,
eFoot 68–77. Não reproduz o ajuste da rodada 4 (n=56, MAE 1,50) e
não há degradação extra na faixa baixa (viés −3,33 abaixo de eFoot
71 vs −3,13 na faixa 71–85), então reajustar com n=21 seria frágil
e quebraria a consistência com as 250 calibrações da rodada 4. Os 21
pares SÃO as 21 divergências — a lista de divergências é a
sobreposição completa, não um subconjunto. **Aviso ao Augusto:** um
futuro reajuste com uma amostra maior, verificada por identidade,
pode deslocar os OVRs derivados do eFootball em ~−3.

**Matcher (rodada 5, `match_short_source`, compartilhado por
eFootball e pesdb).** (a) Iniciais de 1 letra são removidas
("A. Lopes" → "lopes") e nomes de 2 tokens ganham o alias invertido
("Koga Taiyo" ↔ "Taiyo Koga", ordem sobrenome-primeiro do
efootballdb; sem alias invertido no pesdb, que já usa ordem
ocidental). (b) Expansão de inicial: fonte "J. Reshaun Sumiyoshi"
casa com FD "Jelani Reshaun Sumiyoshi" (primeira letra + resto
iguais), com guarda de unicidade FD de (clube, resto, inicial).
(c) Tier 4, first-token: nome curto da fonte igual ao PRIMEIRO token
do nome FD ("Sota" → "Sota Miura", "Kento" → "Kento Tachibanada",
"Yasuto" → "Yasuto Wakizaka", "Shuto"/"Naoto"/"Shunki"/"Hayao"/
"Akito" no Sanfrecce), com guarda de unicidade FD de (clube,
primeiro token). (d) Tier 5, sufixo: nome FD igual aos últimos tokens
de um nome mais longo da fonte ("Andrés Hurtado" → "José Andrés
Hurtado"), com guarda de unicidade FD de (clube, sufixo). Os tiers
3/4/5 são cruzados: se apontarem linhas diferentes, o casamento é
rejeitado como ambíguo. Exemplos que casaram: Taiyo Koga 72 (alias
invertido), Sota Miura 66, Kento Tachibanada 63, Yasuto Wakizaka 70,
Shuto Nakano 68, Naoto Arai 68, Shunki Higashi 68, Hayao Kawabe 67,
Akito Suzuki 65, Keisuke Ōsako 66 (Tier 3), Sumiyoshi 69 e Appiah
Tawiah 69 (expansão de inicial), Hurtado 71 (sufixo), Erik Lima 70
(Tier 2), Gabriel 73 e Fabinho 69 (Bragantino, Tier 2).

**Palmeiras/Cruzeiro — nomes falsos NÃO usados.** Os snapshots
antigos do pesdb ("Brazilian League") trazem nomes inventados
(Palmeiras: Cesarino Branco, Otavio Valente, Weldon Dâmaso, Filomeno
Chaves, Octavio Nogueira, Adelmiro Tendler; Cruzeiro: Belmiro Almada,
Jorge Aboim, Silvio Lerner, Franz Chantecaille, etc.). O mapeamento
falso→real é decodificável por idade/altura/posição/nacionalidade
(ex.: Cesarino Branco RB 73, 33 anos, 178cm = Mayke), mas NÃO foi
usado: a regra é nome+clube+posição+nacionalidade/DOB, e nome falso
não passa no teste de nome. Só linhas de nome real entraram:
Palmeiras — Vitor Roque CF 76, Piquerez LB 75, Jefté LB 71, Lucas
Evangelista CMF 76, Lomba GK 73; Cruzeiro — Kaio Jorge CF 76, Cássio
GK 76, Matheus Pereira AMF 77, Fabrício Bruno CB 76. O resto dos dois
elencos segue pendente (a carta Standard existe no pesdb, mas o OVR
não apareceu nos snippets de busca — falta buscar a página do
jogador; o índice de time é `pesdb.net/efootball/players/?team_id=274`
para o Cruzeiro).

**Botafogo 0 e Coritiba (pesdb) 0.** Nenhum OVR Standard utilizável
apareceu nos snippets: Botafogo só trouxe Cristian Medina CMF 75 e
Newton CMF 70 (que NÃO estão no elenco FD 2026/27 do Botafogo —
possível lacuna de elenco do FD, só anotada) e especiais (Mateo Ponte
Trending 91, Igor Jesus Highlight 82). Os OVRs FC27 do Botafogo
(Danilo 78/79, Telles 76, Vitinho 76/75, Cabral 75/74) NÃO foram
usados: FC27 só entra para PlayStyles. Coritiba (pesdb) só trouxe
Lucas Barbosa RMF 69 (que não está no FD Coritiba) — mas o Coritiba
foi resolvido pelo efootballdb fresco (id=1931, crawl de 10 dias,
nomes reais): Maicon 62, Cóser 59, Bruno Melo 66, Tinga 66, Felipe
Jonatan 68, Thiago Santos 65, S. Gómez 68, Breno Lopes 69, Pedro
Rocha 68, Josué 69, Gustavo 67, Lucas Ronier 70, Keno 69, Lavega 65.

**Valores não registrados (um só snapshot, sem corroboração).**
Gamba Okunuki LMF 75, Kishimoto RB 75; Avispa Nagaishi GK 76,
Murakami GK 76, Iwasaki LMF 75/76, Wellington CF 75; Kashiwa Sugioka
LB 78, Tezuka CMF 75; Machida Nakayama CB 75; V-Varen Pituca CMF 73.
**Conflitos de posição (registrados, não casam):** Naruse RB 66 vs FD
FW, Nagato LWF 68 vs FD DF, Sato LB 61 vs FD FW, Haruto Matsumoto RB
61 vs FD FW. **Lacunas de nome (registrados, não casam):** FD
"Alexandre Pisano" vs pesdb "Kouto Horio Pisano" (mesmo goleiro do
Nagoya, DOB 2006 — falta alias de nome); FD "Temmu Matsumoto" vs
pesdb "Tenmu Matsumoto" (variante de transliteração); FD "Yoon
Sung-jun" casa, mas o FD diz nacionalidade JPN e o pesdb diz Korea
Republic (mesmo jogador, CMF 60, 18 anos — divergência de
nacionalidade anotada, não bloqueou o casamento).

**Remo: 0, elenco fictício confirmado nas DUAS fontes.** O
efootballdb tem técnico falso ("Orynko Vlahović", croata) e o pesdb
traz só nomes inventados com OVR 55–57 (Batatinha Delfim, Martim
Turco, Diguinho Brígido, Cidinho Nassom, Gilton Henal, Jocinei
Tamandare, Saymom Lago, Alagoano Rezende). Nada calibrado.
**Proposta de fonte alternativa:** Sofifa FC25 (o download do Kaggle
precisa do login do Augusto — já sinalizado antes) ou avaliação do
próprio Augusto para os 45 jogadores; Transfermarkt tem valores de
mercado mas não OVR (exigiria um mapeamento valor→OVR não validado);
pesmaster está descartado (OVRs inflados, +7/+9 no Coritiba).

**Divergências (só auditoria — valor FC mantido).** eFootball: 23
(eram 21; +Takuma Asano, Sanfrecce, FC 75 × eFootball 67; +Miki
Yamane, Urawa, FC 72 × eFootball 77). pesdb: 1 (Hayato Inamura, FC
Tokyo, FC 66 × pesdb 69). Corinthians segue com 12 pendentes (os 3
casados via eFootball nesta rodada tinham OVR convertido igual a 73,
então o método ficou FD-v0.2).

**Não feito nesta rodada (1.372 pendentes).** Liga MX 394, Segunda
División 283, Primeira Liga 247, K League 1 225 e Saudita 223 não
foram coletados — a coleta por clube é ~1 busca + transcrição por
clube e a J-League + os 6 brasileiros preencheram a rodada. O método
está documentado (consulta de página de time do pesdb + regras
R1–R5 + o matcher estendido) para a próxima rodada aplicar
mecanicamente. O Vissel Kobe id=158 (duplicata legada do efootballdb,
OVRs ~5 acima da página fresca id=16542) nunca foi usado.

## Calibração 6 — FC25 SoFIFA + correção de hífen (2026-12-08)

**Resultado: 955 versões novas com evidência nesta rodada (738 via FC25,
689 com OVR alterado; 217 via FC26, destravadas pela correção de hífen
abaixo).** Totais acumulados (temporada 2026/27, 22.499 versões):
9.654 FC26 + 307 eFootball + 295 pesdb + 738 FC25 = **10.994 (48,9%)**.
Ainda FD-v0.2: 12.162; sem correspondência: 11.506. Pendentes com OVR
≥ 75: 683 → **594**. PlayStyles aprovados: 16.796 → **17.086** (+290).
Nenhum valor FC/eFootball/pesdb foi sobrescrito; nenhuma carta especial,
facecard, README, formação ou pack foi tocado. Testes: 70 (61 + 9 novos
em `test_calibrate_fc25.py`); auditoria com integridade ok e 0 erros de
chave estrangeira em base/history/ratings/performance.

**Fonte nova: FC25 SoFIFA.** Hugging Face `jmacd867/SoFifa-Dataset-2024`,
`all_fifa_players.csv`, snapshot combinado de 2024-11-12, 18.579 jogadores,
51 ligas (ver `fc_sources.json`, sha256 pinado). O arquivo **não tem
coluna de time** (`Joined Team` guarda a data de entrada) nem de
nacionalidade — por isso a liga substitui o clube como contexto: o
casamento exige (nome, liga, posição ampla/compatível) **único** e janela
de idade concordando com o ano de nascimento FD (idade em 12/11/2024 ⇒
ano ∈ {2024−idade−1, 2024−idade}). Tiers: nome exato; tokens do nome FD
subsequência do nome fonte; mesmo conjunto de tokens em qualquer ordem
(nomes coreanos invertem família/nome: FD `Byeon Jun-soo` × FC25
`Jun Soo Byeon`); nome FD de um token = primeiro/último token da fonte.
**Escala:** OVR FC25 está na escala EA, mas o retrato é 2 temporadas mais
velho. Validado em 3.497 sobreposições verificadas por identidade com o
FC26: FC26−FC25 média +1,11, mediana +1, MAE 1,78, 74,5% dentro de 2
(ajuste OLS FC26 = 10,52 + 0,864×FC25, MAE 1,70 — ganho marginal, então
usa-se o deslocamento simples **+1**, teto 94). Diferença FC25−FD nesta
rodada: média −3,7, mediana −3,5, mín −23, máx +16 (o FD simulado
superestima as ligas menores; ex.: Jorn Berkhout 73→61, Boyd Reith
73→66). Por liga (casados): Chile 72, Segunda 53, La Liga 50, Colômbia
50, Noruega 46, Argentina 41, Suécia 34, MLS 30, Bolívia 30, Romênia 24,
Uruguai 23, Primeira Liga 22, Paraguai 22, Saudita 21, Peru 20, Bélgica
18, Austrália 18, Itália B 16, Coreia 16, Championship 16, Polônia 15,
Holanda 14, Turquia 14, França 2ª 13, Inglaterra 12, França 10, Itália
10, Tchéquia 7, Alemanha 2ª 7, Alemanha 4, Venezuela 4, Finlândia 2,
Ucrânia 1, Azerbaijão 1, Chipre 1, Hungria 1.

**Série A (Brasil) do FC25: FABRICADA — nunca usada.** O subconjunto tem
280 linhas, só 5 idades distintas (24/28/32/36/40) e nenhum jogador real
(sem Endrick, Gerson, Arrascaeta, Hulk, Paulinho, Veiga; nomes como
`Ronaldo Jailson Cabrais Petri`). As demais ligas foram verificadas por
amostragem (astros reais + idades 16–42). O FC25 do Kaggle
(aniss7/fifa-player-data-from-sofifa-2025-06-03) continua exigindo login
e não foi usado. **FM 24/26: sem dataset público acessível** — só listas
top-50 na imprensa, updates pagos e leitores de save (exigem o jogo, que
o Augusto não tem); registrado e pulado.

**Correção de hífen em `norm_name()`.** `Jun-soo` colapsava para `junsoo`
e nunca casava com `jun soo`; agora o hífen vira espaço nos dois lados.
Isso destravou 217 calibrações FC26 nesta rodada (ex.: Byeon Jun-soo e
Hong Yun-sang via fallback com DOB verificado). Nenhum teste anterior
fixava esse comportamento.

**Ainda pendente: 11.506 versões.** Maiores blocos: Liga MX 394 (o FC25
não tem Liga MX; **resolvido na calibração 7, abaixo, via FC27**),
Rússia (Zenit, Spartak, CSKA, Dinamo, Rostov, Lokomotiv, Akron, Krylia,
Baltika, Orenburg, Dynamo Makhachkala — ~300; fora do FC25 e do
eFootball atual), J-League restante 287, Brasileirão restante ~300
(Remo 45 fictício no eFootball; Palmeiras/Cruzeiro/Bragantino/Botafogo/
Internacional/Coritiba parciais), Malásia (Johor 58), Tailândia (Port 29,
Ratchaburi 28, Buriram 27), África do Sul (Mamelodi 36, Orlando Pirates
26), Egito (Al Ahly 33), Chile (O'Higgins 28, Huachipato 26),
Finlândia (KuPS 28), Eslováquia (Slovan 26), Sérvia (Red Star 26),
Vietnã (Hanoi 27, Viettel 26), Coreia restante e Segunda/Primeira
Liga restantes (jogadores que entraram depois de nov/2024 ou de
clubes B).

## Calibração 7 — FC27 base (Rare) para OVR, Liga MX (2026-12-08)

**Resultado: 817 versões casadas (753 com OVR alterado), 20
reclassificações para a fonte melhor (19 FC25→FC27 e 1 FC26→FC27 —
Mathias Jørgensen, Blackburn, o caso da calibração 4: o fallback FC26
tinha casado o Bodø/Glimt errado com OVR 66 inalterado; o FC27 casa
no clube, 68, com idade verificada).** Totais acumulados (2026/27,
22.499 versões): 9.653 FC26 + 307 eFootball + 295 pesdb + 719 FC25 +
817 FC27 = **11.791 (52,4%)**. Ainda FD-v0.2: 11.409; sem
correspondência: 10.708. Pendentes com OVR ≥ 75: 594 → **523**.
PlayStyles aprovados: 17.086 (inalterados). Nenhum valor anterior foi
sobrescrito exceto as 20 reclassificações acima; nenhuma carta especial,
facecard, README, formação ou pack foi tocado. Testes: 74 (70 + 4 novos
em `test_calibrate_fc27.py`); auditoria com integridade ok e 0 erros de
chave estrangeira.

**Fonte: o arquivo FC27 do Kaggle, já em `raw/`, agora também para OVR.**
Ele já era usado só para PlayStyles; contém Liga MX e outros clubes
ausentes do arquivo FC26 (Tigres 18, Cruz Azul 18, América 35). Só as
linhas `rarity='Rare'` (9.384, cartas base) entram para OVR — os itens
especiais (Base Icon 136, Base Hero 88, TOTW 138, Future Stars 60,
POTM, Ones to Watch...) têm OVR inflado e nunca são usados. **Validação
de escala** em 4.206 sobreposições verificadas por identidade com o
FC26: FC27−FC26 média +0,88, mediana 0, MAE 1,83, 75,2% dentro de 2 —
por isso o OVR é usado **direto, sem deslocamento**, teto 94. O
casamento é por clube (nome+clube+posição compatível) e depois fallback
por nome, ambos com **trava de idade** (idades FC27 de out/2026: ano de
nascimento FD ∈ {2026−idade−1, 2026−idade}); a trava existe porque os
maiores desvios da validação (+34, +29...) são colisões de nome com
outra pessoa. Diferença FC27−FD nesta rodada: ver
`calibration_report.json` (`ovr_delta_fc27_minus_fd`). Por clube
(casados): Cruz Azul 15, Guadalajara 15, América 14, Toluca 14, Tigres
13, León 12, Pumas 12, Monterrey 12, Juárez 10, Ludogorets 10, Santa
Fe 9, Panathinaikos 9, Tijuana 9, Pachuca 8, Atlético San Luis 8,
Vicenza 8, Atlas 8, River Plate 7, Omonia 7, Buriram 7, Hearts 6, ADO
Den Haag 6, Peñarol 6, NEC 6, O'Higgins 6, Ascoli 5, Santos Laguna 5,
Qarabağ 5, Cusco 5, Independiente Medellín 5, Botafogo 4, e outros.

**Liga MX depois da rodada 7:** de 394 pendentes, 165 casados via FC27;
restam ~229, quase todos jogadores que entraram nos clubes depois de
out/2026, de clubes B/Expansión (Atlante) ou sem linha Rare no FC27
(Atlético San Luis tinha 0 linhas no arquivo). O CMTracker FC26
(atualização de 05/03/2026, ex.: Tigres com 33 jogadores e OVRs
iguais aos do FC27 ±1) e as páginas oficiais EA FC27 existem como
fonte de desempate, mas não foram necessários como fonte principal.

**Ainda pendente: 10.708 versões.** Maiores blocos: Rússia ~300,
J-League restante 287, Brasileirão restante ~300 (Remo 45, Palmeiras/
Cruzeiro/Bragantino/Botafogo/Internacional/Coritiba parciais),
Malásia (Johor 58), Tailândia (Port 29, Ratchaburi 27, Buriram 20
restantes), África do Sul (Mamelodi 36, Orlando Pirates 26), Egito
(Al Ahly 33), Chile (O'Higgins 22 restantes, Huachipato 26),
Finlândia (KuPS 28), Eslováquia (Slovan 26), Sérvia (Red Star 16
restantes), Vietnã (Hanoi 27, Viettel 26), Liga MX restante ~229,
Segunda/Primeira Liga/K League/Saudita restantes (jogadores novos ou
de clubes B).

## Calibração 8 — resolução das divergências FC × eFootball/pesdb (2026-12-08)

**Resultado: 24 divergências resolvidas — 8 trocadas, 16 mantidas no FC26.**
O total calibrado não muda (11.791/22.499, 52,4%); mudam só as fontes:
9.645 FC26 + 314 eFootball + 295 pesdb + 719 FC25 + 818 FC27.
Script: `resolve_divergences.py` (idempotente; só aplica se a versão
ainda estiver com a linha FC26 e o OVR FC esperado); testes em
`test_divergence_resolutions.py` (3 testes); decisões registradas em
`calibration_report.json` (`divergence_resolutions`, uma por caso, com
justificativa). Testes: 77; auditoria com integridade ok e 0 erros de
chave estrangeira.

**Regra:** todos os 24 valores FC vinham do **fallback FC26** (outro
clube, identidade verificada por nome+nacionalidade+DOB) — nenhum era
casamento direto no clube. O valor eFootball/pesdb é da carta base no
clube atual do FD. A conversão da rodada 4 é sem viés em pares do
mesmo clube (n=56, MAE 1,50); o "viés −3,19" da rodada 5 nesses mesmos
pares é a melhora real dos jogadores ao trocar para o clube atual, não
erro de conversão. Por isso: **diferença ≥ 4 → vale o clube atual;
diferença ≤ 3 → fica o FC26** (dentro do ruído/viés); Asano é exceção
(base 67 abaixo da faixa de ajuste 71–85, e o FC26 75 é nota direta da
EA — fica o FC26).

**Trocadas (8):** Anthony Valencia (Flamengo 67→71), Rodrigo Castillo
(Fluminense 72→77), Alan Lescano (Vasco 73→77 — o FC27 Rare dá 77
independentemente, eaId 272350), João Pedro (Corinthians 64→69),
Román Gómez (Bahia 64→**70, fonte FC27** — o FC27 Rare o tem NO Bahia,
clube atual, nota 70, mesmo eaId 71400 da linha FC26; a nota mais nova
e direta da EA vence tanto o FC26 64 quanto o eFootball convertido 74),
Franco Rossi (Chapecoense 62→71), Miki Yamane (Urawa 72→77), Dylan
Borrero (Chapecoense 64→73).

**Mantidas no FC26 (16):** Hinestroza 72 (+1), Alejandro García 68
(+3), Asano 75 (−8, exceção acima), Kaio César 73 (+1), Gabriel Pereira
74 (+3), Saldivia 72 (+2), Millán 73 (+2), Labyad 71 (+2), Spinelli 70
(+3), Paquetá 80 (+1), André Luis 73 (+2), Colidio 76 (+1), Oliva 72
(eFootball −2, menor), Lingard 74 (+1), Milans 70 (+1), e Inamura 66
(pesdb +3, dentro do ruído).

## Calibração 9 — nacionalidades pendentes via Wikidata P27 (2026-12-08)

**Resultado: 38 das 100 resolvidas; restam 62.** Script
`resolve_nationality.py`; evidência em `wikidata_nationality_evidence.json`
(P27 por pessoa); testes em `test_wikidata_resolutions.py`. As 38 foram
preenchidas nas linhas de elenco 2026/27 com `nationality_source`
`wikidata` (33 via P27) ou `wikidata-p19` (5 via local de nascimento,
abaixo). Testes: 81; auditoria: `missing_nationality` 100 → **62**.

**Regra:** P27 (país de cidadania) só resolve quando normaliza para um
único código (`nation_codes.normalize_code`; 'United Kingdom' → None,
ambíguo por definição). Nos 30 casos de conflito (histórico × base ou
entre temporadas), o P27 só resolve quando concorda com um dos lados.
Dupla nacionalidade fica pendente, como o usuário determinou.

**Os 5 'United Kingdom' resolvidos via P19 (local de nascimento),
cadeia P131 verificada até o país constituinte:** Henry Fieldson ENG
(North Shields → North Tyneside → Tyne and Wear → England Q21), Jonah
Ayunga ENG (Beaminster → West Dorset → Dorset → South West England),
Dan Happe ENG (Tower Hamlets → Greater London → England Q21), Chris
Mochrie SCO (Dundee → Dundee City → Scotland Q22), Jordan Obita ENG
(Oxford → Oxfordshire → England Q21).

**Ainda pendentes (62):** 42 sem P27 no Wikidata (ex.: Lachlan Rose,
Daniel Castro — sem cidadania registrada no item) e 20 com dupla/múltipla
cidadania (ex.: Sami Jalal DNK/MAR/TUN; Théo Zidane DZA/ESP/FRA;
Brooklyn Ezeh DEU/NGA — o P27 confirma os dois lados do conflito e a
nacionalidade esportiva fica sem decidir). O que resolveria: P27
preenchido no Wikidata (edição no item) ou uma fonte oficial do clube/
federação indicando a nacionalidade esportiva de cada um.

## Calibração 10 — links de histórico via Wikidata P569 (2026-12-08)

**Resultado: 162 dos 1.126 vinculados; restam 964.** Script
`resolve_history_links.py`; links novos acrescentados a
`history_link_evidence.json` (121 → 283) e aplicados a `fd_history.sqlite`
(`catalog_id`, `link_source='dob_verified'`). Testes: 81; auditoria:
`history_people_unlinked` 1.126 → **964**.

**Regra (a mesma do passo 2b de `enrich.py`):** P569 do item do histórico
com precisão de dia (11) igual à `birth_date` da pessoa da base Reep,
nome exatamente igual, um único candidato qualificado. Não foi usada
comparação P569 × P569 (Wikidata contra Wikidata) — esse é o padrão de
item duplicado da revisão do Chatzigiovanis.

**Por que os outros não vincularam:** 149 com DOB que difere (pessoas
diferentes com o mesmo nome — corretamente não vinculadas), 95 sem P569
de dia (83 sem P569, 10 só com ano, 2 só com século), 5 ainda ambíguos
depois do DOB, 714 sem nenhum candidato na base pelo nome (pessoas
ausentes da base Reep ou com nome variante/apelido — ex.: 'Cribari'),
e 1 revisão de QID duplicado (Anastasios Chatzigiovanis,
Q140224155 × Q28474392, mesmo DOB 1997-05-31 — só vincula com fusão
dos itens no Wikidata). Além disso, 339 candidatos tinham `wikidata` na
base apontando para um QID diferente do histórico (item duplicado) e
foram bloqueados pela mesma trava do `enrich.py`. O que resolveria cada
grupo: P569 de dia no Wikidata (95), fusão de itens duplicados no
Wikidata (339 + 1), ou revisão manual de variantes de nome para os 714.

## Calibração 11 — FC27 completo (GitHub EA_FC_ANALYSIS) (2026-12-08)

**Resultado: 1.906 versões novas casadas (1.841 com OVR alterado), 30
linhas FC25 reclassificadas para o FC27 completo.** Totais acumulados
(2026/27, 22.499 versões): 9.645 FC26 + 314 eFootball + 295 pesdb +
710 FC25 + 2.724 FC27 = **13.688 (60,9%)**. Ainda FD-v0.2: 9.567; sem
correspondência: 9.567 (o total calibrado é o mesmo que o de linhas de
calibração). Pendentes com OVR ≥ 75: 523 → **364**. PlayStyles aprovados: 17.086 (inalterados).
Nenhum valor anterior foi sobrescrito exceto as 30 reclassificações;
nenhuma carta especial, facecard, README, formação ou pack foi tocado.
Testes: 87 (81 + 6 novos em `test_calibrate_fc27full.py`); auditoria
com integridade ok e 0 erros de chave estrangeira. As 24 resoluções de
divergência da rodada 8 foram preservadas no relatório — o
`calibrate_ratings.py` agora as carrega do relatório anterior antes de
reescrevê-lo (antes, uma nova rodada as apagaria).

**Fonte: o arquivo completo do FC27 no GitHub público
LakshmiKanth11/EA_FC_ANALYSIS, `data/players.csv` (19.789 linhas,
retirado da API pública de ratings da EA, snapshot 2026-09-12), baixado
para `raw/fc27_full_players.csv` (sha256
18ed434e5bb90f9afa72363d14438005c785eb4b8872a64c89c75bb38e14e911).
Só o futebol masculino entra (17.849 linhas; 1.940 linhas femininas
excluídas).** O arquivo FC27 do Kaggle (9.962 linhas) é um subconjunto
FUT.GG do mesmo jogo, por isso o arquivo completo é tentado DEPOIS das
linhas Rare do Kaggle (snapshot mais novo, out/2026) e ANTES do FC25.
**Validação de escala** em 12.026 sobreposições por EA id com o FC26:
FC27−FC26 média +0,77, mediana 0, MAE 1,82, 74,6% dentro de 2 — por
isso o OVR é usado **direto, sem deslocamento**, teto 94. O casamento
é por clube (nome+clube+posição compatível) e depois fallback por nome,
ambos com **trava de idade** (idades de 12/09/2026). A fonte
`version_calibration` continua 'FC27' (a auditoria conta junto); a
`match_key` marca '(FC27 full; age-checked)' para distinguir do
Kaggle. Por clube (casados): St Johnstone 15, AC Horsens 15, Buriram
15, Santos Laguna 14, Marítimo 14, Académico de Viseu 14, Atlante 14,
FC Vaduz 14, ADO Den Haag 13, Real Sociedad B 13, Deportivo Cuenca 12,
Audax Italiano 12, Alverca 12, Lommel 12, IK Start 11, Beveren 11,
Botafogo 11, Puebla 11, Hajduk Split 11, O'Higgins 11, e outros.

**Limite conhecido:** apelidos não casam — ex.: 'Juanmi Latasa' (FD)
é 'Juan Miguel Latasa Fernández' / 'Latasa' no arquivo, então não casa
no casamento exato por nome (nem subsequência: 'Juanmi' não é token de
'Juan Miguel'). Fica pendente; resolver exigiria um dicionário de
apelidos/diminutivos, que seria adivinhação sem fonte.

**Ainda pendente: 9.567 versões.** Maiores blocos: Rússia 410 (RUS-L1:
sem nenhuma fonte pública atual — fora do FC, do eFootball e do FM),
Ucrânia 301, Brasileirão 309 (Remo 45 fictício no eFootball; resto
parcial), J-League 286, Vietnã 270, Liga MX 252 restantes, Belarus 246,
Bulgária 243, Emirados 237, Tchéquia 230, Finlândia 223, Espanha
Segunda 221 restantes, Sérvia 220, Eslováquia 213, Primeira Liga 212
restantes, Grécia 211, Chipre 209, Cazaquistão 208, Chile 205, Israel
203, MLS 201, Egito 190, Azerbaijão 189, Hungria 176, Argélia 161.
Essas ligas estão fora do FC27 (ou só com parte dos clubes) e fora do
eFootball atual; o que as resolveria é uma base pública com OVR para
cada liga (ex.: páginas de time do efootballdb/pesdb para os clubes
que o eFootball tem, ou um dataset FM público) ou o login do Kaggle
para o FC25 completo com o Brasileirão real.

## Calibração 12 — tier de subsequência de nome (FC26 + FC27 completo) (2026-12-08)

**Resultado: 228 versões novas casadas (95 FC26 + 133 FC27 completo).**
Totais acumulados (2026/27, 22.499 versões): 9.740 FC26 + 314 eFootball
+ 295 pesdb + 700 FC25 + 2.854 FC27 = **13.903 (61,8%)**. Ainda FD-v0.2:
9.351; sem linha de calibração: 8.596. Pendentes com OVR ≥ 75: 364 →
**318**. PlayStyles aprovados: 17.086 → **17.171** (+85, vindos dos
casamentos novos). Nenhum valor anterior foi sobrescrito exceto 10
linhas FC25 reclassificadas para FC27; nenhuma carta especial, facecard,
README, formação ou pack foi tocado. Testes: 94 (87 + 7 novos em
`test_calibrate_subsequence.py`); auditoria com integridade ok e 0 erros
de chave estrangeira. O teste `test_offline_catalog` teve o total fixo
de PlayStyles aprovados atualizado (17.088 → 17.173, mesma aritmética:
17.171 calibrados + 8 curados − 6 sobrepostos).

**Regra (`match_name_subseq`, em `calibrate_ratings.py`):** nome FD com
≥2 tokens cujos tokens são uma subsequência do nome da fonte no MESMO
clube, ou o mesmo conjunto de tokens em outra ordem (virada
família/nome coreano, como no FC25). Exige jogador único na fonte,
posição compatível e ano de nascimento concordante (FC26) ou janela de
idade (FC27 completo). Nomes de um token nunca entram; ambíguo rejeita.
Casos: 'João Carlos Teixeira' → 'João Carlos Vilaça Teixeira'
(Shanghai, FC26 72), 'Franco Romero' → 'Franco Agustín Romero'
(Toluca, FC27 72), 'Óscar Mingueza' → 'Óscar Mingueza García'
(Crystal Palace, FC27 80). A `match_key` registra
'name-subsequence+club+position'.

**Correção de contagem:** 'ainda FD-v0.2' (9.351) superestima o que
falta — 755 versões têm linha de calibração com OVR inalterado (a nota
da fonte era igual à simulação FD, então o método ficou FD-v0.2 e a
versão é reprocessada a cada rodada). O total sem nenhuma evidência é
**8.596** versões (22.499 − 13.903).

**Ainda pendente: 8.596 versões sem evidência.** Maiores blocos por
competição: Rússia 410, Ucrânia ~300, Brasileirão ~300 (Remo 45
fictício no eFootball), J-League ~280, Vietnã ~270, Liga MX ~240,
Belarus ~240, Bulgária ~240, Emirados ~230, Tchéquia ~230, Finlândia
~220, Segunda ~210, Sérvia ~210, Eslováquia ~210, Primeira Liga ~200,
Grécia ~200, Chipre ~200, Cazaquistão ~200, Chile ~200, Israel ~200,
MLS ~190, Egito ~190, Azerbaijão ~180, Hungria ~170, Argélia ~160.
Essas ligas estão fora do FC27 (ou só com parte dos clubes) e fora do
eFootball atual; o que as resolveria é uma base pública com OVR para
cada liga (ex.: páginas de time do efootballdb/pesdb para os clubes
que o eFootball tem — Liga MX e MLS ainda não coletados — ou um
dataset FM público) ou o login do Kaggle para o FC25 completo com o
Brasileirão real.

## Tarefa 4 — clubes uniformes e quedas entre temporadas (2026-12-08)

**Clubes uniformes (recontagem após a rodada 12): 150 clubes com 11+
versões no mesmo OVR (2.459 versões), todos 100% provisionais
(FD-v0.2).** Era 179 no início do trabalho; caiu para 158 após a
rodada 10 e 150 após a rodada 12, à medida que as rodadas calibraram
jogadores desses clubes. Os 150 restantes são exatamente os blocos sem
fonte (ex.: Al Ahly 33 a 64, Krylia/Rostov/Lokomotiv 27 a 73, Viettel
26 a 64, Orlando Pirates 26 a 64, Dynamo Makhachkala 26 a 73, Nam
Dinh/Ninh Binh 25 a 64, LNZ Cherkasy 25 a 73). Não há o que "corrigir"
neles sem fonte: o OVR uniforme é a simulação FD por faixa de liga, e
só uma base com OVR por jogador (as listadas no fim da rodada 12)
resolve cada clube.

**Quedas entre temporadas:** 1.761 versões caíram ≥ 5 pontos de
2025/26 para 2026/27 no mesmo clube, mas só 13 ainda estão FD-v0.2 em
2026/27 — e as 13 são 75 → 66 com o valor de 2025/26 também simulado
(FD-v0.2), ou seja, duas simulações de faixas de liga diferentes (ex.:
Pisa, Metz, Nantes, Heidenheim, Mallorca, Girona, West Ham), não uma
queda real sem explicação. As outras 1.748 quedas são correções da
simulação pela evidência calibrada em 2026/27 (ex.: jovens/reservas
que a simulação punha em 73 e o FC26/27 põe em 48–52, como Lim Jun-sub
no FC Seoul 73 → 48). Nenhuma queda inexplicável com evidência
contrária foi encontrada; nada foi alterado aqui.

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
