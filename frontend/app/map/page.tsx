import { getData } from "../data";
import Explorer from "./explorer";
export const metadata = { title: "Electoral map | NSW Votes 2027" };
export default async function MapPage() {
  const { districts, forecast, boundaryDigest } = await getData();
  return (
    <>
      <p className="eyebrow">Legislative Assembly · 2027</p>
      <h1>NSW electoral map</h1>
      <Explorer districts={districts} forecast={forecast} boundaryDigest={boundaryDigest} />
    </>
  );
}
