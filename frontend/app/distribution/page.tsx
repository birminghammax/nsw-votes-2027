import { getData } from "../data";
import { Empty } from "../forecast/shared";
import Explorer from "./explorer";
export const metadata = { title: "Seat forecast | NSW Votes 2027" };
export default async function Page() {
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
