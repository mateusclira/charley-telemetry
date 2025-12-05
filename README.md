# Agent Charley – Telemetry & Control Plane Mini Assessment

## Context

Agent Charley is a macOS App(currently) + browser extension that detects and classifies phishing URLs.

- The **client + backend** emit structured logs in **NDJSON** (newline-delimited JSON).
- Each line is one log event with fields like (not exhaustive):
  - `ts`, `level`, `logger`, `msg`, `message`, `asctime`
  - For classification events: `url`, `label`, `confidence`, `reasons`, `indicators`, `model_ms`, `source`, `rid`, `index`
  - For health / memory events: `process_memory_mb`, `limit_mb`, `http_cache_mb`, `http_cache_size`, etc.

This exercise uses a real NDJSON log file from Agent Charley.

- File: `data/agent-charley.ndjson`
- Format: **one JSON object per line**.

Example lines (simplified):

```json
{"ts":"2025-12-03T20:18:38.096432+00:00","level":"INFO","logger":"agent-charley.api","msg":"batch_item","rid":"batch-1764793117745","index":2,"url":"https://phishtank.com/register.php","label":"allow","confidence":1.0,"reasons":["HSTS ..."],"indicators":["security:hsts_present:{}"],"model_ms":0.0,"source":"fastpath","message":"batch_item","asctime":"15:18:38"}

{"ts":"2025-12-03T20:20:12.925538+00:00","level":"INFO","logger":"agent-charley.api","msg":"periodic_cleanup_completed","timestamp":"2025-12-03T20:20:12.925118","http_cache_size":0,"http_cache_mb":0.0,"process_memory_mb":491.48,"limit_mb":3072,"message":"periodic_cleanup_completed","asctime":"15:20:12"}
```

(Actual file may contain more fields and message types; your code should be resilient to that.)

---

## Goal

Build a small **“Charley Telemetry & Control”** service that:

1. Reads & aggregates real Agent Charley logs from the NDJSON file.
2. Exposes an **HTTP API** with:
   - Analytics endpoints over classification events.
   - A small control-plane config API.

You can use **any language/framework** you like (Python, Node, Go, etc.).

Target time: **3-4 Hours**. It’s okay if you don’t finish everything; document what you’d do next.

---

## 1. Telemetry processing & aggregation

**Input:** `data/agent-charley.ndjson` (newline-delimited JSON).

Your service should, at startup:

1. Read the NDJSON file line by line.
2. **Identify classification events**:
   - A “classification event” is any log line that has a `label` field (e.g. `allow`, `warn`, `block`, `info`).
   - These may have `msg` values like `"classify_model"` or `"batch_item"`.
3. **Optionally** identify memory/cleanup events:
   - Lines with `msg` = `"periodic_cleanup_completed"` and fields like `process_memory_mb`, `limit_mb`, `http_cache_mb`, etc.

From **classification events**, compute global aggregates such as:

- `total_classifications`
- `count_by_label`  
  (e.g. how many `allow`, `warn`, `block`, `info`)
- `count_by_source`  
  (e.g. fastpath vs deep, if `source` exists)
- `avg_model_ms`  
  (average of `model_ms` where present)
- Top N URLs by number of `block` / `warn` decisions (optional but nice).

From **memory events**, compute:

- `cleanup_samples` count (how many `periodic_cleanup_completed` events)
- `max_process_memory_mb` observed
- `avg_process_memory_mb`
- A boolean like `ever_exceeded_half_limit`:  
  `true` if `process_memory_mb` was ever greater than 50% of `limit_mb`, otherwise `false`.

You can structure this in memory however you like. One possible shape:

```json
{
  "classification_summary": {
    "total_classifications": 123,
    "count_by_label": {
      "allow": 80,
      "warn": 20,
      "block": 23,
      "info": 0
    },
    "count_by_source": {
      "fastpath": 100,
      "deep": 23
    },
    "avg_model_ms": 145.2,
    "top_blocked_urls": [
      {"url": "https://example1.com", "block_count": 7},
      {"url": "https://example2.com", "block_count": 3}
    ]
  },
  "memory_summary": {
    "cleanup_samples": 15,
    "max_process_memory_mb": 620.5,
    "avg_process_memory_mb": 480.1,
    "ever_exceeded_half_limit": true
  }
}
```

Edge cases matter more than exact numbers:

- Don’t crash if some lines don’t have `label`, `model_ms`, or `process_memory_mb`.
- Avoid division by zero and missing keys.
- Treat unknown fields defensively.

---

## 2. HTTP API – analytics endpoints

Expose an HTTP server with at least these endpoints:

### `GET /analytics/classification`

- Returns your `classification_summary` object (or equivalent).
- Should be valid JSON.

Example (shape only, not exact values):

```json
{
  "total_classifications": 123,
  "count_by_label": {
    "allow": 80,
    "warn": 20,
    "block": 23,
    "info": 0
  },
  "count_by_source": {
    "fastpath": 100,
    "deep": 23
  },
  "avg_model_ms": 145.2,
  "top_blocked_urls": [
    {"url": "https://example1.com", "block_count": 7}
  ]
}
```

### `GET /analytics/memory`

- Returns your `memory_summary` object (or equivalent), e.g.:

```json
{
  "cleanup_samples": 15,
  "max_process_memory_mb": 620.5,
  "avg_process_memory_mb": 480.1,
  "ever_exceeded_half_limit": true
}
```

You may add additional analytics endpoints if you’d like (for example, “top_warned_urls”, or stats filtered by `source`).

---

## 3. HTTP API – simple control plane config

Implement a basic **global config** for the Agent Charley backend, stored either:

- in memory, or
- in a simple JSON/YAML file on disk.

For this exercise, assume **one environment** (you can imagine this as the “default org” config). A config might look like:

```json
{
  "sensitivity": "HIGH",        // e.g., LOW / MEDIUM / HIGH
  "default_action": "WARN",     // ALLOW / WARN / BLOCK
  "deep_scan_enabled": true,
  "max_model_ms_warning": 250   // threshold in ms when you'd raise a warning
}
```

Add endpoints:

### `GET /config`

- Returns the current config.
- If nothing has been set yet, return a sensible default config.

### `PUT /config`

- Accepts a JSON body to update the config.  
- At a minimum, support updating:
  - `sensitivity`
  - `default_action`
  - `deep_scan_enabled`
  - `max_model_ms_warning`
- Basic validation is enough (e.g., ensure `sensitivity` is one of LOW/MEDIUM/HIGH).

It’s OK if configs do **not** persist across restarts, but persisting them to a file is a nice bonus.

---

## 4. Nice-to-haves (optional)

If you have extra time, any of these are bonus points:

- Unit tests for your aggregation logic.
- Time-bucketed analytics (e.g., stats by minute or hour using `ts`).
- A very simple HTML dashboard (even just a table) that calls your APIs.
- A separation between:
  - “raw NDJSON reader/aggregator” module and
  - “HTTP server” module.

---

## What we care about

We’re primarily looking for:

- **How you make sense of real logs** (filtering, aggregating, naming, structure).
- **Clear API design** for analytics & config.
- **Code clarity**: reasonable structure, naming, and error handling.
- **Operational mindset**: even though you don’t need to implement CI/CD here, we value small choices that show you think about real-world use (e.g., not crashing on bad lines, being defensive).

Don’t worry about picking the “perfect” framework or stack; we care more about your reasoning and how you structure the problem.
