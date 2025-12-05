const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function getJson(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    throw new Error(`Request failed: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export function fetchClassificationSummary() {
  return getJson("/analytics/classification");
}

export function fetchMemorySummary() {
  return getJson("/analytics/memory");
}

export function fetchBuckets(granularity = "hour") {
  // using the query-style endpoint you already have
  return getJson(`/analytics/classification/buckets?granularity=${granularity}`);
}

export function fetchUrls() {
  return getJson("/analytics/urls");
}