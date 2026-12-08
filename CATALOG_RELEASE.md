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
Notas e atributos são estimativas de simulação; estatísticas de desempenho permanecem
marcadas como fonte não verificada. Não há aprovação automática de escudos, estilos,
táticas ou cartas especiais. As probabilidades são as já existentes, sem alteração
artificial de OVR para desbloquear packs. Facecards e modo Treinador não foram alterados.
As bases SQLite e o JSON volumoso permanecem artefatos gerados localmente, não dependências
de internet no Android. O export ainda não é um pacote APK de produção.
