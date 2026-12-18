import { getData } from "../data";
export const metadata = {
  title: "Data sources and licensing | NSW Votes 2027",
};
export default async function Page() {
  const { sources } = await getData();
  return (
    <>
      <p className="eyebrow">Transparency</p>
      <h1>Data sources &amp; licensing</h1>
      <p>
        The register includes potential sources. Listing an organisation does
        not imply endorsement, access or use in a forecast. See individual{" "}
        <a href="/database">poll records</a> for release links and revisions.
      </p>
      <section>
        <h2>Use and attribution</h2>
        <p>
          The{" "}
          <a href="https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election">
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
        <caption className="sr-only">Registered sources and public links</caption>
        <thead>
          <tr>
            <th>Organisation</th>
            <th>Category</th>
          </tr>
        </thead>
        <tbody>
          {sources.map((s) => (
            <tr key={s.name}>
              <td>{s.homepage ? <a href={s.homepage}>{s.name}</a> : s.name}</td>
              <td>{s.category}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
