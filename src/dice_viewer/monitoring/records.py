"""Verified collection records, one observation per measured image/request."""

from collections import Counter
import math
from pathlib import Path

from .collection import rows, verify
from .datasets import read_json


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def load_observations(directory: Path) -> dict:
    """Require the intact stage-3 package; never read the live API or active log."""
    validation = verify(directory)
    if validation["status"] != "ok":
        raise ValueError("An intact, successfully reconciled stage-3 collection is required")
    protocol = read_json(directory / "datasets/protocol.json")
    if (protocol["input_variable"]["field"] != "input.image_features.brightness_mean"
            or protocol["input_variable"]["method"] != "two_sample_ks_distance"
            or protocol["output_variable"]["field"] != "output.dices_count"
            or protocol["output_variable"]["method"] != "psi"
            or protocol["output_variable"]["categories"] != list(range(9))
            or protocol["output_variable"]["alpha"] != 0.5
            or protocol["output_variable"]["smoothing"] != "add_alpha_to_counts_then_normalize"
            or protocol["output_variable"]["log_base"] != "natural"
            or protocol["latency"]["percentiles"] != {"method": "nearest_rank", "values": [90, 95, 99]}
            or protocol["latency"]["quartiles"] != "linear_interpolation"
            or protocol["latency"]["median"] != "arithmetic"):
        raise ValueError("Unsupported statistical protocol; do not silently change definitions")
    requests = {event["request_id"]: event for file in sorted((directory / "server").glob("*.jsonl"))
                for event in rows(file) if event["event"] == "request"}
    observations, quality, runs = [], {}, {}
    for dataset in ("reference", "production"):
        run = read_json(directory / dataset / "run.json")
        runs[dataset] = run
        frozen = {item["input_id"]: item for item in read_json(directory / "datasets" / f"{dataset}.json")["records"]}
        attempts = rows(directory / dataset / "attempts.jsonl")
        responses = {(row["phase"], row["sequence"]): row for row in rows(directory / dataset / "responses.jsonl")}
        measured = sorted((row for row in attempts if row["phase"] == "measured"), key=lambda row: row["sequence"])
        exclusions = {name: Counter() for name in ("latency", "brightness", "dices_count")}
        dataset_rows = []
        for attempt in measured:
            response = responses[("measured", attempt["sequence"])]
            event = requests[attempt["request_id"]]
            original = frozen[attempt["input_id"]]
            body = response.get("body") or {}
            features = event.get("input", {}).get("image_features", {})
            latency, brightness, count = attempt.get("latency_ms"), features.get("brightness_mean"), body.get("dices_count")
            latency_reason = ("incomplete_http_response" if attempt.get("response_completed") is not True
                              else "invalid_latency" if not _number(latency) or latency < 0 else None)
            brightness_reason = ("feature_unavailable" if features.get("status") != "ok"
                                 else "feature_version_mismatch" if features.get("version") != protocol["input_variable"]["feature_version"]
                                 else "invalid_brightness" if not _number(brightness) or not 0 <= brightness <= 1 else None)
            output_reason = ("incomplete_or_noncontract_response" if not attempt.get("response_completed") or not attempt.get("contract_valid")
                             else "not_a_domain_response" if attempt["http_status"] not in (200, 404)
                             else "invalid_or_missing_count" if type(count) is not int or count not in range(9) else None)
            row = {"dataset_id": dataset, "run_id": run["run_id"], "sequence": attempt["sequence"],
                   "input_id": attempt["input_id"], "input_sha256": attempt["input_sha256"],
                   "group_id": original["group_id"], "source": original["source"],
                   "request_id": attempt["request_id"], "image_id": attempt["image_id"],
                   "timestamp_utc": attempt["timestamp_utc"], "http_status": attempt["http_status"],
                   "domain_status": body.get("status"), "device": event["device"],
                   "collector_version": attempt["collector_version"], "feature_version": features.get("version"),
                   "response_completed": attempt["response_completed"], "client_error": attempt.get("client_error"),
                   "latency_ms": latency if latency_reason is None else None,
                   "brightness_mean": brightness if brightness_reason is None else None,
                   "dices_count": count if output_reason is None else None,
                   "latency_exclusion": latency_reason, "brightness_exclusion": brightness_reason,
                   "dices_count_exclusion": output_reason}
            for variable, reason in (("latency", latency_reason), ("brightness", brightness_reason), ("dices_count", output_reason)):
                if reason:
                    exclusions[variable][reason] += 1
            dataset_rows.append(row)
        observations.extend(dataset_rows)
        n = len(dataset_rows)
        quality[dataset] = {"measured_requests": n, "warmup_excluded": len(attempts) - n,
                            "groups": len({row["group_id"] for row in dataset_rows}),
                            "unique_inputs": len({row["input_sha256"] for row in dataset_rows}),
                            "variables": {variable: {"eligible": n - sum(reasons.values()),
                                                     "excluded": sum(reasons.values()),
                                                     "exclusion_rate": sum(reasons.values()) / n if n else None,
                                                     "reasons": dict(reasons)} for variable, reasons in exclusions.items()}}
    return {"protocol": protocol, "validation": validation, "runs": runs,
            "observations": observations, "quality": quality}
