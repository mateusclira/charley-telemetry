from __future__ import annotations

from collections import defaultdict
from typing import List, Dict
from pydantic import BaseModel


def safe_get(ev, field: str):
    """Support dict OR Pydantic model."""
    if isinstance(ev, dict):
        return ev.get(field)
    if isinstance(ev, BaseModel):
        return getattr(ev, field, None)
    return None


def url_analytics(events: List) -> List[Dict]:
    """
    Returns per-URL stats:
    [
        { "url": "...", "total": X, "blocks": Y, "avg_ms": Z }
    ]
    """
    stats = defaultdict(lambda: {"total": 0, "blocks": 0, "sum_ms": 0.0})

    for ev in events:
        url = safe_get(ev, "url")
        if not url:
            continue

        label = safe_get(ev, "label")
        model_ms = safe_get(ev, "model_ms") or 0.0

        s = stats[url]
        s["total"] += 1
        if label == "block":
            s["blocks"] += 1

        try:
            s["sum_ms"] += float(model_ms)
        except Exception:
            pass

    # Build results list
    result = []
    for url, s in stats.items():
        avg = s["sum_ms"] / s["total"] if s["total"] else 0.0
        result.append(
            {
                "url": url,
                "total": s["total"],
                "blocks": s["blocks"],
                "avg_ms": round(avg, 3),
            }
        )

    # Sort: highest total
    return sorted(result, key=lambda x: x["total"], reverse=True)