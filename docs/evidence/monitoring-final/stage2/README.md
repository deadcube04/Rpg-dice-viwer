# Evidências da etapa 2

Conferências preliminares do gerador; **não são a coleta final de 100+100**.

- `preview-input-manifest.json`: seis imagens já congeladas, três de treino e três de validação. Seus caminhos são relativos a este arquivo e dependem de `data/monitoring/final-v1` local.
- `preview-provenance.json`: relação dos seis inputs com os conjuntos e registro da aprovação da etapa 1.
- `reference-plan/` e `production-plan/`: 100 entradas por conjunto planejadas, sem HTTP (`plan_only: true`).
- `preview-live/`: seis tentativas medidas e um warmup reais, com corpos contratuais preservados.
- `server-preview.jsonl`: apenas eventos correspondentes aos sete IDs da prévia; não é o log ativo.
- `random-preview/`: três chamadas a imagens sintéticas no modo aleatório padrão.
- `timeout-preview/`: uma falha real deliberada com timeout de socket de 0,001 s; não é resposta concluída.
- `validation.json`: conferência dos planos, identidades, respostas, percentis e logs.
- `manifest.json`: hashes destas evidências e dos fontes da etapa, registrado após a conferência.

Os arquivos de resultados não contêm imagens, credenciais ou corpos arbitrários fora do contrato. O runtime e o JSONL ativo continuam em seus locais. Aprovação manual da etapa 2 pendente.

Veja o [resultado e roteiro de validação](../../../reports/monitoring-final/ETAPA2_GERADOR_CARGA.md).
