# FD — etapa 2: elencos e temporadas
Fonte: OpenFootballBase-Data, release data-1.38.4, dados CC BY-SA 4.0, atribuição a OpenFootballBase e colaboradores Wikipedia; Wikidata CC0.
https://github.com/florentfougeres/OpenFootballBase-Data
https://creativecommons.org/licenses/by-sa/4.0/
O arquivo fd_history.sqlite é separado do catálogo CC0 para preservar a licença, com QID comum. Atribuição de cada elenco armazenada em source_lang, source_title, source_revid: https://{source_lang}.wikipedia.org/w/index.php?oldid={source_revid}. Treinadores: proveniência da release (não há revisão individual no arquivo coach).
Não importa fotos, escudos nem uniforme. Apenas entradas attested com QID e revisão foram aceitas; entradas inferred e sem QID aguardam revisão. Períodos de treinador preservados como informados, sem afirmar que todos os períodos sem data final são atuais. Clubes e competições desta fonte ficam separados dos IDs OpenFootball até reconciliação explícita; não somar contagens de clubes das duas bases.
Elencos de temporada incluem chegadas, saídas e empréstimos; não são automaticamente elencos ativos em uma data específica. Temporada 2026/27 é um recorte da fonte, não prova de atualização completa; países com calendário anual precisam de tratamento específico.
Geração local: python -m pip install duckdb==1.4.3; python enrich.py; python -m unittest -v test_history. Requer catálogo inicial fd.sqlite. SHA256 da release fixado no importador.
A próxima etapa é selecionar elencos jogáveis por data, curar papéis táticos e desenvolver atributos FD próprios com metodologia documentada. Arte mantém a referência visual aprovada; sem retratos genéricos.
