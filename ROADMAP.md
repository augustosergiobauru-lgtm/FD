# FD — roteiro e revisão semanal

Atualizado em 10/12/2026 (America/Sao_Paulo). Fonte principal: branch `main` do repositório FD, commit `5e666d9f3854f39c1cd6f644475bd5f9bdc0a4b1`, de 08/12/2026. Esta é uma revisão documental; testes de Android e reconstrução integral do catálogo não foram executados nesta revisão.

## Direção aprovada

- Jogo pessoal para Android, offline, horizontal e sem custo operacional. Dois modos planejados: Manager e Treinador. O desenvolvimento da primeira versão concentra-se no Manager; manter o código do Treinador, mas não apresentá-lo como jogável antes de integração e testes. [Escopo](RELEASE_SCOPE.md).
- Identidade aprovada: Pixel Art 16-bit detalhada, preto e dourado, cartas e molduras por raridade, rostos individuais reconhecíveis, montagem de elenco inspirada em UT e partida visual ao estilo Football Manager. A referência de 07/12/2026 deve ser comparada visualmente antes de declarar fidelidade; a cena `manager_home` é protótipo técnico. [Decisão visual](UI_FREEZE.md) e [critérios para arte](ASSET_FIDELITY.md).
- Recursos de pessoas, clubes, escudos, uniformes e estádios exigem proveniência e direitos de uso verificados. Estimativas de OVR e estilos são regras editoriais do FD, com origem rastreável, sem representá-las como notas oficiais. [Catálogo](CATALOG_RELEASE.md).

## Modo Manager — roteiro

1. **Base e progressão:** conta local, pack inicial com treinador e formação fixa, cartas de primeiro dono, coleção e elenco. Aquisição de jogadores por packs com moedas virtuais; documentar quantidade, odds e limites por pack.
2. **Montagem e estratégia:** posições, química por liga e nacionalidade, entrosamento por partidas, penalidade por jogar fora da formação, funções de capitão, faltas, escanteios e pênaltis; tática personalizada respeitando o sistema do treinador.
3. **Partidas e temporada:** simulação e visualização em campo, calendário, campeonato longo, equipes por força, estádio e torcida afetando desempenho e recompensa em casa. Clima, bolas longas, lesões e cura exigem regras e testes antes de entrar no produto.
4. **Conteúdo e recompensas:** desafios/eventos diários, Draft, SBC, cartas de Época, Herói e Ícone, animação de abertura e arte original por raridade. Manter identificação e período histórico das cartas especiais com fontes; adiar facecards até existir arte individual aprovada.

**Evidência disponível:** há módulos Python para Manager e Godot com cenas e testes no repositório. O relatório de geração de 08/12 registra 22.499 versões comuns, 9 especiais aprovadas e 6 packs disponíveis no catálogo gerado; **194 candidatas especiais seguem pendentes**. Registra também 8 vínculos aprovados de PlayStyles e **0 escudos aprovados**. Esses números descrevem o relatório versionado, não comprovam um APK Android pronto ou partida completa em aparelho. [Relatório](catalog_release_report.json) e [geração](CATALOG_RELEASE.md).

## Modo Treinador — roteiro congelado para a primeira versão

- Carreira em clube real: orçamento, patrocínio, mercado, contratos, empréstimos, base, competições, confiança da diretoria e demissão.
- O módulo [`career.py`](career.py) implementa partes de finanças, contratos, pagamentos e confiança. Ainda não há prova aqui de uma jornada jogável e validada no Android. Conservar este trabalho e especificar as próximas etapas sem deslocar o foco de desenvolvimento do Manager.

## Pendências e critérios de avanço

| Item | Situação verificada nesta revisão | Próxima evidência necessária |
| --- | --- | --- |
| Cartas especiais | Relatório indica 9 aprovadas e 194 candidatas pendentes | Revisão individual com pessoa, época, fonte, atributos editoriais e elegibilidade do pack; atualizar contagens após reconstrução |
| Elenco e atributos | Relatório de catálogo gerado tem 22.499 cartas comuns; origem e qualidade dos atributos variam | Auditar amostras e corrigir ambiguidades com proveniência; executar geração e testes atuais |
| Treinadores | Relatório anterior registra 4.387 perfis; outro relatório de auditoria registra 0 formações preenchidas no conjunto auditado | Confrontar escopos dos relatórios, medir formação/tática no catálogo efetivamente exportado e validar treinador inicial |
| Escudos e arte | 0 escudos aprovados; fidelidade visual ainda não demonstrada | Registrar licenças/referências, produzir ou selecionar arte permitida e comparar com a referência aprovada no Android |
| Integração Android | Há arquivos Godot e testes no repositório; prontidão de lançamento marcada `false` nos relatórios | Gerar build, instalar em Android e testar abertura de pack, elenco, partida, resultado e persistência offline |
| Modo Treinador | Código parcial; modo congelado para primeira versão | Manter documentação e só reabrir implementação com nova decisão do usuário |

**Próxima prioridade de desenvolvimento:** resolver as 194 candidatas especiais com revisão baseada em fontes e regra clara de aprovação, mantendo as não verificadas fora dos packs. Em seguida, reconstruir o catálogo, repetir os testes de integridade e elegibilidade e registrar as novas contagens. A existência de código ou mockup isolado não significa função concluída.

## Rotina desta revisão

Em cada revisão, consultar o último commit do FD, este roteiro, os relatórios atuais, testes ou builds acessíveis e os materiais FD salvos. Anotar a data e as mudanças desde a revisão anterior; organizar ideias novas em seu modo correspondente; separar **decisão aprovada**, **implementação observada**, **teste executado** e **pendência**. Atualizar este arquivo apenas com evidência, manter o Treinador congelado e preservar o padrão visual aprovado. Se uma fonte estiver inacessível ou um relatório for antigo, dizer isso explicitamente e não declarar conclusão nem percentual global inventado.
