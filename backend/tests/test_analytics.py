# tests/test_time_buckets.py
import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def validate_bucket_structure(bucket):
    """
    Validates that a time bucket has the expected structure,
    without asserting specific values.
    """
    assert "bucket" in bucket
    assert "total" in bucket
    assert "allow" in bucket
    assert "block" in bucket
    assert "avg_model_ms" in bucket
    assert isinstance(bucket["total"], int)


# -------------------------------------------------------------------
# Tests for /analytics/classification/buckets
# -------------------------------------------------------------------

def test_classification_buckets_minute():
    res = client.get("/analytics/classification/buckets?granularity=minute")
    assert res.status_code == 200

    body = res.json()
    assert body["granularity"] == "minute"

    # buckets is a list
    buckets = body["buckets"]
    assert isinstance(buckets, list)

    # If any buckets exist, validate structure
    for b in buckets:
        validate_bucket_structure(b)


def test_classification_buckets_hour():
    res = client.get("/analytics/classification/buckets?granularity=hour")
    assert res.status_code == 200

    body = res.json()
    assert body["granularity"] == "hour"

    buckets = body["buckets"]
    assert isinstance(buckets, list)

    for b in buckets:
        validate_bucket_structure(b)


def test_classification_buckets_invalid_granularity():
    res = client.get("/analytics/classification/buckets?granularity=DAY")
    assert res.status_code == 400


# -------------------------------------------------------------------
# Tests for /analytics/buckets/{granularity}
# -------------------------------------------------------------------

def test_buckets_path_minute():
    res = client.get("/analytics/buckets/minute")
    assert res.status_code == 200

    body = res.json()
    assert body["granularity"] == "minute"
    buckets = body["buckets"]
    assert isinstance(buckets, list)

    for b in buckets:
        validate_bucket_structure(b)


def test_buckets_path_hour():
    res = client.get("/analytics/buckets/hour")
    assert res.status_code == 200

    body = res.json()
    assert body["granularity"] == "hour"
    buckets = body["buckets"]
    assert isinstance(buckets, list)

    for b in buckets:
        validate_bucket_structure(b)


def test_buckets_path_invalid():
    res = client.get("/analytics/buckets/somethingwrong")
    assert res.status_code == 400