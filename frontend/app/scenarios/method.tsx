import { incumbents } from "./incumbents";
import Wording from "./wording";
import type { Source } from "./contract";
export default function Method({ mode }: { mode: Source["mode"] }) {
  return (
    <article className="max-w-3xl">
      <p className="eyebrow">Methodology · Evidence to 18 December 2026</p>
      <h1>From a statewide question to a district ballot</h1>
      <p className="text-xl">
        The <a href="/scenarios">scenario explorer</a> asks what could happen
        under different candidate lists and voting assumptions. We have no basis
        to assign odds to those assumptions or average them into a forecast.
      </p>
      <section>
        <h2>What did pollsters ask?</h2>
        <p>
          We model a hypothetical statewide first choice offering all major
          groups. In the frozen research, only two of five surveys documented a
          statewide list including One Nation
          <Wording mode={mode} />. Wording for the others is unknown. Weight
          refers to polls, not respondents. We use recorded report dates within
          120 days of the cutoff and halve weight every 30 days. Some report
          dates differ from first publication.
        </p>
        <p>
          For each election-day simulation the frozen Pass 4b model combines
          statewide shifts and campaign uncertainty with regional and local
          variation. We balance districts to five statewide groups (Labor,
          Coalition, Greens, One Nation and the remainder) before removing
          missing candidates. We weight by 2023 formal votes, so changes in
          turnout and population can cause errors.
        </p>
      </section>
      <section>
        <h2>Who stands?</h2>
        <p>
          Other slots largely reflect 2023. One Nation recruitment follows
          historical variation, with separate options to honour announcements,
          expand further or contest everywhere. Five additional returning
          independents can be recognised in existing positions, drawing on prior
          votes. Intentions may change before nomination. Local breakthroughs,
          withdrawals and changes of party are particularly hard to model.
        </p>
        <h3>Which sitting independents are recognised?</h3>
        <p>
          All nine seats have an independent in the simulated field. An unnamed
          candidate does not get the sitting MP’s personal electoral history.
          Neither choice assumes a retirement or adds candidates.
        </p>
        <table>
          <caption>Use of earlier results for each independent MP</caption>
          <thead>
            <tr>
              <th>District</th>
              <th>Sitting MP</th>
              <th>Past votes used</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(incumbents).map(([seat, mp]) => (
              <tr key={seat}>
                <th scope="row">{seat}</th>
                <td>{mp.name}</td>
                <td>
                  {mp.matched === "both"
                    ? "Both settings"
                    : mp.matched === "seven"
                      ? "Seven-MP setting only"
                      : "Neither setting"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-4">
          Roy Butler’s office confirmed his intention to run again in Barwon.
          The study does not recognise his return. Jacqui Scruby’s 2024
          Pittwater by-election win is also missing from its candidate
          assumptions. Treat those district results with particular caution.{" "}
          <a href="/sources">Evidence and limitations</a>.
        </p>
        <h3>Where do displaced votes go?</h3>
        <p>
          Where One Nation is absent, supporters must make another first choice
          in these simulations. Direct a fraction to Labor or the Coalition and
          the rest follows existing shares, including the recipient.
          Alternatively, split everything proportionally. The percentage in the
          menu is the Coalition’s total share of displaced first choices across
          NSW, including its share of the remainder. We calculate it from the
          change in Coalition first votes compared with universal entry under
          the same independent setting, divided by all displaced votes. No
          survey we checked establishes this behaviour. We hold formal turnout
          fixed, so abstention and informal votes are outside the experiment.
        </p>
      </section>
      <section>
        <h2>Later preferences are different</h2>
        <p>
          In NSW optional preferential voting, a ballot can stop helping any
          candidate when no further preference is available. We exclude the
          lowest candidate and distribute continuing votes using earlier NSW
          counts and the remaining field. Ballots may exhaust and the final pair
          can change. The separate{" "}
          <a href="/simulator">illustrative simulator</a> assumes a
          Labor–Coalition final pair.
        </p>
        <p>
          In checked Assembly counts from 2019 and 2023, One Nation candidates
          were excluded at 28 stages. Of 140,141 votes held at those stages,
          83,811 exhausted (59.8%) and 56,330 moved to continuing candidates.
          Those piles can include preferences from earlier exclusions. They omit
          contests without such an exclusion and cannot tell us the first choice
          of someone facing a different ballot.
        </p>
      </section>
      <section>
        <h2>How to compare</h2>
        <p>
          Every setting uses the same 50,000 election draws (seed 4713). Each
          awards one seat in each of 93 districts. A single party or coalition
          needs 47 seats. A hung parliament leaves government formation open.
          District wins are bloc frequencies, distinct from an individual
          candidate’s estimated chance. The central 80% and 95% ranges use the
          10th to 90th and 2.5th to 97.5th percentiles of whole seat totals.
        </p>
        <p>
          Compare corresponding draws to measure how often a winner changes. For
          example, if the same number switch each way, the overall win rates can
          stay level. Independent totals were too low in previous tests.{" "}
          <a href="/validation">See the three missed targets</a>. These
          scenarios have no independent validation.
        </p>
      </section>
      <a href="/sources">Sources, attribution and limitations</a>
    </article>
  );
}
