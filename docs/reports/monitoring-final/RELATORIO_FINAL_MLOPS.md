# Relatório breve — monitoramento MLOps do RPG Dice

Data: 26/11/2026. Endpoint: **POST /v1/recognize**. Execução em CPU, release `v1-initial-20261117-r3`.

## Procedimento

Enviamos separadamente 100 imagens efetivamente usadas no treino como referência e outras 100 usadas na validação como produção simulada, sem novas transformações. A seleção com seed 42 cobriu 40 grupos de treino e 33 de validação. A validação representa um replay plausível de cenas de um dado, sem reivindicar tráfego real ou generalização inédita.

A carga foi sequencial, sem retry, com concorrência 1 e um warmup por conjunto excluído da análise. As 200 respostas medidas foram completas e relacionadas aos logs por IDs; houve 98/90 respostas HTTP 200 e 2/10 respostas 404/no_candidates na referência/produção, respectivamente, sem timeouts ou 5xx. Foram mantidos tempos, corpos contratuais, características de entrada e versões. A [coleta preservada](../../evidence/monitoring-final/stage3/validation.json) e os [resultados completos](../../evidence/monitoring-final/stage4/results.json) permitem rastrear as contas.

## Tempo de resposta

Tempos individuais do cliente em milissegundos, até a leitura completa do corpo HTTP, antes do parse. Percentis nearest-rank; quartis por interpolação linear; extremos preservados. Cada coluna contém N=100, incluindo 404 completos.

| Medida (ms) | Referência | Produção simulada |
| --- | ---: | ---: |
| Mediana | 372,60 | 382,49 |
| IQR | 110,59 | 129,24 |
| p90 | 669,41 | 811,40 |
| p95 | 850,10 | 3.454,21 |
| p99 | 3.322,83 | 3.971,89 |

Ao menos 95% das respostas observadas ficaram até 850,10 ms na referência e 3.454,21 ms na produção simulada. A mediana variou menos que a cauda superior. Não há SLA contratual definido; estes são resultados da coleta, não um diagnóstico causal de infraestrutura.

![Boxplot das respostas HTTP](../../evidence/monitoring-final/stage5/latency-boxplot.png)

**Boxplot:** a caixa representa Q1–Q3 e a linha central, a mediana. Os bigodes terminam nas observações dentro de 1,5 IQR; 12 e 16 valores ficaram fora deles. Esses valores continuam nos percentis. O painel completo revela a cauda, enquanto o detalhe até 1.000 ms facilita ler o centro. O recorte é apenas visual.

![Violino das respostas HTTP](../../evidence/monitoring-final/stage5/latency-violin.png)

**Violino:** a maior largura identifica concentração estimada de durações; pontos mostram os valores reais e a linha, a mediana. A KDE gaussiana usa Scott e 512 pontos, entre mínimo e máximo observados. Cada largura máxima é normalizada separadamente: não indica mais pedidos. A concentração central e a cauda alongada reforçam a diferença entre mediana e percentis altos. A forma é suavizada e depende do bandwidth.

## Distribuições de entrada e saída

Para a entrada contínua, comparamos uma média de brilho por imagem pela distância KS: **D=0,28**. Em brilho 0,6799, a ECDF acumula 63 de 100 imagens da referência e 91 de 100 da produção: diferença de 28 pontos percentuais. Não calculamos p-valor por causa da dependência dentro dos grupos. Veja a [figura das ECDFs](../../evidence/monitoring-final/stage5/brightness-ecdf.png).

Para a saída, usamos a contagem detectada em categorias fixas 0–8. O **PSI=0,16523** foi calculado com alpha=0,5 adicionado às contagens, renormalização e log natural. O PSI equivale à soma das duas KL sobre essas proporções positivas. A categoria 0 passou de 2 para 10 respostas e teve a maior contribuição. Zeros são no_candidates válidos; não são ausências. Veja [frequências e contribuições](../../evidence/monitoring-final/stage5/count-psi.png) e o [método detalhado](ETAPA4_ESTATISTICAS.md).

## Limites

KS e PSI descrevem diferenças de distribuição; não medem acurácia ou provam concept drift. As imagens relacionadas não são 100 grupos independentes, e o replay de validação não representa todo o uso com vários dados. A ordem referência→produção e os workloads podem afetar latência. Não foram aplicados limiares universais de alerta, ajuste de confiança ou retreino automático.

## Referências indicadas e técnicas

- Gallindo: [serviço BentoML](https://github.com/lgallindo/bentoML-processamento-imagens/blob/main/service.py), [aula KS](https://github.com/lgallindo/bentoML-processamento-imagens/tree/main/003_ks_drift_alert_streamlit) e [aula PSI](https://github.com/lgallindo/bentoML-processamento-imagens/tree/main/008_psi_drift_alert_streamlit); [app KS](https://ks-drift-alert.streamlit.app/) e [app PSI](https://psi-drift-alert.streamlit.app/).
- [KS biamostral](https://pt.wikipedia.org/wiki/Teste_Kolmogorov-Smirnov#Teste_Kolmogorov-Smirnov_biamostral) e [KL simetrizada](https://en.wikipedia.org/wiki/Kullback%E2%80%93Leibler_divergence#Symmetrised_divergence), Wikipédia.
- [Percentis e quartis](https://didatica.tech/o-que-e-percentil-quartil-e-como-calcular/), Didática Tech; [boxplot](https://blog.betrybe.com/estatistica/boxplot/), Trybe; [violin plot](https://medium.com/@leonardo.leotc/entendendo-o-violin-plot-d6a5c4cc9bcc), Leonardo Cândido.
- Matplotlib 3.11: [bxp](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.bxp.html) e [violinplot](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.violinplot.html). O código público das aulas e as fontes técnicas sustentam a implementação; os apps e o artigo Medium constam como material indicado, sem alegação de consulta integral.
