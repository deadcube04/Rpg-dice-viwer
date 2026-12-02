# Etapa 4 — núcleo estatístico de latência, KS e PSI

Data: 24/11/2026. **Implementação, execução e conferência concluídas. Etapa aprovada pelo usuário em 26/11/2026.**

A aprovação “pode seguir, religue os conteiners se precisar ele foi desligado” autorizou a etapa 5. Seu [resultado e validação manual](ETAPA5_FIGURAS_RELATORIO.md) estão documentados separadamente. As instruções abaixo preservam a conferência desta etapa; os manifestos de evidência mantêm seu estado histórico de captura.

O usuário aprovou a coleta da etapa 3 com “ok, continue”. A análise usou exclusivamente o pacote preservado daquela etapa. Não foram enviados novos pedidos, alterados inputs, modificados pesos ou instaladas dependências.

## Resultado de latência

População: respostas HTTP completas da fase medida, separadas por conjunto e incluindo os status HTTP de domínio. Foram usadas 100 observações por conjunto, com dois warmups excluídos no total, sem remoção de extremos ou preenchimento de ausências.

| Medida, em ms | Referência | Produção simulada |
| --- | ---: | ---: |
| N | 100 | 100 |
| Mínimo | 225,36 | 238,83 |
| Q1 | 326,43 | 345,63 |
| Mediana aritmética | 372,60 | 382,49 |
| Q3 | 437,03 | 474,87 |
| IQR | 110,59 | 129,24 |
| Média, complementar | 487,06 | 678,88 |
| p90 | 669,41 | 811,40 |
| p95 | 850,10 | 3.454,21 |
| p99 | 3.322,83 | 3.971,89 |
| Máximo | 5.012,56 | 4.131,35 |

Valores acima arredondados somente para leitura. JSON e CSV preservam a precisão numérica dos registros.

Os percentis usam **nearest-rank**: ordenar N tempos e selecionar a posição `ceil(p*N/100)`, numerada a partir de 1. Com N=100, p90, p95 e p99 são os valores de posições 90, 95 e 99. Assim, ao menos 95% da referência respondeu até aproximadamente 850,10 ms; na produção simulada, o valor correspondente foi 3.454,21 ms. O p99 não coincide com o máximo nesta amostra de 100.

Q1 e Q3 usam interpolação linear na posição `(N-1)*q`, com índice começando em zero. A mediana aritmética é a média dos dois valores centrais quando N é par. Por isso ela difere do p50 nearest-rank: na referência, mediana 372,60 ms e p50 371,79 ms; na produção, 382,49 ms e 382,38 ms.

A mediana mudou pouco em comparação com a cauda superior observada. Os recortes também estão disponíveis: p95 somente dos HTTP 200 foi 862,87 ms na referência e 903,29 ms na produção, enquanto os p95 gerais incluem os 404 completos. Portanto, é necessário identificar a população ao citar o número. Não há SLA de negócio definido, nem conclusão contratual de violação.

As coletas ocorreram em sequência, com workloads, tamanhos de imagem e resultados diferentes. Esses números descrevem as respostas observadas; não isolam causalmente o efeito de uma alteração do modelo ou de infraestrutura. A visualização e a explicação de boxplot/violino pertencem à etapa 5.

## KS da variável de entrada

Variável: `input.image_features.brightness_mean`, uma média de brilho normalizado por imagem/requisição, na versão `rgb256-bilinear-bt601-lap4-v1`. Há 100 valores elegíveis em cada conjunto e nenhuma ausência.

```text
D = sup_x |F_referencia(x) - F_producao(x)| = 0,28
```

O cálculo percorre a união dos valores efetivamente observados, com ECDFs inclusivas (`valor <= x`) e tratamento de empates. Não usa bins de histograma para aproximar D. As comparações dos máximos usam contagens inteiras com denominador comum para evitar escolher um máximo diferente por arredondamento de CDFs.

Um ponto de máximo é **x = 0,679933969636161**:

| Conjunto | Imagens com brilho até x | ECDF |
| --- | ---: | ---: |
| Referência | 63 de 100 | 0,63 |
| Produção simulada | 91 de 100 | 0,91 |

A separação máxima observada é de **28 pontos percentuais de massa acumulada**. Nesse ponto, há maior proporção de médias de brilho baixas na produção simulada. O valor não mede a proporção de erros do reconhecimento e não prova perda de acurácia.

O resultado é descritivo. Não foi calculado p-valor: as imagens pertencem a grupos relacionados, e a seleção priorizou diversidade de grupos, sem assegurar independência amostral. O exemplo KS do professor usa luminância de pixels; aqui permanece a variável média por imagem já registrada e aprovada para o projeto. São unidades de observação distintas.

## PSI da variável de saída

Variável: `output.dices_count`, contagem detectada devolvida pelo serviço. As categorias foram fixadas antes da coleta: **0 a 8**, com 100 observações válidas em cada conjunto. Os zeros abaixo são respostas reais `no_candidates`, não ausências convertidas em zero.

| Contagem detectada | Referência | Produção | Contribuição ao PSI |
| --- | ---: | ---: | ---: |
| 0 | 2 | 10 | 0,10986293 |
| 1 | 91 | 79 | 0,01614338 |
| 2 | 5 | 8 | 0,01249717 |
| 3 | 1 | 3 | 0,01621623 |
| 4 | 1 | 0 | 0,01051304 |
| 5 | 0 | 0 | 0 |
| 6 | 0 | 0 | 0 |
| 7 | 0 | 0 | 0 |
| 8 | 0 | 0 | 0 |

Para as contagens `a_i` da referência e `b_i` da produção, foi aplicada a suavização aditiva **alpha=0,5**, em todas as nove categorias, seguida de normalização:

```text
p_i = (a_i + 0,5) / (100 + 9*0,5)
q_i = (b_i + 0,5) / (100 + 9*0,5)
PSI = soma_i (q_i - p_i) * ln(q_i/p_i)
PSI = 0,16523274481325273
```

As proporções suavizadas somam 1 em cada conjunto. Categorias vazias continuam no domínio fixo. A suavização torna finitas as razões, inclusive na categoria 4, sem alterar a contagem bruta observada.

A maior contribuição veio da categoria zero, cuja frequência passou de 2 para 10 imagens. O índice resume mudança na distribuição de saídas; não é uma taxa de erro. Como não há limiares operacionais validados para este modelo, não foi aplicado semáforo de estabilidade nem classificação automática como drift moderado/forte.

Foi conferida também a identidade de Jeffreys sobre as mesmas proporções positivas:

```text
KL(referencia || producao) = 0,06945702793415054
KL(producao || referencia) = 0,09577571687910214
PSI = soma das duas KL, sem fator 1/2
```

O exemplo PSI do professor usa quantis de médias de luminância e piso epsilon nas proporções. A adaptação local mantém categorias fixas da saída e alpha nas contagens, conforme o protocolo aprovado. Não se espera reprodução numérica de uma convenção de suavização diferente.

## Implementação e entregas desta etapa

| Arquivo | Responsabilidade |
| --- | --- |
| [records.py](../../../src/dice_viewer/monitoring/records.py) | Lê a coleção verificada, relaciona registros e produz uma observação por imagem medida, com elegibilidade e razões de exclusão separadas |
| [latency.py](../../../src/dice_viewer/monitoring/latency.py) | Estatísticas não paramétricas dos tempos individuais |
| [drift.py](../../../src/dice_viewer/monitoring/drift.py) | Distância KS exata das ECDFs e PSI categórico |
| [report.py](../../../src/dice_viewer/monitoring/report.py) | Monta resultados estruturados compartilhados e exporta/verifica JSON/CSV |
| [tools/analyze.py](../../../tools/analyze.py) | CLI offline com comandos run e verify |

Foi mantido o comando anterior `tools/monitoring.py` para preparação dos conjuntos. A análise usa uma entrada própria, preservando a interface e os hashes congelados da etapa 1. O plano inicial permitia ajustar a organização da CLI durante a implementação.

O núcleo de cálculo usa somente biblioteca padrão. `build_results` não escreve arquivos nem chama a API; será reutilizado pelos próximos gráficos e pelo dashboard. O verificador de coleção exige uma captura íntegra e reconciliada; pacotes inconsistentes são recusados, não reparados silenciosamente. As funções matemáticas representam uma população vazia como indisponível, sem retornar zero artificial.

Saídas em [docs/evidence/monitoring-final/stage4](../../evidence/monitoring-final/stage4/manifest.json):

- [results.json](../../evidence/monitoring-final/stage4/results.json): métodos, origem, tamanhos, qualidade, estatísticas, recortes e limitações.
- [observations.jsonl](../../evidence/monitoring-final/stage4/observations.jsonl) e [observations.csv](../../evidence/monitoring-final/stage4/observations.csv): as 200 observações medidas e suas identidades. Ausências são null no JSON e células vazias no CSV.
- [latency.csv](../../evidence/monitoring-final/stage4/latency.csv): estatísticas gerais e recortes por status HTTP e status de domínio.
- [ecdf.csv](../../evidence/monitoring-final/stage4/ecdf.csv): valores, contagens acumuladas, CDFs e diferenças do KS.
- [psi.csv](../../evidence/monitoring-final/stage4/psi.csv): contagens, proporções brutas/suavizadas e contribuições de PSI e KL.
- `manifest.json`: hashes dos seis arquivos de dados e dos cinco fontes principais.

Os resultados identificam a coleção por SHA-256 `490d73dc58622bd9367e982f2ca6ed00fef1793dc2f30366c30b55898cf5184b`. O próprio manifesto da etapa 4 tem SHA-256:

```text
e8d265646a8c7e8ac12e20db1277d89624fcc4a3b18b47d6fc654ebec408ab88
```

Ele não inclui a si mesmo na lista de arquivos e não substitui aprovação humana. Nenhum arquivo das etapas 1–3 foi reescrito. Não foram gerados gráficos, implementado dashboard ou iniciado o relatório final da etapa 5.

## Conferências efetivamente realizadas

- Compilação Python dos cinco fontes novos e ajuda da CLI: sem erro.
- Revalidação da coleção da etapa 3: 23 arquivos íntegros, 100 observações reconciliadas por conjunto e zero divergências.
- Elegibilidade: 100 valores de latência, brilho e contagem por conjunto; zero exclusões por variável; dois warmups fora das observações.
- Recálculo determinístico: JSON, JSONL e CSV reproduzidos byte a byte a partir da coleção preservada.
- Conferência independente com **NumPy 2.4.6 já instalado**, lendo tentativas e logs originais sem usar as funções novas: mínimo, máximo, média, mediana, quartis, IQR e percentis coincidiram. Foram usados `percentile(method='inverted_cdf')` e `quantile(method='linear')`.
- KS conferido separadamente com `searchsorted` sobre os dados originais; PSI conferido por vetores de contagens e logaritmos; soma das duas KL e normalização de ambas as populações conferidas. Todas as nove conferências aritméticas reportaram verdadeiro. As comparações usaram `math.isclose` para acomodar arredondamento de ponto flutuante; os valores exibidos de KS e PSI coincidiram.
- Os percentis novos coincidem com os resumos já produzidos pelo coletor da etapa 3.

Não foram criados ou executados testes, mocks ou dados artificiais de verificação. SciPy não está instalado nesse ambiente e não é requisito do núcleo; a conferência independente usou NumPy existente, sem instalação. Os CSVs e o cálculo pelas fórmulas permitem verificar os resultados sem depender de NumPy.

## Como validar manualmente

### 1. Verificar integridade e reprodução da análise

No PowerShell, sem precisar de Docker, API ou imagens:

```powershell
Set-Location C:\MLops-dice-viwer\dice-viwer
.\.venv\Scripts\python.exe tools/analyze.py verify --collection docs/evidence/monitoring-final/stage3 --directory docs/evidence/monitoring-final/stage4
```

Espere `status: ok`, `frozen_files_verified: 6`, `observations: 200`, `warmup_excluded: 2`, `deterministic_recalculation_matches: true` e `implementation_matches_manifest: true`. Confira N=100 dos dois lados, KS=0,28 e PSI aproximadamente 0,1652327448.

Os campos `manual_validation: pending` e `stage5_authorized: false` representam a captura antes de sua decisão. Não editar os artefatos para marcar aprovação.

### 2. Conferir percentis diretamente na coleta original

```powershell
foreach ($datasetName in @('reference', 'production')) {
    $stage4Times = @(Get-Content "docs/evidence/monitoring-final/stage3/$datasetName/attempts.jsonl" |
        ForEach-Object { $_ | ConvertFrom-Json } |
        Where-Object { $_.phase -eq 'measured' -and $_.response_completed } |
        ForEach-Object { [double]$_.latency_ms } | Sort-Object)
    [PSCustomObject]@{
        Conjunto = $datasetName
        N = $stage4Times.Count
        Mediana = ($stage4Times[49] + $stage4Times[50]) / 2
        P90 = $stage4Times[89]
        P95 = $stage4Times[94]
        P99 = $stage4Times[98]
    }
}
```

Os índices acima são os correspondentes às duas amostras atuais de exatamente 100. Espere os números da tabela inicial; warmup não deve entrar nas contagens.

### 3. Conferir as contas do KS e do PSI

```powershell
Import-Csv docs/evidence/monitoring-final/stage4/ecdf.csv |
    Sort-Object { [double]$_.absolute_difference } -Descending |
    Select-Object -First 1

$stage4PsiRows = Import-Csv docs/evidence/monitoring-final/stage4/psi.csv
$stage4PsiSum = 0.0
foreach ($row in $stage4PsiRows) {
    $pRef = ([double]$row.reference_count + 0.5) / (100 + 9*0.5)
    $pProd = ([double]$row.production_count + 0.5) / (100 + 9*0.5)
    $stage4PsiSum += ($pProd - $pRef) * [math]::Log($pProd / $pRef)
}
$stage4PsiSum
```

Espere diferença máxima de 0,28 no KS e PSI próximo de 0,1652327448. Pode haver mais de um ponto de máximo na ECDF; o arquivo registra todos os pontos avaliados. Confira também que as contagens brutas de cada coluna do PSI somam 100 e que categorias vazias continuam presentes.

Para gerar uma análise nova sem sobrescrever a preservada, se desejar:

```powershell
$stage4ManualOutput = Join-Path 'runtime/analysis' ('manual-stage4-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe tools/analyze.py run --collection docs/evidence/monitoring-final/stage3 --output $stage4ManualOutput
```

Esse comando só lê dados e grava um diretório novo; não envia requisições. As estatísticas devem ser iguais. O manifesto novo terá outro instante de criação; os seis arquivos de dados são determinísticos.

Validação desta etapa já recebida em 26/11/2026. A próxima aprovação pendente é a da [etapa 5](ETAPA5_FIGURAS_RELATORIO.md).
