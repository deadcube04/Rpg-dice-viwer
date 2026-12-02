"""Reproducible HTTP load with frozen plans and bounded contract responses."""

import argparse
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
import hashlib
from http.client import HTTPException
import json
import math
from pathlib import Path
import random
import re
import socket
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import uuid

from .load_response import ERROR_MESSAGES, contract_body

MAX_BYTES = 10_485_760
MAX_RESPONSE_BYTES = 65_536
SCHEMA_VERSION = 2
COLLECTOR_VERSION = "client-http-body-read-v2"
UUID = re.compile(r"[0-9a-f]{32}\Z")
INPUT_ID = re.compile(r"[0-9a-f]{24}\Z")
DATASET_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}\Z")
ERROR_CODES = set(ERROR_MESSAGES)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def _read_input(path):
    with path.open("rb") as stream:
        body = stream.read(MAX_BYTES + 1)
    if not body or len(body) > MAX_BYTES:
        raise ValueError("Input must be nonempty and within API byte limit")
    return body


def _inputs(manifest):
    path = Path(manifest).resolve()
    document = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(document, dict):
        raise ValueError("Expected a manifest object")
    images = document.get("images")
    if not isinstance(images, list) or not images or len(images) > 10000:
        raise ValueError("Expected 1..10000 input paths")
    result, seen = [], set()
    for index, name in enumerate(images):
        if not isinstance(name, str):
            raise ValueError("Input path must be a string")
        source = (path.parent / name).resolve()
        if source in seen:
            raise ValueError("Duplicate input path")
        seen.add(source)
        mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}.get(source.suffix.lower())
        if mime is None:
            raise ValueError("Input must have PNG/JPEG extension")
        body = _read_input(source)
        digest = hashlib.sha256(body).hexdigest()
        result.append({"path": source, "sha256": digest, "bytes": len(body), "content_type": mime,
                       "input_id": source.stem if INPUT_ID.fullmatch(source.stem) else digest,
                       "manifest_sequence": index + 1})
    return sorted(result, key=lambda item: (item["sha256"], item["content_type"]))


def _identity(item, phase, sequence, run_id, dataset_id):
    return {"schema_version": SCHEMA_VERSION, "collector_version": COLLECTOR_VERSION,
            "run_id": run_id, "dataset_id": dataset_id, "phase": phase, "sequence": sequence,
            "input_id": item["input_id"], "manifest_sequence": item["manifest_sequence"],
            "input_sha256": item["sha256"]}


def _reject_nonfinite(value):
    raise ValueError("Non-finite JSON number")


def _parse_response(raw, event, record):
    # This runs after the HTTP clock stops, including hashing and validation.
    record["body_sha256"] = hashlib.sha256(raw).hexdigest()
    try:
        parsed = json.loads(raw, parse_constant=_reject_nonfinite)
        if not isinstance(parsed, dict):
            raise ValueError("Expected an object")
    except (ValueError, TypeError, RecursionError):
        event["client_error"] = "invalid_response"
        record["body_status"] = "invalid_json"
        return
    for key in ("request_id", "image_id"):
        value = parsed.get(key)
        if isinstance(value, str) and UUID.fullmatch(value):
            event[key] = value
    status = parsed.get("status")
    if isinstance(status, str) and status in {"ok", "needs_review", "no_candidates"}:
        event["status"] = status
    error = parsed.get("error")
    if isinstance(error, dict) and isinstance(error.get("code"), str) and error["code"] in ERROR_CODES:
        event["error_code"] = error["code"]
    try:
        body = contract_body(parsed)
    except (TypeError, ValueError, OverflowError, RecursionError):
        body = None
    if body is None:
        record["body_status"] = "non_contract_json"
        return
    event["contract_valid"] = True
    event["versions"] = body.get("versions")
    record["body_status"] = "contract"
    record["body"] = body


def _attempt(target, item, phase, sequence, timeout, run_id, dataset_id):
    identity = _identity(item, phase, sequence, run_id, dataset_id)
    event = {**identity, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
             "input_bytes": item["bytes"], "content_type": item["content_type"],
             "sent": False, "http_status": None, "response_completed": False,
             "latency_ms": None, "failure_duration_ms": None,
             "request_id": None, "image_id": None, "status": None,
             "error_code": None, "client_error": None, "contract_valid": False, "versions": None}
    record = {**identity, "body": None, "body_status": "not_available", "body_sha256": None}
    try:
        body = _read_input(item["path"])
        if hashlib.sha256(body).hexdigest() != item["sha256"]:
            event["client_error"] = "input_changed"
            return event, record
    except (OSError, ValueError):
        event["client_error"] = "input_unavailable"
        return event, record
    opener = build_opener(ProxyHandler({}), NoRedirect())
    req = Request(target, data=body, headers={"Content-Type": item["content_type"]}, method="POST")
    raw, network_ended = None, None
    event["sent"] = True
    started = time.perf_counter()
    try:
        try:
            response = opener.open(req, timeout=timeout)
        except HTTPError as exc:
            response = exc
        with response:
            event["http_status"] = response.code
            expected_length = response.headers.get("Content-Length")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            # Stop before close, local parse, hashing and artifact writes.
            network_ended = time.perf_counter()
        event["response_bytes"] = len(raw)
        if len(raw) > MAX_RESPONSE_BYTES:
            event["client_error"] = "response_too_large"
            record["body_status"] = "over_size_limit"
        elif (expected_length is not None and expected_length.isdecimal()
              and len(raw) != int(expected_length)):
            event["client_error"] = "incomplete_response"
            record["body_status"] = "incomplete"
        else:
            event["response_completed"] = True
    except (TimeoutError, socket.timeout):
        network_ended = time.perf_counter()
        event["client_error"] = "timeout"
    except URLError as exc:
        network_ended = time.perf_counter()
        event["client_error"] = "timeout" if isinstance(exc.reason, TimeoutError) else "transport_error"
    except (OSError, ValueError, HTTPException):
        network_ended = time.perf_counter()
        event["client_error"] = "transport_error"
    if network_ended is None:
        raise RuntimeError("Network attempt ended without a clock observation")
    elapsed = (network_ended - started) * 1000
    if event["response_completed"]:
        event["latency_ms"] = elapsed
        _parse_response(raw, event, record)
    else:
        event["failure_duration_ms"] = elapsed
    return event, record


def _plan(images, selection, requests, warmup, seed, run_id, dataset_id):
    warm_rng, measured_rng = random.Random(seed), random.Random(seed)
    measured = (sorted(images, key=lambda item: item["manifest_sequence"]) if selection == "all"
                else [measured_rng.choice(images) for _ in range(requests)])
    jobs = [(warm_rng.choice(images), "warmup", sequence) for sequence in range(warmup)]
    jobs.extend((item, "measured", sequence) for sequence, item in enumerate(measured))
    return jobs, [_identity(item, phase, sequence, run_id, dataset_id) for item, phase, sequence in jobs]


def _percentiles(events, field="latency_ms"):
    values = sorted(event[field] for event in events if event[field] is not None)
    return {"samples": len(values), "method": "nearest_rank",
            "values_ms": {f"p{p}": values[math.ceil(p / 100 * len(values)) - 1] if values else None
                          for p in (50, 90, 95, 99)}}


def _summary(measured, images, warmup, all_errors, started, selection):
    statuses = Counter(str(e["http_status"]) for e in measured if e["http_status"] is not None)
    errors = Counter(e["client_error"] for e in measured if e["client_error"])
    full = [e for e in measured if e["response_completed"]]
    statistics = _percentiles(full)
    pool_hashes = {image["sha256"] for image in images}
    attempted_hashes = {e["input_sha256"] for e in measured}
    sent_hashes = {e["input_sha256"] for e in measured if e["sent"]}
    complete_hashes = {e["input_sha256"] for e in full}
    return {
        "schema_version": SCHEMA_VERSION, "collector_version": COLLECTOR_VERSION,
        "complete": True, "plan_only": False, "measured_attempts": len(measured),
        "warmup_attempts": warmup, "http_status_counts": dict(statuses), "client_error_counts": dict(errors),
        "sent_attempts": sum(e["sent"] for e in measured), "http_responses": sum(statuses.values()),
        "complete_http_responses": len(full), "contract_responses": sum(e["contract_valid"] for e in measured),
        "non_contract_complete_responses": sum(not e["contract_valid"] for e in full),
        "timeout_attempts": errors.get("timeout", 0), "transport_error_attempts": errors.get("transport_error", 0),
        "invalid_json_attempts": errors.get("invalid_response", 0), "http_429_responses": statuses.get("429", 0),
        "http_5xx_responses": sum(count for status, count in statuses.items() if int(status) >= 500),
        "latency_population": "measured_complete_http_responses_all_statuses",
        "latency_samples": statistics["samples"], "latency_ms": statistics["values_ms"],
        "percentile_method": statistics["method"],
        "latency_by_http_status": {status: _percentiles([e for e in full if str(e["http_status"]) == status])
                                   for status in sorted(statuses)},
        "failure_duration_ms": _percentiles(measured, "failure_duration_ms"),
        "coverage": {"selection": selection, "manifest_unique_inputs": len(pool_hashes),
                     "attempted_unique_inputs": len(attempted_hashes), "sent_unique_inputs": len(sent_hashes),
                     "complete_response_unique_inputs": len(complete_hashes),
                     "all_manifest_inputs_attempted": attempted_hashes == pool_hashes,
                     "all_manifest_inputs_sent": sent_hashes == pool_hashes,
                     "all_manifest_inputs_with_complete_response": complete_hashes == pool_hashes},
        "run_wall_seconds": time.perf_counter() - started, "failed_attempts_including_warmup": all_errors}


def run_load(manifest, output, *, base_url="http://127.0.0.1:24000", requests=None,
             seed=42, concurrency=1, warmup=1, timeout=45, progress=None,
             selection="random", dataset_id="unspecified", plan_only=False, expected_device=None):
    target = urlsplit(base_url)
    if (target.scheme not in ("http", "https") or not target.hostname or target.username is not None
            or target.password is not None or target.query or target.fragment or target.path not in ("", "/")):
        raise ValueError("Expected an HTTP origin without credentials or query")
    target.port  # Validate malformed/out-of-range ports before output and network I/O.
    if (selection not in ("random", "all") or not isinstance(dataset_id, str)
            or not DATASET_ID.fullmatch(dataset_id) or type(plan_only) is not bool
            or expected_device not in (None, "cpu", "cuda")):
        raise ValueError("Invalid selection, dataset identity or device expectation")
    if selection == "all" and dataset_id == "unspecified":
        raise ValueError("All-mode requires an explicit dataset-id")
    if (type(warmup) is not int or warmup < 0 or type(concurrency) is not int or not 1 <= concurrency <= 16
            or type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0 or type(seed) is not int):
        raise ValueError("Invalid load settings")
    manifest = Path(manifest).resolve()
    manifest_hash = hashlib.sha256(manifest.read_bytes()).hexdigest()
    images = _inputs(manifest)
    if hashlib.sha256(manifest.read_bytes()).hexdigest() != manifest_hash:
        raise ValueError("Manifest changed during planning")
    if requests is None:
        requests = len(images) if selection == "all" else 10
    if type(requests) is not int or requests < 1:
        raise ValueError("Invalid request count")
    if selection == "all" and (requests != len(images) or len({image["sha256"] for image in images}) != len(images)):
        raise ValueError("All-mode requires every manifest input exactly once, with distinct hashes")
    target_url = base_url.rstrip("/") + "/v1/recognize"
    run_id = uuid.uuid4().hex
    jobs, planned = _plan(images, selection, requests, warmup, seed, run_id, dataset_id)
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=False)
    run = {"schema_version": SCHEMA_VERSION, "collector_version": COLLECTOR_VERSION,
           "run_id": run_id, "dataset_id": dataset_id, "selection": selection,
           "created_at_utc": datetime.now(timezone.utc).isoformat(), "target": target_url,
           "seed": seed, "requests": requests, "warmup": warmup, "concurrency": concurrency,
           "timeout_seconds": timeout, "timeout_scope": "socket_io_not_total_deadline",
           "input_manifest_sha256": manifest_hash,
           "inputs": [{key: value for key, value in image.items() if key != "path"} for image in images],
           "python": sys.version.split()[0], "retries": 0, "redirects": False,
           "expected_device": expected_device, "device_verified_by_client": False,
           "plan_only": plan_only, "latency_scope": "send_until_body_read_before_parse",
           "response_storage": "complete_known_contract_only; other bodies omitted with hash/status",
           "source_sha256": {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                             for name in ("load.py", "load_response.py")}}
    _write_json(directory / "run.json", run)
    _write_json(directory / "plan.json", {"schema_version": SCHEMA_VERSION, "attempts": planned})
    if plan_only:
        summary = {"schema_version": SCHEMA_VERSION, "collector_version": COLLECTOR_VERSION,
                   "complete": False, "plan_only": True, "planned_measured_attempts": requests,
                   "planned_warmup_attempts": warmup, "sent_attempts": 0,
                   "planned_unique_inputs": len({i["input_sha256"] for i in planned if i["phase"] == "measured"})}
        _write_json(directory / "summary.json", summary)
        return summary
    measured, all_errors = [], 0
    started = time.perf_counter()
    with ((directory / "attempts.jsonl").open("x", encoding="utf-8", newline="\n") as attempts,
          (directory / "responses.jsonl").open("x", encoding="utf-8", newline="\n") as responses):
        def record(result):
            nonlocal all_errors
            event, response = result
            response.update({key: event[key] for key in (
                "http_status", "request_id", "image_id", "response_completed", "client_error")})
            event["body_status"] = response["body_status"]
            responses.write(json.dumps(response, ensure_ascii=False, allow_nan=False) + "\n")
            responses.flush()
            attempts.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n")
            attempts.flush()
            if event["client_error"] or (event["http_status"] or 0) >= 500:
                all_errors += 1
            if event["phase"] == "measured":
                measured.append(event)
            if progress is not None:
                progress(event)

        for item, phase, sequence in jobs[:warmup]:
            record(_attempt(target_url, item, phase, sequence, timeout, run_id, dataset_id))
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            pending, sequence = {}, 0
            measured_jobs = jobs[warmup:]
            while sequence < requests or pending:
                while sequence < requests and len(pending) < concurrency:
                    item, phase, planned_sequence = measured_jobs[sequence]
                    future = executor.submit(_attempt, target_url, item, phase, planned_sequence,
                                             timeout, run_id, dataset_id)
                    pending[future] = sequence
                    sequence += 1
                done, _ = wait(pending, return_when=FIRST_COMPLETED)
                for future in sorted(done, key=lambda item: pending[item]):
                    record(future.result())
                    del pending[future]
    summary = _summary(measured, images, warmup, all_errors, started, selection)
    _write_json(directory / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--base-url", default="http://127.0.0.1:24000")
    parser.add_argument("--requests", type=int, help="Default: 10 random, or all manifest entries in all-mode")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=45)
    parser.add_argument("--selection", choices=("random", "all"), default="random")
    parser.add_argument("--dataset-id", default="unspecified")
    parser.add_argument("--expected-device", choices=("cpu", "cuda"))
    parser.add_argument("--plan-only", action="store_true", help="Write plan and metadata without HTTP requests")
    args = parser.parse_args()
    output = args.output or Path("runtime/load") / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])

    def progress(event):
        print(json.dumps(event, allow_nan=False), flush=True)

    try:
        summary = run_load(args.manifest, output, base_url=args.base_url, requests=args.requests,
                           seed=args.seed, concurrency=args.concurrency, warmup=args.warmup,
                           timeout=args.timeout, progress=progress, selection=args.selection,
                           dataset_id=args.dataset_id, plan_only=args.plan_only, expected_device=args.expected_device)
    except KeyboardInterrupt:
        print("load_interrupted; preserve partial plan/attempt/response artifacts", file=sys.stderr)
        return 130
    except (OSError, ValueError, TypeError, RecursionError, RuntimeError):
        print("load_configuration_or_output_error", file=sys.stderr)
        return 2
    print(json.dumps({"output": str(output), "summary": summary}, allow_nan=False), flush=True)
    return 1 if summary.get("failed_attempts_including_warmup", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
