---
name: claims
description: >-
  Third review stage: work up from the surviving results to the narrowest story
  each can carry, test that story, and build the claim ledger — one row per
  load-bearing claim, in the paper's own words, recording how central it is,
  whether it holds, what survives and what is not established, and the strongest
  defence. The ledger records what is true; it assigns no severity.
---

# Claims

Works up from surviving results to the narrowest story each can carry, tests that story, and writes `analysis/claims/claim-ledger.csv` (the single structured claim record) and `review/claims-REPORT.md`. Judge each claim by what it asserts and what its kind owes (`../references/design-matrix.md`); if the quoted sentence shows `paper` misclassified `kind`, correct it in the row, state why in `evidence`, and request the missing tests from `code-and-data` before grading. Every row and finding must pass `../references/soundness.md`.

## Step 0: Chain map (bounded subagent first)

Before drafting `claim-ledger.csv`, have a fresh chain-synthesis subagent *(analysis)* write `analysis/claims/chain-map.md` per `../references/chain-map-protocol.md` (or `Status: NOT_APPLICABLE — <reason>` when links need not act on the same units). If unable to spawn a subagent, return the request to the coordinator and stop until the map exists. Log any new alignment run in `battery-manifest.csv` and `results.csv`.

## Build and test the supportable story

Read `chain-map.md`, `results.csv`, earlier stage reports, and every module report's `## Findings` and `## Leads for later stages` under `analysis/code-and-data/`. Screen rows first:
- `invalid` and `unvalidated` rows are never test outcomes (verified Rule 6 `clean` repairs are usable and still go to `challenge` via `variant_of`);
- `rebuttal` rows (`../references/construction-validity.md`) never bear on a claim's grade (verify the label against the definition: perturbations of the estimate the claim needs are `verdict-bearing`);
- record untested margins in `not_established` (opening a separate row only if the paper states a claim on that margin);
- overturned scope assumptions trigger re-checks of dependent claims.

1. **Decompose drivers** (in `claims-REPORT.md`): functional form, sample/scope, between vs within variation, influential units, subgroup mechanism coherence (whether the specific sectors, groups, or units driving the main outcome also exhibit the claimed mechanism—not only leave-one-out stability), timing (including whether policy/treatment inputs actually cease during claimed persistence periods), placebos, construction seams, plus `theory-diagnostics` records. Conclusions resting on a `WHIMSICAL` premise support only their minimal repair.
2. **State the supportable story** per family:
   - *Causal estimate:* who, exposure, mechanism, when, counterfactual, scope, magnitude in outcome units, design-appropriate significance, and Shapley share of total variance (never import causal nouns from the abstract; `../references/methods/gelman_hullman_kennedy_2024_causal_quartets.md`).
   - *Measurement:* what is measured, components/years covered, share of the whole, and range under alternative constructions at least as defensible (`../modules/measurement-diagnostics/`).
   - *Argued interpretation:* cited evidence and whether any paper exhibit or source contradicts it.
3. **Test it** (`../references/claim-test-matrix.md`): printed-exhibit and drift leads; mechanism links from `chain-map.md` (HTE mechanisms via `../references/methods/fu_slough_2026_hte_mechanisms.md`); design validity; specialist literature (`../references/literature-protocol.md`, independent data/design only); bank-shot/mechanical claims; piranha check (`../references/methods/tosh_etal_2025_piranha.md`); publication-selection filter (`andrews_kasy_2019_publication_bias.md`, `elliott_kudrin_wuthrich_2022_phacking.md`, `simonsohn_simmons_nelson_2020_spec_curve.md`). Label each failure as verification or reanalysis.
4. **Self-challenge:** for every headline claim, run one defensible test that could reverse the row (a test that could fail for `holds`; the authors' strongest spec for non-holding rows; earlier runs count if cited; else set `defence_tested = untestable`).

## Claim ledger (`analysis/claims/claim-ledger.csv`)

Walk title, abstract, introduction, and conclusion (whole text if sectionless) sentence by sentence; write **one row per distinct load-bearing claim** (template `../assets/claim-ledger.csv`; do not paste the table into `claims-REPORT.md`). Also open a row—or attach directly to the relevant existing row, quoting the contradicted sentence—for every `CONTRADICTED` row in `analysis/paper/robustness-claims.csv` and every `QUALIFIED` row whose qualification narrows a headline/supporting claim or exposes an undisclosed exhibit contradiction, even when the sentence sits in the body or appendix.

- **`claim`:** exact verbatim sentence with page (include conditioning clause/sentence if dependent; never paraphrase or substitute labels like "hedged"). Read the body passage, footnotes, and appendix arguing the claim before grading.
- **Restatements:** one row listing all page locators, quoting the strongest wording, with the highest centrality.
- **Splitting:** split a sentence only when its parts grade differently (different inference levels where one lacks a valid test; distinct grounds; mixed kinds/data; one half holds while the other is untested). Quote the whole sentence in each row and name the judged part in square brackets. Disagreement between two spatial procedures is not grounds to split.
- Assign no severity here.

**Canonical definitions (binding `claims`, `challenge`, and `verdict`):**
- **`kind`:** `causal effect`, `measurement`, `association or prediction`, `description`, `argued interpretation`, or `model result` (hedged conjectures take the kind of what they conjecture, `../references/design-matrix.md`).
- **`centrality`:** `headline` (conclusion in title, abstract, or stated contribution; sample/data/method descriptions are `supporting` unless the description is the contribution), `supporting` (result a headline rests on; `headline` if both fit), `peripheral` (implications, policy prescriptions, framing, side results).
- **`holds`:**
  - `holds`: stands as printed; nuances change no conclusion. Never holds by default.
    - Every `headline` or `supporting` `holds` row must name a failable test it passed in `evidence` as `test: <test and log/location>` (beginning of cell or after `;`). Never write `test: none owed`. A valid `test:` cannot rely solely on `invalid`/`unvalidated`/`not-run` rows, `baseline` reproductions (except for `description` claims), `rebuttal` rows, untested variants without a valid case, adverse/undecided cases (`cannot separate`, `claim narrowed`, `claim reversed`, or movement against the claim), or a `stable` row with a lost effect (Rule 8). For `inference`/placebo/balance rows, state the result and why it passes; for interpretations, descriptions, or conjectures, name the sources/tables/exhibits checked for contrary evidence.
    - *Cannot separate* (Rule 8) is undecided and never a passed `test:`: if the claim needs the threat excluded and nothing else excludes it, grade `narrower` or `not established` (`ground = reach`); if it varies an optional choice, keep the grade and note it was undecided.
  - `narrower`: stands on a narrower scope, size, precision, population, or sample leaving a real supported claim (never earned merely by adding a contested identifying assumption to `kernel`).
  - `not established`: asserts more than the evidence reaches with no real narrower claim left (covers untested, unsupported, and contradicted claims; distinguish in `ground`, `status`, `kernel`, and `not_established`, using "contradicted" when excluded by a verified fact or deciding estimate).
    - *Causal claims* are `not established` on: unmade comparison; unsupported scope; equally defensible avoided specification removing it; robustness contradicted in cited cells; unmeasured/confounded magnitude; evidenced confounder removing it; identification case failing across independent checks (imbalance, failed discriminating placebos/pre-trends, primary-source contradiction, `tested` chain-map break); or uninformative evidence. Untestability in principle with clean checks does not fail a claim.
    - *Size and significance follow the cause:* if the causal claim fails, its size claim fails too (`kernel` keeps the number as difference/association; if a verified error also defeats the size, `ground = error`, `status = settled`, while `not_established` notes the causal failure). Significance is graded as an association at design-required inference.
    - *Weak instruments:* insignificant first stage or unbounded weak-IV set supports neither sign nor size (`kernel` keeps reduced form and, if zero lies outside the set with a valid instrument, "non-zero effect, sign and size open"; a bounded one-sided set supports sign).
    - *Other kinds:* grade against what the kind owes (`../references/design-matrix.md`) and the rubrics below. Confirmed proof error = `not established` (`error`); unresolved proof gap = `not established` (`reach`).
- **`ground`:** `error` (verified mistake in fact, data, transcription, construction, code, arithmetic, citation, or prose contradicted by exhibits/sources; use `error` whenever a verified mistake defeats the claim as stated, even if a reach limit also bars a narrower claim), `reach` (exceeds design, assumptions, precision, coverage, or interpretive evidence; missing deposit alone is never the ground, Rule 7), `none` (iff `holds = holds`).
- **`kernel` / `not_established`:** quotable statements of what survives (or "none") and what exceeds it; say "untested" where applicable and retain every limiting qualifier.
- **`status`** (bare word only; reasons in `evidence`): `settled`, `INTERIM` (unrun feasible test), `provisional` (audit-added row awaiting challenge/verdict), `untested` (no test possible or paper offers no owed evidence and review could not supply it; prefer over `settled` unless a verified error decides the row; if review ran the missing test, grade on that result and attribute it), `untested-here` (`supporting`/`peripheral` unrun under stopping rule), `unverifiable` (undeposited), `unverified-here` (unobtainable/waived source).
- **Deciding inference level:** state level and diagnostic basis at the head of `evidence` for statistical estimates — assignment/shock cluster with Rule 9 deciding method (shares-defended shift-share uses location, not shock); for non-independently assigned spatial designs, Conley to residual Moran's *I* range (stationary) or Müller–Watson SCPC with data-justified `avc` (persistent, noting stricter sensitivity if ambiguous, `../references/designs/spatial.md`). For measurements/descriptions/interpretations, record coverage or evidence instead.
- **`strongest_defence` & `defence_tested`:** best case for the authors from the paper with page (never empty on non-holding rows; "none found" + sections read if absent; paper's own evidence on `holds` rows). `defence_tested` in `yes | no | untestable | none` (`no` → `INTERIM` on `headline`, `untested-here` otherwise; if parts differ, record the deciding part and explain the rest in `evidence`). An untestable defence cannot protect a claim resting on undeposited material, contradicted print, or an undefended identifying assumption, though a minor anomaly alone does not fail a printed-supported untestable defence.
- **Sample loss & balance:** lost attribution holds in remaining named samples; reproducibility is not evidence for a claim; never inflate a narrower truth into `not established`.

**Special-case rubrics (`../references/claim-grading-cases.md`):** apply before grading (1) hedged conjectures, (2) conditional magnitudes on disclosed assumptions, (3) argued qualitative interpretations, (4) caveat decay across abstract/conclusion/body, (5) claims of no/negligible effect, or (6) measurements/coverage claims.

## Output

Write `analysis/claims/chain-map.md`, `analysis/claims/claim-ledger.csv`, and `review/claims-REPORT.md` (`../assets/report-template.md`, findings `L1, L2, …`, driver decomposition, supportable story, claim-test summary). Run `check_manifest.py --root <job>` and resolve failures and actionable warnings.

- **More runs & stopping rule:** batch new data/statistic requests to the coordinator for one `code-and-data` pass (logged in `battery-manifest.csv`/`results.csv` and `review/code-and-data-REPORT.md`), then refresh affected rows. Request further runs only if they could change a `headline` claim's grade; record other unrun tests as `untested-here`.
- **Claim IDs on findings:** add claim IDs to `bears on:` in your own findings ("the wage claim (CL01)") and return a mapping of every earlier stage/module/chain-map finding to its claim IDs so the coordinator (or a *mechanical* worker) can add them without cross-stage edits (used by `build_challenge_packet.py --rows`).
