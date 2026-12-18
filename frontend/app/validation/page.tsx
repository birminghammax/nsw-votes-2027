import text from "./generated.json";
import { getHistoricalCoverage } from "../data";
export const metadata = { title: "Historical validation | NSW Votes 2027" };
export default async function Page() {
  const years = text.split(/^## /m).slice(1);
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
        We compare the election-day model with uniform swing and an equally
        weighted polling average. Both benchmarks retain NSW preference flows.
        Four elections offer limited evidence even with complete records.
      </p>
      {years.map((block) => {
        const [header, ...methods] = block.trim().split(/^### /m);
        const [year, ...notes] = header.split(/\r?\n/);
        const count = coverage.find((row) => row.year === year)?.districts ?? 0;
        return (
          <section key={year}>
            <h2>{year}</h2>
            <p>Verified final results for {count} of 93 districts.</p>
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
        MAE and RMSE measure candidate primary errors in percentage points. RMSE
        gives large errors more weight. Seat errors subtract actual totals from
        expected totals. Accuracy measures correct winner calls. Lower Brier
        scores indicate smaller probability errors.
      </p>
      <p>
        Calibration groups list decile, count, mean probability and observed win
        rate. Coverage measures how often bloc totals fall within each central
        interval.
      </p>
      <a href="/methodology">Read the methodology</a>
    </article>
  );
}
