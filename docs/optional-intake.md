# Optional polling intake

Both readers are off by default. No migration, startup request or new workflow is required. The existing collector requires an enabled source, verified public access, an HTTPS homepage and a positive request interval. Leave those controls off until the source and its reuse conditions have been reviewed. An intake review is separate from permission to retrieve a document.

## Wikipedia

Use the source name `Wikipedia`, category `analysis`, method `PUBLIC_WEB` and extraction config `{"parser":"wikimedia"}`. Select exactly one homepage.

- [MediaWiki REST page with HTML](https://en.wikipedia.org/w/rest.php/v1/page/Opinion_polling_for_the_2027_New_South_Wales_state_election/with_html) supplies the page key, revision and HTML. The current [robots file](https://en.wikipedia.org/robots.txt) disallows /w/ for this client. The collector records RESTRICTED and stops.
- [Article](https://en.wikipedia.org/wiki/Opinion_polling_for_the_2027_New_South_Wales_state_election) is a separate option for permitted public article reads. It requires a permanent revision link. There is no automatic fallback or redirect following.

The [User-Agent](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy) identifies NSWVotesBot, its version, the operator's GitHub profile and the HTTP library. Confirm that the profile provides a working contact before use. Wikipedia checks are spaced at least an hour apart. Use a small request interval such as 5 seconds between robots and content requests. The collector uses conditional requests and stops on throttling or server errors.

Only the statewide Legislative Assembly table is supported. Records preserve reported primary shares, grouped independents and others where applicable, and classic two-party figures when clearly identified. A single date leaves the start unknown. No release time is inferred. Review the pollster, dates, sample, rounding, alternative finalist pairs and duplicate waves using the evidence links in the console. A citation may be a media report. Links are never fetched or treated as permission to use the linked source. Unsupported firms and unparseable cited rows become discovery leads. Uncited rows are skipped.

Keep this credit and the stored revision link when sharing adapted material under the [Wikimedia terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use). Polling table adapted from English Wikipedia contributors, [Opinion polling for the 2027 New South Wales state election](https://en.wikipedia.org/wiki/Opinion_polling_for_the_2027_New_South_Wales_state_election), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changes include selecting Assembly rows and normalising fields. Retain the same licence for adaptations. Linked releases have separate rights.

## Gemini

The optional dependency is installed locally with `python -m pip install "./engine[gemini]"`. Default environment settings are shown below. Keep the key in the private runner environment only.

~~~dotenv
ENABLE_LLM_EXTRACTION=false
GEMINI_UNBILLED_PROJECT=false
GEMINI_API_KEY=
~~~

Before opting in, verify that the key belongs to a project with **no billing linked**, unpaid quota available and permitted use in your region. Only then set both switches to `true`. The second switch is an operator attestation. The SDK cannot establish the billing status from a key. Keep disabled if uncertain. [Google deprecations](https://ai.google.dev/gemini-api/docs/deprecations) lists automatic routing from the requested `gemini-2.5-flash` identifier to Gemini 3.5 Flash-Lite. Check [current pricing](https://ai.google.dev/gemini-api/docs/pricing) before any use. There is one generation attempt per changed approved document, with no alternate model, grounding or paid fallback configured by this project.

Review the [unpaid-service data terms](https://ai.google.dev/gemini-api/terms) including potential human review and model improvement. Only approve public releases with explicit rights for third-party processing and no sensitive, confidential or personal information. Review the full PDF including embedded material. For a non-official source, use a dedicated source entry with the exact public URL and config below. Replace both placeholders after review.

~~~json
{"parser":"gemini","approved_by":"reviewer","approved_sha256":"lowercase SHA-256 of exact response bytes"}
~~~

Changed bytes require new approval. PDFs use inline bytes. HTML uses article or main text and plain text is also accepted. Model output cannot set the URL, review tier, correction flag or action. Valid proposals go to PROVISIONAL even on an approved polling firm. Malformed output and conflicting evidence fail closed. Compare each number with the release and check duplicates before any manual decision. The published site and simulations must continue to use verified evidence only.
