import { getData } from "../data";
import { href, leading, percent } from "../electorates/seat";
export const metadata = { title: "Seats to watch | NSW Votes 2027" };
export default async function Watch() {
  const { forecast, history, districts, polls } = await getData();
  const prior = (days: number) =>
    forecast &&
    history.find(
      (f) =>
        f.kind === "ELECTION_DAY" &&
        f.demo === forecast.demo &&
        Date.parse(f.published_at) <=
          Date.parse(forecast.published_at) - days * 86400000,
    );
  const week = prior(7),
    month = prior(30);
  const seats = districts
    .flatMap(({ name }) => {
      const seat = forecast?.seats[name];
      const top = leading(seat?.win);
      if (!seat || !top || top.gap == null || seat.tipping == null) return [];
      const change = (f: typeof week) => {
        const previous =
          top.party === "Tie" ? null : f?.seats[name]?.win[top.party];
        return previous == null
          ? "Unavailable"
          : (top.value > previous ? "+" : "") +
              percent(top.value - previous, " pp");
      };
      return [
        {
          name,
          seat,
          top,
          gap: top.gap,
          seven: change(week),
          thirty: change(month),
          local: polls.filter((p) => p.district === name).length,
          score: seat.tipping * (1 - top.gap),
        },
      ];
    })
    .sort(
      (a, b) =>
        b.score - a.score || a.gap - b.gap || a.name.localeCompare(b.name),
    );
  return (
    <>
      <p className="eyebrow">Election-day forecast</p>
      <h1>Seats to watch</h1>
      <p>
        We rank seats by the chance of providing the 47th seat multiplied by one
        minus the gap between the two highest win probabilities. A small gap
        favours close races. Ties go to the closer contest.
      </p>
      {!seats.length ? (
        <div className="panel bg-wash">
          <h2>No ranking available</h2>
          <p>
            Ranking requires both district win probabilities and tipping
            frequencies.
          </p>
          <a href="/electorates">Browse all electorates</a>
        </div>
      ) : (
        <>
          <p>
            Changes track the current leader in percentage points against the
            latest publication at least seven or 30 days earlier. Local polls
            include all verified surveys in the database for each district.
          </p>
          <p>
            Seven-day comparison ·{" "}
            {week?.published_at.slice(0, 10) ?? "Unavailable"}
            <br />
            30-day comparison ·{" "}
            {month?.published_at.slice(0, 10) ?? "Unavailable"}
          </p>
          <ol>
            {seats.map(({ name, seat, top, gap, seven, thirty, local }, i) => (
              <li className="border-t border-rule py-5" key={name}>
                <h2>
                  {i + 1}. <a href={href(name)}>{name}</a>
                </h2>
                <dl className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 mb-4">
                  {[
                    ["Leading chance", top.party + " · " + percent(top.value)],
                    ["Gap", percent(gap, " pp")],
                    ["7 days", seven],
                    ["30 days", thirty],
                    ["Local polls", local],
                    ["Tipping chance", percent(seat.tipping)],
                  ].map(([title, value]) => (
                    <div key={title}>
                      <dt className="text-muted">{title}</dt>
                      <dd className="font-bold">{value}</dd>
                    </div>
                  ))}
                </dl>
                Evidence quality · {seat.evidence ?? "Unavailable"}
              </li>
            ))}
          </ol>
        </>
      )}
    </>
  );
}
