import { notFound } from "next/navigation";
import { getData, historicalOnly } from "../../data";
import { slug, type Forecast, type Shares } from "../../types";
import { baseline, historical, incumbent, percent } from "../seat";
import Atlas from "../../map/atlas";
import { explorer } from "../../scenarios/source";
import { example, query, version } from "../../scenarios/contract";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug: key } = await params;
  const seat = (await getData()).districts.find((d) => slug(d.name) === key);
  if (!seat) notFound();
  return {
    title: seat.name + " electorate | NSW Votes 2027",
    description: historicalOnly()
      ? "Explore the 2023 NSW Assembly election results and boundaries for " + seat.name + "."
      : "Check candidate, polling, forecast and official result availability for the NSW Assembly district of " + seat.name + ".",
  };
}

function SharesList({
  title,
  shares,
}: {
  title: string;
  shares?: Shares | null;
}) {
  return (
    <div className="mb-4">
      <h3>{title}</h3>
      {shares && Object.keys(shares).length ? (
        <dl>
          {Object.entries(shares).map(([name, value]) => (
            <div
              key={name}
              className="flex justify-between gap-4 py-1 border-b border-rule"
            >
              <dt>{name}</dt>
              <dd>{percent(value)}</dd>
            </div>
          ))}
        </dl>
      ) : (
        "Unavailable"
      )}
    </div>
  );
}
function Model({
  title,
  model,
  name,
}: {
  title: string;
  model: Forecast | null;
  name: string;
}) {
  const estimate = model?.seats[name];
  return (
    <div className="panel">
      <h3 className="text-2xl">{title}</h3>
      {estimate && model ? (
        <>
          <p>
            Calculated {model.calculated_at} · {model.model_version}
          </p>
          <SharesList title="Win probabilities" shares={estimate.win} />
          <SharesList
            title="Two-candidate final pairs"
            shares={estimate.pairs}
          />
          <SharesList
            title="Estimated primary vote"
            shares={estimate.primary}
          />
          <p>
            Estimated exhaustion · {percent(estimate.exhaustion)}
            <br />
            Evidence quality · {estimate.evidence ?? "Unavailable"}
          </p>
        </>
      ) : (
        "No estimate published."
      )}
    </div>
  );
}
export default async function Profile({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug: key } = await params;
  const { districts, forecast, nowcast, polls, boundaryDigest } = await getData();
  const d = districts.find((d) => slug(d.name) === key);
  if (!d) notFound();
  const local = polls.filter((p) => p.district === d.name);
  const archive = historicalOnly();
  const study = explorer();
  const elected = baseline(d)?.candidates.find((c) => c.elected);
  const margin = historical(d).margin;
  return (
    <>
      <p className="eyebrow">
        <a href="/electorates">Electorates</a> / {d.region ?? "New South Wales"}
      </p>
      <h1>{d.name}</h1>
      {study?.mode === "public" && (
        <p>
          <a href={"/scenarios" + query({ version: study.version ?? version }, { ...example, seat: key }) + "#detail"}>
            Explore the 2027 forecast for {d.name} →
          </a>
        </p>
      )}
      {archive ? (
        <section>
          <h2>2023 election result</h2>
          <p>
            <strong>{elected?.name}</strong> won {d.name}
            {margin != null && ` with a margin of ${(100 * margin).toFixed(2)} percentage points`}.
          </p>
          <p>The margin measures how far the winner finished above 50% of the final two-candidate vote.</p>
          <a href="/map">Explore the statewide map</a>
          <Atlas focus={d.name} boundaryDigest={boundaryDigest} />
        </section>
      ) : (
      <>
      <div className="grid gap-6 md:grid-cols-2">
        <div>
          <p>
            Incumbent · <strong>{incumbent(d)?.name ?? "Unconfirmed"}</strong>
          </p>
          <h2>2027 candidates</h2>
          {d.candidates.length ? (
            d.candidates.map((c, i) => (
              <p key={i}>
                {c.name} · {c.party ?? "Affiliation unavailable"}
              </p>
            ))
          ) : (
            <p>No verified candidates recorded.</p>
          )}
          <a href="/map">Explore the statewide map</a>
        </div>
        <Atlas focus={d.name} boundaryDigest={boundaryDigest} />
      </div>
      <section>
        <h2>Observed local polls</h2>
        {local.length ? (
          local.map((p) => (
            <div className="panel mb-3" key={p.id}>
              <h3>
                {p.pollster} · {p.published_at.slice(0, 10)}
              </h3>
              <p>
                Fieldwork {p.field_start ?? "unknown"} to{" "}
                {p.field_end ?? "unknown"} · Sample {p.sample_size ?? "unknown"}
              </p>
              {Object.entries(p.estimates).map(([metric, shares]) => (
                <SharesList
                  key={metric}
                  title={metric.replaceAll("_", " ")}
                  shares={shares}
                />
              ))}
              {p.links.map((url) => (
                <a className="block" key={url} href={url}>
                  {url}
                </a>
              ))}
            </div>
          ))
        ) : (
          <p>No verified local surveys recorded.</p>
        )}
      </section>
      <section>
        <h2>Modelled estimates</h2>
        <div className="grid gap-6 md:grid-cols-2">
          <Model title="Nowcast" model={nowcast} name={d.name} />
          <Model title="Election-day forecast" model={forecast} name={d.name} />
        </div>
      </section>
      </>
      )}
      <section>
        <h2>{archive ? "Candidate totals" : "Official results and preference flows"}</h2>
        {!d.results.length && (
          <p>No verified final returns matched to these boundaries.</p>
        )}
        {d.results.map((r) => (
          <div className="mb-6" key={r.year}>
            <h3>{r.year} · Final result</h3>
            <p>
              Formal votes · {r.formal ?? "Unknown"}
              <br />
              Exhausted ballots · {r.exhausted ?? "Unknown"}
            </p>
            <div
              tabIndex={0}
              role="region"
              aria-label={r.year + " results"}
              className="overflow-auto"
            >
              <table>
                <caption className="sr-only">{d.name} candidate totals in {r.year}</caption>
                <thead>
                  <tr>
                    <th>Candidate</th>
                    <th>Party</th>
                    <th>Primary votes</th>
                    <th>Final two votes</th>
                  </tr>
                </thead>
                <tbody>
                  {r.candidates.map((c, i) => (
                    <tr key={i}>
                      <td>
                        {c.name}
                        {c.elected && " (elected)"}
                      </td>
                      <td>{c.party ?? "Unknown"}</td>
                      <td>{c.primary ?? "Unknown"}</td>
                      <td>{c.tcp ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {(!archive || r.transfers.length > 0) && <details className="py-4">
              <summary>Optional preferential transfers</summary>
              {r.transfers.length
                ? r.transfers.map((t, i) => (
                    <p key={i}>
                      Round {t.round} · {t.from} → {t.to ?? "Exhausted"} ·{" "}
                      {t.votes} votes
                    </p>
                  ))
                : "No round data recorded."}
            </details>}
            {r.url && (
              <a href={r.url} target="_blank" rel="noopener noreferrer">
                Official source<span className="sr-only"> (opens in a new tab)</span>
              </a>
            )}
          </div>
        ))}
      </section>
      {(!archive || d.census.length > 0) && <section>
        <h2>ABS Census demographics</h2>
        {d.census.length ? (
          d.census.map((c, i) => (
            <p key={i}>
              {c.year} · {c.variable} · {c.value ?? "Unknown"} {c.unit} (
              {c.method})
            </p>
          ))
        ) : (
          <p>No Census figures matched to these boundaries.</p>
        )}
      </section>}
    </>
  );
}
