import { getData } from "../data";
import { percent, unique } from "../polls/shared";
import { publication } from "../scenarios/source";
import { Stamp } from "../scenarios/evidence";
export const metadata = { title: "Pollster scorecard | NSW Votes 2027" };
export default async function Page() {
  const release = publication();
  if (release) {
    const counts = new Map<string, number>();
    for (const { pollster } of release.sources)
      counts.set(pollster, (counts.get(pollster) ?? 0) + 1);
    return (
      <article data-forecast={release.hash} className="max-w-3xl">
        <p className="eyebrow">NSW Legislative Assembly · 2027</p>
        <h1>Pollster scorecard</h1>
        <p>
          The forecast to <Stamp iso={release.cutoff} /> draws on the
          following surveys. A higher poll count alone tells us little about
          accuracy. We have no comparable accuracy scores for this election yet.
        </p>
        <table>
          <thead><tr><th>Pollster</th><th>Surveys in forecast</th></tr></thead>
          <tbody>
            {[...counts].sort(([a], [b]) => a.localeCompare(b)).map(([name, count]) => (
              <tr key={name}><th scope="row">{name}</th><td>{count}</td></tr>
            ))}
          </tbody>
        </table>
        <p className="mt-5"><a href="/polls">See the polling average and source dates</a></p>
      </article>
    );
  }
  const { polls, forecast } = await getData();
  const firms = unique(polls.map((p) => p.pollster));
  return (
    <>
      <p className="eyebrow">Observed polling · since 2023</p>
      <h1>Pollster scorecard</h1>
      <p>
        Firms appear alphabetically. The number of published polls alone tells
        us little about accuracy. A dash marks an unavailable measure.
      </p>
      {!firms.length ? (
        <p className="panel bg-wash">
          No verified polling records are available for comparison.
        </p>
      ) : (
        <div
          tabIndex={0}
          role="region"
          aria-label="Scorecard"
          className="overflow-auto"
        >
          <table className="min-w-[740px]">
            <caption className="sr-only">Pollster performance and sample sizes</caption>
            <thead>
              <tr>
                {[
                  "Pollster",
                  "Polls",
                  "Sample range",
                  "Disclosures",
                  "MAE (pts)",
                  "House effect (pts)",
                  "Weight",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {firms.map((name) => {
                const group = polls.filter((p) => p.pollster === name);
                const sizes = group.flatMap((p) =>
                  p.sample_size == null ? [] : [p.sample_size],
                );
                const disclosures = group.filter(
                  (p) =>
                    p.field_start &&
                    p.field_end &&
                    p.sample_size &&
                    p.mode &&
                    p.weighting &&
                    p.sponsor,
                ).length;
                const weights = group.flatMap((p) =>
                  p.weight == null ? [] : [p.weight],
                );
                const score = forecast?.statewide.scorecard?.[name];
                return (
                  <tr key={name}>
                    <th scope="row">{name}</th>
                    <td>{group.length}</td>
                    <td>
                      {sizes.length
                        ? Math.min(...sizes) + "–" + Math.max(...sizes)
                        : "—"}
                    </td>
                    <td>
                      {disclosures} of {group.length}
                    </td>
                    <td>
                      {score?.mae == null ? "—" : (score.mae * 100).toFixed(2)}
                    </td>
                    <td>
                      {score?.houseEffect == null
                        ? "—"
                        : (score.houseEffect * 100).toFixed(2)}
                    </td>
                    <td>
                      {weights.length
                        ? percent(weights.reduce((a, b) => a + b, 0))
                        : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <section>
        <h2>Reading the measures</h2>
        <p>
          Disclosures count polls with fieldwork dates, sample size, method,
          weighting and sponsor recorded. Sample ranges exclude missing values.
          Weight sums the published contributions of these revisions to the
          latest election-day forecast.
        </p>
        <p>
          Mean absolute error (MAE) measures the typical size of an error. A
          house effect is a systematic difference between a firm and the polling
          consensus. Both require comparable evidence and are shown in
          percentage points when published.
        </p>
        <a href="/database">Inspect the underlying polls</a>
      </section>
    </>
  );
}
