import text from "./generated.json";
import { getHistoricalCoverage } from "../data";
import { explorer } from "../scenarios/source";
import Evaluation from "../scenarios/evaluation";
export const metadata = { title: "Historical validation | NSW Votes 2027" };
export default async function Page() {
  if (explorer()) return <Evaluation/>;
  const years = text.split(/^## /m).slice(1);
  const fixed = text.includes("Fixed-pair benchmark");
  const coverage = await getHistoricalCoverage();
  return (
    <article className="max-w-3xl">
      <p className="eyebrow">Model evaluation</p>
      <h1>Historical validation</h1>
      <p>
        District counts show verified final results in the database. To score a
        forecast we also need a snapshot of the evidence available before that
        election. Synthetic tests are excluded.
      </p>
      <p>
        {fixed
          ? "The district benchmark keeps pre-election final pairs fixed and compares district variation with uniform swing and equal poll weights. It cannot predict new challengers. Scores use local NSWEC returns for all 93 districts in each year."
          : "We compare the election-day model with uniform swing and an equally weighted polling average."}{" "}
        Four elections offer limited evidence even with complete records.
      </p>
      {years.map((block) => {
        const [header, ...methods] = block.trim().split(/^### /m);
        const [year, ...notes] = header.split(/\r?\n/);
        const count = coverage.find((row) => row.year === year)?.districts ?? 0;
        return (
          <section key={year}>
            <h2>{year}</h2>
            <p>Verified final results in this database for {count} of 93 districts.</p>
            <p>
              {methods.length
                ? notes.join(" ").replaceAll("`", "")
                : notes.some((line) => line.includes(year + ".json"))
                  ? "Unscored. The pre-election snapshot is missing."
                  : "Unscored. No completed backtest is available."}
            </p>
            {methods.map((method) => {
              const [name, raw] = method.split("```json");
              const scores = JSON.parse(raw.split("```")[0]);
              return (
                <details key={name} className="my-3">
                  <summary>{name.trim().replaceAll("_", " ")}</summary>
                  <dl>
                    {Object.entries(scores).map(([k, v]) => (
                      <div key={k} className="border-b border-rule py-2">
                        <dt className="font-bold">{k}</dt>
                        <dd>{JSON.stringify(v)}</dd>
                      </div>
                    ))}
                  </dl>
                </details>
              );
            })}
          </section>
        );
      })}
      <h2>How to read the scores</h2>
      <p>
        MAE and RMSE measure {fixed ? "statewide group" : "candidate"} primary errors in percentage points. RMSE
        gives large errors more weight. Seat errors subtract actual totals from
        expected totals. Accuracy measures correct winner calls. Lower Brier
        scores indicate smaller probability errors.
      </p>
      <p>
        Calibration groups list decile, count, mean probability and observed win
        rate. Coverage measures how often bloc totals fall within each central
        interval. {fixed && "Actual totals and errors are ordered Labor, Coalition, all others. Coverage counts blocs out of three for the 80% and 95% intervals."}
      </p>
      <a href="/methodology">Read the methodology</a>
    </article>
  );
}
