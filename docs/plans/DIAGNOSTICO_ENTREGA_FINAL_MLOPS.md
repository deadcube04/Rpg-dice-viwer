# Diagnóstico da última entrega de MLOps

Este documento registra o diagnóstico anterior à implementação. Atualização de andamento em 26/11/2026: etapas 1–6 aprovadas; etapa 7 revisada para entrega pelo GitHub, com README como percurso de avaliação. Veja o [resultado da organização](../reports/monitoring-final/ETAPA7_ORGANIZACAO_GITHUB.md) e o [plano atualizado](PLANO_ENTREGA_FINAL_MLOPS.md). As lacunas descritas abaixo pertencem ao levantamento inicial.

Data da análise: 23/11/2026. Estado: levantamento e especificação, antes da implementação.

## 1. Escopo e evidências consultadas

O diretório inicial da conversa é C:/rpg-project, mas o projeto que contém o servidor de ML da entrega é **C:/MLops-dice-viwer/dice-viwer**. Este diagnóstico trata desse serviço Python/BentoML, endpoint **POST /v1/recognize**, e não da API Go do aplicativo RPG. Nenhum código de aplicação foi alterado nesta análise.

Foram lidos os pontos de entrada, manifesto de dependências, configuração do dataset, contratos de reconhecimento, extração de características, instrumentação JSONL, gerador de carga, receitas Just, documentação de observabilidade e capturas entregues. A busca textual em fontes Python atuais de src e tools não encontrou implementação de KS, PSI, p90, violino ou Streamlit. Scripts históricos de runtime foram examinados separadamente. Não foram lidos arquivos .env nem credenciais.

Principais fontes locais, relativas à raiz do serviço:

- [README](../../README.md), [guia de observabilidade](../OBSERVABILIDADE.md) e [justificativa das variáveis](../ENTENDIMENTO_DO_NEGOCIO.md).
- [Gerador de carga](../../src/dice_viewer/recognition/load.py) e [CLI existente](../../tools/load.py).
- [Instrumentação](../../src/dice_viewer/recognition/observability.py), [características de imagem](../../src/dice_viewer/recognition/image_features.py) e [contrato público](../../src/dice_viewer/recognition/contract.py).
- [Evidências anteriores](../evidence/observability/README.md), [resumo final anterior](../evidence/observability/load-final/summary.json) e [construção histórica das evidências](../../runtime/build_observability_evidence.py).
- [Dataset configurado](../../config/dataset.yaml), manifests de splits e imagens preparadas do dataset v1-20261117-7b23477513de.

A análise foi estática, com leitura e conferência dos arquivos. O servidor não foi iniciado, novas requisições não foram enviadas e nenhuma disponibilidade atual de Docker/API foi comprovada. Resultados de execuções anteriores são identificados como históricos. Não foram criados, alterados ou exigidos testes, conforme a skill obrigatória no-tests.

## 2. Tradução do enunciado em critérios de entrega

| Requisito | Critério concreto | Estado encontrado |
| --- | --- | --- |
| Pelo menos 100 pedidos a um endpoint | Uma execução identificada, tempos individuais, warmup separado e pelo menos 100 respostas completas para análise de resposta | Parcial: gerador pronto, captura final com 20 pedidos |
| Relatório estatístico por script | p90, p95, p99, método declarado, amostras e explicação | Parcial: gerador calcula p50/p95/p99; falta p90 e relatório reutilizável |
| Referência com pelo menos 100 entradas | Manifesto fixo e rastreável, imagens compatíveis com treino | Não constituída para esta entrega; há dataset aproveitável |
| Produção com pelo menos 100 entradas | Manifesto separado, justificativa de realismo e origem real/simulada | Não constituída para esta entrega |
| Enviar os dois conjuntos e registrar respostas | Cobrir cada imagem, guardar resposta e relacionar com log | Parcial: carga sorteia com reposição e guarda apenas resumo da resposta |
| Variável contínua de entrada | KS entre referência e produção | Valores já logados, cálculo ausente |
| Variável de saída | KS ou PSI conforme natureza | Valores já logados, cálculo ausente |
| Relatório breve de resultados e manual detalhado | Artefatos finais legíveis, comandos reproduzíveis e limitações | Existem documentos da etapa anterior, não desta análise |
| Dashboard, bônus de 25 pontos | Interface executa ou apresenta análise verificável | Ausente |
| Boxplot e violino, bônus de 25 pontos | Ambos sobre a nova carga, com interpretação | Boxplot histórico existe; violino ausente |
| Bibliografia | Referências fornecidas pelo professor e fontes do método | Links recebidos e incorporados; fontes acessíveis estudadas, limitações de acesso registradas na seção 12 |

O enunciado escreve “PPI” em um trecho, mas descreve Population Stability Index e depois usa PSI. A implementação deverá usar **PSI**, registrando essa interpretação terminológica no relatório.

## 3. O que já está feito e deve ser aproveitado

### Servidor e registro de entrada/saída

O endpoint aceita imagem JPEG/PNG como corpo binário. O contrato devolve identificação, status, resultados por dado, contagem, revisão, versões e tempos. A observabilidade gera eventos request, die e worker_completion, sem gravar bytes da imagem no JSONL. Originais já são persistidos pelo fluxo de inferência no MinIO.

Cada request registra características numéricas da entrada, resumo da saída, códigos HTTP, duração HTTP e informações de versão/device. Eventos die registram tipo, valor, confiança e revisão de cada candidato. worker_completion identifica conclusão tardia e não representa outra requisição.

Brilho e contraste são calculados sobre uma cópia RGB amostrada de maior lado até 256. Brilho é a média de luma normalizada, com pesos 0,299/0,587/0,114. A versão é rgb256-bilinear-bt601-lap4-v1. A ausência de característica é explícita; não equivale a zero.

A instrumentação HTTP atual registra http_observation_version=2. Logs antigos sem esse campo não devem ser combinados silenciosamente com a medida nova. Rotação e retenção já existem; o analisador precisará ler uma captura estável dos segmentos relevantes.

### Carga e tempos

O gerador usa biblioteca padrão, relógio monotônico, seed, concorrência limitada, timeout, warmup separado e ausência de retry. Produz run.json, attempts.jsonl e summary.json. Já há p50, p95 e p99 pelo método nearest-rank.

Há uma diferença a corrigir/documentar: latency_ms é finalizado no finally depois da interpretação do JSON. Portanto, inclui também esse processamento local, embora o guia o descreva como encerrado na leitura da resposta. Para a nova entrega, encerrar o tempo imediatamente ao terminar a leitura do corpo, antes do parse; manter a duração até falha para tentativas interrompidas, em população distinta. Marcar a revisão da medição para não misturá-la ao histórico.

### Evidência histórica conferida

A captura docs/evidence/observability/load-final contém 20 tentativas medidas e um warmup, com 20 respostas HTTP 404/no_candidates, sem falhas de cliente. Recalculando nearest-rank a partir das durações individuais:

| Medida histórica | Valor em ms |
| --- | ---: |
| Média | 159,83 |
| Mediana aritmética | 146,32 |
| p90 | 185,12 |
| p95 | 197,18 |
| p99 | 299,71 |

O p90 acima foi conferido nesta análise; não é campo já produzido pelo resumo existente. Esses valores descrevem apenas a carga anterior com imagens sintéticas pretas/brancas. Não comprovam latência de cenas reais de dados, atendimento ao mínimo de 100 ou ausência de drift. Com N=20, p99 nearest-rank coincide com o máximo.

### Dados disponíveis para formar os conjuntos

O dataset configurado contém 3.846 registros de treino em 40 group_id distintos, 969 de validação em 33 grupos e 518 em E2 em 43 grupos. Foi conferido que treino e validação não compartilham group_id. A existência das imagens preparadas dos primeiros 100 registros de treino e dos primeiros 100 de validação foi verificada; a seleção definitiva ainda exige conferir todos os arquivos escolhidos e seus hashes.

A contagem de registros é maior que a de grupos porque existem imagens relacionadas. Cem imagens não significam cem capturas independentes. A preparação deverá registrar grupos, famílias e duplicatas. Não será possível prometer 100 grupos independentes usando apenas treino ou validação existentes.

## 4. Decisões propostas para a nova entrega

### Conjuntos

Referência: selecionar exatamente 100 imagens únicas efetivamente usadas no treino do modelo servido, a partir do split train aprovado, mantendo diversidade de tipos/cenas, sem escolher pela confiança ou pelo resultado retornado. Usar os mesmos bytes preparados da cena presentes na visão de treino do detector; não usar crops do classificador como se fossem fotografias de produção. Conferir IDs e hashes com a execução v1-e1-20261117T175200Z e registrar composição por grupo/tipo. O detector-data-view.json dessa execução registra 3.846 imagens de treino e 969 de validação, sem E2.

Produção simulada: selecionar exatamente 100 outras imagens únicas efetivamente usadas na validação (split val) dessa execução, sem compartilhamento de grupos ou hashes com a referência. Usar os mesmos bytes preparados de validação, sem aplicar alterações artificiais de brilho, desfoque ou outras transformações nesta coleta. Registrar explicitamente que é **replay de validação como proxy de produção**, e não tráfego novo observado. A revisão visual deverá justificar se os tipos de dados, enquadramentos, fundos e iluminação são compatíveis com fotografias que o endpoint espera receber.

Pela leitura do enunciado, 100 imagens do treino mais 100 da validação são suficientes para o desenho proposto, desde que os dois conjuntos sejam submetidos ao servidor e o proxy de produção seja justificado como realista. O enunciado permite simulação, não exige origem externa nem drift positivo. A validação já foi usada durante o desenvolvimento/seleção do modelo, portanto seu replay não demonstra generalização para dados inéditos. Se a revisão das cenas não sustentar realismo, substituir a população de produção por 100 imagens externas ou novas capturas apropriadas; isso é alternativa condicionada, não pré-requisito atual. Não selecionar entradas depois de observar KS/PSI para fabricar resultado.

Preservar E2, reservado para avaliação científica final. A nova atividade é monitoramento descritivo e não treinamento, ajuste de limiar, seleção de checkpoint ou reavaliação científica do modelo.

### Variáveis principais, uma observação por requisição

| Papel | Campo exato no evento request | Natureza | Método |
| --- | --- | --- | --- |
| Entrada | input.image_features.brightness_mean | Contínua em [0,1] | Distância KS |
| Saída | output.dices_count | Inteira de domínio 0 a 8 | PSI categórico |

A documentação anterior enumera várias variáveis, sem fixar um único par obrigatório. Este par aproveita as escolhas já justificadas e evita agrupar resultados de múltiplos dados como se fossem requisições independentes. Se existir submissão anterior que tenha escolhido outro par explicitamente, deverá ser conferida e o contrato da análise ajustado antes da coleta.

Quantidade de candidatos é uma saída do modelo, não a quantidade verdadeira de dados na cena. Confiança contínua e tipo categórico poderão aparecer como análises complementares, sem substituir o par principal ou selecionar somente candidatos aceitos.

## 5. O que deve ser alterado e como

| Local | Mudança necessária | Motivo |
| --- | --- | --- |
| src/dice_viewer/recognition/load.py | Acrescentar modo de cobertura sem reposição; congelar sequência e registrar identidade do conjunto/run | O sorteio atual não garante enviar cada imagem |
| Mesmo gerador | Corrigir fronteira de latency_ms, registrar revisão do coletor, resposta completa em arquivo próprio e vínculo pela sequence/request_id | Medir resposta HTTP sem parse e comprovar as saídas |
| Mesmo gerador | Acrescentar p90; separar respostas completas, timeouts, erros de transporte e status HTTP | Evitar apresentar duração de timeout como resposta concluída |
| Novo módulo de análise | Ler tentativas, respostas e captura de logs, reconciliar IDs, aplicar elegibilidade por variável e calcular estatísticas | Não há cálculo reutilizável atual |
| Novo preparador de conjuntos | Materializar seleção e manifestos com hashes/proveniência, preservando os bytes de treino/validação | O manifesto de duas imagens sintéticas não é suficiente |
| Novo gerador de relatório/gráficos | Exportar relatório, JSON/CSV, ECDF, distribuição categórica, boxplot e violino | Entregáveis e bônus |
| Novo dashboard Streamlit | Ler os mesmos artefatos e chamar o mesmo núcleo estatístico | Evitar fórmulas divergentes entre script e interface |
| Dependências de análise | Isolar ambiente e lock de análise/UI; não mudar ambiente científico da release | Matplotlib é usado em script histórico, mas não está declarado no manifesto principal; Streamlit e SciPy também não constam nele |
| README, docs/README.md, guia de observabilidade e Just | Incluir novo fluxo, comandos, destinos e distinção entre etapas | A documentação atual diz corretamente que KS/PSI/dashboard ainda são futuros |
| Exportação de evidências | Criar diretório próprio da entrega final e capturar segmentos por janela/IDs | Não sobrescrever capturas da etapa anterior |

O gerador poderá evoluir preservando o comportamento antigo como modo padrão; o modo de cobertura será explícito para esta entrega. Não há necessidade de alterar o contrato público da API ou a extração de características para o par proposto.

As respostas serão persistidas pelo cliente após encerrar o cronômetro, em responses.jsonl, com limite de tamanho e dados do contrato. Preservar também respostas HTTP de erro; marcar JSON inválido/corpo não contratual sem registrar cabeçalhos ou segredos. O request_id permite associar a resposta ao evento do servidor. Erros nativos do framework podem não devolver ID; contabilizar como não reconciliáveis individualmente e usar janela/status apenas para conferência agregada, sem inventar vínculo.

## 6. O que deve ser retirado, substituído ou preservado

Nenhum arquivo precisa ser apagado para atender ao enunciado. As retiradas abaixo são do fluxo principal e da análise nova, com preservação do histórico.

| Item | Tratamento e procedimento |
| --- | --- |
| Imagens pretas/brancas como principal evidência final | Retirar do roteiro principal da nova entrega; manter como demonstração operacional anterior e casos de imagem vazia |
| Captura de 20 pedidos como comprovação do novo mínimo | Substituir a referência no novo relatório por uma coleta com pelo menos 100 respostas medidas; preservar o arquivo antigo |
| Sorteio com reposição para representar um conjunto completo | Substituir no novo fluxo por percurso completo sem reposição; manter opção legada para carga exploratória |
| Trechos Python copiados do Markdown como único analisador | Substituir por CLI reutilizável com manual; manter exemplos antigos identificados como etapa anterior |
| runtime/build_observability_evidence.py como caminho oficial de entrega | Retirar do novo procedimento; criar exportador parametrizado. O script histórico fixa portas/cargas e sua allowlist não inclui http_observation_version, já emitido no log atual |
| Alegações genéricas de “KS/PSI apenas futuros” na documentação de entrada | Atualizar somente quando implementados; não reescrever relatórios históricos como se o cálculo já existisse |
| Warmup, worker_completion e repetição de eventos na amostra principal | Excluir pelos campos de fase/tipo e deduplicar por identidade; registrar quantidades excluídas |
| Timeouts tratados como respostas concluídas | Retirar desse denominador, apresentar contagem e duração até falha separadamente |
| Ausências convertidas em zero ou erro HTTP convertido em contagem de dados | Proibir essa conversão; expor ausência e elegibilidade por variável |

Preservar releases, pesos, aprovação, E2, manifestos científicos, política de revisão, contrato público, retenção, privacidade e os arquivos de teste existentes. Não criar nem ampliar testes. Não remover logs ativos, volumes, imagens ou evidências antigas. Não instalar Prometheus/Grafana, trocar o servidor ou integrar o dashboard ao frontend React: essas mudanças não são necessárias para a atividade.

## 7. Especificação estatística

### Latência

Fonte principal: tempos individuais do cliente, medidos com relógio monotônico do início do envio até a leitura completa do corpo HTTP, antes do parse. Unidade: ms. Excluir warmup; publicar no mínimo N, mínimo, máximo, mediana, Q1, Q3, IQR e p90/p95/p99. Média pode ser incluída como complemento.

Manter nearest-rank para os percentis: ordenar x e usar x[ceil(p*N)-1], com p em (0,1]. Para quartis e mediana, declarar separadamente a convenção adotada, pois a mediana aritmética pode diferir do p50 nearest-rank. A biblioteca NumPy oferece métodos distintos; não aceitar o padrão de interpolação por acidente [R2].

Apresentar população geral de respostas HTTP completas e recortes por conjunto/status. Respostas 404/no_candidates são resultados válidos de domínio, mas devem ser identificadas; 429 e 5xx ficam visíveis em recortes próprios. Falhas de transporte e timeouts não são resposta completa nem latência de sucesso. Não esconder rejeições rápidas em uma métrica vendida como tempo de inferência bem-sucedida.

Obter pelo menos 100 respostas completas medidas por conjunto como objetivo operacional, aproveitando as duas coletas para atender também ao item de latência. Se houver falhas, preservar a execução e realizar coleta suplementar identificada, sem sobrescrever tentativas ou fazer retry oculto. Para drift, cada imagem terá uma única resposta canônica completa, definida pelo protocolo; repetições não aumentam a amostra de imagens únicas.

Explicar p95 como o tempo em que pelo menos 95% da amostra observada respondeu segundo essa convenção. Não estabelecer SLA contratual sem requisito de negócio. Com N=100, o p99 é o 99º valor ordenado e é sensível à cauda; mais pedidos podem aumentar a resolução, mas não tornam imagens repetidas independentes para drift.

### KS de entrada

Usar um valor finito de brightness_mean por request associado ao conjunto, com feature status=ok, mesma feature version, mesmo modelo/device e imagem rastreável. Registrar elegibilidade e ausências mesmo quando a resposta não tiver saída de domínio; a disponibilidade da entrada e da saída tem denominadores próprios.

Calcular D = sup_x |F_ref(x) - F_prod(x)| nas ECDFs, avaliadas na união dos valores observados, inclusive empates. D pertence a [0,1]; zero representa ECDFs iguais, e valores maiores representam maior separação. Exportar D, n_ref, n_prod e gráfico ECDF. O pedido exige a distância, não um p-valor. O núcleo pode calculá-la sem SciPy; a documentação oficial fornece uma referência independente da definição [R1]. Não inferir significância clássica com imagens agrupadas/repetidas como se fossem independentes. Não descrever D como percentual de erros ou queda de acurácia.

### PSI de saída

Categorias fixas: 0,1,2,3,4,5,6,7,8. Usar apenas respostas completas de domínio com contagem presente e válida, incluindo 404/no_candidates com contagem 0 realmente devolvida. Falhas sem output.dices_count são ausências, nunca zero. Valores fora do domínio invalidam o registro e aparecem no relatório de qualidade.

Para cada categoria i, com contagens a_i da referência e b_i da produção, usar suavização aditiva previamente fixada alpha=0,5: p_i=(a_i+alpha)/(N_ref+9*alpha) e q_i=(b_i+alpha)/(N_prod+9*alpha). Calcular PSI = soma_i (q_i-p_i)*ln(q_i/p_i), usando logaritmo natural. Publicar contagens brutas, proporções suavizadas e contribuição de cada categoria. A suavização evita divisão por zero, inclusive categorias ausentes. Não haverá bins numéricos escolhidos a partir da produção.

Se alguma população não tiver observações válidas, o resultado será indisponível, com motivo; não emitir zero artificial. PSI zero representa estabilidade da distribuição observada, não comprovação de qualidade preditiva. Não impor faixas 0,1/0,25 como lei universal; a literatura discute limitações do PSI e do uso de limiares [R3].

### Gráficos e interpretação dos bônus

Boxplot: mostrar mediana, quartis, IQR, whiskers de Tukey a 1,5 IQR e pontos extremos; não remover esses pontos dos percentis. Violino: mostrar densidade estimada, amostra e mediana, com bandwidth informado e eixo sem sugerir duração negativa. Se a amostra for constante ou insuficiente para KDE, apresentar aviso e pontos em vez de quebrar a página ou fabricar densidade [R4].

Usar mesma população e unidade nos dois gráficos; distinguir referência/produção e não misturar CPU e GPU. O texto final deverá explicar assimetria, dispersão e cauda efetivamente observadas, sem antecipar que existirá drift. A largura do violino descreve concentração estimada, não número de requisições por si só.

## 8. Dashboard e entrega reproduzível

Recomenda-se incluir os dois bônus. O dashboard será um aplicativo Streamlit de análise, separado da API e do sistema RPG. Terá seleção de execução, identificação de modelo/device/conjuntos, contagens e ausências, percentis, boxplot/violino, ECDF e KS, tabela/gráfico de PSI e download dos resultados. Exibirá mensagens úteis para arquivo ausente, incompatibilidade de versão e amostra insuficiente. Não executará uma nova carga automaticamente ao renderizar ou mudar um filtro.

Usará o mesmo núcleo estatístico da CLI. Streamlit pode apresentar figuras Matplotlib [R5]. A entrega continuará incluindo scripts e manual para ser reproduzível mesmo sem abrir a interface. Não é necessário hospedar publicamente o painel para o escopo descrito.

O pacote final terá manifestos dos conjuntos, protocolo de replay da validação, tentativas, respostas, captura sanitizada do log, métricas em JSON/CSV, figuras, relatório breve, manual e hashes. Os bytes de imagens incluídos dependem da licença de redistribuição e disponibilidade; se não forem incluídos, o manual deverá explicar como obter ou reconstruir exatamente os inputs. Não alegar reprodução integral apenas com hashes de arquivos inacessíveis.

## 9. Lacunas e decisões ainda condicionadas

- As referências do professor foram fornecidas e organizadas na seção 12. Os exemplos GitHub foram lidos; os apps hospedados e o artigo Medium não puderam ser inspecionados nesta sessão. Essa limitação não impede iniciar a implementação com as fontes e os contratos disponíveis.
- A representatividade de val como produção é limitada: a proposta é uma simulação documentada, não observação do uso real. A revisão visual dos inputs selecionados precede o congelamento do protocolo.
- Há menos de 100 grupos independentes por split. Registrar dependência e dar interpretação descritiva a KS/PSI, sem fabricar independência ou p-valores conclusivos.
- As variáveis principais precisam manter compatibilidade com eventual submissão anterior que não esteja no repositório; o par proposto é suportado pelos logs atuais.
- As dependências adicionais precisam ser resolvidas e travadas no ambiente de análise durante a implementação. Não instalar ou atualizar a stack de inferência por conveniência.
- O serviço de exemplo e os módulos KS/PSI foram recuperados via GitHub API/raw com validação TLS usando certificados do sistema. São referências didáticas; não substituem o contrato local nem obrigam copiar seus cortes ou variáveis.

## 10. Sequência e condição de conclusão

Primeiro congelar protocolo e conjuntos; depois adaptar coleta, coletar e reconciliar; só então calcular, visualizar, interpretar e empacotar. O plano derivado está em [PLANO_ENTREGA_FINAL_MLOPS.md](PLANO_ENTREGA_FINAL_MLOPS.md).

A entrega só estará pronta quando as duas populações tiverem pelo menos 100 entradas únicas submetidas com saídas rastreáveis, houver amostra de pelo menos 100 respostas completas para a análise de latência, p90/p95/p99 e interpretações, KS/PSI com denominadores explícitos, relatório e manual reproduzíveis, e os dois bônus estiverem demonstráveis. Ausência de drift é um resultado possível e não uma falha do trabalho.

## 11. Referências complementares consultadas

Acesso em 23/11/2026. As páginas online podem documentar versões diferentes das dependências atuais; são referência de método, não autorização para atualizar o ambiente científico.

- [R1 — SciPy: ks_2samp, definição da estatística e hipóteses](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html).
- [R2 — NumPy: percentile e métodos de quantis](https://numpy.org/doc/stable/reference/generated/numpy.percentile.html).
- [R3 — Taplin, R.; Hunt, C. (2019). The Population Accuracy Index: A New Measure of Population Stability for Model Monitoring. Risks, 7(2), 53](https://doi.org/10.3390/risks7020053).
- [R4 — Matplotlib: violinplot e bandwidth](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.violinplot.html).
- [R5 — Streamlit: apresentação de figuras Matplotlib](https://docs.streamlit.io/develop/api-reference/charts/st.pyplot).

## 12. Referências do professor e efeitos no desenho

Revisão de 23/11/2026. O segundo endereço recebido concatenava duas URLs; ele foi separado nas pastas 003 e 008 abaixo. Código consultado no repositório público na revisão adb560d9d419757549827e7c9471e3965b121ee3. Foram lidos service.py da raiz, README/app/módulo de comparação/regras de alerta das aulas KS e PSI. Os aplicativos publicados não foram executados localmente.

| Referência recebida | Uso e estado de acesso |
| --- | --- |
| [Serviço BentoML de exemplo](https://github.com/lgallindo/bentoML-processamento-imagens/blob/main/service.py) | Fonte lido: expõe blur, grayscale e resize; confirma o sentido de endpoint no enunciado. Manter /v1/recognize no projeto local |
| [Aula 003 — KS e Streamlit](https://github.com/lgallindo/bentoML-processamento-imagens/tree/main/003_ks_drift_alert_streamlit) | Fonte e documentação lidos: histograma, CDF e diferença máxima; inspiração para explicar o cálculo no painel |
| [Aula 008 — PSI e Streamlit](https://github.com/lgallindo/bentoML-processamento-imagens/tree/main/008_psi_drift_alert_streamlit) | Fonte e documentação lidos: massas, suavização e contribuição por faixa/categoria |
| [App KS](https://ks-drift-alert.streamlit.app/) e [app PSI](https://psi-drift-alert.streamlit.app/) | Endereços recebidos e registrados; acesso pelo navegador de pesquisa indisponível nesta sessão. O comportamento foi estudado pelo código público |
| [KS biamostral — Wikipédia](https://pt.wikipedia.org/wiki/Teste_Kolmogorov-Smirnov#Teste_Kolmogorov-Smirnov_biamostral) | Texto consultado; referência conceitual para distinguir uma amostra versus distribuição teórica e duas amostras |
| [KL simetrizada — Wikipédia](https://en.wikipedia.org/wiki/Kullback%E2%80%93Leibler_divergence#Symmetrised_divergence) | Texto consultado; incluir no relatório a relação PSI = KL(p||q) + KL(q||p) para as mesmas proporções positivas |
| [Percentis e quartis — Didática Tech](https://didatica.tech/o-que-e-percentil-quartil-e-como-calcular/) | Texto consultado; apoio à explicação. O exemplo contém inconsistência: calcula (17+25)/2=21 e depois escreve Q1=25. Não reproduzir esse erro |
| [Boxplot — Trybe](https://blog.betrybe.com/estatistica/boxplot/) | Texto consultado; explicar caixa, quartis e extremos. No nosso gráfico, whiskers serão os valores observados mais extremos dentro de 1,5 IQR, não necessariamente mínimo/máximo globais |
| [Violin plot — Leonardo Cândido](https://medium.com/@leonardo.leotc/entendendo-o-violin-plot-d6a5c4cc9bcc) | Link registrado; leitura integral impedida por robots.txt. Usar documentação oficial de Matplotlib para a definição implementada até poder consultar o artigo |

### Adaptações explícitas em relação às aulas

A aula KS usa distribuição de luminância por pixel; aqui o requisito principal usa o brilho médio por imagem já escolhido na instrumentação. São variáveis distintas e podem produzir resultados diferentes. Manter uma observação por imagem, ECDF exata sobre os valores e D visível, com gráfico de |F_ref-F_prod| destacando o máximo. Não afirmar que esse cálculo reproduz o KS por pixel da aula. A divergência de unidade fica explicada, sem acrescentar histograma de pixels ao servidor apenas para copiar a demonstração.

A aula PSI compara principalmente médias de luminância agrupadas em quantis. Aqui a saída é contagem 0–8, portanto as categorias são fixas e dispensam quantis. A fórmula de divergência é a mesma, mas a aula aplica piso epsilon=1e-6 nas proporções; este plano mantém suavização aditiva alpha=0,5 nas contagens com renormalização. Registrar a diferença e os valores efetivamente usados. Não esperar igualdade de números entre convenções diferentes. PSI corresponde à soma das duas KL sobre as mesmas proporções positivas; não usar a média nem substituir por Jensen–Shannon.

Os cortes didáticos lidos são D=0,10 na aula KS e PSI=0,10/0,50 na aula PSI; o mínimo de oito imagens dos exemplos não substitui as 100 entradas por conjunto desta atividade. Esses cortes não são política validada para dados de RPG. O painel local mostrará a estatística e o tamanho da amostra; uma eventual faixa didática deve ser identificada como ilustrativa e definida antes de observar o resultado, sem retreino ou alerta automático obrigatório.

Para o dashboard, incluir a explicação progressiva: valores/contagens → ECDF ou proporções → diferença/contribuições → resultado. Mostrar a referência fixa e o lote selecionado, período/IDs da coleta e exemplos de imagens quando redistribuíveis. As aulas usam lotes offline para demonstração; a entrega exigida aqui continua dependendo de enviar os 200 inputs ao endpoint e guardar as respostas.

## 13. Prontidão para começar

Há informação suficiente para iniciar a implementação; buscar imagens externas não é bloqueador atual. A primeira etapa deverá conferir os 100 IDs/hashes de cada conjunto contra os artefatos da execução treinada/validada e sua adequação visual, além de congelar seed e seleção. Confirmar Docker/API e resolver as dependências da análise são tarefas iniciais de implementação, não decisões de negócio pendentes. O par brilho/contagem e os dois bônus já estão especificados; conferir eventual submissão anterior se ela estiver disponível, sem pressupor um documento ausente.
