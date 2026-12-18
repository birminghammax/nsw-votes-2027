import { getData } from "../data";
export const metadata = { title: "Weekly analysis | NSW Votes 2027" };
export default async function Weekly() {
  const { reports } = await getData();
  return (
    <>
      <p className="eyebrow">Weekly analysis</p>
      <h1>This week in NSW polling</h1>
      {!reports.length && (
        <p>
          No weekly reports have been published. Explore the{" "}
          <a href="/polls">statewide tracker</a> or see{" "}
          <a href="/methodology">how the model works</a>.
        </p>
      )}
      {reports.map((r, i) => (
        <section key={i}>
          {r.demo && (
            <strong>DEMONSTRATION DATA — NOT A REAL ELECTION FORECAST.</strong>
          )}
          <h2>
            {new Date(r.published_at).toLocaleDateString("en-AU", {
              dateStyle: "long",
              timeZone: "Australia/Sydney",
            })}
          </h2>
          <p className="whitespace-pre-line">{r.body}</p>
          <div className="overflow-auto">
            <table>
              <caption>Weekly comparison</caption>
              <thead>
                <tr>
                  {[
                    "Measure",
                    "This week",
                    "Last week",
                    "Change",
                    "Four weeks ago",
                  ].map((h) => (
                    <th scope="col" key={h}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {r.comparisons.map((entry, j) => {
                  const row = entry as Record<string, unknown> | null;
                  return (
                    <tr key={j}>
                      {[
                        "metric",
                        "this_week",
                        "last_week",
                        "change",
                        "four_weeks_ago",
                      ].map((k) => (
                        <td key={k}>{String(row?.[k] ?? "Unavailable")}</td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      ))}
    </>
  );
}
