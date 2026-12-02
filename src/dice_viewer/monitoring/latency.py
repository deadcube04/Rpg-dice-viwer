"""Nonparametric summaries of individual, completed HTTP response durations."""

import math
import statistics


def linear_quantile(ordered: list[float], fraction: float) -> float:
    """Linear interpolation at (n-1)*fraction, including both end points."""
    if not ordered or not 0 <= fraction <= 1:
        raise ValueError("A nonempty ordered sample and fraction in [0,1] are required")
    position = (len(ordered) - 1) * fraction
    low, high = math.floor(position), math.ceil(position)
    weight = position - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def describe(values: list[float]) -> dict:
    """No trimming or imputation; unavailable statistics are explicit None values."""
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in values):
        raise ValueError("Latency values must be finite nonnegative numbers, excluding booleans")
    ordered = sorted(values)
    names = ("min_ms", "max_ms", "mean_ms", "median_ms", "q1_ms", "q3_ms", "iqr_ms",
             "p50_nearest_rank_ms", "p90_ms", "p95_ms", "p99_ms")
    result = {"status": "ok" if ordered else "unavailable", "n": len(ordered), "unit": "ms",
              "reason": None if ordered else "no_eligible_completed_responses",
              "percentile_method": "nearest_rank", "quartile_method": "linear_interpolation",
              "median_method": "arithmetic", **dict.fromkeys(names)}
    if not ordered:
        return result
    q1, q3 = linear_quantile(ordered, 0.25), linear_quantile(ordered, 0.75)
    result.update(min_ms=ordered[0], max_ms=ordered[-1], mean_ms=statistics.fmean(ordered),
                  median_ms=statistics.median(ordered), q1_ms=q1, q3_ms=q3, iqr_ms=q3 - q1)
    for percentile in (50, 90, 95, 99):
        name = "p50_nearest_rank_ms" if percentile == 50 else f"p{percentile}_ms"
        result[name] = ordered[math.ceil(percentile * len(ordered) / 100) - 1]
    return result
