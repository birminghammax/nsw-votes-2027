"use client";
import { useState } from "react";
import type { Forecast } from "../types";
import { pct, colours } from "../forecast/shared";
export default function Explorer({
  distribution,
  draws,
}: {
  distribution: NonNullable<Forecast["distribution"]>;
  draws: number;
}) {
  const [target, set] = useState(47);
  return (
    <>
      <label className="font-bold">
        Seat target · {target}
        <input
          className="block w-full max-w-lg"
          type="range"
          min="0"
          max="93"
          value={target}
          onChange={(e) => set(+e.target.value)}
        />
      </label>
      {Object.entries(distribution)
        .filter(
          ([, d]) => d?.counts?.length === 94 && d.quantiles?.length === 5,
        )
        .map(([name, { counts, mean, mode, quantiles: q }]) => {
          const max = Math.max(...counts);
          return (
            <section key={name}>
              <h2>{name}</h2>
              <p role="status">
                In{" "}
                <strong>
                  {pct(counts.slice(target).reduce((a, b) => a + b, 0) / draws)}
                </strong>{" "}
                of simulations, {name} won at least {target} seats.
              </p>
              <div
                className="flex h-32 items-end border-b gap-px"
                aria-hidden="true"
              >
                {counts.map((n, i) => (
                  <div
                    key={i}
                    className={
                      "flex-1 " +
                      (colours[name] ?? "bg-others") +
                      (i < target ? " opacity-35" : "")
                    }
                    title={i + " seats · " + pct(n / draws)}
                    style={{ height: (n / max) * 100 + "%" }}
                  />
                ))}
              </div>
              <div className="flex justify-between text-sm">
                <span>0</span>
                <span>47 seats</span>
                <span>93</span>
              </div>
              <p>
                Median {q[2]} · Expected {mean.toFixed(1)} · Mode {mode}
                <br />
                80% prediction interval {q[1]}–{q[3]} seats · 95% interval{" "}
                {q[0]}–{q[4]} seats
              </p>
              <details>
                <summary>All seat probabilities for {name}</summary>
                <table>
                  <caption className="sr-only">{name} seat totals across simulations</caption>
                  <thead>
                    <tr>
                      <th>Seats</th>
                      <th>Simulations</th>
                      <th>Probability</th>
                    </tr>
                  </thead>
                  <tbody>
                    {counts.map((n, i) => (
                      <tr key={i}>
                        <td>{i}</td>
                        <td>{n}</td>
                        <td>{pct(n / draws)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </details>
            </section>
          );
        })}
    </>
  );
}
