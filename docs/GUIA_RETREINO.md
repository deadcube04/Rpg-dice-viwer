# Guia de retreino — detector, tipo e valor dos dados RPG

Data: 18/11/2026. Estado: proposta para uma nova execução manual.

Este guia prioriza qualidade, aceitando mais tempo de coleta, treinamento e avaliação. Metas de coleta e configurações abaixo são propostas iniciais, não mínimos validados nem resultados demonstrados. Este documento não executa retreino, altera pesos, muda a política de aceite ou implanta modelos.

## 1. Ponto de partida

O sistema tem dois modelos: YOLO26n de classe única die, que localiza dados, e ResNet18 com duas cabeças independentes, que predizem tipo e token da face a partir de recortes individuais.

| Indicador inicial | Resultado |
|---|---:|
| Tempo total em RTX 2060 de 6 GB | 1h24min54s |
| Detector: AP50:95 na validação E1 individual | 79,09% |
| Detector: AP50:95 na avaliação E2 com vários dados | 8,78% |
| Recall espacial E2 com filtro 0,25 | 22,93% |
| Classificador E1: tipo / token / tipo+token | 95,65% / 44,13% / 42,35% |
| Reconhecimento completo E2 por instância | 45/1.747 = 2,58% |
| Cenas E2 inteiramente corretas | 0/360 avaliáveis |
| Aceites automáticos corretos E2 | 2/12 |

AP não é percentual simples de imagens acertadas. E1 e E2 têm distribuições diferentes. A queda sugere investigar a diferença entre treino individual e uso em grupos, mas não prova uma causa única. A leitura do valor já é um gargalo em E1: d20 teve 53/359 tokens corretos.

## 2. Passo a passo

1. [ ] Preservar pesos, receitas, mapas, métricas e tempos da versão inicial.
2. [ ] Definir câmera, distância, luz, superfície e coleções esperadas no uso; incluir suas variações na coleta.
3. [ ] Inventariar cobertura por tipo, token, modalidade, coleção, sessão e quantidade de dados; consultar o Apêndice A.
4. [ ] Coletar novas cenas de 2–8 dados e imagens individuais para fechar lacunas de faces e tipos raros.
5. [ ] Anotar todas as caixas e revisar tipo e face de cada instância; registrar desconhecidos sem adivinhar.
6. [ ] Separar grupos de captura antes de gerar recortes ou aumentos; reservar validação representativa e nova avaliação final independente.
7. [ ] Preparar uma nova versão imutável do dataset com manifesto, mapas, caixas, recortes, suportes e hashes.
8. [ ] Adaptar a preparação para permitir novas cenas em grupo no treino e na validação. O fluxo atual reserva grupos à E2; mudar explicitamente essa regra para o novo dataset.
9. [ ] Conferir visualmente imagens completas e recortes exportados, incluindo tipos raros e casos difíceis.
10. [ ] Registrar uma receita por experiência e selecionar checkpoints somente pela validação.
11. [ ] Comparar detector isolado, classificador em recortes de referência e cascata completa.
12. [ ] Ajustar eventual calibração e política em conjuntos destinados a isso, com pesos fixos.
13. [ ] Congelar o candidato e executar a avaliação final; registrar métricas, erros, limitações e tempos.
14. [ ] Decidir sobre a substituição, empacotar a versão aprovada e preservar a possibilidade de retorno.

O fluxo de expansão e retreino pós-V1 ainda precisa ser adaptado. Não se pressupõe um comando único já implementado para executar todo esse processo.

## 3. Principais imagens a coletar

| Prioridade | Imagens | Variações | Objetivo |
|---|---|---|---|
| Muito alta | Cenas reais com 2, 3, 4, 5, 6, 7 e 8 dados | Misturas de tipos; centro e bordas; tamanhos aparentes diferentes | Aproximar treino e uso; melhorar localização e contagem |
| Muito alta | Faces ausentes ou raras | Cada face em sessões, posições e orientações diferentes | Dar supervisão ao valor e reduzir lacunas |
| Muito alta | d4 e d8 | Coleções variadas; convenção de leitura de d4 documentada | Reforçar tipos frágeis |
| Muito alta | d20 com face legível | Todas as faces; números de um/dois dígitos; vistas oblíquas; indicação de 6/9 | Melhorar a leitura, fraca mesmo em E1 |
| Alta | Dados próximos ou encostados | Pequena separação, contato e sobreposição parcial realista | Reduzir omissões e caixas envolvendo vários dados |
| Alta | Dados pequenos na imagem | Câmera mais distante e enquadramento amplo, preservando o original | Aprender objetos menores |
| Alta | d6 por pontos e por numerais | Todas as faces de cada modalidade, identificadas explicitamente | Cobrir as duas aparências sem presumir equivalência |
| Alta | d10 e d10 de dezenas | Inscrições 0, 00, 10 e demais tokens válidos por coleção | Reduzir confusão de tipo e valor |
| Alta | Materiais e inscrições distintos | Opacos, translúcidos, brilhantes, fontes e contrastes diferentes | Reduzir dependência da aparência de uma coleção |
| Alta | Variações de captura | Luz quente/fria/difusa, sombras, reflexos moderados, câmeras e ângulos distintos | Cobrir condições reais |
| Média | Negativas sem dados | Mesa vazia, moedas, peças e objetos parecidos | Medir e reduzir falsos positivos |
| Média | Qualidade limitada | Desfoque leve, movimento, reflexo ou oclusão que impeçam leitura | Representar limites; marcar valores desconhecidos |

Manter também imagens fáceis, nítidas e bem enquadradas. Uma coleção só de casos extremos não representa o uso normal. Para condições difíceis, procurar tanto exemplos legíveis quanto exemplos com incerteza corretamente anotada.

### Organização da captura

- Usar a tabela tipo+token para escolher as próximas faces.
- Mudar disposição, fundo, luz e sessão entre capturas. Frames quase iguais têm pouca diversidade e devem permanecer no mesmo grupo.
- Evitar associações fixas entre face, cor, fundo ou posição.
- Registrar identificadores de imagem, sessão e coleção; câmera e dado físico quando possível.
- Preservar originais e orientação EXIF; usar caixas nas coordenadas da imagem orientada corretamente.
- Uma foto com seis dados pode fornecer uma cena ao detector e até seis recortes ao classificador. Esses recortes não equivalem a seis capturas independentes.

### Quanto coletar

Não há mínimo validado. Como **meta operacional inicial proposta**, buscar aproximadamente **50–100 instâncias novas legíveis por combinação tipo+token prioritária**, distribuídas por várias sessões e aparências, antes de investir em centenas de repetições das combinações abundantes. Esse intervalo organiza a primeira rodada; não garante qualidade nem substitui a curva de aprendizado.

Nas cenas em grupo, cobrir cada contagem de 2 a 8 em várias sessões e reforçar 5–8 dados, menos representados na E2 atual. Escolher totais depois de inventariar os grupos e reservar suporte para avaliação por contagem. Rever a necessidade de coleta conforme erros e estabilidade da validação, sem consultar continuamente a avaliação final.

## 4. Anotação e partições

### Caixas e rótulos

- Uma caixa por dado, seguindo a convenção de corpo do dataset. Documentar tratamento de oclusões; não misturar caixas da face com caixas do corpo nem envolver vários dados numa só caixa.
- Anotar todos os dados elegíveis da cena. Objetos omitidos podem acabar tratados como fundo durante o treinamento.
- Separar tipo conhecido de valor conhecido. Um número ilegível não impede usar a caixa e o tipo; mascarar a perda de valor.
- Preservar token visual e valor normalizado separadamente. Não fundir 0, 00 e 10 sem respeitar o mapa e a convenção da coleção.
- Documentar leitura de d4 e indicações de 6/9; manter casos ambíguos fora da supervisão de valor até revisão.
- Resolver inconsistências antes da exportação; não reaproveitar automaticamente a quarentena ou a fonte anteriormente excluída.

### Separação

Separar treino, validação, eventual calibração e avaliação final por grupos. Fotos correlacionadas, recortes e versões aumentadas de uma cena ficam na mesma partição. Para medir generalização a coleções ou dados físicos inéditos, reservar coleções ou objetos inteiros.

A E2 atual de 518 cenas permanece congelada para comparação histórica. Como seus resultados já orientam melhorias, reservar também uma nova avaliação final independente. Se a E2 atual entrar no treino em algum ciclo, registrar a mudança de função: ela deixa de ser avaliação independente daquele candidato.

Não quebrar grupos para forçar equilíbrio. Reamostragem e aumentos pertencem somente ao treino. Publicar suportes; validação e avaliação precisam incluir cenas reais com vários dados.

## 5. Preparar os dados para os dois modelos

**Detector:** exportar imagem completa e caixas de classe única die. Tipo e face não são necessários para esse treinamento.

**Classificador:** gerar um recorte por instância, com máscaras independentes de tipo e valor. Hoje são usados margem de 10% por lado, proporção preservada, padding e saída 224×224. Conferir se a margem inclui muitos vizinhos ou deixa o dado pequeno; comparar alternativas sem cortar a face de interesse.

Se experimentar 320×320 ou 384×384, regenerar os recortes a partir dos originais. Ampliar arquivos já reduzidos a 224×224 não recupera detalhe. Versionar o pré-processamento e aplicá-lo também na inferência.

Após estabelecer a referência com caixas anotadas, considerar recortes previstos pelo detector em imagens de treino. Parear com referências, exigir correspondência adequada e revisar vizinhos e truncamento. Não copiar rótulos para recortes vazios, ambíguos ou envolvendo vários dados. Uma alternativa mais rigorosa e custosa é gerar recortes de treino com detectores que não tenham sido ajustados nos próprios grupos em que produzem essas previsões. Nunca usar imagens da avaliação final para gerar exemplos de treino.

## 6. Ajustes propostos para o detector

Começar com a mesma arquitetura e dados melhores. Os valores abaixo são experiências iniciais, a serem traduzidas para o treinador e a versão de biblioteca fixados no projeto.

| Item | Referência atual | Proposta orientada à qualidade |
|---|---|---|
| Dados | E1 individual | Individuais + cenas reais de 2–8 dados; validação com ambos |
| Resolução | 640 | Comparar 640 e 960; considerar 1280 se objetos pequenos limitarem e houver memória |
| Máximo de épocas / paciência | 100 / 15 | Até 200 / 30; não obrigar executar todas as épocas |
| Escala e translação | 0 / 0 | Comparar escala 0,3 e translação 0,1 |
| Rotação | 0 | Comparar variação moderada, por exemplo ±15°, conferindo caixas transformadas |
| Mosaic | 0 | Comparar 0 e 0,5; no braço com mosaic, propor desligamento nas 20 épocas finais |
| Cor | Saturação/brilho 0,1 | Manter moderado inicialmente; conferir realismo das imagens geradas |
| Inicialização | Pesos genéricos pré-treinados | Comparar pesos aprovados e pesos genéricos originais no mesmo novo dataset |
| Seleção | AP50:95 de validação | Manter e acompanhar recall, precisão, contagem e resultados por tamanho/quantidade |

Transformações geométricas e mosaic devem atualizar também as caixas. Mosaic oferece composição artificial, mas não substitui cenas reais de dados encostados. Comparar grupos de ajustes separadamente. Os controles são descritos na [documentação oficial de aumentos do Ultralytics](https://docs.ultralytics.com/guides/yolo-data-augmentation).

Resolução maior custa memória e tempo. O lote 8 antigo pode não caber em 960 ou 1280 na RTX 2060. Registrar um lote viável antes da execução completa; em falta de memória, interromper e gerar nova receita documentada. Manter FP32 na primeira comparação. Precisão mista e acumulação de gradientes são experiências posteriores, com suporte e estabilidade conferidos.

Se dados e resolução não bastarem, comparar YOLO26s como candidato separado. Exige revisar arquitetura, carregamento, serialização, pacote e latência; não basta trocar um nome. A escolha atual YOLO26n foi registrada no projeto e uma troca exige decisão própria.

Não alterar NMS, limites ou regras de inferência por tentativa sem investigar e versionar a mudança. A inferência atual YOLO26 foi configurada sem NMS. Os argumentos de época, paciência e resolução estão descritos no [guia oficial de treinamento](https://docs.ultralytics.com/modes/train); conferir compatibilidade com a versão instalada.

## 7. Ajustes propostos para tipo e valor

| Item | Referência atual | Proposta orientada à qualidade |
|---|---|---|
| Exemplos | Recortes individuais E1 | Acrescentar recortes de grupos com tipo e/ou face revisados |
| Cobertura | Sete combinações ausentes e tipos raros | Fechar lacunas e coletar todas as faces por tipo e modalidade |
| Resolução | 224×224 | Comparar 224 e 320; considerar 384, regenerando dos originais |
| Máximo de épocas | 40 | Até 100; manter fase inicial de 5 épocas de cabeças como referência |
| Paciência após descongelar | 8 | Propor 15, permitindo recuperação após redução da taxa |
| Taxa cabeças / backbone | 0,001 / 0,0001 constantes | Manter referência e comparar redução quando a validação estacionar |
| Scheduler | Constante | Experiência com ReduceLROnPlateau: fator 0,5, paciência de 3–5 avaliações, direção correta da métrica |
| Balanceamento | Perdas de tipo e valor com peso 1 | Comparar amostragem por tipo+token ou pesos moderados de classes, calculados só no treino |
| Seleção | Melhor acerto conjunto tipo+token | Manter critério registrado; acompanhar macro por tipo e suportes |

Reamostragem e pesos extremos simultâneos podem supervalorizar poucos exemplos. Preservar máscaras para desconhecidos. Não atribuir pesos infinitos a classes sem suporte: elas precisam de coleta. O PyTorch oferece [pesos por classe na CrossEntropyLoss](https://docs.pytorch.org/docs/2.14/generated/torch.nn.CrossEntropyLoss.html) e [redução de taxa por estagnação](https://docs.pytorch.org/docs/2.14/generated/torch.optim.lr_scheduler.ReduceLROnPlateau.html); integrar essas opções ao treinador atual pode exigir implementação.

Usar variações moderadas de brilho, contraste, escala e enquadramento que preservem o número. Manter espelhamentos desativados para o classificador e evitar rotações que mudem a interpretação de 6/9 ou d4. Não transferir automaticamente os aumentos do detector aos recortes de valor. Não apagar ou cortar a inscrição mantendo o alvo como se estivesse legível.

Se a leitura continuar fraca com bons recortes, avaliar backbone maior ou abordagem explícita de face/inscrição. Condicionar valores ao tipo é alternativa futura que exige medir propagação de erro e confiança; não mascarar classes inválidas só na inferência e tratar o aumento de score como ganho comprovado.

## 8. Adaptações necessárias no projeto

| Área | Trabalho futuro |
|---|---|
| Preparação | Aceitar novos grupos em treino/validação, preservando separação; exportar caixas e recortes |
| Supervisão | Preservar mapas, tokens, modalidades e máscaras independentes |
| Detector | Registrar aumentos, resolução, lote e limites; conferir suporte na versão fixada |
| Classificador | Se adotados, incorporar scheduler, balanceamento e recortes previstos/perturbados |
| Pré-processamento | Regenerar recortes maiores e propagar a versão para inferência |
| Avaliação | Separar recortes anotados da cascata e incluir novas cenas independentes |
| Distribuição | Empacotar pesos, mapas, transformações e política compatíveis, preservando recuperação |

Essas alterações não foram implementadas por este guia. As referências atuais ficam em config/dataset.yaml, config/detector.yaml, config/classifier.yaml e config/preprocessing.yaml. Criar receitas e saídas novas sem sobrescrever dados e artefatos congelados.

Atualizar bibliotecas é uma variável separada. A documentação online pode diferir do Ultralytics 8.4.173 e PyTorch 2.14.1 registrados no treino; conferir cada opção antes de executar. A consulta ao Context7 falhou nesta elaboração; foram consultadas as fontes oficiais vinculadas.

## 9. Ordem recomendada das experiências

1. Medir modelos iniciais congelados na nova validação para comparar na mesma distribuição.
2. Retreinar detector com novos dados, mantendo arquitetura e receita próximas da referência.
3. Comparar aumentos e, depois, resolução maior, selecionando pela validação.
4. Retreinar classificador com novos recortes, primeiro em 224×224.
5. Comparar balanceamento/scheduler e, depois, maior resolução, observando d20, d4, d8 e modalidades de d6.
6. Comparar quatro combinações: ambos iniciais; detector novo+classificador inicial; detector inicial+classificador novo; ambos novos.
7. Repetir as melhores receitas com três seeds, se houver orçamento, para registrar variabilidade.
8. Avaliar modelos maiores se os erros restantes justificarem.
9. Congelar escolha, transformações e política antes da avaliação final independente.

Mais épocas oferecem oportunidade de melhora; não são uma meta de consumo. Guardar o melhor checkpoint, não necessariamente o último. Registrar dataset, hashes, seed, inicialização, precisão, lote, versões, tempos por fase e parada. O tempo antigo de 1h24min54s não prevê o custo desse conjunto de experiências.

## 10. Como medir a melhoria

### Detector isolado

AP50:95, AP50, precisão e recall com limiar publicado; falsos positivos em negativas; contagem correta e erro absoluto; resultados por quantidade, tamanho e tipo de referência. Embora o detector tenha classe única, seus erros podem ser estratificados pelo tipo anotado.

Inspecionar omissões, duplicatas e caixas envolvendo múltiplos dados. O filtro de candidatos atual é 0,25; o aceite exige detecção de pelo menos 0,95. Reduzir filtro pode elevar recall e falsos positivos: não confundir ajuste de limiar com melhora de aprendizado. Escolher ajustes na validação.

### Classificador isolado

Tipo, token, valor normalizado e tipo+token em recortes de caixas anotadas; denominadores, matrizes de confusão e resultados por tipo, face e modalidade. Isso separa dificuldade de leitura e erro de enquadramento. Reportar também o desempenho em recortes da cascata, pois um detector novo pode passar a retornar objetos mais difíceis.

### Sistema completo

Localização+tipo+valor por instância, cena inteira correta, contagem, precisão entre aceites, cobertura automática correta e intervenção incluindo omissões. Publicar suportes e incerteza quando disponível. API saudável e score alto não demonstram reconhecimento correto.

Não há metas numéricas aprovadas nos documentos atuais. Antes da avaliação final, definir ganhos e regressões aceitáveis para o uso pretendido, principalmente erros aceitos automaticamente e classes raras. Não concluir melhoria só pelo acerto global de tipo ou pela perda de treino.

Se houver calibração, usar dados destinados a isso, com pesos fixos. Não ajustar com rótulos da avaliação final. Na detecção, definir o evento de acerto com sobreposição, pareamento e duplicatas. A política 0,95/0,80/0,80 continua a referência; identificar qualquer mudança separadamente. Comparar latência e memória sob condições equivalentes e distinguir inferência offline de HTTP completo.

## 11. Checklist para encerrar

- [ ] Dados novos revisados, grupos isolados e suportes publicados.
- [ ] Lacunas de cobertura e baixo suporte explicitados.
- [ ] Pesos e dataset iniciais preservados.
- [ ] Checkpoints selecionados por validação com receitas identificadas.
- [ ] Detector e classificador avaliados isoladamente e na cascata.
- [ ] Avaliação final sem ajustes retrospectivos disfarçados de resultado independente.
- [ ] Omissões, aceites incorretos e cenas completas relatados.
- [ ] Tempo por fase, hardware, memória e latência registrados.
- [ ] Decisão de manter ou substituir registrada antes da implantação.
- [ ] Compatibilidade do pacote e recuperação da versão anterior preservadas.

## 12. Referências locais

- [Treinamento e tempos](reports/training/v1-e1-20261117T175200Z/TEMPOS_TREINAMENTO.md).
- [Receitas usadas](evidence/training/v1-e1-20261117T175200Z/run.json).
- [Preparação e limitações](reports/preparation/RELATORIO_ETAPA2.md).
- [Avaliação E2](reports/evaluation/e2-v1-20261117/RELATORIO_E2.md).
- [Aprovação inicial e retreino futuro](evidence/approvals/model-initial-v1-20261117.json).
- [Plano e decisões posteriores](plans/PLANO_IMPLEMENTACAO_V1.md).
- [Tabela original tipo+token](evidence/additional/data/datasets/v1-20261117-7b23477513de/reports/joint_support.csv).

## Apêndice A — amostras atuais por tipo e face/token

Transcrição do CSV congelado inicial, não contagem do futuro dataset. São instâncias com **tipo e token conhecidos conjuntamente**, não todos os exemplos de detecção nem todos os rótulos só de tipo. E2 contém grupos e não deve ser incorporada automaticamente ao treino. Tokens visuais permanecem distintos, incluindo 0, 00 e 10.

| Tipo | Face/token | Treino | Validação | E2 |
|---|---|---:|---:|---:|
| d4 | 1 | 2 | 0 | 2 |
| d4 | 2 | 2 | 0 | 5 |
| d4 | 3 | 1 | 0 | 9 |
| d4 | 4 | 16 | 3 | 4 |
| d6 | 1 | 36 | 0 | 62 |
| d6 | 2 | 53 | 4 | 63 |
| d6 | 3 | 31 | 0 | 67 |
| d6 | 4 | 50 | 2 | 61 |
| d6 | 5 | 18 | 0 | 68 |
| d6 | 6 | 26 | 20 | 65 |
| d8 | 1 | 28 | 0 | 35 |
| d8 | 2 | 0 | 0 | 41 |
| d8 | 3 | 2 | 0 | 40 |
| d8 | 4 | 18 | 4 | 43 |
| d8 | 5 | 0 | 0 | 40 |
| d8 | 6 | 5 | 4 | 23 |
| d8 | 7 | 33 | 2 | 32 |
| d8 | 8 | 45 | 0 | 38 |
| d10 | 1 | 0 | 0 | 22 |
| d10 | 2 | 78 | 1 | 34 |
| d10 | 3 | 69 | 2 | 23 |
| d10 | 4 | 72 | 3 | 38 |
| d10 | 5 | 3 | 3 | 37 |
| d10 | 6 | 83 | 6 | 26 |
| d10 | 7 | 0 | 0 | 23 |
| d10 | 8 | 14 | 0 | 39 |
| d10 | 9 | 41 | 3 | 30 |
| d10 | 10 | 15 | 0 | 14 |
| d10 | 0 | 95 | 43 | 27 |
| d10_tens | 00 | 135 | 4 | 21 |
| d10_tens | 10 | 16 | 1 | 6 |
| d10_tens | 20 | 13 | 0 | 5 |
| d10_tens | 30 | 60 | 65 | 8 |
| d10_tens | 40 | 67 | 67 | 10 |
| d10_tens | 50 | 68 | 70 | 7 |
| d10_tens | 60 | 63 | 78 | 8 |
| d10_tens | 70 | 82 | 55 | 14 |
| d10_tens | 80 | 77 | 64 | 13 |
| d10_tens | 90 | 71 | 68 | 6 |
| d12 | 1 | 0 | 0 | 15 |
| d12 | 2 | 81 | 2 | 21 |
| d12 | 3 | 0 | 0 | 21 |
| d12 | 4 | 8 | 2 | 20 |
| d12 | 5 | 4 | 2 | 24 |
| d12 | 6 | 33 | 3 | 15 |
| d12 | 7 | 2 | 2 | 13 |
| d12 | 8 | 64 | 0 | 24 |
| d12 | 9 | 21 | 0 | 14 |
| d12 | 10 | 0 | 0 | 24 |
| d12 | 11 | 68 | 4 | 15 |
| d12 | 12 | 71 | 8 | 20 |
| d20 | 1 | 125 | 1 | 17 |
| d20 | 2 | 113 | 1 | 19 |
| d20 | 3 | 123 | 1 | 19 |
| d20 | 4 | 17 | 49 | 14 |
| d20 | 5 | 114 | 3 | 22 |
| d20 | 6 | 19 | 56 | 30 |
| d20 | 7 | 113 | 3 | 22 |
| d20 | 8 | 103 | 2 | 22 |
| d20 | 9 | 128 | 2 | 19 |
| d20 | 10 | 111 | 2 | 18 |
| d20 | 11 | 122 | 1 | 15 |
| d20 | 12 | 80 | 0 | 23 |
| d20 | 13 | 120 | 1 | 22 |
| d20 | 14 | 58 | 64 | 19 |
| d20 | 15 | 137 | 1 | 15 |
| d20 | 16 | 53 | 20 | 29 |
| d20 | 17 | 74 | 68 | 18 |
| d20 | 18 | 82 | 62 | 13 |
| d20 | 19 | 110 | 20 | 26 |
| d20 | 20 | 114 | 2 | 30 |

Sem supervisão conjunta no treino: **d8:2, d8:5, d10:1, d10:7, d12:1, d12:3 e d12:10**. A validação inicial não tem suporte conjunto para 22 combinações. D4 tem somente 21 exemplos conjuntos no treino.
