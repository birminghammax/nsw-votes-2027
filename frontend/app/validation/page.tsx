import { readFile } from "node:fs/promises";
import path from "node:path";
export const metadata = { title: "Historical validation | NSW Votes 2027" };
export default async function Page() {
  const text = await readFile(
    path.resolve(process.cwd(), "../docs/backtest-results.md"),
    "utf8",
  );
  const years = text.split(/^## /m).slice(1);
  return (
    <article className="max-w-3xl">
      <p className="eyebrow">Model evaluation</p>
      <h1>Historical validation</h1>
      <p>
        Each test requires a frozen pre-election snapshot and reviewed final
        returns. Missing files leave the election unscored. Synthetic tests are
        excluded.
      </p>
      <p>
        We compare the election-day model with uniform swing and an equally
        weighted polling average. Both benchmarks retain NSW preference flows.
        Four elections offer limited evidence even with complete records.
      </p>
      {years.map((block) => {
        const [header, ...methods] = block.trim().split(/^### /m);
        const [year, ...notes] = header.split(/\r?\n/);
        return (
          <section key={year}>
            <h2>{year}</h2>
            <p>{notes.join(" ").replaceAll("`", "")}</p>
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
