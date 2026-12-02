# Etapa 3 — coleta definitiva e reconciliação

Data da coleta: 23/11/2026, horário de São Paulo. **Coleta concluída e conferida. Validação manual aprovada pelo usuário em 24/11/2026 com “ok, continue”, autorizando somente a etapa 4.**

O restante deste relatório descreve o estado da entrega da etapa 3. Os marcadores de aprovação nas evidências permanecem como captura histórica anterior à decisão. O andamento posterior está no [relatório da etapa 4](ETAPA4_ESTATISTICAS.md).

O usuário aprovou a etapa 2 com “ok, pode seguir”, autorizando esta coleta. As evidências congeladas das etapas anteriores não foram reescritas.

## Resultado

Foram submetidas ao endpoint **POST /v1/recognize** todas as 100 imagens de referência e, depois, todas as 100 imagens de produção simulada, com os bytes e a ordem dos manifestos congelados. Cada conjunto teve um warmup separado. As prévias da etapa 2 não entraram nesta coleta.

| Conferência | Referência / treino | Produção simulada / validação |
| --- | ---: | ---: |
| Imagens medidas únicas | 100 | 100 |
| Warmups, fora da análise principal | 1 | 1 |
| Respostas HTTP completas medidas | 100 | 100 |
| HTTP 200 | 98 | 90 |
| HTTP 404/no_candidates | 2 | 10 |
| Falhas de cliente, timeouts, 429 e 5xx | 0 | 0 |
| Requisições medidas reconciliadas com o servidor | 100 | 100 |
| Observações elegíveis de brilho | 100 | 100 |
| Observações elegíveis de contagem detectada | 100 | 100 |
| Durações individuais de resposta | 100 | 100 |
| Tempo de execução do coletor, incluindo warmup | 50,68 s | 69,47 s |

Não houve retry nem necessidade de suplementação ou substituição de imagem. Os 404 são saídas válidas do domínio e devolvem `dices_count: 0`; não foram convertidos em erro técnico nem descartados.

Contagens dos status de domínio observados, sem inferir acurácia:

| Status devolvido | Referência | Produção simulada |
| --- | ---: | ---: |
| ok | 35 | 9 |
| needs_review | 63 | 81 |
| no_candidates | 2 | 10 |

`needs_review` é a decisão do serviço, não um rótulo de predição incorreta. A validade de uma requisição não exige que o reconhecimento esteja correto. Nenhum score ou resultado foi usado para alterar os conjuntos depois da coleta.

## Ambiente e rastreabilidade

- API instrumentada: `http://127.0.0.1:25000`, com MinIO existente.
- Device efetivo das requisições medidas: CPU.
- Release: `v1-initial-20261117-r3`; execução de treinamento: `v1-e1-20261117T175200Z`.
- Coletor: schema 2, `client-http-body-read-v2`; observação HTTP do servidor: versão 2.
- Característica de imagem: `rgb256-bilinear-bt601-lap4-v1`.
- Parâmetros por conjunto: 100 tentativas medidas, um warmup, seed 42, concorrência 1, timeout de socket 45 s, zero retries e percurso completo sem reposição.
- Ordem: referência antes de produção. A referência iniciou às 23:37:05 e a produção às 23:38:44 de 23/11/2026, em São Paulo. Os arquivos guardam timestamps UTC, já em 24/11/2026; isso não é divergência de data.

IDs das execuções:

```text
reference:  67ace958ec714c40ac8cd57402d26b50
production: faa40d2198f0457b94e80f976d3e413d
```

O container da API, seu instante de inicialização e o contador de reinícios permaneceram iguais antes e depois da coleta. Não foram observados eventos request sem vínculo com esta coleta dentro da janela registrada. Isso se refere ao log instrumentado do endpoint, não a uma alegação de ausência de qualquer atividade na máquina ou de chamadas de saúde.

A referência e a produção foram coletadas em sequência, não intercaladas ou aleatorizadas. Cache e condições da máquina podem influenciar latência; a interpretação pertence à etapa 4. O cenário continua sendo replay de validação, com cenas de um dado anotado e grupos relacionados, conforme a etapa 1; não representa tráfego novo nem uma avaliação independente de generalização.

## Respostas e logs preservados

O pacote está em [docs/evidence/monitoring-final/stage3](../../evidence/monitoring-final/stage3/manifest.json), separado do runtime e das capturas anteriores. Contém **23 arquivos cobertos pelo índice de integridade, mais o próprio manifest.json**:

- `reference/` e `production/`: `run.json`, `plan.json`, `attempts.jsonl`, `responses.jsonl` e `summary.json` de cada execução.
- `datasets/`: cópias dos manifestos, protocolo e índice de congelamento da etapa 1, sem duplicar imagens.
- `server/segment-002.jsonl`: linhas originais completas dos eventos associados aos IDs da coleta.
- `collection-start.json`: aprovação anterior, protocolo, hashes dos fontes do cliente e estado dos segmentos antes do envio.
- `api-before.txt` e `api-after.txt`: identificação, instante de início e contador de reinícios da API.
- `provenance/release.json`: manifesto da release, comparado com o hash do protocolo congelado.
- `log-capture.json`: segmentos examinados, hashes no instante da leitura, linhas selecionadas e informação sobre eventual cauda incompleta.
- `validation.json`: resultado da reconciliação e quantidades elegíveis.

Foram preservados **202 eventos request** e **214 eventos die**, totalizando 416 linhas do servidor. Os 202 requests são 200 pedidos medidos mais dois warmups. Os eventos die descrevem candidatos devolvidos e não são pedidos adicionais; a quantidade de predições pode diferir da anotação de um dado por cena. Nenhum evento worker_completion fez parte desta captura.

As linhas selecionadas foram copiadas sem reserializar o conteúdo original. Os dois segmentos locais foram examinados; o arquivo histórico não continha IDs desta coleta e não foi duplicado. Nenhuma cauda incompleta precisou ser excluída. O log ativo e os segmentos históricos permanecem nos locais originais; a verificação futura usa a cópia preservada.

Os hashes dos segmentos de origem descrevem os bytes lidos naquele instante. Eles não prometem que o arquivo ativo manterá o mesmo hash após novas chamadas. O pacote não contém imagens, credenciais ou arquivos .env.

Hash SHA-256 de `stage3/manifest.json`:

```text
490d73dc58622bd9367e982f2ca6ed00fef1793dc2f30366c30b55898cf5184b
```

O índice detecta alterações; não é uma assinatura de autenticidade nem uma aprovação humana. Não editar os arquivos congelados para marcar aprovação.

## Script e conferências realizadas

Foi adicionado o [capturador/verificador](../../../src/dice_viewer/monitoring/collection.py), com entrada em [tools/collection.py](../../../tools/collection.py). Ambos usam biblioteca padrão e não enviam HTTP. O comando `capture` exige um destino novo; `verify` é somente leitura e funciona sem Docker, log ativo ou imagens locais, desde que o repositório com os scripts e o pacote preservado esteja disponível.

Conferências executadas:

1. Antes do envio, `tools/monitoring.py verify` confirmou os mesmos 200 inputs e o índice da etapa 1. Os fontes do cliente coincidiram com os hashes conferidos na etapa 2.
2. Cada plano foi percorrido integralmente. Os 100 IDs, hashes e posições de cada conjunto coincidem com os manifestos congelados.
3. Cada tentativa possui sua resposta; cada ID público encontra exatamente um evento request. Foram conferidos status HTTP, image_id, versões, quantidade de bytes e corpo de saída do servidor.
4. Resultados por dado coincidem com os eventos die da mesma requisição; eles não foram contados como observações independentes.
5. As 100 observações por conjunto têm brilho finito disponível na versão correta da extração e contagem de saída válida entre 0 e 8. Não foram preenchidas ausências com zero.
6. Modelo e CPU foram conferidos nos registros das requisições medidas. A API não reiniciou nem trocou de container entre as duas coletas.
7. Compilação Python e ajuda da CLI conferidas. `capture` terminou com `status: ok`; o comando `verify` foi executado separadamente e confirmou os 23 arquivos, sem divergências.
8. `git diff --check` não indicou problemas de whitespace. Não foram criados, modificados ou executados testes, nem alterados pesos, módulos científicos, índice ou histórico Git.

Os resumos do coletor já contêm percentis, como previsto na etapa 2. **A implementação da análise KS/PSI, a interpretação estatística e os gráficos ainda não foram iniciados**; dependem da validação desta coleta.

## Como validar manualmente esta etapa

Não é necessário reenviar as 200 imagens. No PowerShell:

```powershell
Set-Location C:\MLops-dice-viwer\dice-viwer
.\.venv\Scripts\python.exe tools/collection.py verify --directory docs/evidence/monitoring-final/stage3
```

Espere:

```text
status: ok
frozen_files_verified: 23
unique_request_ids_including_warmup: 202
same_api_container_and_restart_state: true
single_model_version: true
issues: []
```

Dentro de cada conjunto, confira `measured_attempts`, `unique_inputs`, `reconciled_measured_requests`, `eligible_brightness`, `eligible_dices_count` e `latency_samples`: **todos devem ser 100**. `warmup_attempts` deve ser 1. `manual_validation: pending` e `stage4_authorized: false` são esperados: representam a captura feita antes de sua decisão.

Para uma conferência independente das contagens:

```powershell
$stage3Root = 'docs/evidence/monitoring-final/stage3'
foreach ($datasetName in @('reference', 'production')) {
    $stage3Attempts = @(Get-Content "$stage3Root/$datasetName/attempts.jsonl" | ForEach-Object { $_ | ConvertFrom-Json })
    $stage3Responses = @(Get-Content "$stage3Root/$datasetName/responses.jsonl" | ForEach-Object { $_ | ConvertFrom-Json })
    $stage3Measured = @($stage3Attempts | Where-Object phase -eq 'measured')
    [PSCustomObject]@{
        Conjunto = $datasetName
        TentativasTotais = $stage3Attempts.Count
        RespostasRegistradas = $stage3Responses.Count
        Medidas = $stage3Measured.Count
        InputsUnicos = @($stage3Measured | Group-Object input_sha256).Count
        RespostasCompletas = @($stage3Measured | Where-Object response_completed -eq $true).Count
    }
}
```

Espere, nas duas linhas: **101 tentativas totais, 101 respostas registradas, 100 medidas, 100 inputs únicos e 100 respostas completas**.

Você também pode abrir:

- [Resultado da reconciliação](../../evidence/monitoring-final/stage3/validation.json).
- [Resumo da referência](../../evidence/monitoring-final/stage3/reference/summary.json) e [respostas da referência](../../evidence/monitoring-final/stage3/reference/responses.jsonl).
- [Resumo da produção](../../evidence/monitoring-final/stage3/production/summary.json) e [respostas da produção](../../evidence/monitoring-final/stage3/production/responses.jsonl).
- [Log preservado do servidor](../../evidence/monitoring-final/stage3/server/segment-002.jsonl).

Em uma resposta, localize `input_id` e `request_id`. O primeiro deve existir no manifesto do conjunto; o segundo deve aparecer uma vez como `event: request` no log preservado. Eventuais eventos die com o mesmo ID são seus candidatos. Confira que warmup permanece identificado e que os 404 mantêm o corpo `no_candidates` com contagem zero.

Responda **“Etapa 3 aprovada”**, ou indique a divergência encontrada. Vou aguardar sua validação antes de iniciar a etapa 4. Aprovação posterior será registrada na documentação, preservando os arquivos desta captura.
