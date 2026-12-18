import { incumbents } from "./incumbents";
import Wording from "./wording";
import type { Source } from "./contract";
import { publication } from "./source";
import { Stamp } from "./evidence";
export default function Method({ mode }: { mode: Source["mode"] }) {
  const release = publication();
  return (
    <article className="max-w-3xl" data-forecast={release?.hash}>
      <p className="eyebrow">Methodology · {release
        ? <>Polling cutoff <Stamp iso={release.cutoff} /></>
        : "Evidence to 18 December 2026"}</p>
      <h1>From a statewide question to a district ballot</h1>
      <p className="text-xl">
        The <a href="/scenarios">Scenario Explorer · Beta</a> gives a separate
        election-day forecast for each set of assumptions about candidates and
        voters. We don’t know how likely those assumptions are, so we keep
        the forecasts separate.
      </p>
      <section>
        <h2>What did pollsters ask?</h2>
        {release && (
          <p>
            The forecast updated on <Stamp iso={release.updated} /> uses{" "}
            <a href="/sources#polling">{release.sources.length} statewide
            {release.sources.length === 1 ? " survey" : " surveys"}</a>.
            A new or corrected eligible poll can change the forecast.
            A source check alone leaves the previous forecast in place.
          </p>
        )}
        <p>
          We model a hypothetical statewide first choice offering all major
          groups. In the original December 2026 study, only two of five surveys documented a
          statewide list including One Nation
          <Wording mode={mode} />. For the other three we could not verify the
          wording, local choice list or handling of undecided voters. None
          establishes what voters would do if a candidate were missing.
        </p>
        <p>
          We weight each survey by the report date on file within 120 days of
          the cutoff. Each 30 days of age halves its weight. The original
          December Resolve and Roy Morgan surveys use later report dates,
          giving them more influence than their earliest known dates would
          have given them. Corrections retain the original weighting date.
          See the <a href="/sources">survey records</a>.
        </p>
        <p>
          For each election-day simulation the model combines statewide shifts
          and campaign uncertainty with regional and local variation. We balance
          districts to five statewide groups (Labor, Coalition, Greens, One
          Nation and the remainder) before removing missing candidates. We
          weight by 2023 formal votes, so changes in turnout and population can
          cause errors.
        </p>
      </section>
      <section>
        <h2>Who stands?</h2>
        <p>
          Our candidate assumptions remain fixed at 18 December 2026.
          Most slots reflect 2023. One Nation recruitment follows
          historical variation, with separate options to include announcements
          known to the study, expand further or contest everywhere. Five
          additional returning independents can be recognised in existing
          positions, drawing on prior votes. Intentions may change before
          nomination. Local breakthroughs, withdrawals and changes of party are
          particularly hard to model.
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
          An October 2026 report described Roy Butler’s intention to stand again
          in Barwon. The study does not recognise his return. Jacqui Scruby’s
          2024 Pittwater by-election win is also missing from its candidate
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
          stay level. The separate{" "}
          <a href="/validation">historical validation</a> does not test these
          scenarios. They have no independent validation.
        </p>
      </section>
      <a href="/sources">Sources, attribution and limitations</a>
    </article>
  );
}
