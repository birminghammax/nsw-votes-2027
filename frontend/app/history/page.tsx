import { getData } from "../data";
import Timeline from "./Timeline";
export const metadata = { title: "Forecast history | NSW Votes 2027" };
export default async function Page() {
  const { history } = await getData();
  return (
    <>
      <p className="eyebrow">Publication archive</p>
      <h1>Forecast history</h1>
      <p>
        Replay a published snapshot with the evidence and model available at its
        cut-off. All times are in Sydney time.
      </p>
      {history.length ? (
        <Timeline history={history.slice().reverse()} />
      ) : (
        <p className="panel bg-wash">No snapshots have been published.</p>
      )}
      <a href="/methodology">How the model works</a>
    </>
  );
}
