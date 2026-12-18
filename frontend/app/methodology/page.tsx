import { explorer } from "../scenarios/source";
import Method from "../scenarios/method";
export const metadata = { title: "Methodology | NSW Votes 2027" };
export default function Page() {
  const study=explorer();
  if(study)return <Method mode={study.mode}/>;
  return (
    <article className="max-w-3xl">
      <p className="eyebrow">NSW Legislative Assembly</p>
      <h1>Methodology</h1>
      <p className="text-xl">
        The model asks how statewide voting intentions could translate into 93
        district results. A majority requires 47 seats.
      </p>
      <p className="panel bg-wash">
        The model uses aggregate data. Its default assumptions remain
        uncalibrated. Read the{" "}
        <a href="/validation">historical validation report</a> before
        interpreting probabilities.
      </p>
      <section>
        <h2>From polls to an average</h2>
        <p>
          The <a href="/database">polling database</a> records what each
          verified survey observed. A syndicated poll counts once. The average
          uses complete, eligible statewide primary votes, combining Liberal and
          Nationals. Undecided voters reduce the effective sample and the
          remaining shares are rescaled proportionally.
        </p>
        <p>
          Weight depends on sample size, interview method, recency and
          overlapping samples. By default, a poll loses half its recency weight
          after 30 days. Configured house effects adjust for systematic
          differences between firms. Polls can share errors, so uncertainty
          includes common and firm-specific components.
        </p>
      </section>
      <section>
        <h2>From votes to seats</h2>
        <p>
          The nowcast asks what might happen if voters went to the polls today.
          An election-day forecast adds uncertainty for shifts between now and
          13 March 2027. Each run simulates at least 50,000 elections with a
          recorded random seed.
        </p>
        <p>
          Districts share statewide and regional shifts. Local variation can
          reflect incumbency, demographic patterns, boundary changes,
          by-elections and local polling where reviewed evidence exists. The
          model uses district summaries without individual survey records.
          District totals can diverge from the statewide average.
        </p>
        <p>
          Each simulation eliminates the lowest candidate and transfers
          continuing votes using the eliminated candidate’s preference weights.
          Ballots may exhaust. Input order breaks exact ties. This approximates
          how preferences travel through several exclusions. The final two can
          come from any parties. Explore{" "}
          <a href="/preferences">the preference factor</a>.
        </p>
      </section>
      <section>
        <h2>Reading the uncertainty</h2>
        <p>
          Win probabilities are shares of simulated elections. The central 80%
          and 95% ranges run from the 10th to 90th and 2.5th to 97.5th
          percentiles respectively. Individual independents count separately
          when determining majorities. A hung parliament leaves government
          formation unresolved.
        </p>
        <p>
          <a href="/road">The Road to 47</a> keeps simulations matching your
          assumptions. A small matching sample makes estimates unstable. The{" "}
          <a href="/simulator">scenario simulator</a> explores hypothetical
          inputs separately. Only electoral authorities declare official
          results.
        </p>
      </section>
    </article>
  );
}
