# FD avaliações v0.1
Modelo provisório de simulação, não avaliação factual ou cópia de outro jogo. Usa oito atributos (ritmo, finalização, passe, drible, defesa, físico, mentalidade e goleiro), pesos por posição ampla GK/DF/MF/FW e patamar inicial por nível doméstico. As notas de jogadores do mesmo nível e posição podem coincidir; isso é intencional até obter dados individuais. A classificação Ballon d'Or na temporada fornece sinal adicional, não mede cada atributo. As premiações vêm da mesma release OpenFootballBase, CC BY-SA 4.0, atribuição e licença em HISTORY.md. O banco derivado mantém essa licença.
Versão por pessoa, clube, temporada. Posições conflitantes ou ausentes não são pontuadas. Clube recebe estrelas provisórias pela média das 11 melhores versões da temporada, não escalação real ou elenco ativo; não representa força contemporânea. Bronze <65, prata 65–74, ouro 75–84, elite >=85, parâmetros propostos. Ícones e Heróis exigem curadoria própria. Potencial e evolução individual ficam pendentes por falta de evidência. Treinadores ganham perfis vazios para revisão: não inventar formação real. Facecard_queue é fila de produção por versão, não imagens prontas; reutilização por época poderá reduzir tamanho. Nenhuma face genérica é gerada.
Rodar após build.py e enrich.py: python ratings.py; python -m unittest -v test_ratings.

Calibração (passo 3, ver CALIBRATION.md): `calibrate_ratings.py` ajusta o
OVR de 3.258 versões com correspondência segura no FC 26 e traz 9.194
PlayStyles do FC 27 (FC 26 como fallback). Essas versões ficam com
`method='FC26-calibrated'` e registro em `version_calibration`; as demais
continuam sendo estimativas FD por patamar. A base FD não é substituída.
