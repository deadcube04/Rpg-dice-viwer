# Manual da entrega final de MLOps

Este manual acompanha o [relatório breve](reports/monitoring-final/RELATORIO_FINAL_MLOPS.md). Todos os comandos são PowerShell e partem da raiz do clone do GitHub, onde está o README. O percurso de avaliação começa no [README](../README.md).

## 1. Pré-requisitos e escolha do fluxo

| Objetivo | Recursos necessários |
| --- | --- |
| Ler relatório, tabelas e PNG/SVG | Arquivos entregues e visualizador/editor |
| Recalcular as estatísticas | Clone do repositório e Python 3.11; somente biblioteca padrão |
| Gerar figuras | Python 3.11 e ambiente isolado `analysis/.venv` |
| Abrir o dashboard | Python 3.11 e ambiente isolado `dashboard/.venv` |
| Enviar novos pedidos ao endpoint | Repositório completo, modelo aprovado, Docker/Compose e imagens locais |
| Refazer a seleção dos inputs | Dataset e visão de treino/validação originais, além do repositório completo |

Confira os programas:

```powershell
python --version
uv --version
```

Foram usados CPython 3.11.9 e uv 0.12.23. Os projetos `analysis` e `dashboard` exigem Python 3.11 e uv 0.12.23; obtenha os programas de seus distribuidores oficiais se faltarem. Instale os ambientes pelas versões travadas:

```powershell
uv sync --project analysis --locked --system-certs
uv sync --project dashboard --locked --system-certs
```

A primeira sincronização precisa baixar dependências. Depois de instaladas, os fluxos de consulta não precisam da API de inferência. Os ambientes ficam separados da inferência e não exigem PyTorch. Matplotlib 3.11.2, NumPy 2.4.6 e Pillow 12.3.0 renderizam figuras; Streamlit 1.67.0 apresenta o painel. Dependências transitivas constam nos dois arquivos `uv.lock`. `--locked` impede atualizar os locks durante a instalação.

## 2. Arquivos entregues

| Local | Conteúdo |
| --- | --- |
| `docs/evidence/monitoring-final/stage3` | Coleta definitiva: 23 arquivos e manifesto, com tentativas, respostas, logs, protocolo e reconciliação |
| `docs/evidence/monitoring-final/stage4` | Seis artefatos e manifesto: resultados, observações individuais e tabelas estatísticas |
| `docs/evidence/monitoring-final/stage5` | Quatro figuras em PNG/SVG, geometria e manifesto; o relatório também é vinculado por hash |
| `docs/evidence/monitoring-final/stage6` | Registro técnico do dashboard e hashes de sua implementação |
| `src/dice_viewer/monitoring` | Preparação, reconciliação, cálculo, exportação de figuras e leitura do painel |
| `tools` | Entradas CLI dos scripts |
| `dashboard` | Interface, descritor do pacote, dependências e lock |

As prévias da etapa 2 são históricas e não entram nas 200 observações da coleta definitiva. Os campos `manual_validation: pending` e `stage5_authorized: false` nos artefatos estatísticos preservam o momento da captura; as aprovações posteriores ficam no [plano](plans/PLANO_ENTREGA_FINAL_MLOPS.md). Não edite evidências congeladas para marcar aprovação.

## 3. Conferir e recalcular as estatísticas

Estes comandos funcionam sem Docker, inputs originais ou log ativo:

```powershell
python tools/collection.py verify --directory docs/evidence/monitoring-final/stage3
python tools/analyze.py verify --collection docs/evidence/monitoring-final/stage3 --directory docs/evidence/monitoring-final/stage4
```

Espere `status: ok`, 100 tentativas medidas reconciliadas por conjunto e, na análise, `observations: 200`, `warmup_excluded: 2`, `deterministic_recalculation_matches: true` e `implementation_matches_manifest: true`.

Para exportar novamente, use uma pasta nova:

```powershell
$monitoringRun = "runtime/manual-$(Get-Date -Format yyyyMMdd-HHmmss)"
python tools/analyze.py run --collection docs/evidence/monitoring-final/stage3 --output "$monitoringRun/analysis"
```

Serão gerados `results.json`, `observations.jsonl`, `observations.csv`, `latency.csv`, `ecdf.csv`, `psi.csv` e `manifest.json`. `observations.csv` mantém um tempo por imagem medida, IDs e motivos de elegibilidade. `latency.csv` contém estatísticas gerais e recortes por status HTTP/domínio. Nenhum `run` sobrescreve o destino existente.

## 4. Figuras e relatório breve

Confira os artefatos entregues:

```powershell
analysis\.venv\Scripts\python.exe tools/figures.py verify --collection docs/evidence/monitoring-final/stage3 --analysis docs/evidence/monitoring-final/stage4 --directory docs/evidence/monitoring-final/stage5
```

Espere `status: ok`, `figures: 4`, `images_verified: 8`, `frozen_files_verified: 9` e correspondências de relatório, geometria, ambiente e implementação iguais a `true`.

Para gerar figuras e texto em novos destinos, mantendo a data de publicação do relatório original:

```powershell
$figureRun = "runtime/figures-$(Get-Date -Format yyyyMMdd-HHmmss)"
analysis\.venv\Scripts\python.exe tools/figures.py run --collection docs/evidence/monitoring-final/stage3 --analysis docs/evidence/monitoring-final/stage4 --output "$figureRun/images" --report "$figureRun/relatorio.md" --report-date 2026-11-26
```

`--report-date` aceita uma data ISO `YYYY-MM-DD`; para uma nova publicação, informe sua data. As quatro figuras são boxplot, violino, ECDF/KS e frequências/contribuições PSI. O PNG usa 220 dpi; SVG permite ampliar sem perda de resolução. Abra o Markdown com preview para visualizar as imagens por links relativos. Os destinos da figura e do relatório devem ser novos e ficam fora das evidências de origem.

## 5. Dashboard e downloads

Confira o descritor padrão e abra o painel:

```powershell
dashboard\.venv\Scripts\python.exe tools/dashboard.py
dashboard\.venv\Scripts\python.exe -m streamlit run dashboard/monitoring.py --server.address 127.0.0.1 --server.port 8501
```

A CLI deve retornar `status: ok`, 200 observações e seis nomes em `download_files`. Abra <http://127.0.0.1:8501>. As seções são Latência, Entrada · KS, Saída · PSI, Populações e versões e Downloads. A interface permite alternar boxplot/violino, consultar elegibilidade e obter JSON/CSV individuais ou os seis arquivos em ZIP. Esses downloads têm os mesmos bytes da análise preservada. A renderização não dispara inferência nem modifica logs.

Use Ctrl+C no terminal para parar. Se 8501 estiver ocupada, use a instância existente ou substitua o argumento por `--server.port 8502` e abra a URL correspondente. A configuração limita a escuta a 127.0.0.1 e desativa estatísticas de uso.

Para consultar outra execução reconciliada, crie um descritor JSON dentro do repositório, por exemplo `runtime/minha-coleta/pacote.json`:

```json
{
  "schema_version": 1,
  "kind": "monitoring-dashboard-package",
  "collection": "runtime/minha-coleta/capture",
  "analysis": "runtime/minha-coleta/analysis"
}
```

Os caminhos são relativos à raiz do projeto. Na barra lateral, selecione “Outro pacote local”, informe o caminho desse descritor e clique em “Abrir pacote”. A coleta e a análise precisam usar o protocolo atual e ter pelo menos 100 observações elegíveis por variável e conjunto. Selecione o descritor, não `results.json`. Também é possível conferir sua leitura com:

```powershell
dashboard\.venv\Scripts\python.exe tools/dashboard.py --package runtime/minha-coleta/pacote.json
```

O comando só será aplicável após essa execução e seu descritor existirem. O [descritor incluído na entrega](../dashboard/packages/final-v1.json) já aponta para os artefatos disponíveis e não exige criar outro arquivo.

## 6. Inputs originais e preparação

A consulta aos cálculos e ao dashboard funciona com os arquivos do clone. Para uma nova coleta dos mesmos inputs, também são necessários os **200 PNGs e os artefatos de proveniência locais**, que permanecem ignorados pelo Git. Os pesos da inferência são restauráveis das partes versionadas em `models`, conforme o guia de execução. Os metadados e hashes dos inputs estão preservados em `docs/evidence/monitoring-final/stage3/datasets`.

No ambiente original, os inputs congelados ficam em `data/monitoring/final-v1/inputs/reference` e `inputs/production`, com 100 PNGs em cada conjunto. Os manifestos executáveis são `data/monitoring/final-v1/reference-load.json` e `production-load.json`. Não envie pedidos usando as cópias desses manifestos em `docs/evidence`: os caminhos das imagens são relativos ao diretório original de dados.

A seleção cruza o dataset `data/datasets/v1-20261117-7b23477513de`, seus splits train/val, a visão `reports/training/v1-e1-20261117T175200Z/detector-data`, os registros de aprovação e a release `v1-initial-20261117-r3`. Os oito arquivos de proveniência e hashes esperados constam em `config/monitoring-final.json`. Para repetir em outro host, obtenha esses artefatos originais do mantenedor do projeto e preserve os caminhos/hashes; baixar imagens diferentes não reproduz os bytes efetivamente usados no treino.

Se o conjunto congelado já existe, confira-o:

```powershell
analysis\.venv\Scripts\python.exe tools/monitoring.py verify --directory data/monitoring/final-v1
```

Espere 100+100 imagens, interseções zero, seleção reproduzida e 411 arquivos conferidos, além do próprio índice. Se o destino ainda não existe e todas as fontes estão disponíveis:

```powershell
analysis\.venv\Scripts\python.exe tools/monitoring.py prepare --config config/monitoring-final.json
Start-Process data/monitoring/final-v1/review.html
```

O preparador requer Pillow, não baixa fontes e recusa proveniência ausente ou alterada. A galeria permite validar os inputs antes de enviar nova carga. A seleção usa seed 42, 40 grupos de treino e 33 de validação, preserva os bytes preparados e não usa E2.

Os créditos e declarações de licença das fontes constam do protocolo e da [documentação de proveniência](plans/ARQUITETURA_V1_RECONHECIMENTO_DADOS_RPG.md#1115-proveniência-e-licenças-declaradas). A documentação original registra CC BY 4.0 para fontes Roboflow e CC BY-SA 4.0 provisória para outras fontes. O repositório preserva esses registros e não atribui uma nova licença aos inputs.

## 7. Nova coleta HTTP e preservação das respostas

Uma nova rodada pode produzir latências diferentes das históricas. Ela usa o serviço instrumentado, CPU, os mesmos inputs e ordem referência→produção, sem tráfego concorrente. Para restauração e requisitos do modelo, consulte o [guia de execução](EXECUCAO.md).

```powershell
python tools/observe.py run --project dice-observability --port 25000
python tools/observe.py status --project dice-observability
curl.exe --fail --silent --show-error http://127.0.0.1:25000/readyz
```

Espere readiness HTTP 200 e API saudável. Se o engine estiver desligado, abra Docker Desktop e aguarde antes de repetir. O launcher ativa o overlay instrumentado; `tools/model.py run` sozinho usa a release original, sem este fluxo de logging.

Antes da carga, crie uma pasta nova e registre os metadados:

```powershell
$collectionRun = "runtime/monitoring-$(Get-Date -Format yyyyMMdd-HHmmss)"
$collectionLogDir = 'logs/recognition/dice-observability'
New-Item -ItemType Directory -Path $collectionRun -ErrorAction Stop | Out-Null
$apiContainer = @(docker ps --filter 'label=com.docker.compose.project=dice-observability' --filter 'label=com.docker.compose.service=api' --format '{{.ID}}')
if ($apiContainer.Count -ne 1) { throw 'Esperada exatamente uma API instrumentada.' }
docker inspect --format '{{.Id}}|{{.State.StartedAt}}|{{.RestartCount}}' $apiContainer[0] | Set-Content "$collectionRun/api-before.txt" -Encoding utf8
$clientHashes = @{}
foreach ($sourcePath in @('src/dice_viewer/recognition/load.py', 'src/dice_viewer/recognition/load_response.py', 'tools/load.py', 'tools/observe.py')) {
    $clientHashes[$sourcePath] = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash.ToLowerInvariant()
}
$collectionStart = @{
    schema_version = 1
    stage = 3
    status = 'collecting'
    started_at_utc = [DateTime]::UtcNow.ToString('o')
    order = @('reference', 'production')
    endpoint = 'http://127.0.0.1:25000/v1/recognize'
    expected_device = 'cpu'
    protocol_sha256 = (Get-FileHash data/monitoring/final-v1/protocol.json -Algorithm SHA256).Hash.ToLowerInvariant()
    stage1_freeze_sha256 = (Get-FileHash data/monitoring/final-v1/freeze.json -Algorithm SHA256).Hash.ToLowerInvariant()
    client_source_files = $clientHashes
}
$collectionStart | ConvertTo-Json -Depth 8 | Set-Content "$collectionRun/collection-start.json" -Encoding utf8
```

Envie os dois conjuntos em sequência. Confira `$LASTEXITCODE` após cada comando e interrompa o procedimento para inspecionar qualquer falha:

```powershell
python tools/load.py --manifest data/monitoring/final-v1/reference-load.json --selection all --dataset-id reference --output "$collectionRun/reference" --requests 100 --seed 42 --concurrency 1 --warmup 1 --timeout 45 --expected-device cpu --base-url http://127.0.0.1:25000
python tools/load.py --manifest data/monitoring/final-v1/production-load.json --selection all --dataset-id production --output "$collectionRun/production" --requests 100 --seed 42 --concurrency 1 --warmup 1 --timeout 45 --expected-device cpu --base-url http://127.0.0.1:25000
docker inspect --format '{{.Id}}|{{.State.StartedAt}}|{{.RestartCount}}' $apiContainer[0] | Set-Content "$collectionRun/api-after.txt" -Encoding utf8
python tools/collection.py capture --runs "$collectionRun" --logs "$collectionLogDir" --output "$collectionRun/capture"
python tools/collection.py verify --directory "$collectionRun/capture"
```

Espere 101 tentativas por conjunto, das quais 100 medidas, e `status: ok` na reconciliação. Cada execução guarda `run.json`, `plan.json`, `attempts.jsonl`, `responses.jsonl` e `summary.json`. A captura reúne segmentos rotacionados e relaciona IDs de imagem, input, requisição e eventos. Eventos `die` são detalhes, sem aumentar o número de pedidos.

Pode-se adicionar `--plan-only` ao comando de carga, com outro destino novo, para apenas escrever plano/metadados, sem HTTP. Essa execução não é uma coleta. Se houver timeout, ausência ou menos de 100 pares elegíveis, preserve a rodada e confira `issues`. O capturador atual recusa conjuntos inconsistentes ou incompletos; não fabrica observações nem agrega suplementações automaticamente. Para retomar pelo protocolo atual, use uma nova pasta e uma nova rodada completa dos dois conjuntos; não sobrescreva a rodada incompleta nem conte reenvios como imagens novas.

Depois de reconciliar, analise a nova captura:

```powershell
python tools/analyze.py run --collection "$collectionRun/capture" --output "$collectionRun/analysis"
```

O descritor da seção 5 pode apontar para esses diretórios. Para parar a API mantendo volumes e logs:

```powershell
python tools/observe.py stop --project dice-observability
```

## 8. Métodos e interpretação

Percentis usam nearest-rank: posição `ceil(p × N)` da série ordenada, com `p` em 0–1. Para N=100, p95 é o 95º tempo. Quartis usam interpolação linear; a mediana é aritmética. Incluem-se todos os corpos HTTP completos, inclusive os 404 contratuais, e excluem-se warmups. Falhas de transporte não recebem uma latência de resposta inventada. Extremos permanecem nos cálculos e na amplitude completa dos gráficos.

O boxplot mostra Q1/Q3, mediana, observações dentro das cercas de 1,5 IQR e valores fora delas. O violino usa KDE gaussiana com Scott, 512 pontos e largura normalizada por conjunto; não representa quantidade de pedidos pela largura. O zoom central é visual, sem remoção de amostras.

KS compara ECDFs de uma média de brilho por imagem, incluindo empates no mesmo ponto. PSI usa categorias preditas 0–8, adiciona alpha=0,5 às contagens, renormaliza e usa log natural, como soma das duas KL direcionais. `no_candidates` com contagem zero é válido; ausência permanece ausência. Nenhum limiar automático, p-valor ou SLA foi definido. Resultados e explicações dos gráficos constam do relatório breve.

## 9. Diagnóstico de erros e códigos de saída

| Situação | Ação |
| --- | --- |
| Destino já existe | Use `verify` ou uma pasta nova; não sobrescreva evidências |
| Arquivo, hash ou esquema incompatível | Restaure o pacote completo e a implementação que o produziu |
| Dependências incompatíveis | Sincronize `analysis` ou `dashboard` com o respectivo lock; use o Python desse ambiente |
| Fonte/input ausente | Consulte offline a captura ou obtenha as fontes originais da seção 6 |
| Coleta incompleta/amostra insuficiente | Preserve a rodada, inspecione erros e gere nova rodada identificada |
| Porta ocupada | Use uma instância conhecida ou outra porta |

Preparação, análise, figuras e inspeção do dashboard retornam 0 em sucesso e 2 para erro de configuração/leitura/contrato. Captura/verificação da coleção usa 0 para `ok`, 1 para reconciliação `incomplete` e 2 para erro de leitura/argumento. O cliente de carga retorna 0 sem falhas registradas, 1 com falhas, 2 para configuração inválida e 130 para interrupção. O 404 contratual `no_candidates` não é uma falha de transporte. O launcher de observabilidade retorna 0/1. Erro não autoriza seguir automaticamente ao comando seguinte.

## 10. Atalhos Just e organização no GitHub

Just é opcional. `just --list` apresenta os atalhos disponíveis:

| Atalho | Finalidade |
| --- | --- |
| `monitoring-verify` | Conferir a coleta definitiva e reproduzir sua análise |
| `monitoring-analyze <destino-novo>` | Exportar novamente os resultados da coleta entregue |
| `monitoring-figures <figuras> <relatorio> <data-ISO>` | Gerar figuras e relatório em destinos novos |
| `monitoring-dashboard [porta]` | Abrir o dashboard local com ambiente travado |
| `monitoring-prepare` | Preparar os inputs quando as fontes originais locais estão disponíveis |
| `monitoring-load <reference-ou-production> <destino> [porta]` | Enviar uma população ao endpoint, conforme a seção 7 |
| `monitoring-capture <rodada> <destino>` | Preservar tentativas, respostas e logs de uma nova rodada |

A preparação usa `analysis/.venv`, que inclui Pillow. Figuras e dashboard usam seus ambientes isolados com lock. Comandos de biblioteca padrão usam `python` ou a variável `PYTHON` já suportada pelo justfile.

```powershell
just monitoring-verify
just monitoring-dashboard 8501
```

A avaliação é pelo código e pelo README do repositório, sem empacotador adicional. A raiz reúne o README e os manifestos operacionais. O código de análise fica em `src/dice_viewer/monitoring`, os wrappers em `tools`, a interface em `dashboard` e as evidências imutáveis em `docs/evidence/monitoring-final`. O [relatório breve](reports/monitoring-final/RELATORIO_FINAL_MLOPS.md) é o documento de resultados. O [índice](README.md) deixa planos e relatórios de etapas no histórico técnico, sem torná-los pré-requisito para avaliar.

Os diretórios `runtime`, ambientes virtuais, dados científicos e credenciais permanecem locais. Não são necessários para recalcular os dados entregues. O [roteiro de validação da organização](reports/monitoring-final/ETAPA7_ORGANIZACAO_GITHUB.md) registra a mudança da entrega para GitHub e a conferência em uma árvore isolada.
