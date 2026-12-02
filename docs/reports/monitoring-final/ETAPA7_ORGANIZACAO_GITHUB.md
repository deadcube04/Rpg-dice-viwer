# Etapa 7 — organização da entrega para GitHub

Data: 26/11/2026. **Revisada conforme solicitação do usuário; validação manual pendente.** A entrega será o link do GitHub e a avaliação será feita pelo código e README. Esta revisão substitui o fluxo anterior de empacotamento; a etapa 8 permanece separada.

## Organização e limpeza

O [README principal](../../../README.md) agora contém o percurso completo para o professor: clonar, conferir a coleta, reproduzir a análise, abrir o dashboard, gerar figuras e executar o servidor. Apresenta p90/p95/p99, KS/PSI, boxplot e violino explicados, tabela de fontes e evidências e link para o [relatório breve](RELATORIO_FINAL_MLOPS.md).

O [manual detalhado](../../MANUAL_ENTREGA_FINAL_MLOPS.md) complementa o README com os argumentos dos scripts, erros, códigos de saída, localização dos inputs e procedimento de nova coleta. O [índice de documentação](../../README.md) separa a entrega atual dos registros de implementação e do histórico científico.

Foram retirados o script `tools/package_monitoring.py`, seu atalho Just, o índice duplicado `ENTREGA_FINAL_MLOPS.md` e os dois arquivos locais de distribuição gerados na etapa anterior. O justfile mantém os sete atalhos úteis de preparação, verificação, carga, captura, análise, figuras e dashboard. Logs operacionais novos passam a ser ignorados; o log anteriormente rastreado e os dados/modelos existentes não foram apagados. Nenhum arquivo de teste foi criado, alterado ou executado.

Os arquivos congelados das etapas anteriores e suas fontes mantêm os caminhos e bytes, pois os verificadores usam hashes. Em vez de mover esses arquivos, a organização é feita pela navegação. Os locks ficam em LF; as evidências de monitoramento não sofrem conversão de finais de linha pelo Git, incluindo SVGs originalmente em CRLF.

## O que o clone permite executar

O repositório com as alterações desta entrega permite conferir as 200 observações e reproduzir percentis, KS, PSI, figuras e dashboard sem os datasets, releases restauradas, ambientes ou segredos locais. As dependências de análise e dashboard são instaladas pelos locks próprios. O modelo servido é restaurável pelas partes já versionadas em `models`.

Os 200 PNGs originais e a visão científica de treinamento continuam locais e ignorados. Portanto, uma nova coleta dos mesmos inputs exige obter esses artefatos, conforme o manual. Essa limitação está explícita no README; o clone contém as respostas, tempos individuais e metadados suficientes para reproduzir os cálculos avaliados. A demonstração ao vivo usa uma imagem sintética que já está no Git e não é apresentada como substituta da coleta definitiva.

## Conferência e publicação

A conferência desta revisão usou uma árvore isolada formada por arquivos rastreados e novos arquivos elegíveis para Git, sem copiar `.git`, ambientes locais ou dados ignorados. Nela foram executadas as CLIs sobre a coleta preservada, a sincronização dos dois ambientes pelos locks e a inspeção do dashboard. Os seguintes resultados foram confirmados:

- Reconciliação e recálculo das 200 observações, com dois warmups excluídos e implementação correspondente à análise preservada.
- Conferência das quatro figuras preservadas e geração de quatro novas figuras em PNG/SVG, usando o ambiente isolado de análise.
- Carregamento do dashboard com seis downloads, sem dataset local ou API de inferência.
- Restauração offline do modelo a partir das três partes versionadas e conferência do overlay científico, sem iniciar Docker.
- Nenhum link local ausente nos documentos principais e sintaxe válida dos blocos PowerShell do README/manual.
- Nenhuma alteração pelos filtros Git nos 70 arquivos vinculados por hash que foram conferidos.

O [registro técnico](../../evidence/monitoring-final/stage7/github-readiness.json) preserva os resultados e hashes dos arquivos de navegação/configuração. A instalação usou o cache local do uv; não foi necessária uma nova carga HTTP de inferência. Isso confere a reprodução local da árvore de entrega, sem afirmar que o remoto já foi atualizado.

Isso verifica a preparação local para publicação. **As alterações ainda precisam ser commitadas e enviadas pelo usuário ao GitHub.** Não foram executados comandos que alteram o índice, histórico ou remoto. O endereço remoto identificado é `https://github.com/deadcube04/Rpg-dice-viwer.git`; não se afirma que o conteúdo remoto já contém esta revisão.

## Como validar manualmente

1. Abra o [README](../../../README.md) com preview Markdown. Confira que relatório, gráficos, scripts e resultados estão acessíveis pelos links.
2. Execute os dois comandos `verify` da seção 1. Espere 200 observações, dois warmups excluídos e correspondência de implementação e recálculo.
3. Abra o dashboard conforme a seção 3. Confira p95 de 850,10/3.454,21 ms, KS de 0,28 e PSI de 0,1652327448.
4. Confirme que o manual diferencia a análise da coleta preservada de uma nova coleta, que depende dos inputs originais.
5. Depois de publicar suas alterações, faça um clone em pasta nova e repita as seções 1 e 3 do README. Um clone do remoto anterior à publicação não conterá os arquivos novos desta entrega.

Após conferir, responda **“Organização para GitHub aprovada”**, ou indique ajustes. Vou aguardar sua validação antes da etapa final de revisão.
