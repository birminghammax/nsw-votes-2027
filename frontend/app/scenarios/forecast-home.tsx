import { blocs } from "./contract";
import { colours, delta, pc } from "./format";
import { publicForecast, publication } from "./source";
import { EvidenceDates, PollingAverage, Stamp } from "./evidence";
import type { Release } from "./publication";
import type { ForecastSummary } from "./choices";
import "./forecast-home.css";

const labels = ["Labor majority", "Hung parliament", "Coalition majority"];
const palette = [colours[0], colours[6], colours[1]];

function Example({ result, first, prior }: {
  result: ForecastSummary["examples"][number];
  first: boolean;
  prior?: ForecastSummary["examples"][number];
}) {
  const other = 1 - result.outcomes.reduce((sum, share) => sum + share, 0);
  return (
    <article data-scenario={result.id}>
      <h2>
        <span>{first ? "A" : "B"}</span>
        {first ? "Proportional split" : "Coalition gets half first"}
      </h2>
      <p>
        {first
          ? "Split those votes in proportion to local support for the remaining candidates."
          : "Give half those votes to the Coalition, then split the rest proportionally."}{" "}
        The Coalition receives <strong>{result.share}</strong> in total.
      </p>
      <div className="outcome-strip" aria-hidden="true">
        {result.outcomes.map((v, i) => (
          <span key={labels[i]} style={{width: 100 * v + "%", background: palette[i]}} />
        ))}
      </div>
      <dl>
        {result.outcomes.map((v, i) => (
          <div key={labels[i]}>
            <dt>{labels[i]}</dt>
            <dd style={{color: palette[i]}}>
              {pc(v)}
              {prior && <small>{delta((v - prior.outcomes[i]) * 100)} pp</small>}
            </dd>
          </div>
        ))}
      </dl>
      {other > 1e-9 && (
        <p className="text-sm">Greens or One Nation majority in {pc(other)} of runs.</p>
      )}
      <table>
        <caption className="sr-only">Seat estimates for scenario {first ? "A" : "B"}</caption>
        <thead>
          <tr><th>Group</th><th>Mean seats</th>{prior && <th>Change</th>}<th>Middle 80%</th></tr>
        </thead>
        <tbody>
          {result.seats.map(({mean, low, high}, i) => (
            <tr key={blocs[i]}>
              <th scope="row"><i style={{ background: colours[i] }} />{blocs[i]}</th>
              <td>{mean}</td>
              {prior && (
                <td>{delta((Math.round(+mean * 10) - Math.round(+prior.seats[i].mean * 10)) / 10)}</td>
              )}
              <td>{low === high ? low : low + "–" + high}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </article>
  );
}

export function ForecastComparison({ summary, previous }: {
  summary: ForecastSummary;
  previous?: Release["previous"];
}) {
  return (
    <>
      <div id="forecast-comparison">
        {summary.examples.map((result, i) => (
          <Example
            key={result.id}
            result={result}
            first={i === 0}
            prior={previous?.summary.examples.find((item) => item.id === result.id)}
          />
        ))}
      </div>
      <p className="forecast-key">
        Percentages show how often each outcome occurred in 50,000 simulations per scenario.
        A majority takes 47 of 93 seats. In a hung parliament, who governs remains open.
        Seat ranges show the middle 80% of simulations for each group.
        {previous && (
          <> Changes compare the same settings with the{" "}
            <a href="/history">previous forecast</a> from <Stamp iso={previous.updated} />.
            We show changes in percentage points (pp) and differences between the displayed seat means.</>
        )}
      </p>
    </>
  );
}

export default function ForecastHome() {
  const release = publication();
  const summary = publicForecast();
  const { examples, link } = summary;
  return (
    <div className="forecast-home" data-forecast={release?.hash} data-checked={release?.checked || ""}>
      <p className="eyebrow">NSW Legislative Assembly · {release
        ? <>Polling cutoff <Stamp iso={release.cutoff} /></>
        : "Evidence to 18 December 2026"}</p>
      <h1>2027 NSW election forecast</h1>
      {release && <EvidenceDates release={release} />}
      <div className="forecast-intro">
        <p>
          How might One Nation supporters vote when their party has no local
          candidate? See how two answers change the chances of a majority.
        </p>
        <a href={link}>Compare these forecasts →</a>
      </div>
      <ForecastComparison summary={summary} previous={release?.previous} />
      {release && <PollingAverage release={release} />}
      <section className="forecast-more">
        <div>
          <h2>How much do assumptions matter?</h2>
          <p>
            Both examples use historical recruitment patterns, with One Nation
            standing in about {examples[0].contests} districts on average.
            Both use earlier results for seven sitting independent MPs.
            Try different candidate lists and first choices across 72 scenarios.
          </p>
          <a className="font-bold" href="/scenarios">Open the Scenario Explorer · Beta →</a>
        </div>
        <div>
          <h2>What we don’t know yet</h2>
          <p>
            Candidate assumptions reflect what we knew on 18 December 2026.
            We don’t know how voters would replace a missing first choice.
            We can’t say which scenario is more likely. These projections
            have no independent validation.
          </p>
          <a href="/methodology">How we model the ballot</a> · <a href="/sources">Sources and credits</a>
        </div>
      </section>
      <section>
        <h2>Explore the 2023 results</h2>
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          <a href="/electorates">Find an electorate</a>
          <a href="/map">View the map</a>
          <a href="/pendulum">Compare margins</a>
          <a href="/validation">Historical validation</a>
        </div>
      </section>
    </div>
  );
}
