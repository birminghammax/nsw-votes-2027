import type { Metrics, Poll } from "../types";

export const metrics: Record<string, string> = {
  primary: "Primary vote",
  "2pp": "Two-party preferred",
  "3pp": "Three-party preferred",
  preferred_premier: "Preferred premier",
  approval: "Leader approval",
  disapproval: "Leader disapproval",
  net_approval: "Net approval",
  undecided: "Undecided",
  "2cp": "Two-candidate preferred",
  exhaustion: "Exhaustion",
};
export const percent = (n?: number | null) =>
  n == null ? "—" : (n * 100).toFixed(1) + "%";
export const date = (iso: string) =>
  new Date(iso).toLocaleDateString("en-AU", {
    timeZone: "Australia/Sydney",
    day: "numeric",
    month: "short",
    year: "numeric",
  });
export const stamp = (iso: string) =>
  new Date(iso).toLocaleString("en-AU", {
    timeZone: "Australia/Sydney",
    dateStyle: "medium",
    timeStyle: "long",
  });
export const unique = (values: string[]) => Array.from(new Set(values)).sort();
export function SharesList({ values }: { values: Metrics }) {
  return (
    <dl>
      {Object.entries(values).map(([metric, shares]) => (
        <div key={metric} className="my-2">
          <dt className="font-bold">{metrics[metric] ?? metric}</dt>
          <dd>
            {Object.entries(shares)
              .map(([s, v]) => s + " " + percent(v))
              .join(" · ")}
          </dd>
        </div>
      ))}
    </dl>
  );
}
export function RecordView({ poll: p }: { poll: Poll }) {
  return (
    <article className="bg-wash p-4">
      <p className="text-xl font-bold">
        {p.pollster} · {p.district ?? "Statewide"}
      </p>
      <p>
        Published {stamp(p.published_at)} · Revision {p.revision}
      </p>
      <SharesList values={p.estimates} />
      <dl className="grid sm:grid-cols-2 gap-2 my-5">
        {Object.entries({
          "Fieldwork began": p.field_start,
          "Fieldwork ended": p.field_end,
          Sample: p.sample_size,
          "Effective sample": p.effective_size,
          Sponsor: p.sponsor,
          Mode: p.mode,
          Population: p.population,
          Weighting: p.weighting,
          Undecideds: p.undecided_method,
          Preferences: p.preference_method,
          "Overlap group": p.overlap_group,
          "Election-day model weight": percent(p.weight),
          Questions: p.questions == null ? null : JSON.stringify(p.questions),
        }).map(([k, v]) => (
          <div key={k}>
            <dt className="text-muted">{k}</dt>
            <dd>{v ?? "—"}</dd>
          </div>
        ))}
      </dl>
      <p>
        {p.links.length
          ? p.links.map((url, i) => (
              <a className="mr-4" key={url} href={url}>
                {url.startsWith(
                  "https://en.wikipedia.org/wiki/Opinion_polling_for_the_2027_New_South_Wales_state_election?oldid=",
                )
                  ? "Polling table adapted from Wikipedia contributors"
                  : url === "https://creativecommons.org/licenses/by-sa/4.0/"
                    ? "CC BY-SA 4.0"
                    : `Source ${i + 1}`}
              </a>
            ))
          : "No public link recorded."}
      </p>
      <details>
        <summary>Verified revisions ({p.revisions.length})</summary>
        {p.revisions.map((r) => (
          <div className="border-t border-rule py-3" key={r.revision}>
            <strong>
              Revision {r.revision} · {stamp(r.recorded_at)}
            </strong>
            <p>{r.change_reason}</p>
            <SharesList values={r.estimates} />
          </div>
        ))}
      </details>
    </article>
  );
}
