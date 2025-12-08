# app/aggregator.py
from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from app.analytics.time_bucketed import compute_time_buckets
from app.analytics.percentiles import compute_all_percentiles

from app.models import (
    BlockedUrl,
    ClassificationSummary,
    MemorySummary,
    ClassificationEvent,
)


@dataclass
class TelemetryStore:
    classification_summary: ClassificationSummary
    memory_summary: MemorySummary
    classifications: List[Dict] = None

    def classification_buckets(self, granularity: str):
        return compute_time_buckets(self.classifications, granularity)
    
    def url_breakdown(self):
        from app.analytics.urls import url_analytics
        return url_analytics(self.classifications or [])


def build_telemetry_store(path: str | Path) -> TelemetryStore:
    path = Path(path)

    # Initialize classification metrics
    total_classifications = 0
    classification_events = []
    count_by_label: Dict[str, int] = defaultdict(int)
    count_by_source: Dict[str, int] = defaultdict(int)
    model_ms_sum = 0.0
    model_ms_count = 0
    blocked_url_counts: Dict[str, int] = defaultdict(int)
    latencies = []

    # Initialize memory metrics
    cleanup_samples = 0
    max_process_memory_mb: float = 0.0
    memory_sum = 0.0
    memory_count = 0
    ever_exceeded_half_limit = False

    if not path.exists():
        # No file? Return empty summaries, but don't blow up.
        classification_summary = ClassificationSummary(
            total_classifications=0,
            count_by_label={},
            count_by_source={},
            avg_model_ms=None,
            latency_percentiles={"p50": 0.0, "p90": 0.0, "p99": 0.0},
            top_blocked_urls=[],
        )
        memory_summary = MemorySummary(
            cleanup_samples=0,
            max_process_memory_mb=None,
            avg_process_memory_mb=None,
            ever_exceeded_half_limit=False,
        )
        return TelemetryStore(
            classification_summary=classification_summary,
            memory_summary=memory_summary,
            classifications=[],
        )

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                # Ignore bad lines
                continue

            # ---- Classification events ----
            if "label" in event:
                total_classifications += 1

                label = str(event.get("label"))
                count_by_label[label] += 1

                source = event.get("source")
                if source is not None:
                    count_by_source[str(source)] += 1

                model_ms = event.get("model_ms")
                if isinstance(model_ms, (int, float)):
                    model_ms_sum += float(model_ms)
                    model_ms_count += 1
                    latencies.append(float(model_ms))

                # Top blocked URLs
                if label == "block":
                    url = event.get("url")
                    if isinstance(url, str) and url:
                        blocked_url_counts[url] += 1
                
                if "ts" in event and isinstance(event["ts"], str):
                    try:
                        classification_events.append(
                            ClassificationEvent(
                                ts=event["ts"],
                                label=str(event.get("label")),
                                source=str(event.get("source", "")),
                                model_ms=float(event.get("model_ms", 0)),
                                url=event.get("url"),
                            )
                        )
                    except Exception:
                        pass

            # ---- Memory / cleanup events ----
            msg = event.get("msg") or event.get("message")
            if msg == "periodic_cleanup_completed":
                cleanup_samples += 1

                pm = event.get("process_memory_mb")
                lm = event.get("limit_mb")

                if isinstance(pm, (int, float)):
                    pm_f = float(pm)
                    memory_sum += pm_f
                    memory_count += 1
                    if pm_f > max_process_memory_mb:
                        max_process_memory_mb = pm_f

                    if isinstance(lm, (int, float)) and lm > 0:
                        if pm_f > 0.5 * float(lm):
                            ever_exceeded_half_limit = True

    avg_model_ms: Optional[float]
    if model_ms_count > 0:
        avg_model_ms = model_ms_sum / model_ms_count
    else:
        avg_model_ms = None

    latency_percentiles = compute_all_percentiles(latencies)
    avg_process_memory_mb: Optional[float]
    if memory_count > 0:
        avg_process_memory_mb = memory_sum / memory_count
        max_mem = max_process_memory_mb
    else:
        avg_process_memory_mb = None
        max_mem = None

    # Compute top blocked URLs
    top_blocked_urls: List[BlockedUrl] = []
    if blocked_url_counts:
        # sort by descending block_count
        sorted_items = sorted(
            blocked_url_counts.items(),
            key=lambda kv: kv[1],
            reverse=True,
        )
        # Take top 10 (or fewer)
        for url, count in sorted_items[:10]:
            top_blocked_urls.append(BlockedUrl(url=url, block_count=count))

    classification_summary = ClassificationSummary(
        total_classifications=total_classifications,
        count_by_label=dict(count_by_label),
        count_by_source=dict(count_by_source),
        avg_model_ms=avg_model_ms,
        latency_percentiles=latency_percentiles,
        top_blocked_urls=top_blocked_urls,
    )

    memory_summary = MemorySummary(
        cleanup_samples=cleanup_samples,
        max_process_memory_mb=max_mem,
        avg_process_memory_mb=avg_process_memory_mb,
        ever_exceeded_half_limit=ever_exceeded_half_limit,
    )

    return TelemetryStore(
        classification_summary=classification_summary,
        memory_summary=memory_summary,
        classifications=classification_events,
    )