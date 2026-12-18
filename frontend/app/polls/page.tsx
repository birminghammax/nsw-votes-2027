import { getData } from "../data";
import Tracker from "./Tracker";
export const metadata = { title: "Latest polls | NSW Votes 2027" };
export default async function Page() {
  const { polls, history, events, average } = await getData();
  const averages = history
    .filter((f) => f.kind === "POLLING_AVERAGE" && f.demo === average?.demo)
    .map(({ statewide, published_at }) => ({ statewide, published_at }));
  return (
    <>
      <p className="eyebrow">NSW Assembly · 2023–2027</p>
      <h1>Statewide polling tracker</h1>
      <p>
        Explore verified statewide polls by publication date. Select a dot or a
        poll in the list to inspect the original observation.
      </p>
      <Tracker
        polls={polls.filter((p) => !p.district)}
        averages={averages}
        events={events}
        today={new Date().toLocaleDateString("en-CA", {
          timeZone: "Australia/Sydney",
        })}
      />
      <div className="flex gap-5 flex-wrap">
        <a href="/database">Search and download polls</a>
        <a href="/scorecard">Pollster scorecard</a>
      </div>
    </>
  );
}
