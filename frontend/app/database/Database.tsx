"use client";
import { useState } from "react";
import type { Poll } from "../types";
import { RecordView, metrics, date, unique, percent } from "../polls/shared";

function exportCsv(rows: Poll[], demo: boolean) {
  const quote = (value: unknown) => {
    const str =
      value == null
        ? ""
        : typeof value === "object"
          ? JSON.stringify(value)
          : String(value);
    const safe =
      typeof value === "string" && /^[\s\u0000-\u001f]*[=+@-]/.test(str)
        ? "'" + str
        : str;
    return '"' + safe.replaceAll('"', '""') + '"';
  };
  const keys = Object.keys(rows[0]) as (keyof Poll)[];
  const body = [
    ["demonstration", ...keys],
    ...rows.map((row) => [demo, ...keys.map((k) => row[k])]),
  ]
    .map((r) => r.map(quote).join(","))
    .join("\r\n");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob(["\uFEFF", body], { type: "text/csv;charset=utf-8" }),
  );
  link.download = (demo ? "demo-" : "") + "nsw-polls.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
export default function Database({
  polls,
  demo,
}: {
  polls: Poll[];
  demo: boolean;
}) {
  const [term, search] = useState(""),
    [firm, filter] = useState(""),
    [metric, select] = useState(""),
    [scope, setScope] = useState(""),
    [order, sort] = useState("Latest first");
  const rows = polls.filter(
    (p) =>
      (!firm || firm === p.pollster) &&
      (!metric || p.estimates[metric]) &&
      (!scope || (p.district ?? "Statewide") === scope) &&
      JSON.stringify(p).toLowerCase().includes(term.trim().toLowerCase()),
  );
  rows.sort((a, b) =>
    order === "Largest sample"
      ? (b.sample_size ?? 0) - (a.sample_size ?? 0)
      : order === "Pollster"
        ? a.pollster.localeCompare(b.pollster)
        : (Date.parse(b.published_at) - Date.parse(a.published_at)) *
          (order === "Latest first" ? 1 : -1),
  );
  return (
    <section>
      <h2>Find a poll</h2>
      <div className="grid sm:grid-cols-3 lg:grid-cols-5 gap-3 mb-6">
        <label>
          Search records
          <input
            className="block w-full"
            type="search"
            value={term}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <label>
          Pollster
          <select
            className="block w-full"
            value={firm}
            onChange={(e) => filter(e.target.value)}
          >
            <option value="">All firms</option>
            {unique(polls.map((p) => p.pollster)).map((f) => (
              <option key={f}>{f}</option>
            ))}
          </select>
        </label>
        <label>
          Coverage
          <select
            className="block w-full"
            value={scope}
            onChange={(e) => setScope(e.target.value)}
          >
            <option value="">All areas</option>
            {unique(polls.map((p) => p.district ?? "Statewide")).map((f) => (
              <option key={f}>{f}</option>
            ))}
          </select>
        </label>
        <label>
          Measure
          <select
            className="block w-full"
            value={metric}
            onChange={(e) => select(e.target.value)}
          >
            <option value="">All measures</option>
            {Object.entries(metrics).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Sort by
          <select
            className="block w-full"
            value={order}
            onChange={(e) => sort(e.target.value)}
          >
            {["Latest first", "Oldest first", "Largest sample", "Pollster"].map(
              (s) => (
                <option key={s}>{s}</option>
              ),
            )}
          </select>
        </label>
      </div>
      <div className="flex flex-wrap gap-3 items-center mb-4">
        <strong role="status">
          {rows.length
            ? rows.length + " matching records"
            : polls.length
              ? "No matches"
              : "No verified polls available"}
        </strong>
        <button disabled={!rows.length} onClick={() => exportCsv(rows, demo)}>
          Download CSV
        </button>
      </div>
      {!!rows.length && (
        <div
          className="overflow-auto"
          role="region"
          aria-label="Poll results"
          tabIndex={0}
        >
          <table className="min-w-[620px]">
            <caption className="sr-only">Verified NSW Assembly poll disclosures</caption>
            <thead>
              <tr>
                {[
                  "Pollster and record",
                  "Published",
                  "Coverage",
                  "Sample",
                  "Weight",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((p) => (
                <tr key={p.id}>
                  <td className="w-2/5">
                    <details>
                      <summary>{p.pollster}</summary>
                      <RecordView poll={p} />
                    </details>
                  </td>
                  <td>{date(p.published_at)}</td>
                  <td>{p.district ?? "Statewide"}</td>
                  <td>{p.sample_size ?? "—"}</td>
                  <td>{percent(p.weight)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
