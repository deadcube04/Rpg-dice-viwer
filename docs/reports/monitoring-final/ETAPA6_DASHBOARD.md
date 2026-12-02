# Etapa 6 — dashboard local de monitoramento

Data: 26/11/2026. **Implementada; validação manual pendente.** O usuário aprovou a etapa 5 com “pode seguir”, autorizando esta implementação. A etapa 7 aguarda a aprovação do dashboard.

## Resultado e implementação

O [dashboard Streamlit](../../../dashboard/monitoring.py) apresenta cinco seções: latência com p90/p95/p99 e alternância entre boxplot e violino; entrada com ECDF/KS; saída com frequências/PSI; populações e versões; downloads. A barra lateral permite escolher um descritor de pacote local. O [descritor padrão](../../../dashboard/packages/final-v1.json) relaciona a coleta da etapa 3 à análise da etapa 4.

O [carregador](../../../src/dice_viewer/monitoring/dashboard.py) verifica integridade e reproduz os cálculos com o mesmo núcleo aprovado. As figuras usam as funções da etapa 5. Downloads individuais e ZIP em memória contêm os seis artefatos JSON/CSV da análise, sem fórmulas próprias, novas requisições ou gravação em logs. A renderização Matplotlib usa lock compartilhado para evitar concorrência entre sessões.

O ambiente `dashboard/.venv` é separado de `analysis/.venv` e da inferência. Streamlit 1.67.0, Python 3.11, Matplotlib 3.11.2, NumPy 2.4.6 e suas dependências estão registrados no [manifesto](../../../dashboard/pyproject.toml) e no [lock](../../../dashboard/uv.lock). A configuração local limita o bind a 127.0.0.1 e desativa estatísticas de uso. O código não reinicia os containers ao abrir ou navegar.

Mensagens específicas cobrem caminho/JSON inválido, arquivo ausente, esquema desconhecido, versão incompatível, amostra insuficiente, coleta incompleta e pacote inconsistente. Uma falha impede a exibição dos números; não conserva silenciosamente os resultados do pacote anterior. O protocolo exige 100 observações válidas por variável e conjunto.

## Conferências e limites

Foram conferidas a compilação dos arquivos novos e a inspeção offline do pacote real pela CLI. Os números reproduzidos são os mesmos da etapa 4: 200 observações, dois warmups excluídos, p95 de 850,10/3.454,21 ms, KS 0,28 e PSI 0,1652327448. Os seis downloads e as seis entradas do ZIP em memória foram comparados por SHA-256 com os arquivos da análise preservada: todos coincidiram. O servidor local foi iniciado em 127.0.0.1:8501. O [registro técnico da conferência](../../evidence/monitoring-final/stage6/inspection.json) e seu [manifesto](../../evidence/monitoring-final/stage6/manifest.json) preservam versões e hashes da implementação desta etapa.

A inspeção via aplicativo nativo Opera confirmou a interface e a tabela de latências, com os mesmos valores da análise preservada. A descoberta de navegadores estava indisponível, mas o acesso pelo aplicativo nativo funcionou. Não se afirma que todas as seções e estados de erro tenham sido percorridos visualmente; a conferência manual completa permanece pendente. Não foram criados ou executados testes automatizados, conforme as regras do projeto.

## Como repetir a validação manual

Na raiz `C:\MLops-dice-viwer\dice-viwer`:

```powershell
uv sync --project dashboard --locked --system-certs
dashboard\.venv\Scripts\python.exe tools/dashboard.py
dashboard\.venv\Scripts\python.exe -m streamlit run dashboard/monitoring.py --server.address 127.0.0.1 --server.port 8501
```

A CLI deve informar `status: ok`, `verification.observations: 200`, `deterministic_recalculation_matches: true` e seis nomes em `download_files`. Abra <http://127.0.0.1:8501> e confira:

1. **Latência:** p90 669,41/811,40 ms; p95 850,10/3.454,21 ms; p99 3.322,83/3.971,89 ms. Alterne boxplot/violino e confirme a explicação dos extremos e do zoom.
2. **Entrada · KS:** distância 0,28, ponto de brilho 0,67993397 e frações acumuladas 63%/91%.
3. **Saída · PSI:** índice 0,16523274; categorias 0–8; alpha 0,5; categoria zero com 2/10 imagens.
4. **Populações e versões:** 100 inputs únicos por conjunto, grupos 40/33, nenhuma exclusão nas variáveis, release e versões visíveis.
5. **Downloads:** baixe o ZIP, abra `results.json` e compare com o artefato preservado da etapa 4. Há seis arquivos, incluindo tempos individuais em `observations.csv`.
6. **Seleção e recuperação:** selecione “Outro pacote local”, informe `dashboard/packages/ausente.json` e clique em “Abrir pacote”. Deve aparecer `arquivo_ausente`, sem os resultados anteriores. Usando `config/monitoring-final.json` como descritor, deve aparecer `esquema_desconhecido`. Retorne ao pacote “Entrega final · treino e validação” e abra novamente.

Para encerrar uma execução iniciada no terminal, use Ctrl+C. Se a porta já estiver ocupada por uma instância deste painel, use a existente ou outra porta, por exemplo `--server.port 8502`; não encerre processos desconhecidos.

Os campos de aprovação dentro dos downloads são registros históricos da captura; as aprovações posteriores permanecem neste documento e no [plano](../../plans/PLANO_ENTREGA_FINAL_MLOPS.md). O bônus depende da avaliação acadêmica do dashboard entregue.

Referências técnicas consultadas pelo Context7: [Streamlit](https://github.com/streamlit/docs), incluindo [layout e widgets](https://docs.streamlit.io/develop/api-reference) e [downloads](https://docs.streamlit.io/develop/api-reference/widgets/st.download_button). A versão instalada foi conferida nos [metadados oficiais do PyPI](https://pypi.org/project/streamlit/1.67.0/).

Após a conferência, responda **“Etapa 6 aprovada”**, ou indique o ajuste necessário. Vou aguardar essa validação antes de iniciar o manual consolidado e o pacote da etapa 7.
