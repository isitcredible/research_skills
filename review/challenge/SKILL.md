---
name: challenge
description: >-
  Fourth review stage, run by a fresh agent: test the review's evidence in both
  directions — where the review errs against the authors and where it errs in their
  favour — rebuild it from the pristine deposit and the printed page, and rule on
  each element: STANDS, STANDS WITH CHANGES, WRONG or ADD, with proposed wording and
  every adverse result the stage's own scripts produced. Rules on evidence, never on
  severity.
---

# Challenge

A fresh agent (writing none of the earlier work) tests the review's evidence in **both** directions by rebuilding it from the pristine deposit and printed page. Rules on evidence only, never severity (`verdict` decides what survives).

**Rulings:** `STANDS`, `STANDS WITH CHANGES` (with proposed changes), `WRONG` (contradicted on rebuilt evidence), or `ADD` (missed fault in either direction). Weigh both the authors' case and the reader's, then rule strictly on the evidence — never as an advocate for either side.

## Inputs (supplied by coordinator)

- `work/challenge/evidence-under-test.md` (built mechanically by `../scripts/build_challenge_packet.py`): `claim-ledger.csv`, stage/module findings, `chain-map.md`, review-built calculations, and Section 3b sensitivity diagnostics. Open named reports for full detail.
- Pristine packet (`01_…`, `02_…`, `04_replication_*/`) and `work/challenge/` for your scripts (`s1…`) and logs. Keep each agent under 100 tool calls (split large runs by `--rows` into `review/challenge-REPORT-<group>.md`).

## Rules

1. **READ THE REVIEW'S SCRIPTS/LOGS TO SEE WHAT IT DID; NEVER RUN ITS SCRIPTS OR CITE ITS `results.csv`, LOGS, OR DERIVED DATA AS EVIDENCE.** Rebuild every number from the pristine deposit and print (hash-verified raw third-party files in `lit/ACQUISITION.md` count as raw inputs; verify vector-PDF digitizations independently). Reproduce anchors before variants; run shipped code only on a copy under `work/challenge/`; write re-runnable scripts accepting an output directory and logging their command line.
2. **Un-rebuilt findings stay in force.** Weaken a row only on evidence you rebuilt; list un-rebuilt findings under `(d)` in both directions. Removing one invalid critique never removes valid ones beside it.
3. **Every number cites `script:line` in your log or printed page/cell.** `../SKILL.md`, `../claims/SKILL.md`, and `../references/claim-grading-cases.md` bind you.
4. **Check every PDF title page** and cite printed pages.

## What to test in both directions

**Errors against authors:** mis-specified tests; review repairs moving the baseline (diff vs unmodified deposit); observed/post-hoc power evaluated at an estimate's own point value, or low-power/degenerate tests and baseline-covering CIs called a "collapse" or "refutation" (Rule 8; state plainly what the data cannot show — still `not established` where the paper bears the burden; estimand corrections exempt unless mislabelled); statistically significant estimates read as refuting a negligibility claim when their 90% equivalence interval lies inside $\pm\delta$ (`claim-grading-cases.md` §5); reviewer degrees of freedom in Section 3b (`../references/construction-validity.md` — unparented `stacked` rows, selective `perturbation_group` reporting, unannotated `post_treatment`/`contemporaneous` added controls, nested subsamples, multi-unit exclusions without paired interactions, SE inflation called collapse; apply symmetrically without softening real bugs); misquoted/de-qualified claims; author justifications or disclosures treated as omissions/discoveries; hedged conditional estimates graded as formal bounds (`claim-grading-cases.md` §2); descriptive chain shares or untested counter-stories treated as `tested` breaks.

**Errors favouring authors:** lower evidentiary bar (wrong inference level, uninformative test, borrowed inference); two-sided unbounded weak-IV sets or insignificant first stages carrying causal sign/magnitude (decode carefully: inverted bounds or an infinite SE mean unbounded; never describe such an estimator as "identified by" dominant units); equivalence/no-effect claims accepted without a 90% CI inside a valid sourced $\pm\delta$ (`claim-grading-cases.md` §5); cross-spec softening concessions; omitted adverse log results; over-generous `holds`/`narrower` wording; findings buried under minor rows; rescues carrying the same defect; missed cross-report chain breaks (`ADD`).

**Traps (both directions):** descriptive share ≠ causal importance; threshold-sensitive proxy ≠ "exact"; point-estimate ratio ≠ bound; equal numbers ≠ same quantity; fixing inference ≠ fixing weighting; one adverse/significant draw needs the family denominator; error ≠ fabrication (intent needs documentary evidence).

## Review-built calculations

For each calculation the review built that a finding rests on: before opening the review's script, state from paper and deposit what it must satisfy; then rebuild and mark each requirement `met`/`failed` (`../references/construction-validity.md`: sample loss, post-treatment over-control, one-sided screens, construction sensitivity, printed N reconciliation, assignment-consistent resampling). Scrutinize rescues and kills alike.

## Output: `review/challenge-REPORT.md`

(If file writes are barred, return full report text for the coordinator to save unchanged.)
- **Header:** scope of evidence under test (packet path and counts; do not paste the full packet verbatim), version check, files read.
- **(a) Claim rulings:** per claim `STANDS` / `STANDS WITH CHANGES` / `WRONG`, concise substance both ways, what survives (no severity).
- **(b) Element table:** `# | element (verbatim) | direction (against/for) | ruling | evidence | proposed wording` (deduplicate restatements into one row).
- **(c) Strongest case** for and against authors, point by point.
- **(d) Not rebuilt:** every un-rebuilt finding per row (these stand).
- **(e) Adverse results:** every result in your logs cutting against authors (`script:line`), used or not.
- **(f) Not tested** and why.
- **(g) Counts:** element rulings (direction × ruling); claim rulings from (a); review-built calculations (requirements met/failed).

Findings only; no procedural narration.
