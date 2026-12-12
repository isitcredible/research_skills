---
name: audit-review
description: "Mechanical audit-and-fix pass over a completed `review` run: checks that every stage ran and every printed equation, table, figure, claim, and script was covered, and that numbers re-run, match print, and trace to logs. Rates no claim; a correction a verdict rests on goes back to the review. Use after a review, to add new evidence to a finished review, or to bring an old run up to the current spec."
metadata:
  version: "0.9.12"
---

# Audit a review

**What this does.** It checks a finished `review` run for two things: that nothing was left out, and that every number, quotation, and page in it is right. It fixes what is wrong in the review's own files. It decides nothing about what the evidence establishes. When a correction could change that, it sends the question back to the review's verdict stage.

**What you give it.** A review folder with `SYNTHESIS.md` and the stage reports.

**What you get back.**
- The review's own files, corrected so that they read as if right first time.
- `CHANGELOG.md`: the corrections, old → new. It is the only file that records what changed.
- `HANDOFF.md`: the evidence the digest may cite.

The audit's scripts and logs go under `work/audit/`. The audit writes no report about itself.

**What you will be told.** Whether the audit changed what the review concludes, what it could not check, and whether the review is ready for a digest. This follows `../review/references/reporting-to-the-operator.md`.

The only new files the audit writes outside `work/audit/` are:
- `CHANGELOG.md`;
- `coverage.csv` (generated) and `coverage-na.csv` (your not-applicable rulings);
- `spec-drift.csv` (generated, with your dispositions);
- `inference-superseded.csv`, where scripts are declared superseded;
- `HANDOFF.md` and the generated `HANDOFF.manifest.json`.

Corrected text names things in words, never by a bare section number or ID (the `review` skill's Rule 10). That applies across the corrected reports, `CHANGELOG.md`'s open items, and every message to the operator.

Before starting, check for updates as described in the `review` skill's `references/coordinator-protocol.md`.

## Ground rules

- **Nothing is verified until this audit has checked it.** The run's logs, manifest, and `SYNTHESIS.md` are what you are checking, not evidence that they are right. Check them against the printed page, the script, or the log.
- **Re-running proves only that a script reproduces.** It does not show that the print is right, that the log row is the right one, that the inference is valid, or that a construction is sound. A bug in a calculation the review built reproduces every time.
- **A fix produces evidence.** Never edit a report to say a check passed.
- **Decide whose error a failure is.** A failure is either the review's error, which you fix, or correct work showing the *paper* fails, which you keep. Never fix away a true finding. Your own repairs get the same checks.
- **Audit against the right version of the skills.** That is the `review` version recorded in `00_INTAKE.md` (`Suite version:`).
  - For a run in use: audit against the current skill, and `check_spec_drift.py` lists the newer requirements.
  - For a run frozen for a corpus or release test: audit against its tagged snapshot, unless the operator asks to upgrade it.
  - Record the audited `metadata.version` in `CHANGELOG.md`.
  - For runs older than v0.8, follow `references/legacy-migration.md`.
- **Route agents by kind** (`references/coordinator-protocol.md`, *Agents and cost*). Every audit check is *mechanical*, except a verdict re-run (*verdict*) and any missing stage or module rebuilt in step 1 (*analysis* or *verdict*). Name the kind and set its model on every dispatch.
  - The coordinator stays thin. It holds this skill, `PROGRESS.md`, `CHANGELOG.md`, the check results, and the workers' reports.
  - Re-runs, print and row checks, re-reading claims, instance hunts, and scripts go to workers.
  - Any mismatch a worker reports is confirmed against the source by a second worker (on the stronger model where the routing splits them), never by the coordinator opening the page or log itself.
- **Back up with git, never with copies.** Commit the review's own files before editing (`git init` locally if needed, keeping licensed data, packet PDFs, and deposits gitignored).
- **Re-run in place and read the drift with `git diff`.** Where logs live in a gitignored folder, archive or copy the prior logs before re-running (or re-run in a clean `git archive` copy) so drift is diffed directly. Never re-run in place a script that appends to a shared ledger. Run it in a copy, or rebuild the ledger from its builder script, and say which. Use the copy when later stages appended rows the builder does not make: a rebuild would drop them.
- **Run unattended.** Settle every pause by rule, keep the evidence, log the call, and continue. If another session's live process is bound to the review, the audit is `INTERIM` (not `BLOCKED`): audit what exists and defer the rest. Processes this audit starts itself do not count (an orphaned process from a dead or rate-limited worker with no log progress may be classified as hung and stopped). Run long ones in the background and collect them before the handoff, or report the measured runtime and the command that completes them.

## 1. Completeness: was everything covered?

Each gap is fixed by doing the missing work (deriving the row, running the check), never by noting it.

- **Stages.** Confirm that the four stage reports and `SYNTHESIS.md` exist, with their required sections and substantive artifacts:
  - `paper`: the drift table and the robustness-claims ledger.
  - `code-and-data`: the formula map, feasibility matrix, construction ledger, battery manifest, `results.csv`, `source-coverage.csv`, `data-findings.csv`, the module-dispatch walk, and a report for every fired module.
  - `claims`: the chain map (`analysis/claims/chain-map.md`, or its `NOT_APPLICABLE` stub), the driver matrix, and the claim ledger with `centrality`, `holds`, and `ground`.
  - `challenge`: two-sided reports covering every claim row, stage finding, the chain map, and every calculation the review built, chain-alignment checks included, with counts. Run it now if it is missing.
  - `verdict`: a `SYNTHESIS.md` that starts from the challenged chain assessment where there is one, with design-level findings, the estimator table, counts, and grades written back to `claim-ledger.csv`.
- **The review's own consistency checks.**
  - Run `python3 <review skill>/scripts/check_manifest.py --root <job>`. It checks the battery manifest, the chain map, the three-way agreement of `claim-ledger.csv`, the synthesis table, and the header, and that the synthesis and the handoff agree on whether the run is finished. See `--help`.
  - Run `python3 <review skill>/scripts/check_inference.py --root <job>`. Its checks and the traps behind them are in `--help` and the `review` skill's `references/construction-validity.md`.
  - Fix every inference failure by running the valid estimator and restating the affected claim rows. Never tag a call as robustness just to clear the check.
  - Historical scripts recomputed by a new battery may be listed in `inference-superseded.csv` (`path,reason,replaced_by`). Once listed, no report may cite their output as primary inference.
- **Newer requirements.** Run `python3 <audit-review skill>/scripts/check_spec_drift.py --root <job> --write`, adding `--run-date YYYY-MM-DD` if `00_INTAKE.md` has no `Run started:`. Complete each pending requirement (`done: <artifact path>`) or rule it out (`na: <reason>`). A requirement that this audit itself carries out at a later step (its handoff, say) is `na: carried out at the <step>`, and that step must then do it. Re-run without `--write` until it exits 0.
- **The printed paper and the deposit.** Run `python3 <audit-review skill>/scripts/check_coverage.py --root <job>`; `--help` lists its checks.
  - Remedy each failure in one of three ways: derive the row; record the check as blocked, with evidence; or enter a reasoned ruling or an operator waiver in `coverage-na.csv` (`ref,reason`). An infeasibility warning is not a coverage row: record your ruling on whether its evidence suffices in `work/audit/`, not in `coverage-na.csv`.
  - Two things the script cannot do. Check untagged display equations against the formula map by hand. Confirm that each table or figure it warns is carried only in prose actually has a ledger row.
- **Challenge additions and corrections.** Apply every `ADD`, `WRONG`, or `STANDS WITH CHANGES` ruling from the challenge that corrects a stage ledger (a wrong value still sitting in `results.csv` or a stage report, say) as an item in step 3; no earlier stage edits the ledgers after the challenge.
- **Claims.** A worker re-reads the abstract, introduction, and conclusion in the printed article (or, where it has none of these, every section). Every distinct load-bearing claim maps to a claim-ledger row. A restatement adds its page to the existing row (keeping the strongest wording and the highest centrality); it does not get a row of its own. Add any claim genuinely missing.
- **Gaps.** Everything marked `BLOCKED`, `NOT_RUN`, infeasible, or "not in the deposit" carries concrete evidence: the exact file, the command and its error, or a `listing:` path. Run any feasible gap that bears on a verdict now. A diagnosis without an attempt is a failure.
- **Version.** The critique rests on the published article, unless a working paper is the version of record. Rows about version drift are exempt. A finding that uses a working paper's number in place of the published one is void.

## 2. Mechanical errors: do the reports match the scripts, the logs, and the print?

Work through the findings that matter most first. Worked examples of failures are in `references/audit-cases.md`. Whether a test could count, and whether a calculation the review built is valid, belong to the `challenge` stage, not here.

a. **Re-run** the scripts the findings rest on. Any error or differing number is a failure; widen the re-run when something does not match.

b. **Check the print.**
   - Check every number, quotation, and page attributed to the paper against the printed article, never against the review's own output.
   - Check every "the paper's specification is X" against both the printed equation and the deposited code at `file:line`.
   - Before recording a mismatch between print, prose, and code, check it against the paper's own disclosures and errata.

c. **Check the row.** Confirm every reproduced number comes from the script and log row that computes *that claim's* quantity: same sample, estimator, and standard errors. Check the packaged-command traps in the `review` skill's `references/construction-validity.md` and `check_inference.py --help`, in particular:
   - a swallowed missing `boottest` p-value;
   - a clamped `rdrandinf` confidence-interval grid;
   - unit-root critical values applied to cointegration residuals instead of `urca:::.urcval`;
   - the CKK and Conley rules for fixed effects, projection, Bartlett weights, and boundaries;
   - Shapley or LMG shares divided by the outcome's total sum of squares (individual-level on cells), never by $R^2$, a nested or partial $R^2$, or $\eta^2$.

d. **Follow the consequences.**
   - Every logged anomaly says which claims it weakens or voids.
   - A failed shared input withdraws every finding built on it; a corrected one is re-run through every result family that uses it.
   - Filing a variant of the paper's documented method as `invalid`, instead of as a measured discrepancy, is the same failure.

e. **Trace every number** to a script and a log in the review folder.

f. **Check generalizations.** Run `python3 <audit-review skill>/scripts/check_generalizations.py --root <job>`. Check every universal or directional summary in `SYNTHESIS.md` ("every", "all", "none", "same direction") against its table or log. Make sure a claim about a directional pattern prints the full signed table beside it. A contradiction is a failure; record verified dispositions in `work/audit/generalizations.csv`.

g. **Check overclaiming verbs.** Run `python3 <audit-review skill>/scripts/check_overclaims.py --root <job>`.
   - It matters when `results.csv` flags sensitivity hazards on non-correction variants: a confidence interval covering the baseline, inflated standard errors, a wide-interval collapse of inference, a null only in a stacked variant, or partial survival across a `perturbation_group`.
   - Then check each flagged verb in `SYNTHESIS.md` ("collapses", "breaks", "refuted") against `results.csv`. Record dispositions in `work/audit/overclaims.csv` (`verified: <path>` or `na: <reason>`).
   - Rewording a verb that rests on a flagged hazard is a text correction; if it moves a claim row or the bottom line, it goes to the verdict stage.

## 3. The corrections list

`CHANGELOG.md` gets one item per failure: `file · location · old → new`, with the new text in final wording. Items are mechanical: a number, a quotation, a page, a path, a log row, or a missing artifact.

- **Mark each item.**
  - `EVIDENCE`: produce the number or artifact in this audit (confirm new `EVIDENCE` items after they are produced, just like any other worker mismatch).
  - `TEXT`: apply it in step 5.
  - Also mark `→ VERDICT` when an item could change a claim row's `holds` or kernel, a design-level finding, or the bottom line. Items that leave all of those alone are `TEXT` only, even in `SYNTHESIS.md`.
- **Order** items by consequence.
- **Instance hunt.** Every `TEXT` item carries one: grep every report and `SYNTHESIS.md` for the wrong number, name, or phrase. Leave verbatim quotations of tested evidence alone (challenge headers, for example), and log the exception.

**Open items are only what this audit cannot do:**
- a call only the operator can make;
- work blocked outside the review: undeposited code or data, software that cannot be installed, or a cited source still unobtainable after every acquisition route (recorded as `unverified-here`; a non-published copy alone has not exhausted the routes).

State the blocker, what was tried, and what would close it. Everything else is completeness work, done now and never listed as open: missing module reports or walk reasons, missing chain-map stubs, unclassified robustness claims, feasible unrun checks, missing stages. A call for the operator is recorded among the open items and put to them as a plain decision in the final message (`../review/references/reporting-to-the-operator.md`); they never see the changelog line itself.

## 4. Send claim-changing corrections to the verdict stage *(verdict)*

If any item is marked `→ VERDICT`:

1. Apply all `TEXT` items first (step 5), including those in `SYNTHESIS.md`.
2. Run the review's `verdict` stage once, fresh, scoped to the routed corrections. Its brief names the `→ VERDICT` items, their `CHANGELOG.md` entry, and the text fixes already applied to `SYNTHESIS.md` (see `verdict/SKILL.md`, "A re-run after an audit correction").

Further rules:
- Run it unscoped only when step 1 added missing stages or claim rows, and re-apply any text fixes its new text leaves out.
- A verdict re-run that cannot start in a fresh context leaves the audit `INTERIM`, with the routed items open: write `status: INTERIM  # no independent context` in `HANDOFF.md`, say so in `CHANGELOG.md`, and leave the replication word `OPEN`.
- Record the rows that moved, and why, in `CHANGELOG.md`.
- Corrected rows go straight to `verdict`, never back through `challenge`. Claim rows that step 1 found genuinely missing are drafted by `claims` (marked `provisional` until the verdict re-run) and tested once by `challenge`, with `check_inference.py` passing on the challenge add-on before the verdict re-run.
- Classify errata sent back from `review-digest` by step 3's own test (`TEXT` or `→ VERDICT`), not by their `finding-bearing` flag.

## 5. Apply

Apply every `TEXT` item, with its instance hunt. Never infer: anything outside the list that could change what a claim establishes is `→ VERDICT`. Write corrections into the files as if they had been right first time. No narration of the correction in the review's files.

## 6. Sweep

- **Grep for residue.** Search `SYNTHESIS.md` (except the verdict re-run's change log under `## Counts`), `CHANGELOG.md`'s open items, and your messages to the operator for:
  - draft residue ("previously stated", "was corrected", "the audit found", "on re-examination");
  - run history (re-run counts, which pages were opened);
  - bare section numbers or IDs used as nouns.

  Fix each hit as a `TEXT` item.
- **Set the `Replication:` word** in `SYNTHESIS.md`'s header line. Leave the verdict stage's counts as they are, and never add a one-word verdict on the paper:

  `Replication: TRUSTWORTHY | OPEN | UNSOUND · Headline: <e> error (<e_ne> not established, <e_nar> narrower) · <r> reach (<r_ne> not established, <r_nar> narrower) · <h> hold`

  - `TRUSTWORTHY`: every result the review's findings rest on re-ran clean in this audit and matches the reports and the print. Undeposited author materials (*unverifiable as published*) are findings against the paper, not unchecked review evidence, and do not keep a clean review from `TRUSTWORTHY`.
  - `UNSOUND`: such a result still fails or disagrees after the corrections.
  - `OPEN`: anything else (a blocked or unrun check of the review's own evidence, a pending operator call, or an `INTERIM` run).

  It rates the review's own evidence, never the paper.
- **Set the status.** `SYNTHESIS.md`'s `## Status` must say the same as `HANDOFF.md`'s `status:`, so the run has one answer to whether it is finished. `check_manifest.py` fails if they differ.

`CHANGELOG.md` is added to across audits, never rewritten, and closes with the dated entry and the open items.

## 7. Handoff

Close the corrections only after:
- generated artifacts are regenerated;
- dependent reports are updated;
- any verdict re-run is complete.

Then write `HANDOFF.md` at the review root, once per audit (later errata rounds amend it and rebuild the manifest):

- `status:` `COMPLETE` (only when `## conflicts` is `none` and no claim row is unfinished), `INTERIM`, or `BLOCKED` with `# reason`;
- `audit:` the date of this audit's `CHANGELOG.md` entry;
- `## inputs`: every artifact the findings rest on (the stage reports, every fired module report, the chain map where there is one, the ledgers, the logs), one path per bullet, relative to the review root; a `§locator` or `# note` may follow. A folder (`work/logs/`) covers every file beneath it, minus anything listed in `## excluded`;
- `## primaries`: the published article and appendix, `review/extracts/`, any working papers relied on, and the deposited code and data;
- `## excluded`: anything the digest must not cite, as `path | disposition | evidence` (a folder path excludes every file beneath it), where the disposition is `superseded`, `withdrawn`, `exploratory`, `unresolved` (which bars `COMPLETE`), or `not-evidence`. A report not mentioned anywhere is not an error; the digest prints a note and the coverage check still reads it;
- `## conflicts`: finding-bearing conflicts only.

If `ERRATA.md` has open items sent back by the digest, resolve each one before rebuilding the manifest: carry `finding-bearing: no` mechanical slips upstream as `TEXT` items in `CHANGELOG.md` and the affected files, and resolve `FOR-AUDIT-REVIEW` items that bear on a finding (sending each to the verdict stage where step 3 requires; `render_digest.py --finalize` refuses while a finding-bearing item is open). Mark every resolved item `status: closed` with `resolution: <CHANGELOG.md entry>`. Then run `python3 build_manifest.py HANDOFF.md` from the `review-digest` skill's `scripts/`.

Finally, tell the operator, by `../review/references/reporting-to-the-operator.md`:
- whether the audit changed what the review concludes, and if so what and why;
- what it could not check;
- whether the review is ready for a digest.

## Adding new evidence to a finished review

When the operator brings new results to a review that has already been audited (a new test, a corrected dataset, a placebo), take them in by this short path. It is not a fresh audit.

1. **Save** the scripts and logs under `work/` with a short index, so that every new number traces to a script and a log.
2. **Write one `CHANGELOG.md` entry** listing the new results and the passages they change.
3. **Check the new material mechanically** on the new and changed material only: run `check_inference.py` and `check_coverage.py` over it (step 1), then steps 2a–2g. Do not re-audit what has not changed.
4. **Send claim-changing results to the verdict stage**, scoped to them (step 4). Apply text-only changes directly (step 5).
5. **Run `check_manifest.py`**, then update `HANDOFF.md` with the new inputs and rebuild the manifest.
6. **Tell the operator** what the new evidence changes in the review's conclusions, in a few sentences.

The digest is then updated by `review-digest`'s *Adding new evidence to a finished digest*.

Be direct. A failure softened to a "minor note", a check forced green, or a mechanical error left unfixed because fixing it would move a claim is a rubber stamp. When everything the run got wrong is fixed in its own files, you are done.
