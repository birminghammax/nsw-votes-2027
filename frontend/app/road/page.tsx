import { getData } from "../data";
import Paths from "./paths";
export const metadata = { title: "The Road to 47 | NSW Votes 2027" };
export default async function Page() {
  const { districts, forecast } = await getData();
  const seats = districts.map((d) => ({
    name: d.name,
    holder:
      d.results
        .find((r) => r.year === "2023")
        ?.candidates.find((c) => c.elected)?.party ?? null,
  }));
  return (
    <>
      <p className="eyebrow">Hypothetical paths · Election day</p>
      <h1>The Road to 47</h1>
      <p>
        Choose a group and mark districts as won or lost. We keep only
        simulations matching every choice and count how often the group wins at
        least 47 seats. These conditions reflect your assumptions.
      </p>
      <Paths seats={seats} id={forecast?.id} draws={forecast?.draws} />
    </>
  );
}
