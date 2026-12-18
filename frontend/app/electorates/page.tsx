import { getData } from "../data";
import { href } from "./seat";
export const metadata = { title: "Electorates | NSW Votes 2027" };
export default async function Directory() {
  const { districts } = await getData();
  const groups = Array.from(new Set(districts.map((d) => d.name[0])));
  return (
    <>
      <p className="eyebrow">NSW Legislative Assembly</p>
      <h1>Electorates</h1>
      <p>
        Explore the {districts.length} districts contesting the 2027 election.
        Each profile separates official results and local polling from model
        estimates.
      </p>
      <div className="flex flex-wrap gap-1">
        {groups.map((letter) => (
          <a
            key={letter}
            className="bg-wash w-10 py-2 text-center font-bold"
            href={"#" + letter}
          >
            {letter}
          </a>
        ))}
      </div>
      <div className="mt-8 columns-1 sm:columns-2 lg:columns-4 gap-8">
        {groups.map((letter) => (
          <div
            key={letter}
            className="break-inside-avoid border-t border-rule py-4"
          >
            <h2 id={letter} className="scroll-mt-20 text-accent">
              {letter}
            </h2>
            {districts
              .filter((d) => d.name[0] === letter)
              .map((d) => (
                <a className="block py-1" key={d.name} href={href(d.name)}>
                  {d.name}
                </a>
              ))}
          </div>
        ))}
      </div>
    </>
  );
}
