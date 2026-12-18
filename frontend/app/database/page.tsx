import { getData } from "../data";
import Database from "./Database";
export const metadata = { title: "Polling database | NSW Votes 2027" };
export default async function Page() {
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
