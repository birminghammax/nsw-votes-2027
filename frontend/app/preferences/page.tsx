"use client";
import { useState } from "react";
export default function Preferences() {
  const [order, set] = useState("A B C"),
    [next, choose] = useState("B"),
    [last, finish] = useState(false);
  const ranking = [
    "A",
    ...(next ? [next] : []),
    ...(next && last ? [next === "B" ? "C" : "B"] : []),
  ];
  const excluded = order.split(" ");
  return (
    <>
      <p className="eyebrow">Hypothetical ballot</p>
      <h1>The Preference Factor</h1>
      <p>
        NSW Assembly voters may mark just one first preference or rank more
        candidates. In a federal House election voters are instructed to number
        every box.
      </p>
      <p>
        When the lowest candidate drops out, each ballot moves to its highest
        remaining preference. If none remains, it exhausts and leaves the count.
        The final two candidates compete for a majority of continuing ballots.
      </p>
      <section>
        <h2>Follow one vote</h2>
        <p>
          This illustrative ballot starts with A in a four-way contest. D
          remains in the final pair. Change which candidates drop out first.
        </p>
        <div className="flex flex-wrap gap-5">
          <label>
            Second preference{" "}
            <select value={next} onChange={(e) => choose(e.target.value)}>
              <option value="">Stop at A</option>
              <option>B</option>
              <option>C</option>
            </select>
          </label>
          {next && (
            <label>
              <input
                type="checkbox"
                checked={last}
                onChange={(e) => finish(e.target.checked)}
              />{" "}
              Rank {next === "B" ? "C" : "B"} third
            </label>
          )}
          <label>
            First two exclusions{" "}
            <select value={order} onChange={(e) => set(e.target.value)}>
              {["A B C", "A C B", "B A C", "C A B", "B C A", "C B A"].map(
                (o) => (
                  <option key={o} value={o}>
                    {o[0]} then {o[2]}
                  </option>
                ),
              )}
            </select>
          </label>
        </div>
        <div className="my-5 bg-wash p-5" role="status">
          <strong>Ballot · {ranking.join(" → ")}</strong>
          {[1, 2].map((i) => (
            <div key={i}>
              After excluding {excluded[i - 1]} ·{" "}
              {ranking.find((c) => !excluded.slice(0, i).includes(c)) ??
                "Exhausted"}
            </div>
          ))}
          <div>Final pair · {excluded[2]} and D</div>
        </div>
      </section>
      <a href="/simulator">Test the effect of exhaustion on a contest</a>
    </>
  );
}
