import { explorer } from "../scenarios/source";
export const metadata = { title: "About and corrections | NSW Votes 2027" };
export default function Page() {
  return (
    <article className="max-w-3xl">
      <p className="eyebrow">NSW Votes 2027</p>
      <h1>About &amp; corrections</h1>
      <p className="text-xl">
        NSW Votes is a politically independent project covering the 2027 New
        South Wales Legislative Assembly election. Our focus is how voters in 93
        districts could shape the next parliament.
      </p>
      <p>
        We distinguish observed polling, model estimates and hypothetical
        exercises. For official voting information, consult the{" "}
        <a href="https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election">
          NSW Electoral Commission
        </a>
        .
      </p>
      <section>
        <h2>How corrections work</h2>
        <p>
          Check the original release against the pollster, fieldwork dates,
          sample and question wording in the{" "}
          <a href="/database">polling database</a>. An unusual finding alone is
          no reason to exclude a survey.
        </p>
        <p>
          Verified changes appear under the record’s revision history with a
          reason and timestamp. Earlier publications remain in{" "}
          <a href="/history">forecast history</a>. A later forecast can
          incorporate corrected inputs without rewriting previous estimates.
        </p>
        <p>
          To report an error, email{" "}
          <a href="mailto:maxfbirmingham@gmail.com">maxfbirmingham@gmail.com</a>.
          {explorer()?.mode==="private" ? "Include the page name, settings and a source. Keep private links and data on this computer." : "Include the page link, what needs correcting and a source we can check."}
        </p>
      </section>
      <a href="/sources">Data sources and licensing</a>
    </article>
  );
}
