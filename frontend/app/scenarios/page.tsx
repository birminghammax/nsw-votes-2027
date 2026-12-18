import { notFound } from "next/navigation";
import { getData } from "../data";
import { explorer, publication, studyMetadata } from "./source";
import { EvidenceDates, Stamp } from "./evidence";
import Explorer from "./explorer";
import "./study.css";

export function generateMetadata() {
  return studyMetadata("/scenarios");
}
export default async function Page() {
  const source = explorer();
  if (!source) notFound();
  const release = publication();
  return (
    <div className="study" data-forecast={release?.hash}>
      <p className="eyebrow">
        2027 NSW Assembly · {release
          ? <>{release.archived && "Archived · "}Polling cutoff <Stamp iso={release.cutoff} /></>
          : "Before nominations · Evidence to 18 December 2026"}
      </p>
      <h1>Scenario Explorer · Beta</h1>
      {release && <EvidenceDates release={release} />}
      <p className="intro">
        See how the 2027 forecast changes with the candidates on the ballot and
        the choices voters make. Each result shows what happened in{" "}
        <strong>50,000 simulations</strong> under your settings. We have not
        estimated how likely those settings are.
      </p>
      <p className="fine">
        {release && <>Candidate assumptions remain fixed at 18 December 2026. </>}
        The{" "}
        <a
          href="https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election"
          target="_blank"
          rel="noopener noreferrer"
        >
          Commission timetable (opens in a new tab)
        </a>{" "}
        checked on 19 December 2026 scheduled candidate announcements and ballot
        draws for 10 am on 25 February 2027, Sydney time.
      </p>
      <Explorer
        source={source}
        names={(await getData()).districts.map((d) => d.name)}
      />
    </div>
  );
}
