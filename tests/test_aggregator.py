import json
from pathlib import Path
from app.aggregator import build_telemetry_store


def test_aggregator_basic(tmp_path):
    # Create a small NDJSON test file
    f = tmp_path / "sample.ndjson"
    f.write_text(
        "\n".join([
            json.dumps({
                "ts": "2025-12-03T20:18:38",
                "label": "allow",
                "source": "fastpath",
                "model_ms": 5.0,
                "url": "https://example.com"
            }),
            json.dumps({
                "ts": "2025-12-03T20:18:40",
                "label": "block",
                "source": "fastpath",
                "model_ms": 10.0,
                "url": "https://malicious.com"
            }),
            json.dumps({
                "msg": "periodic_cleanup_completed",
                "process_memory_mb": 500,
                "limit_mb": 1000
            }),
        ])
    )

    store = build_telemetry_store(f)

    # Classification summary tests
    cs = store.classification_summary
    assert cs.total_classifications == 2
    assert cs.count_by_label["allow"] == 1
    assert cs.count_by_label["block"] == 1
    assert cs.count_by_source["fastpath"] == 2
    assert cs.avg_model_ms == 7.5  # (5 + 10)/2

    # Blocked URLs
    assert cs.top_blocked_urls[0].url == "https://malicious.com"
    assert cs.top_blocked_urls[0].block_count == 1

    # Memory summary tests
    ms = store.memory_summary
    assert ms.cleanup_samples == 1
    assert ms.max_process_memory_mb == 500
    assert ms.avg_process_memory_mb == 500
    assert ms.ever_exceeded_half_limit is False