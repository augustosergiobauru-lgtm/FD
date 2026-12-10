# FD — Recuperação do banco atualizado (para o ChatGPT)

Data: 2026-12-10. Branch: `calibracao-passo-2-3`. Main não tocada, sem merge/PR.

## O problema (print do ChatGPT)

Os 4 arquivos `.sqlite` atualizados ficaram só no ambiente local onde foram
produzidos. O GitHub bloqueia arquivo >100 MB em commit, por isso não foram
enviados — e o conector GitHub do Muse não tem ferramenta de criar Release nem
de subir anexo, e o `gh` não está logado neste ambiente. Ou seja: **não foi
possível criar o Release por aqui. Nenhuma alteração foi feita no FD.**

## A solução pronta (só falta o upload)

Os 4 bancos foram compactados com `gzip -1` e **todos ficaram abaixo de
100 MB**, com integridade verificada após descompactar (`PRAGMA
integrity_check = ok` nos 4):

| Arquivo | Original | .gz | SHA256 do .gz |
|---|---|---|---|
| fd.sqlite | 81 MB | 37 MB | b04ef897bef92664eb116af4d14d121d84daae470698657ae3cf8374b7a45f1f |
| fd_history.sqlite | 67 MB | 18 MB | a502ff4b72d38b28fae47660cebdfec20f315056b1b7c81bc1f452a08148cbf3 |
| fd_ratings.sqlite | 280 MB | 77 MB | fa5cc27409b377938ebecea2ac1f132b503ee29f03c70c41fccef276489a96e1 |
| fd_performance.sqlite | 18 MB | 8 MB | 096615ec0eec13c6908fe6c43cb3c96276986cb654ee4dad27d74409099e221b |

Arquivos prontos em (local, não apagado):
`workspace/goals/jogo-fd-para-android/hidden_files/fd-release-2026-12-10/`
com `SHA256SUMS.txt` junto. Originais (não compactados) com SHA256:
- fd.sqlite: 70bd036154146b0a63781f719703dd2a97da58d0fbb05cd34ade517bfd57901c
- fd_history.sqlite: 99a550e3516a938678ffd389f87ab486ec237e3dc6eced4db640ea3795fdda51
- fd_ratings.sqlite: 5f70e813650fd24a35b5da9e65a818adcad637b43c0079ec840a1790de2e2d62
- fd_performance.sqlite: 61c2e28871604eec08059cac8474ce0368051bb4016c35d434b9cc4e24aaab9d

## Passo 1 — criar o Release (quem tiver o GitHub logado)

No repo `augustosergiobauru-lgtm/FD`, com os 4 `.gz` em mãos:

```bash
gh release create banco-2026-12-10 \
  --title "Banco FD atualizado 2026-12-10" \
  --notes "Banco FD calibrado 2026/27: 13.112 cartas, OVR 100% com evidência, Ícones 141, Heróis com carta 23. Arquivos .sqlite compactados com gzip -1; verificar com SHA256SUMS.txt." \
  fd.sqlite.gz fd_history.sqlite.gz fd_ratings.sqlite.gz fd_performance.sqlite.gz
```

Releases aceitam até 2 GB por arquivo, então os `.gz` cabem com folga.
Depois, conferir o link do Release e guardar.

## Passo 2 — recuperar o banco no ChatGPT (ou em outro ambiente)

1. Baixar os 4 `.gz` do Release `banco-2026-12-10`.
2. Conferir: `sha256sum -c SHA256SUMS.txt` (tem que dar OK nos 4).
3. Descompactar: `gunzip fd.sqlite.gz fd_history.sqlite.gz fd_ratings.sqlite.gz fd_performance.sqlite.gz`
4. Colocar os 4 `.sqlite` na pasta de trabalho do FD (a mesma onde estão
   `CALIBRATION.md`, `audit_catalog.py`, `special_evidence.json` etc.).
5. Rodar `python3 audit_catalog.py --season 2026/27` — tem que dar:
   13.112 cartas, integridade ok, 0 erros de FK, `release_ready` false.
   (Performance: 3.954/4.055 verificadas, faltam 101; nacionalidade falta 1;
   histórico 929 sem vínculo — pendências conhecidas, não é erro de recuperação.)

Pronto. A partir daí, escudos e uniformes podem começar — essa era a
primeira etapa que faltava.

## Alternativa — reconstruir o catálogo sem os .sqlite

Se o Release não existir ainda, o catálogo é reproduzível a partir desta
branch: scripts (`calibrate_ratings.py`, `ratings.py`, `apply_*.py`,
`add_icones_*.py`, `add_herois_br.py`, `add_liedson.py`), relatórios
(`CALIBRATION.md`, `audit_catalog_report.json`, `special_evidence.json`,
`excluded_versions.json`, `coach_formations_evidence.json`,
`performance_verification.json`) e fontes em `fc_sources.json` + `raw/`
(atenção: `raw/` é git-ignorado e tem 281 MB — precisa ser copiado à parte).
As exclusões e correções aprovadas pelo Augusto estão registradas nesses
arquivos — não refazer do zero sem eles. Esse caminho é mais lento e sujeito
a divergência; o Release com os `.gz` é o caminho certo.
