import StudySources from "./study";
import { getData } from "../data";
import { explorer } from "../scenarios/source";
export const metadata = {
  title: "Data sources and licensing | NSW Votes 2027",
};
export default async function Page() {
  const { sources } = await getData();
  const study = explorer();
  return (
    <>
      <p className="eyebrow">Transparency</p>
      <h1>Data sources &amp; licensing</h1>
      {study && <StudySources />}
      <p>
        The register includes potential sources. Listing an organisation does
        not imply endorsement, access or use in a forecast.{" "}
        {!study && (
          <>
            See individual <a href="/database">poll records</a> for release
            links and revisions.
          </>
        )}
      </p>
      <section>
        <h2>Use and attribution</h2>
        <p>Commission links open in a new tab.</p>
        <p>
          We reformatted the{" "}
          <a
            target="_blank"
            rel="noopener noreferrer"
            href="https://elections.nsw.gov.au/elections/past-results/state-election-results/2023-nsw-state-election-results"
          >
            2023 Assembly results
          </a>
          , removed incumbency markers and calculated margins from the final
          two-candidate counts. We converted the{" "}
          <a
            target="_blank"
            rel="noopener noreferrer"
            href="https://elections.nsw.gov.au/voters/electoral-districts-redistribution/2021-redistribution"
          >
            2021 redistribution boundaries
          </a>{" "}
          to WGS84, standardised district names and simplified shared borders
          for display. The boundaries first applied in March 2023. The year in
          the copyright credit below refers to the Commission’s notice.
        </p>
        <p>
          © State of New South Wales through the NSW Electoral Commission, 2018.{" "}
          <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.{" "}
          <a
            target="_blank"
            rel="noopener noreferrer"
            href="https://elections.nsw.gov.au/copyright"
          >
            Commission copyright and exclusions
          </a>
          . The Commission does not endorse this project.
        </p>
        <p>
          The{" "}
          <a
            target="_blank"
            rel="noopener noreferrer"
            href="https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election"
          >
            NSW Electoral Commission
          </a>{" "}
          provides electoral information. District names follow its boundary
          index. ABS Census geography requires a verified match before district
          figures can be shown.
        </p>
        <p>
          Each publisher retains its applicable rights. Check the original
          release for attribution requirements, permitted uses and licence terms
          before redistribution. A public link or CSV download grants no blanket
          licence to reproduce source material. Restricted releases require
          authorised access.
        </p>
      </section>
      <h2>Source register</h2>
      <table className="max-w-3xl">
        <caption className="sr-only">
          Registered sources and public links
        </caption>
        <thead>
          <tr>
            <th>Organisation</th>
            <th>Category</th>
          </tr>
        </thead>
        <tbody>
          {sources.map((s) => (
            <tr key={s.name}>
              <td>
                {s.homepage ? (
                  <a
                    href={s.homepage}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {s.name}
                    <span className="sr-only"> (opens in a new tab)</span>
                  </a>
                ) : (
                  s.name
                )}
              </td>
              <td>{s.category}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
