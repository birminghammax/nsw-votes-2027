import { getData } from "../data";
import Ranking from "./ranking";
export const metadata = { title: "Electoral pendulum | NSW Votes 2027" };
export default async function Pendulum() {
  const { districts, forecast, nowcast } = await getData();
  return (
    <>
      <p className="eyebrow">NSW Legislative Assembly</p>
      <h1>Electoral pendulum</h1>
      <p>
        Compare the closest contests first. A margin measures how far the winner
        finished above 50% of the continuing two-candidate vote. Flip risk
        measures the chance of a change of hands.
      </p>
      <Ranking districts={districts} forecast={forecast} nowcast={nowcast} />
    </>
  );
}
