# Etapa 2 — cobertura dos inputs, respostas e tempos

Data: 23/11/2026. **Implementação e conferência operacional concluídas. Validação manual aprovada pelo usuário com “ok, pode seguir”, autorizando somente a etapa 3.**

O restante deste relatório descreve o estado da entrega da etapa 2. As evidências congeladas mantêm seus marcadores anteriores à aprovação. O resultado posterior da coleta está no [relatório da etapa 3](ETAPA3_COLETA.md).

A etapa 1 foi aprovada pelo usuário com a mensagem “ok, continue”. Os arquivos congelados daquela etapa foram preservados; a aprovação está registrada fora do pacote congelado.

## O que mudou

- [Cliente de carga](../../../src/dice_viewer/recognition/load.py): modo `--selection all`, planejamento antes do primeiro envio, identificação de conjunto/execução, respostas individuais e revisão da medição HTTP.
- [Validação das respostas](../../../src/dice_viewer/recognition/load_response.py): preserva o corpo completo do contrato conhecido, incluindo resultados por dado e envelopes de erro conhecidos; omite conteúdo arbitrário fora do contrato.
- [Inicializador da instrumentação](../../../tools/observe.py): reconhece o pacote `monitoring` como código de aplicação offline. Mantém a conferência por hashes dos módulos científicos de dados, modelos, avaliação e treinamento. Sem esse ajuste, o pacote criado na etapa 1 impediria iniciar a API instrumentada.

O ponto de entrada continua sendo `tools/load.py`, usando somente biblioteca padrão Python. Não foram instaladas dependências, criados/alterados arquivos de teste, alterados pesos, limiares, contrato HTTP ou módulos científicos. O modo aleatório continua sendo o padrão, com reposição e 10 tentativas medidas quando a quantidade é omitida.

### Cobertura e identificação

No modo `all`, cada imagem aparece uma vez na fase medida, na ordem do manifesto. O total de pedidos deve ser igual ao total de entradas; se `--requests` for omitido, o cliente usa esse total. O cliente recusa hashes duplicados nesse modo e exige `--dataset-id`. O warmup é separado e pode reutilizar uma imagem, sem entrar na cobertura ou nos percentis da fase medida.

`sequence` numera tentativas de 0 em diante dentro de cada fase. `manifest_sequence` indica a posição original, de 1 em diante. `input_id` preserva o ID de 24 caracteres dos arquivos preparados; em entradas genéricas, usa o SHA-256 como identidade segura. Nenhum nome de arquivo, caminho local, credencial ou cabeçalho é escrito nos artefatos de resultados.

Cada execução recebe `run_id` e registra conjunto, seed, manifesto por hash, parâmetros, revisão do coletor e hashes de seus fontes. A opção `--expected-device cpu` registra uma expectativa, não uma verificação feita pelo cliente. O device efetivo deve ser conferido nos registros do servidor; na amostra operacional ele foi CPU.

### Artefatos produzidos

| Arquivo | Conteúdo |
| --- | --- |
| `run.json` | Configuração, identidades e versão da execução |
| `plan.json` | Todas as tentativas planejadas, gravadas antes do primeiro envio |
| `attempts.jsonl` | Uma linha por tentativa, incluindo warmup e falhas |
| `responses.jsonl` | Uma linha por tentativa com corpo contratual, ou motivo explícito de ausência/omissão |
| `summary.json` | Contagens, cobertura e percentis, sem warmup |

Tentativa e resposta se relacionam por `run_id`, `phase` e `sequence`; o vínculo com o input usa `input_id`/hash e com o servidor usa `request_id` quando disponível. Não presumir que a posição da linha é uma identidade, especialmente com concorrência maior que 1.

`--plan-only` grava apenas `run.json`, `plan.json` e `summary.json`, sem enviar HTTP. Nesse caso, `plan_only: true`, `complete: false` e `sent_attempts: 0` são esperados: existe um plano, não uma carga executada.

Os diretórios de saída precisam ser novos. Não há sobrescrita, retry, redirecionamento nem uso dos proxies do ambiente. Em caso de interrupção, preservar o plano e os JSONL parciais; uma execução sem resumo final não deve ser apresentada como completa.

### Semântica dos tempos e respostas

Os registros novos usam **schema 2** e **collector_version `client-http-body-read-v2`**.

- `latency_ms`: relógio monotônico desde o início da operação HTTP até o retorno da leitura completa do corpo, antes de parse, validação, hash da resposta ou escrita em disco. Não inclui leitura/hash do input ou espera na fila do cliente.
- `failure_duration_ms`: duração até falha/interrupção de uma operação de rede sem corpo completo. Não vira latência de resposta concluída.
- `response_completed`: conclusão HTTP do corpo, não sucesso de inferência ou validade contratual do JSON.
- `contract_valid`: o corpo completo corresponde à forma conhecida e permitida do contrato.

O timeout é aplicado às operações de socket; não é um prazo total exato de toda a requisição. O valor observado pode superar o argumento, por conexão, escalonamento ou múltiplas operações. Isso fica registrado como `timeout_scope: socket_io_not_total_deadline`.

O resumo inclui p50, **p90, p95 e p99 nearest-rank** somente de respostas HTTP completas da fase medida, com população identificada e recortes por status HTTP. Timeouts e falhas de transporte têm contagens e durações próprias. HTTP 429 e 5xx permanecem visíveis; `404/no_candidates` continua sendo resultado de domínio. Os novos tempos não devem ser misturados aos tempos antigos do schema 1, que incluíam parse no fim da medição.

`complete: true` no resumo significa que o percurso planejado terminou, inclusive eventuais falhas. Para confirmar entrega dos inputs, conferir também `coverage`, respostas completas e erros; `sent: true` é tentativa de rede, não prova isolada de recebimento pelo servidor.

Corpos têm limite de 65.536 bytes. Respostas completas do contrato conhecido são preservadas integralmente. JSON fora do contrato, HTML e JSON inválido não são copiados; quando seus bytes completos cabem no limite, ficam hash e classificação. Conteúdo incompleto/acima do limite recebe marcador de ausência e não gera latência de resposta completa. Respostas nativas do framework podem não devolver IDs ou o contrato da aplicação; essa ausência não é preenchida artificialmente.

## Conferência executada

Docker Desktop foi iniciado, e a implantação instrumentada existente `dice-observability` foi ativada em `http://127.0.0.1:25000`, usando a release aprovada e CPU. A API ficou saudável; a configuração científica foi verificada pelo inicializador existente.

| Execução preliminar | Resultado observado |
| --- | --- |
| Plano da referência completa | 100 imagens únicas, ordem e IDs iguais ao manifesto congelado; zero envios |
| Plano da produção completa | 100 imagens únicas, ordem e IDs iguais ao manifesto congelado; zero envios |
| Prévia com 3 imagens de treino e 3 de validação | 6 tentativas medidas únicas + 1 warmup; 7 respostas contratuais preservadas |
| Respostas medidas da prévia | 5 HTTP 200 e 1 HTTP 404/no_candidates; zero erros de cliente |
| Reconciliação da prévia | 7 IDs únicos encontrados nos eventos request do servidor, todos em CPU e observação HTTP v2; status, contagem e versões concordam com as respostas |
| Modo aleatório legado | 3 pedidos a imagens sintéticas, 3 respostas contratuais 404/no_candidates, com repetição observada |
| Timeout deliberado, execução separada | 1 tentativa com timeout de socket de 0,001 s; zero respostas completas, `latency_ms: null`, duração até falha de aproximadamente 15,41 ms e saída 1 |

A prévia está em [preview-live](../../evidence/monitoring-final/stage2/preview-live/summary.json), com [tentativas](../../evidence/monitoring-final/stage2/preview-live/attempts.jsonl), [respostas](../../evidence/monitoring-final/stage2/preview-live/responses.jsonl) e [eventos do servidor correspondentes](../../evidence/monitoring-final/stage2/server-preview.jsonl). A [conferência numérica e de identidades](../../evidence/monitoring-final/stage2/validation.json) registra os resultados sem presumir aprovação humana.

Os p90/p95/p99 da prévia de seis medições foram conferidos por ordenação/nearest-rank. Com N=6 os três coincidem com o máximo, aproximadamente 3.212,59 ms, numa resposta 404 de uma imagem maior. Isso comprova o funcionamento do resumo, mas não é o resultado final da análise de latência nem uma avaliação de SLA.

Foram realizadas apenas essas chamadas preliminares: sete na prévia principal, três no modo aleatório e uma tentativa com timeout. **A coleta definitiva de 100+100 não foi executada.** Os planos completos foram materializados com `--plan-only` e não contam como requisições.

Outras conferências: compilação Python dos arquivos alterados, ajuda da CLI, leitura dos artefatos, conferência de links/hashes e `git diff --check`. A verificação da etapa 1 voltou a produzir `status: ok`, com os mesmos 411 arquivos e o mesmo hash de congelamento. Não foram executadas suítes de testes nem criados mocks/harnesses.

Os cenários de concorrência alta, JSON inválido, truncamento e resposta acima do limite têm tratamento explícito no código, mas não foram exercitados nesta conferência real pequena. Não há alegação de cobertura operacional desses cenários.

### Log ativo e histórico

O caminho ativo desta implantação é `logs/recognition/dice-observability/recognition.jsonl`. A política diária existente rotacionou o log antigo durante as chamadas. O segmento `recognition.20261118T210200.124548Z.e27ddc5e9c7c448d9fc11a3561601d35.jsonl` preservou exatamente os bytes do log histórico que estava rastreado, confirmado por SHA-256:

```text
00b901b348f8e36bda736e538c447e0d4cd17a20775c19faed895834a7eb21f6
```

Por isso o Git mostra mudança no arquivo ativo já rastreado. Não foi reescrito para ocultar chamadas, nem restaurado sobre o log atual. Índice/histórico Git não foram modificados. As evidências anteriores também foram preservadas.

## Como validar manualmente esta etapa

### 1. Conferir a evidência já pronta, sem enviar pedidos

No PowerShell:

```powershell
Set-Location C:\MLops-dice-viwer\dice-viwer
$stage2Evidence = 'docs/evidence/monitoring-final/stage2/preview-live'
Get-Content "$stage2Evidence/summary.json" -Raw
$stage2Attempts = @(Get-Content "$stage2Evidence/attempts.jsonl" | ForEach-Object { $_ | ConvertFrom-Json })
$stage2Responses = @(Get-Content "$stage2Evidence/responses.jsonl" | ForEach-Object { $_ | ConvertFrom-Json })
$stage2Measured = @($stage2Attempts | Where-Object phase -eq 'measured')
$stage2Attempts.Count
$stage2Responses.Count
$stage2Measured.Count
@($stage2Measured | Group-Object input_sha256).Count
$stage2Responses | Select-Object phase,sequence,http_status,request_id,body_status
```

Esperado: **7, 7, 6 e 6** nas quatro contagens. Todas as linhas de resposta devem ter `body_status: contract`; o resumo deve mostrar seis respostas completas, cobertura completa, zero erros e as chaves p90/p95/p99. Warmup não deve aparecer nas seis medições.

Para ler uma resposta completa:

```powershell
$stage2Responses | Select-Object -First 1 | ConvertTo-Json -Depth 12
Get-Content docs/evidence/monitoring-final/stage2/timeout-preview/attempts.jsonl
```

Na resposta completa, confira `body.results`, `body.dices_count`, `body.versions` e `body.timings_ms`. Na tentativa de timeout, espere `response_completed: false`, `latency_ms: null` e `failure_duration_ms` numérico. Não interpretar o código de saída 1 daquela execução deliberada como defeito do gerador.

### 2. Repetir a carga pequena, se desejar conferir ao vivo

A API foi deixada disponível para sua validação. Se tiver sido parada, execute primeiro:

```powershell
.\.venv\Scripts\python.exe tools/observe.py run --project dice-observability --port 25000
```

Depois execute **somente a prévia de seis imagens**:

```powershell
$stage2ManualRun = Join-Path 'runtime/load' ('manual-stage2-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe tools/load.py --manifest docs/evidence/monitoring-final/stage2/preview-input-manifest.json --selection all --dataset-id stage2-manual --requests 6 --seed 42 --concurrency 1 --warmup 1 --timeout 45 --expected-device cpu --base-url http://127.0.0.1:25000 --output $stage2ManualRun
Get-Content "$stage2ManualRun/summary.json" -Raw
Get-Content "$stage2ManualRun/responses.jsonl" | ForEach-Object { $_ | ConvertFrom-Json } | Select-Object phase,sequence,http_status,request_id,body_status
```

Espere seis tentativas medidas únicas, um warmup e uma resposta por tentativa. Os IDs e tempos serão novos. `404/no_candidates` é válido; `200/needs_review` também. Se houver timeout, 5xx ou falta de cobertura, informe o diretório criado para investigação antes de aprovar.

Essa repetição persiste novos originais pelo comportamento normal do serviço e acrescenta logs, mas não modifica os conjuntos congelados nem sobrescreve a evidência já pronta. Não executar a carga definitiva de 100+100 nesta validação.

### 3. Confirmar a decisão

Confirme que o gerador percorre os seis inputs sem repetição na fase medida, salva as respostas e separa warmup/falhas. Responda **“Etapa 2 aprovada”**, ou indique o ajuste necessário. Vou aguardar essa validação antes de executar a etapa 3.

Para encerrar a implantação preservando os dados, se desejar:

```powershell
.\.venv\Scripts\python.exe tools/observe.py stop --project dice-observability
```
