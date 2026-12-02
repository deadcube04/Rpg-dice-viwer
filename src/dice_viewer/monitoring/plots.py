"""Static scientific figures from the shared, verified monitoring result bundle."""

import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import numpy as np


FIGURE_VERSION = "monitoring-figures-v1"
DATASETS = ("reference", "production")
LABELS = {"reference": "Referência · treino", "production": "Produção simulada · validação"}
COLORS = {"reference": "#286c94", "production": "#c26830"}
ZOOM_MAX_MS = 1000.0
KDE_POINTS = 512
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 10.5, "axes.titlesize": 12,
    "axes.labelsize": 11, "text.color": "#202a32", "axes.labelcolor": "#202a32",
    "axes.edgecolor": "#9aa3aa", "xtick.color": "#3b454c", "ytick.color": "#3b454c",
    "figure.facecolor": "white", "axes.facecolor": "white", "svg.fonttype": "none",
    "svg.hashsalt": FIGURE_VERSION,
}


def _fmt(value, digits=2):
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def latency_values(bundle):
    return {name: [row["latency_ms"] for row in bundle["observations"]
                   if row["dataset_id"] == name and row["latency_exclusion"] is None]
            for name in DATASETS}


def figure_metadata(bundle):
    values, results = latency_values(bundle), bundle["results"]
    data = {}
    for name in DATASETS:
        sample = values[name]
        stats = results["latency"][name]["overall"]
        if stats["n"] != len(sample):
            raise ValueError("Figure population differs from the statistical summary")
        if not sample:
            data[name] = {"n": 0, "status": "unavailable", "kde_status": "unavailable", "fliers": []}
            continue
        low = stats["q1_ms"] - 1.5 * stats["iqr_ms"]
        high = stats["q3_ms"] + 1.5 * stats["iqr_ms"]
        inside = [value for value in sample if low <= value <= high]
        fliers = sorted(value for value in sample if value < low or value > high)
        estimable = len(sample) >= 2 and min(sample) != max(sample)
        factor = len(sample) ** (-1 / 5) if estimable else None
        bandwidth = float(np.std(sample, ddof=1)) * factor if estimable else None
        data[name] = {
            "n": len(sample), "status": "ok", "q1_ms": stats["q1_ms"], "q3_ms": stats["q3_ms"],
            "median_ms": stats["median_ms"], "p95_ms": stats["p95_ms"],
            "lower_fence_ms": low, "upper_fence_ms": high,
            "whislo_ms": min(inside), "whishi_ms": max(inside), "fliers": fliers,
            "outlier_count": len(fliers), "min_ms": min(sample), "max_ms": max(sample),
            "kde_status": "estimated" if estimable else "unavailable_constant_or_insufficient",
            "kde_factor": factor, "kde_bandwidth_ms": bandwidth,
            "kde_evaluation_range_ms": [min(sample), max(sample)],
        }
    return {
        "figure_version": FIGURE_VERSION, "latency": data,
        "latency_population": results["methods"]["latency_population"],
        "warmup_excluded": results["population"]["warmup_excluded"],
        "boxplot": {"whisker_rule": "extreme_observations_inside_q1_q3_plus_minus_1.5_iqr",
                    "quartiles_source": "approved_statistical_core", "outliers_removed": False},
        "violin": {"bw_method": "scott", "points": KDE_POINTS,
                   "width_normalization": "each_violin_peak", "scatter_seed": 42,
                   "evaluation_support": "observed_minimum_to_maximum; no_negative_durations",
                   "fallback": "points_and_median_for_constant_or_insufficient_samples"},
        "central_panel": {"ylim_ms": [0, ZOOM_MAX_MS], "purpose": "visual_zoom_only; full_range_panel_keeps_every_observation"},
        "input_ks": {key: results["input_ks"][key] for key in ("distance", "at_value", "n_reference", "n_production")},
        "output_psi": {"psi": results["output_psi"]["psi"], "alpha": results["output_psi"]["alpha"],
                       "categories": results["output_psi"]["categories"],
                       "reference_counts": [row["reference_count"] for row in results["output_psi"]["table"]],
                       "production_counts": [row["production_count"] for row in results["output_psi"]["table"]]},
    }


def _frame(title, subtitle, *, size=(12, 6.4)):
    figure = Figure(figsize=size, facecolor="white")
    axes = figure.subplots(1, 2)
    figure.subplots_adjust(left=0.085, right=0.975, bottom=0.21, top=0.77, wspace=0.27)
    figure.suptitle(title, x=0.085, y=0.97, ha="left", fontsize=18, fontweight="bold")
    figure.text(0.085, 0.895, subtitle, ha="left", fontsize=10.3, color="#53626b")
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
        axis.set_axisbelow(True)
        axis.grid(axis="y", color="#dce1e5", linewidth=0.7)
    return figure, axes


def _latency_axes(axes, data):
    maximum = max((item.get("max_ms", 0) for item in data.values()), default=ZOOM_MAX_MS)
    for index, axis in enumerate(axes):
        axis.set_xticks([1, 2], [f"{LABELS[name]}\nN={data[name]['n']}" for name in DATASETS])
        axis.set_xlim(0.4, 2.6)
        axis.set_ylabel("Tempo de resposta (ms)")
        axis.yaxis.set_major_locator(MaxNLocator(nbins=6))
        axis.set_ylim(0, max(1, maximum * 1.09) if index == 0 else ZOOM_MAX_MS)
    axes[0].set_title("Amplitude completa · todos os extremos", loc="left", pad=13)
    axes[1].set_title("Detalhe central · 0–1.000 ms", loc="left", pad=13)


def latency_boxplot(bundle):
    data = figure_metadata(bundle)["latency"]
    with mpl.rc_context(STYLE):
        figure, axes = _frame("Tempo de resposta · boxplot", f"POST /v1/recognize · CPU · N={data['reference']['n']} referência e N={data['production']['n']} produção · warmups excluídos")
        for axis in axes:
            for position, name in enumerate(DATASETS, 1):
                item, color = data[name], COLORS[name]
                if item["n"] == 0:
                    axis.text(position, 0.5, "Sem observações", transform=axis.get_xaxis_transform(), ha="center")
                    continue
                geometry = {"med": item["median_ms"], "q1": item["q1_ms"], "q3": item["q3_ms"],
                            "whislo": item["whislo_ms"], "whishi": item["whishi_ms"], "fliers": item["fliers"]}
                axis.bxp([geometry], positions=[position], widths=0.52, manage_ticks=False,
                         orientation="vertical", patch_artist=True, showfliers=True,
                         boxprops={"facecolor": color, "edgecolor": color, "alpha": 0.32},
                         medianprops={"color": "#202a32", "linewidth": 2},
                         whiskerprops={"color": color, "linewidth": 1.4}, capprops={"color": color},
                         flierprops={"marker": "o", "markersize": 4.2, "markerfacecolor": "white", "markeredgecolor": color})
                axis.scatter(position, item["p95_ms"], marker="D", s=35, facecolors="white", edgecolors=color, zorder=5)
        _latency_axes(axes, data)
        axes[0].legend(handles=[Line2D([], [], marker="D", linestyle="none", color="#46535d", markerfacecolor="white", label="p95 nearest-rank")], frameon=False, loc="upper right", fontsize=9)
        figure.text(0.085, 0.075, "Caixa: Q1–Q3; linha: mediana. Bigodes: observações dentro de 1,5 IQR. Círculos: valores fora dos bigodes.", fontsize=9.1)
        figure.text(0.085, 0.035, "O painel direito é um recorte visual; nenhum extremo foi removido da população ou dos cálculos.", fontsize=9.1, color="#53626b")
        return figure


def latency_violin(bundle):
    values, data = latency_values(bundle), figure_metadata(bundle)["latency"]
    with mpl.rc_context(STYLE):
        figure, axes = _frame("Tempo de resposta · violino", f"N={data['reference']['n']} referência e N={data['production']['n']} produção · KDE gaussiana · largura normalizada por conjunto")
        offsets = {name: np.random.default_rng(42 + index).uniform(-0.07, 0.07, len(values[name]))
                   for index, name in enumerate(DATASETS)}
        for axis in axes:
            for position, name in enumerate(DATASETS, 1):
                item, sample, color = data[name], values[name], COLORS[name]
                if item["kde_status"] == "estimated":
                    parts = axis.violinplot([sample], positions=[position], widths=0.7, points=KDE_POINTS,
                                            bw_method="scott", orientation="vertical", showextrema=False, showmedians=False)
                    for body in parts["bodies"]:
                        body.set_facecolor(color)
                        body.set_edgecolor(color)
                        body.set_alpha(0.28)
                else:
                    axis.text(position, 0.7, "KDE indisponível", transform=axis.get_xaxis_transform(), ha="center", fontsize=9)
                if sample:
                    axis.scatter(position + offsets[name], sample, s=9, color=color, alpha=0.5, linewidths=0, zorder=3)
                    axis.hlines(item["median_ms"], position - 0.17, position + 0.17, color="#202a32", linewidth=2, zorder=4)
        _latency_axes(axes, data)
        figure.text(0.085, 0.075, f"Scott · {KDE_POINTS} pontos de avaliação · suporte entre mínimo e máximo observados · pontos: durações reais; linha: mediana.", fontsize=9.1)
        figure.text(0.085, 0.035, "Largura mostra concentração estimada, não volume de pedidos. O recorte central não altera a amostra.", fontsize=9.1, color="#53626b")
        return figure


def brightness_ecdf(bundle):
    ks = bundle["results"]["input_ks"]
    with mpl.rc_context(STYLE):
        figure, axes = _frame("Brilho da imagem · distância KS", f"Uma média por imagem · N={ks['n_reference']} referência e N={ks['n_production']} produção · D={_fmt(ks['distance'])}")
        grid = ks["ecdf"]
        x = [0] + [row["value"] for row in grid] + [1]
        for name, field in (("reference", "reference_cdf"), ("production", "production_cdf")):
            axes[0].step(x, [0] + [row[field] for row in grid] + [1], where="post", color=COLORS[name], linewidth=1.8, label=LABELS[name])
        maximum = next(row for row in grid if row["value"] == ks["at_value"])
        at = maximum["value"]
        low, high = sorted([maximum["reference_cdf"], maximum["production_cdf"]])
        axes[0].vlines(at, low, high, color="#8d3c4f", linewidth=3)
        axes[0].annotate(f"D = {_fmt(ks['distance'])}\n{maximum['reference_cdf']:.0%} vs {maximum['production_cdf']:.0%}",
                         (at, (low + high) / 2), xytext=(0.12, 0.72), textcoords="axes fraction",
                         arrowprops={"arrowstyle": "-", "color": "#733344"}, fontsize=10, color="#733344")
        axes[0].set_title("Distribuições acumuladas empíricas", loc="left", pad=13)
        axes[0].set_ylabel("Fração acumulada de imagens")
        axes[0].legend(loc="upper left", frameon=False, fontsize=9)
        delta = [0] + [row["absolute_difference"] for row in grid] + [0]
        axes[1].step(x, delta, where="post", color="#5c6975", linewidth=1.8)
        axes[1].axhline(ks["distance"], color="#8d3c4f", linestyle=":", linewidth=1.2)
        axes[1].scatter(at, ks["distance"], color="#8d3c4f", s=35, zorder=3)
        axes[1].annotate(f"máximo = {_fmt(ks['distance'])}", (at, ks["distance"]), xytext=(0, 12), textcoords="offset points", ha="center", color="#733344")
        axes[1].set_title("Diferença absoluta entre as ECDFs", loc="left", pad=13)
        axes[1].set_ylabel("|F referência − F produção|")
        for axis in axes:
            axis.set(xlim=(0, 1), ylim=(0, 1), xlabel="Brilho médio normalizado (0–1)")
        figure.text(0.085, 0.075, f"Máximo em brilho {_fmt(at, 4)}: {maximum['reference_le_count']} de {ks['n_reference']} vs {maximum['production_le_count']} de {ks['n_production']} imagens acumuladas.", fontsize=9.2)
        figure.text(0.085, 0.035, "Sem p-valor ou limiar de alerta. A variável é a média por imagem, não a luminância de cada pixel.", fontsize=9.1, color="#53626b")
        return figure


def count_psi(bundle):
    psi = bundle["results"]["output_psi"]
    table = psi["table"]
    with mpl.rc_context(STYLE):
        figure, axes = _frame("Quantidade detectada · estabilidade da saída", f"Categorias fixas 0–8 · N={psi['n_reference']} referência e N={psi['n_production']} produção · PSI={_fmt(psi['psi'], 5)} · alpha={_fmt(psi['alpha'], 1)}")
        x = np.arange(len(table))
        for shift, name, field in ((-0.19, "reference", "reference_count"), (0.19, "production", "production_count")):
            bars = axes[0].bar(x + shift, [row[field] for row in table], width=0.36, color=COLORS[name], label=LABELS[name])
            axes[0].bar_label(bars, labels=[str(row[field]) if row[field] else "" for row in table], padding=3, fontsize=9)
        axes[0].set(ylim=(0, 112), ylabel="Imagens (contagem)")
        axes[0].set_title("Frequências brutas observadas", loc="left", pad=13)
        axes[0].legend(frameon=False, loc="upper right", fontsize=9)
        bars = axes[1].bar(x, [row["psi_contribution"] for row in table], width=0.6, color="#756380")
        axes[1].bar_label(bars, labels=[_fmt(row["psi_contribution"], 4) if row["psi_contribution"] else "" for row in table], padding=4, fontsize=9)
        axes[1].set_ylim(0, max(0.01, max(row["psi_contribution"] for row in table) * 1.24))
        axes[1].set_ylabel("Contribuição ao PSI")
        axes[1].set_title("Contribuição de cada categoria", loc="left", pad=13)
        for axis in axes:
            axis.set_xticks(x, [str(row["category"]) for row in table])
            axis.set_xlabel("Dados detectados por requisição")
        figure.text(0.085, 0.075, "Barras à esquerda são contagens reais. O cálculo à direita usa proporções suavizadas e logaritmo natural.", fontsize=9.1)
        figure.text(0.085, 0.035, "Zero corresponde a no_candidates válido; ausência não virou zero. Contagem predita não equivale à anotação verdadeira.", fontsize=9.1, color="#53626b")
        return figure


FACTORIES = {"latency-boxplot": latency_boxplot, "latency-violin": latency_violin,
             "brightness-ecdf": brightness_ecdf, "count-psi": count_psi}
