# RPG Dice — entrega final de MLOps

Serviço de reconhecimento de dados físicos de RPG em imagens, com análise de **tempo de resposta**, **drift de entrada** e **estabilidade da saída** do endpoint `POST /v1/recognize`.

Esta entrega contém código Python, uma coleta HTTP real com **100 imagens de referência e outras 100 de produção simulada**, tempos individuais, respostas, estatísticas, figuras e dashboard Streamlit. O [relatório breve](docs/reports/monitoring-final/RELATORIO_FINAL_MLOPS.md) explica o procedimento, os resultados e suas limitações. O [manual detalhado](docs/MANUAL_ENTREGA_FINAL_MLOPS.md) documenta os argumentos, saídas e a reprodução de uma nova coleta.

## 1. Clonar e conferir os resultados

Pré-requisito para os cálculos: **Python 3.11**. Docker e bibliotecas de treinamento não são necessários para analisar a coleta preservada.

```powershell
git clone https://github.com/deadcube04/Rpg-dice-viwer.git
Set-Location Rpg-dice-viwer
python --version
python tools/collection.py verify --directory docs/evidence/monitoring-final/stage3
python tools/analyze.py verify --collection docs/evidence/monitoring-final/stage3 --directory docs/evidence/monitoring-final/stage4
```

Espere `status: ok`, 200 observações, dois warmups excluídos, `deterministic_recalculation_matches: true` e `implementation_matches_manifest: true` na análise. O verificador relaciona tentativas, respostas e logs por IDs, confere hashes e reproduz os cálculos. Não consulta a API nem lê imagens externas ao clone.

Para gerar novamente os resultados, preservando os originais:

```powershell
$analysisRun = "runtime/avaliacao-$(Get-Date -Format yyyyMMdd-HHmmss)"
python tools/analyze.py run --collection docs/evidence/monitoring-final/stage3 --output "$analysisRun/analysis"
python tools/analyze.py verify --collection docs/evidence/monitoring-final/stage3 --directory "$analysisRun/analysis"
```

Os destinos precisam ser novos. Os scripts usam somente a biblioteca padrão nesta etapa.

## 2. Resultados e interpretação

Os tempos são medidos no cliente, do envio até a leitura completa do corpo HTTP, antes do parse JSON. Cada conjunto possui 100 respostas medidas; warmups ficam separados. Os percentis incluem respostas HTTP completas 200 e 404, com todos os extremos preservados.

| Medida | Referência / treino | Produção simulada / validação |
| --- | ---: | ---: |
| Imagens medidas únicas | 100 | 100 |
| Grupos representados | 40 | 33 |
| HTTP 200 | 98 | 90 |
| HTTP 404 / `no_candidates` | 2 | 10 |
| Mediana (ms) | 372,60 | 382,49 |
| p90 (ms) | 669,41 | 811,40 |
| p95 (ms) | 850,10 | 3.454,21 |
| p99 (ms) | 3.322,83 | 3.971,89 |

Ao menos 95% das respostas observadas ficaram até 850,10 ms na referência e 3.454,21 ms na produção simulada. A mediana variou menos que a cauda superior. Esses valores descrevem a rodada, sem isolar a causa das diferenças ou estabelecer um SLA.

| Variável monitorada | Método | Resultado |
| --- | --- | ---: |
| Entrada: brilho médio normalizado por imagem, contínuo | Distância KS entre ECDFs | **0,28** |
| Saída: quantidade predita de dados, categorias 0–8 | PSI com alpha 0,5 | **0,1652327448** |

O KS atinge a diferença máxima em brilho **0,67993397**, com **63% versus 91%** das imagens acumuladas. No PSI, a categoria zero passa de 2 para 10 imagens e tem a maior contribuição. `no_candidates` com contagem zero é saída válida; ausência não vira zero. Não houve timeout, falha de cliente ou HTTP 5xx na coleta definitiva.

Convenções: percentis **nearest-rank** (`ceil(p × N)`), quartis por interpolação linear e mediana aritmética. KS usa uma média por imagem, incluindo empates. PSI usa categorias fixas 0–8, adiciona 0,5 a cada contagem, renormaliza e soma as duas divergências KL direcionais com log natural, sem fator 1/2. Os [resultados completos](docs/evidence/monitoring-final/stage4/results.json) preservam denominadores e métodos.

### Boxplot e violino

![Boxplot dos tempos de resposta](docs/evidence/monitoring-final/stage5/latency-boxplot.png)

A caixa representa Q1–Q3 e a linha central, a mediana. Os bigodes terminam nas observações dentro das cercas de 1,5 IQR. Há 12 valores fora das cercas na referência e 16 na produção; todos permanecem nos percentis. O losango marca p95. O painel completo mostra os extremos; o painel até 1.000 ms facilita ler o centro da distribuição.

![Violino dos tempos de resposta](docs/evidence/monitoring-final/stage5/latency-violin.png)

O violino mostra concentração estimada por KDE gaussiana, com Scott e 512 pontos de avaliação, entre mínimo e máximo observados. Pontos representam durações reais; a linha marca a mediana. A largura é normalizada por conjunto e não representa volume de pedidos. A cauda superior e a concentração central aparecem juntas; o recorte de 0–1.000 ms é apenas visual.

## 3. Executar o dashboard Streamlit

Use **uv 0.12.23** e Python 3.11. Se uv não estiver disponível, instale a versão usada pela entrega:

```powershell
python -m pip install uv==0.12.23
uv sync --project dashboard --locked --system-certs
dashboard\.venv\Scripts\python.exe tools/dashboard.py
dashboard\.venv\Scripts\python.exe -m streamlit run dashboard/monitoring.py --server.address 127.0.0.1 --server.port 8501
```

Abra **<http://127.0.0.1:8501>**. O painel inclui:

- **Latência:** p90/p95/p99, boxplot, violino e recortes por status.
- **Entrada · KS:** ECDFs do brilho e diferença máxima.
- **Saída · PSI:** frequências, proporções e contribuição por categoria.
- **Populações e versões:** elegibilidade, ausências, hashes e versões.
- **Downloads:** os mesmos JSON/CSV da análise preservada, inclusive tempos individuais.

O pacote “Entrega final · treino e validação” já vem selecionado. A navegação não chama o servidor de inferência. Use Ctrl+C para encerrar; se a porta estiver ocupada, use `--server.port 8502` e a URL correspondente. A primeira instalação baixa dependências; a análise funciona localmente após a instalação. O ambiente `dashboard/.venv` fica separado da inferência.

## 4. Reproduzir as figuras

As imagens prontas estão em [PNG e SVG](docs/evidence/monitoring-final/stage5). Para verificar seus hashes, geometria e relatório:

```powershell
uv sync --project analysis --locked --system-certs
analysis\.venv\Scripts\python.exe tools/figures.py verify --collection docs/evidence/monitoring-final/stage3 --analysis docs/evidence/monitoring-final/stage4 --directory docs/evidence/monitoring-final/stage5
```

Espere quatro figuras, oito imagens verificadas e correspondência de geometria e relatório com a análise. Matplotlib, NumPy, Pillow e suas dependências estão travados em `analysis/uv.lock`. Para exportar novamente em destinos novos:

```powershell
$figuresRun = "runtime/figuras-$(Get-Date -Format yyyyMMdd-HHmmss)"
analysis\.venv\Scripts\python.exe tools/figures.py run --collection docs/evidence/monitoring-final/stage3 --analysis docs/evidence/monitoring-final/stage4 --output "$figuresRun/images" --report "$figuresRun/relatorio.md" --report-date 2026-11-26
```

`--report-date` é a data da publicação no formato ISO. Esses comandos não alteram os artefatos de inferência.

## 5. Conferir as evidências e o código

| Item de avaliação | Arquivo ou diretório |
| --- | --- |
| Relatório breve e referências bibliográficas | [RELATORIO_FINAL_MLOPS.md](docs/reports/monitoring-final/RELATORIO_FINAL_MLOPS.md) |
| 100 inputs de treino identificados | [Manifesto da referência](docs/evidence/monitoring-final/stage3/datasets/reference.json) |
| 100 inputs de validação identificados | [Manifesto da produção simulada](docs/evidence/monitoring-final/stage3/datasets/production.json) |
| Respostas e tempos de cada pedido | [Referência](docs/evidence/monitoring-final/stage3/reference) e [produção](docs/evidence/monitoring-final/stage3/production) |
| Log do servidor e reconciliação | [Log preservado](docs/evidence/monitoring-final/stage3/server/segment-002.jsonl) e [reconciliação](docs/evidence/monitoring-final/stage3/validation.json) |
| Tempos individuais e métricas | [observations.csv](docs/evidence/monitoring-final/stage4/observations.csv) e [results.json](docs/evidence/monitoring-final/stage4/results.json) |
| Preparação e registro de carga | [datasets.py](src/dice_viewer/monitoring/datasets.py) e [load.py](src/dice_viewer/recognition/load.py) |
| Reconciliação das respostas | [collection.py](src/dice_viewer/monitoring/collection.py) |
| Percentis e estatísticas descritivas | [latency.py](src/dice_viewer/monitoring/latency.py) |
| KS e PSI | [drift.py](src/dice_viewer/monitoring/drift.py) |
| Núcleo compartilhado e exportação | [report.py](src/dice_viewer/monitoring/report.py) |
| Figuras e relatório | [plots.py](src/dice_viewer/monitoring/plots.py) e [publication.py](src/dice_viewer/monitoring/publication.py) |
| Dashboard | [monitoring.py](dashboard/monitoring.py) e [carregador](src/dice_viewer/monitoring/dashboard.py) |
| Manual de todos os scripts | [MANUAL_ENTREGA_FINAL_MLOPS.md](docs/MANUAL_ENTREGA_FINAL_MLOPS.md) |

O dashboard e as CLIs reutilizam o mesmo núcleo de cálculo. Campos de aprovação nas evidências registram o estado histórico da captura; não são falhas na conferência técnica.

## 6. Executar o servidor e enviar uma imagem

Para inferência ao vivo, é necessário **Docker com containers Linux/amd64**, Docker Compose com suporte a `--wait` e Python 3.11 no host. O modelo aprovado é restaurado das partes presentes em [models/v1-initial-20261117-r3](models/v1-initial-20261117-r3), com conferência de hashes. A primeira subida baixa imagens/dependências e constrói o serviço em CPU.

```powershell
docker version
python tools/observe.py run --project dice-observability --port 25000
curl.exe --fail --silent --show-error http://127.0.0.1:25000/readyz
curl.exe --silent --show-error --include --max-time 45 -X POST http://127.0.0.1:25000/v1/recognize -H "Content-Type: image/png" --data-binary "@docs/evidence/observability/inputs/black.png"
```

Espere readiness HTTP 200. A imagem preta sintética devolve **404/no_candidates**, uma resposta válida do domínio. Essa chamada demonstra a API e não faz parte da coleta definitiva. Para uma foto própria, substitua o arquivo e use `image/jpeg` se for JPEG.

Os logs ativos ficam em `logs/recognition/dice-observability`, e os segmentos preservados da avaliação ficam em `docs/evidence/monitoring-final/stage3/server`. `GET /metrics` expõe métricas Prometheus; não confunda seus segundos com os milissegundos da análise do cliente.

```powershell
python tools/observe.py status --project dice-observability
python tools/observe.py stop --project dice-observability
```

A parada preserva volumes e logs. Use `tools/observe.py run` novamente para retomar. O [manual](docs/MANUAL_ENTREGA_FINAL_MLOPS.md#7-nova-coleta-http-e-preservação-das-respostas) fornece o procedimento completo de coleta de 100+100, com metadados prévios, planos, warmups e captura dos logs.

## 7. Dados, limitações e organização

Referência: 100 imagens efetivamente usadas no treino. Produção simulada: outras 100 usadas na validação, com os mesmos bytes preparados e sem transformações adicionais. A seleção foi congelada antes da coleta, usa seed 42 e não compartilha IDs, grupos ou hashes entre os conjuntos. O split E2 permaneceu reservado.

Os metadados necessários para reproduzir as estatísticas estão na árvore de entrega. As imagens originais e a visão completa do treinamento permanecem em artefatos locais ignorados; portanto, **o clone reproduz os cálculos e o dashboard, mas uma nova coleta desses mesmos 200 inputs exige obter os originais**, conforme o [manual](docs/MANUAL_ENTREGA_FINAL_MLOPS.md#6-inputs-originais-e-preparação). A inferência com imagem própria funciona com o modelo fornecido.

O replay de validação é uma simulação de cenas de um dado, com imagens relacionadas por grupo. Não equivale a tráfego inédito nem representa todos os cenários com vários dados. KS e PSI descrevem diferenças de distribuição e não demonstram perda de acurácia ou concept drift. Não há retreino ou alerta automático.

```text
src/dice_viewer/monitoring/       cálculo, reconciliação e exportação
tools/                          comandos Python
analysis/                       ambiente isolado das figuras
dashboard/                      painel e ambiente Streamlit
docs/evidence/monitoring-final/  inputs identificados, respostas e resultados
docs/reports/monitoring-final/   relatório e registros das etapas
models/                         dump aprovado para restaurar a inferência
runtime/                        saídas locais geradas, fora do Git
```

O [índice de documentação](docs/README.md) separa a entrega final do histórico de observabilidade e do treinamento. Just é opcional: `just --list` apresenta atalhos equivalentes aos comandos Python. Credenciais, ambientes, dados de treinamento e saídas temporárias ficam fora do percurso de avaliação.
