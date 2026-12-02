# Plano de implementação — entrega final de MLOps

Plano iniciado em 23/11/2026. Em 26/11/2026 o usuário autorizou a conferência final da entrega pelo GitHub. A conferência técnica local está concluída. Faltam publicação e validação manual final.

Este plano deriva do [diagnóstico e especificação](DIAGNOSTICO_ENTREGA_FINAL_MLOPS.md), elaborado antes dele. A implementação pertence a C:/MLops-dice-viwer/dice-viwer. O diretório C:/rpg-project é o aplicativo RPG e não precisa ser modificado para esta entrega.


## Andamento e validação manual por etapa

Por instrução do usuário em 23/11/2026, executar uma etapa por vez. Ao concluir cada etapa, documentar o resultado e as conferências efetivamente realizadas, fornecer instruções específicas de validação manual e solicitar a validação do usuário. Aguardar a resposta antes de iniciar a próxima etapa; silêncio ou decurso de tempo não contam como aprovação.

| Etapa | Estado | Resultado / validação |
| --- | --- | --- |
| 1 — Conjuntos e protocolo | Aprovada pelo usuário: “ok, continue” | [Relatório e roteiro de conferência](../reports/monitoring-final/ETAPA1_CONJUNTOS.md) |
| 2 — Gerador de carga | Aprovada pelo usuário: “ok, pode seguir” | [Resultado e roteiro de conferência](../reports/monitoring-final/ETAPA2_GERADOR_CARGA.md) |
| 3 — Coleta | Aprovada em 24/11/2026 com “ok, continue” | [Resultado e roteiro de conferência](../reports/monitoring-final/ETAPA3_COLETA.md) |
| 4 — Estatísticas | Aprovada em 26/11/2026 com “pode seguir, religue os conteiners se precisar ele foi desligado” | [Resultado e roteiro de conferência](../reports/monitoring-final/ETAPA4_ESTATISTICAS.md) |
| 5 — Gráficos e relatório | Aprovada em 26/11/2026 com “pode seguir” | [Resultado e roteiro de conferência](../reports/monitoring-final/ETAPA5_FIGURAS_RELATORIO.md) |
| 6 — Dashboard | Aprovada pelo usuário nesta conversa em 26/11/2026 | [Resultado e roteiro de conferência](../reports/monitoring-final/ETAPA6_DASHBOARD.md) |
| 7 — Organização para GitHub | Usuário autorizou avançar com “faça a conferencia final” | [Organização do repositório](../reports/monitoring-final/ETAPA7_ORGANIZACAO_GITHUB.md) |
| 8 — Conferência final | Verificação local concluída. Publicação e validação manual pendentes | [Resultados e validação em um clone novo](../reports/monitoring-final/ETAPA8_CONFERENCIA_FINAL.md) |

## Objetivo e recorte

Entregar uma análise reproduzível de POST /v1/recognize com pelo menos 100 entradas de referência e 100 de produção simulada, tempos individuais, p90/p95/p99, KS de brilho de entrada, PSI de quantidade de dados detectados, relatório breve e manual. Incluir dashboard Streamlit e boxplot/violino explicados para contemplar os dois bônus de 25 pontos.

Preservar servidor, contrato, pesos, limiares e artefatos científicos atuais. Manter o split E2 reservado. Não criar ou ampliar testes: validar por leitura, compilação/análise estática aplicável, execução real controlada, conferência dos artefatos e inspeção visual.

## 1. Congelar o protocolo e preparar os conjuntos

Dependência: leitura do diagnóstico. Resultado: seleção e regras definidas antes de observar as respostas da nova coleta.

Arquivos propostos:

- config/monitoring-final.json: versão do protocolo, seed, tamanho, seleção sem transformações adicionais, variáveis, alpha do PSI e convenção dos percentis.
- src/dice_viewer/monitoring/datasets.py: seleção e materialização dos conjuntos.
- tools/monitoring.py: entrada única para preparação, análise e exportação, mantendo os cálculos em módulos.
- data/monitoring/final-v1/: imagens, manifestos ricos de referência/produção e manifestos compatíveis com o gerador de carga.

Tarefas:

1. Selecionar exatamente 100 cenas únicas efetivamente usadas no treino do detector servido, cruzando train, IDs/hashes e a visão da execução v1-e1-20261117T175200Z. Não usar confiança ou saída inferida para escolher exemplos.
2. Selecionar exatamente 100 outras cenas únicas efetivamente usadas na validação dessa execução (split val), sem grupos ou hashes compartilhados com a referência. Não usar E2.
3. Preservar os mesmos bytes preparados usados em treino/validação, sem aplicar brilho, desfoque ou transformações novas. Avaliar visualmente o realismo de val para o uso esperado e documentar o replay de validação como proxy de produção. Não exigir drift positivo. Imagens externas são alternativa apenas se essa justificativa não se sustentar ou para uma análise futura mais representativa.
4. Conferir licença/proveniência e disponibilidade dos bytes, MIME, limites do endpoint, hash e decodificação de todas as imagens escolhidas. Não confundir crops de inscrições com fotografias de cenas.
5. Registrar input_id, conjunto, split, grupo, origem, hash do arquivo enviado, vínculo com a execução de treino/validação e ordem planejada. Os manifestos públicos não devem expor caminhos absolutos de usuário.
6. Gerar os manifestos simples de carga com o formato images já aceito pelo gerador, além dos manifestos ricos usados pela análise.
7. Registrar distribuição por grupo/tipo e as limitações de independência: treino tem 40 grupos e val tem 33; não prometer 100 capturas independentes.

Condição para avançar: cada conjunto tem pelo menos 100 imagens únicas disponíveis, seus manifestos/hashes estão congelados, não há interseção de grupos/hashes entre conjuntos e a simulação está documentada. As quantidades de candidatos retornadas ainda não foram usadas para curadoria.

## 2. Evoluir o gerador de carga e o registro de respostas

Dependência: protocolo e manifestos congelados.

Arquivos a alterar: src/dice_viewer/recognition/load.py e, se necessário, seu wrapper tools/load.py. Preservar o modo atual como padrão; acrescentar opções explícitas para a nova entrega.

Tarefas:

1. Adicionar modo de cobertura sem reposição que visite cada imagem exatamente uma vez por rodada, com sequência determinística. Gravar a sequência planejada antes do envio e guardar o vínculo input_id/hash/conjunto/run/sequence.
2. Acrescentar identificador de conjunto e modo de seleção aos metadados da execução; não introduzir parâmetros novos no endpoint público.
3. Encerrar a medição principal imediatamente após a leitura completa do corpo HTTP; registrar separadamente o tempo até falha quando não houver resposta completa. Hash/leitura do input, parse JSON e escrita dos artefatos ficam fora do tempo de resposta.
4. Persistir responses.jsonl após encerrar o cronômetro, com sequence, status HTTP, IDs e corpo do contrato limitado ao tamanho permitido. Guardar as respostas válidas de domínio e os envelopes de erro; marcar corpo não contratual/JSON inválido de forma segura.
5. Acrescentar p90 e contagens distintas de respostas completas, falhas de transporte, timeout, JSON inválido e status HTTP, preservando a compreensão dos campos legados. Versionar o esquema quando a semântica mudar.
6. Manter warmup identificado, ausência de retry oculto e concorrência 1 para a coleta principal. Gravar timeout, seed, revisão do coletor e device/modelo quando conhecidos.

Condição para avançar: uma conferência manual de uma execução pequena mostra que todas as imagens planejadas foram enviadas uma vez, resposta e tentativa se relacionam, warmup fica separado e os tempos não incluem parse/escrita. Essa execução preliminar fica identificada e fora da coleta final. Não criar harness, mock ou arquivos de teste.

## 3. Coletar e preservar as duas populações

Dependência: etapas 1 e 2 prontas.

Usar o overlay instrumentado já existente com CPU padrão, mesma release e mesma feature version. Confirmar previamente a disponibilidade atual de Docker, MinIO e API; ela não foi verificada durante o diagnóstico.

Tarefas:

1. Iniciar o serviço com just observe, conferir readiness e registrar versões/device. Não usar just up como se ativasse a instrumentação atual.
2. Executar o percurso completo da referência e da produção, com warmup excluído e pelo menos 100 entradas por conjunto. Registrar horário/janela e ausência de tráfego alheio conhecido. Registrar a ordem dos conjuntos; ela pode afetar comparação de latências e não deve ser omitida.
3. Guardar run.json, plano de envio, attempts.jsonl, responses.jsonl e summary.json em diretórios novos por execução.
4. Capturar os segmentos de log que cobrem a janela, incluindo rotações. Não depender somente do arquivo ativo nem copiar credenciais/runtime inteiro. Copiar apenas registros completos, mantendo hashes da captura e explicitando eventual cauda incompleta.
5. Relacionar tentativas, respostas e eventos request por IDs. Relacionar eventos die somente como detalhe; não contá-los como novos pedidos. Excluir worker_completion do denominador de requisições.
6. Conferir pelo menos 100 respostas completas medidas por conjunto como objetivo da coleta. Se houver falhas, preservá-las e realizar coleta suplementar identificada para as entradas sem resposta, mantendo a primeira resposta canônica completa por imagem para drift. Não somar reenvios como novas imagens.
7. Para falhas do framework sem request_id público, produzir contagem agregada por janela/status e registrar vínculo individual indisponível; não associar por posição de linha.

Condição para avançar: entradas e respostas estão rastreáveis; contagens de enviados/concluídos/ausentes/não reconciliados estão explícitas. Há pelo menos 100 respostas completas para percentis e pelo menos 100 imagens de cada conjunto submetidas com saída de domínio válida para o par proposto. Se a infraestrutura impedir essa condição, registrar execução incompleta e sua causa, sem preencher saídas artificiais.

Se os conjuntos produzirem menos de 100 observações elegíveis por variável, verificar primeiro falhas de captura/reconciliação. Para falta real de saída, coletar suplementação sob o mesmo protocolo, sem selecionar por valor de brilho ou quantidade detectada. Toda suplementação permanece identificada.

## 4. Implementar o núcleo estatístico compartilhado

Dependência: etapa 3 concluída e validada manualmente pelo usuário; contratos dos artefatos estabilizados.

Módulos propostos em src/dice_viewer/monitoring/:

| Arquivo | Responsabilidade |
| --- | --- |
| records.py | Leitura, validação de esquema, reconciliação e populações elegíveis |
| latency.py | Resumos não paramétricos e recortes de tempo de resposta |
| drift.py | Distância KS e PSI categórico |
| report.py | Montagem dos resultados e texto-base sem inventar conclusões |

Latência:

- Usar respostas completas medidas, sem warmup, com duração finita não negativa e versão do coletor compatível.
- Calcular N, mínimo/máximo, mediana, Q1/Q3/IQR e p90/p95/p99 nearest-rank. Identificar convenção dos quartis e separar mediana aritmética de p50 nearest-rank.
- Mostrar população geral e recortes por conjunto/status; timeouts têm duração até falha e contagem separadas. Não apresentar 429 ou 5xx como inferência bem-sucedida.

KS:

- Extrair brightness_mean válido de eventos request, uma observação por imagem canônica, com status=ok da extração e versões compatíveis.
- Calcular a maior diferença absoluta entre ECDFs na união dos valores das duas populações, tratando empates corretamente. Mostrar a curva |F_ref-F_prod| e o ponto de máximo. Explicar que a aula 003 usa luminância por pixel, enquanto aqui se usa brilho médio por imagem.
- Exportar D e n_ref/n_prod. O cálculo da distância pode usar biblioteca padrão; não é necessário introduzir SciPy apenas para fornecer p-valor que o enunciado não exige.

PSI:

- Usar output.dices_count em categorias fixas 0 a 8, com alpha=0,5 adicionado às contagens e renormalização. Explicar PSI como KL(ref||prod)+KL(prod||ref), sem fator 1/2; declarar que a aula 008 usa piso epsilon=1e-6 nas proporções e quantis para outra variável, convenções diferentes das adotadas aqui.
- Incluir zero somente quando a resposta devolver contagem zero; não converter falha técnica/ausência em zero.
- Exportar contagens, proporções, contribuição por categoria, PSI total e ausências. Sem observações válidas, produzir resultado indisponível com motivo.

Condição para avançar: as fórmulas, denominadores, recortes e versões são visíveis nos artefatos; conferências aritméticas manuais dos resultados e leitura dos dados de entrada sustentam o relatório. Sem limiares de drift/SLA inventados nem conclusão de acurácia a partir de KS/PSI.

## 5. Gerar figuras e o relatório breve

Dependência: análise sobre coleta reconciliada.

Criar plots.py no núcleo de monitoramento e um ambiente isolado de análise, com Matplotlib e suas dependências travadas. Não modificar a stack de inferência para executar um gráfico. A necessidade de NumPy adicional deve ser resolvida nesse ambiente, sem atualizar a release científica.

Artefatos:

1. Boxplot e violino das mesmas latências, com ms, N, população, quartis e bandwidth/convenção identificados. Manter os extremos no cálculo e respeitar domínio não negativo. Para série constante ou KDE inviável, apresentar aviso e pontos.
2. ECDF de brilho com D do KS e tamanhos das populações.
3. Frequências de contagem de dados e tabela de contribuições do PSI.
4. results.json e tabelas CSV com versões, parâmetros, contagens de elegibilidade e hashes de origem.
5. RELATORIO_FINAL_MLOPS.md breve: objetivo, dados reais/simulados, ambiente/coleta, números, interpretação dos dois gráficos, KS/PSI e limitações. Usar anexos/tabelas externas para manter o texto curto.

A interpretação precisa responder: qual tempo cobriu 90%, 95% e 99% das respostas observadas; como dispersão/cauda aparecem no boxplot e no violino; quanto as distribuições de brilho e de contagem se separaram; quais falhas e limitações restringem a conclusão. A existência de diferença não prova queda de qualidade, e ausência de diferença não prova ausência de problema.

Condição para avançar: figuras renderizadas e inspecionadas, tabelas e relatório concordam com results.json; o texto descreve os números da coleta nova, sem reutilizar os 20 pedidos históricos como se fossem novos.

## 6. Construir o dashboard Streamlit

Dependência: núcleo e artefatos de análise. A interface usa as mesmas funções e não recalcula com fórmulas próprias.

Destino proposto: dashboard/monitoring.py. Dependências de Streamlit/Matplotlib em ambiente próprio de análise, com manifesto e lock versionados. Resolver versões compatíveis com Python 3.11 e verificar dependências atuais na implementação, sem fixar neste plano versões não verificadas.

A interface deverá permitir escolher uma execução/pacote, exibir suas versões e populações, apresentar p90/p95/p99, boxplot/violino, ECDF/KS e frequências/PSI, mostrar ausências e oferecer download dos resultados. Mensagens claras para arquivo ausente, execução incompleta, esquema desconhecido, versões incompatíveis e amostra insuficiente.

Não disparar HTTP, modificar inputs, remover logs ou repetir carga ao renderizar a página. O painel é uma apresentação de análise e não precisa de hospedagem pública. Expor localmente em 127.0.0.1 é suficiente para demonstração, junto dos arquivos entregues.

Condição para avançar: inspeção manual da execução completa e dos estados de ausência/incompatibilidade confirma funcionamento; números do dashboard correspondem ao JSON e ao relatório. A conclusão do bônus depende de o avaliador aceitar o dashboard apresentado, não de uma promessa no texto.

## 7. Consolidar manual, evidências e navegação para GitHub

Revisão solicitada pelo usuário em 26/11/2026: a entrega será o link do GitHub, com avaliação pelo código e README. Remover o empacotador ZIP e o índice duplicado da raiz; centralizar instruções e resultados no README, referenciando o relatório breve. Preservar os caminhos de evidências e fontes vinculados por hash. Conferir reprodução em uma árvore sem dados/ambientes locais ignorados.

Dependência: etapas anteriores concluídas.

Arquivos a criar/alterar:

- docs/MANUAL_ENTREGA_FINAL_MLOPS.md: pré-requisitos, instalação do ambiente de análise, aquisição dos inputs, preparação, coleta, análise, dashboard, saídas, erros e interpretação.
- docs/reports/monitoring-final/RELATORIO_FINAL_MLOPS.md: relatório breve de resultados reais da execução.
- docs/evidence/monitoring-final/<run-id>/: capturas sanitizadas, manifestos públicos, métricas, tabelas, figuras e hashes. Nunca copiar .env, tokens ou credenciais.
- README.md, docs/README.md e docs/OBSERVABILIDADE.md: apontar para o novo fluxo e distinguir histórico da entrega atual.
- justfile: atalhos para preparar, coletar, analisar e abrir dashboard, depois de as interfaces CLI estarem implementadas.

O manual deverá conter comandos PowerShell completos a partir da raiz do serviço, argumentos, caminhos, saída esperada, códigos de saída, como retomar sem sobrescrever execuções e como parar o serviço preservando volumes. Dependências de análise devem ser instaláveis a partir de manifesto/lock, sem exigir ambiente de treinamento no host para ler o pacote entregue.

Interface CLI do planejamento inicial, preservada abaixo como histórico. Os comandos efetivamente entregues estão no [manual consolidado](../MANUAL_ENTREGA_FINAL_MLOPS.md): preparação em tools/monitoring.py, captura em tools/collection.py, análise em tools/analyze.py, figuras em tools/figures.py, inspeção em tools/dashboard.py. Não usar as propostas históricas de analyze/export em tools/monitoring.py.

- python tools/monitoring.py prepare --config config/monitoring-final.json
- python tools/load.py --manifest <manifesto> --selection all --dataset-id <reference-ou-production> --output <diretorio-novo> --requests 100 --seed 42 --concurrency 1 --warmup 1 --timeout 45 --base-url http://127.0.0.1:25000
- python tools/monitoring.py analyze --reference <run-reference> --production <run-production> --server-log-dir <captura> --output <analise-nova>
- python tools/monitoring.py export --analysis <analise-nova> --output <pacote-novo>
- <python-do-ambiente-de-analise> -m streamlit run dashboard/monitoring.py --server.address 127.0.0.1

As opções --selection e --dataset-id e tools/monitoring.py são propostas deste plano; os comandos não devem ser copiados para o manual final como funcionais antes de implementados e conferidos. Na versão entregue, o manual substituirá todos os caminhos ilustrativos por um exemplo concreto incluído no pacote.

O exportador será parametrizado e não reutilizará o script histórico que fixa 20 pedidos e porta. Capturas antigas em docs/evidence/observability serão preservadas. Atualizar índices e links sem reescrever os relatórios históricos da etapa anterior.

## 8. Conferência final da entrega

Dependência: pacote final materializado. Não criar ou exigir testes.

- Conferir manualmente os dois manifestos, pelo menos 100 imagens únicas por conjunto, hash/proveniência e cobertura de envio.
- Conferir respostas completas, contagens de elegibilidade, suplementações, ausências, duplicatas, falhas e reconciliação. Não ocultar execução incompleta.
- Conferir p90/p95/p99 e explicação, KS de brilho e PSI da contagem com os métodos definidos.
- Abrir dashboard e figuras, conferir legibilidade, unidades, N e correspondência com o relatório/JSON.
- Executar as CLIs documentadas em diretórios novos, sem sobrescrever evidências; realizar análise estática/compilação Python aplicável aos arquivos alterados, no ambiente que estiver disponível.
- Conferir que scripts e análise funcionam a partir do pacote entregue com seus inputs ou procedimento de reconstrução; ler o relatório/dashboard não deve depender da retenção do log ativo.
- Conferir links locais, ausência de segredos, hashes dos artefatos e preservação da release/E2.
- Incluir as referências do professor organizadas no diagnóstico e suas fontes complementares; marcar artigos/apps sem acesso integral e registrar a revisão do código consultado. Não apresentar as faixas didáticas dos exemplos como política validada para RPG.

Condição de conclusão: o avaliador consegue identificar os dois conjuntos, reproduzir os cálculos, examinar respostas e tempos individuais, ler os resultados explicados e visualizar os dois bônus. Registrar o que foi efetivamente executado e eventuais limitações; não afirmar que comandos passaram sem executá-los.

## Ordem recomendada e itens fora do escopo

Sequência: 1 → validação manual → 2 → validação manual → 3 → validação manual → 4 → validação manual → 5 → validação manual → 6 → validação manual → 7 → validação manual → 8 → validação final. Não antecipar etapas nem desenvolver estatísticas antes da aprovação da coleta. Não é necessário trabalho de agentes paralelos.

Prioridade: primeiro dados/cobertura e cálculos obrigatórios; depois figuras e dashboard; por fim manual/pacote e conferência. Planejar os bônus desde o núcleo compartilhado evita duplicação de cálculo, sem deixar os requisitos básicos dependentes de Streamlit.

Fora do escopo: treinar ou trocar modelos, recalibrar confiança, alterar limiares, usar E2 para monitoramento, construir infraestrutura externa de observabilidade, integrar o painel ao React do RPG, implantar monitoramento contínuo com alertas ou alterar histórico/índice Git. Nenhuma exclusão física é necessária.

## 9. Ajustes decorrentes das referências e prontidão

As URLs das aulas 003 e 008 vieram concatenadas e foram separadas; referências, acesso e diferenças metodológicas estão na [seção 12 do diagnóstico](DIAGNOSTICO_ENTREGA_FINAL_MLOPS.md#12-referências-do-professor-e-efeitos-no-desenho). O código público foi consultado na revisão adb560d9d419757549827e7c9471e3965b121ee3.

- O fluxo do painel seguirá a explicação valores/contagens → ECDF ou proporções → diferenças/contribuições → D ou PSI. A referência é fixa; lote, janela e tamanhos ficam visíveis. Acrescentar exemplos de inputs quando redistribuíveis.
- O KS obrigatório permanece no brilho médio por imagem, já logado. A aula usa luminância por pixel: o relatório deve explicitar a adaptação e não anunciar reprodução numérica do exemplo.
- O PSI obrigatório permanece na saída contagem 0–8, com categorias fixas e alpha=0,5; não copiar bins por quantis de médias de luminância nem o tratamento epsilon sem mudar/documentar o protocolo.
- O dashboard não precisa copiar os alertas das aulas. D=0,10 e PSI=0,10/0,50 são cortes didáticos específicos; qualquer exibição deles será rotulada como ilustração, sem tratá-los como SLA, critério de acurácia ou gatilho de retreino. O mínimo de oito imagens dos exemplos não substitui as 100 desta entrega.
- Percentis e quartis terão convenção escrita. Adotar Q1/Q3 por interpolação linear e mediana aritmética, coerentes com a configuração do boxplot; manter p90/p95/p99 nearest-rank e declarar a diferença. Não copiar a inconsistência aritmética identificada no artigo Didática Tech.
- Os exemplos offline das aulas ajudam a apresentar o método, mas não substituem a coleta HTTP real dos 200 inputs da atividade.

### Condição de início

É possível começar a implementar com os dados existentes. Não é necessário buscar 100 imagens externas agora. A interpretação do enunciado admite referência de treino e produção simulada a partir de validação, desde que esta última seja justificada como realista; o uso de val será declarado e não apresentado como evidência inédita de generalização. Mesmo que KS/PSI sejam baixos, a atividade pode estar corretamente realizada.

Permanecem como tarefas iniciais, sem nova decisão obrigatória do usuário: conferir a proveniência e os bytes das 100+100 imagens; verificar adequação visual e diversidade de grupos; congelar seleção/seed/protocolo; conferir serviço/Docker e dependências. A impossibilidade de ler os apps hospedados e o artigo Medium integralmente não impede o trabalho, pois os módulos KS/PSI públicos e as fontes oficiais já estão disponíveis.
