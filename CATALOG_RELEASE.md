# FD — catálogo offline 2026/27 (revisão de 8/12/2026)

## Correção do OVR

O gerador antigo só reconhecia códigos de liga contendo `-L`, deixando de fora
`ENG-PL`, `DEU-BL`, `BRA-SA`, `ESP-LL`, `ITA-SA` e muitos outros. Kane e Haaland,
por exemplo, eram avaliados como jogadores sem competição doméstica. Agora a
competição é selecionada pelo nível doméstico `1` ou `2`, excluindo copas.

As bandas `top`, `strong`, `other_first` e segunda divisão em `ratings.py` são
**decisões editoriais de balanceamento FD**; não são notas oficiais nem dados
copiados do FUTBIN/EA. Todos os oito atributos são simulações por posição. Uma
amostra de participações no mesmo clube pode acrescentar no máximo três pontos,
marcados como `unverified_source`. O prêmio Bola de Ouro só melhora a versão
correspondente ou uma carta recente com sinal datado: ranking 2025 da UEFA e
top 10 de 2026 em `award_2026.json`. A origem e o ajuste ficam em `award_estimate`.

| Cartas normais | Antes | Agora | Mudança |
| --- | ---: | ---: | ---: |
| Bronze | 6.162 | 7.204 | +1.042 |
| Prata | 16.309 | 12.306 | −4.003 |
| Ouro | 28 | 2.979 | +2.951 |
| Elite | 0 | 10 | +10 |
| Total | 22.499 | 22.499 | 0 |

Os 40 PlayStyles são mecânicas originais do FD. Oito atribuições da temporada
foram revisadas por QID, clube, posição e atributo público da EA, registrando a
inferência editorial em `style_provenance`. São estilos FD, **não** uma alegação
de que a EA atribuiu o mesmo PlayStyle. Não se fabricaram atribuições para os
outros jogadores.

## Época, Herói e Ícone

As nove cartas aprovadas estão em `special_evidence.json`: dois vencedores da
Bola de Ouro em suas temporadas (Época), Salah 2024/25 (Herói), e Pelé,
Maradona, Garrincha, Romário, Zico e Cruyff (Ícones). Fontes FIFA/UEFA
identificam pessoa e marco de carreira; OVR/atributos/estilos são estimativas
originais de jogo, com método separado. Zico tem vínculo explícito entre nome
conhecido e nome do catálogo. As cartas restantes seguem na fila de revisão.
Facecards continuam adiados: o pack usa texto e dados, sem exigir imagem.

| Pack | Antes | Agora |
| --- | --- | --- |
| Bronze / Prata | disponíveis | disponíveis |
| Ouro | indisponível | disponível |
| Época / Herói / Ícone | indisponíveis | disponíveis |

Os packs têm apenas moedas virtuais, sem rede e sem custo. As probabilidades
anteriores permanecem as mesmas. O modo Treinador e o layout não foram alterados.
Escudos seguem com zero aprovados; o banco ainda não representa um APK final.

## Reconstrução

Em Python 3.12, instalar `duckdb==1.4.3` e Pillow (testes de imagem):

```sh
python fetch.py
python build.py
python enrich.py
python ratings.py
python playstyles.py
python performance_evidence.py fd_ratings.sqlite raw/ofb fd_performance.sqlite
python calibrate_ratings.py
python catalog_release.py --output /tmp/fd-release --as-of 2026-12-08
python -m unittest discover -v
godot --headless --path godot --script res://test_real_catalog.gd -- /tmp/fd-release/manager_catalog.json
godot --headless --path godot --script res://test_special_eligibility.gd
```

`fd_manager.sqlite` guarda 22.499 versões comuns, 179.992 atributos,
9 especiais com 72 atributos, 9.200 atribuições de estilo (9.194 calibradas
via FC 26/27 + 8 revisadas, 2 sobrepostas), origem de cada elenco,
fontes, odds e disponibilidade dos 6 packs. `manager_catalog.json` é o
arquivo lido pelo Godot. `coverage.json` registra as contagens e a integridade
SQLite. Nenhuma consulta externa acontece durante o jogo.

## Calibração (passos 2 e 3)

Ver `CALIBRATION.md`: 580 → 100 nacionalidades faltantes, 1.247 → 1.126
pessoas do histórico sem link, 3.258 OVRs calibrados com FC 26 e 9.194
PlayStyles trazidos do FC 27 (FC 26 como fallback), sempre com
correspondência segura e sem substituir a base FD.

Referências de estrutura: [FUTBIN FC 27](https://www.futbin.com/27/players),
[notas oficiais EA FC 27](https://www.ea.com/games/ea-sports-fc/ratings).
Os [termos do FUTBIN](https://www.futbin.com/tos) exigem autorização escrita
para scraping/mineração; não foi feita importação em massa daquele catálogo.
