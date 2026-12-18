"use client";
import { useState } from "react";
import type { Forecast } from "../types";
import { SharesList, stamp, percent } from "../polls/shared";
const kind = {
  ELECTION_DAY: "Election-day forecast",
  POLLING_AVERAGE: "Polling average",
  NOWCAST: "Nowcast",
};
export default function Timeline({ history }: { history: Forecast[] }) {
  const [position, set] = useState(history.length - 1);
  const f = history[position];
  return (
    <section aria-label="Replay">
      <label>
        Publication
        <select
          value={position}
          onChange={(e) => set(+e.target.value)}
          className="block w-full"
        >
          {history.map((p, i) => (
            <option key={p.id} value={i}>
              {stamp(p.published_at)} · {kind[p.kind]}{" "}
              {p.demo ? "(demonstration)" : ""} · #{p.id}
            </option>
          ))}
        </select>
      </label>
      <label className="block mt-5">
        Snapshot {position + 1} of {history.length}
        <input
          type="range"
          min={0}
          max={history.length - 1}
          value={position}
          aria-valuetext={kind[f.kind] + " " + stamp(f.published_at)}
          onChange={(e) => set(+e.target.value)}
          className="w-full block"
        />
      </label>
      {f.demo && (
        <div className="demo">
          DEMONSTRATION DATA — NOT A REAL ELECTION FORECAST.
        </div>
      )}
      <article className="my-6">
        <h2 aria-live="polite">
          {kind[f.kind]} · {stamp(f.published_at)}
        </h2>
        <p>
          Cut-off {stamp(f.as_of)} · Calculated {stamp(f.calculated_at)} · Model{" "}
          {f.model_version}
          {f.draws
            ? " · " + f.draws.toLocaleString("en-AU") + " simulations"
            : ""}
        </p>
        {f.probabilities && (
          <SharesList values={{ "Parliament outcomes": f.probabilities }} />
        )}
        {f.distribution && (
          <div
            className="overflow-auto"
            role="region"
            tabIndex={0}
            aria-label="Seat projections"
          >
            <table>
              <caption className="sr-only">Seat projections for {stamp(f.published_at)}</caption>
              <thead>
                <tr>
                  <th>Group</th>
                  <th>Expected seats</th>
                  <th>Median</th>
                  <th>80% range</th>
                  <th>95% range</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(f.distribution).map(([k, v]) => (
                  <tr key={k}>
                    <th scope="row">{k}</th>
                    <td>{v.mean.toFixed(1)}</td>
                    <td>{v.quantiles[2]}</td>
                    <td>
                      {v.quantiles[1]}–{v.quantiles[3]}
                    </td>
                    <td>
                      {v.quantiles[0]}–{v.quantiles[4]}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {f.statewide.mean ? (
          <SharesList values={f.statewide.mean} />
        ) : (
          f.kind === "POLLING_AVERAGE" && <p>No published series available.</p>
        )}
        {!!Object.keys(f.seats).length && (
          <details className="my-5">
            <summary>District win probabilities</summary>
            {Object.entries(f.seats)
              .sort(([a], [b]) => a.localeCompare(b))
              .map(([name, s]) => (
                <p key={name}>
                  <strong>{name}</strong> ·{" "}
                  {Object.entries(s.win)
                    .map(([k, v]) => k + " " + percent(v))
                    .join(" · ")}
                </p>
              ))}
          </details>
        )}
      </article>
    </section>
  );
}
