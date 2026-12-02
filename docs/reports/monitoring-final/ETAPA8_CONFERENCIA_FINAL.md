# Conferência final da entrega de MLOps

Em 26/11/2026, os comandos da entrega reproduziram localmente os resultados do [README](../../../README.md) e do [relatório breve](RELATORIO_FINAL_MLOPS.md). Na consulta ao GitHub, a branch principal ainda apontava para `2dc9752` e essa revisão não continha o relatório nem as evidências finais.

| Item conferido | Resultado observado |
| --- | --- |
| Origem das imagens | 411 arquivos locais conferidos. A seleção reproduziu 100 imagens de treino e 100 de validação, sem interseção de IDs, grupos, hashes de arquivo ou de pixels. |
| Respostas individuais | 202 pedidos reconciliados. A análise usou 100 por conjunto e excluiu os dois aquecimentos. As 12 respostas de domínio `no_candidates` tinham contagem zero e tempo registrado. |
| Recálculo | Os seis arquivos estatísticos coincidiram com os resultados preservados. Os p90/p95/p99 em ms foram 669,41 / 850,10 / 3.322,83 no treino e 811,40 / 3.454,21 / 3.971,89 na validação. KS do brilho igual a 0,28 e PSI da contagem igual a 0,1652327448. |
| Relatório e figuras | O verificador confirmou a correspondência do texto e da geometria com a análise e a integridade dos oito arquivos de imagem. Uma segunda execução gerou a análise, as quatro figuras em PNG e SVG e o relatório em um diretório novo. |
| Streamlit | O serviço respondeu `ok` na porta 8501. O comando de inspeção carregou o pacote com 200 observações e listou seis downloads. |
| API ao vivo | A inicialização do README restaurou a release aprovada em CPU. O endpoint de prontidão retornou HTTP 200. O envio de `black.png` retornou HTTP 404, `no_candidates` e zero dados, com ID de pedido `055051b4628c4d32a59b9b5d53fcf1f2`. Essa chamada ficou fora da coleta estatística. |
| Código e documentação | Os arquivos Python elegíveis para o Git passaram pela análise sintática. Os destinos dos links locais do README, manual e relatório existem. A inspeção por nomes de arquivos e padrões comuns de chaves e tokens não apontou ocorrências. |

### Validação manual antes de enviar o link

1. Publique as alterações da entrega no GitHub, incluindo scripts, ambientes descritos pelos arquivos de dependências, evidências, figuras e relatório. Confira na página inicial se o README mostra “RPG Dice — entrega final de MLOps” e se o link do relatório abre.
2. Em uma pasta nova, siga a seção 1 do README. Os dois verificadores devem retornar `status: ok`. Na análise, confirme `observations: 200`, `warmup_excluded: 2` e `deterministic_recalculation_matches: true`.
3. Abra o dashboard conforme a seção 3. Compare o p95 de produção de 3.454,21 ms, o KS de 0,28 e o PSI de aproximadamente 0,16523 com o relatório. Abra o boxplot e o violino no README publicado.

O clone permite recalcular as estatísticas a partir das respostas preservadas. Para repetir a coleta HTTP com as mesmas 200 imagens, são necessários os PNGs originais locais, conforme a seção 6 do [manual](../../MANUAL_ENTREGA_FINAL_MLOPS.md).
