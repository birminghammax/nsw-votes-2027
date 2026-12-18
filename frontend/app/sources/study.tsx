import { publication } from "../scenarios/source";
import { EvidenceDates, PollRecords } from "../scenarios/evidence";

export default function StudySources() {
  const release = publication();
  return (
    <section className="max-w-3xl" id="scenarios" data-forecast={release?.hash}>
      <h2>Scenario Explorer · Beta</h2>
      {release && (
        <>
          <EvidenceDates release={release} />
          <PollRecords release={release} />
          <p>
            See the <a href="/polls">polling average</a> and{" "}
            <a href="/history">forecast history</a>.
          </p>
        </>
      )}
      <h3>Original study · 18 December 2026</h3>
      <p>
        We grouped earlier Assembly results, reconstructed candidate lists
        and combined five survey reports. Candidate assumptions still use
        this date. See <a href="/methodology">how the simulations work</a>.
      </p>
      <h3>Five original statewide surveys</h3>
      <p>
        Dates below are in 2026. First publication times remain unverified. The
        two DemosAU surveys documented a statewide choice list. For the three
        December surveys the precise question is unknown.
      </p>
      <ul className="list-disc pl-5 space-y-3 mb-6">
        <li>
          DemosAU / PremierNational, 19–26 August.{" "}
          <a href="https://demosau.com/news/labor-steady-as-coalition-wins-back-voters-from-one-nation-in-new-nsw-state-poll/">
            30 August release
          </a>{" "}
          and{" "}
          <a href="https://demosau.com/wp-content/uploads/2026/08/DemosAUPremierNational-NSW-Poll-August-2026-1.pdf#page=13">
            NSW questionnaire
          </a>
          .
        </li>
        <li>
          DemosAU / PremierNational, 4–11 November.{" "}
          <a href="https://demosau.com/news/minns-labor-retains-edge-despite-softening-primary/">
            16 November release
          </a>{" "}
          and{" "}
          <a href="https://demosau.com/wp-content/uploads/2026/11/DemosAU_NSW_Poll_November_2026_Methodology_Statement.pdf">
            methodology
          </a>
          .
        </li>
        <li>
          Pyxis / Newspoll for{" "}
          <a href="https://www.theaustralian.com.au/nation/politics/newspoll-one-nation-hits-record-high-in-nsw-as-chris-minns-labor-face-reelection-fight/news-story/3f1da209f35761af71f5c30a9ca6ed4e">
            The Australian
          </a>
          , 30 November to 3 December. Reported on 7 December by{" "}
          <a href="https://www.pollbludger.net/2026/12/07/newspoll-labor-33-one-nation-27-coalition-21-in-new-south-wales/">
            The Poll Bludger
          </a>{" "}
          and{" "}
          <a href="https://antonygreen.com.au/newspoll-the-nsw-election-vote-share-and-opv/">
            Antony Green
          </a>
          . Fieldwork from{" "}
          <a href="https://theconversation.com/labor-in-strong-position-in-nsw-newspoll-owing-to-optional-preferential-voting-298583">
            The Conversation
          </a>
          .
        </li>
        <li>
          Resolve Strategic / Nine, early December. Exact dates unresolved. A{" "}
          <a href="https://www.brisbanetimes.com.au/politics/nsw/coalition-one-nation-tied-on-preferences-in-three-horse-race-with-nsw-labor-20261210-p61l38.html">
            Nine listing
          </a>{" "}
          is dated 10 December.
        </li>
        <li>
          Roy Morgan, 8 December to 9 or 10 December. The{" "}
          <a href="https://www.roymorgan.com/findings/10421-new-south-wales-state-voting-intention-december-2026">
            11 December release
          </a>{" "}
          gives conflicting end dates.
        </li>
      </ul>
      <p>
        The study dates Resolve and Roy Morgan by{" "}
        <a href="https://www.pollbludger.net/2026/12/15/new-south-wales-polls-resolve-strategic-and-roy-morgan/">
          The Poll Bludger’s 15 December report
        </a>
        . Each appears once.
      </p>
      <h3>Candidate assumptions</h3>
      <p>
        Campaign coverage is incomplete. These reports describe intentions
        before nominations. Party pages can change. One Nation evidence covers{" "}
        <a href="https://nsw.onenation.org.au/candidates">Cessnock</a>,{" "}
        <a href="https://nsw.onenation.org.au/press/nsw-one-nation-announces-first-legislative-assembly-candidates">
          Penrith and Camden
        </a>{" "}
        and{" "}
        <a href="https://nsw.onenation.org.au/press/ian-north-for-bathurst-and-peter-rothwell-for-dubbo">
          Bathurst and Dubbo
        </a>
        . We also used <a href="https://www.nswlabor.org.au/state_mps">Labor</a>
        , <a href="https://greens.org.au/nsw/candidates/state">Greens</a>,{" "}
        <a href="https://www.nswnationals.org.au/state-team/">Nationals</a>{" "}
        (including{" "}
        <a href="https://www.nswnationals.org.au/marg-applebee-for-orange/">
          Orange
        </a>{" "}
        and{" "}
        <a href="https://www.nswnationals.org.au/mark-watson-for-port-stephens/">
          Port Stephens
        </a>
        ) and Liberal sources for{" "}
        <a href="https://your.nswliberal.org.au/news/mick-willing-will-champion-camden%E2%80%99s-needs">
          Camden
        </a>{" "}
        and <a href="https://nswliberal.org.au/paul-ell">South Coast</a>.
      </p>
      <p>
        The{" "}
        <a href="https://www.parliament.nsw.gov.au/_media/documents/members-and-electorates/downloadable-lists/list-of-electorates.pdf">
          NSW Parliament list
        </a>{" "}
        identifies sitting independents. The{" "}
        <a href="https://files.parliament.nsw.gov.au/fileapi/ParlFiles/GetArtifact/Pittwater%20State%20by%20election%20Oct%202024%20REPORT.pdf?serverRelativeUrl=%2Ftp%2Ffiles%2F191810%2FPittwater+State+by+election+Oct+2024+REPORT.pdf">
          2024 Pittwater by-election
        </a>{" "}
        changed the sitting member. Local evidence includes{" "}
        <a href="https://thegrazier.com.au/helen-dalton-i-will-be-standing-for-re-election-in-2027/">
          The Riverine Grazier on Murray
        </a>
        ,{" "}
        <a href="https://www.orangecitylife.com.au/news/donato-marks-decade-as-orange-mp-will-run-again-in-2027-lsb9iabd">
          Orange City Life
        </a>
        ,{" "}
        <a href="https://www.linkedin.com/posts/the-hon-greg-piper-mp-16703b3ba_im-not-slowing-down-at-all-why-key-hunter-activity-7482959194938105856-W9ZD">
          Greg Piper’s statement
        </a>{" "}
        (date unresolved),{" "}
        <a href="https://qnews.com.au/alex-greenwich-hopes-to-be-returned-as-member-for-sydney-in-2027/">
          QNews on Sydney
        </a>
        ,{" "}
        <a href="https://joemcgirr.com.au/news/2026/12/2/election-priorities-identified">
          Joe McGirr’s 2 December statement
        </a>{" "}
        and{" "}
        <a href="https://www.thesouthernwire.com.au/hannan-looking-forward-with-purpose-as-election-nears-2026-11-03">
          The Southern Wire on Wollondilly
        </a>
        .
      </p>
      <p>
        We adapted campaign evidence from Australian Election Tracker (OZE),{" "}
        <a href="https://electiontracker.au/">electiontracker.au</a>,{" "}
        <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. We
        used the{" "}
        <a href="https://electiontracker.au/elections/nsw/2027/districts/wakehurst">
          Wakehurst
        </a>{" "}
        report to select a returning MP assumption and the{" "}
        <a href="https://electiontracker.au/elections/nsw/2027/districts/barwon">
          Barwon
        </a>{" "}
        report (citing the Daily Liberal, 13 October) to flag an omission. See
        the{" "}
        <a href="https://electiontracker.au/data/nsw2027/candidates.json">
          candidate data export
        </a>{" "}
        and <a href="https://electiontracker.au/terms">reuse terms</a>.
      </p>
      <h3>Earlier elections</h3>
      <p>
        We grouped candidate returns and estimated preference flows using{" "}
        <a
          href="https://elections.nsw.gov.au/elections/past-results/state-election-results"
          target="_blank"
          rel="noopener noreferrer"
        >
          NSW Electoral Commission results (opens in a new tab)
        </a>{" "}
        from 2011, 2015, 2019 and 2023. Earlier district estimates also draw on
        NSW Parliamentary Research Service{" "}
        <a href="https://www.parliament.nsw.gov.au/_media/documents/parliamentary-business/research/background-paper/nsw-2007-election-final-analysis.pdf">
          2007 analysis
        </a>{" "}
        and by-election reports. Parliamentary material{" "}
        <a href="https://www.parliament.nsw.gov.au/copyright">
          © State of New South Wales through the Parliament of New South Wales
        </a>
        .
      </p>
      <p>
        Historical research includes Ben Raue’s margins at The Tally Room for{" "}
        <a href="https://www.tallyroom.com.au/archive/nsw2011/pendulum2011">
          2011
        </a>
        ,{" "}
        <a href="https://www.tallyroom.com.au/archive/nsw2015/pendulumnsw2015">
          2015
        </a>{" "}
        (with Antony Green) and{" "}
        <a href="https://www.tallyroom.com.au/archive/nsw2023/pendulumnsw2023">
          2023
        </a>
        . The Poll Bludger reported{" "}
        <a href="https://www.pollbludger.net/2011/03/24/newspoll-64-36-to-coalition-in-nsw/">
          Newspoll and Galaxy
        </a>
        ,{" "}
        <a href="https://www.pollbludger.net/2015/03/22/fairfax-ipsos-54-46-to-coalition-in-nsw/">
          Ipsos and Morgan
        </a>
        ,{" "}
        <a href="https://www.pollbludger.net/2019/03/10/ucommsreachtel-51-49-labor-new-south-wales/">
          uComms/ReachTEL
        </a>{" "}
        and Newspoll in{" "}
        <a href="https://www.pollbludger.net/category/new-south-wales-politics/new-south-wales-election-2019/">
          2019
        </a>
        ,{" "}
        <a href="https://www.pollbludger.net/2023/02/26/newspoll-52-48-to-labor-in-nsw/">
          February 2023
        </a>{" "}
        and{" "}
        <a href="https://www.pollbludger.net/2023/03/24/newspoll-54-5-45-5-to-labor-in-nsw/">
          March 2023
        </a>
        .
      </p>
    </section>
  );
}
