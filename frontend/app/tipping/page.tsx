import { getData } from "../data";
import { slug } from "../types";
import { pct, Empty } from "../forecast/shared";
import { explorer } from "../scenarios/source";
export const metadata = { title: "Tipping point seat | NSW Votes 2027" };
export default async function Page() {
  if (explorer()?.mode === "public") return <>
    <h1>Tipping point seat</h1>
    <p>The experimental forecast doesn’t identify a single seat that delivers a majority. Compare two scenarios to see which districts change hands most often.</p>
    <a href="/scenarios#districts">Explore all 93 districts →</a>
  </>;
  const { forecast: f } = await getData();
  const ranked = Object.entries(f?.seats ?? {})
    .filter(([, s]) => s.tipping != null)
    .sort((a, b) => b[1].tipping! - a[1].tipping!);
  return (
    <>
      <p className="eyebrow">Election day</p>
      <h1>Tipping point seat</h1>
      <p>
        Which district most often delivers the 47th seat? In each simulation
        with a majority, we order the winning group’s seats from largest to
        smallest final margin. The 47th seat is the tipping point. Equal margins
        follow district name order.
      </p>
      <p>
        Each district’s frequency is its tipping count divided by all
        simulations, including hung parliaments. A close race may rarely decide
        the majority.
      </p>
      {!f ? (
        <Empty />
      ) : !ranked.length ? (
        "No tipping frequencies are available."
      ) : (
        <table>
          <caption className="sr-only">Probability of supplying the majority seat</caption>
          <thead>
            <tr>
              <th>District</th>
              <th>Frequency</th>
            </tr>
          </thead>
          <tbody>
            {ranked.map(([name, s]) => (
              <tr key={name}>
                <td>
                  <a href={"/electorates/" + slug(name)}>{name}</a>
                </td>
                <td>
                  {pct(s.tipping)}
                  <div
                    className="bg-accent h-2"
                    style={{ width: 100 * s.tipping! + "%" }}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
