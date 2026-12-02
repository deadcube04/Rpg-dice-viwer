"""Shared statistical result assembly and reproducible JSON/CSV exports.

This stage produces structured results. Charts, final prose and the dashboard
consume the same core in later stages, without duplicating the formulas.
"""

import argparse
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sys

from .datasets import ROOT, read_json, sha256, within, write_json
from .drift import categorical_psi, ks_distance
from .latency import describe
from .records import load_observations


ANALYSIS_VERSION = "monitoring-statistics-v1"
SOURCE_FILES = (
    "src/dice_viewer/monitoring/records.py", "src/dice_viewer/monitoring/latency.py",
    "src/dice_viewer/monitoring/drift.py", "src/dice_viewer/monitoring/report.py", "tools/analyze.py",
)


def build_results(collection: Path) -> dict:
    """Single entry point for CLI and future dashboard, with no writes or HTTP."""
    bundle = load_observations(collection)
    observations, protocol = bundle["observations"], bundle["protocol"]
    groups = {name: [row for row in observations if row["dataset_id"] == name]
              for name in ("reference", "production")}
    latency = {}
    latency_rows = []
    for dataset, records in groups.items():
        eligible = [row for row in records if row["latency_exclusion"] is None]
        overall = describe([row["latency_ms"] for row in eligible])
        by_http = {str(status): describe([row["latency_ms"] for row in eligible if row["http_status"] == status])
                   for status in sorted({row["http_status"] for row in records})}
        by_domain = {status: describe([row["latency_ms"] for row in eligible if row["domain_status"] == status])
                     for status in sorted({row["domain_status"] for row in records if row["domain_status"] is not None})}
        latency[dataset] = {"overall": overall, "by_http_status": by_http, "by_domain_status": by_domain}
        latency_rows.append({"dataset_id": dataset, "population": "all_complete_http_responses",
                             "http_status": None, "domain_status": None, **overall})
        latency_rows.extend({"dataset_id": dataset, "population": "by_http_status",
                             "http_status": status, "domain_status": None, **statistics}
                            for status, statistics in by_http.items())
        latency_rows.extend({"dataset_id": dataset, "population": "by_domain_status",
                             "http_status": None, "domain_status": status, **statistics}
                            for status, statistics in by_domain.items())
    brightness = {name: [row["brightness_mean"] for row in data if row["brightness_exclusion"] is None]
                  for name, data in groups.items()}
    counts = {name: [row["dices_count"] for row in data if row["dices_count_exclusion"] is None]
              for name, data in groups.items()}
    ks = ks_distance(brightness["reference"], brightness["production"])
    psi = categorical_psi(counts["reference"], counts["production"],
                          categories=protocol["output_variable"]["categories"],
                          alpha=protocol["output_variable"]["alpha"])
    results = {
        "schema_version": 1, "stage": 4, "analysis_version": ANALYSIS_VERSION,
        "manual_validation": "pending", "stage5_authorized": False,
        "source": {"collection_manifest_sha256": bundle["validation"]["manifest_sha256"],
                   "collection_status": bundle["validation"]["status"],
                   "collection_order": bundle["validation"]["collection_order"],
                   "release_id": protocol["release_id"], "training_run_id": protocol["training_run_id"],
                   "protocol_id": protocol["protocol_id"],
                   "run_ids": {name: run["run_id"] for name, run in bundle["runs"].items()},
                   "device": "cpu", "model_versions": bundle["validation"]["model_versions"]},
        "population": {"unit": "one_measured_image_request",
                       "warmup_excluded": sum(q["warmup_excluded"] for q in bundle["quality"].values()),
                       "measured_observations": len(observations), "quality": bundle["quality"]},
        "methods": {"latency_unit": "ms", "latency_scope": protocol["latency"]["boundary"],
                    "latency_population": "measured_complete_http_responses_all_statuses",
                    "percentiles": "nearest_rank", "quartiles": "linear_interpolation",
                    "median": "arithmetic", "input_field": protocol["input_variable"]["field"],
                    "input_feature_version": protocol["input_variable"]["feature_version"],
                    "output_field": protocol["output_variable"]["field"],
                    "psi_categories": protocol["output_variable"]["categories"],
                    "psi_smoothing": protocol["output_variable"]["smoothing"],
                    "psi_alpha": protocol["output_variable"]["alpha"], "psi_log_base": "natural",
                    "alert_thresholds": None, "sla": None, "p_value_computed": False},
        "latency": latency, "input_ks": ks, "output_psi": psi,
        "limitations": protocol["limitations"] + [
            "Different HTTP/domain outcomes remain in explicit strata; no outlier was trimmed.",
            "Reference was collected before production; cache and workload differences confound causal latency claims.",
            "KS uses image mean brightness, not the distribution of individual pixels from the professor's KS example.",
            "PSI uses fixed count categories and additive alpha=0.5, not the example's quantile bins or epsilon floor.",
            "Distributional differences do not establish accuracy loss, concept drift or a contractual SLA violation.",
            "Stage-3 validation is intentionally strict; inconsistent/ineligible collection packages are refused rather than repaired.",
        ],
    }
    return {"results": results, "observations": observations, "latency_rows": latency_rows}


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")


def _csv_bytes(records):
    stream = io.StringIO(newline="")
    if records:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return stream.getvalue().encode("utf-8")


def artifacts(bundle):
    results, observations = bundle["results"], bundle["observations"]
    return {
        "results.json": _json_bytes(results),
        "observations.jsonl": ("".join(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n"
                                       for row in observations)).encode("utf-8"),
        "observations.csv": _csv_bytes(observations),
        "latency.csv": _csv_bytes(bundle["latency_rows"]),
        "ecdf.csv": _csv_bytes(results["input_ks"]["ecdf"]),
        "psi.csv": _csv_bytes(results["output_psi"]["table"]),
    }


def _brief(results):
    return {"status": "ok", "analysis_version": results["analysis_version"],
            "manual_validation": "pending", "stage5_authorized": False,
            "collection_manifest_sha256": results["source"]["collection_manifest_sha256"],
            "observations": results["population"]["measured_observations"],
            "warmup_excluded": results["population"]["warmup_excluded"],
            "latency": {name: value["overall"] for name, value in results["latency"].items()},
            "input_ks": {key: results["input_ks"][key] for key in (
                "status", "n_reference", "n_production", "distance", "at_value")},
            "output_psi": {key: results["output_psi"][key] for key in (
                "status", "n_reference", "n_production", "psi", "alpha",
                "kl_reference_to_production", "kl_production_to_reference")}}


def run(collection: Path, output: Path) -> dict:
    if output.exists() or not output.is_relative_to(ROOT) or output.is_relative_to(collection):
        raise ValueError("Use a new analysis directory inside the project and outside the frozen collection")
    bundle = build_results(collection)
    output.mkdir(parents=True, exist_ok=False)
    for name, payload in artifacts(bundle).items():
        with (output / name).open("xb") as stream:
            stream.write(payload)
    write_json(output / "manifest.json", {
        "schema_version": 1, "analysis_version": ANALYSIS_VERSION,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "collection_manifest_sha256": bundle["results"]["source"]["collection_manifest_sha256"],
        "files": {file.name: sha256(file) for file in sorted(output.iterdir()) if file.is_file()},
        "source_files": {name: sha256(ROOT / name) for name in SOURCE_FILES},
        "note": "Integrity snapshot, not a signature or manual approval. Excludes itself.",
    })
    return verify_analysis(collection, output)


def verify_analysis(collection: Path, directory: Path) -> dict:
    manifest = read_json(directory / "manifest.json")
    if manifest.get("analysis_version") != ANALYSIS_VERSION:
        raise ValueError("Unsupported analysis version")
    found = {file.relative_to(directory).as_posix() for file in directory.rglob("*") if file.is_file()}
    if found != set(manifest["files"]) | {"manifest.json"}:
        raise ValueError("Missing or unexpected analysis files")
    for name, checksum in manifest["files"].items():
        if sha256(within(directory, name)) != checksum:
            raise ValueError("Analysis file changed: " + name)
    bundle = build_results(collection)
    if manifest["collection_manifest_sha256"] != bundle["results"]["source"]["collection_manifest_sha256"]:
        raise ValueError("Analysis was made from a different collection")
    expected = artifacts(bundle)
    if set(expected) != set(manifest["files"]):
        raise ValueError("Analysis artifact contract differs")
    for name, payload in expected.items():
        if (directory / name).read_bytes() != payload:
            raise ValueError("Analysis does not reproduce exactly: " + name)
    result = _brief(bundle["results"])
    result.update(frozen_files_verified=len(expected), deterministic_recalculation_matches=True,
                  manifest_sha256=sha256(directory / "manifest.json"),
                  implementation_matches_manifest=all(sha256(within(ROOT, name)) == checksum
                                                       for name, checksum in manifest["source_files"].items()))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    analysis = commands.add_parser("run", help="Compute and export statistics from a verified collection")
    analysis.add_argument("--collection", type=Path, required=True)
    analysis.add_argument("--output", type=Path, required=True)
    verification = commands.add_parser("verify", help="Read-only integrity and exact statistical recalculation")
    verification.add_argument("--collection", type=Path, required=True)
    verification.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = (run(args.collection.resolve(), args.output.resolve()) if args.command == "run"
                  else verify_analysis(args.collection.resolve(), args.directory.resolve()))
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Monitoring analysis failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
