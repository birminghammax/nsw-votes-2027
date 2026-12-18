"use client";
import { useState } from "react";
import { scaleUtc, scaleLinear, area, line, utcFormat } from "d3";
import type { Data, Forecast, Poll } from "../types";
import { metrics, date, percent, unique, RecordView } from "./shared";

const day = (iso: string) =>
  new Date(iso).toLocaleDateString("en-CA", { timeZone: "Australia/Sydney" });
export default function Tracker({
  polls,
  averages,
  events,
  today,
}: {
  polls: Poll[];
  averages: Pick<Forecast, "statewide" | "published_at">[];
  events: Data["events"];
  today: string;
}) {
  const [metric, setMetric] = useState("primary"),
    [series, setSeries] = useState(""),
    [firm, setFirm] = useState(""),
    [days, setDays] = useState(0),
    [selected, choose] = useState("");
  const options = unique([
    ...polls.flatMap((p) => Object.keys(p.estimates[metric] ?? {})),
    ...averages.flatMap((f) => Object.keys(f.statewide.mean?.[metric] ?? {})),
  ]);
  const key = options.includes(series) ? series : options[0];
  const end = days ? today : "2027-12-31";
  const start = days
    ? new Date(Date.parse(end) - 86400000 * days).toISOString().slice(0, 10)
    : "2023-01-01";
  const inRange = (d: string) => d >= start && d <= end;
  const points = polls.filter(
    (p) =>
      (!firm || p.pollster === firm) &&
      inRange(day(p.published_at)) &&
      p.estimates[metric]?.[key] != null,
  );
  const active = points.find((p) => p.id === selected);
  const trend = averages
    .filter((f) => inRange(day(f.published_at)))
    .reverse()
    .map(({ published_at, statewide: s }) => ({
      d: new Date(day(published_at)),
      m: s.mean?.[metric]?.[key],
      lo: s.lower?.[metric]?.[key],
      hi: s.upper?.[metric]?.[key],
    }));
  const annotations = events
    .filter((e) => inRange(e.day))
    .sort((a, b) => a.day.localeCompare(b.day));
  const x = scaleUtc()
    .domain([new Date(start), new Date(end)])
    .range([70, 771]);
  const y = scaleLinear()
    .domain([metric === "net_approval" ? -1 : 0, 1])
    .range([300, 40]);
  const band = area<(typeof trend)[number]>()
    .defined((t) => t.m != null && t.lo != null && t.hi != null)
    .x((t) => x(t.d))
    .y0((t) => y(t.lo!))
    .y1((t) => y(t.hi!));
  const curve = line<(typeof trend)[number]>()
    .defined((t) => t.m != null)
    .x((t) => x(t.d))
    .y((t) => y(t.m!));
  const hasValues = points.length > 0 || trend.some((t) => t.m != null);
  return (
    <section aria-label="Tracker">
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
        <label>
          Measure
          <select
            className="block w-full"
            value={metric}
            onChange={(e) => {
              setMetric(e.target.value);
              choose("");
            }}
          >
            {Object.entries(metrics)
              .slice(0, 8)
              .map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
          </select>
        </label>
        <label>
          Series
          <select
            className="block w-full"
            value={key ?? ""}
            disabled={!options.length}
            onChange={(e) => setSeries(e.target.value)}
          >
            {options.length ? (
              options.map((s) => <option key={s}>{s}</option>)
            ) : (
              <option value="">No data</option>
            )}
          </select>
        </label>
        <label>
          Observed polls
          <select
            className="block w-full"
            value={firm}
            onChange={(e) => setFirm(e.target.value)}
          >
            <option value="">All pollsters</option>
            {unique(polls.map((p) => p.pollster)).map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Period
          <select
            className="block w-full"
            value={days}
            onChange={(e) => setDays(+e.target.value)}
          >
            <option value="0">2023–2027</option>
            {[30, 90, 365].map((n) => (
              <option key={n} value={n}>
                Past {n} days
              </option>
            ))}
          </select>
        </label>
      </div>
      <div role="status" className="bg-wash p-5 mb-4">
        {hasValues ? (
          <strong>
            {key} · {metrics[metric]} · {points.length}{" "}
            {points.length === 1 ? "observation" : "observations"}
          </strong>
        ) : polls.length || averages.length ? (
          "No published data for this selection."
        ) : (
          "No verified statewide polls or polling averages are available."
        )}
      </div>
      {hasValues && (
        <>
          <p>
            Dots show polls. The line shows the published polling average across
            firms, with shading for reported uncertainty where available.
            Numbers mark verified events.
          </p>
          <div
            role="region"
            aria-label="Scrollable chart"
            tabIndex={0}
            className="overflow-auto"
          >
            <svg
              viewBox="0 0 840 360"
              role="img"
              aria-label={
                metrics[metric] + " for " + key + ". Circles show individual surveys. The line shows the average. Use the poll selector and average table below for exact values."
              }
              className="min-w-[680px] w-full"
            >
              {y.ticks(5).map((v) => (
                <g key={v}>
                  <text textAnchor="end" x={60} y={y(v) + 5}>
                    {Math.round(v * 100)}%
                  </text>
                  <line x1={70} x2={771} y1={y(v)} y2={y(v)} stroke="#ced8dc" />
                </g>
              ))}
              {x.ticks(5).map((d) => (
                <text key={+d} textAnchor="middle" x={x(d)} y={333}>
                  {utcFormat(days && days <= 90 ? "%d %b" : "%b %Y")(d)}
                </text>
              ))}
              {annotations.map((e, i) => (
                <g key={i}>
                  <line
                    x1={x(new Date(e.day))}
                    x2={x(new Date(e.day))}
                    y1="35"
                    y2="300"
                    stroke="#495c69"
                    strokeDasharray="3 4"
                  />
                  <text x={x(new Date(e.day))} y="25" textAnchor="middle">
                    {i + 1}
                  </text>
                </g>
              ))}
              <path d={band(trend) ?? ""} fill="#bde6e0" />
              <path
                d={curve(trend) ?? ""}
                fill="none"
                stroke="#00635f"
                strokeWidth="3"
              />
              {trend.map(
                (t, i) =>
                  t.m != null && (
                    <rect
                      key={i}
                      x={x(t.d) - 3}
                      y={y(t.m) - 3}
                      width={6}
                      height={6}
                      fill="#00635f"
                    />
                  ),
              )}
              {points.map((p) => (
                <circle
                  key={p.id}
                  className="cursor-pointer"
                  cx={x(new Date(day(p.published_at)))}
                  cy={y(p.estimates[metric][key]!)}
                  r={active === p ? 10 : 6}
                  fill="#182635"
                  stroke="white"
                  strokeWidth="2"
                  onClick={() => choose(p.id)}
                >
                  <title>
                    {[
                      p.pollster,
                      date(p.published_at),
                      percent(p.estimates[metric][key]),
                    ].join(" · ")}
                  </title>
                </circle>
              ))}
            </svg>
          </div>
          {!!points.length && (
            <label>
              Inspect an observed poll
              <select
                className="block my-3"
                value={active?.id ?? ""}
                onChange={(e) => choose(e.target.value)}
              >
                <option value="">Select a poll</option>
                {points.map((p) => (
                  <option key={p.id} value={p.id}>
                    {date(p.published_at)} · {p.pollster} ·{" "}
                    {percent(p.estimates[metric][key])} · #{p.id}
                  </option>
                ))}
              </select>
            </label>
          )}
          {active && <RecordView poll={active} />}
          {trend.some((t) => t.m != null) && (
            <details className="my-5">
              <summary>Polling average values</summary>
              <div
                className="overflow-auto"
                tabIndex={0}
                role="region"
                aria-label="Average values"
              >
                <table className="min-w-[420px]">
                  <caption className="sr-only">{metrics[metric]} polling averages for {key}</caption>
                  <thead>
                    <tr>
                      <th>Published</th>
                      <th>Average</th>
                      <th>Lower</th>
                      <th>Upper</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trend.map(
                      (t, i) =>
                        t.m != null && (
                          <tr key={i}>
                            <td>{date(t.d.toISOString())}</td>
                            <td>{percent(t.m)}</td>
                            <td>{percent(t.lo)}</td>
                            <td>{percent(t.hi)}</td>
                          </tr>
                        ),
                    )}
                  </tbody>
                </table>
              </div>
            </details>
          )}
        </>
      )}
      {!!annotations.length && (
        <ol className="list-decimal ml-5">
          {annotations.map((e, i) => (
            <li key={i}>
              <a href={e.url}>
                {date(e.day)} · {e.label}
              </a>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
