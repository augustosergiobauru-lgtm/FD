# FD — exportação reproduzível offline
Em ambiente Python 3.12, instalar duckdb==1.4.3 e Pillow (testes de imagens).
Em uma pasta limpa, executar:
```
python fetch.py
python build.py
python enrich.py
python ratings.py
python playstyles.py
python performance_evidence.py fd_ratings.sqlite raw/ofb fd_performance.sqlite
python audit_catalog.py
python catalog_release.py --output /tmp/fd-release --as-of 2026-12-08
python -m unittest discover -v
```
O exportador reúne adaptações existentes que antes exigiam opções manuais. A comparação
é entre o adaptador básico e o export enriquecido, não entre duas populações novas.
A saída contém catálogo offline, fila de escudos, revisão individual de treinadores e
jogadores, revisão histórica e cobertura por campo.
Também gera `fd_manager.sqlite`: banco local indexado da temporada com jogadores,
oito atributos por carta, clubes, competições, estádios, 40 definições de PlayStyles,
probabilidades e disponibilidade de packs, fontes dos elencos (página e revisão),
treinadores e filas separadas de escudos e cartas especiais. `manager_catalog.json`
continua sendo o arquivo lido pelo Godot; o SQLite é uma exportação auditável e
independente de rede. `coverage.json` registra as contagens verificadas do SQLite.
As formações de Flick (2024/25) e Arteta (2025/26) entram como evidência histórica
por clube e temporada. `4-2-3-1` aparece com `engine_supported=0`, pois o motor
atual não implementa essa formação. A proposta de PlayStyle para Zubimendi também
fica apenas em `proposed_playstyles`. Nenhum desses registros ativa automaticamente
uma tática de treinador ou um PlayStyle na temporada atual.
Clubes, ligas e estádios do catálogo geral estão em tabelas de referência separadas:
não é seguro associá-los a elencos recentes por nome sem confirmação de identidade.
Notas e atributos são estimativas de simulação; estatísticas de desempenho permanecem
marcadas como fonte não verificada. Não há aprovação automática de escudos, estilos,
táticas ou cartas especiais. As probabilidades são as já existentes, sem alteração
artificial de OVR para desbloquear packs. Facecards e modo Treinador não foram alterados.
As bases SQLite e o JSON volumoso permanecem artefatos gerados localmente, não dependências
de internet no Android. O export ainda não é um pacote APK de produção.
