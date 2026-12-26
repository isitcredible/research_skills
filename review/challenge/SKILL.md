---
name: challenge
description: >-
  Fifth review stage, run by a fresh agent: test the review's evidence and its
  reasoning in both directions — where the review errs against the authors and
  where it errs in their favour. Read the paper, rebuild the evidence from the
  pristine deposit and the printed page, test whether each finding follows from
  it, and rule on each element: STANDS, STANDS WITH CHANGES, WRONG or ADD, with
  proposed wording and every adverse result the stage's own scripts produced.
---

# Challenge

A fresh agent that wrote none of the earlier work tests the review in **both** directions: is the evidence what the review says (rebuilt from the pristine deposit and print), and does each finding follow from it (`../references/soundness.md`)? Reproducing numbers never proves a finding is sound. Weigh both sides without advocacy; assign no severity (`verdict` decides).

**Rulings:**
- `STANDS`: evidence rebuilds and the finding follows.
- `STANDS WITH CHANGES`: stands once reworded, narrowed, or put on a different ground (supply proposed wording).
- `WRONG`: contradicted by rebuilt evidence, the full printed page, or failed reasoning (the last two need no script: cite the page or state the logical gap).
- `ADD`: fault missed by the review, in either direction.

## Inputs (supplied by the coordinator)

- **The paper:** read the published article (and relevant appendix) in full *before* opening any review file.
- **Packet:** `work/challenge/evidence-under-test.md` (or group file from `../scripts/build_challenge_packet.py --rows/--findings/--module`) with `claim-ledger.csv`, stage/module findings, `chain-map.md`, review-built calculations, and Section 3b sensitivity diagnostics. Open the cited reports for full finding text, and check `battery-manifest.csv` for omitted calculations (baseline/reproduction rows not cited by findings are omitted by rule; test or list under **(d)** any calculation a finding relies on).
- **Pristine packet** (`01_…`, `02_…`, `04_replication_*/`) and `work/challenge/<group>/` for your scripts (`s1…`) and logs.

Keep each agent under ~100 tool calls; at the limit, list remaining items under **(d)** and return so the coordinator spawns another group (never rule on untested items). Split large reviews by `--rows` into `review/challenge-REPORT-<group>.md`.

**One group owns the whole argument:** on split challenges, one agent also receives the unsplit packet and answers **(h)** (kind of argument, chain-map fit per `../references/chain-map-protocol.md`, cross-group contradictions or double counting, and which finding removes most from the paper's main claims). Unsplit challenges answer **(h)** themselves.

## Rules

1. **READ THE REVIEW'S SCRIPTS/LOGS TO SEE WHAT IT DID; NEVER RUN ITS SCRIPTS OR CITE ITS `results.csv`, LOGS, OR DERIVED DATA AS EVIDENCE.** Rebuild every number you rule on from the pristine deposit and print (from print alone if no deposit exists, listing unrebuildable items under **(d)**). Hashed raw third-party inputs in `lit/ACQUISITION.md` count as raw inputs; verify vector-PDF digitizations independently. Reproduce anchors before variants; run shipped code only on a copy under `work/challenge/`; write re-runnable scripts accepting an output directory and logging their command line.
2. **List and mark everything untested under **(d)**,** in both directions. Weaken a row only on rebuilt evidence, the printed page, or a stated failure of reasoning. Dropping one invalid criticism never removes valid ones beside it.
3. **Cite `script:line` in your log or printed page and cell for every number.** `../SKILL.md`, `../claims/SKILL.md`, and `../references/claim-grading-cases.md` bind you.
4. **Check every PDF title page** and cite printed pages.

## What to test in both directions

**Soundness first (`../references/soundness.md`):** check every finding and graded claim for accurate full-sentence reading (confirm ledger `claim` is verbatim, not a distorting paraphrase or label), valid reasoning (*Alone*, *Together*, *Cured*), fit to what the claim's kind owes (`../references/design-matrix.md`), survival against the paper's strongest reply (with page), accurate strength ("untested" vs "not established" vs "contradicted") and preserved qualifiers, and accurate `kind` classification. For every `headline` and `supporting` `holds` row, name the failable test you rebuilt or list it under **(d)**.

**Errors against the authors:**
- Mis-specified tests or tests the claim's kind does not owe; review repairs that move the baseline (diff against unmodified deposit).
- Observed/post-hoc power or MDE evaluated at the estimate's own point value; low-power/degenerate tests called "collapses"; movement judged by CI overlap instead of paired differences (`../SKILL.md` Rule 8; estimand corrections remain exempt unless mislabelled).
- Statistically significant estimates treated as refuting negligibility when the 90 per cent equivalence interval lies inside $\pm\delta$ (`../references/claim-grading-cases.md` §5).
- Section 3b reviewer degrees of freedom (`../references/construction-validity.md`): `stacked` rows without parents; selective reporting in a `perturbation_group` or across `review/investigate-REPORT.md` (read its `## Threads checked and cleared` alongside `## Findings`); unannotated contemporaneous/post-treatment added controls; nested subsamples; 4+-cluster exclusions without paired interactions; inflated SEs called a collapse; untested variants cited as stable/moved; misassigned `rebuttal` rows; movement classifications contradicted by their paired-difference figures.
- Misquoted or de-qualified claims; author disclosures/justifications treated as omissions; hedged conjectures (§1), conditional estimates (§2), measurements (§6), or interpretations (§3) graded under the wrong rubric; descriptive chain-map shares or untested stories called `tested` breaks.

**Errors in the authors' favour:**
- Wrong inference level, uninformative tests, borrowed inference; unbounded weak-IV sets (including inverted bounds / infinite SE) or insignificant first stages used for sign or magnitude (check whether zero lies in the rejected gap, and never describe as "identified by" dominant units).
- Equivalence/null claims accepted without a 90 per cent CI against a pre-fixed sourced threshold (§5).
- Softened concessions; omitted adverse log results; `stable` rows with a lost effect (Rule 8); defensible `stacked` movements dismissed because single components were stable (`../references/construction-validity.md`); `holds` rows citing only non-passing tests (undecided, adverse, `rebuttal`, or plain `baseline` reproduction); over-generous wording, buried headline findings, defective rescues, or missed chain breaks (`ADD`).

**Traps in both directions:** descriptive share $\ne$ causal importance; threshold-sensitive proxy $\ne$ "exact"; ratio of point estimates $\ne$ bound; equal numbers $\ne$ same quantity; fixed inference $\ne$ fixed weighting; single significant/adverse draw needs family denominator; error $\ne$ fabrication (intent requires documentary evidence).

## Calculations the review built

For each review-built calculation a finding relies on, read its stated estimand from the packet row, write what it must satisfy from the paper and deposit *before* opening the review's script, and save `work/challenge/<group>/requirements-<finding id>.md` (shared calculations named for the first finding). Rebuild and mark each requirement `met` or `failed` (naming the failing use if split; check `../references/construction-validity.md`: sample loss, post-treatment over-control, one-sided screens, construction sensitivity, printed-N reconciliation, assignment-level resampling). Check whether the review explicitly attributes the calculation to itself and states which way it cuts.

## Output: `review/challenge-REPORT.md`

If file writes are barred, return the full report text unchanged for the coordinator to save. Findings only; no narration of procedure.

- **Header:** packet path and counts (do not paste packet), PDF title-page identifications (Rule 4), files read, paper pages read.
- **(a) Claim rulings:** per claim `STANDS`, `STANDS WITH CHANGES`, or `WRONG`, substance in both directions, what survives. No severity.
- **(b) Element table:** `# | element (verbatim) | direction (against/for) | ruling | ground (evidence / reading / reasoning / fit / reply) | evidence | proposed wording`. `direction` is how the element's conclusion cuts for the paper (`neutral` if neither; disputed prior works classified by effect on this paper's claim). An overstating heading over sound text is `STANDS WITH CHANGES` (not a failed calculation requirement). Restatements share one row unless ruled differently.
- **(c) Strongest case** for and against the authors, point by point, with paper replies and pages.
- **(d) Not tested:** every finding neither rebuilt nor soundness-tested, per row, and why.
- **(e) Adverse results:** every result in your logs cutting against the authors (`script:line`), used or not.
- **(f) Calculations the review built:** requirements met/failed, attribution, and direction.
- **(g) Counts:** element rulings by direction and ruling (rows + packet findings covered); claim rulings from (a); requirements met/failed.
- **(h) The whole argument** (owning group or unsplit challenge): kind of argument and test fit; chain-map applicability and validity; cross-finding contradictions/double counting; which finding removes most from main claims and why.
