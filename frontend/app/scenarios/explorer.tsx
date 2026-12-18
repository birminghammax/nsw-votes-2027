"use client";
import { useState, useEffect } from "react";
import {
  N,
  blocs,
  coverage,
  identities,
  rules,
  example,
  changes,
  query,
  readView,
  publicLink,
  validate,
  demoVersion,
  version,
  type Study,
  type View,
  type Source,
  type Matrix,
} from "./contract";
import { pc, delta, colours, leaders, checkedJSON } from "./format";
import { choiceLabel, coalitionShare, presets } from "./choices";
import { incumbents } from "./incumbents";
import Districts from "./districts";

const outcomes = [
  "Labor majority",
  "Coalition majority",
  "Greens majority",
  "One Nation majority",
  "Hung parliament",
];
const labels: Record<string, string>[] = [coverage, identities, rules];
const descriptions: Record<string, string> = {
  historical:
    "Use earlier recruitment patterns, allowing the statewide number to vary.",
  announced:
    "Keep announced candidates in every run. Use historical rates elsewhere.",
  expanded:
    "Keep announced candidates and move remaining entry rates halfway towards full coverage.",
  full: "Every district has a One Nation candidate in every run.",
};
const title = (d: Study, id: string) =>
  id
    .split("-")
    .map((part, i) => (i === 2 ? choiceLabel(d, id) : labels[i][part]))
    .join(" · ");
const most = (m: Matrix) =>
  leaders(m.outcomes)
    .map((i) => outcomes[i])
    .join(" and ");
function comparison(a: Matrix, b: Matrix) {
  const phrase = (s: Matrix) =>
    most(s)
      .replaceAll("Hung parliament", "a hung parliament")
      .replace(
        /(Labor|Coalition|Greens|One Nation) majority/g,
        "a $1 majority",
      );
  if (most(a) !== most(b))
    return (
      "The most frequent outcome" +
      (leaders(a.outcomes).length > 1 || leaders(b.outcomes).length > 1
        ? " (including ties)"
        : "") +
      " changes from " +
      phrase(a) +
      " to " +
      phrase(b) +
      "."
    );
  const diff = b.outcomes.map((v, i) => v - a.outcomes[i]);
  const k = leaders(diff.map(Math.abs))[0];
  if (diff[k])
    return (
      outcomes[k] +
      " frequency " +
      (diff[k] > 0 ? "rises" : "falls") +
      " by " +
      pc(Math.abs(diff[k]) / N).replace("%", "") +
      " percentage points."
    );
  const seats = b.seats.map((v, i) => v - a.seats[i]),
    i = leaders(seats.map(Math.abs))[0];
  return seats[i]
    ? blocs[i] +
        " has the largest change in expected seats (" +
        delta(seats[i]) +
        ")."
    : "Expected seats and outcome frequencies are unchanged.";
}

export default function Explorer({
  source,
  names,
}: {
  source: Source;
  names: string[];
}) {
  const [study, set] = useState<Study>(),
    [error, fail] = useState(""),
    [attempt, retry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      const local = source.mode === "private";
      const r = local
        ? await window.nswPrivateReview("study", controller.signal)
        : await fetch("/snapshots/" + source.hash + ".json", {
            signal: controller.signal,
          });
      if (!r.ok) {
        fail(
          "This snapshot is unavailable. " +
            (local
              ? "Open the original private preview link again."
              : "Please try again later."),
        );
        return;
      }
      const s = validate(
        await checkedJSON(r, source.hash),
        source.mode === "fixture" ? demoVersion :
          source.mode === "public" ? source.version ?? version : version,
        names,
      );
      if (!controller.signal.aborted) set(s);
    }
    load().catch(() => {
      if (!controller.signal.aborted)
        fail(
          "The snapshot could not be loaded and verified. No results are displayed.",
        );
    });
    return () => controller.abort();
  }, [attempt, names, source]);
  if (error)
    return (
      <div role="alert">
        {error}{" "}
        <button
          onClick={() => {
            fail("");
            retry(attempt + 1);
          }}
        >
          Retry
        </button>
      </div>
    );
  if (!study) return <p role="status">Checking the scenario data…</p>;
  return <Reader d={study} mode={source.mode} />;
}

function Reader({ d, mode }: { d: Study; mode: Source["mode"] }) {
  const [v, view] = useState(() => readView(d, location.search)),
    [copied, report] = useState("");
  useEffect(() => {
    // The fragment target becomes available only after the snapshot is verified.
    if (["#detail", "#districts", "#results"].includes(location.hash)) {
      document.getElementById(location.hash.slice(1))?.scrollIntoView();
    }
    function pop() {
      view(readView(d, location.search));
      report("");
    }
    window.addEventListener("popstate", pop);
    return () => window.removeEventListener("popstate", pop);
  }, [d]);
  function go(next: View) {
    history.pushState(null, "", query(d, next));
    view(next);
    report("");
  }
  if (!v)
    return (
      <div role="alert">
        This link is invalid or belongs to a retired snapshot.{" "}
        <button onClick={() => go(example)}>Open the dated example</button>
      </div>
    );
  const [m, f, r] = v.b.split("-"),
    x = d.settings[v.b],
    y = v.a ? d.settings[v.a] : null,
    b = d.matrices[x.matrix],
    a = y ? d.matrices[y.matrix] : null;
  const pair = y ? changes(d, x.matrix, y.matrix) : null;
  const top = pair
    ? d.districts
        .map((_, i) => i)
        .filter((i) => pair[i])
        .sort((i, j) => pair[j] - pair[i])
        .slice(0, 3)
    : [];
  const link = publicLink(d, v, mode, location.origin);
  const edit = (i: number, value: string) =>
    go({ ...v, b: [m, f, r].map((p, j) => (i === j ? value : p)).join("-") });
  const directed = r.startsWith("Coalition") ? "the Coalition" : "Labor";
  const fraction = Number(r.replace(/\D/g, ""));
  const changed = v.a
    ?.split("-")
    .flatMap((p, i) =>
      p === [m, f, r][i] ||
      (i === 2 && m === "full" && v.a?.startsWith("full-"))
        ? []
        : [["coverage", "sitting independents", "first choices"][i]],
    )
    .join(", ");
  const insight = a ? comparison(a, b) : "";
  const coverageCells = (id: string) => {
    const setting = d.settings[id],
      share = coalitionShare(d, id);
    return [
      Math.round(setting.contests),
      pc(setting.capacity),
      pc(setting.input),
      pc(setting.primary[3]),
      (100 * setting.displaced).toFixed(1) + " pp",
      share === null ? "N/A" : pc(share),
    ];
  };
  const columns = [...(v.a ? [coverageCells(v.a)] : []), coverageCells(v.b)];
  const options = (i: number) =>
    Object.entries(labels[i]).map(([k, t]) => (
      <option value={k} key={k}>
        {i === 2 ? choiceLabel(d, [m, f, k].join("-")) : t}
      </option>
    ));
  return (
    <>
      <div className="jump">
        <a href="#settings">Settings</a>
        <a href="#results">Results</a>
        <a href="#district-search">Find a district</a>
      </div>
      <div className="toolbar" id="settings">
        <b>
          {v.a
            ? "Compare A and B"
            : v.b === example.b
              ? "Example settings"
              : "Your settings"}
        </b>
        <div>
          <button
            className="primary"
            onClick={() => go({ ...v, a: v.b, b: v.a ?? v.b })}
          >
            {v.a ? "Swap A and B" : "Pin as A & compare"}
          </button>
          {v.a && (
            <button onClick={() => go({ ...v, a: undefined })}>Unpin A</button>
          )}
          <button onClick={() => go(example)}>Reset</button>
          {link && (
            <button
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(link);
                  report("Link copied");
                } catch {
                  report("Copy unavailable");
                }
              }}
            >
              Copy public link
            </button>
          )}
        </div>
      </div>
      <div className="presets">
        <strong>Try an example{a ? " for B" : ""}</strong>
        {presets(d).map(([id, label]) => (
          <button
            key={id}
            aria-pressed={v.b === id}
            onClick={() => go({ ...v, b: id })}
          >
            {label}
          </button>
        ))}
        <p className="fine">
          Each example uses past votes for seven independent MPs. The first two
          use historical recruitment. The second gives the Coalition half of
          displaced votes first, then its share of the rest.
        </p>
      </div>
      {v.a && (
        <div className="pin">
          <b>A · Pinned</b> {title(d, v.a)}
          <br />
          <b>B · Editing</b> {title(d, v.b)}
          <br />
          {changed
            ? "Changed assumptions — " + changed + "."
            : "Identical settings. Change a setting below to compare."}
        </div>
      )}
      <div className="sr-only" role="status" aria-atomic="true">
        {v.a && "A pinned. Editing B. "}
        {title(d, v.b)}. {most(b)} in {pc(Math.max(...b.outcomes) / N)} of runs.{" "}
        {m === "full" &&
          "Every district has a candidate, so replacement is inactive. "}
        {insight} {copied}
      </div>
      {copied && <p>{copied}</p>}
      <div className="workspace">
        <div className="assumptions">
          <h2>{a ? "Edit B" : "Set assumptions"}</h2>
          <label>
            1. One Nation coverage
            <select
              aria-describedby="coverage-note"
              value={m}
              onChange={(e) => edit(0, e.target.value)}
            >
              {options(0)}
            </select>
          </label>
          <p id="coverage-note">{descriptions[m]}</p>
          <label>
            2. If One Nation is absent
            <select
              aria-describedby="replacement-note"
              value={r}
              disabled={m === "full"}
              onChange={(e) => edit(2, e.target.value)}
            >
              {options(2)}
            </select>
          </label>
          <p id="replacement-note">
            {m === "full" ? (
              "One Nation stands everywhere, so no votes need to move. All nine rules give the same result."
            ) : r === "proportional" ? (
              "Where One Nation is absent, split its votes in proportion to local support for the remaining candidates."
            ) : (
              <>
                Where One Nation is absent, give {fraction}% of its votes to{" "}
                {directed} first.{" "}
                {fraction < 100 && (
                  <>
                    Split the rest proportionally, including {directed}. The
                    menu shows the combined share.
                  </>
                )}
              </>
            )}
          </p>
          <label>
            3. Sitting independents
            <select
              aria-describedby="mp-note"
              value={f}
              onChange={(e) => edit(1, e.target.value)}
            >
              {options(1)}
            </select>
          </label>
          <p id="mp-note">
            Neither setting accounts for Roy Butler or Jacqui Scruby as
            returning MPs.
          </p>
          <details>
            <summary>Which MPs are included?</summary>
            <p>
              Both settings use past votes for Helen Dalton (Murray) and Phil
              Donato (Orange). The seven-MP setting adds five more MPs.
            </p>
            <ul className="list-disc pl-5">
              {Object.entries(incumbents)
                .filter(([, mp]) => mp.matched === "seven")
                .map(([district, mp]) => (
                  <li key={district}>
                    {mp.name} ({district})
                  </li>
                ))}
            </ul>
            <p>
              The same number of candidates stand in both settings.{" "}
              <a href="/methodology">How the nine MPs are treated</a>.
            </p>
          </details>
          <div className="live">
            <b>
              {a ? "B · " : ""}
              {most(b)}
            </b>{" "}
            in {pc(Math.max(...b.outcomes) / N)} of runs
          </div>
          <div className="jump">
            <a href="#results">See results ↓</a>
            <a href="#districts">Find your district ↓</a>
          </div>
        </div>
        <div>
          <p className="eyebrow" id="results">
            {a
              ? "A vs B · 50,000 simulations each"
              : "Under these settings · 50,000 simulations"}
          </p>
          <h2>Who reaches 47 seats?</h2>
          {a && pair && (
            <div className="insight">
              <strong>{insight}</strong> The majority or hung outcome changes in{" "}
              {pc(pair[93] / N)} of paired runs.
              {top.length > 0 && (
                <>
                  {" "}
                  Winning blocs change most often in{" "}
                  {top.map((i, j) => (
                    <span key={i}>
                      {j ? ", " : ""}
                      <a
                        href="#districts"
                        onClick={() => go({ ...v, seat: d.districts[i].id })}
                      >
                        {d.districts[i].name}
                      </a>{" "}
                      ({pc(pair[i] / N)})
                    </span>
                  ))}
                  .
                </>
              )}
            </div>
          )}
          <table className="odds">
            <caption className="sr-only">
              Share of joint simulations by outcome
            </caption>
            <thead>
              <tr>
                <th>Outcome</th>
                {a && <th>A</th>}
                <th>{a ? "B" : "Frequency"}</th>
                {a && <th>Δ pp</th>}
              </tr>
            </thead>
            <tbody>
              {[0, 4, 1, 2, 3].map((i) => (
                <tr key={i}>
                  <th scope="row">
                    {outcomes[i]}
                    <span className="track" aria-hidden="true">
                      {[...(a ? [a] : []), b].map((s, j) => (
                        <i
                          key={j}
                          style={{
                            width: (100 * s.outcomes[i]) / N + "%",
                            background: colours[i === 4 ? 6 : i],
                          }}
                        />
                      ))}
                    </span>
                  </th>
                  {a && <td>{pc(a.outcomes[i] / N)}</td>}
                  <td>
                    <b>{pc(b.outcomes[i] / N)}</b>
                  </td>
                  {a && (
                    <td>
                      {delta(((b.outcomes[i] - a.outcomes[i]) / N) * 100)}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="fine">
            A majority requires 47 of 93 seats in the same run. If no party or
            coalition reaches 47, it is a hung parliament and who governs
            remains open. We never pool independents or other parties into a
            majority. {a && "Δ pp is B minus A in percentage points."} Zero
            means no such outcome in these runs. Changes use unrounded values.
          </p>
          <p className="fine">
            These scenarios have no independent validation. Some survey
            wording is unknown. How people would vote if their candidate
            were missing remains an assumption.{" "}
            <a href="/methodology">Read the assumptions</a>.
          </p>
          <a href="#settings">Change assumptions ↑</a>
          <section>
            <h2>Where do the votes go?</h2>
            <p>
              Statewide support assumes everyone can choose One Nation. Only
              voters in districts with a candidate can do so on the ballot.
              Coverage uses 2023 formal votes as a turnout proxy.
            </p>
            <table className="coverage">
              <caption className="sr-only">
                One Nation coverage and first preferences
              </caption>
              <thead>
                <tr>
                  <th>One Nation</th>
                  {y && <th>A</th>}
                  <th>{y ? "B" : "Mean"}</th>
                </tr>
              </thead>
              <tbody>
                {[
                  "Districts contested",
                  "Formal votes in those districts",
                  "Simulated statewide input",
                  "Realised first preferences",
                  "Displaced share",
                  "Coalition share of displaced votes",
                ].map((k, i) => (
                  <tr key={k}>
                    <th scope="row">{k}</th>
                    {columns.map((cells, j) => (
                      <td key={j}>{cells[i]}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="fine">
              Displacement is the difference in statewide percentage points. The
              Coalition share includes any votes it gets from the proportional
              split. N/A means no votes were displaced. These are alternative
              first choices. Transfers and exhaustion happen later in the count.
            </p>
          </section>
          <section>
            <h2>How the 93 seats divide</h2>
            <p>
              Expected seats are averages across whole elections. They can be
              fractional. Each strip spans 93 seats and uses unrounded means.
              Figures below may differ slightly through rounding.
            </p>
            <div className="strips">
              {[...(a ? [a] : []), b].map((s, i) => (
                <div key={i}>
                  <strong>{a ? (i ? "B" : "A") : ""}</strong>
                  <div className="strip" aria-hidden="true">
                    {s.seats.map((n, t) => (
                      <span
                        key={t}
                        style={{
                          width: (100 * n) / 93 + "%",
                          background: colours[t],
                        }}
                      />
                    ))}
                  </div>
                </div>
              ))}
              <b>47 · Majority</b>
            </div>
            <table className="seats">
              <caption className="sr-only">
                First preferences, mean seats and central seat ranges
              </caption>
              <thead>
                <tr>
                  {["Bloc", "First votes", "Mean", "80%", "95%"].map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {blocs.map((name, i) => (
                  <tr key={name}>
                    <th scope="row">
                      <i className="key" style={{ background: colours[i] }} />
                      {name}
                      {a && <small> B − A</small>}
                    </th>
                    <td>
                      {y && <small>A {pc(y.primary[i])}</small>}
                      {a ? "B " : ""}
                      {pc(x.primary[i])}
                      {y && (
                        <small>
                          {delta((x.primary[i] - y.primary[i]) * 100)} pp
                        </small>
                      )}
                    </td>
                    <td>
                      {a && <small>A {a.seats[i].toFixed(1)}</small>}
                      {a ? "B " : ""}
                      <b>{b.seats[i].toFixed(1)}</b>
                      {a && <small>{delta(b.seats[i] - a.seats[i])}</small>}
                    </td>
                    {[1, 0].map((k) => (
                      <td key={k}>
                        {a && (
                          <small>
                            A {a.intervals[i][k]}–{a.intervals[i][3 - k]}
                          </small>
                        )}
                        {a ? "B " : ""}
                        {b.intervals[i][k]}–{b.intervals[i][3 - k]}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="fine">
              Central ranges show the middle 80% and 95% of seat counts for each
              bloc. Endpoints are whole seats, so actual coverage can be higher.
            </p>
          </section>
        </div>
      </div>
      <Districts
        field={f}
        pinnedField={v.a?.split("-")[1]}
        d={d}
        a={a}
        b={b}
        pair={pair}
        seat={v.seat}
        select={(seat) => go({ ...v, seat })}
      />
      <p>
        <a href="#settings">Back to assumptions ↑</a> ·{" "}
        <a href="/methodology">How the simulations work</a> ·{" "}
        <a href="/sources">Sources and licences</a> ·{" "}
        <a href="/about">Privacy and corrections</a>
      </p>
      <p className="fine">
        Version {d.version}. Your browser calculates comparisons locally. A
        shared link reveals the settings and selected district.
      </p>
    </>
  );
}
