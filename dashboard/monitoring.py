"""Local Streamlit presentation of the approved monitoring calculations."""

import io
from pathlib import Path
import sys
from threading import RLock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib
matplotlib.use("Agg")
import streamlit as st

from dice_viewer.monitoring.dashboard import (
    DEFAULT_PACKAGE, PackageError, download_artifacts, download_zip, load_package,
)
from dice_viewer.monitoring.datasets import ROOT
from dice_viewer.monitoring.plots import FACTORIES, STYLE, figure_metadata


@st.cache_resource
def render_lock():
    return RLock()


def number(value, digits=2):
    if value is None:
        return "Indisponível"
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def table(rows):
    st.dataframe(rows, hide_index=True, width="stretch")


def figure(bundle, name, alt):
    with render_lock(), matplotlib.rc_context(STYLE):
        chart = FACTORIES[name](bundle)
        output = io.BytesIO()
        chart.savefig(output, format="png", dpi=160, bbox_inches="tight", facecolor="white")
        chart.clear()
    st.image(output.getvalue(), width="stretch", alt=alt)


def choose_package():
    with st.sidebar:
        st.header("Pacote de monitoramento")
        st.caption("Dados preservados da coleta. A navegação funciona sem o servidor de inferência.")
        choices = [path.relative_to(ROOT).as_posix() for path in sorted((ROOT / "dashboard/packages").glob("*.json"))]
        with st.form("package_selection"):
            selected = st.selectbox("Pacote disponível", choices + ["Outro pacote local"],
                                    format_func=lambda value: "Entrega final · treino e validação" if value == DEFAULT_PACKAGE else value)
            custom = st.text_input("Caminho do descritor JSON", placeholder="runtime/minha-coleta/pacote.json",
                                   help="Usado ao selecionar Outro pacote local. Caminho relativo à raiz deste repositório.")
            submitted = st.form_submit_button("Abrir pacote", type="primary", width="stretch")
        if submitted:
            st.session_state["active_package"] = custom.strip() if selected == "Outro pacote local" else selected
        active = st.session_state.get("active_package", DEFAULT_PACKAGE)
        st.caption("Pacote em exibição")
        st.code(active or "Nenhum caminho informado", language=None)
        st.divider()
        st.caption("Referência: imagens de treino.\n\nProdução simulada: replay de validação.")
    return active


def latency(bundle):
    result = bundle["results"]
    st.header("Tempo de resposta")
    st.write("Cada duração vai até a leitura completa do corpo HTTP, antes do parse. Inclui respostas 200 e 404 completas; os warmups estão excluídos.")
    table([{"Medida": label, "Referência (ms)": number(result["latency"]["reference"]["overall"][key]),
            "Produção simulada (ms)": number(result["latency"]["production"]["overall"][key])}
           for label, key in (("Mediana", "median_ms"), ("IQR", "iqr_ms"), ("p90", "p90_ms"), ("p95", "p95_ms"), ("p99", "p99_ms"), ("Mínimo", "min_ms"), ("Máximo", "max_ms"))])
    view = st.radio("Visualização da latência", ["Boxplot", "Violino"], horizontal=True)
    name = "latency-boxplot" if view == "Boxplot" else "latency-violin"
    figure(bundle, name, f"{view} dos tempos de resposta em milissegundos, referência e produção simulada; amplitude completa e detalhe de 0 a 1.000 ms.")
    details = figure_metadata(bundle)["latency"]
    if view == "Boxplot":
        st.write(f"A caixa mostra Q1–Q3 e a linha indica a mediana. Os bigodes terminam nas observações dentro de 1,5 IQR; {details['reference']['outlier_count']} valores da referência e {details['production']['outlier_count']} da produção ficam fora deles. Todos continuam nos percentis. O losango marca p95.")
    else:
        st.write("O violino mostra densidade estimada por KDE gaussiana com Scott e 512 pontos de avaliação. Pontos representam durações reais; a linha marca a mediana. A largura é normalizada por conjunto e mostra concentração, sem representar o volume de pedidos.")
        st.caption(f"Bandwidth: referência {number(details['reference']['kde_bandwidth_ms'])} ms; produção {number(details['production']['kde_bandwidth_ms'])} ms. Suporte entre mínimo e máximo observados.")
    st.info("O painel até 1.000 ms é somente um zoom. O painel completo mantém os extremos. Compare a mediana e a cauda superior; a coleta não isola a causa das diferenças de latência.")
    st.caption("p90/p95/p99: nearest-rank. Quartis: interpolação linear. Mediana: média dos dois valores centrais quando N é par. Nenhum SLA contratual foi definido.")
    with st.expander("Tempos por status HTTP e de domínio"):
        table([{"Conjunto": "Referência" if dataset == "reference" else "Produção simulada",
                "Recorte": kind, "Status": status, "N": stats["n"], "p95 (ms)": number(stats["p95_ms"])}
               for dataset in ("reference", "production")
               for field, kind in (("by_http_status", "HTTP"), ("by_domain_status", "Domínio"))
               for status, stats in result["latency"][dataset][field].items()])


def input_drift(bundle):
    ks = bundle["results"]["input_ks"]
    st.header("Entrada · brilho médio da imagem")
    st.write("O brilho médio normalizado entre 0 e 1 é uma variável contínua. Cada imagem fornece uma média; a análise compara essas médias, sem contar pixels como observações independentes.")
    st.metric("Distância KS", number(ks["distance"], 4))
    point = next(row for row in ks["ecdf"] if row["value"] == ks["at_value"])
    figure(bundle, "brightness-ecdf", f"ECDFs de brilho médio de referência e produção; diferença máxima {number(ks['distance'], 4)}, com {number(point['reference_cdf'] * 100, 0)}% e {number(point['production_cdf'] * 100, 0)}% acumulados no mesmo ponto.")
    direction = ("A produção acumula mais imagens até esse brilho." if point['production_cdf'] > point['reference_cdf']
                 else "A referência acumula mais imagens até esse brilho." if point['reference_cdf'] > point['production_cdf']
                 else "As frações acumuladas coincidem nesse ponto.")
    st.write(f"Em brilho {number(ks['at_value'], 8)}, as frações acumuladas são {number(point['reference_cdf'] * 100, 0)}% e {number(point['production_cdf'] * 100, 0)}%. A separação máxima é de {number(ks['distance'] * 100, 0)} pontos percentuais. {direction}")
    st.caption(f"N referência: {ks['n_reference']} · N produção: {ks['n_production']}. Sem p-valor ou limiar automático de alerta.")
    with st.expander("Valores acumulados usados no KS"):
        table(ks["ecdf"])


def output_drift(bundle):
    psi = bundle["results"]["output_psi"]
    st.header("Saída · quantidade de dados detectados")
    st.write("A contagem predita usa categorias fixas de 0 a 8. Zero é uma resposta válida no_candidates; uma ausência não é convertida em zero.")
    st.metric("Population Stability Index · PSI", number(psi["psi"], 8))
    dominant = max(psi["table"], key=lambda row: row["psi_contribution"])
    figure(bundle, "count-psi", f"Contagens por categoria de zero a oito e contribuições ao PSI; categoria {dominant['category']} com maior contribuição observada, {number(dominant['psi_contribution'], 8)}.")
    st.write(f"A categoria {dominant['category']} contribui com {number(dominant['psi_contribution'], 8)} para o PSI total. As barras de frequência usam contagens brutas; o índice usa proporções após adicionar alpha={number(psi['alpha'], 1)} a cada contagem e renormalizar.")
    st.caption("PSI = KL(referência || produção) + KL(produção || referência), com logaritmo natural e sem fator 1/2. O índice descreve a saída do modelo e não mede acurácia. Não há classificação automática em faixas de risco.")
    table(psi["table"])


def provenance(package):
    result = package["bundle"]["results"]
    st.header("Populações e rastreabilidade")
    quality = result["population"]["quality"]
    table([{"Conjunto": "Referência" if name == "reference" else "Produção simulada",
            "Pedidos medidos": block["measured_requests"], "Grupos": block["groups"],
            "Inputs únicos": block["unique_inputs"], "Warmups excluídos": block["warmup_excluded"]}
           for name, block in quality.items()])
    st.subheader("Elegibilidade e ausências")
    table([{"Conjunto": name, "Variável": variable, "Válidos": value["eligible"],
            "Excluídos": value["excluded"], "Taxa de exclusão": f"{number(value['exclusion_rate'] * 100)}%",
            "Motivos": str(value["reasons"]) if value["reasons"] else "Nenhuma ausência"}
           for name, block in quality.items() for variable, value in block["variables"].items()])
    st.subheader("Versões e origem")
    st.json({"origem": result["source"], "metodos": result["methods"],
             "descritor_sha256": package["descriptor_sha256"],
             "analise_manifest_sha256": package["verification"]["manifest_sha256"],
             "ambiente_dashboard": package["runtime"]}, expanded=False)
    st.caption("Os campos manual_validation e stage5_authorized dos downloads preservam o estado histórico da captura estatística. As aprovações posteriores estão registradas no plano e nos relatórios de etapa.")
    st.subheader("Limitações da leitura")
    st.write("O replay de validação simula produção e contém imagens relacionadas por grupo. Não representa todo o tráfego real com vários dados. A referência foi coletada antes da produção, e cache, workloads e resultados HTTP podem influenciar latência. KS e PSI não demonstram perda de acurácia nem concept drift.")
    with st.expander("Limitações completas do protocolo"):
        for limitation in result["limitations"]:
            st.write(f"• {limitation}")


def downloads(package):
    st.header("Exportar os resultados")
    st.write("Os downloads usam os mesmos bytes JSON/CSV da análise verificada. O ZIP reúne seis arquivos; não inclui imagens de entrada nem credenciais.")
    payloads = download_artifacts(package)
    st.download_button("Baixar todos os resultados · ZIP", download_zip(payloads), "monitoramento-resultados.zip",
                       "application/zip", type="primary", on_click="ignore")
    names = {"results.json": "Resultados completos · JSON", "observations.jsonl": "Observações · JSONL",
             "observations.csv": "Observações · CSV", "latency.csv": "Estatísticas de latência · CSV",
             "ecdf.csv": "ECDF do brilho · CSV", "psi.csv": "Contribuições ao PSI · CSV"}
    for name, payload in payloads.items():
        mime = "text/csv" if name.endswith(".csv") else "application/x-ndjson" if name.endswith(".jsonl") else "application/json"
        st.download_button(names[name], payload, name, mime, key=f"download_{name}", on_click="ignore")


def main():
    st.set_page_config(page_title="Monitoramento MLOps · RPG Dice", layout="wide")
    active = choose_package()
    st.title("Monitoramento do reconhecimento")
    st.caption("RPG Dice · entrega final de MLOps · POST /v1/recognize")
    try:
        package = load_package(active)
    except PackageError as exc:
        st.error(str(exc))
        st.caption(f"Estado: {exc.code}. Selecione o pacote da entrega final na barra lateral para retornar.")
        if exc.detail:
            with st.expander("Detalhes da conferência"):
                st.code(exc.detail, language=None)
        st.stop()
    result = package["bundle"]["results"]
    st.caption(f"Release {result['source']['release_id']} · CPU · referência {result['latency']['reference']['overall']['n']} imagens / produção simulada {result['latency']['production']['overall']['n']} imagens")
    st.success("Pacote íntegro · coleta reconciliada e cálculos reproduzidos")
    st.caption("Conferência técnica de arquivos e cálculos. As validações manuais estão registradas nos relatórios de etapa.")
    section = st.radio("Seção do monitoramento", ["Latência", "Entrada · KS", "Saída · PSI", "Populações e versões", "Downloads"], horizontal=True)
    st.divider()
    if section == "Latência":
        latency(package["bundle"])
    elif section == "Entrada · KS":
        input_drift(package["bundle"])
    elif section == "Saída · PSI":
        output_drift(package["bundle"])
    elif section == "Populações e versões":
        provenance(package)
    else:
        downloads(package)


if __name__ == "__main__":
    main()
