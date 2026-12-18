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
const title = (id: string) =>
  id
    .split("-")
    .map((part, i) => labels[i][part])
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
      pc(Math.abs(diff[k]) / N, 3).replace("%", "") +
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
      const r = await fetch(
        local ? "/review-data" : "/snapshots/" + source.hash + ".json",
        {
          ...(local
            ? {
                headers: {
                  "X-Review-Key": sessionStorage.getItem("study-key") ?? "",
                },
                cache: "no-store",
              }
            : {}),
          signal: controller.signal,
        },
      );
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
        source.mode === "fixture" ? demoVersion : version,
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
  const directed = r.replace(/[0-9]/g, "");
  const changed = v.a
    ?.split("-")
    .flatMap((p, i) =>
      p === [m, f, r][i]
        ? []
        : [["coverage", "recognition", "first choices"][i]],
    )
    .join(", ");
  const insight = a ? comparison(a, b) : "";
  const options = (i: number) =>
    Object.entries(labels[i]).map(([k, t]) => (
      <option value={k} key={k}>
        {t}
      </option>
    ));
  return (
    <>
      <div className="jump">
        <a href="#settings">Settings</a>
        <a href="#results">Results</a>
        <a href="#districts">Find a district</a>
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
          {v.a ? (
            <>
              <button
                className="primary"
                onClick={() => go({ ...v, a: v.b, b: v.a! })}
              >
                Swap A and B
              </button>
              <button onClick={() => go({ ...v, a: undefined })}>
                Unpin A
              </button>
            </>
          ) : (
            <button className="primary" onClick={() => go({ ...v, a: v.b })}>
              Pin as A &amp; compare
            </button>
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
      {v.a && (
        <div className="pin">
          <b>A · Pinned</b> {title(v.a)}
          <br />
          <b>B · Editing</b> {title(v.b)}
          <br />
          {changed
            ? "Changed assumptions — " + changed + "."
            : "Identical settings. Change a setting below to compare."}
        </div>
      )}
      <div className="sr-only" role="status">
        {title(v.b)}. {insight} {copied}
      </div>
      {copied && <p>{copied}</p>}
      <div className="workspace">
        <div className="assumptions">
          <h2>{a ? "Edit B" : "Set assumptions"}</h2>
          <label>
            1. One Nation coverage
            <select value={m} onChange={(e) => edit(0, e.target.value)}>
              {options(0)}
            </select>
          </label>
          <p>{descriptions[m]}</p>
          <label>
            2. Alternative first choices
            <select
              value={r}
              disabled={m === "full"}
              onChange={(e) => edit(2, e.target.value)}
            >
              {options(2)}
            </select>
          </label>
          <p>
            {m === "full" ? (
              "Nobody needs another first choice. All nine rules give the same result."
            ) : r === "proportional" ? (
              "Where One Nation is absent, split its vote in proportion to each remaining candidate’s support."
            ) : (
              <>
                Where One Nation is absent, split any remainder proportionally
                among all candidates, including{" "}
                {directed === "Coalition" ? "the Coalition" : "Labor"}.{" "}
                {x.recipient !== null && (
                  <strong>
                    {directed === "Coalition" ? "The Coalition" : "Labor"}{" "}
                    receives {pc(x.recipient, 3)} of displaced votes in total.
                  </strong>
                )}
              </>
            )}
          </p>
          <label>
            3. Independent recognition
            <select value={f} onChange={(e) => edit(1, e.target.value)}>
              {options(1)}
            </select>
          </label>
          <p>
            {f === "five"
              ? "Use prior votes for five more returning winners in existing ballot slots."
              : "Keep the original Pass 4b matches. The five additional slots stay anonymous."}
          </p>
          <details>
            <summary>Which five districts?</summary>
            <p>
              Lake Macquarie, Sydney, Wagga Wagga, Wakehurst and Wollondilly.
              Evidence to 18 December 2026 concerns intentions to stand.
              Nominations were unconfirmed. Both settings keep the same slots,
              with no assumed retirements or extra candidacies.
            </p>
          </details>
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
              {pc(pair[93] / N, 3)} of paired runs.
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
                  {a && <td>{pc(a.outcomes[i] / N, 3)}</td>}
                  <td>
                    <b>{pc(b.outcomes[i] / N, 3)}</b>
                  </td>
                  {a && (
                    <td>
                      {delta(((b.outcomes[i] - a.outcomes[i]) / N) * 100, 3)}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="fine">
            A majority requires 47 of 93 in the same run. Independents and
            Others cannot form a majority as a group. A hung parliament leaves
            who governs open. {a && "Δ pp is B minus A in percentage points."}{" "}
            Zero means no such outcome in these runs.
          </p>
          <p className="fine">
            These scenarios have no independent validation. Historical tests
            underestimated independent wins.{" "}
            <a href="/validation">See model tests</a>.
          </p>
          <a href="#settings">Change assumptions ↑</a>
        </div>
      </div>
      <section>
        <h2>Where do the votes go?</h2>
        <p>
          Statewide support assumes everyone can choose One Nation. Only voters
          in districts with a candidate can do so on the ballot. Coverage uses
          2023 formal votes as a turnout proxy.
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
              "Total to directed bloc",
            ].map((k, i) => (
              <tr key={k}>
                <th scope="row">{k}</th>
                {[...(y ? [y] : []), x].map((u, j) => (
                  <td key={j}>
                    {
                      [
                        u.contests.toFixed(2),
                        pc(u.capacity, 2),
                        pc(u.input, 2),
                        pc(u.primary[3], 2),
                        (100 * u.displaced).toFixed(2) + " pp",
                        u.recipient === null
                          ? "N/A"
                          : pc(u.recipient, 3) +
                            " · " +
                            (j === 0 && v.a ? v.a : v.b)
                              .split("-")[2]
                              .replace(/\d/g, ""),
                      ][i]
                    }
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <p className="fine">
          Displacement is the difference in statewide percentage points. The
          total directed bloc share includes its proportional portion of all
          displaced votes. N/A means no directed bloc or no displaced votes.
          These are alternative first choices. Transfers and exhaustion happen
          later in the count.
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
          <b>47 · Majority</b>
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
                  {y && <small>A {pc(y.primary[i], 2)}</small>}
                  {a ? "B " : ""}
                  {pc(x.primary[i], 2)}
                  {y && (
                    <small>
                      {delta((x.primary[i] - y.primary[i]) * 100)} pp
                    </small>
                  )}
                </td>
                <td>
                  {a && <small>A {a.seats[i].toFixed(2)}</small>}
                  {a ? "B " : ""}
                  <b>{b.seats[i].toFixed(2)}</b>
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
      <Districts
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
        <a href="/sources">Sources and licences</a>
      </p>
    </>
  );
}
