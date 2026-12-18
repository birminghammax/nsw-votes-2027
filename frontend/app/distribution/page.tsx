import { getData } from "../data";
import { Empty } from "../forecast/shared";
import Explorer from "./explorer";
import { explorer, publication } from "../scenarios/source";
import { ForecastComparison } from "../scenarios/forecast-home";
import { EvidenceDates } from "../scenarios/evidence";
export const metadata = { title: "Seat forecast | NSW Votes 2027" };
export default async function Page() {
  const release = publication();
  if (release) return (
    <article data-forecast={release.hash}>
      <h1>Forecast seat distribution</h1>
      <EvidenceDates release={release} />
      <p>
        Both examples use historical recruitment and the past votes of seven
        independent MPs. They differ in how One Nation supporters vote when
        their party has no candidate.
      </p>
      <ForecastComparison summary={release.summary} previous={release.previous} />
      <a href={release.summary.link + "#results"}>Compare seat estimates in the Scenario Explorer →</a>
    </article>
  );
  if (explorer()?.mode === "public") return <>
    <h1>Forecast seat distribution</h1>
    <p>The experimental 2027 forecast shows average seats and central 80% and 95% ranges under each set of assumptions.</p>
    <a href="/scenarios#results">Compare seat estimates in the Scenario Explorer →</a>
  </>;
  const { forecast: f } = await getData();
  return (
    <>
      <p className="eyebrow">Election day</p>
      <h1>Forecast seat distribution</h1>
      <p>Set a target to see how often each group reaches it.</p>
      {f?.draws && f.distribution && Object.keys(f.distribution).length ? (
        <Explorer distribution={f.distribution} draws={f.draws} />
      ) : f ? (
        "No seat distribution is available."
      ) : (
        <Empty />
      )}
      <p className="mt-5">
        <a href="/tipping">Which seats decide a majority?</a>
      </p>
    </>
  );
}
