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

## Calibração 13 — polimento final, ligas principais (2026-12-08, mesma branch)

**Escopo:** as 8 ligas principais em 2026/27 — Premier League (568
versões), La Liga (510), Serie A (562), Bundesliga (503), Ligue 1
(477), Brasileirão Série A (634), Primeira Liga (473), Eredivisie
(444); 4.171 versões no total. Mais o top 100 do banco inteiro
(por OVR), qualquer que seja a liga do clube. Sem inventar nota: sem
evidência segura, a versão fica pendente com motivo. Nada de
facecards, README, formações ou packs; sem merge nem PR.

**Correção de bug — `norm_club`:** `Manchester United F.C.`
normalizava para `man utd` e `Manchester United` para `man united`,
então nenhum jogador do United casava por clube; o mesmo valia para
o Deportivo (`la coruna` vs `rc deportivo`). O `TOKEN_REPLACE` agora
é aplicado depois da busca em `ALIASES`, e o `CLUB_CANON` ganhou
`la coruna → deportivo` e `rc deportivo → deportivo`. Teste de
regressão em `test_calibrate_r13.py`.

**Novos tiers de casamento (FC27 completo primeiro, depois Kaggle
Rare, depois FC26; sempre mesmo clube, nunca cross-club):** apelidos
(`Fede Valverde`, `Isi Palazón`, `Ben White`, `Abde Ezzalzouli`),
variantes de transliteração (`Yehor Yarmolyuk` vs `Yarmoliuk`,
`Heorhiy Sudakov` vs `Georgiy Sudakov`), sobrenome+data de
nascimento (ex.: `Mbwana Samatta` vs `Ally Samatta`, `Aboubakar
Nagida` vs `Mahamadou Nagida` — mesmo sobrenome, clube, posição
exata e ano de nascimento, primeiro nome diferente), nomes de um
só token (`Yeremay`, `Haitam`, `Rafa`, `Kike`, `Beto`, `Allan`) e o
tier de subsequência que faltava para as linhas Rare do Kaggle.
Novos casamentos nesta rodada: **440 (312 OVRs alterados, 128
inalterados)** — FC27 completo 391, Kaggle Rare 42, FC26 7. Por tier:
apelido 193, variante de grafia 113, sobrenome+DOB 67, token único
27 (a lista em `calibration_report.json` é truncada em 400). Ex.:
Fede Valverde 75 → 87, Álex Grimaldo 75 → 85, Ben White 75 → 81,
Abde Ezzalzouli 75 → 81, Nico González (Newcastle) 75 → 81,
Sudakov 73 → 78, Yarmolyuk 78, Yeremay 77, Haitam 75 → 63.

**Re-checagem das já calibradas nas 8 ligas + top 100:** 3.093
versões re-verificadas contra o FC27 completo; **1.213 OVRs
corrigidos** (diferença ≥ 2; diferenças de ±1 foram deixadas como
ruído de edição — 747 casos, validados pela MAE FC27–FC26 de 1,82).
Por liga: ENG-PL 211, DEU-BL 204, ESP-LL 191, ITA-SA 186, FRA-L1
178, NLD-ED 115, PRT-PL 104, BRA-SA 15, top-100 fora das 8 ligas 9.
Maiores correções: Yan Diomande 66 → 84 (Real Madrid), Marco
Palestra 61 → 78 (Chelsea), Lennart Karl 63 → 77 (Bayern), Nico
O'Reilly 73 → 83, Victor Froholdt 71 → 82, Keisuke Goto 56 → 72,
Zavier Gozo 55 → 71, Víctor Muñoz 65 → 79 (Liverpool), Johan
Manzambi 67 → 80, Jacobo Ramón 64 → 76, Davide Bartesaghi 62 → 74.
Dylan Connolly 85 → 59: o 85 vinha da linha corrompida do Kaggle
Rare (ver abaixo) e o arquivo completo o corrige.

**Defeito encontrado e corrigido no tier sobrenome+DOB:** ele
casava irmãos/xarás de mesmo sobrenome no mesmo clube — `Malek El
Mala` com o irmão `Said El Mala` (Köln) e `Dani Martínez` com
`Rodrigo Mendoza Martínez` (Atlético). As guardas agora exigem
posição exata (não só compatível), ano de nascimento do FD conhecido
e igual ao ano da fonte quando ela o tem (a janela de idade do FC27
sozinha não basta), e sobrenome único no clube. Todos os 67
casamentos por sobrenome+DOB desta rodada foram verificados um a um
(nome curto vs nome completo, mesmo clube, posição e ano — ex.:
`Mipo Odubeko`, `Rob Atkinson`, `Luciano "Lucho" Vega`, `Dany
Rosero`, `Youssouf "Yussi" Diarra`, `Nick Markanich`, `Alonso
Aceves`, `Ed McGinty`, `Oliver "Ollie" Arblaster`, `Konstantinos
"Kostas" Fortounis`, `Ally Samatta`, `Gonzalo "Pity" Martínez`,
`Roberto "Gatito" Fernández`); nenhum falso positivo restante.
Testes de regressão em `test_calibrate_r13.py` (21 testes).

**Linhas corrompidas do Kaggle Rare:** 14 linhas Rare têm OVR ~30
acima do arquivo completo (ex.: Dylan Connolly 85 vs 59, Andriano
Lebib 91 vs 56); as outras 7.419 linhas sobrepostas concordam
exatamente (diferença 0). Por isso o FC27 completo vence sempre que
discorda. Após a correção do tier, resta **1 divergência FC27
registrada** (Connolly, resolvida a favor do arquivo completo).

**Jogadores de prêmio retidos:** os 10 do Ballon d'Or 2026 em
`award_2026.json` não tiveram o OVR base alterado (o boost +3 com
teto 94 de `catalog_release.py` é aplicado por cima; os testes fixam
Kane e Haaland em 94 finais). Registrados como `held_award`: Kane
89→90, Mbappé 91→91, Yamal 89→90, Rodri 90→90, Messi 86→89,
Kvaratskhelia 87→89, Dembélé 90→90, Haaland 90→91, Olise 86→90,
Fabián 83→86. Messi é do Inter Miami (MLS) e só entrou na
re-checagem pelo top 100. Rodri: o
`award_2026.json` traz o id Q101251126, que não tem versão 2026/27;
a versão dele é Q20994118 (`Rodrigo Hernández`, Barcelona) — uma
cisão de identidade pré-existente na base, registrada aqui e não
alterada. Messi (Q615) e Rodri foram resolvidos por essa via.

**Resultado por liga (versões com evidência / total):**

| Liga | Antes | Depois | Novos casamentos r13 | Re-checagem corrigida | Sem evidência |
|---|---|---|---|---|---|
| Premier League | 537/568 | 544/568 | 10 | 211 | 24 |
| La Liga | 482/510 | 500/510 | 16 | 191 | 10 |
| Serie A | 523/562 | 530/562 | 5 | 186 | 32 |
| Bundesliga | 477/503 | 485/503 | 7 | 204 | 18 |
| Ligue 1 | 444/477 | 449/477 | 4 | 178 | 28 |
| Brasileirão | 366/634 | 366/634 | 0 | 15 | 268 |
| Primeira Liga | 406/473 | 426/473 | 19 | 104 | 47 |
| Eredivisie | 414/444 | 420/444 | 5 | 115 | 24 |
| **Total 8 ligas** | **3.649/4.171** | **3.720/4.171** | **66** | **1.204** | **451** |

**Top 100 e XIs verificados:** após a rodada, o top 100 só diverge
do FC27 em ≥ 2 pontos nos 3 retidos por prêmio (Kvaratskhelia 87 vs
89, Messi 86 vs 89, Olise 86 vs 90). Os 11 titulares por OVR de Real
Madrid, Barcelona, Man City, Liverpool, Bayern, PSG, Inter, Milan,
Arsenal, Chelsea, Man Utd, Juventus, Napoli, Dortmund, Leverkusen,
Atlético, Benfica, Porto, Sporting, Ajax, PSV e Feyenoord conferem
com o FC27 (diferença máxima ±1), exceto os retidos por prêmio
(Olise, Kvaratskhelia, Fabián). Os XIs de Flamengo, Palmeiras e
Corinthians não têm casamento no FC27 — o FC27 só cobre o Bahia no
Brasil — e seguem com OVRs de eFootball/FC25; o Brasileirão continua
o gargalo: 268 versões sem evidência (continua 366/634 calibrado,
57,7%) e nenhum casamento novo nesta rodada.

**Achados reportados, não alterados (fora do escopo de
calibração):** jogadores no clube errado segundo o FC27/FC26 —
Gabriel Jesus no FC Barcelona (FC27: Arsenal), Lucas Paquetá no
Flamengo (FC26: West Ham), Dani Carvajal no Getafe (FC27: Real
Madrid), Lucas Villalba com versão duplicada (Botafogo FW 71
calibrada + Cruzeiro DF 73 provisória). Mover jogadores entre clubes
exige corrigir os elencos-base do histórico e reconstruir, não é
calibração. **25 linhas de elenco sem posição e sem versão** em
2026/27 nas 8 ligas (La Liga 5, Eredivisie 20, incl. Joey Veerman);
10 têm casamento no FC27 (ex.: Gonzalo Petit 69 FW Betis, Driouech
72 FW PSV, Sami Ouaissa 74 MF NEC), 15 não têm. Nenhuma versão nova
foi inserida — isso contornaria o pipeline `ratings.build` e mudaria
os totais fixados.

**Novos totais: 14.277 / 22.499 versões 2026/27 calibradas (63,5%)**,
contra 13.903 (61,8%) antes da rodada; **8.222 sem evidência**
(contra 8.596); pendentes com OVR ≥ 75: **276** (era 318). Links de
PlayStyle aprovados: **17.313** (era 17.171; +142). Testes:
**115/115 passando** (94 antigos + 21 novos em
`test_calibrate_r13.py`); o total fixado em
`test_offline_catalog.py` foi atualizado de 17.173 para 17.315
(17.313 calibrados + 8 curados − 6 sobrepostos). Auditoria
`audit_catalog.py --season 2026/27`: integridade ok, 0 erros de
chave estrangeira; `release_ready` continua `false`.

**Ainda pendente nas ligas principais (451 sem evidência):** na
maioria, jovens/reservas sem linha no FC27 (ex.: PL — Jaydan
Kamason, Tynan Thompson, Dan Armer no United; La Liga — Dani
Carvajal no Getafe, Adama Traoré e Riki Rodríguez no Deportivo;
Serie A — Franck Kessié no Atalanta; Bundesliga — vários jovens do
Bayern; Primeira Liga — Gabriel Mec no Porto; Eredivisie — Mika
Mármol no Feyenoord) e, no Brasileirão, 268 versões — o bloco
inteiro depende de uma fonte que cubra o campeonato (o FC27 não
cobre; eFootball/pesdb só cobrem parte dos clubes).

## Corte das 53 ligas sem expressão (08/12/2026)

Aprovado pelo usuário em 08/12/2026, lista em `excluded_competitions.json`
e script em `cut_leagues_53.py`; backup pré-corte em
`../fd-backup-cut-53/`. Foram cortadas 53 competições sem expressão
(Peru, Chile, Angola, Ucrânia, Vietnã, Irlanda, Croácia, Sérvia,
Eslováquia, Finlândia, etc. — lista completa no JSON), mantidas as
37 ligas restantes + Inglaterra com 3 divisões.

**Escopo — somente 2026/27.** As 53 competições têm 11.152
`club_seasons` e 27.604 `squads` em outras temporadas: isso é
histórico e ficou. Clubes, pessoas e `competitions` não foram
apagados do cadastro; só saíram as linhas de elenco e as versões de
cartas de 2026/27 dessas ligas. Jogadores que também jogam em liga
mantida em 2026/27 (75 pessoas) mantêm a pessoa e a versão da liga
mantida. `fd.sqlite` (base Reep/OpenFootball) não foi tocado.

**Removido em 2026/27:** 7.296 versões, 7.301 linhas de elenco,
573 `club_seasons` de 573 clubes, 58.368 atributos, 1.278 links de
PlayStyle aprovados, 1.555 linhas de calibração, 7.296 entradas da
fila de facecards, 339 `club_ratings`, 704 linhas de performance.
Jogadores distintos só nas ligas cortadas: 7.152.

**Novos totais (2026/27): 15.203 versões** (era 22.499), 14.991
jogadores distintos (era 22.139), 39 competições com elenco (eram
92). **Calibrado: 12.722 linhas de calibração / 15.203 = 83,7%**
(era 14.277 / 22.499 = 63,5%); pelo critério de método alterado,
12.025 / 15.203 = 79,1%. Sem evidência nenhuma: 2.481 (era 8.222).
Pendentes com OVR ≥ 75: 276 (nenhum era das ligas cortadas — todos
tinham OVR 73 ou 64). Nacionalidade faltante: 62 → 36. Links de
PlayStyle aprovados: 17.313 → 16.035. Maiores blocos que sobram sem
evidência: Remo 45 (elenco fictício no eFootball), Orenburg 31,
Al Dhafra 31, Krylia Sovetov 27, Kashiwa Reysol 27, Zenit 27,
Rostov 27, Lokomotiv Moscou 27.

**Reprodutibilidade:** `enrich.py` lê `excluded_competitions.json`
e pula `club_seasons`/`squads` 2026/27 dessas competições num
rebuild; `ratings.py` constrói as versões a partir dos elencos,
então sem elenco não há versão. Testes: ver seção abaixo. A
constante de PlayStyles aprovados em `test_offline_catalog.py` foi
atualizada de 17.315 para 16.037 (16.035 calibrados + 8 curados −
6 sobrepostos) por consequência direta do corte. A nota da
auditoria em `audit_catalog.py` deixou de fixar "22.499" e passou a
usar o total real da temporada.

## Rodada 14 — o que faltava depois do corte (08/12/2026)

**Dois achados antes de qualquer fonte nova.** (1) O mapa
`FC25_LEAGUE_TO_COMP` usava códigos que não existem no FD:
CHN-SL, GRC-SL, ARE-PL, SCO-PL, CHE-SL e AUT-BL — os códigos reais
em `club_seasons` são CHN-L1, GRC-L1, ARE-L1, SCO-L1, CHE-L1 e
AUT-L1. Nenhuma linha FC25 da China, Grécia, Emirados, Escócia,
Suíça ou Áustria tinha como casar. Corrigido; teste novo em
`test_calibrate_fc25.py::test_round14_league_codes_match_fd_competitions`.
(2) Das 3.178 versões em FD-v0.2, 697 já tinham linha de
calibração com OVR igual ao provisório (o casamento existia, a nota
não mudou) — o conjunto sem evidência nenhuma era 2.481, não 3.178.

**Fontes novas (só carta base, nunca especial/evento).**
eFootballDB, páginas de time completas coletadas em 08/12/2026,
substituindo as linhas antigas dos mesmos clubes (uma linha por
jogador; sem duplicata, para o casamento não ficar ambíguo):
Kashiwa Reysol 16533 (40 linhas, crawl 06/12), Kashima Antlers
16530 (36, 04/12), Vissel Kobe 16542 (40, 02/12, nomes curtos como
GONDA/HARUYA/DAIJU), Kawasaki Frontale 163 (36), Urawa Red Diamonds
147 (33, 04/12), Sanfrecce Hiroshima 159 (31), Shabab Al Ahli Dubai
FC 20560 (34; clube FD "Shabab Al Ahli Club"), Al Jazira Club 18288
(24, 04/12) e Al Wasl FC 21772 (35, crawl 23/11, 15 dias, nomes
curtos). `raw/efootball_base.csv`: 469 → 741 linhas, 21 → 24
clubes. Nacionalidade só foi registrada onde a página mostrava por
jogador (cartas do XI de Kawasaki, Sanfrecce e Shabab); no resto,
em branco. Posições são as da lista numerada do elenco (o XI
desloca algumas: Naganuma LB no XI e LMF no elenco).

**Resultado desta rodada: +137 versões com evidência, +133 com
método alterado.** eFootball: 149 casamentos, 118 com OVR alterado
(Kashiwa 19, Kawasaki 18, Shabab 17, Urawa 16, Vissel 15, Al Jazira
14, Sanfrecce 13, Al Wasl 10, Kashima 6). FC25 (mapa corrigido): 20
casamentos, 15 alterados (GRC-L1 7, CHN-L1 3, ARE-L1 3, CHE-L1 2,
CZE-L1 2, COL-L1 2, PRT-PL 1). FC26/FC27/pesdb não trouxeram nada
novo além de re-casamentos com OVR igual. **Novos totais:
12.859 / 15.203 versões com evidência (84,6%)**, contra 12.722
(83,7%); **pelo critério de método alterado, 12.158 / 15.203 =
80,0%** (era 12.025 = 79,1%). FD-v0.2: 3.178 → 3.045. Sem
evidência nenhuma: 2.481 → 2.344. **Pico de OVR 73: 2.428 →
2.344 cartas** (em FD-v0.2: 2.137 → 2.051) — 84 cartas saíram do
pico, quase todas no Japão e nos Emirados, onde elencos inteiros
estavam em 73/64. Pendentes com OVR ≥ 75: 276 (inalterado — nenhum
era dos blocos desta rodada). PlayStyles: nada novo (0 inseridos).

**Extrapolação abaixo da faixa do ajuste.** A conversão eFootball
foi ajustada em base 71–85; 22 dos 118 OVRs alterados usam base
abaixo de 65. Os menores: Richard Monday Ubong (Vissel, GK, base
56 → FD 53), Gabriel Vareta e Renato Júnior (Al Wasl, base 58 →
55), Suhail Abdulla (Al Wasl, base 59 → 57). A fórmula documentada
foi aplicada como nas rodadas anteriores (pesdb já tinha base 59 →
57); não há piso além do clamp [48, 94].

**Rússia: sem fonte, 408 versões paradas.** O eFootball removeu os
clubes russos em 2022; verificado em 08/12/2026 que o pesdb.net não
tem nenhum clube russo — o filtro `club_team="Zenit"` é ignorado e
devolve a lista inteira (42.539 linhas), o mesmo que acontece com
"Al Ain", "Al Dhafra" e "Sharjah" (o pesdb não tem a liga dos
Emirados). FC26/FC27/FC25 também não cobrem a Rússia. Fontes com
números para a RPL existem mas não são OVR e não foram usadas:
Field Insider e Goal Analytics (forma), ffscout (estimativa de
máquina + voto de torcedor, 0–20). Candidato para decidir depois:
a base do FM27 (footballmanagerblog.org lista os 399 jogadores da
RPL com CA/POT) — exigiria validar um ajuste CA→OVR como o do
eFootball e decidir sobre a licença dos dados da SI; Augusto não
tem o FM27 no PC, então não dá para extrair do próprio jogo/save.

**Emirados: 10 clubes sem página encontrada.** Al Dhafra (31
versões, o maior bloco), Ajman (21), Hatta (21), Sharjah (20), Khor
Fakkan (18), Al-Nasr (15), Kalba (15), Al Wahda (14), United FC
(13) e Baniyas (11) não têm página de time indexada no
efootballdb.com e não estão no pesdb. O FC25 só tinha 34 linhas dos
Emirados (nov/2024) e casou 3. Ficam pendentes até aparecer uma
fonte que cubra a liga — os 31 do Al Dhafra são todos OVR 64.

**Brasil: Remo continua 0.** O elenco do Remo no eFootball é
fictício nos dois bancos (nomes inventados como "Batatinha Delfim"
no efootballdb e OVR 55–57 no pesdb); nenhum jogador real casa.
Cruzeiro (26), Palmeiras (19) e Bragantino (22) seguem pendentes
porque o pesdb só tem 4–9 linhas por clube e o efootballdb mantém
snapshots defasados; os casamentos desta rodada no Brasil vieram
só do FC25 (Ajman/Sharjah/United são Emirados; no Brasil, 0 novos
nesta rodada — os 4 do Corinthians no log são re-casamentos).
Vitória (19) e Santos (18) têm linhas eFootball, mas os pendentes
são reservas/jovens fora do elenco do jogo (ex.: "Gabriel" e
"Souza" no Santos, nomes de um token que não casam com segurança).

**Japão: o que sobrou é jovem/reserva fora do eFootball.**
Machida (18), Gamba (17), V-Varen (17), Yokohama FM (15), JEF (14)
e os demais têm pendentes que não estão nos elencos do jogo
(ex.: Hayato Tanaka e Shun Nakajima no Kashiwa; Sho Omori e
Haruto Matsumoto no Kashima). Gamba não tem página indexada no
efootballdb; o pesdb tem 20 linhas do clube, já usadas.

**O que ficou pendente e por quê (2.344 sem evidência):**
Rússia 408 (sem fonte — ver acima); Emirados 186 (10 clubes sem
fonte); Remo 45 (elenco fictício); Brasil 268 (Cruzeiro 26,
Bragantino 22, Palmeiras 19, Vitória 19, Santos 18, Coritiba 15,
Internacional 15, Chapecoense 15 e outros — fontes parciais e
defasadas, resto jovem/reserva); Japão 186 (Machida 18, Gamba 17,
V-Varen 17, Yokohama FM 15, JEF 14 e outros — jovens e reservas
fora do eFootball); Tchéquia 209 e Grécia 172 (o FC27 só lista 92
e 123 linhas dessas ligas; o FC25 é de nov/2024 e casou pouco);
Colômbia 94, China 69, Espanha 2ª divisão 59, EUA 58, México 49,
Portugal 47, Arábia Saudita 41, Coreia 39, Itália Série B 37,
Romênia 36, Bélgica 34, Itália 32, Turquia 32, Austrália 29,
França 28, Inglaterra 24, Holanda 24, Championship 21 e o resto
espalhado nas demais ligas — em geral jovens/reservas sem linha
em nenhuma base aberta, ou nomes de um token ("Gabriel", "André",
"Matheus") que não casam com segurança.
Corinthians segue com 11 sem casar (Raniele, Hugo, André Carrillo,
Kaio César, Luiz Gustavo, Breno Bidon, João Pedro, Kayke, Felipe
Longo, Gui Negão, Dieguinho — e os de um token André, Gabriel,
Matheus). Kaggle FC27 Rare e FC25 Sofifa de jun/2025 continuam
pedindo login e não foram usados; os espelhos sem login tentados
foram os mesmos arquivos já pinados em `fc_sources.json`.

**Nacionalidades e histórico (esta rodada):** re-rodados
`resolve_nationality.py` e `resolve_history_links.py` em 08/12/2026,
com consulta nova ao Wikidata — **0 resolvidos nos dois**.
Nacionalidades: 36 pendentes (17 sem P27 no Wikidata, 19 com
dupla nacionalidade — por regra, dupla fica pendente, nunca se
adivinha). Histórico: 964 sem link (714 sem nenhum candidato no
base, 118 com nome igual mas sem corroboração, 67 ambíguos, 33 com
DOB divergente, 31 com DOB desconhecido, 1 em revisão de QID
duplicado). Dos 249 elegíveis re-checados por P569: 95 sem P569
com precisão de dia, 149 com DOB diferente do base e 5 ainda
ambíguos depois do DOB. Nenhum número mudou; os testes que fixam
36/964 continuam passando.

**Reprodutibilidade:** backup pré-rodada em
`../fd-backup-r14/` (fd_ratings.sqlite, fd_history.sqlite e
efootball_base.csv da r13). `raw/` continua git-ignored; só
código/relatórios vão para o GitHub. Testes: ver seção abaixo.

## Corte de Rússia, Emirados, Remo, Tchéquia e Grécia (08/12/2026)

Aprovado pelo usuário em 08/12/2026; alvos em
`excluded_competitions.json` (RUS-L1, ARE-L1, CZE-L1, GRC-L1) e
`excluded_clubs.json` (Clube do Remo, Q2552872); script em
`cut_leagues_rus_are_remo_cze_grc.py`; backup pré-corte em
`../fd-backup-cut-rus-are-remo-cze-grc/`.

**Escopo — somente 2026/27.** As 4 competições saíram inteiras; o
Remo saiu sozinho — ele joga o BRA-SA e os demais clubes
brasileiros ficaram. Clubes, pessoas e `competitions` não foram
apagados do cadastro; só saíram as linhas de elenco e as versões
de cartas de 2026/27 dos alvos. Nenhum dos 61 clubes cortados
jogava outra competição em 2026/27. Jogadores que também jogam em
liga mantida em 2026/27 (13 pessoas) mantêm a pessoa e a versão
da liga mantida. `fd.sqlite` (base Reep/OpenFootball) não foi
tocado.

**Removido em 2026/27:** Rússia 426 versões (16 clubes), Emirados
266 (14 clubes), Tchéquia 318 (16 clubes), Grécia 355 (14 clubes),
Remo 49 — **total: 1.414 versões, 1.414 linhas de elenco, 61
`club_seasons` de 61 clubes**, 11.312 atributos, 482 links de
PlayStyle aprovados, 394 linhas de calibração (FC26 276, FC27 60,
FC25 17, eFootball 41, pesdb 0), 1.414 entradas da fila de
facecards, 61 `club_ratings`, 494 linhas de performance.
Jogadores distintos só nos alvos cortados: 1.393.

**Novos totais (2026/27): 13.789 versões** (era 15.203), 13.598
jogadores distintos (era 14.991), 35 competições com elenco (eram
39). **Calibrado: 12.465 linhas de calibração / 13.789 = 90,4%**
(era 12.859 / 15.203 = 84,6%); pelo critério de método alterado,
11.788 / 13.789 = 85,5% (era 80,0%). Sem evidência nenhuma: 1.324
(era 2.344). Pendentes com OVR ≥ 75: 276, sem mudança (nenhum era
dos alvos cortados). Nacionalidade faltante: 36, sem mudança
(nenhum dos 36 joga nos alvos cortados). Histórico sem link: 964,
sem mudança. Links de PlayStyle aprovados: 16.035 → 15.553.
Maiores blocos que sobram sem evidência: Cruzeiro 26, Red Bull
Bragantino 22, Palmeiras 19, Vitória 19, Santos 18, Machida
Zelvia 18, V-Varen Nagasaki 17, Torreense 17, Gamba Osaka 17,
Atlético Mineiro 17.

**Reprodutibilidade:** `enrich.py` lê `excluded_competitions.json`
e `excluded_clubs.json` e pula `club_seasons`/`squads` 2026/27
desses alvos num rebuild. `update_reports_after_cut.py` ajustou
`calibration_report.json` (totais, listas de matches e
`pending_by_club` recalculados do banco; as
`divergence_resolutions` históricas e os contadores por rodada não
mudam). A constante de PlayStyles aprovados em
`test_offline_catalog.py` foi atualizada de 16.037 para 15.555
(15.553 calibrados + 8 curados − 6 sobrepostos — nenhum dos 8
curados é de clube cortado) por consequência direta do corte.

## Rodada 15 — PES anteriores (PES 2021) (08/12/2026)

Último tier da calibração, depois do FC25, para as versões sem
nenhuma evidência nas fontes mais novas. **Resolvidas 41 das 1.324
pendentes** (39 com o método alterado para `PES2021-calibrated`; 2
— Monchu e Juanpe — com OVR igual ao simulado, 73, então o método
segue `FD-v0.2` mas com linha de calibração `PES2021`).
**Novos totais (2026/27): 12.506 linhas de calibração / 13.789 =
90,7%** (era 90,4%); pelo critério de método alterado, 11.827 /
13.789 = **85,8%** (era 85,5%). **Sem evidência nenhuma: 1.283**
(era 1.324). Nenhum clube/liga cortado foi tocado; nenhuma carta
especial (só `method='FD-v0.2'`); nenhum facecard, README, formação
ou pack. Backup pré-rodada em `../fd-backup-r15/`.

**Decisão de escala — OVR PES 2021 usado direto, sem conversão.**
Validação em 43 pares do mesmo jogador presentes no PES 2021 e no
FC26, identidade verificada (nome + ano de nascimento +
nacionalidade): OLS FC26 = 33,31 + 0,543 × PES2021; viés médio
(FC26 − PES2021) = +0,56; MAE do uso direto = 4,88; MAE da
conversão eFootball (−21,78 + 1,329 × OVR) = 6,60; MAE do OLS =
4,38. A conversão eFootball é pior que o uso direto — a escala PES
2021 já é a escala EA (ex.: Messi 94, Arana 76 = FIFA 21 76, Diego
Alves 81, Arrascaeta 82). Por idade em 2021: ≤25 anos viés +3,25
(n=24 — jovens sobem, com outliers de estrelas jovens: Raul Moro
+14, Marcos Leonardo +15, Johnny Cardoso +13); >25 anos −2,84
(n=19); ≥30 anos −6,50 (n=8). O padrão de envelhecimento é real
mas a variância é enorme — **nenhum ajuste genérico por idade foi
aplicado** (seria inventar precisão); em vez disso, a regra de
anacronismo abaixo decide por jogador, e o documento registra que
valores de jovens são pisos conservadores e valores de veteranos
podem estar ~2 acima. OVR aplicado com clamp [48, 94];
`version_calibration` registra source `PES2021`, fc_id
`pesdb2021-team-<slug-do-clube>` e match_key com o OVR base entre
parênteses. Delta PES2021 − sim FD nas 41: média −0,49, mediana 1,
mín −11 (Jefferson Galego 73 → 62), máx +9 (Felipe Anderson 73 →
82); 21 subiram, 18 caíram, 2 iguais.

**Coleta.** pesdb.net, seção PES 2021 (15.949 jogadores na
listagem), e pesmaster.com, **somente páginas console** — páginas
Mobile nunca são primárias (ratings diferem em até ±5: Weverton
console 78 vs mobile 81, Danilo Barbosa console 77 vs mobile 74,
John console 67 vs mobile 71, C. Sánchez console 79 vs mobile 74).
Regras R1–R5 do pesdb (ver `fc_sources.json` 'pesdb2021'): carta
base (Standard) somente, nunca POTM/Epic/Highlight/Trending; menor
OVR não-especial por jogador (ex.: Arana LB 86 featured ignorado,
base 76; Gerson 86 featured ignorado, base 81); uma linha por
(jogador, clube). Arquivo de coleta: `pesdb2021_collect.csv` (344
linhas: 10 elencos completos console + 24 linhas da rodada 2b).
Arquivo aplicado: `raw/pesdb2021_base.csv` — **allow-list curada
de 41 linhas, não um crawl em massa**: `player_name` é o nome FD,
`club_fd` o clube FD 2026/27, `pes_name`/`pes_team` o nome/clube
como no PES 2021, `person_id` a chave de identidade FD. O tier
reutiliza `match_short_source` e **exige ainda que o `person_id`
da linha seja igual ao da versão FD** antes de aplicar; dry-run
pré-rodada confirmou 41/41 casando 1:1 com o `person_id` certo e
**zero** matches fora da allow-list nos 1.324 pendentes.

**Ressalva de anacronismo (obrigatória).** OVR de PES 2021 é de
2021, não de 2026/27 — é evidência de nível relativo, registrada
com method `PES2021-calibrated`. Excluído (ficou pendente, com
motivo) quem mudou muito de nível desde 2021: virou titular de
seleção ou subiu muito (Kashifu Bangunagande 63, Haruya Fujii 62,
Go Hatano 59 — todos reservas em 2021 e hoje titulares/convocados,
gap estimado ~6–7); envelheceu para clube/liga claramente mais
fraco (Rodrigo Moledo 78, Hotaru Yamaguchi 73, Masaaki
Higashiguchi 73, Shu Kurata 71, Léo 69 @Rio Ave, Weverton console
78, Vardy, Carvajal, James Rodríguez, Coutinho, Neto, Adama
Traoré, Marçal, Reinaldo, Volpi, Fagner, Rony Lopes, Costinha,
Jackson Martínez, Tecatito Corona). Incluído quem manteve o nível
ou tem ≤32 anos; jovens/reservas sem outra fonte são o público
alvo da rodada, com esta ressalva. Falsos matches rejeitados:
Paulinho 82 @Guangzhou (nome de um token, sem DOB, posição
incompatível), Vitor Ramon, Gabriel Barbosa 82 @Flamengo (nome FD
de um token + clube diferente = fallback de um token barrado).

**Incluídos (41, OVR PES 2021):** Éverson 77, Gerson 81, Thiago
Maia 76, João Paulo 75, Heitor 67, Keiller 66, Andreas Pereira 78,
Mohamed Fares 77, Hotaka Nakamura 67, Yoshitake Suzuki 63, Ryō
Hatsuse 68, Takuya Yasui 63, Diego Pituca 74, Sho Inagaki 69,
Matheus Thuler 70, Maurício 71, Tyias Browning 68, Kei Ishikawa
62, Shumpei Naruse 63, Kazunari Ichimi 67, John Hou Sæter 67, Nico
Yennaris 72, Monchu 73, Valery Fernández 70, Juanpe 73, Maycon 76,
Fernando 71, Tetê 78, Matheus Fernandes 72, Bernard 77, Felipe
Anderson 82, Danilo Barbosa 77, Ryotaro Meshino 67, Crysan 69,
Kewin 65, Jefferson Galego 62, Kaio 75, Wanderson 78, Matías Viña
74, Gustavo Scarpa 78, Gustavo Gómez 81. Por liga (códigos FD):
BRA-SA 20, JPN-L1 12, CHN-L1 4, MEX-L1 2, ITA-SA 1, PRT-PL 1
(Académico de Viseu, código FD), KOR-L1 1 (Bucheon, código FD).
Por clube: Atlético Mineiro 4, Palmeiras 4, Cruzeiro 3, Fagiano
Okayama 2, Gamba Osaka 2, Bragantino 2, Grêmio 2, Internacional,
Bahia, Chapecoense, Coritiba, Lazio, Machida Zelvia, JEF United,
V-Varen Nagasaki, Nagoya, Vissel Kobe, Shanghai Port, Shimizu,
Kashiwa, Tokyo Verdy, Yunnan Yukun, Shanghai Shenhua, Juárez,
Viseu, Atlético San Luis, Shandong, Bucheon e Botafogo 1 cada.
Por versão do PES: todas PES 2021 base (console); por fonte:
pesdb 2 (Éverson, Pituca), pesmaster-console 39. Dois casos com
evidência indireta documentada: Gustavo Gómez 81 — página console
do Palmeiras não surgiu na busca, valor da lista "Versions" do
pesmaster (nome falso console Helge Solis) corroborado pelo
eFootball 2022 (Helge Solis CB 81); Gustavo Scarpa 78 — mobile 78
+ lista "Similar Players" da página console de Érik Lamela (78
AMF). Correção de clube na verificação: o Scarpa está no Clube
Atlético Mineiro em 2026/27, não no Palmeiras.

**Aliases usados:** Tyias Browning = Jiang Guangtai (nome chinês
no PES 2021); Nico Yennaris = Li Ke; Crysan = Cryzan (grafia PES);
Gustavo Gómez = Helge Solis (nome falso console, Palmeiras não
licenciado); Matías Viña = M. Viña; Weverton = O. Valente.

**Erros de dado FD encontrados, NÃO alterados nesta rodada
(precedente: documentar, não corrigir):** Maurício — o FD diz
nacionalidade Paraguay, o real é Brazil (n. 2001-06-22,
ex-Internacional → Palmeiras); Denis Simani — o FD diz DOB
1998-09-23, o real nasceu em 1991-10-13 (Wikipedia, SoFIFA,
StatsCrew concordam; 32 jogos pelo Vaduz em 2020/21) — corrigir a
DOB liberaria o FC27full 65.

**Não aplicado porque existe evidência FC atual (follow-up de
correção do matcher, fora desta rodada):** Danilo (Botafogo FR,
FC27full 78 — o tier de escopo de clube usa `.get()` com chave
exata `'botafogo fr'` vs `'botafogo'`, embora `clubs_equal` seja
True); Moukoko (FC26 73 @Copenhagen). **Sem valor PES 2021
estabelecido (pendentes):** Zé Rafael (só mobile 76, nome falso
console desconhecido; duas versões em 2026/27), Reinier (nenhuma
página console do Dortmund), Iago Borduchi (Augsburg não
licenciado no PES 2021), Mads Valentin (ambiguidade "M. Pedersen":
console 67, 182 cm, pé direito vs mobile 69, 178 cm, pé esquerdo;
e o FD o chama "Mads Valentin" enquanto o FC26 o tem como "Mads
Pedersen" 72 @Augsburg — alias a resolver), Denis Simani (sem
página PES 2021), Batata (só existe Bruno Batata, n. 1984, pessoa
diferente). **Bloqueios de coleta:** rede do sandbox bloqueia
`curl` direto (coleta só via busca/fetch de página); fetch de
página de time trunca a cauda de menor OVR (~24 primeiras linhas);
páginas console do pesmaster são o elenco de lançamento (set/2020)
e omitem contratações do meio da temporada (ex.: Gamba sem Dawhan,
Wellington Silva, Leandro Pereira); página console do Palmeiras
não surgiu na busca (só Mobile); Augsburg e Vaduz sem página de
time no PES 2021. Os elencos 2b (Beijing, Girona, Shakhtar, Rio
Ave, Santa Clara, Moreirense, Krasnodar, Sion) foram adjudicados
contra a lista de candidatos 2020/21; só os valores adjudicados
foram preservados em `pesdb2021_collect.csv` — um re-cruzamento
completo desses elencos contra pendentes sem clube 2020/21 no
histórico (tabela `squads` é esparsa) não foi preservado.

**Por que restam 1.283.** Teto medido antes da rodada: só 14
pendentes estavam no mesmo clube em 2019–2022 e 158 em qualquer
elenco em 2020/21 — turnover de elencos 2021→2026. Os ~1.074
restantes não eram profissionais em elencos rastreados em
2019–2022 (jovens/reservas) ou jogam em ligas fora do PES 2021
(MLS, SAU-PL, KOR-L1, AUS-L1, ROU-L1, SWE-L1, etc.) e quase
certamente não estão no PES 2021. Maiores blocos que sobram:
Cruzeiro 23, Bragantino 20, Vitória 19, Santos 18, Machida
Zelvia 17, Torreense 17, V-Varen Nagasaki 16, Palmeiras 15,
Yokohama F. Marinos 15, Gamba Osaka 15.

**Reprodutibilidade:** `python verify_allow_r15.py` (confere as
41 linhas contra `pending_r15.csv` + DB: nome + DOB + clube +
posição + método FD-v0.2); `python calibrate_ratings.py` (o tier
PES2021 roda por último; re-rodar é determinístico — as 41 linhas
são reescritas por `INSERT OR REPLACE`). Testes e auditoria da
rodada: `python -m unittest discover -v` — **116 testes, todos OK**
(366,7 s, exit 0; só um ResourceWarning pré-existente em
test_wikidata_resolutions). `python audit_catalog.py --season
2026/27` — integridade ok nos 4 bancos, 0 erros de FK, 0 órfãos,
0 versões sem 8 atributos; `release_ready` continua false;
`audit_catalog_report.json` regenerado (a nota passou a contar os
41 PES2021-calibrated; `audit_catalog.py` e `audit_regen.py`
ganharam o contador `p21_cal`).

## Rodada 16 — eFootball/pesdb: Brasil, Ásia e resto (09/12/2026)

**Antes (rodada 15):** 12.506 linhas calibradas (90,7%) / 11.827
estrito (85,8%); sem evidência 1.283; nacionalidade faltando 36;
histórico não ligado 964; `approved_playstyles` 15.555.
**Depois (runs 1–5):** **12.907 linhas calibradas (93,6%) / 12.192
estrito (88,4%)**; sem evidência **882**; nacionalidade faltando
**2**; histórico não ligado: lista curada **958** (auditoria conta
964 no BD, `catalog_id IS NULL` — os 6 QIDs rejeitados saíram só
da lista de trabalho); `approved_playstyles` **15.604** (links
aprovados 2026/27 na auditoria: 15.602). **Definição:** "linhas" =
versões com linha em `version_calibration` (evidência encontrada,
inclusive quando o OVR calibrado é igual ao estimado FD);
"estrito" = versões cujo `method` deixou de ser `FD-v0.2`, isto
é, o OVR de fato mudou com a calibração. `release_ready`
continua false.

**Backup antes de mexer:** `fd-backup-2026-12-09-final/` (443 MB),
cópia integral do build pré-rodada-16.

**Runs 1–3 — Brasil + Ásia (+239 linhas, 12.506 → 12.745).**
Coleta eFootball/pesdb por time (efootballdb + pesdb.net,
cartas base): Brasil 73 linhas, Ásia 109 linhas, fundidas em
`raw/efootball_base.csv` (761 → 810) e `raw/pesdb_base.csv`
(486) com dedup pela chave (nome, clube cru, posição) — NÃO
pelo clube normalizado: a chave normalizada colapsava
indevidamente dois Carlos Eduardo no Mirassol (AMF 73 / LWF 70)
e dois Kento Hashimoto no FC Tokyo (LB 68 / CMF 71); ambos
restaurados. Correções incluídas: Paulinho (footballer, 2000)
→ Paulinho; José Manuel pajitas lopeziña → Flaco López;
adicionados Jefté (Palmeiras, LB 71) e Paulo Roberto (Coritiba,
CF 58), verificados nas páginas de time do efootballdb em
09/12/2026; Henry Heroki → Hiroki Mochizuki.

**Matcher v2 (`match_fallback_v2`).** Nome-variante + DOB,
cross-club: exige ano de nascimento, sobrenome + primeiro
token compatível, candidato único e posição compatível; nome
completo exato + DOB sobrepõe conflito de nacionalidade.
`CLUB_CANON` ganhou: botafogo fr → botafogo, esporte clube
bahia → bahia, esporte clube vitoria → vitoria, galatasaray sk
→ galatasaray, fenerbahce sk → fenerbahce, atletico banfield →
banfield, atletico junior → junior, tigres uanl → tigres,
pumas unam → pumas, sepsi osk sfantu gheorghe → sepsi osk,
chongqing tonglianglong → chongqing, diriyah → al diriyah,
austria lustenau → austria. `NAME_ALIASES` ganhou 15 entradas
(mads valentin → mads pedersen, nacho sosa → ignacio sosa,
juan quintero → juan fernando quintero, ze carlos → jose carlos
reis goncalves, jose manuel lopez → flaco lopez, luciano
rodriguez → luciano rodriguez rosales, emiliano martinez →
emiliano martinez toranza, matheus bahia → matheus bahia
santos, juanpe jimenez → juan pedro jimenez melero, jonathan
junior → jonathan luiz moreira rosa junior, marcus indio →
marcus vinicius ferreira teixeira, leandro rocha → leonardo
miramar rocha, alexandre pisano → alex kouto horio pisano,
park sang hyeok → park sang hyuk, hwang do yoon → hwang do yun).

**Correções de dados da base (`data_corrections.json` +
`apply_data_corrections.py`, aplicadas em `fd.sqlite` people e
`raw/people.csv`):** Denis Simani DOB 1998-09-23 → 1991-10-13;
Yimmi Chará DOB 1992-04-02 → 1991-04-02; Maurício
nacionalidade Paraguai → Brasil (dual: nascido no Brasil,
naturalizado paraguaio em fev/2026, joga pela seleção do
Paraguai). `sources.json`: sha256 do Reep atualizado para o
arquivo corrigido, com nota.

**Nacionalidades (`apply_nationality_r16.py`):** 34 de 36
resolvidas e aplicadas (13 simples + 21 dual esportiva,
fonte 'wikipedia', squads 2026/27). Pendentes (2): Brooklyn
Ezeh (DEU/NGA, sem seleção — sem nacionalidade esportiva a
escolher) e Víctor Sánchez (nome ambíguo). **Histórico:** 6
QIDs rejeitados (não-jogadores) removidos da lista pendente
(964 → 958); 0 links novos na rodada.

**Run 4 — resto (+157 linhas, 12.745 → 12.902).** Coleta resto
(`raw/efootball_r16_resto.csv`, 173 linhas, 61 clubes):
154 eFootball + 19 pesdb. Fundidas com a mesma chave dedup
(nome, clube cru, posição): `raw/efootball_base.csv` 810 →
964, `raw/pesdb_base.csv` 486 → 505 (as 19 linhas pesdb foram
para o arquivo pesdb com colunas `pesdb_ovr`; a escala é a
mesma do efootballdb base, mesma fórmula de conversão).
Verificação pré-merge: 126 ok, 0 duplicadas, 26 sem match
exato pendente — adjudicadas uma a uma: 10 já estavam
calibradas por FC26/27 nos runs 1–3 (redundantes, precedência
FC mantida); 2 casam por regra do matcher sem alias (Lucho
Vásquez → FD "Lucho"; Jhon Harold Balanta → FD "Harold
Balanta", último-token); 11 precisaram de alias novo,
verificado no Wikidata/Wikipédia (abaixo); 2 não têm versão
FD em 2026/27 (Albert Orriols, Sabadell CMF 68; José Antonio
Caro Díaz, Las Palmas GK 70 — FD tem só "Churripi" GK, cuja
identidade não foi verificada, sem alias); 1 segue pendente
(Ton Ripoll — ver abaixo). Aliases novos do run 4: carlos
renteria → carlos enrique renteria (Q5655498), jonathan
agudelo → jhonathan agudelo (Q19390374), stiven rodriguez →
andres steven rodriguez (Wikipédia), jhon fredy salazar →
john fredy salazar (Q19832963), fabry castro → edwin
fabricio castro barros (Wikipédia), luis quinones → luis
enrique quinones (Q24062428), marc vidal → marc vicente vidal
(Q113169811 — o Sabadell usa este QID; Q60612 é outro Marc
Vidal francês), ton ripoll → ton ripoll i molera (Q123905473),
ramon vila → ramon vila rovira (Q129578549), victor gidado →
victor ntino emo gidado (Q137799254), jesus santiago → yellu
santiago (Wikipédia/Whoscored: Jesús Santiago Pérez, "Yellu";
nota: DOB diverge entre fontes — Wikidata Q111717577 diz
2004-02-26, Wikipédia 2004-05-25 — o match é por
nome+clube+posição, único; sem correção de DOB aplicada).
Resultados do run 4: eFootball 452 → 592 (+140), pesdb 393 →
409 (+16), FC26 7.453 → 7.454 (+1, Jesús Santiago 68 via
alias — o tier FC vence o eFootball convertido 70 por
precedência), PlayStyles +1 (15.601 → 15.602 links). Dos 13
nomes adjudicados do resto, 12 calibrados (10 com OVR
alterado; Jhon Fredy Salazar e Luis Quiñones casaram com OVR
inalterado, 73 — entram nas linhas, não no estrito).

**Casos de conflito de nacionalidade (v2, documentar, sem
alterar a base FD):** Erik Dueñas (FD USA / FC MEX), Imanol
Machuca (FD ARG / FC26 MYS — o próprio FC26 está errado),
João Costa (FD BRA / FC PRT), Ibrahima Diaby (FD GIN / FC
FRA), Diego García (FD USA / FC URY), MJ Kamson-Kamara (FD
SLE / FC ENG), Simo Bouzaidi (FD MAR / FC ESP). Mads Valentin
fica com o FC26 Augsburg 72 (mais antigo) sobre o FC27 mesmo
clube Hertha 70, pela precedência FC26-primeiro existente;
diferença 2, dentro do MAE.

**Não resolvidos / sem fonte acessível.** Gustavinho
(Bragantino AMF 69, sem match de nome no FD) e Vinicius
Pereira (Bragantino LWF 70; FD tem Vinicinho, identidade não
verificada) — sem match. Ton Ripoll (Sabadell RMF 68) segue
pendente: o FD o lista como FW e RMF→MF é incompatível com
FW no esquema de posições — sem forçar o match. Albert
Orriols e José Antonio Caro Díaz não têm versão FD 2026/27.

**Run 5 — resto, 6 linhas finais (+5 linhas, 12.902 → 12.907).**
O arquivo resto cresceu de 173 para 179 linhas depois do run 4
(coleta complementar do subagente resto); as 6 novas foram
fundidas com a mesma chave dedup: `raw/efootball_base.csv` 964
→ 967, `raw/pesdb_base.csv` 505 → 508. Resultados: Muath
Faqeehi (Al-Ittihad, LB 66 pesdb → FD 66), Jamie Vardy
(Burnley, CF 73 pesdb → FD 75), Fernando Nava (Nacional, LWF
61 eFootball → FD 59 — extrapolação abaixo da faixa do ajuste
71–85, documentada na rodada 14), Suleiman El Haddadi
(Leganés, CF 62 eFootball → FD 61) e Tincho Conde (Castellón,
LB 66 pesdb; alias novo `tincho conde` → `tincho`, Martín
Conde Gómez, DOB 2003-03-25 exata do FD — o alias destravou
também match FC27 62, que venceu por precedência; OVR final
62). Javi Montero (Leganés, CB 70) já era FC26-calibrated —
linha redundante, sem efeito. `norm_club` já iguala "Al Ittihad
Club" e "Al-Ittihad Club (Jeddah)" (`al ittihad`), sem canon
novo. Decisões pendentes do coletor resto, NÃO aplicadas:
Mamadou Diallo (Gent, FD MF vs eFootball CB 65) e Ozan Sevim
(Beşiktaş, FD MF vs eFootball LWF 58) — OVR existe, mas a
posição diverge; aguardam decisão sobre corrigir a posição no
FD. Oluwaseun Adewumi (Burnley, emprestado ao Hertha) e Josué
(Nacional, sem sobrenome no FD) não têm card base eFootball.

**Por que restam 882.** Por OVR: 62:16, 64:125, 66:101,
73:544, 75:96. Maiores clubes: Vitória 18, Santos 18,
Torreense 16, Mirassol 15, Atlético-MG 13, Grêmio 13,
Deportivo Pasto 12, Chongqing 11, Sabadell 10, Machida 9,
Bayern 9, V-Varen 9. Os 96 de OVR 75 são em maioria jovens/
reservas de clubes grandes sem carta rastreada nas bases
públicas (a lista `pending_ovr_75plus` tem 257 versões com
OVR 75 e método FD-v0.2, incluindo 161 já confirmadas por
calibração com OVR inalterado). Os 546 de OVR 73 são o valor
padrão provisório FD para jogadores sem evidência em nenhuma
base acessível (FC26, FC27 Rare/completo, FC25 SoFIFA, PES
2021, eFootball base, pesdb base). Não há outra base pública
de OVR 2026/27 acessível sem login que cubra esses elencos;
novas fontes exigiriam login, compra ou dados não públicos.

**Testes e auditoria da rodada:** `python -m unittest` —
**116 testes, todos OK** (62 s, exit 0). Dois ajustes de
constante nesta rodada: `test_offline_catalog.py`
15.555 → 15.603 (runs 1–3) → 15.604 (run 4, +1 estilo);
`test_wikidata_resolutions.py` (nacionalidade pendente 36 →
2; histórico 964 → 958); Pillow instalado no venv
(`test_crest_assets`). `python audit_catalog.py --season
2026/27` — integridade ok nos 4 bancos, 0 erros de FK, 0
órfãos, 0 versões sem 8 atributos; `release_ready` continua
false; `audit_catalog_report.json` regenerado (a nota passou
a contar 7.454 FC26, 594 eFootball, 412 pesdb, 454 FC25,
3.953 FC27 e 40 PES2021).

## Corte das 221 versões sem evidência (09/12/2026)

Aprovado pelo usuário em 2026-12-09, depois de revisar a lista
`falta-calibrar-882.md` time a time (sim/não) e decidir: remover SÓ
as versões sem evidência, não o time inteiro. Os 40 times têm 973
versões em 2026/27; as 752 já calibradas FICAM.

**Removidas: 221 versões 2026/27 sem linha em `version_calibration`**
(0 com calibração — verificado; nenhuma versão calibrada foi tocada),
conferidas nome a nome contra `falta-calibrar-882.md`, sem divergência:
Torreense 16, Deportivo Pasto 12, Chongqing 11, Sabadell 10, Machida 9,
V-Varen 9, Chapecoense 8, CFR Cluj 8, Auckland 7, Kashiwa 7, RAAL 7,
Wuhan 7, Oțelul 6, Boyacá Chicó 6, Puebla 6, Llaneros 6, Qingdao West
Coast 6, Voluntari 5, Shandong 5, Atlético San Luis 4, Avispa 4,
Beijing 4, Südtirol 4, Liaoning 4, Qingdao Hainiu 4, Zulte 4, Abha 3,
Al-Fayha 3, Al-Hazem 3, Chengdu 3, Dalian 3, Djurgårdens 3, Rapid
București 3, Gimcheon 3, Gwangju 3, Sepsi 3, Shanghai Shenhua 3,
Shenzhen 3, Yunnan 3, Zhejiang 3. Por OVR: 73:100, 64:91, 62:16, 66:14
— nenhuma de OVR 75 foi cortada.

**Dependentes removidos:** 1.768 atributos (8 por versão), 221 linhas
de squad, 221 da facecard queue, 32 linhas de performance evidence e
1 PlayStyle aprovado. `club_seasons` intactos (582); `club_ratings`
dos 40 clubes recalculados a partir do que ficou (regra de
`ratings.py`: só insere com 11 versões — 35 recalculados; Torreense,
Pasto e Chongqing ficaram com menos de 11 e perderam o rating, como
num rebuild). 219 jogadores só existiam nessas versões; 1 pessoa
mantém outra versão em 2026/27. Clubes, pessoas e outras temporadas
intactos; `fd.sqlite` não tocado. Backup pré-corte em
`hidden_files/fd-backup-cut-221/` (443 MB).

**Antes → depois (2026/27):** versões 13.789 → **13.568**; jogadores
distintos 13.598 → 13.379; calibrado por linhas 12.907 (93,6%) →
**12.907 (95,1%)**; estrito 12.192 (88,4%) → **12.192 (89,9%)**; sem
evidência 882 → **661**; PlayStyles aprovados 15.602 → 15.601
(`test_offline_catalog.py`: 15.604 → 15.603, contando os 8 curados
menos 6 sobrepostos). Nacionalidade faltando continua 2; histórico
não ligado 964 na auditoria (958 na lista curada da rodada 16 — os 6
QIDs rejeitados saíram só da lista).

**Reprodutibilidade:** `excluded_versions.json` guarda as 221 triplas
(pessoa, clube, temporada); `enrich.py` pula essas linhas de squad e
`ratings.py` pula essas versões num rebuild. Script:
`cut_versions_221.py` (+ `--dry-run`); relatório:
`cut_versions_221_report.json`; relatórios atualizados por
`update_reports_after_cut221.py` e `audit_regen.py`.

**O que falta agora:** 661 versões sem evidência (maiores: Santos 18,
Vitória 18, Mirassol 15, Grêmio 13, Atlético-MG 13, Bayern 9,
Coritiba 8, Vissel 7, São Paulo 7, Corinthians 7). O usuário vai
continuar a revisão 1 por 1 depois.

## Rodada 17 — Pes Retro Stats + Top-5 ligas (2026-12-09)

**Objetivo:** resolver parte dos 661 sem evidência com fontes novas,
nunca usadas antes. Backup pré-rodada em
`hidden_files/fd-backup-pesretro/` (443 MB, 4 SQLite + relatórios).

**Pes Retro Stats — Brasileirão** (`pesretrostats.com`, liga
`37d90aed-brasileirao`, 20 clubes, 485 jogadores): site sem API/CSV;
16 páginas de time abertas e transcritas em
`raw/pesretro_base.csv` (400 linhas; Bahia e Fluminense tinham 0
pendentes; Chapecoense e Remo já cortados). Ratings estilo PES 2021,
carta base apenas, nunca POTM/especial. **Validação:** 295 pares Pes
Retro × FD já calibrado — média +2,69, mediana +2, MAE direto 3,21;
OLS **FD = round(11,70 + 0,813 × PesRetro)**, MAE 2,41 (shift −3 daria
2,45), clamp [48,94]. **Resultado: 51 matches, 35 com OVR mudado,
16 só com linha de calibração** (OVR convertido = 73). Por clube:
Atlético-MG 11, Vitória 7, São Paulo 6, Grêmio 6, Mirassol 5, Santos
4, Coritiba 3, Corinthians 2, Cruzeiro 2, Vasco 1, Botafogo 1,
Palmeiras 1, Flamengo 1, Internacional 1. Destaques: Gabriel Barbosa
73→77, Coutinho 73→78, Fred 73→79, Alexander Barboza 73→78, De La
Cruz 73→76, Artur 73→76, Alexsander 73→76, Victor Hugo 73→76. Gabigol
e Coutinho estavam ausentes de FC26/27 porque o Brasileirão não é
licenciado lá — cobertura genuinamente nova. **Caveat:** os ratings
parecem PES 2021 carregados — veteranos com OVR alto para a forma
atual (Maicon 75, Moledo 77, Tiago Cóser 75, Jacy 81 vs FD calibrado
61/59/57/61; outliers +14 a +20 na validação). A OLS puxa para baixo,
mas quem usar esses valores depois deve saber que são 2021, não
2026/27. Bragantino pendente (Gustavinho, Vinicius Pereira) não está
no elenco Pes Retro: 0 match lá.

**Top-5 ligas GitHub** (`m-mahadi/top5-football-dataset`,
`raw/top5_player_seasons.csv`, 5.693 player-seasons, 3.591 jogadores,
2024/25 + 2025/26, Premier/La Liga/Serie A/Bundesliga/Ligue 1,
FBref/Understat/SofaScore/SoFIFA FC26): só linhas 2025/26 (2.839),
coluna `fifa_overall_rating` usada **direta, sem conversão**.
**Validação:** 1.210 pares top5 × FD já calibrado — média −0,22, MAE
0,87 (mesma escala SoFIFA FC26). **Resultado: 6 matches, 6 com OVR
mudado** — todos jovens/reservas que a simulação tinha posto em 75:
Asier Hierro (Athletic) 75→60, Cassiano Kiala (Bayern) 75→58,
Abdoulaye Camara (Udinese) 75→54, Erblin Osmani (Bayern) 75→57,
Matteo Lavelli (Inter) 75→66, Amine Sbaï (Angers) 75→72. Rendimento
baixo porque a base só tem jogadores com dados FBref/Understat nas 5
grandes ligas; SoFIFA é snapshot e não varia por temporada (outlier:
Fermín López top5=73 vs FD 85 — já calibrado, não tocado).

**Bugs do matcher encontrados e corrigidos nesta rodada:** (1) 715
versões têm method `FD-v0.2` **mas já têm linha** em
`version_calibration` (ovr_changed=0 — fonte anterior confirmou o OVR
simulado). O apply só toca versões **sem linha nenhuma**; sem esse
filtro o primeiro dry-run teria sobrescrito 67 calibrações anteriores.
(2) `history.people` traz "Gabriel" (1 token) para o Gabigol, enquanto
`fd.people` traz "Gabriel Barbosa" — matcher agora usa
COALESCE(base, history), com fallback para history quando o nome da
base normaliza vazio (7 versões com nomes árabe/cirílico/coreano).
(3) Clube curto "Atlético Mineiro" vira `atletico mg` e não casa com o
título FD "Clube Atlético Mineiro" — o CSV Pes Retro usa o nome FD do
clube. (4) Tier novo **name-subsequence** (tokens da fonte são
subsequência ordenada do nome FD, ≥2 tokens, único nos dois lados):
Nathan Mendes, Ruan Tressoldi, Victor Hugo, Vitor Hugo, Victor Luís,
Iago Borduchi, Alexander Barboza — 7 dos 51 matches.

**Antes → depois (2026/27):** calibrado por linhas 12.907 (95,1%) →
**12.964 (95,5%)**; estrito 12.192 (89,9%) → **12.233 (90,2%)**; sem
evidência 661 → **604** (329 clubes; por OVR: 73:393, 75:90, 66:87,
64:34; OVR 73 total no banco agora 1.014). Maiores restantes: Santos
14, Vitória 11, Mirassol 10, Bayern 7, Grêmio 7, Vissel Kobe 7,
Sanfrecce 6, Atlanta 5, Corinthians 5, Coritiba 5, Granada 5,
Seattle 5. Nacionalidade faltando 2; histórico não ligado 964.
PlayStyles 15.601 (inalterado — nenhuma fonte nova traz PlayStyle).
Testes **116/116 OK** (o `test_crest_assets` precisou de Pillow no
venv novo `/tmp/fd-venv`; sem ele falhava só o import, não o dado).
Auditoria: integridade ok nas 4 bases, 0 erros de FK, 0 órfãos,
`release_ready` false. Nota da auditoria agora conta PesRetro (51) e
Top5 (6). Scripts: `calibrate_r17_pesretro.py`,
`calibrate_r17b_top5.py`, `update_reports_after_r17.py`; relatórios
`pesretro_r17_report.json`, `top5_r17b_report.json`; fontes em
`fc_sources.json` (`pesretro`, `top5`).

**O que falta agora:** 604 versões sem evidência em nenhuma fonte
pública acessível usada até aqui. Restam basicamente: Brasileirão
(Santos/Vitória/Mirassol/Grêmio/Corinthians/Coritiba — jogadores sem
carta base em Pes Retro/eFootball/pesdb), J-League (Vissel/Sanfrecce/
Kawasaki/Yokohama), MLS (Atlanta/Seattle), jovens/reservas dos grandes
europeus (Bayern 7) e OVR 75 (90) sem match em FC26/27. Próximos
passos possíveis (não feitos): FC25 completo no Kaggle (precisa login
do usuário — fora do escopo desta rodada), ou continuar a revisão 1
por 1 com o Augusto (próximo clube da lista: Nürnberg, 2 jogadores).

## Rodada 18 — Sofifa/FUTBIN/FUT.GG, jogador por jogador (2026-12-09)

**Objetivo:** os 604 sem linha em `version_calibration`. Duas frentes:
(1) verificação web 1 por 1 no Sofifa (FC27 e/ou FC26) e, se não
achasse, FUTBIN/FUT.GG — 79 linhas em `raw/sofifa_r18.csv`; (2)
re-match relaxado (sem clube) contra FC26 / FC27-full / FC25 — 60
linhas, cada tier 2 verificada na web ou no arquivo-fonte antes de
aplicar. Web vence no overlap (7 versões).

**Antes → depois (2026/27):** calibrado por linhas 12.964 (95,5%) →
**13.095 (96,5%)**; estrito 12.232 → **12.361 (91,1%)**; sem evidência
604 → **473** (279 clubes; por OVR: 73:345, 66:66, 75:31, 64:31).
Correção: o texto da rodada 17 dizia estrito 12.233, mas a contagem no
backup pré-rodada 18 é 12.232. **Resolvidos: 131 linhas, 129 com OVR
mudado, 2 sem mudança** (SV Ried FW 73→73 e Girona FW 66→66 — a fonte
confirmou o OVR simulado). Por edição: FC27 89 (78 web + 11 relaxed),
FC26 17 (1 web + 16 relaxed), FC25 25 (relaxed, incl. 2 Adewumi).
Maiores blocos resolvidos: Vitória 10 (de 11), Granada 5/5, Parma 4,
Corinthians 4/5, Bayern 3, Lecce 3, Roma 3.

**Regras de evidência:** só páginas OFICIAIS Sofifa (título sem
"Customized" — cópias editadas por usuários foram rejeitadas: Dowman,
Vušković 73, Croci, Lulli 72, Nicoll-Jazuli 70, Richard 69 no Coritiba,
Tiago Augusto 61, Jorge Domínguez 68). 2ª fonte quando valores divergem
(CMTracker/FIFACM/fafifa espelham o DB oficial FC27). Regra do valor
mais recente quando snapshots divergem ao longo da temporada (Lulli
65→67→69; Gernigon 59→61; Lontani 65→66; Mesloub 69→71; Bouare
66→67→68; Erevbenagie 63→64; Do Marcolino 62→64; Mamadou Koné 64→66;
Zé Roberto 61→66). Escala FC27 = FC26, uso direto, clamp [48,94];
FC25 +1. DLS 27, FM27, SoccerWiki, Field Insider, eFootball Lab e
modelos próprios (BSD, Golazo) não são FC — nunca usados como OVR.

**Rejeitados no relaxed (não aplicados, seguem pendentes):** Alejandro
Cárdenas → Álex Lozano (FC26 id 277894, R. Sporting/Getafe B, nunca
jogou no Club América — pessoa diferente ou erro de clube no FD);
Oumar Konaté → Cheick Oumar Konaté (FC25 id 274463, RB, Mali, n.
~2004, Laval; o FD é o atacante do Monaco n. 2007-05-05, Costa do
Marfim — pessoa diferente); Antonio David Moreno Moreno → homônimo
romeno no Cesena (FC27full id 72848, LB, n. 2004) — o espanhol entrou
por linha WEB (FC27 60, Albacete). Exceção legítima: Oluwaseun Adewumi
tem 2 versões FD (Burnley FW e Hertha MF) com o mesmo FC25 id 74864
(57→58) — mesma pessoa, as 2 foram calibradas.

**Caveats documentados:** DOB divergente (nome+clube+posição únicos,
aceitos): Cabello (FD 2007-08-06 vs Sofifa 2004-04-25), Obrić (FD
2005-05-25 vs Sofifa 2006-04-11), Vladimirov (1 dia), Swiderski (FD
2005-01-01 vs Sofascore 2005-10-05), Della Rovere (FD 2006-01-01 vs
Sofifa 2007-06-04; Sofifa diz lituano, outras fontes italiano), Tim
Binder (1 dia); idade com 1 ano de offset por data do snapshot
(Fabrício, Dieguinho); Floyd Samba com nacionalidade divergente entre
snapshots Sofifa (British vs German). Zé Roberto 61→66 citado da lista
de jogadores Sofifa FC27 (sem URL de página individual). Mirassol não
licenciado no FC27 (só kit/escudo, nomes genéricos no modo carreira —
post do próprio clube 18/09/2026). Richard 68 do CMTracker DB
06/10/2026, que ainda o lista no Alanyaspor (transferência 04/09/2026
não refletida). Tiago (Grêmio) = Tiaguinho, 60; a página oficial do
Grêmio no Sofifa devolve elencos falsos/criados por usuários — não
usar. Chinaza Okonyia (Granada) = "Marvel Chinaza" no Sofifa/FIFACM
(variante de nome). CMTracker J-League desatualizado (dados de 2022/23:
Iniesta, Bojan no Vissel; Aoyama, Notsuda no Sanfrecce) — nunca usar
para Vissel/Sanfrecce; o Mitsuta 63 de lá está errado (saiu do
Sanfrecce em 2026). Neto (Juventus) 72 via Sofifa oficial (voltou em
28/09/2026 como reposição ao Grabara). Jorge Domínguez (Atlético
Madrid) só tem Customized 68 — sem carta oficial, segue pendente.

**Achado pré-existente (não introduzido aqui, não corrigido):** 1
versão com overall divergente do fd_overall da calibração —
`abadf89aad68cc230410ae22` (pesdb, DF, overall 62 vs fd_overall 66,
old 66); já estava assim no backup pré-rodada 18.

**O que falta agora:** 473 versões sem evidência. Maiores restantes:
Santos 12 (todos OVR 73: Nicola Profeta, Rafael Freitas, Marcelo
Torrez, Rafael Gonzaga, João Pedro, Kaio Ganga, Rodrigo Falcão, Samuel
Pierri, Davizinho, João Alencar, Francisco Soares, João Basso),
Mirassol 9 (todos 73: Thomazella, Wallisson, Japa, Gabriel Knesowitsch,
Gustavo Cazonatti, Georgemy, Fernandinho, Elias, Gustavo Silva), Vissel
Kobe 7, Grêmio 6, Sanfrecce 6, Seattle 5, Bayern 4 (todos OVR 75),
Atlanta 4, Aston Villa 4, QPR 4, Al Shabab 4, Coritiba 4, Athletico
Paranaense 4, Newcastle Jets 4, Cruz Azul 4, Yokohama 4, Kawasaki 4.
Vitória só tem Wendell Santos (MF, 73); Corinthians só João Vitor
Barros Silva (DF, 73); Granada zerado. Nacionalidade faltando 2;
histórico não ligado 964. PlayStyles 15.601 (inalterado — nenhuma fonte
nova traz PlayStyle). Testes **116/116 OK**. Auditoria: integridade ok
nas 4 bases, 0 erros de FK, 0 órfãos, `release_ready` false. Scripts:
`calibrate_r18_sofifa.py`, `update_reports_after_r18.py`; relatórios
`sofifa_r18_report.json`; fontes em `fc_sources.json` (`sofifa_r18`).

## Rodada 19 — eFootball / pesdb dos 473 restantes (2026-12-09)

**Resultado: 12 de 473 resolvidos, 461 restantes.** Todas as 12
versões eram OVR 73 simulado e mudaram. Calibradas 13.107 de 13.568
(96,6%).

| Jogador | Clube FD | Pos | Base | Refit → FD | Fonte |
|---|---|---|---|---|---|
| JD Gunn | New England Revolution | GK | 65 | 63 | eFootball (r16, nunca aplicado) |
| Gustavinho | Red Bull Bragantino | MF | 69 | 68 | eFootball (r16, nunca aplicado) |
| Vinicius Pereira | Red Bull Bragantino | FW | 70 | 69 | eFootball (r16, nunca aplicado) |
| Kashif Bangnagande | FC Tokyo | DF | 70 | 69 | pesdb (r16, nunca aplicado) |
| Yuta Arai | Tokyo Verdy | MF | 68 | 67 | pesdb (r16, nunca aplicado) |
| João Pedro | Santos FC | GK | 64 | 62 | eFootball, pág. Santos id=1254 fresca |
| Erik Lima | Vissel Kobe | FW | 71 | 71 | eFootball, pág. Vissel id=158 fresca |
| Sho Omori | Kashima Antlers | DF | 68 | 67 | eFootball, pág. Kashima id=146 fresca |
| Hinata Kida | JEF United Chiba | MF | 68 | 67 | pesdb Standard, pág. JEF |
| Yusei Toshida | Gamba Osaka | FW | 67 | 66 | pesdb Standard, pág. Gamba |
| Wallisson | Mirassol Futebol Clube | MF | 70 | 69 | eFootball, pág. Coritiba id=1931 (adjudicado) |
| Riquelme | Club Athletico Paranaense | MF | 64 | 62 | eFootball, pág. Athletico id=1930 (adjudicado) |

### Revalidação da fórmula eFootball — refit adotado só nesta rodada

A fórmula antiga (`FD = round(-21,78 + 1,329 × eFoot)`, fit n=56,
R²=0,815, MAE 1,50) foi revalidada em 56 pares identidade-verificados
(linhas eFootball/pesdb já coletadas casadas com versões já calibradas
por FC26/FC27, fonte independente; script `validate_r19.py`):
**MAE 3,14, viés +2,54** — a conversão antiga superestima o OVR FD
sistematicamente. OLS completo (n=56): `FD = -19,68 + 1,265 × eFoot`.
OLS aparado (|res|≤5, n=49): **`FD = -20,94 + 1,291 × eFoot`**
(MAE 2,37, viés +1,96). Outliers removidos: Ibrahima Diaby (+15,
quase certamente pessoa errada), Mateo Sanabria (+9), Takumu Kawamura
(+9), Park Chung-hyo (+8), Jon Mikel Magunagoitia Blasco (-7), Luiz
Gustavo (+6), Juan Pedro Jiménez Melero (+6).

Decisão: a rodada 19 usa o **refit aparado**
`FD = round(-20,94 + 1,291 × eFoot_base)`, clamp [48, 94], para
eFootball e pesdb (pesdb Standard = mesma escala do eFootball base).
As ~250 calibrações eFootball anteriores **ficam como estão** (nunca
sobrescrever): as 12 linhas da r19 ficam ~2 OVR abaixo do que a
fórmula antiga daria (ex.: Erik Lima 71 em vez de 73, João Pedro 62
em vez de 63). Se Augusto quiser consistência, uma rodada futura pode
re-derivar todas as linhas eFootball com o refit — não feito aqui.

### Adjudicações (2 manuais + 1 exclusão documentada)

- **Yuta Arai:** o pesdb tem 2 linhas (FC Tokyo RMF 65 / Tokyo Verdy
  LMF 68); a linha do FC Tokyo foi **excluída** do arquivo r19 após
  adjudicação por clube estrito, e o arquivo r19 resolve Tokyo Verdy
  LMF 68 automaticamente.
- **Wallisson:** o eFootball lista Wallisson no Coritiba (CMF 70),
  mas ele se transferiu Coritiba → Mirassol em 31/07/2026 (€510k,
  contrato até dez/2027, 11 jogos na Série A 2026 pelo Mirassol);
  o clube FD (Mirassol) está correto e a página do Coritiba está
  desatualizada para ele. Base 70 → FD 69.
- **Riquelme:** o nome FD de um token é Diogo Riquelme — DOB
  2005-04-23 exata, "known as Diogo Riquelme or just Riquelme",
  meio-campista do Athletico Paranaense (Wikipedia/FotMob); eFootball
  CMF 64 → FD 62.
- **João Pedro (Santos GK):** o `raw/efootball_base.csv` o lista como
  CF 64; a página fresca do Santos (09/12/2026) o lista como GK 64.
  A linha r19 corrige a posição; o OVR base não muda. A linha antiga
  (CF) continua no arquivo base — o matcher só casa GK com GK.

### Correções de notas antigas (verificadas nesta rodada)

- **Vissel Kobe id=158 vs 16542 — a nota antiga estava invertida:**
  id=**158 é a página atual** (tem Erik Lima CF 71, sem Nduka) e
  id=16542 é o snapshot mais antigo (tem Nduka Boniface CB 70, sem
  Erik Lima). `fc_sources.json` corrigido. Nduka hoje está no JEF
  United (pesdb Standard CB 70); o FD o lista como FW do Vissel —
  clube e posição divergentes, fica pendente.
- **Gustavinho / Vinicius Pereira:** a nota da r16 dizia que não
  tinham versão FD correspondente — errado: ambos têm versão FD no
  Red Bull Bragantino e foram calibrados aqui (68 e 69).
- **Coritiba:** a página fresca (id=1931, 09/12/2026) tem OVRs ~5–10
  acima do `raw/efootball_base.csv` (ex.: Maicon 62→72, Jacy 62→72,
  Rodrigo Rodrigues 61→70). As linhas novas **não** foram gravadas
  no arquivo r19 para não criar duplicatas (nome, clube, posição)
  que tornariam o matcher ambíguo em rodadas futuras; a divergência
  fica registrada aqui e em `fc_sources.json`. Nenhum pendente do
  Coritiba casa com essas linhas (Renato Marques está no Mirassol
  no eFootball; Rodrigo Gelado não está no elenco).
- **João Pedro (Santos):** ver adjudicação acima — posição CF→GK.

### Páginas frescas abertas e conferidas (sem novidade além do citado)

Santos 1254 (= raw, exceto João Pedro GK), Mirassol 5767 (= raw; os
9 pendentes não estão no eFootball), Grêmio 1250 (= raw), Sanfrecce
159 (= raw; os 6 pendentes FW não estão), Kawasaki 163 (= raw),
Yokohama 152 (elenco renovado; os 4 pendentes não estão), Coritiba
1931 (OVRs subiram, ver acima), Athletico-PR 1930 (novos: Fábio
Lucas CB 65, João Gomes RB 64, Vitinho RB 64, Gustavo Veiga LB 63,
Claudinho LB 65, Kauan Stabelini 63, Guilherme Back 64, Lucas Marezi
64, Kayke Santos 66, Kauê Sestrem 65), New England 4157 (JD Gunn GK
65 confirmado; Panayotou e Oyirwoth não estão), Toronto 4165
(Bossenberry não está), Atlanta 5736 ("Atlanta RB", time fictício;
Chica e Dunbar não estão), Inter Miami 5738 ("Miami BP", time
fictício; 3 pendentes são `?`), Vissel 158 e 16542 (comparadas, ver
acima), Kashima 146 (pág. atual; Matsumoto Haruto é CB 61 no
eFootball vs FW no FD — conflito de posição, fica pendente), Gamba
16541 (Fujiwara e Ogashiwa não estão), Aston Villa 107 ("Aston RB",
time fictício, crawl de 24 dias; Wilson, Boyd e Patterson não estão),
Seattle 4163 (falha de extração da página — não repetida; pesdb
ignora o filtro de clube para Seattle).

### pesdb — páginas de clube verificadas (só carta Standard)

FC Tokyo p1–p3 (Ishihara e Honma só têm Highlight 79/78, sem Standard;
Bangnagande só POTM 90 — a linha Standard 70 veio do `pesdb_base.csv`
da r16), Tokyo Verdy p1–p3 (Arai LMF 68 Standard confirmado; Mizoguchi
só POTM 91; Shibato não aparece em p1–p3), JEF p1–p2 (Kida Hinata DMF
68 Standard; Nduka Boniface CB 70 Standard no JEF; Iida e Suzuki não
aparecem), Cerezo p1–p2 (Komi só Highlight 78; Abe e Sakuragawa não
aparecem), Shimizu p1–p2 (Diego, Koizumi e Yumiba não aparecem),
Gamba p1–p2 (Toshida Yusei CF 67 Standard; Fujiwara e Ogashiwa não
aparecem em p1–p2), Feyenoord p1–p2 (Mármol só Highlight 79, sem
Standard), Cruz Azul / Neom SC / Seattle / Mirassol: o filtro
`club_team` do pesdb é **ignorado silenciosamente** para esses clubes
(42.539 resultados) — sem cobertura pesdb. Liga MX e Arábia Saudita
não têm ID efootballdb conhecido; Cruz Azul (Jiménez, Orquin) e Al
Shabab (Al Bulaihi, Al-Aboud, Al-Mahasneh) tiveram o elenco atual
confirmado via Wikipedia/FotMob, mas sem OVR eFootball/pesdb
disponível — ficam pendentes.

### Não-matches explicados (não forçar)

Haruto Matsumoto e Mihiro Sato (Kashima, pesdb RB/LB 61) vs FD FW —
posição incompatível. Erik Lima (FD FW Vissel) vs pesdb CF 70 no
Machida Zelvia — clube diferente (a pág. atual do Vissel o tem como
CF 71). Boniface Nduka (FD FW Vissel) vs pesdb CB 70 no JEF United
e efootballdb Vissel id=16542 CB 70 — posição incompatível + clube
diferente no dado atual. Gabriel (FD DF Mirassol, DOB 2003-10-18) é
Gabriel Knesowitsch, não o Gabriel DMF 73 do Bragantino no pesdb.
Renato Marques (FD FW Coritiba) vs eFootball CF 71 no Mirassol —
clube diferente. Haruka Motoyama (FD FW Vissel) vs Fagiano Okayama
CB 67 — clube e posição diferentes. Mika Mármol (Feyenoord) só tem
carta Highlight no pesdb — sem Standard, fica pendente.

### O que falta agora

**461 versões sem evidência** (OVR 73: 333, 66: 66, 64: 31, 75: 31;
146 sem nome `?`). Maiores restantes: Santos 11 (Profeta, Torrez,
Gonzaga, Soares, Basso + 6 `?`), Mirassol 8 (Thomazella, Japa,
Gabriel, Cazonatti, Georgemy, Fernandinho, Elias, Gustavo Silva),
Sanfrecce 6, Vissel 6 (Motoyama, Mitsuta, Adachi, Terasaka, Nduka +
1 `?`), Grêmio 6, Seattle 5, Cruz Azul 4, Aston Villa 4, Coritiba 4,
Kawasaki 4, Atlanta 4, Bayern 4 (todos OVR 75), Yokohama 4, QPR 4,
Al Shabab 4. Nacionalidade faltando 2; histórico não ligado 964
(contagem ao vivo da auditoria; `history_unlinked_pending.json`
lista 958 — 6 pessoas divergem entre os dois critérios).
PlayStyles 15.601 (inalterado — nenhuma fonte nova
traz PlayStyle). Testes **116/116 OK**. Auditoria: integridade ok
nas 4 bases, 0 erros de FK, 0 órfãos, `release_ready` false. Scripts:
`calibrate_r19_efootball.py`, `update_reports_after_r19.py`,
`validate_r19.py`; relatórios `efootball_r19_report.json`; fontes em
`fc_sources.json` (`round19` em `efootball` e `pesdb`); raws
`raw/efootball_r19.csv` (8 linhas), `raw/pesdb_r19.csv` (4 linhas).

## Rodada 20 — FC24 (FIFA 15–FC 24) dos 461 restantes (2026-12-09)

**Fonte — baixada SEM login e SEM credencial.** O dataset pedido
(180.021 linhas, 109 colunas, 10 edições) é o *EA Sports FC 24
Complete Player Dataset* do Kaggle. O Kaggle exige login e foi
pulado, como instruído. A mesma base está espelhada publicamente no
Hugging Face (`Belkin7/fifa24-player-values`, arquivo
`male_players.csv`, fonte declarada: Kaggle FC 24) e foi baixada de
`https://huggingface.co/datasets/Belkin7/fifa24-player-values/resolve/main/male_players.csv`
para `raw/fc24_male_players.csv` (96 MB, sha256
`fd788f7809a62e9715f0cfa4e45c92a97dd716bd6d64dc48a71a0e86369a0a7e`).
Verificado no arquivo: 180.021 linhas, 109 colunas, edições 15–24
(15: 16.182, 16: 16.706, 17: 17.596, 18: 17.954, 19: 18.086,
20: 18.483, 21: 18.892, 22: 19.239, 23: 18.533, 24: 18.350),
`fifa_update` 2.0 em todas. Kaggle não foi usado.

**Lista exata recalculada no banco antes de começar:** 13.568 versões
em 2026/27, 13.107 calibradas, **461 sem linha em
`version_calibration`** (OVR 73: 333, 66: 66, 64: 31, 75: 31).
Correção do relatório anterior: os 146 "sem nome `?`" **não** são
nomes `?` — são 146 pessoas **sem linha em `fd.sqlite people`**
(o nome é desconhecido ali), e **todos os 146 têm nome em
`fd_history.people`** (ex.: Santos FW Rafael Freitas, Aston Villa FW
Mason Cotcher, Beşiktaş MF İlhan Fakılı, Grêmio MF Zortea) e
nacionalidade no elenco 2026/27 (`fd_history.squads`). O matcher
desta rodada usou o nome do histórico e a nacionalidade do elenco
para esses 146.

**Validação de escala (FC24 v24 vs FC26, mesmo `player_id` SoFIFA,
n=10.560):** FC26−FC24 média +1,34, mediana +1, MAE 2,76. Por faixa
de OVR FC24: 48–59 +4,22, 60–64 +2,45, 65–69 +1,14, 70–74 +0,01,
75–79 −0,35, 80–89 −1,01. Mesma escala EA: **OVR usado direto,
clamp [48,94], sem shift** (precedente das rodadas 7/18, FC27 direto
com média +0,88). Sem correção por faixa: o desvio é deriva de
idade/tempo (jovens de OVR baixo sobem), não diferença de escala, e
um shift ajustado nos sobreviventes do FC26 superestimaria
justamente os não-sobreviventes que esta rodada casa.

**Regra de match (estrita):** nome + clube + posição ampla, com
nacionalidade e/ou DOB como desempate; usa-se a edição mais recente
em que o jogador está no clube FD; único por versão. Passe 1 = nome
normalizado exato; passe 2 = subsequência ordenada de nome (≥2
tokens, ou 1 token + DOB exata), mesmas regras de clube/posição/
nacionalidade/DOB. **Armadilha encontrada e corrigida na exploração:**
nomes em japonês/coreano/chinês normalizam para `''` e `''` é
subsequência de tudo — 7 falsos positivos e 3 "ambíguos" (Gangwon,
Yokohama, Vissel) foram descartados por isso; nomes CJK nunca
contam como match de nome.

**Resultado: 4 aplicados, 4 com OVR mudado (todos FD 73 → OVR FC24):**

- **Aleksandar Paločević (FC Seoul, FW): 73 → 71.** FC24 v24 OVR 71,
  DOB+ nacionalidade exatas. Trajetória v19–v24: 70, 69, 70, 70, 67,
  71 — estável, edição mais recente. Ausente do FC26/FC27.
- **Habib Al-Wotayan (Al Fateh SC, GK): 73 → 59.** FC24 v21 OVR 59
  no Al Fateh (nome por subsequência: "Habib Yasseen Kadhim
  Al-Wotayan"), DOB 1996-08-08 + nacionalidade exatas. Trajetória
  48, 56, 56, 56, 59, 61, 60, 60; edições posteriores no Al Hilal
  (60–61) corroboram o patamar.
- **Darwin López (Jaguares de Córdoba, FW): 73 → 65.** FC24 v20 OVR
  65 no Jaguares ("Darwin Guillermo López Tobías"), DOB+nacionalidade
  exatas. Trajetória v16–v20: 63, 63, 66, 65, 65 — plana em 5 edições.
- **Mauricio Duarte (Cúcuta Deportivo, DF): 73 → 68.** FC24 v20 OVR
  68 no Cúcuta ("Edison Mauricio Duarte Barajas"), DOB+nacionalidade
  exatas; v21 no Defensa y Justicia 69 corrobora.

**Retidos (match de identidade seguro, OVR NÃO aplicado — anacronismo
sem corroboração, snapshot jovem de uma só edição):**

- **Efe Arda Koyuncu (İstanbul Başakşehir, DF):** só v23, 16 anos,
  OVR 56; sem edição posterior, ausente do FC26/FC27.
- **Jack Panayotou (New England Revolution, MF):** só v24, 19 anos,
  OVR 53; ausente do FC26/FC27.
  Critério: OVR de jovem em edição única, 3 anos defasado, sem
  trajetória nem outra fonte — a validação mostra que a faixa 48–59
  sobe em média +4,22 até o FC26, então aplicar 56/53 provavelmente
  subestimaria muito. Ficam pendentes; uma fonte mais nova decide.
  Em contraste, os 4 aplicados têm trajetória plana em várias
  edições (veteranos 1992–1996) ou edição v24 estável.

**Por que só 4 de 461:** 416 nomes não existem no FC24 — maioria
nascidos 2004–2009 que estrearam depois do FC24 (set/2023), mais a
base jovem de Brasileirão/J-League. Cobertura por edição: a J-League
só existe em v17–v22 (ausente em v23–v24); o Brasileirão existe em
todas as edições (liga id 7, chamada "Serie A" no arquivo — a
italiana é a id 31; Santos FC tem 20 linhas até em v24), mas os
pendentes do Santos são jovens pós-2023 ausentes do elenco FC24; o
Grêmio existe em v16–v22 e some em v23–v24; o Mirassol não existe em
nenhuma edição. 40 nomes existem, mas em outro clube
(transferências — corretamente excluídos pela regra de clube); 2 são
conflito de posição (Sebastian Bonecki CDM vs FD DF; Du Changjie
ST/RWB vs FD MF). Nenhum ambíguo após a correção CJK.

### O que falta agora

**457 versões sem evidência** (OVR 73: 329, 66: 66, 64: 31, 75: 31;
146 sem linha em `fd.sqlite people`, todos com nome no histórico).
Maiores restantes: Santos 11, Mirassol 8, Sanfrecce 6, Vissel 6,
Grêmio 6, Seattle 5, Cruz Azul 4, Aston Villa 4, Coritiba 4,
Kawasaki 4, Atlanta 4, Bayern 4 (todos OVR 75), Yokohama 4, QPR 4,
Al Shabab 4, Newcastle Jets 4. Nacionalidade faltando 2; histórico
não ligado 964. PlayStyles 15.601 (inalterado — o FC24 não traz
PlayStyle; `player_traits` existe no arquivo mas não foi usado).
Testes **116/116 OK**. Auditoria: integridade ok nas 4 bases, 0 erros
de FK, 0 órfãos, `release_ready` false. Scripts:
`calibrate_r20_fc24.py`, `update_reports_after_r20.py`; relatório
`fc24_r20_report.json`; fonte em `fc_sources.json` (`fc24`); raw
`raw/fc24_male_players.csv` (180.021 linhas).

## Corte das 457 / opção 4 — banco 100% com evidência (2026-12-09)

**Decisão do Augusto: cortar SÓ as 457 versões restantes sem
evidência, para o banco ficar 100% com evidência.** Nenhuma fonte
nova foi buscada: as rodadas 18 (Sofifa, 131), 19 (eFootball/pesdb,
12) e 20 (FC24, 4) já tinham esgotado as bases acessíveis sem login
para esses jogadores — maioria nascidos 2004–2009, estreantes
pós-2023, ou de clubes sem cobertura (Mirassol não existe no FC24,
Remo fictício no eFootball, etc.).

**Lista exata recalculada no banco antes de começar:** 13.568 versões
em 2026/27, 13.111 com linha em `version_calibration`, **457 sem**
(OVR 73: 329, 66: 66, 64: 31, 75: 31) — conferido contra os relatórios
das rodadas 18–20 (461 após a r19, menos 4 aplicados na r20). Maiores
blocos: Santos 11, Mirassol 8, Sanfrecce 6, Vissel 6, Grêmio 6,
Seattle 5, e 4 cada: Yokohama, QPR, Newcastle Jets, Kawasaki, Bayern
(todos OVR 75), Cruz Azul, Coritiba, Atlanta, Aston Villa, Al Shabab.
277 clubes tocados; nenhum time inteiro removido.

**O que saiu (só 2026/27):** 457 versões, 3.656 atributos (8 por
versão), 457 linhas de `facecard_queue`, 457 linhas de squad,
71 linhas de `evidence`, 6 linhas aprovadas de PlayStyle (Adam Mayor,
Hibernian — 4 estilos: calm, mark, anticipate, vision; Gonzalo Ríos,
Independiente Rivadavia — curve; Jonathan Herrera, Sarmiento —
clinical). **Zero versões calibradas removidas** (por construção,
nenhuma tinha linha em `version_calibration`); `club_ratings`
recalculado para 271 dos 277 clubes a partir do que ficou (top 11,
só insere com 11) — FC Annecy e Dijon FCO ficaram com menos de 11
versões e perderam a linha de `club_ratings` (mesma regra do
`ratings.py`; os outros 4 clubes com menos de 11 já não tinham linha
antes). Nenhum clube ficou com zero versões (mínimo 2 mantidas:
Deportivo Pereira). Clubes, pessoas, `club_seasons` (582), outras
temporadas (249.116 versões, 250.270 squads) e a base Reep
(`fd.sqlite`) não foram tocados.

**Antes → depois (2026/27):** versões 13.568 → **13.111**; jogadores
distintos 13.379 → **12.930** (449 pessoas só existiam nas versões
cortadas; 7 tinham outra versão 2026/27 mantida); linhas de
calibração 13.111 (inalteradas); **calibrado por linhas 96,6% →
100,0%**; estrito por método (`method != FD-v0.2`) 91,2% → 94,4% —
733 versões continuam `FD-v0.2` no método, mas **têm** linha de
calibração (a fonte confirmou o OVR simulado, então o método não
mudou); **sem evidência 457 → 0**; PlayStyles aprovados 15.601 →
15.595; squads 13.597 → 13.140; `evidence` 4.126 → 4.055.
`pending_by_club` vazio; `pending_ovr_75plus` 257 → 226 (os 31 de
OVR 75 cortados saíram da lista — os 226 restantes são jogadores
com OVR 75 **calibrado**, não pendentes sem evidência).

**Rebuild não traz de volta:** `excluded_versions.json` foi
**estendido, não recriado** — 221 triplas do corte anterior + 457
novas = 678. `enrich.py` pula essas linhas de squad e `ratings.py`
pula essas versões (guarda duplo, como no corte das 221); os
docstrings foram atualizados para 678. Backup antes do corte em
`../fd-backup-cut-457/` (4 SQLite + relatórios).

**Testes ajustados pelo corte (mesmo precedente do Bastián Ubal):**
`test_offline_catalog.py` — total de PlayStyles aprovados no catálogo
offline 15.603 → **15.597** (15.595 links + 8 curados − 6 sobrepostos);
`test_wikidata_resolutions.py` — Henry Fieldson (Q123308334, St
Mirren, resolvido na rodada 9 via P19) saiu da lista de
nacionalidades verificadas: sua única linha 2026/27 foi cortada, então
não há mais linha de elenco para verificar — a resolução continua
válida. Chris Mochrie (SCO) e Jordan Obita (ENG) continuam
verificados. Testes **116/116 OK**. Auditoria
(`audit_catalog.py --season 2026/27`): integridade ok nas 4 bases,
0 erros de FK, 0 órfãos, nacionalidade faltando 2, histórico não
ligado 964, `release_ready` false. Scripts: `cut_versions_457.py`,
`update_reports_after_cut457.py`; relatório
`cut_versions_457_report.json`; `calibration_report.json` e
`audit_catalog_report.json` atualizados. Sem merge, sem PR, main não
tocado.

## Formações de treinadores — famosos com a formação deles (10/12/2026)

Decisão do Augusto (10/12/2026): treinadores famosos com a formação real
deles; o resto fica com formação aleatória no jogo. Isso mantém a decisão
de 07/12/2026 (formação aleatória no início do Modo Manager, 4-4-2 só
exemplo) para todos os demais treinadores — nenhum deles recebeu formação
fixa no banco.

**Motor (antes da ampliação de 10/12/2026):** só aceitava 3 formações
(`match.py` FORMATIONS): 4-4-2, 4-3-3 e 3-5-2. A formação gravada no
banco era a do motor, a mais próxima da real por contagem DF/MF/FW:
4-2-3-1/4-1-4-1/5-3-2 → 4-4-2; 4-3-3 → 4-3-3; 3-4-3/3-4-2-1/3-5-2 →
3-5-2. A formação real de cada treinador ficava em
`coach_formations_evidence.json`, com fonte (URL) por treinador. Ver
seção "Ampliação do motor para 19 formações" abaixo: o motor passou a
aceitar a formação real e os 191 foram corrigidos no banco.

**Aplicado:** 191 treinadores com formação definida e fonte, em
`fd.sqlite` coaches e em `fd_ratings.sqlite` coach_profiles (status
`reviewed`): 4-4-2 = 108, 4-3-3 = 40, 3-5-2 = 43; filosofia preenchida
em 155 (só quando a fonte afirma claramente). `coach_profiles` passou
de 4.387 para 4.391 (4 perfis novos inseridos para treinadores definidos
que não tinham perfil); 4.200 continuam `pending_review`. Antes: 0
formações em todo o banco (43.646 treinadores, 4.387 perfis).

**Fontes por lote (arquivos em `raw/`):** lote 1 Inglaterra/França
(`formacoes_lote1_inglaterra_franca.json`, 59 pesquisados, 40 confirmados);
lote 2 Espanha/Itália/Alemanha (`formacoes_lote2_espanha_italia_alemanha.json`,
66); lote 3 Brasil/Portugal/Holanda/México/MLS
(`formacoes_lote3_brasil_portugal_holanda_mexico_mls.json`, 70); lote 4
históricos/outras ligas (`formacoes_lote4_historicos.json`, 40).
Script: `apply_coach_formations.py` (dry-run por padrão, `--apply` aplica;
valida person_id na tabela coaches antes de gravar).

**Excluídos, sem chutar:** provisórios do lote 1 (Éric Roy, Franck Haise,
Pierre Sage, Sergej Jakirović, Carlos Vicens, Vitor Matos, Hugo Oliveira);
pendentes sem fonte (Keith Andrews, Alexandre Dujeux, Stéphane Gilli,
Julien Lachuer, Valérien Ismaël, Patrick Videira, Stéphane Dumont,
Sébastien Tambouret, Dino Toppmöller, Cláudio Tencati); sem person_id
seguro no banco (Javier Aguirre, António Oliveira — nenhum Q-id
corresponde ao treinador n. 1982); IDs validados como pessoa errada
(Niko Kovac: os IDs do banco são de 2005, o treinador n. 1971 não existe
no banco; Míchel Q558689: n. 1963, outro Míchel — o do Girona é Míchel
Sánchez n. 1975). Validados e incluídos apesar de os lotes dizerem "sem
person_id": Tite Q40652 (n. 1961) e Quique Sánchez Flores Q352313
(n. 1965). Frank Lampard Q41533 confirmado (n. 1978; Q461633 é o pai,
n. 1948). Conflitos entre lotes resolvidos e documentados no script e no
arquivo de evidência (ten Hag 4-2-3-1, Xabi Alonso 3-4-2-1, Marco Rose
4-4-2, Jorge Jesus 4-2-3-1, Rúben Amorim 3-4-2-1, Matthias Jaissle
4-2-3-1).

**Exemplos (após a ampliação do motor, 10/12/2026, formação real no
banco):** Guardiola 4-3-3, Ancelotti 4-3-3, Simeone 4-4-2, Abel Ferreira
4-2-3-1, Filipe Luís 4-2-3-1, Tite 4-2-3-1, Xabi Alonso 3-4-2-1, Simone
Inzaghi 3-5-2, Gasperini 3-4-2-1, Klopp 4-3-3, Mourinho 4-2-3-1.

**Regra para o resto:** formação sorteada aleatoriamente na hora do jogo
(pelo motor, entre TODAS as formações — antes só 4-4-2, 4-3-3 e 3-5-2;
ver ampliação abaixo). Nada foi gravado para eles;
`coaches.formation` e `coach_profiles.formation` continuam NULL e o
status `pending_review`. Backup antes em `../fd-backup-formacoes/`
(4 SQLite + relatórios). Testes: `test_ratings.py` atualizado (0 → 191
formações, mesmo precedente das constantes de PlayStyles); **116/116
OK**. Auditoria: `coach_profiles_with_formation` 0 → 191, integridade
ok, 0 erros de FK, `release_ready` false. Sem merge, sem PR, main não
tocada. OVR, jogadores, ligas cortadas, facecards, nacionalidade e
histórico não foram mexidos.

## Ampliação do motor para 19 formações (10/12/2026)

Decisão do Augusto (10/12/2026): ampliar o motor, que só aceitava
4-4-2, 4-3-3 e 3-5-2. `match.py` FORMATIONS agora tem 19 formações,
todas com 11 slots, GK primeiro, DF+MF+FW=10: 4-4-2, 4-3-3, 3-5-2,
4-2-3-1, 4-1-4-1, 4-2-2-2, 4-1-2-1-2, 3-4-3, 3-4-2-1, 3-4-1-2,
3-3-3-1, 5-3-2, 5-4-1, 5-2-3, 4-5-1, 4-4-1-1, 3-6-1, 4-3-2-1,
4-3-1-2. A 3-3-3-1 não estava na lista pedida, mas entrou porque é a
formação real documentada de Marcelo Bielsa (assinatura dele, com
fonte) — sem ela a correção dele não seria possível. Formações com
mesmo DF/MF/FW (ex: 4-2-3-1 e 4-1-4-1) são chaves distintas porque o
nome é o que o treinador usa; o motor só distingue a posição geral de
cada slot. Formação inválida (soma diferente de 10, sem GK) continua
dando erro como antes. `demo_team()` ganhou parâmetro opcional
`formation` (padrão 4-4-2, compatível com o uso antigo).

**Outros lugares ajustados:** `manager.py` duplicava o dicionário de
3 formações no `starter()` — agora usa `match.FORMATIONS` direto, para
não divergir de novo. Todo o resto (`squad.py`, `squad_view.py`,
`draft_sbc.py`, `real_catalog.py`, `spatial_replay.py`,
`offline_catalog.py`, `manager_match.py`, `live_match.py`) já usava
`FORMATIONS` do motor e passou a aceitar as 19 sem mudança.
`apply_coach_formations.py` teve o conjunto ENGINE ampliado para as 19
e agora grava a formação real (antes a aproximação); um re-run não
reverte os 191.

**Treinadores corrigidos para a formação real:** 124 dos 191
(script `expand_formations_motor.py`, dry-run por padrão, `--apply`
aplica; relatório `expand_formations_motor_report.json`). Por formação
real: 4-2-3-1 = 88, 3-4-2-1 = 18, 3-4-3 = 14, 3-4-1-2 = 1, 3-3-3-1 =
1, 5-3-2 = 1, 4-3-1-2 = 1. Os outros 67 já estavam exatos e não
mudaram. Distribuição final no banco (coaches e coach_profiles, iguais):
4-2-3-1 = 88, 4-3-3 = 40, 4-4-2 = 18, 3-4-2-1 = 18, 3-4-3 = 14,
3-5-2 = 9, 5-3-2 = 1, 4-3-1-2 = 1, 3-4-1-2 = 1, 3-3-3-1 = 1.
`coach_formations_evidence.json` atualizado (formacao_motor = real nos
191, com nota da correção) e os 4 arquivos brutos dos lotes também.
Nenhuma formação nova foi inventada; só a real já documentada com fonte.

**Sorteio para o resto:** continua aleatório na hora do jogo, mas agora
entre TODAS as 19 formações do motor (antes só as 3).

**Testes:** novo `test_formations.py` (5 testes: todas as 19 presentes,
11 slots/GK/DF+MF+FW=10 por formação, formação inválida rejeitada,
partida simulada roda com cada formação, e 4-2-3-1 vs 3-4-3);
`test_offline_catalog.py` atualizado — as 2 linhas de
`historical_tactics` com 4-2-3-1 passaram a `engine_supported=1`
(antes 0), total continua 4. **121/121 OK** (116 + 5 novos).
Auditoria: integridade ok nas 4 bases, 0 erros de FK, 0 órfãos,
`coach_profiles_with_formation` continua 191, `release_ready` false.
Backup antes em `../fd-backup-formacoes-motor/`. Sem merge, sem PR,
main não tocada. OVR, jogadores, ligas cortadas, facecards,
nacionalidade e histórico não foram mexidos.

## Verificação de performance 2026/27 (10/12/2026)

O que eram as 4.055 linhas: `fd_performance.sqlite`, tabela `evidence`
(`version_id, person_id, club_id, season, apps, goals, assists,
confidence`), fonte OpenFootballBase-Data `stat_club` parquet (CC
BY-SA 4.0, Wikipedia), só liga doméstica, QID exato. Todas as 109.347
linhas de todas as temporadas estavam com
`confidence='unverified_source'` — nunca tinha havido verificação
cruzada. Em 2026/27: 4.055 linhas, todas com `assists` NULL, `goals`
em 4.053, `apps` 0–21 (média 7,3, temporada em curso, corte
07/12/2026). Só 4.055 das 13.111 versões têm linha de performance;
9.056 versões não têm nenhuma — isso não mudou, é ausência de dados,
não erro.

Verificação em 3 grupos (FBref, páginas de elenco Standard Stats
2026-27, só liga, sem login): A — 5 grandes ligas (2.219 linhas);
B — Américas/Ibéria/Holanda (622); C — resto (1.214). Total 4.055,
sem duplicata. Resultado: **3.953 verificadas (97,5%), 102 sem
evidência (2,5%)**. Verificadas: 1.425 com apps/gols iguais ao FD +
36 com apps=0 confirmado (not_applicable) + 2.492 corrigidas (apps e/ou
gols divergentes). Apps mudaram em 2.481 linhas, gols em 542,
assistências preenchidas em 3.784 (eram NULL em todas; restam 271
nulas). A maioria das "correções" é defasagem de corte, não erro: o
FD é snapshot de 07/12, o FBref foi consultado em 10/12, e o FD fica
quase sempre abaixo da fonte (ex: Championship, Vítek 4→20 apps).
Erros reais encontrados: Necaxa Espíndola FD 2 apps/9 gols vs FBref
13/2 (trocado); Rio Ave Petrasso 0/2 vs 12/1; Monterrey com FD acima
do FBref em 8 linhas (mistura fase regular + Liguilla). Liguilla no
MEX: FBref é só fase regular (17 rodadas), FD inclui Liguilla — grupo
B usou Vavel nos clubes com Liguilla.

Aplicação (`apply_performance_verification.py`, dry-run por padrão):
`confidence='verified'` + novas colunas `verified_source` e
`verified_at` (2026-12-10) em `evidence`; manifesto completo em
`performance_verification.json` (por linha: veredito, fonte, valores).
Detalhe: o CSV do grupo C trazia o `version_id` do Mimović
(Fenerbahçe) com o primeiro dígito cortado (`83c06f…`); o correto é
`72c06f0a83c5478ee1e00c73`, FD 0/0, FBref 0/0 — marcado como verificado
com a mesma fonte. E 1 linha "verified" do grupo A (Viktor Johansson,
Stoke, FD 19 vs FBref 20) foi reclassificada como corrigida.

Auditoria: `audit_catalog.py` e `audit_regen.py` corrigidos —
`performance_rows_unverified` agora filtra
`confidence='unverified_source'` (antes contava TODAS as linhas
2026/27 com join) e há novo campo `performance_rows_verified`.
Depois da aplicação: **verificadas 3.953, não verificadas 102**.
As 102 sem evidência são jogadores ausentes do elenco FBref do clube
(ex: Benzema e Bardghji no Barcelona, Ramsdale no Southampton, Saulo
Decarli no Grasshopper) — nada inventado para elas.

Achados fora do escopo, não resolvidos: BRA-SA, ARG-PD e COL-L1 têm
ZERO linhas de evidência 2026/27 (534 + 588 + 218 = 1.340 versões sem
nenhuma linha de performance); CHL-L1 nem existe em `club_seasons`.

**Testes: 121/121 OK.** Auditoria: integridade ok nas 4 bases, 0
erros de FK, 0 órfãos, `release_ready` false. Backup antes em
`../fd-backup-performance/` (443 MB). Sem merge, sem PR, main não
tocada. OVR, jogadores, ligas cortadas, facecards, escudos,
nacionalidade, histórico e formações não foram mexidos.


## Correção Benzema/Adeyemi — erro de identidade (10/12/2026)

**O erro:** Q56424307 estava gravado em `fd.sqlite` people como
"Karim Benzema". Na verdade Q56424307 é **Karim Adeyemi** (Wikidata
label "Karim Adeyemi", DOB 2002-01-18, alemão; `fd_history` people já
tinha o nome certo). A fonte Reep trocou o sobrenome — só o primeiro
nome "Karim" coincide com o Benzema de verdade.

**O clube estava certo:** Adeyemi foi vendido do Borussia Dortmund
para o FC Barcelona em 24/07/2026 por €22M, contrato até 2031
(Reuters). A versão 2026/27 em Barcelona (OVR 81, FC26-calibrated,
fc_id 251852, Dortmund no FC26) é do Adeyemi. Nada foi movido de clube.

**A performance estava certa:** FBref Barcelona Standard Stats
2026-27 mostra Karim Adeyemi com 16 MP, 6 starts, 621 min, 2 gols e
3 assistências. O grupo A tinha marcado a linha como `no_evidence`
por engano. Corrigido: assists NULL → 3, `confidence='verified'`,
fonte FBref. Performance 2026/27: verificadas 3.953 → 3.954, sem
verificação 102 → 101.

**O Benzema de verdade (Q1912, DOB 1987-12-19, França) NÃO tem carta
em 2025/26 nem 2026/27 no catálogo.** Ele jogou no Al-Ittihad até
02/02/2026, quando rescindiu e foi para o **Al-Hilal** (contrato de
1,5 ano, até o fim da temporada 2026/27). FC27 o traz no Al Hilal
com OVR 82 (raw/fc27_full_players.csv, snapshot 12-09-2026). Incluir
a carta dele em 2026/27 é trabalho novo (nova versão + calibração) e
não foi feito aqui — pendência registrada, aguardando decisão.

**Outras correções de identidade na mesma checagem** (nomes conferidos
no Wikidata; os outros 15 nomes divergentes nas 102 linhas não foram
alterados porque o Wikidata concorda com o `fd.sqlite` — o nome do
histórico é só o apelido da página da Wikipedia):
- Q119454675 "Jostin Banegas" → "Manuel Ángel" (Wikidata label,
  DOB 2004-03-15, Espanha).
- Q112570858 "Noel Aseko" → "Noël Aséko" (Wikidata label).
- 4 pessoas existiam em versions/history mas não em `fd.sqlite`
  people: Q140685654 Albert Millgramm (2004-11-12, Alemanha, FW),
  Q139571248 Raphael Canut (2009-03-31, Dinamarca, DF),
  Q140311510 Oscar Fryer (2006-04-16, Austrália, FW),
  Q140607859 Mohamed Iyadh Riahi (2005-12-21, Tunísia, DF).
  Linhas people + players criadas (source_id 'reep').
  `player_identities` 401.061 → 401.065.
- Nenhum outro jogador no clube errado nas 102 linhas.

Script: `fix_benzema.py` (dry-run por padrão), relatório
`benzema_fix_report.json`. Backup antes em
`../fd-backup-benzema/`. Testes e auditoria após a correção abaixo.

## Carta do Benzema 2026/27 no Al-Hilal (10/12/2026)

Buraco: Q1912 (Karim Benzema, 1987-12-19, França) tinha versões só até
2024/25 (Al-Ittihad) e nenhuma carta em 2025/26 nem 2026/27 — o histórico
parava nele em 2024/25. Transferência confirmada pela Reuters em
02/02/2026 (rescisão com o Al-Ittihad, contrato de 1,5 ano com o
Al-Hilal, até o fim de 2026/27). FC27 local (snapshot 12-09-2026) já o
traz no Al Hilal com OVR 82 (player_id 165153, ST).

Criado só em 2026/27 (2025/26 segue sem carta — fora do escopo):
- Linha de elenco em `fd_history.squads` (2026/27, SAU-PL, Q73965,
  Q1912, FW, França) com a fonte Reuters em `source_title` — sem ela um
  rebuild apagaria a carta. Al-Hilal já existia em 2026/27 (24 versões);
  nada de clube/liga criado. Camisa 90 (Transfermarkt e SportPesa).
  Proveniência final: `source_title` 'Al Hilal SFC', `source_revid`
  1384278934 — os mesmos das outras 24 linhas do Al-Hilal (a primeira
  versão da linha tinha `source_revid` NULL e quebrava
  `test_history.test_provenance`; corrigido por
  `fix_benzema_provenance.py`, relatório
  `benzema_provenance_fix_report.json`).
- Versão `7211facc06695ba47d6f399f` (id determinístico do build),
  OVR 82, gold, `FC27-calibrated`, `prior_only` (Ballon d'Or 2022 não
  vale para 2026/27). Atributos por `estimate_target('FW', 82)`: pace 82,
  finishing 85, passing 77, dribbling 82, defending 52, physical 77,
  mentality 77, goalkeeping 32 — iguais aos de Q3945419 (FW 82). OVR
  antigo registrado: 73 (o FD-v0.2 da SAU-PL).
- `version_calibration`: FC27, fc_id 165153, 82 → 82, old 73.
- PlayStyles do FC27full (coluna playstyles do CSV): Finesse Shot→curve,
  Precision Header→header, Low Driven Shot→clinical, Gamechanger→
  comeback, Incisive Pass→vision, First Touch→first_touch, todos nível 2,
  approved=1. Desvio documentado: o loader `load_fc27_full` ignora essa
  coluna, então cartas FC27full normalmente não têm estilos; aqui ela
  existe e foi usada com o mapeamento EA_TO_FD.
- `facecard_queue`: linha pendente (facecards seguem excluídas).
- Cartas 2026/27: 13.111 → **13.112**; Al-Hilal 24 → 25; PlayStyles
  aprovados 15.595 → 15.601. Performance: sem linha (como outras 9.056
  versões). `club_ratings` do Al-Hilal não recalculado (já defasado desde
  a calibração, nenhuma rodada o atualiza).

Script: `add_benzema_card.py` (dry-run por padrão), relatório
`benzema_card_report.json`. Backup antes em
`../fd-backup-benzema-carta/`.

## Como reproduzir

```sh
python fetch.py && python build.py && python -m unittest -v test_build
python enrich.py && python ratings.py && python playstyles.py
python performance_evidence.py fd_ratings.sqlite raw/ofb fd_performance.sqlite
python calibrate_ratings.py
python calibrate_r17_pesretro.py --apply && python calibrate_r17b_top5.py --apply
python calibrate_r18_sofifa.py --apply
python calibrate_r19_efootball.py --apply
python calibrate_r20_fc24.py --apply
python apply_coach_formations.py --apply  # formações de treinadores famosos
python expand_formations_motor.py --apply  # motor com 19 formações
python apply_performance_verification.py --apply  # performance 2026/27 verificada vs FBref
python fix_benzema.py --apply  # correção de identidade Benzema/Adeyemi (10/12/2026)
python add_benzema_card.py --apply  # carta Benzema 2026/27 no Al-Hilal (10/12/2026)
python fix_benzema_provenance.py --apply  # proveniência da linha de elenco (camisa 90, revid do Al-Hilal)
python catalog_release.py --output /tmp/fd-release --as-of 2026-12-08
python -m unittest discover -v
python audit_catalog.py --season 2026/27
```

Os arquivos FC 26/27 precisam estar em `raw/fc26_players.csv` e
`raw/fc27_players_database.csv` (ver `fc_sources.json` para URLs e
sha256). `calibrate_ratings.py` não baixa nada.

## Ícones — 12 aprovados + Brian Laudrup (10/12/2026)

Augusto aprovou como Ícone (formato Futbin, sem ano na carta, display_era
ICON): Gérson MF 89, Gary Lineker FW 89, Ian Rush FW 89, Djalma Santos
DF 89, Carlos Valderrama MF 89, Ademir de Menezes FW 88, Vavá FW 88,
Tostão FW 89, Clodoaldo MF 87, Domingos da Guia DF 88, Leônidas FW 89,
Dunga MF 88 — e depois Brian Laudrup MF 88 (Q212854, 1969-02-22, Euro
1992). QIDs validados contra fd.sqlite (nome + data de nascimento);
Leônidas é Q311739 "Leônidas" (sem "da Silva" no cadastro). Bryan Robson
(Q296583) NÃO foi criado, por ordem expressa. Total de Ícones: 29 → 30;
especiais totais: 32 → 33 (30 Ícones, 2 Época, 1 Herói). Atributos pelo
método FD estimate_target, 1 estilo nível 2 por carta, fonte FIFA/UEFA
individual em special_evidence.json. Testes direcionados 15/15 OK;
auditoria integrity ok, release_ready false. Backup em
hidden_files/fd-backup-icones-12/ (estado anterior às 12).
