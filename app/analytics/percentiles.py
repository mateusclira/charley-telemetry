from __future__ import annotations

from typing import List, Dict


def compute_percentile(sorted_values: List[float], pct: float) -> float:
    """
    Compute percentile using nearest-rank method.
    pct = 0.50, 0.90, 0.99, etc.
    """

    if not sorted_values:
        return 0.0

    k = pct * (len(sorted_values) - 1)
    f = int(k)
    c = min(f + 1, len(sorted_values) - 1)

    if f == c:
        return sorted_values[f]

    # Linear interpolation
    return sorted_values[f] + (sorted_values[c] - sorted_values[f]) * (k - f)


def compute_all_percentiles(values: List[float]) -> Dict[str, float]:
    """
    Returns p50, p90, p99.
    """
    if not values:
        return {"p50": 0.0, "p90": 0.0, "p99": 0.0}

    vals = sorted(values)

    return {
        "p50": round(compute_percentile(vals, 0.50), 3),
        "p90": round(compute_percentile(vals, 0.90), 3),
        "p99": round(compute_percentile(vals, 0.99), 3),
    }