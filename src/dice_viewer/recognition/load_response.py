"""Allowlisted public V1 bodies for the standard-library load client."""

import math
import re


IDENTIFIER = re.compile(r"[0-9a-f]{32}\Z")
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
TYPES = {"d4", "d6", "d8", "d10", "d10_tens", "d12", "d20"}
REASONS = {"low_detection_confidence", "low_type_confidence", "low_value_confidence",
           "inconsistent_type_value"}
ERROR_MESSAGES = {
    "invalid_request": "Requisição incompatível com o contrato.",
    "unsupported_media_type": "Envie uma imagem JPEG ou PNG em corpo binário direto.",
    "image_too_large": "A imagem excede os limites de bytes, dimensões ou pixels.",
    "invalid_image": "Não foi possível decodificar a imagem estática enviada.",
    "storage_unavailable": "Não foi possível confirmar a persistência da imagem.",
    "model_unavailable": "O modelo está temporariamente indisponível.",
    "inference_timeout": "O prazo de processamento foi excedido.",
    "too_many_dice": "Foram detectados mais de oito candidatos; simplifique a cena.",
    "scene_too_complex": "O limite técnico de candidatos foi atingido; simplifique a cena.",
    "internal_error": "Não foi possível concluir o processamento.",
}


def _number(value, low=None, high=None):
    return (type(value) in (int, float) and math.isfinite(value)
            and (low is None or value >= low) and (high is None or value <= high))


def _keys(value, keys):
    return isinstance(value, dict) and set(value) == set(keys)


def _identifier(value, nullable=False):
    return ((value is None and nullable)
            or isinstance(value, str) and IDENTIFIER.fullmatch(value) is not None)


def _die(value):
    if not _keys(value, ("id", "bbox", "shape", "die_type", "face_value", "confidence",
                         "auto_accepted", "review_reasons")):
        return False
    confidence, bbox, reasons = value["confidence"], value["bbox"], value["review_reasons"]
    return (
        isinstance(value["id"], str) and re.fullmatch(r"die-[1-8]", value["id"]) is not None
        and isinstance(bbox, list) and len(bbox) == 4 and all(_number(n) for n in bbox)
        and (value["shape"] is None or value["shape"] in TYPES - {"d10_tens"})
        and (value["die_type"] is None or value["die_type"] in TYPES)
        and (value["face_value"] is None or type(value["face_value"]) is int)
        and _keys(confidence, ("detection", "type", "value"))
        and all(n is None or _number(n, 0, 1) for n in confidence.values())
        and type(value["auto_accepted"]) is bool and isinstance(reasons, list)
        and all(isinstance(reason, str) and reason in REASONS for reason in reasons)
    )


def contract_body(value):
    """Return the unchanged known body; omit unknown JSON/HTML and arbitrary text."""
    if not isinstance(value, dict) or not _identifier(value.get("request_id")):
        return None
    if not _identifier(value.get("image_id"), nullable=True):
        return None
    if _keys(value, ("request_id", "image_id", "error")):
        error = value["error"]
        if not _keys(error, ("code", "message", "retryable")):
            return None
        code = error["code"]
        if (not isinstance(code, str) or code not in ERROR_MESSAGES
                or error["message"] != ERROR_MESSAGES[code] or type(error["retryable"]) is not bool):
            return None
        return value
    if not _keys(value, ("request_id", "image_id", "status", "results", "dices_count",
                         "request_requires_review", "thresholds", "versions", "timings_ms")):
        return None
    if not _identifier(value["image_id"]):
        return None
    status, results, count = value["status"], value["results"], value["dices_count"]
    if (not isinstance(status, str) or status not in {"ok", "needs_review", "no_candidates"}
            or type(count) is not int or not 0 <= count <= 8
            or not isinstance(results, list) or len(results) != count
            or not all(_die(item) for item in results)
            or type(value["request_requires_review"]) is not bool):
        return None
    versions, timings, thresholds = value["versions"], value["timings_ms"], value["thresholds"]
    if (not _keys(versions, ("detector", "classifier", "labels", "preprocessing"))
            or not all(isinstance(v, str) and VERSION.fullmatch(v) for v in versions.values())
            or not _keys(timings, ("decode", "persist", "detect", "classify", "total"))
            or not all(_number(n, 0) for n in timings.values())
            or not _keys(thresholds, ("detection", "type", "value"))
            or not all(_number(n, 0, 1) for n in thresholds.values())
            or thresholds != {"detection": 0.95, "type": 0.8, "value": 0.8}):
        return None
    return value
