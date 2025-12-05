from __future__ import annotations
from datetime import datetime
from collections import defaultdict
from typing import List, Dict

from app.models import ClassificationEvent


def compute_time_buckets(
    events: List[ClassificationEvent],
    granularity: str
) -> List[Dict]:
    """
    Compute time-bucketed classification metrics.

    Allowed granularities:
    - "minute" → YYYY-MM-DDTHH:MM
    - "hour"   → YYYY-MM-DDTHH
    """

    if granularity not in ("minute", "hour"):
        raise ValueError("granularity must be 'minute' or 'hour'")

    # Initialize buckets
    buckets = defaultdict(lambda: {
        "total": 0,
        "allow": 0,
        "block": 0,
        "sum_model_ms": 0.0,
    })

    for ev in events or []:
        try:
            ts = datetime.fromisoformat(ev.ts)
        except Exception:
            continue

        # Pick format
        if granularity == "minute":
            bucket_key = ts.strftime("%Y-%m-%dT%H:%M")
        else:
            bucket_key = ts.strftime("%Y-%m-%dT%H")

        b = buckets[bucket_key]
        b["total"] += 1

        # Only count allow/block — ignore unknowns silently
        if ev.label in ("allow", "block"):
            b[ev.label] += 1

        b["sum_model_ms"] += ev.model_ms

    # Convert to list form, computing avg_model_ms
    results = []
    for bucket_key, vals in sorted(buckets.items()):
        avg = vals["sum_model_ms"] / vals["total"] if vals["total"] else 0.0
        results.append({
            "bucket": bucket_key,
            "total": vals["total"],
            "allow": vals["allow"],
            "block": vals["block"],
            "avg_model_ms": round(avg, 3),
        })

    return results