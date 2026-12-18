import { notFound } from "next/navigation";
import { getData } from "../data";
import { explorer } from "./source";
import Explorer from "./explorer";
import "./study.css";

export const metadata = {
  title: "Explore the 2027 NSW election | NSW Votes",
  description:
    "Compare pre-draw assumptions about candidate coverage and alternative first choices across 93 districts.",
};
export default async function Page() {
  const source = explorer();
  if (!source) notFound();
  return (
    <div className="study">
      <p className="eyebrow">
        The road to 47 · Pre-draw snapshot · Evidence to 18 December 2026
      </p>
      <h1>Explore the 2027 NSW election</h1>
      <p className="intro">
        Try different assumptions about who stands in each district and how
        people might vote. Each result shows what happened in{" "}
        <strong>50,000 simulations</strong> under your settings. We have not
        estimated how likely those settings are.
      </p>
      <p className="fine">
        The{" "}
        <a href="https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election">
          Commission timetable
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
