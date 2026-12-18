# Administration

## Sign in and check activity

Open /admin on the configured HTTPS host. Use the authorised operator name and long random password in the browser's authentication prompt. The server checks the origin and a custom header on writes. Unconfigured credentials deny access. Use a dedicated private session, close all its windows after use and rotate the password if exposed. Keep administrator passwords, URLs containing secrets and uploaded evidence out of issue reports.

Start in **Activity**. Check the latest scheduled outcome, enabled source count, jobs and audit log. Record job IDs. Refresh after the runner completes. A queued job still needs a private runner. A completed intake job can still contain quarantined or provisional records. Read the outcome counts.

With ENABLE_PIPELINE enabled, the default-branch **NSW Assembly pipeline** workflow processes up to ten pending jobs per run. Use Actions → Run workflow for an immediate queue check. Manual dispatch skips scheduled publication. Alternatively, an authorised runner with the pipeline DATABASE_URL can run `python -m pipeline.admin` from the installed environment. Avoid running competing workers. For connection and delivery settings see [deployment](deployment.md).

## Manage sources

1. In **Sources**, review discovery leads as untrusted suggestions. Check the organisation, terms, robots rules, access limits, scope and transcription rights.
2. Select an existing source or add a name and category. Keep unsupported sources disabled for automation. Use MANUAL_UPLOAD for authorised files and BLOCKED for prohibited intake. A registered name alone does not install an adapter.
3. For a supported source, enter the reviewed direct public HTTPS address and minimum interval in seconds. The address appears on the public site. Never include tokens. Use the [adapter configuration guide](pipeline.md#operator-configuration) for selectors and field maps. Only set approved_by after authorising the exact parser and endpoint.
4. Save and check Activity. For automatic access use VERIFIED with PUBLIC_WEB or PUBLIC_FILE and explicitly enable collection. Disable the source if a layout or permission changes. Retain its provenance.

## Submit and review polls

In **Intake**, select the original polling firm. Review the original evidence before using **Queue poll**. A complete manual transcription may become VERIFIED under your identity. Supply a public citation, fieldwork dates, publication time with offset, sample size, mode, population and questionnaire. Enter numeric percentage points in the estimates JSON. Use null for unknown responses. Include district for local polls. Keep the same wave_id when correcting a poll that originally supplied one and set correction to true. Do not mark conflicting reports as corrections without evidence.

For **Queue file**, use a permitted CSV, XLSX or text PDF up to 2 MiB. Upload one firm at a time and at most 500 releases. CSV must be UTF-8. XLSX must have one sheet, at most 100 columns, no macros, formulas or error cells. Store timestamps with offsets as text. Use named columns such as the following, with additional responses matching the actual disclosure.

```csv
scope,house,url,field_start,field_end,published_at,sample_size,mode,population,questionnaire,primary.Labor,primary.Coalition,primary.Others
```

Use NSW_STATE and ASSEMBLY. Map other headings through the source's field_map. PDFs require one labelled disclosure with a field name, colon and value per line. Scans require authorised transcription. The worker removes the original file or poll payload after processing. Keep permitted originals privately with their hashes.

In **Review**, compare the latest revision, fieldwork, source, contest, sample and estimates against the original. Stored shares appear as fractions. Leave uncertain disclosures PROVISIONAL, quarantine anomalies and exclude ineligible surveys. Verification requires complete evidence. Record the rationale for each decision. A rejected retrieval without a poll ID needs a corrected submission or a repaired adapter. It cannot be promoted directly. For a duplicate, confirm the original wave and contest, choose EXCLUDED on the duplicate and supply the different verified canonical poll ID. This preserves both histories.

## Preview, publish and restore

1. Confirm a reviewed active snapshot with all 93 seats and eligible statewide polls. Follow the [model guide](statistical-engine.md). If you need to control publication during review, pause scheduled updates under **Settings** before changing inputs.
2. In **Forecasts**, choose **Queue forecast preview**. After processing, refresh and compare the new draft's cut-off, draw count and outcome probabilities with the previous publication. Check the associated job and input changes. Recompute if evidence or model settings changed.
3. Select **Publish preview** only for the approved draft, provide a reason and confirm. Check the public overview, electorate pages, forecast history and audit event. A stale or incomplete draft needs a fresh preview.
4. To reverse a bad release, pause scheduled updates, identify the last valid published election-day ID and select **Restore forecast**. Give the reason and confirm. Check the active polling average, nowcast and election-day forecast against the chosen batch. The later release remains in history. The next autonomous publication supersedes the restoration. Correct evidence separately and resume once reviewed.

## Settings and recovery

**Settings** can pause the Sydney schedule. Scheduled publication and the manual job queue are independent. To stop the runner entirely, disable the workflow and inspect any in-flight job. Email also requires server configuration. Set the probability movement threshold in percentage points. The [schedule](pipeline.md#timing-and-safeguards) and recipient secrets live outside the console.

Model overrides use JSON. Use draws between 50,000 and 200,000, a non-negative integer seed and half_life in days. house_bias maps firm names to response groups and additive fractions. mode_precision maps survey modes to positive multipliers. Only use reviewed, reproducible adjustments. Save the previous settings and validate a new preview before resuming. Empty overrides leave snapshot parameters in effect.

In **Activity**, download the private JSON backup. It contains votes table rows and sequence state, including sensitive queued data. Store it encrypted, verify that the download parses completely and compare table counts. Maintain a separate database dump for disaster recovery. Forecast restoration changes the active batch and does not restore deleted infrastructure. See [the recovery procedure](deployment.md#4-archive-and-recover).
