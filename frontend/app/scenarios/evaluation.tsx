import { getHistoricalCoverage } from "../data";
import records from "./evaluation.json";
export default async function Evaluation() {
  const coverage = await getHistoricalCoverage();
  return (
    <article className="max-w-3xl">
      <p className="eyebrow">Historical validation · Development evidence</p>
      <h1>How did the model perform?</h1>
      <p className="text-xl">
        The frozen candidate model (Pass 4b) picked 331 of 372 winners correctly
        (89.0%). It underestimated independent wins in all four elections and
        missed three research targets.
      </p>
      <p>
        Each test used 50,000 simulations per election, seed 4713. We trained on
        earlier elections, then scored the candidate given the highest chance
        against the actual winner. Names and affiliations were reconstructed
        from later records, without the vote counts. We lack independently
        sealed candidate lists from those dates.
      </p>
      <h2>Three tests the model missed</h2>
      <ol className="list-decimal pl-6 space-y-3 mb-6">
        <li>
          Across all candidates the Brier score was <b>0.166971</b>. That
          improved on uniform swing (0.232809) but missed the target of 0.165000
          or lower.
        </li>
        <li>
          Outside seven audited contests the score was <b>0.148303</b> across
          272 seats in 2015–23. The earlier model scored 0.147419.
        </li>
        <li>
          The 95% ranges covered <b>20 of 22</b> bloc totals. The target was at
          least 21. Independents won three in 2011 against a range of 0–2 and
          nine in 2023 against 4–7. The 22 totals are correlated, since each
          election has just 93 seats.
        </li>
      </ol>
      <h2>Election by election</h2>
      <p>
        Each figure pairs correct calls out of 93 with the full-field Brier
        score. Uniform swing leaves out district noise. Simple averaging also
        gives polls equal weight.
      </p>
      <table>
        <caption className="sr-only">
          Correct calls and Brier scores by election
        </caption>
        <thead>
          <tr>
            {["Year", "Pass 4b", "Uniform swing", "Simple average"].map((x) => (
              <th className="px-1" key={x}>
                {x}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {records.map(([year, ...scores]) => (
            <tr key={year}>
              <th className="px-1">{year}</th>
              {[0, 2, 4].map((i) => (
                <td className="px-1" key={i}>
                  <b>{scores[i]}</b>
                  <br />
                  {scores[i + 1].toFixed(4)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-4">
        Database coverage counts districts with verified final results here.{" "}
        {coverage.map((c) => c.year + " (" + c.districts + "/93)").join(", ")}.
        The evaluation separately uses archived returns for all 372 contests.
      </p>
      <h2>Reading the scores</h2>
      <p>
        Lower is better for each error score. Brier adds the squared differences
        between candidate probabilities and the result (one for the winner and
        zero for everyone else), then averages across seats. Native log loss,{" "}
        <b>0.351431</b>, penalises very low chances assigned to eventual
        winners. It uses unadjusted model probabilities.
      </p>
      <p>
        The mean 95% interval score was <b>11.00</b>. We count the width in
        seats and add 40 for each seat outside the range. The 80% ranges covered
        18 of 22 totals. Results depend partly on simulation noise. Two repeat
        seeds gave 330 and 331 correct and Brier scores of 0.167111 and
        0.167140. On seed 8713 the 2023 independent upper limit fell to six and
        the interval score rose to 12.77, above the 11.41 target.
      </p>
      <h2>Earlier fixed-pair benchmark</h2>
      <p>
        The older test kept the final two candidates fixed and scored the
        winning bloc. It called 327 of 372 correctly (80, 82, 84 and 81 by
        year). Its 95% ranges covered nine of twelve bloc totals. It cannot
        represent a new finalist. This is a different task from predicting
        individual winners.
      </p>
      <h2>What remains untested</h2>
      <p>
        We selected this version after seeing historical performance. These
        elections and 28 separately studied by-elections cannot independently
        validate that choice. We still need tests on previously unseen
        nominations and election results. The{" "}
        <a href="/scenarios">2027 scenarios</a> add statewide balancing and
        assumptions about missing candidates. They have no equivalent historical
        or independent validation.
      </p>
      <a href="/methodology">Read the scenario methodology</a>
    </article>
  );
}
