# Etapa 1 — conjuntos de referência e produção simulada

Data: 23/11/2026. **Resultado técnico: preparado e conferido. Validação manual: aprovada pelo usuário em 23/11/2026 com “ok, continue”. A etapa 2 foi autorizada por essa resposta.**

## Resultado

Foram materializados os dois conjuntos pedidos, preservando os bytes PNG/RGB preparados da execução científica original, sem brilho/desfoque adicionais. Não houve inferência, coleta HTTP, cálculo de KS/PSI, treino ou alteração de pesos.

| Conferência | Referência | Produção simulada |
| --- | ---: | ---: |
| Origem | Treino (`train`) | Validação (`val`) |
| Imagens | 100 | 100 |
| Imagens disponíveis no split | 3.846 | 969 |
| Grupos representados / disponíveis | 40 / 40 | 33 / 33 |
| Hashes de arquivo distintos | 100 | 100 |
| Hashes de pixels de origem distintos | 100 | 100 |
| Arquivos idênticos à visão da execução original | 100 | 100 |
| Cenas com um dado anotado | 100 | 100 |
| Bytes dos inputs | 36.877.491 | 82.008.776 |

As interseções entre os conjuntos são zero para ID, grupo, hash do arquivo preparado e hash de pixels de origem. A mesma conferência foi feita nos pools completos de treino e validação. O conjunto E2 não foi selecionado nem suas imagens foram lidas ou decodificadas.

Vínculo científico: dataset `v1-20261117-7b23477513de`, execução `v1-e1-20261117T175200Z` e release `v1-initial-20261117-r3`. O script confere o candidato da release, aprovações registradas, dataset e a visão de treino/validação; compara cada imagem selecionada com o hash do manifesto científico e com os bytes da visão efetivamente usada pelo detector.

## Seleção congelada

Seed: **42**. Receita: `sha256-group-round-robin-v1`.

Os grupos são ordenados por SHA-256 da versão da receita, seed, split e identificador. Dentro de cada grupo as imagens são ordenadas da mesma forma. A seleção percorre os grupos, uma imagem por grupo por rodada, até chegar a 100, descartando repetições exatas de arquivo ou de pixels de origem. Grupos pequenos esgotam primeiro; os demais completam as rodadas. Não foram usados scores, predições, latências ou resultados de drift para escolher imagens.

Esse desenho favorece diversidade de grupos; não pretende reproduzir a frequência original das imagens do dataset. A ordem selecionada fica registrada em `sequence`, de 1 a 100. O gerador antigo ainda sorteia com reposição: os manifestos estão preparados, mas o percurso completo será implementado apenas na etapa 2.

| Tipo anotado | Referência | Produção simulada |
| --- | ---: | ---: |
| d4 | 5 | 3 |
| d6 | 13 | 14 |
| d8 | 8 | 8 |
| d10 | 12 | 18 |
| d10_tens | 7 | 9 |
| d12 | 11 | 6 |
| d20 | 44 | 41 |
| Desconhecido | 0 | 1 |

Os tipos acima são anotações existentes, não predições novas. A imagem de produção 100 tem tipo desconhecido no manifesto; ela foi preservada porque isso não impede uma requisição válida nem o monitoramento de brilho/contagem. Não foi inventado rótulo nem alterada a anotação original.

| Fonte | Referência | Produção simulada |
| --- | ---: | ---: |
| data | 9 | 9 |
| roboflow/dd-dice-detection | 16 | 8 |
| roboflow/dice-number-detection | 75 | 83 |

## Implementação e arquivos

- [Configuração e protocolo](../../../config/monitoring-final.json): seed, seleção, fontes com hashes, variáveis, convenções estatísticas e limites da simulação.
- [Preparador e verificador](../../../src/dice_viewer/monitoring/datasets.py): seleção determinística, conferência de proveniência, decodificação, limites da API, cópia sem transformação, galeria e integridade.
- [CLI](../../../tools/monitoring.py): comandos `prepare` e `verify`; não importa a stack de inferência.
- [Galeria local](../../../data/monitoring/final-v1/review.html): as 200 miniaturas, numeradas, com acesso às imagens completas.
- [Resumo local](../../../data/monitoring/final-v1/summary.json), [manifesto de referência](../../../data/monitoring/final-v1/reference.json) e [manifesto de produção](../../../data/monitoring/final-v1/production.json).
- [Índice dos metadados preservados](../../evidence/monitoring-final/stage1/manifest.json): cópias versionáveis do protocolo, resumos, manifestos e índice de hashes.

O diretório `data/monitoring/final-v1` continua ignorado pelo Git, como os outros dados científicos. As cópias de metadados em `docs/evidence/monitoring-final/stage1` não contêm imagens, credenciais ou caminhos absolutos do usuário. Seus manifestos de carga referenciam `data/monitoring/final-v1`; não devem ser executados diretamente na pasta de evidências. As imagens/galeria permanecem locais nesta etapa; a preparação do pacote final pertence à etapa 7. As [cópias de metadados da etapa](../../evidence/monitoring-final/stage1/manifest.json) tiveram seus hashes conferidos.

As licenças declaradas nas fontes estão registradas no protocolo e na documentação de proveniência existente. Nenhuma imagem foi publicada nem recebeu uma licença nova nesta etapa. Os créditos e as condições de cada origem deverão acompanhar qualquer futura redistribuição.

## Conferências executadas

Ambiente existente: Python **3.11.9** e Pillow **12.3.0**. Não houve instalação ou alteração de dependências.

1. Compilação de sintaxe dos três arquivos Python novos: concluída sem erro.
2. Execução de `prepare`: concluída, verificando e materializando os 200 inputs.
3. Conferência automática ao final de `prepare`: **411 arquivos congelados conferidos**, seleção reproduzida, todos os inputs coincidentes com o manifesto científico e a visão da execução original.
4. Todos os inputs foram decodificados e atendem aos limites atuais do endpoint: PNG RGB estático, até 10.485.760 bytes, maior lado até 4.096 e até 16 milhões de pixels.
5. Quatro folhas de contato inspecionadas visualmente: as cenas mostram dados físicos, fundos, escalas e iluminação variados; há imagens com desfoque, sombra, rotação ou dado pequeno na cena. A inspeção de miniaturas não certifica correção de rótulos ou independência entre capturas.
6. Ajuda da CLI conferida e `git diff --check` executado sem erros de whitespace. Índice e histórico Git não foram alterados.
7. O comando `verify` documentado abaixo foi executado separadamente, com status `ok`. O leitor `_inputs` do gerador existente leu os dois manifestos de carga e identificou 100 entradas em cada um, sem enviar pedidos.

Hash SHA-256 do arquivo `data/monitoring/final-v1/freeze.json`:

```text
b9a363cea31f3fe54aaf4c5cc0b6ae907afc44d031922f41e2b09adca15426bd
```

O índice de hashes detecta alterações; não é assinatura de autenticidade nem substitui sua aprovação. Não editar os arquivos congelados para marcar aprovação. Uma aprovação posterior será registrada na documentação de andamento, preservando essa captura.

## Como você deve validar esta etapa

Abra o PowerShell na raiz do serviço:

```powershell
Set-Location C:\MLops-dice-viwer\dice-viwer
.\.venv\Scripts\python.exe tools/monitoring.py verify --directory data/monitoring/final-v1
```

O comando é somente leitura. Ele confere arquivos congelados, seleção reproduzível, metadados e os arquivos de origem/visão da execução; precisa que esses dados locais continuem disponíveis. Espere:

```text
status: ok
frozen_files_verified: 411
reference_images: 100
production_images: 100
selected_intersections: todos 0
all_inputs_match_scientific_manifest_and_run_view: true
deterministic_selection_reproduced: true
implementation_matches_freeze: true
human_validation: pending
inference_requests_sent: 0
```

`human_validation: pending` é esperado: o script confere integridade, mas não aprova em seu nome. Erro de leitura/hash ou código de saída diferente de zero deve ser informado antes de avançar.

Em seguida, abra a galeria:

```powershell
Start-Process .\data\monitoring\final-v1\review.html
```

Percorra os dois blocos de 100 imagens. Clique nas miniaturas que precisar ampliar. Confira especificamente:

- O bloco `reference / train` contém fotografias de dados que fazem sentido como referência do modelo.
- O bloco `production / val` é aceitável como simulação de fotos recebidas pelo serviço, reconhecendo que são cenas de um dado e não tráfego novo.
- A variedade de tipos, superfícies, distâncias e iluminação é suficiente para a demonstração acadêmica pretendida.
- As imagens com dado pequeno, sombra ou desfoque podem permanecer; não é necessário que todas sejam fáceis nem que todas sejam reconhecidas corretamente.
- A imagem `production 100`, anotada como tipo desconhecido, pode permanecer sem que inventemos seu rótulo.

Se preferir conferir os painéis sem abrir HTML:

- [Referência 1–50](../../../data/monitoring/final-v1/review/reference-001-050.jpg).
- [Referência 51–100](../../../data/monitoring/final-v1/review/reference-051-100.jpg).
- [Produção 1–50](../../../data/monitoring/final-v1/review/production-001-050.jpg).
- [Produção 51–100](../../../data/monitoring/final-v1/review/production-051-100.jpg).

Para conferir contagens diretamente no PowerShell:

```powershell
$reference = Get-Content .\data\monitoring\final-v1\reference.json -Raw | ConvertFrom-Json
$production = Get-Content .\data\monitoring\final-v1\production.json -Raw | ConvertFrom-Json
$reference.records.Count
$production.records.Count
($reference.records | Group-Object group_id).Count
($production.records | Group-Object group_id).Count
Get-FileHash .\data\monitoring\final-v1\freeze.json -Algorithm SHA256
```

Esperado, na ordem: **100, 100, 40, 33**, e o hash registrado acima. Para apontar uma imagem a rever, informe conjunto e número da galeria, por exemplo `production 023`; não altere os arquivos originais ou os manifestos congelados manualmente.

Após a conferência, responda **“Etapa 1 aprovada”**, ou informe os ajustes desejados. A etapa 2 só começará depois dessa validação, conforme sua instrução nesta conversa.

## Limites aceitos para revisão

Este replay atende ao desenho discutido, mas não demonstra generalização inédita ou representatividade de todo o uso futuro. A dependência dentro dos grupos continua existindo. A variável de saída `dices_count` poderá apresentar pouca variação porque há um dado anotado por cena; PSI baixo ou zero será um resultado possível, sem alterar entradas para forçar drift. Os rótulos não foram reavaliados e nenhum resultado preditivo foi medido nesta etapa.

## Registro posterior da validação

A mensagem “ok, continue” foi recebida como aprovação da etapa 1 e autorização para executar somente a etapa 2. O snapshot congelado mantém `human_validation: pending`, pois registra o instante anterior à aprovação; ele não foi reescrito. O andamento atual está no [plano](../../plans/PLANO_ENTREGA_FINAL_MLOPS.md).
