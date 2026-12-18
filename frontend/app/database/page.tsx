import { getData } from "../data";
import Database from "./Database";
import { publication } from "../scenarios/source";
import { PollRecords } from "../scenarios/evidence";
export const metadata = { title: "Polling database | NSW Votes 2027" };
export default async function Page() {
  const release = publication();
  if (release) return (
    <article data-forecast={release.hash}>
      <p className="eyebrow">NSW Legislative Assembly · 2027</p>
      <h1>Polling database</h1>
      <p>
        This public register lists the sources of the current forecast.
        Individual voting responses and internal review records stay private.
      </p>
      <PollRecords release={release} />
      <a href="/polls">View the polling average</a>
    </article>
  );
  const { polls, demo } = await getData();
  return (
    <>
      <p className="eyebrow">Observed polling · NSW Assembly</p>
      <h1>Polling database</h1>
      <p>
        Verified polls published since 2023. Open a record for its questions,
        source links and revisions. Weights refer to the current election-day
        forecast. A dash means unavailable.
      </p>
      <Database polls={polls} demo={demo} />
      <a href="/polls">View statewide trends</a>
    </>
  );
}
