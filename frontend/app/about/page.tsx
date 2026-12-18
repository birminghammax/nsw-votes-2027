import { explorer } from "../scenarios/source";
export const metadata = { title: "About and corrections | NSW Votes 2027" };
export default function Page() {
  const study = explorer();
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
        <a
          href="https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election"
          target="_blank"
          rel="noopener noreferrer"
        >
          NSW Electoral Commission (opens in a new tab)
        </a>
        .
      </p>
      {study && (
        <section>
          <h2>Privacy and sharing</h2>
          <p>
            The Scenario Explorer · Beta uses aggregate simulations. A district
            result may suggest a particular candidate, especially where only one
            person represents a group. We show names to explain which past
            results the study uses. A bloc’s frequency does not measure any
            individual’s chances.
          </p>
          <p>
            Changing settings works in your browser. Page addresses can include
            the version, settings A and B and selected district. Browser
            history, shared links and requests to load a page can reveal those
            choices. Check the address before sharing it.
          </p>
        </section>
      )}
      <section>
        <h2>How corrections work</h2>
        {study ? (
          <p>
            Report problems with the page name, evidence date, settings and a
            source we can check. Leave out personal information. Verified
            corrections appear in a new forecast version. We can withdraw an old
            version from the site, but cached pages and previously saved
            copies can remain available. Links to retired
            versions may stop working.
          </p>
        ) : (
          <>
            <p>
              Check the original release against the pollster, fieldwork dates,
              sample and question wording in the{" "}
              <a href="/database">polling database</a>. An unusual finding alone
              is no reason to exclude a survey.
            </p>
            <p>
              Verified changes appear under the record’s revision history with a
              reason and timestamp. Earlier publications remain in{" "}
              <a href="/history">forecast history</a>. A later forecast can
              incorporate corrected inputs without rewriting previous estimates.
            </p>
          </>
        )}
        <p>
          To report an error, email{" "}
          <a href="mailto:maxfbirmingham@gmail.com">maxfbirmingham@gmail.com</a>
          .
          {study?.mode === "private" &&
            " Keep private links and data on this computer."}
          {!study &&
            " Include the page link, what needs correcting and a source we can check."}
        </p>
      </section>
      <a href="/sources">Data sources and licensing</a>
    </article>
  );
}
