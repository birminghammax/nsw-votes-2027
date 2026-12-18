import { getData } from "../data";
import Explorer from "./explorer";
import { explorer } from "../scenarios/source";
export const metadata = { title: "Electoral map | NSW Votes 2027" };
export default async function MapPage() {
  const { districts, forecast, boundaryDigest } = await getData();
  return (
    <>
      <p className="eyebrow">Legislative Assembly · {explorer() ? "2023 results" : "2027"}</p>
      <h1>NSW electoral map</h1>
      {explorer() && <p>Visit the <a href="/scenarios#districts">2027 forecast map</a> to explore different assumptions.</p>}
      <Explorer districts={districts} forecast={forecast} boundaryDigest={boundaryDigest} resultsOnly={!!explorer()} />
    </>
  );
}
