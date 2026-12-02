"""Static figure export and brief report, using the unchanged statistical core."""

import argparse
from datetime import date, datetime, timezone
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
import tomllib

import matplotlib

matplotlib.use("Agg")

from .datasets import ROOT, read_json, sha256, within, write_json
from .plots import FACTORIES, FIGURE_VERSION, STYLE, figure_metadata
from .report import build_results, verify_analysis


DPI = 220
SOURCE_FILES = ("src/dice_viewer/monitoring/plots.py", "src/dice_viewer/monitoring/publication.py",
                "tools/figures.py", "analysis/pyproject.toml", "analysis/uv.lock")


def _relative(target, report):
    return Path(os.path.relpath(target, report.parent)).as_posix()


def _fmt(value, digits=2):
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def environment():
    lock = tomllib.loads((ROOT / "analysis/uv.lock").read_text(encoding="utf-8"))
    packages = {item["name"]: item["version"] for item in lock["package"] if "virtual" not in item["source"]}
    actual = {name: version(name) for name in packages}
    if actual != packages:
        raise ValueError("Use the isolated analysis environment with its locked versions")
    return {"python": sys.version.split()[0], "packages": actual, "backend": "Agg"}


def brief_report(bundle, details, figure_directory, report, analysis, collection, report_date):
    result = bundle["results"]
    ref, prod = (result["latency"][name]["overall"] for name in ("reference", "production"))
    ks, psi = result["input_ks"], result["output_psi"]
    point = next(row for row in ks["ecdf"] if row["value"] == ks["at_value"])
    figures = {name: _relative(figure_directory / f"{name}.png", report) for name in FACTORIES}
    evidence = _relative(analysis / "results.json", report)
    data = _relative(collection / "validation.json", report)
    methods = _relative(ROOT / "docs/reports/monitoring-final/ETAPA4_ESTATISTICAS.md", report)
    rows = "\n".join(f"| {label} | {_fmt(ref[key])} | {_fmt(prod[key])} |" for label, key in (
        ("Mediana", "median_ms"), ("IQR", "iqr_ms"), ("p90", "p90_ms"), ("p95", "p95_ms"), ("p99", "p99_ms")))
    ref_box, prod_box = details["latency"]["reference"], details["latency"]["production"]
    quality = result["population"]["quality"]
    http_counts = {name: {code: block["n"] for code, block in result["latency"][name]["by_http_status"].items()}
                   for name in ("reference", "production")}
    dominant = max(psi["table"], key=lambda row: row["psi_contribution"])
    return f"""# Relatório breve — monitoramento MLOps do RPG Dice

Data: {date.fromisoformat(report_date).strftime('%d/%m/%Y')}. Endpoint: **POST /v1/recognize**. Execução em CPU, release `{result['source']['release_id']}`.

## Procedimento

Enviamos separadamente {ref['n']} imagens efetivamente usadas no treino como referência e outras {prod['n']} usadas na validação como produção simulada, sem novas transformações. A seleção com seed 42 cobriu {quality['reference']['groups']} grupos de treino e {quality['production']['groups']} de validação. A validação representa um replay plausível de cenas de um dado, sem reivindicar tráfego real ou generalização inédita.

A carga foi sequencial, sem retry, com concorrência 1 e um warmup por conjunto excluído da análise. As {result['population']['measured_observations']} respostas medidas foram completas e relacionadas aos logs por IDs; houve {http_counts['reference'].get('200', 0)}/{http_counts['production'].get('200', 0)} respostas HTTP 200 e {http_counts['reference'].get('404', 0)}/{http_counts['production'].get('404', 0)} respostas 404/no_candidates na referência/produção, respectivamente, sem timeouts ou 5xx. Foram mantidos tempos, corpos contratuais, características de entrada e versões. A [coleta preservada]({data}) e os [resultados completos]({evidence}) permitem rastrear as contas.

## Tempo de resposta

Tempos individuais do cliente em milissegundos, até a leitura completa do corpo HTTP, antes do parse. Percentis nearest-rank; quartis por interpolação linear; extremos preservados. Cada coluna contém N=100, incluindo 404 completos.

| Medida (ms) | Referência | Produção simulada |
| --- | ---: | ---: |
{rows}

Ao menos 95% das respostas observadas ficaram até {_fmt(ref['p95_ms'])} ms na referência e {_fmt(prod['p95_ms'])} ms na produção simulada. A mediana variou menos que a cauda superior. Não há SLA contratual definido; estes são resultados da coleta, não um diagnóstico causal de infraestrutura.

![Boxplot das respostas HTTP]({figures['latency-boxplot']})

**Boxplot:** a caixa representa Q1–Q3 e a linha central, a mediana. Os bigodes terminam nas observações dentro de 1,5 IQR; {ref_box['outlier_count']} e {prod_box['outlier_count']} valores ficaram fora deles. Esses valores continuam nos percentis. O painel completo revela a cauda, enquanto o detalhe até 1.000 ms facilita ler o centro. O recorte é apenas visual.

![Violino das respostas HTTP]({figures['latency-violin']})

**Violino:** a maior largura identifica concentração estimada de durações; pontos mostram os valores reais e a linha, a mediana. A KDE gaussiana usa Scott e 512 pontos, entre mínimo e máximo observados. Cada largura máxima é normalizada separadamente: não indica mais pedidos. A concentração central e a cauda alongada reforçam a diferença entre mediana e percentis altos. A forma é suavizada e depende do bandwidth.

## Distribuições de entrada e saída

Para a entrada contínua, comparamos uma média de brilho por imagem pela distância KS: **D={_fmt(ks['distance'])}**. Em brilho {_fmt(ks['at_value'], 4)}, a ECDF acumula {point['reference_le_count']} de {ks['n_reference']} imagens da referência e {point['production_le_count']} de {ks['n_production']} da produção: diferença de {_fmt(100 * ks['distance'], 0)} pontos percentuais. Não calculamos p-valor por causa da dependência dentro dos grupos. Veja a [figura das ECDFs]({figures['brightness-ecdf']}).

Para a saída, usamos a contagem detectada em categorias fixas 0–8. O **PSI={_fmt(psi['psi'], 5)}** foi calculado com alpha={_fmt(psi['alpha'], 1)} adicionado às contagens, renormalização e log natural. O PSI equivale à soma das duas KL sobre essas proporções positivas. A categoria {dominant['category']} passou de {dominant['reference_count']} para {dominant['production_count']} respostas e teve a maior contribuição. Zeros são no_candidates válidos; não são ausências. Veja [frequências e contribuições]({figures['count-psi']}) e o [método detalhado]({methods}).

## Limites

KS e PSI descrevem diferenças de distribuição; não medem acurácia ou provam concept drift. As imagens relacionadas não são 100 grupos independentes, e o replay de validação não representa todo o uso com vários dados. A ordem referência→produção e os workloads podem afetar latência. Não foram aplicados limiares universais de alerta, ajuste de confiança ou retreino automático.

## Referências indicadas e técnicas

- Gallindo: [serviço BentoML](https://github.com/lgallindo/bentoML-processamento-imagens/blob/main/service.py), [aula KS](https://github.com/lgallindo/bentoML-processamento-imagens/tree/main/003_ks_drift_alert_streamlit) e [aula PSI](https://github.com/lgallindo/bentoML-processamento-imagens/tree/main/008_psi_drift_alert_streamlit); [app KS](https://ks-drift-alert.streamlit.app/) e [app PSI](https://psi-drift-alert.streamlit.app/).
- [KS biamostral](https://pt.wikipedia.org/wiki/Teste_Kolmogorov-Smirnov#Teste_Kolmogorov-Smirnov_biamostral) e [KL simetrizada](https://en.wikipedia.org/wiki/Kullback%E2%80%93Leibler_divergence#Symmetrised_divergence), Wikipédia.
- [Percentis e quartis](https://didatica.tech/o-que-e-percentil-quartil-e-como-calcular/), Didática Tech; [boxplot](https://blog.betrybe.com/estatistica/boxplot/), Trybe; [violin plot](https://medium.com/@leonardo.leotc/entendendo-o-violin-plot-d6a5c4cc9bcc), Leonardo Cândido.
- Matplotlib 3.11: [bxp](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.bxp.html) e [violinplot](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.violinplot.html). O código público das aulas e as fontes técnicas sustentam a implementação; os apps e o artigo Medium constam como material indicado, sem alegação de consulta integral.
"""


def _bundle(collection, analysis):
    validation = verify_analysis(collection, analysis)
    if not validation["deterministic_recalculation_matches"]:
        raise ValueError("Analysis differs from the approved core")
    return build_results(collection)


def generate(collection, analysis, output, report, report_date):
    date.fromisoformat(report_date)
    for destination in (output, report):
        if destination.exists() or not destination.is_relative_to(ROOT):
            raise ValueError("Use new figure and report destinations inside the project")
        if destination.is_relative_to(collection) or destination.is_relative_to(analysis):
            raise ValueError("Do not write inside a frozen source collection/analysis")
    rendering = environment()
    bundle = _bundle(collection, analysis)
    details = figure_metadata(bundle)
    output.mkdir(parents=True, exist_ok=False)
    with matplotlib.rc_context(STYLE):
        for name, factory in FACTORIES.items():
            figure = factory(bundle)
            figure.savefig(output / f"{name}.png", dpi=DPI, facecolor="white", bbox_inches="tight",
                           metadata={"Software": "RPG Dice monitoring"})
            figure.savefig(output / f"{name}.svg", facecolor="white", bbox_inches="tight",
                           metadata={"Date": None, "Creator": "RPG Dice monitoring"})
            figure.clear()
    write_json(output / "figures.json", details)
    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(brief_report(bundle, details, output, report, analysis, collection, report_date))
    write_json(output / "manifest.json", {
        "schema_version": 1, "figure_version": FIGURE_VERSION,
        "created_at_utc": datetime.now(timezone.utc).isoformat(), "report_date": report_date,
        "manual_validation": "pending", "stage6_authorized": False,
        "collection_manifest_sha256": sha256(collection / "manifest.json"),
        "analysis_manifest_sha256": sha256(analysis / "manifest.json"),
        "report": {"path": report.relative_to(ROOT).as_posix(), "sha256": sha256(report)},
        "files": {file.name: sha256(file) for file in sorted(output.iterdir()) if file.is_file()},
        "source_files": {name: sha256(ROOT / name) for name in SOURCE_FILES},
        "environment": rendering, "png_dpi": DPI,
        "note": "Integrity snapshot, not human approval. Image hashes check stored files; geometry is independently reconstructed from the shared core.",
    })
    return verify_figures(collection, analysis, output)


def verify_figures(collection, analysis, directory):
    manifest = read_json(directory / "manifest.json")
    if manifest.get("figure_version") != FIGURE_VERSION:
        raise ValueError("Unsupported figure version")
    expected = set(manifest["files"])
    found = {file.relative_to(directory).as_posix() for file in directory.rglob("*") if file.is_file()}
    if found != expected | {"manifest.json"}:
        raise ValueError("Missing or unexpected figure artifacts")
    for name, checksum in manifest["files"].items():
        if sha256(within(directory, name)) != checksum:
            raise ValueError("Figure artifact changed: " + name)
    if (manifest["collection_manifest_sha256"] != sha256(collection / "manifest.json")
            or manifest["analysis_manifest_sha256"] != sha256(analysis / "manifest.json")):
        raise ValueError("Figure sources differ from the preserved collection/analysis")
    report = within(ROOT, manifest["report"]["path"])
    if sha256(report) != manifest["report"]["sha256"]:
        raise ValueError("Brief report changed after capture")
    bundle = _bundle(collection, analysis)
    details = figure_metadata(bundle)
    if read_json(directory / "figures.json") != details:
        raise ValueError("Figure geometry differs from the approved statistical core")
    if report.read_text(encoding="utf-8") != brief_report(bundle, details, directory, report, analysis, collection, manifest["report_date"]):
        raise ValueError("Report does not reproduce from the shared results")
    return {"status": "ok", "figures": len(FACTORIES), "images_verified": 2 * len(FACTORIES),
            "frozen_files_verified": len(expected), "report_verified": True,
            "geometry_matches_analysis": True, "report_matches_analysis": True,
            "implementation_matches_manifest": all(sha256(within(ROOT, name)) == checksum for name, checksum in manifest["source_files"].items()),
            "environment_matches_manifest": environment() == manifest["environment"],
            "manual_validation": "pending", "stage6_authorized": False,
            "manifest_sha256": sha256(directory / "manifest.json")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generation = commands.add_parser("run", help="Export four figures as PNG/SVG and the brief Markdown report")
    generation.add_argument("--output", type=Path, required=True)
    generation.add_argument("--report", type=Path, required=True)
    generation.add_argument("--report-date", required=True, help="Publication date, YYYY-MM-DD")
    verification = commands.add_parser("verify", help="Read-only hashes, figure geometry and report reconciliation")
    verification.add_argument("--directory", type=Path, required=True)
    for command in (generation, verification):
        command.add_argument("--collection", type=Path, required=True)
        command.add_argument("--analysis", type=Path, required=True)
    args = parser.parse_args()
    try:
        collection, analysis = args.collection.resolve(), args.analysis.resolve()
        result = (generate(collection, analysis, args.output.resolve(), args.report.resolve(), args.report_date)
                  if args.command == "run" else verify_figures(collection, analysis, args.directory.resolve()))
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Monitoring figures failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
