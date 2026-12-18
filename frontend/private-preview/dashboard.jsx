import { useState } from "react";
import { createRoot } from "react-dom/client";
import Explorer from "../app/distribution/explorer";

const modes = {
  historical: [
    "Historical recruitment",
    "The benchmark uses historical One Nation recruitment rates.",
  ],
  announced: [
    "Announced candidates stand",
    "Announced One Nation candidates stand. Other districts follow historical recruitment rates.",
  ],
  expanded: [
    "Expanded recruitment",
    "Announced candidates stand. Elsewhere, entry rates move halfway towards universal entry.",
  ],
  full: ["Universal entry", "One Nation contests all 93 districts."],
};
const palette = {
  Labor: "#c5253a",
  Coalition: "#145bb8",
  Greens: "#39831c",
  Independents: "#007777",
  "One Nation": "#ed8120",
  Others: "#707880",
};
const pct = (n) =>
  (n * 100).toLocaleString("en-AU", { maximumFractionDigits: 3 }) + "%";
const integer = (n) => n.toLocaleString("en-AU");

function Dashboard({ data }) {
  const [mode, setMode] = useState("historical");
  const [district, setDistrict] = useState("Albury");
  const { counts, draws, distribution, districts, audit } =
    data.scenarios[mode];
  const lookup = new Map(districts.map((d) => [d.name, d]));
  const seat = lookup.get(district);
  const [target, setTarget] = useState("Labor");
  const ranked = districts
    .map((d) => ({
      name: d.name,
      n: d.groups.find((g) => g.group === target).tips ?? 0,
    }))
    .sort((a, b) => b.n - a.n);
  return (
    <>
      <div className="demo">
        PRIVATE RESEARCH · PASS 4b · NOT FOR PUBLICATION
        <br />
        {modes[mode][0]}
      </div>
      <header>
        <div className="wrap mast">
          <a href="#overview" className="brand">
            <span>✓</span> NSW Votes <em>2027</em>
          </a>
          <nav>
            <a href="#districts">Electorates</a>
            <a href="#road">Road to 47</a>
            <a href="#distribution">Seat distributions</a>
          </nav>
        </div>
      </header>
      <main className="wrap" id="overview">
        <p className="eyebrow">
          Frozen 18 December 2026 · 50,000 simulations per scenario
        </p>
        <h1>Who reaches 47 seats?</h1>
        <p>
          These private scenarios explore how One Nation recruitment affects the
          93-seat NSW Assembly. Each assumes a different candidate field. The
          model assigns no probability to the scenarios themselves.
        </p>
        <label className="font-bold">
          Candidate field{" "}
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value)}
            className="max-w-full"
          >
            {Object.entries(modes).map(([key, [label]]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <p role="status" className="mt-3">
          {modes[mode][1]}
        </p>
        <aside
          className="bg-wash p-3 my-4"
          aria-live="polite"
          data-audit={mode}
        >
          <strong>One Nation statewide vote</strong>
          <p>
            Polling input {(100 * audit.input).toFixed(2)}% · Implied primary
            vote {(100 * audit.realised).toFixed(2)}%
          </p>
          <p>
            Using 2023 formal votes as turnout weights, districts with a
            candidate account for {(100 * audit.capacity).toFixed(2)}% of votes
            on average. In {(100 * audit.impossible).toFixed(2)}% of
            simulations, even winning every vote there would fall short of that
            simulation’s statewide input.
          </p>
          <p>
            The scenarios change both candidate coverage and statewide support.
            They cannot isolate the effect of recruitment alone.
          </p>
        </aside>
        <div
          className="grid grid-cols-2 md:grid-cols-4 gap-3"
          aria-live="polite"
        >
          {["Labor", "Coalition", "Hung", "Other"].map((key) => (
            <div
              key={key}
              className="p-3 bg-wash"
              style={{ borderTop: "5px solid " + (palette[key] ?? "#495c69") }}
            >
              <b>{key === "Hung" ? "Hung parliament" : key + " majority"}</b>
              <strong
                className="block text-2xl md:text-4xl my-2"
                data-outcome={key}
              >
                {pct(counts[key] / draws)}
              </strong>
              {integer(counts[key])} of {integer(draws)}
            </div>
          ))}
        </div>
        <p className="mt-3">
          A majority requires 47 seats. Zero observed wins do not rule out an
          outcome. The model missed three historical checks covering overall
          Brier score, Brier score in unselected contests and 95% interval
          coverage. Prospective validation is pending.
        </p>
        <section id="districts">
          <h2>Electorates</h2>
          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <p>
                Map colours show the group with the most simulated wins. Select
                a district on the map or use the list to inspect smaller seats.
              </p>
              <svg
                viewBox="0 0 600 450"
                className="w-full"
                aria-label="NSW district leaders"
                role="img"
              >
                {data.paths.map(({ name, d }) => {
                  const g = lookup.get(name).groups[0];
                  return (
                    <path
                      key={name}
                      data-seat={name}
                      d={d}
                      fill={palette[g.group]}
                      stroke="white"
                      strokeWidth=".75"
                      style={{ cursor: "pointer" }}
                      onClick={() => setDistrict(name)}
                    >
                      <title>
                        {name} · {g.group} {pct(g.wins / draws)}
                      </title>
                    </path>
                  );
                })}
                <path
                  d={data.paths.find((p) => p.name === district).d}
                  fill="none"
                  stroke="#182635"
                  strokeWidth="2"
                  pointerEvents="none"
                />
              </svg>
              <div className="flex flex-wrap gap-3 text-sm">
                {Object.entries(palette).map(([group, c]) => (
                  <span key={group}>
                    <span
                      style={{ background: c }}
                      className="inline-block w-3 h-3"
                    />{" "}
                    {group}
                  </span>
                ))}
              </div>
              <small>
                {data.copyright} CC BY 4.0 · {data.changes}
              </small>
            </div>
            <div>
              <label>
                Electorate{" "}
                <select
                  value={district}
                  onChange={(e) => setDistrict(e.target.value)}
                >
                  {districts.map((d) => (
                    <option key={d.name}>{d.name}</option>
                  ))}
                </select>
              </label>
              <h3 className="mt-5">{district}</h3>
              <table>
                <thead>
                  <tr>
                    <th>Group</th>
                    <th>Mean primary</th>
                    <th>Win rate</th>
                  </tr>
                </thead>
                <tbody>
                  {seat.groups.map((g) => (
                    <tr key={g.group}>
                      <td>{g.group}</td>
                      <td>{pct(g.primary)}</td>
                      <td>{pct(g.wins / draws)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-3">
                One Nation entry in {pct(seat.entry)} of draws. Estimated
                preference exhaustion was {pct(seat.exhaustion)} under optional
                preferential voting.
              </p>
              <small>
                Win rates count simulated winners by group. They can differ
                slightly from the model’s integrated candidate probabilities.
              </small>
            </div>
          </div>
        </section>
        <section id="road">
          <h2>The Road to 47</h2>
          <label>
            Group{" "}
            <select value={target} onChange={(e) => setTarget(e.target.value)}>
              {["Labor", "Coalition", "Greens", "One Nation"].map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
          </label>
          <p className="mt-3">
            {target} reached a majority in{" "}
            {integer(ranked.reduce((s, r) => s + r.n, 0))} of 50,000 draws. The
            table ranks districts by how often they were the 47th win when
            ordered from largest to smallest winning margin. The archive
            contains no joint draw records for conditioning on individual seat
            results.
          </p>
          {ranked[0].n > 0 && (
            <table>
              <thead>
                <tr>
                  <th>Electorate</th>
                  <th>47th seat count</th>
                  <th>All draws</th>
                </tr>
              </thead>
              <tbody>
                {ranked
                  .filter((r) => r.n)
                  .slice(0, 5)
                  .map((r) => (
                    <tr key={r.name}>
                      <td>
                        <a
                          href="#districts"
                          onClick={() => setDistrict(r.name)}
                        >
                          {r.name}
                        </a>
                      </td>
                      <td>{integer(r.n)}</td>
                      <td>{pct(r.n / draws)}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          )}
        </section>
        <section id="distribution">
          <h2>Seat distributions</h2>
          <p>
            Choose a target to compare groups. The charts round to one decimal
            place. Use the exact counts above for rare majorities.
          </p>
          <Explorer distribution={distribution} draws={draws} />
        </section>
      </main>
    </>
  );
}

const root = createRoot(document.getElementById("root"));
fetch("summary", { cache: "no-store" })
  .then((r) => r.json())
  .then((data) => root.render(<Dashboard data={data} />))
  .catch(() =>
    root.render(
      <p>
        Private preview unavailable. Restart the local preview and use its new
        link.
      </p>,
    ),
  );
