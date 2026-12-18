import { blocs } from "./contract";
import { colours, pc } from "./format";
import { citation, latestPublished, sydney, type Release } from "./publication";
import "./evidence.css";

export function Stamp({ iso }: { iso: string | null }) {
  return iso ? <time dateTime={iso}>{sydney(iso)}</time> : <>Unavailable</>;
}

export function EvidenceDates({ release }: { release: Release }) {
  return (
    <div className="evidence-dates">
      <dl>
        <div>
          <dt>Latest poll published</dt>
          <dd><Stamp iso={latestPublished(release.sources)} /></dd>
        </div>
        <div>
          <dt>Forecast updated</dt>
          <dd><Stamp iso={release.updated} /></dd>
        </div>
        {!release.archived && (
          <div>
            <dt>Last successful check</dt>
            <dd><Stamp iso={release.checked} /></dd>
          </div>
        )}
      </dl>
      <p>
        Sydney time.
        {release.archived ? (
          <> Archived forecast. <a href="/scenarios">Open the current forecast</a>.</>
        ) : release.partial ? (
          <> Some sources could not be checked. Available evidence is shown.</>
        ) : null}
      </p>
    </div>
  );
}

export function PollingAverage({ release }: { release: Release }) {
  const count = release.sources.length;
  return (
    <section className="poll-average">
      <div>
        <h2>Statewide polling average</h2>
        <p>
          First choices from {count} statewide {count === 1 ? "survey" : "surveys"} in
          the 120 days to <Stamp iso={release.cutoff} />. Recent polls carry more
          weight. The last group combines independents and other parties.
        </p>
        <a href="/sources#polling">Poll dates and sources</a>
        {" · "}<a href="/methodology">How we weight polls</a>
      </div>
      <dl>
        {release.average.map((v, i) => (
          <div key={i}>
            <dt>{i === 4 ? "All others" : blocs[i]}</dt>
            <dd>
              <span aria-hidden="true">
                <i style={{ width: v * 100 + "%", background: colours[i === 4 ? 5 : i] }} />
              </span>
              {pc(v)}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

export function PollRecords({ release }: { release: Release }) {
  const ordered = [...release.sources].sort((a, b) => b.published.localeCompare(a.published));
  return (
    <section id="polling" className="max-w-3xl">
      <h2>Polls in this forecast</h2>
      <p>
        We count each survey once. Publication is the date of the release on
        file. We weight each poll by its report date, which can be later.
        The forecast uses evidence available by <Stamp iso={release.cutoff} />.
      </p>
      <ul className="poll-records">
        {ordered.map((source, i) => {
          const url = citation(source.url);
          return (
            <li key={i}>
              <strong>
                {url ? <a href={url}>{source.pollster}</a> : source.pollster}
                {source.credit && <small>{source.credit}</small>}
              </strong>
              <div>Published <Stamp iso={source.published} />
                {source.reported !== source.published && (
                  <small>Weighted from <Stamp iso={source.reported} /></small>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      <p>
        We adapt the NSW polling data from{" "}
        <a href="https://electiontracker.au/elections/nsw/2027/polls">
          Australian Election Tracker (OZE), electiontracker.au
        </a>{" "}
        under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
        Coverage is incomplete. NSW Votes selects eligible surveys and calculates
        its own averages and projections. The licence covers the{" "}
        <a href="https://electiontracker.au/data/nsw2027/polls.json">data export</a>.
        Original articles remain subject to their publishers’ terms.
      </p>
    </section>
  );
}
