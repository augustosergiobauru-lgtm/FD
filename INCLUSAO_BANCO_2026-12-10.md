# Inclusão do banco de dados FD no projeto — 2026-12-10

Branch: `calibracao-passo-2-3` (main intacta, sem merge, sem PR).
Estado: 13.112 cartas 2026/27, OVR 100% com evidência, performance 3.954/4.055
verificada (101 restantes), nacionalidade 1 pendente, histórico 929 sem vínculo,
Ícones 141, Heróis 144 na lista, motor com 19 formações, testes 66/73
(7 erros pré-existentes de importação: `duckdb`/`pycountry` ausentes no Python
do sistema).

## O que foi incluído
Scripts, relatórios, evidências (`special_evidence.json`, `coach_formations_evidence.json`,
`performance_verification.json`, `excluded_versions.json`), `CALIBRATION.md` e
listas de Ícones/Heróis. Tudo que reproduz o banco calibrado.

## Por que os arquivos `.sqlite` NÃO estão aqui
O `.gitignore` do repo ignora `*.sqlite` e `raw/` por desenho, e o GitHub bloqueia
arquivos acima de 100 MB (`fd_ratings.sqlite` tem 280 MB, `fd.sqlite` 81 MB,
`fd_history.sqlite` 67 MB, `fd_performance.sqlite` 18 MB; `raw/` tem 281 MB).
O banco calibrado continua local e é reproduzível pelo pipeline documentado em
`CALIBRATION.md` (`build.py` → `enrich.py` → `ratings.py` → `playstyles.py` →
`performance_evidence.py` → `calibrate_ratings.py` + scripts de calibração),
a partir das fontes em `fc_sources.json` e dos relatórios desta branch.
