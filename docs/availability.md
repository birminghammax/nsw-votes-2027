# One Nation candidate availability

Private sensitivity study using the 18 December research snapshot. No nomination or election holdout was opened. The code is separate from the frozen forecast and publication pipeline.

## What changed

Previously the simulator added a statewide swing to local starting shares and normalised each district separately. The model had applied the same swing to a different starting distribution.

The experiment treats the polling question as a hypothetical choice among all parties. This assumption needs checking for each poll. The [DemosAU November questionnaire, page 2](https://demosau.com/wp-content/uploads/2026/11/DemosAU_NSW_Poll_November_2026_Methodology_Statement.pdf) lists One Nation as an option. It provides no direct estimate of how those voters would respond to a missing local candidate.

1. Recreate the five verified independent returns from Pass 4c. Match the six bloc means for every district against the universal-entry Pass 4d audit before making adjustments.
2. For each draw, use iterative proportional fitting to match the five simulated statewide shares with 2023 district formal vote weights. Keep each district total at one. Preserve structural zeros and the local split within each group. Independents and others share one statewide target.
3. Apply the original four candidate masks. When One Nation is absent, distribute its initial support proportionally among remaining candidates and recount using optional preferential voting. This is a behavioural assumption. Preference transfers after elimination cannot identify a voter's first choice on a different ballot.
4. Repeat the count assigning all displaced support to Labor or all to the Coalition. These are deliberately extreme sensitivity tests. They are neither probabilities of voter behaviour nor confidence bounds.

**Decision:** Keep these conditional. Do not average the four fields or force the statewide target onto districts with candidates. Obtain ballot-specific polling or follow-up questions about alternative first choices. Validate concentration and substitution separately before considering promotion. The three historical performance criteria and prospective requirements in the [frozen protocol](pass4-protocol.md) remain in force.

## Reproduction

From the project root run `.venv/Scripts/python -B engine/audit_availability.py` with the original local Pass 4b, 4c and 4d archives. Seed 4713 and 50,000 paired draws are inherited from the checked inputs. The script checks the archived source hashes, keeps inputs untouched, and writes a content-checked result under the ignored `.local-data/availability` folder. The result SHA-256 is `c7bf9952a2a81b162adf704a722015d3941fe887f0de8e05381220688e48bc25`.
