import { useState } from "react";

export default function UrlTable({ data }) {
  const [page, setPage] = useState(0);
  const pageSize = 10;

  // Sort by highest "total"
  const sorted = [...data].sort((a, b) => b.total - a.total);

  const start = page * pageSize;
  const end = start + pageSize;

  const rows = sorted.slice(start, end);

  return (
    <div>
      <h2>Per-URL Analytics</h2>

      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th style={{ textAlign: "left" }}>URL</th>
            <th>Total</th>
            <th>Blocks</th>
            <th>Avg ms</th>
          </tr>
        </thead>

        <tbody>
          {rows.map((row) => (
            <tr key={row.url}>
              <td>{row.url}</td>
              <td>{row.total}</td>
              <td>{row.blocks}</td>
              <td>{row.avg_ms}</td>
            </tr>
          ))}
        </tbody>
      </table>

      {/* Pagination */}
      <div style={{ marginTop: "1rem", display: "flex", gap: "1rem" }}>
        <button disabled={page === 0} onClick={() => setPage(page - 1)}>
          ← Previous
        </button>

        <span>
          Page {page + 1} of {Math.ceil(sorted.length / pageSize)}
        </span>

        <button
          disabled={end >= sorted.length}
          onClick={() => setPage(page + 1)}
        >
          Next →
        </button>
      </div>
    </div>
  );
}