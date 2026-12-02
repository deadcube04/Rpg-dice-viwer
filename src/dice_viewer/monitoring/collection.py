"""Preserve real collection evidence and reconcile identities, not drift statistics."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

from .datasets import ROOT, read_json, sha256, within, write_json
from ..recognition.load_response import contract_body


RUN_FILES = ("run.json", "plan.json", "attempts.jsonl", "responses.jsonl", "summary.json")
SERVER_KEYS = {
    "schema_version", "event", "timestamp_utc", "started_at_utc", "request_id", "image_id",
    "versions", "device", "http_observation_version", "http_status", "response_completed",
    "http_duration_ms", "input", "output", "error_code", "worker_pending", "worker_duration_ms",
    "worker_timings_ms", "worker_http_status", "result",
}


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _safe_event(event):
    if (not isinstance(event, dict) or not set(event) <= SERVER_KEYS
            or event.get("event") not in ("request", "die", "worker_completion")):
        raise ValueError("Unknown server event schema; capture refused")
    for key, allowed in (
        ("input", {"content_type", "received_bytes", "image_features"}),
        ("output", {"status", "dices_count", "request_requires_review", "timings_ms"}),
        ("result", {"id", "bbox", "shape", "die_type", "face_value", "confidence",
                    "auto_accepted", "review_reasons"}),
    ):
        if not isinstance(event.get(key, {}), dict) or not set(event.get(key, {})) <= allowed:
            raise ValueError("Unknown server event fields; capture refused")


def _time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _copy(source, destination):
    if source.is_symlink() or not source.is_file():
        raise ValueError("Missing or symlinked collection source")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as stream, source.open("rb") as original:
        shutil.copyfileobj(original, stream)
    if sha256(source) != sha256(destination):
        raise ValueError("Source changed during collection capture")


def _capture_logs(log_directory, output, request_ids, started):
    output.mkdir()
    metadata, unrelated = [], 0
    captured_at = datetime.now(timezone.utc)
    for index, source in enumerate(sorted(log_directory.glob("*.jsonl")), 1):
        if source.is_symlink():
            raise ValueError("Symlinked log segment refused")
        snapshot = source.read_bytes()
        complete_lines = snapshot.splitlines(keepends=True)
        incomplete_tail = bool(complete_lines and not complete_lines[-1].endswith(b"\n"))
        if incomplete_tail:
            complete_lines.pop()
        matched = []
        for line in complete_lines:
            if not line.strip():
                continue
            event = json.loads(line)
            identity = event.get("request_id")
            if identity in request_ids:
                _safe_event(event)
                matched.append(line)
            elif event.get("event") == "request":
                when = _time(event.get("started_at_utc", event["timestamp_utc"]))
                if started <= when <= captured_at:
                    unrelated += 1
        name = f"segment-{index:03d}.jsonl" if matched else None
        if matched:
            with (output / name).open("xb") as stream:
                stream.write(b"".join(matched))
        metadata.append({"source_segment": source.name, "snapshot_bytes": len(snapshot),
                         "snapshot_sha256": hashlib.sha256(snapshot).hexdigest(),
                         "incomplete_tail_excluded": incomplete_tail,
                         "captured_file": name, "captured_events": len(matched)})
    return {"captured_at_utc": captured_at.isoformat(), "source_segments": metadata,
            "unmatched_window_request_events": unrelated,
            "note": "Matched original complete JSONL lines only; source hashes describe the read snapshot, not a later active file."}


def reconcile(directory):
    start = read_json(directory / "collection-start.json")
    protocol = read_json(directory / "datasets/protocol.json")
    release = read_json(directory / "provenance/release.json")
    issues, reports, all_ids, all_versions = [], {}, [], set()
    requests, dice_events, event_counts = defaultdict(list), defaultdict(list), Counter()
    for source in sorted((directory / "server").glob("*.jsonl")):
        for event in rows(source):
            _safe_event(event)
            event_counts[event["event"]] += 1
            if event["event"] == "request":
                requests[event["request_id"]].append(event)
            elif event["event"] == "die":
                dice_events[event["request_id"]].append(event["result"])

    def require(condition, description):
        if not condition:
            issues.append(description)

    require(sha256(directory / "datasets/protocol.json") == start["protocol_sha256"], "Protocol differs from collection start")
    require(sha256(directory / "datasets/data-freeze.json") == start["stage1_freeze_sha256"], "Stage-1 freeze differs from collection start")
    frozen_index = read_json(directory / "datasets/data-freeze.json")["files"]
    for name in ("protocol.json", "reference.json", "production.json", "reference-load.json", "production-load.json"):
        require(sha256(directory / "datasets" / name) == frozen_index[name], "Frozen dataset metadata changed: " + name)
    require(sha256(directory / "provenance/release.json") == protocol["source_files"]["release"]["sha256"], "Release manifest differs from frozen protocol")
    require(release["candidate_id"] == protocol["training_run_id"] and release["model_approved"] is True,
            "Release/candidate approval mismatch")
    labels_hash = release["files"][protocol["dataset_root"] + "/manifests/label_maps.json"]
    for dataset in ("reference", "production"):
        folder = directory / dataset
        frozen = read_json(directory / "datasets" / f"{dataset}.json")["records"]
        load_manifest = directory / "datasets" / f"{dataset}-load.json"
        run, plan, summary = (read_json(folder / name) for name in ("run.json", "plan.json", "summary.json"))
        attempts, responses = rows(folder / "attempts.jsonl"), rows(folder / "responses.jsonl")
        measured = sorted((r for r in attempts if r["phase"] == "measured"), key=lambda r: r["sequence"])
        response_map = {(r["phase"], r["sequence"]): r for r in responses}
        attempt_map = {(r["phase"], r["sequence"]): r for r in attempts}
        require(len(response_map) == len(responses) == len(attempts) == len(attempt_map) == 101,
                f"{dataset}: expected 101 distinct attempt/response pairs")
        require(len(frozen) == len(measured) == 100 and len(plan["attempts"]) == 101,
                f"{dataset}: missing measured inputs or planned attempts")
        require(run["dataset_id"] == dataset and run["selection"] == "all" and run["requests"] == 100
                and run["warmup"] == 1 and run["concurrency"] == 1 and run["seed"] == protocol["seed"]
                and run["timeout_seconds"] == 45 and run["retries"] == 0 and run["plan_only"] is False
                and run["collector_version"] == "client-http-body-read-v2", f"{dataset}: collector settings mismatch")
        require(run["input_manifest_sha256"] == sha256(load_manifest), f"{dataset}: input manifest hash mismatch")
        for name, expected in run["source_sha256"].items():
            require(start["client_source_files"].get("src/dice_viewer/recognition/" + name) == expected,
                    f"{dataset}: client source hash changed")
        for planned in plan["attempts"]:
            key = (planned["phase"], planned["sequence"])
            attempt, response = attempt_map.get(key, {}), response_map.get(key, {})
            require(all(attempt.get(k) == v and response.get(k) == v for k, v in planned.items()),
                    f"{dataset}: plan identity mismatch at {key}")
            require(attempt.get("request_id") == response.get("request_id") and attempt.get("http_status") == response.get("http_status"),
                    f"{dataset}: attempt/response mismatch at {key}")
            if attempt.get("request_id"):
                all_ids.append(attempt["request_id"])
        counts, statuses, eligible_input, eligible_output, reconciled = Counter(), Counter(), 0, 0, 0
        for index, attempt in enumerate(measured):
            if index >= len(frozen):
                break
            item = frozen[index]
            label = f"{dataset}:{index}"
            require(attempt["sequence"] == index and attempt["manifest_sequence"] == index + 1
                    and attempt["input_id"] == item["input_id"] and attempt["input_sha256"] == item["sha256"],
                    label + ": frozen input/sequence mismatch")
            response = response_map.get(("measured", index), {})
            body = response.get("body")
            require(attempt.get("sent") is True and attempt.get("response_completed") is True
                    and attempt.get("client_error") is None and attempt.get("contract_valid") is True
                    and finite_number(attempt.get("latency_ms")) and attempt["latency_ms"] >= 0
                    and attempt.get("failure_duration_ms") is None, label + ": incomplete response or client failure")
            require(body is not None and contract_body(body) is not None, label + ": missing contract body")
            statuses[str(attempt.get("http_status"))] += 1
            matches = requests.get(attempt.get("request_id"), [])
            require(len(matches) == 1, label + ": request event missing or duplicated")
            if len(matches) != 1 or body is None:
                continue
            event = matches[0]
            reconciled += 1
            versions = event.get("versions") or {}
            all_versions.add(json.dumps(versions, sort_keys=True))
            require(event.get("image_id") == body.get("image_id") and event.get("http_status") == attempt["http_status"]
                    and event.get("response_completed") is True and event.get("device") == "cpu"
                    and event.get("http_observation_version") == 2 and versions == body.get("versions"),
                    label + ": HTTP, device, image or version mismatch")
            require(versions.get("detector") == protocol["training_run_id"] + "-detector"
                    and versions.get("classifier") == protocol["training_run_id"] + "-classifier"
                    and versions.get("labels") == labels_hash, label + ": model differs from approved release")
            require(event.get("input", {}).get("received_bytes") == attempt["input_bytes"] == item["bytes"],
                    label + ": input byte count mismatch")
            features = event.get("input", {}).get("image_features", {})
            brightness = features.get("brightness_mean")
            if (features.get("status") == "ok" and features.get("version") == protocol["input_variable"]["feature_version"]
                    and finite_number(brightness) and 0 <= brightness <= 1):
                eligible_input += 1
            output = event.get("output", {})
            count = body.get("dices_count")
            require(output.get("status") == body.get("status") and output.get("dices_count") == count
                    and output.get("request_requires_review") == body.get("request_requires_review")
                    and output.get("timings_ms") == body.get("timings_ms"), label + ": server output differs from response")
            require(dice_events.get(attempt["request_id"], []) == body.get("results", []),
                    label + ": per-die log differs from response results")
            if type(count) is int and count in protocol["output_variable"]["categories"] and attempt["http_status"] in (200, 404):
                eligible_output += 1
            counts[str(body.get("status"))] += 1
        require(eligible_input == eligible_output == reconciled == 100,
                f"{dataset}: fewer than 100 reconciled eligible observations")
        require(summary["complete"] is True and summary["measured_attempts"] == 100
                and summary["latency_samples"] == summary["complete_http_responses"] == 100
                and summary["http_status_counts"] == dict(statuses) and not summary["client_error_counts"],
                f"{dataset}: summary/count mismatch")
        reports[dataset] = {"run_id": run["run_id"], "measured_attempts": len(measured),
                            "warmup_attempts": len(attempts) - len(measured),
                            "unique_inputs": len({r["input_sha256"] for r in measured}),
                            "http_status_counts": dict(statuses), "domain_status_counts": dict(counts),
                            "reconciled_measured_requests": reconciled,
                            "eligible_brightness": eligible_input, "eligible_dices_count": eligible_output,
                            "latency_samples": summary["latency_samples"],
                            "first_attempt_utc": attempts[0]["timestamp_utc"],
                            "last_attempt_start_utc": attempts[-1]["timestamp_utc"],
                            "run_wall_seconds": summary["run_wall_seconds"],
                            "client_error_counts": summary["client_error_counts"]}
    require(len(all_ids) == len(set(all_ids)) == len(requests) == 202,
            "Expected 202 distinct request IDs including two warmups")
    require(len(all_versions) == 1, "Mixed model versions")
    before = (directory / "api-before.txt").read_text(encoding="utf-8-sig").strip()
    after = (directory / "api-after.txt").read_text(encoding="utf-8-sig").strip()
    same_container = before == after and len(before.split("|")) == 3
    require(same_container, "API container/restart state changed during collection")
    require(_time(reports["reference"]["last_attempt_start_utc"]) < _time(reports["production"]["first_attempt_utc"]),
            "Reference/production collection order differs from protocol")
    return {"schema_version": 1, "stage": 3, "status": "ok" if not issues else "incomplete",
            "manual_validation": "pending", "stage4_authorized": False,
            "collection_order": ["reference", "production"], "datasets": reports,
            "unique_request_ids_including_warmup": len(set(all_ids)),
            "server_event_counts": dict(event_counts), "single_model_version": len(all_versions) == 1,
            "model_versions": [json.loads(item) for item in sorted(all_versions)],
            "same_api_container_and_restart_state": same_container, "issues": issues,
            "note": "Counts and reconciliation only. No KS, PSI, plots or new statistical interpretation were produced in stage 3."}


def capture(runs, logs, output):
    if output.exists() or not output.resolve().is_relative_to(ROOT):
        raise ValueError("Use a new output directory inside the project")
    output.mkdir(parents=True, exist_ok=False)
    for name in ("collection-start.json", "api-before.txt", "api-after.txt"):
        _copy(runs / name, output / name)
    start = read_json(output / "collection-start.json")
    for dataset in ("reference", "production"):
        for name in RUN_FILES:
            _copy(runs / dataset / name, output / dataset / name)
    frozen = ROOT / "data/monitoring/final-v1"
    for name in ("protocol.json", "reference.json", "production.json", "reference-load.json", "production-load.json"):
        _copy(frozen / name, output / "datasets" / name)
    _copy(frozen / "freeze.json", output / "datasets/data-freeze.json")
    protocol = read_json(output / "datasets/protocol.json")
    _copy(within(ROOT, protocol["source_files"]["release"]["path"]), output / "provenance/release.json")
    ids = {event["request_id"] for dataset in ("reference", "production")
           for event in rows(output / dataset / "attempts.jsonl") if event.get("request_id")}
    log_capture = _capture_logs(logs, output / "server", ids, _time(start["started_at_utc"]))
    write_json(output / "log-capture.json", log_capture)
    validation = reconcile(output)
    write_json(output / "validation.json", validation)
    write_json(output / "manifest.json", {
        "schema_version": 1, "stage": 3, "captured_at_utc": log_capture["captured_at_utc"],
        "files": {file.relative_to(output).as_posix(): sha256(file)
                  for file in sorted(output.rglob("*")) if file.is_file()},
        "source_files": {name: sha256(ROOT / name) for name in (
            "src/dice_viewer/monitoring/collection.py", "tools/collection.py")},
        "note": "Integrity manifest, not a signature or human approval. Excludes itself.",
    })
    return verify(output)


def verify(directory):
    manifest = read_json(directory / "manifest.json")
    expected = manifest["files"]
    found = {file.relative_to(directory).as_posix() for file in directory.rglob("*") if file.is_file()}
    if found != set(expected) | {"manifest.json"}:
        raise ValueError("Missing or unexpected collection files")
    for name, checksum in expected.items():
        if sha256(within(directory, name)) != checksum:
            raise ValueError(f"Collection file changed: {name}")
    result = reconcile(directory)
    if result != read_json(directory / "validation.json"):
        raise ValueError("Reconciled result differs from the stored validation")
    result["frozen_files_verified"] = len(expected)
    result["manifest_sha256"] = sha256(directory / "manifest.json")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preparation = commands.add_parser("capture", help="Copy runs and matching log lines; never send HTTP")
    preparation.add_argument("--runs", type=Path, required=True)
    preparation.add_argument("--logs", type=Path, default=ROOT / "logs/recognition/dice-observability")
    preparation.add_argument("--output", type=Path, required=True)
    verification = commands.add_parser("verify", help="Offline read-only integrity and reconciliation")
    verification.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = (capture(args.runs.resolve(), args.logs.resolve(), args.output.resolve())
                  if args.command == "capture" else verify(args.directory.resolve()))
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return 0 if result["status"] == "ok" else 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Collection capture/verification failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
