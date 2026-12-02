# Etapa 5 — figuras e relatório breve

Data: 26/11/2026. **Implementada e conferida; aprovada pelo usuário com “pode seguir”, autorizando a etapa 6.** O [dashboard e sua validação](ETAPA6_DASHBOARD.md) estão documentados separadamente.

O usuário aprovou a etapa 4 com “pode seguir, religue os conteiners se precisar ele foi desligado”. Esta etapa utiliza somente a coleta e as estatísticas preservadas; não depende da API e não exigiu religar containers.

## Resultado

O [relatório breve](RELATORIO_FINAL_MLOPS.md) reúne procedimento, percentis, explicação do boxplot e do violino, KS, PSI, limitações e referências. Foram exportadas quatro figuras, cada uma em PNG a 220 dpi e SVG vetorial:

- [Boxplot](../../evidence/monitoring-final/stage5/latency-boxplot.png), com amplitude completa, detalhe central e marcador de p95.
- [Violino](../../evidence/monitoring-final/stage5/latency-violin.png), com durações individuais, mediana e densidade estimada.
- [ECDF e distância KS](../../evidence/monitoring-final/stage5/brightness-ecdf.png), com o ponto da diferença máxima.
- [Frequências e contribuições ao PSI](../../evidence/monitoring-final/stage5/count-psi.png), com as categorias fixas 0–8.

As duas populações mantêm 100 respostas completas cada, incluindo 404/no_candidates; dois warmups ficam excluídos. O núcleo estatístico aprovado é reutilizado, sem duplicar as fórmulas de percentis, KS ou PSI. Os resultados continuam p95 de 850,10/3.454,21 ms, KS de 0,28 e PSI de 0,1652327448, na ordem referência/produção.

No boxplot, Q1/Q3 e mediana vêm do núcleo. Os bigodes terminam nas observações dentro das cercas Q1−1,5 IQR e Q3+1,5 IQR. Houve 12/16 valores fora das cercas, todos preservados. Os bigodes observados são 225,36–518,28 ms e 238,83–641,23 ms. O painel de 0–1.000 ms é um zoom identificado; o painel completo mantém os extremos, inclusive o máximo de 5.012,56 ms.

O violino utiliza KDE gaussiana com regra de Scott e 512 pontos entre mínimo e máximo observados. O fator é 0,398107; as bandas são 222,88/352,03 ms. Cada violino tem sua largura máxima normalizada: largura representa concentração estimada, não quantidade de pedidos. Os pontos mostram as durações efetivas; a suavização, influenciada pela cauda, não comprova modos distintos. A implementação exibe pontos/mediana e aviso quando a KDE é indisponível por amostra constante ou insuficiente; essa situação não ocorreu na coleta.

## Implementação e ambiente

Arquivos novos: `src/dice_viewer/monitoring/plots.py`, `publication.py`, `tools/figures.py`, `analysis/pyproject.toml` e `analysis/uv.lock`. O ambiente isolado `analysis/.venv` usa Python 3.11.9, Matplotlib 3.11.2, NumPy 2.4.6 e Pillow 12.3.0, com dependências transitivas fixadas no lock. O ambiente e o lock da inferência não foram alterados.

O [manifesto](../../evidence/monitoring-final/stage5/manifest.json) vincula oito imagens, `figures.json`, o relatório externo, as fontes, o ambiente e os manifestos das etapas 3/4 por SHA-256. Seu hash é:

```text
c6aee32c3bb955954ed7e9b73f5c53257b969f8232e4863fb2d0bc89f58ec2e6
```

Não acrescente arquivos ao pacote congelado. Uma nova execução deve usar destinos novos. A verificação reconcilia metadados e texto com os cálculos aprovados e confere hashes; não substitui a revisão visual humana das imagens.

## Conferências realizadas

Foram executadas compilação Python dos três arquivos, geração real das quatro figuras e reconciliação do pacote com os resultados aprovados. Os PNGs foram inspecionados visualmente quanto a eixos, unidades, legendas, extremos, zoom e legibilidade. O rótulo KS foi reposicionado para evitar sobreposição à curva. A curva de diferenças destaca 0,28 em brilho 0,67993397, com 63%/91% acumulados. As frequências do PSI mantêm 2/10 imagens na categoria zero, a maior contribuição ao índice.

A verificação independente do pacote gerado confirmou quatro figuras, oito imagens, nove arquivos internos e relatório externo, com correspondência de geometria, texto, implementação e ambiente. A análise da etapa 4 continua reproduzível e com fontes inalteradas. Nenhum teste foi criado ou alterado, conforme a skill obrigatória do projeto.

## Como validar manualmente

No PowerShell, entre no repositório:

```powershell
Set-Location C:\MLops-dice-viwer\dice-viwer
```

O ambiente desta máquina já está preparado. Para reconstruí-lo se necessário, com Python 3.11 e uv 0.12.23 disponíveis:

```powershell
uv sync --project analysis --locked --system-certs
```

Confira os artefatos, sem Docker nem novas requisições:

```powershell
analysis\.venv\Scripts\python.exe tools/figures.py verify --collection docs/evidence/monitoring-final/stage3 --analysis docs/evidence/monitoring-final/stage4 --directory docs/evidence/monitoring-final/stage5
```

Espere `status: ok`, `figures: 4`, `images_verified: 8`, `frozen_files_verified: 9` e campos `report_verified`, `geometry_matches_analysis`, `report_matches_analysis`, `implementation_matches_manifest` e `environment_matches_manifest` iguais a `true`. `manual_validation: pending` e `stage6_authorized: false` representam o ponto de parada, não uma falha.

Abra o relatório no editor com preview Markdown e os quatro PNGs pelos links acima. Confira:

1. Os gráficos de tempo usam milissegundos, 100 respostas por conjunto e excluem os warmups. O texto explica que os 404 completos entram na população.
2. Boxplot e violino mostram amplitude completa e zoom identificado. Os extremos permanecem visíveis no painel completo e não foram removidos dos percentis.
3. O relatório explica caixas, bigodes, mediana, assimetria e cauda; a largura do violino é concentração estimada com Scott, sem durações negativas.
4. O KS é 0,28, com 63% versus 91% no ponto destacado. O PSI é aproximadamente 0,16523, com alpha 0,5 e categorias fixas 0–8.
5. As imagens e referências abrem, as legendas ficam legíveis e as limitações do replay de validação estão claras.

Opcionalmente, reproduza em destinos novos, preservando o pacote entregue:

```powershell
$figuresRun = "runtime/figures-stage5/manual-$(Get-Date -Format yyyyMMdd-HHmmss)"
analysis\.venv\Scripts\python.exe tools/figures.py run --collection docs/evidence/monitoring-final/stage3 --analysis docs/evidence/monitoring-final/stage4 --output "$figuresRun/figures" --report "$figuresRun/relatorio.md" --report-date 2026-11-26
```

Validação desta etapa já recebida com “pode seguir”. A próxima aprovação pendente é a da [etapa 6](ETAPA6_DASHBOARD.md).
