from __future__ import annotations

from collections import defaultdict
from typing import List, Dict
from app.models import ClassificationEvent


def url_analytics(events: List[ClassificationEvent]) -> List[Dict]:
    """
    Returns per-URL stats:
    [
        { "url": "...", "total": X, "blocks": Y, "avg_ms": Z }
    ]
    """
    stats = defaultdict(lambda: {"total": 0, "blocks": 0, "sum_ms": 0.0})

    for ev in events:
        if not ev.url:
            continue

        s = stats[ev.url]
        s["total"] += 1
        if ev.label == "block":
            s["blocks"] += 1
        s["sum_ms"] += ev.model_ms

    result = []
    for url, s in stats.items():
        avg = s["sum_ms"] / s["total"] if s["total"] else 0
        result.append({
            "url": url,
            "total": s["total"],
            "blocks": s["blocks"],
            "avg_ms": round(avg, 3),
        })

    return sorted(result, key=lambda x: x["blocks"], reverse=True)