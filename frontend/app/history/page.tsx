import { getData } from "../data";
import Timeline from "./Timeline";
import { explorer, publication } from "../scenarios/source";
import { query, example, version } from "../scenarios/contract";
import { Stamp } from "../scenarios/evidence";
import type { Release } from "../scenarios/publication";

function Archive({ release }: { release: Release }) {
  const revisions = [
    { label: "Current forecast", ...release },
    ...(release.previous ? [{ label: "Previous forecast", ...release.previous }] : []),
  ];
  return (
    <article data-forecast={release.hash}>
      <p className="eyebrow">Publication archive</p>
      <h1>Forecast history</h1>
      <p>
        Open a dated forecast to replay the same two scenarios in the
        explorer. Candidate assumptions stay fixed at 18 December 2026.
        These are forecast update dates in Sydney time. Routine source
        checks leave the forecast date unchanged.
      </p>
      <ol className="max-w-3xl mb-6">
        {revisions.map(({ label, version: id, updated, summary }) => (
          <li key={id} className="border-t border-rule py-4">
            <h2 className="text-2xl">
              <a href={summary.link}>{label} · <Stamp iso={updated} /></a>
            </h2>
            <span className="text-muted text-sm">Version {id}</span>
          </li>
        ))}
        {revisions.every((entry) => entry.version !== version) && (
          <li className="border-t border-rule py-4">
            <h2 className="text-2xl">
              <a href={"/scenarios" + query({ version }, {
                a: example.b, b: "historical-five-Coalition50",
              })}>Original study · 18 December 2026</a>
            </h2>
            <span className="text-muted text-sm">Version {version}</span>
          </li>
        )}
      </ol>
      <a href="/methodology">How the model works</a>
      {" · "}<a href="/forecast.json">Current forecast summary (JSON)</a>
    </article>
  );
}
export const metadata = { title: "Forecast history | NSW Votes 2027" };
export default async function Page() {
  const release = publication();
  if (release) return <Archive release={release} />;
  const { history } = await getData();
  return (
    <>
      <p className="eyebrow">Publication archive</p>
      <h1>Forecast history</h1>
      <p>
        Replay a published snapshot with the evidence and model available at its
        cut-off. All times are in Sydney time.
      </p>
      {explorer()?.mode === "public" ? (
        <p><a href="/scenarios">18 December 2026 · Experimental 2027 forecasts before nominations</a></p>
      ) : history.length ? (
        <Timeline history={history.slice().reverse()} />
      ) : (
        <p className="panel bg-wash">No snapshots have been published.</p>
      )}
      <a href="/methodology">How the model works</a>
    </>
  );
}
