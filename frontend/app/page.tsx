import { getData, historicalOnly } from "./data";
import { colours, pct } from "./forecast/shared";
import { Countdown } from "./forecast/countdown";
import { explorer, studyMetadata } from "./scenarios/source";
import ForecastHome from "./scenarios/forecast-home";

export function generateMetadata() {
  return studyMetadata("/");
}

function stamp(iso?: string | null) {
  return iso ? (
    <time dateTime={iso}>
      {new Date(iso).toLocaleString("en-AU", {
        timeZone: "Australia/Sydney",
        dateStyle: "medium",
        timeStyle: iso.length > 10 ? "short" : undefined,
      })}
    </time>
  ) : (
    "Unavailable"
  );
}
function Chamber() {
  return (
    <svg
      viewBox="0 0 440 225"
      className="w-full max-w-md mx-auto"
      role="img"
      aria-label="93 Legislative Assembly seats. A majority requires 47."
    >
      {[13, 16, 19, 21, 24].flatMap((count, i) =>
        Array.from({ length: count }, (_, j) => {
          const angle = (Math.PI * j) / (count - 1),
            radius = 108 + i * 25;
          return (
            <circle
              key={i + "-" + j}
              cx={(220 - radius * Math.cos(angle)).toFixed(3)}
              cy={(213 - radius * Math.sin(angle)).toFixed(3)}
              r="9"
              fill="var(--color-accent)"
            />
          );
        }),
      )}
      <g textAnchor="middle" fill="currentColor">
        <text
          x="220"
          y="182"
          fontFamily="Georgia"
          fontWeight="bold"
          fontSize="66"
        >
          47
        </text>
        <text x="220" y="207" fontWeight="bold" letterSpacing="2" fontSize="13">
          FOR A MAJORITY
        </text>
      </g>
    </svg>
  );
}
export default async function Home() {
  const study = explorer();
  if (study?.mode === "public") return <ForecastHome />;
  if (study) return <>
    <div className="grid items-center md:grid-cols-[1.25fr_1fr] gap-6">
      <div>
        <p className="eyebrow">NSW Legislative Assembly · Evidence to 18 December 2026</p>
        <h1>Scenario Explorer · Beta</h1>
        <p className="text-xl">If One Nation stands in fewer districts, where might those votes go? Compare two sets of assumptions and see which seats change hands.</p>
        <p>Each setting uses 50,000 simulations of the 2027 election before nominations are known. We have not estimated how likely the assumptions are. If no party or coalition reaches 47 seats, it is a hung parliament and who governs remains open.</p>
        <a className="inline-block bg-accent text-white font-bold no-underline px-5 py-3" href="/scenarios">Explore scenarios →</a>
      </div>
      <Chamber />
    </div>
    <section><h2>Explore the 2023 results</h2>
      <p className="flex gap-5 flex-wrap"><a href="/electorates">Find an electorate</a><a href="/map">View the map</a><a href="/pendulum">Compare margins</a></p>
    </section>
    <section>
      <h2>What the scenarios leave open</h2>
      <p>We do not know how voters would respond to a missing candidate.
        These scenarios have no independent validation. Read the{" "}
        <a href="/methodology">assumptions and limitations</a> or{" "}
        <a href="/validation">review the separate historical benchmark</a>.
      </p>
    </section>
  </>;
  if (historicalOnly())
    return (
      <>
        <div className="grid items-center md:grid-cols-[1.25fr_1fr] gap-6">
          <div>
            <p className="eyebrow">NSW Legislative Assembly</p>
            <h1>Explore the 2023 election</h1>
            <p className="text-xl max-w-lg">
              Find your electorate and see how voters chose their representative.
              A party or coalition needs 47 of the 93 seats to govern with a majority.
            </p>
            <a className="font-bold" href="/electorates">Find an electorate →</a>
          </div>
          <Chamber />
        </div>
        <section>
          <h2>Explore the results</h2>
          <ul className="grid gap-4 md:grid-cols-3">
            <li><a href="/map">View district boundaries</a></li>
            <li><a href="/pendulum">Compare winning margins</a></li>
            <li><a href="/validation">Review historical model tests</a></li>
          </ul>
        </section>
      </>
    );
  const { checked, fieldwork, forecast: f, history, nowcast } = await getData();
  const prev = history.find(
    (h) =>
      h.kind === "ELECTION_DAY" &&
      f &&
      h.demo === f.demo &&
      Date.parse(h.published_at) < Date.parse(f.published_at),
  );
  const stats = Object.entries(f?.distribution ?? {}).filter(
    ([, v]) => v?.quantiles?.length === 5,
  );
  const cells = stats.flatMap(([name, v]) =>
    Array.from({ length: Math.floor(v.mean) }, () => name),
  );
  // Preserve the chamber total using largest remainders.
  const complete =
    Math.abs(stats.reduce((sum, [, v]) => sum + v.mean, 0) - 93) < 0.001;
  if (complete)
    for (const [name] of [...stats]
      .sort((a, b) => (b[1].mean % 1) - (a[1].mean % 1))
      .slice(0, 93 - cells.length))
      cells.push(name);
  const totals = stats.map(
    ([name]) => [name, cells.filter((n) => n === name).length] as const,
  );
  return (
    <>
      <div className="grid items-center md:grid-cols-[1.25fr_1fr] gap-6">
        <div>
          <p className="eyebrow">NSW Legislative Assembly</p>
          <h1>The election forecast</h1>
          <p className="text-lg">
            Saturday 13 March 2027 · <Countdown initial={Date.now()} />
          </p>
          <p className="text-xl max-w-lg">
            {f
              ? "Explore the chances of a majority on election day and how they have changed."
              : "No forecast has been published. We’re waiting for verified polling and reviewed seat data."}
          </p>
          <a className="font-bold" href="/road">
            Explore the Road to 47 →
          </a>
        </div>
        <Chamber />
      </div>
      <section>
        <h2>Who could win a majority?</h2>
        <p>
          Winning 47 of the 93 seats secures an outright majority. If no party
          or coalition reaches 47, support from the crossbench could decide who
          governs.
        </p>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {["Labor", "Coalition", "Other", "Hung"].map((k) => {
            const p = f?.probabilities?.[k],
              before = prev?.probabilities?.[k];
            return (
              <div className="py-2" key={k}>
                <div className={"h-1 mb-2 " + (colours[k] ?? "bg-others")} />
                <strong>
                  {k === "Hung" ? "Hung parliament" : k + " majority"}
                </strong>
                <div
                  className={p == null ? "text-muted" : "text-3xl font-bold"}
                >
                  {pct(p)}
                </div>
                {p != null && before != null && (
                  <span>
                    {p > before ? "+" : ""}
                    {((p - before) * 100).toFixed(1)} percentage points since
                    last forecast
                  </span>
                )}
              </div>
            );
          })}
        </div>
        <div className="flex justify-between mt-5 text-sm">
          <span>1</span>
          <b>47 · Majority</b>
          <span>93</span>
        </div>
        <div aria-hidden="true" className="flex gap-px h-9 my-2 relative">
          {(complete
            ? totals.flatMap(([k, n]) => Array<string>(n).fill(k))
            : Array<string>(93).fill("")
          ).map((k, i) => (
            <span
              key={i}
              className={
                "flex-1 " + (k ? (colours[k] ?? "bg-others") : "bg-rule")
              }
            />
          ))}
          <span className="absolute left-1/2 -inset-y-1 border-l-2 border-ink" />
        </div>
        {complete ? (
          <p>
            Expected seats, rounded to total 93 ·{" "}
            {totals.map(([name, n]) => name + " " + n).join(" · ")}
          </p>
        ) : (
          <p>All 93 seats shown without a projected allocation.</p>
        )}
        {stats.length > 0 && (
          <div className="overflow-auto">
            <table>
              <caption>Election-day prediction intervals in seats</caption>
              <thead>
                <tr>
                  <th>Group</th>
                  <th>Median</th>
                  <th>80%</th>
                  <th>95%</th>
                </tr>
              </thead>
              <tbody>
                {stats.map(([name, { quantiles: q }]) => (
                  <tr key={name}>
                    <th>{name}</th>
                    <td>{q[2]}</td>
                    <td>
                      {q[1]}–{q[3]}
                    </td>
                    <td>
                      {q[0]}–{q[4]}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <a href="/distribution">See the seat distributions →</a>
      </section>
      {nowcast?.probabilities && (
        <section>
          <h2>Nowcast</h2>
          <p>
            If the election were held today, the model gives these chances of a
            majority or hung parliament.
          </p>
          {Object.entries(nowcast.probabilities).map(([k, v]) => (
            <div key={k}>
              {k} · {pct(v)}
            </div>
          ))}
        </section>
      )}
      <dl className="grid gap-4 md:grid-cols-3 bg-wash p-5">
        {[
          ["Last sources checked", checked],
          ["Latest fieldwork", fieldwork],
          ["Last forecast calculated", f?.calculated_at],
        ].map(([k, v]) => (
          <div key={k}>
            <dt className="font-bold">{k}</dt>
            <dd>{stamp(v)}</dd>
          </div>
        ))}
      </dl>
      <p className="text-muted text-sm mt-2">
        Times shown in Sydney local time.
      </p>
      <section className="grid gap-6 sm:grid-cols-3">
        {[
          [
            "simulator",
            "Election simulator",
            "Test how votes and preferences could shift a contest.",
          ],
          [
            "preferences",
            "The Preference Factor",
            "Follow a ballot through an optional preferential count.",
          ],
          [
            "tipping",
            "Tipping point seat",
            "Find the seat that puts a majority within reach.",
          ],
        ].map(([url, title, copy]) => (
          <div key={url}>
            <h2 className="text-2xl">
              <a href={"/" + url}>{title}</a>
            </h2>
            {copy}
          </div>
        ))}
      </section>
    </>
  );
}
