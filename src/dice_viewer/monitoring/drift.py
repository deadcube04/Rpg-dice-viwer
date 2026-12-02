"""Descriptive two-sample KS distance and categorical PSI; no alert thresholds."""

from bisect import bisect_right
from collections import Counter
import math


def ks_distance(reference: list[float], production: list[float]) -> dict:
    """Exact empirical CDF distance on the union of observed values, with ties."""
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in reference + production):
        raise ValueError("KS observations must be finite numbers, excluding booleans")
    left, right = sorted(reference), sorted(production)
    n, m = len(left), len(right)
    result = {"status": "ok" if n and m else "unavailable", "n_reference": n,
              "n_production": m, "distance": None, "at_value": None, "max_locations": [],
              "ecdf": [], "method": "exact_empirical_cdfs_on_observed_union",
              "reason": None if n and m else "empty_reference_or_production",
              "p_value": None, "p_value_policy": "not_computed; related images preclude naive independent-sample inference"}
    if not n or not m:
        return result
    maximum, locations, grid = -1, [], []
    for value in sorted(set(left) | set(right)):
        a, b = bisect_right(left, value), bisect_right(right, value)
        # Common denominator n*m keeps comparisons of maxima exact in integer arithmetic.
        numerator = abs(a * m - b * n)
        grid.append({"value": value, "reference_le_count": a, "production_le_count": b,
                     "reference_cdf": a / n, "production_cdf": b / m,
                     "absolute_difference": numerator / (n * m)})
        if numerator > maximum:
            maximum, locations = numerator, [value]
        elif numerator == maximum:
            locations.append(value)
    result.update(distance=maximum / (n * m), at_value=locations[0], max_locations=locations, ecdf=grid)
    return result


def categorical_psi(reference: list[int], production: list[int], *, categories: list[int], alpha: float) -> dict:
    """PSI on fixed categories, with additive count smoothing and renormalization."""
    if (not categories or any(type(category) is not int for category in categories)
            or len(set(categories)) != len(categories) or type(alpha) not in (int, float)
            or not math.isfinite(alpha) or alpha <= 0):
        raise ValueError("Distinct integer categories and positive finite alpha are required")
    allowed = set(categories)
    if any(type(x) is not int or x not in allowed for x in reference + production):
        raise ValueError("PSI observations must belong to the fixed category domain")
    n, m = len(reference), len(production)
    result = {"status": "ok" if n and m else "unavailable", "n_reference": n,
              "n_production": m, "categories": categories, "alpha": alpha,
              "smoothing": "add_alpha_to_counts_then_normalize", "log_base": "natural",
              "psi": None, "kl_reference_to_production": None, "kl_production_to_reference": None,
              "table": [], "reason": None if n and m else "empty_reference_or_production"}
    if not n or not m:
        return result
    a, b, k = Counter(reference), Counter(production), len(categories)
    table = []
    for category in categories:
        p, q = (a[category] + alpha) / (n + k * alpha), (b[category] + alpha) / (m + k * alpha)
        table.append({"category": category, "reference_count": a[category], "production_count": b[category],
                      "reference_raw_proportion": a[category] / n, "production_raw_proportion": b[category] / m,
                      "reference_smoothed_proportion": p, "production_smoothed_proportion": q,
                      "psi_contribution": (q - p) * math.log(q / p),
                      "kl_reference_to_production_contribution": p * math.log(p / q),
                      "kl_production_to_reference_contribution": q * math.log(q / p)})
    result.update(psi=math.fsum(row["psi_contribution"] for row in table), table=table,
                  kl_reference_to_production=math.fsum(row["kl_reference_to_production_contribution"] for row in table),
                  kl_production_to_reference=math.fsum(row["kl_production_to_reference_contribution"] for row in table))
    return result
