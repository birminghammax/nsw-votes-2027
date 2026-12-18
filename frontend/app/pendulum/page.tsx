import { getData } from "../data";
import Ranking from "./ranking";
import { explorer } from "../scenarios/source";
export const metadata = { title: "Electoral pendulum | NSW Votes 2027" };
export default async function Pendulum() {
  const { districts, forecast, nowcast } = await getData();
  const study = explorer();
  return (
    <>
      <p className="eyebrow">NSW Legislative Assembly</p>
      <h1>Electoral pendulum</h1>
      <p>
        Compare the closest contests first. A margin measures how far the winner
        finished above 50% of the continuing two-candidate vote.{" "}
        {study ? <a href="/scenarios#districts">See the 2027 district forecasts.</a>
          : "Flip risk measures the chance of a change of hands."}
      </p>
      <Ranking districts={districts} forecast={forecast} nowcast={nowcast} resultsOnly={!!study} />
    </>
  );
}
