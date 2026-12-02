"""Read-only package loading and in-memory exports for the local dashboard."""

import argparse
from importlib.metadata import PackageNotFoundError, version
import io
import json
from pathlib import Path
import sys
import tomllib
import zipfile

from .datasets import ROOT, read_json, sha256, within
from .report import ANALYSIS_VERSION, artifacts, build_results, verify_analysis


PACKAGE_KIND = "monitoring-dashboard-package"
DEFAULT_PACKAGE = "dashboard/packages/final-v1.json"


class PackageError(ValueError):
    def __init__(self, code, message, detail=""):
        super().__init__(message)
        self.code, self.detail = code, str(detail)


def _json(path):
    try:
        return read_json(path)
    except FileNotFoundError as exc:
        raise PackageError("arquivo_ausente", "Arquivo ausente. Confira o caminho e mantenha o pacote completo.", path.name) from exc
    except (OSError, ValueError) as exc:
        raise PackageError("arquivo_invalido", "Não foi possível ler um objeto JSON válido no arquivo selecionado.", exc) from exc


def _path(name):
    if not isinstance(name, str) or not name.strip():
        raise PackageError("caminho_invalido", "Informe um caminho relativo à raiz do repositório.")
    try:
        return within(ROOT, name)
    except ValueError as exc:
        raise PackageError("caminho_invalido", "O caminho precisa ficar dentro deste repositório, sem '..'.", exc) from exc


def runtime_versions():
    if sys.version_info[:2] != (3, 11):
        raise PackageError("ambiente_incompativel", "Use o Python 3.11 do ambiente dashboard/.venv.")
    try:
        lock = tomllib.loads((ROOT / "dashboard/uv.lock").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PackageError("ambiente_incompativel", "O lock do dashboard está ausente ou inválido. Restaure dashboard/uv.lock.", exc) from exc
    expected = {item["name"]: item["version"] for item in lock["package"] if "virtual" not in item["source"]}
    try:
        installed = {name: version(name) for name in expected}
    except PackageNotFoundError as exc:
        raise PackageError("ambiente_incompativel", "Faltam dependências. Instale o ambiente com uv sync --project dashboard --locked.", exc) from exc
    if installed != expected:
        raise PackageError("ambiente_incompativel", "As dependências diferem do lock. Sincronize o ambiente dashboard/.venv.")
    return {"python": sys.version.split()[0], "packages": installed}


def load_package(name=DEFAULT_PACKAGE):
    """Refuse partial/unknown packages before displaying any numerical result."""
    runtime = runtime_versions()
    descriptor_path = _path(name)
    descriptor = _json(descriptor_path)
    if descriptor.get("schema_version") != 1 or descriptor.get("kind") != PACKAGE_KIND:
        raise PackageError("esquema_desconhecido", "Descritor incompatível. Selecione um JSON do tipo monitoring-dashboard-package, versão 1.")
    collection, analysis = _path(descriptor.get("collection")), _path(descriptor.get("analysis"))
    captured = _json(collection / "manifest.json")
    manifest = _json(analysis / "manifest.json")
    stored = _json(analysis / "results.json")
    if (captured.get("schema_version") != 1 or captured.get("stage") != 3
            or manifest.get("schema_version") != 1 or stored.get("schema_version") != 1 or stored.get("stage") != 4):
        raise PackageError("esquema_desconhecido", "O painel requer uma coleta da etapa 3 e uma análise da etapa 4, ambas no esquema 1.")
    if manifest.get("analysis_version") != ANALYSIS_VERSION or stored.get("analysis_version") != ANALYSIS_VERSION:
        raise PackageError("versao_incompativel", "A versão do cálculo deste pacote não é suportada pelo núcleo instalado.")
    try:
        if stored["source"]["collection_status"] != "ok":
            raise PackageError("coleta_incompleta", "A coleta não está reconciliada. Complete a coleta antes de abrir seus resultados.")
        quality = stored["population"]["quality"]
        for dataset in ("reference", "production"):
            if any(quality[dataset]["variables"][variable]["eligible"] < 100
                   for variable in ("latency", "brightness", "dices_count")):
                raise PackageError("amostra_insuficiente", "Este protocolo exige pelo menos 100 observações válidas de cada variável em cada conjunto.")
        verification = verify_analysis(collection, analysis)
        if not verification["implementation_matches_manifest"]:
            raise PackageError("versao_incompativel", "O núcleo instalado difere do código registrado na análise. Use a implementação que produziu o pacote.")
        bundle = build_results(collection)
    except PackageError:
        raise
    except FileNotFoundError as exc:
        raise PackageError("arquivo_ausente", "Um arquivo da coleta ou da análise está ausente. Restaure o pacote completo.", exc) from exc
    except (OSError, ValueError, KeyError, TypeError, AssertionError) as exc:
        raise PackageError("pacote_inconsistente", "O pacote não passou na conferência de integridade, protocolo ou reconciliação. Nenhum resultado foi exibido.", exc) from exc
    return {"descriptor": descriptor, "descriptor_path": descriptor_path,
            "collection": collection, "analysis": analysis, "bundle": bundle,
            "verification": verification, "runtime": runtime,
            "descriptor_sha256": sha256(descriptor_path)}


def download_artifacts(package):
    """The exact shared-core JSON/CSV bytes; no writes, networking or reruns."""
    return artifacts(package["bundle"])


def download_zip(payloads):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in payloads.items():
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, payload)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", default=DEFAULT_PACKAGE, help="Descriptor path relative to the repository root")
    args = parser.parse_args()
    try:
        package = load_package(args.package)
        print(json.dumps({"status": "ok", "descriptor_sha256": package["descriptor_sha256"],
                          "verification": package["verification"], "runtime": package["runtime"],
                          "download_files": list(download_artifacts(package))}, ensure_ascii=False, indent=2))
        return 0
    except PackageError as exc:
        print(json.dumps({"status": "unavailable", "code": exc.code, "message": str(exc), "detail": exc.detail}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
