// dashboard/src/App.jsx
import { useEffect, useState } from "react";
import UrlTable from "./components/UrlTable";
import {
  fetchClassificationSummary,
  fetchMemorySummary,
  fetchBuckets,
  fetchUrls,
} from "./api";

function Card({ title, children }) {
  return (
    <div
      style={{
        padding: "1rem",
        borderRadius: "8px",
        border: "1px solid #333",
        background: "#111",
        color: "#eee",
      }}
    >
      <h3 style={{ marginTop: 0, marginBottom: "0.5rem" }}>{title}</h3>
      {children}
    </div>
  );
}

function Table({ columns, rows, keyField }) {
  return (
    <table
      style={{
        width: "100%",
        borderCollapse: "collapse",
        marginTop: "0.5rem",
        fontSize: "0.9rem",
      }}
    >
      <thead>
        <tr>
          {columns.map((col) => (
            <th
              key={col.key}
              style={{
                textAlign: "left",
                padding: "0.4rem 0.6rem",
                borderBottom: "1px solid #444",
              }}
            >
              {col.label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, idx) => (
          <tr key={keyField ? row[keyField] ?? idx : idx}>
            {columns.map((col) => (
              <td
                key={col.key}
                style={{
                  padding: "0.4rem 0.6rem",
                  borderBottom: "1px solid #222",
                }}
              >
                {row[col.key]}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function App() {
  const [classification, setClassification] = useState(null);
  const [memory, setMemory] = useState(null);
  const [bucketsHour, setBucketsHour] = useState(null);
  const [urls, setUrls] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [urlsPage, setUrlsPage] = useState(0);
  const pageSize = 10;

  useEffect(() => {
    async function load() {
      try {
        setLoading(true);
        setError("");

        const [
          classificationRes,
          memoryRes,
          bucketsRes,
          urlsRes,
        ] = await Promise.all([
          fetchClassificationSummary(),
          fetchMemorySummary(),
          fetchBuckets("hour"),
          fetchUrls(),
        ]);

        setClassification(classificationRes);
        setMemory(memoryRes);
        setBucketsHour(bucketsRes);
        setUrls(urlsRes);
      } catch (err) {
        console.error(err);
        setError(err.message || "Failed to load analytics");
      } finally {
        setLoading(false);
      }
    }

    load();
  }, []);

  return (
    <div
      style={{
        minHeight: "100vh",
        padding: "1.5rem",
        background: "#050509",
        color: "#eee",
        fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
      }}
    >
      <h1 style={{ marginTop: 0, marginBottom: "1rem" }}>
        Charley Telemetry Dashboard
      </h1>

      {loading && <p>Loading analytics…</p>}
      {error && (
        <p style={{ color: "#f66" }}>
          Error loading analytics: {error}
        </p>
      )}

      {!loading && !error && (
        <>
          {/* Top cards */}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
              gap: "1rem",
              marginBottom: "1.5rem",
            }}
          >
            <Card title="Total Classifications">
              <p style={{ fontSize: "1.6rem", margin: 0 }}>
                {classification?.total_classifications ?? 0}
              </p>
            </Card>

            <Card title="Average Model Latency (ms)">
              <p style={{ fontSize: "1.6rem", margin: 0 }}>
                {classification?.avg_model_ms
                  ? classification.avg_model_ms.toFixed(2)
                  : "—"}
              </p>
            </Card>

            <Card title="Latency Percentiles (ms)">
              <p style={{ margin: 0 }}>p50: {classification.latency_percentiles?.p50 ?? "—"}</p>
              <p style={{ margin: 0 }}>p90: {classification.latency_percentiles?.p90 ?? "—"}</p>
              <p style={{ margin: 0 }}>p99: {classification.latency_percentiles?.p99 ?? "—"}</p>
            </Card>

            <Card title="Max Process Memory (MB)">
              <p style={{ fontSize: "1.6rem", margin: 0 }}>
                {memory?.max_process_memory_mb ?? "—"}
              </p>
            </Card>

            <Card title="Cleanup Samples">
              <p style={{ fontSize: "1.6rem", margin: 0 }}>
                {memory?.cleanup_samples ?? 0}
              </p>
            </Card>
          </div>

          {/* Buckets */}
          <section style={{ marginBottom: "1.5rem" }}>
            <h2>Per-Hour Classification Buckets</h2>
            <p style={{ fontSize: "0.85rem", opacity: 0.7 }}>
              Aggregated by hour using classification timestamps.
            </p>

            <Table
              keyField="bucket"
              columns={[
                { key: "bucket", label: "Hour" },
                { key: "total", label: "Total" },
                { key: "allow", label: "Allow" },
                { key: "block", label: "Block" },
                { key: "avg_model_ms", label: "Avg ms" },
              ]}
              rows={bucketsHour?.buckets ?? []}
            />
          </section>

          {/* URLs */}
          <section>
            <h2>Per-URL Breakdown</h2>
            <p style={{ fontSize: "0.85rem", opacity: 0.7 }}>
              Sorted by number of blocks (desc).
            </p>

            <UrlTable data={urls} />
          </section>
        </>
      )}
    </div>
  );
}