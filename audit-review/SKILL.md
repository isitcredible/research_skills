---
name: audit-review
description: "Mechanical audit-and-fix pass over a completed `review` run: checks that every stage ran and every printed equation, table, figure, claim, and script was covered, and that numbers re-run, match print, and trace to logs. Rates no claim; a correction a verdict rests on goes back to the review. Use after a review, or to bring an old run up to the current spec."
metadata:
  version: "0.9.9"
---

# Audit a review

Check a completed `review` run for **completeness** and **mechanical errors**, fix
what fails, and leave the run's own reports correct. The audit decides nothing about
what the evidence establishes: whether a claim holds is the review's verdict stage's
call, and the audit routes any correction that bears on it back there (step 4). The
product is the corrected reports — not a report about the audit. Corrections go into
the run's own files; audit scripts and logs go under `work/audit/`. The only new
files the audit writes elsewhere are:

- `CHANGELOG.md` — the corrections list (the only file that says old → new);
- `coverage.csv` (generated) and `coverage-na.csv` (your not-applicable rulings);
- `spec-drift.csv` (generated, with your dispositions) and, where it declares
  superseded scripts, `inference-superseded.csv`;
- `HANDOFF.md` (+ the generated `HANDOFF.manifest.json`) — the evidence the digest
  may cite.

Corrected reports must read as if right first time and name the substance (`review`
skill, Rule 10): name the thing in words ("the wage simulation (Section 3.6, p. 48)"),
never a bare section number ("§7.3", "§3.6") or bare claim/finding ID ("CL08", "C14")
as a noun, across corrected reports, `CHANGELOG.md` open items, and messages to the
operator.

Before starting, check for updates as described in the `review` skill's
`references/coordinator-protocol.md`.

## Ground rules

- The run's logs, manifest, and `SYNTHESIS.md` are what you are checking, not evidence
  that it is right. Presume nothing is verified until this audit has checked it against
  the print, script, or log.
- Re-running a script only confirms reproducibility, not print accuracy, row identity,
  valid inference, or construction soundness: a bug in a review-built calculation
  reproduces every time.
- A fix produces evidence. Never edit a report to say PASS.
- A FAIL is either the review's error (fix it) or correct work showing the *paper*
  fails (keep it). Never fix away a true finding. Your own repairs get the same checks.
- **Target spec version.** Audit against the `review` skill recorded in `00_INTAKE.md`
  (`Suite version:`): for a run in use, the current skill with `check_spec_drift.py`
  listing newer requirements; a run frozen for a corpus or release test is audited
  against its tagged snapshot unless the operator asks to upgrade it. Record the
  audited `metadata.version` in `CHANGELOG.md`. For pre-v0.8 runs (v0.4 six-stage or
  v0.6.2–v0.7.x stress/adjudication layouts), follow `references/legacy-migration.md`.
- **Agents and cost.** Size, route, and run every worker by the `review` skill's
  `references/coordinator-protocol.md` (*Agents and cost*). Every audit check is
  *mechanical* except a step-4 verdict re-run (*verdict*) or any missing stage/module
  rebuilt under step 1 (*analysis*/*verdict*). Name the kind and set its model on every
  dispatch. Keep the audit coordinator thin (holding only this skill, `PROGRESS.md`,
  `CHANGELOG.md`, gate result lines, and worker reports): re-runs, print/row checks,
  claims re-reads, instance hunts, and scripts go to workers, and any mismatch a worker
  reports is confirmed against the source by a second worker (on the stronger model
  where routing splits them), never by the coordinator opening the page or log itself.
- **Back up with git, never copies.** Commit the job tree before editing (`git init`
  locally if needed); never copy files or trees as backups.
- **Re-runs.** Commit, re-run in place, and read drift with `git diff`. Never re-run
  in place a script that appends to a shared ledger: run in a copy or rebuild from the
  builder script, and say which.
- **Unattended execution.** Resolve pauses by rule, keep evidence, log the call, and
  continue. Another session's live process bound to the job makes the audit `INTERIM`
  (audit what exists and defer the rest); re-runs this audit starts do not (run long
  ones in the background and collect before handoff, or report measured runtime and
  completion command if one cannot finish in-session).

## 1. Completeness — was everything covered?

Each miss is a FAIL, fixed by doing the missing work (deriving the row, running the
check), never by noting it.

- **Stages and suite gates.** Confirm all four stage reports and `SYNTHESIS.md` exist
  with their required sections and substantive artifacts: drift table and
  robustness-claims ledger (`paper`); formula map, feasibility matrix, construction
  ledger, manifest, `results.csv`, `source-coverage.csv`, `data-findings.csv`,
  module-dispatch walk, and a report for every fired module (`code-and-data`); chain
  map (`analysis/claims/chain-map.md` or its `NOT_APPLICABLE` stub), driver matrix,
  and claim ledger with `centrality`, `holds`, and `ground` (`claims`); two-sided
  challenge reports covering every claim row, stage finding, chain map, and
  review-built calculation including chain-alignment checks, with counts (`challenge`
  — run it now if missing); and verdict-written `SYNTHESIS.md` starting from the
  challenged chain assessment where applicable, with design-level findings, estimator
  table, counts, and write-back synced to `claim-ledger.csv` (`verdict`).
  Run `python3 <review skill>/scripts/check_manifest.py --root <job>` (validates
  manifest, `chain-map.md`, and three-way `claim-ledger.csv`/`SYNTHESIS.md` agreement;
  see `--help`) and `python3 <review skill>/scripts/check_inference.py --root <job>`
  (gates F1–F14 and WARNs; see `--help` and the `review` skill's
  `references/construction-validity.md` for full traps and required fixes). Fix every
  inference FAIL by running the valid estimator and restating affected claim-ledger
  rows — never tag a call as robustness just to clear the gate. Historical scripts
  recomputed by a new battery may be listed in `inference-superseded.csv`
  (`path,reason,replaced_by`); once listed, no report may cite their output as primary
  inference.
- **Spec drift.** Run
  `python3 <audit-review skill>/scripts/check_spec_drift.py --root <job> --write`
  (add `--run-date YYYY-MM-DD` if `00_INTAKE.md` omits `Run started:`). Complete every
  pending requirement (`done: <artifact path>`) or rule it `na: <reason>`, then re-run
  without `--write` until `PASS` (exit 0).
- **Printed paper and deposit.** Run
  `python3 <audit-review skill>/scripts/check_coverage.py --root <job>` (`--help` lists
  all printed-surface, unexamined-exhibit, deposit-absence, and deposit-inventory
  checks). Remediate every FAIL by deriving the row, recording `BLOCKED` with evidence,
  or entering a reasoned ruling or operator waiver in `coverage-na.csv` (`ref,reason`).
  Two checks the script cannot enforce mechanically: check untagged display equations
  against the formula map by hand, and confirm every prose-carried table or figure WARN
  actually has a structured ledger row.
- **Claims.** A worker re-reads the abstract, introduction, and conclusion in the
  printed article. Every distinct load-bearing claim maps to a claim-ledger row;
  restatements add their page locators to the existing row (strongest wording, highest
  centrality) rather than creating duplicates. Add any genuinely missing claim.
- **Gaps.** Every `BLOCKED`, `NOT_RUN`, "infeasible", or "not in the deposit" claim
  carries concrete evidence (exact file, command and error, or `listing:` path). Run
  any feasible, verdict-bearing gap now; a diagnosis without an attempt is a FAIL.
- **Version.** The critique rests on the published article (unless a working paper is
  the version of record; version-drift rows are exempt). A working-paper number
  standing in for the published value voids the finding.

## 2. Mechanical errors — do reports match scripts, logs, and print?

Work load-bearing findings first. Worked failure examples: `references/audit-cases.md`.
Whether a test could count and whether a review-built calculation is valid belong to
`challenge`, not here.

a. **Re-run** the scripts findings rest on. Any error or differing number is a FAIL;
   widen the re-run on mismatch.
b. **Print check.** Verify every attributed number, quote, and page against the
   printed article (never the review's output), and every "paper's specification is X"
   claim against both the printed equation and deposited code at `file:line`. Check
   print/prose/code mismatches against the paper's disclosures and errata before
   recording.
c. **Row check.** Confirm every reproduced number comes from the script and log row
   computing *that claim's* quantity (same sample, estimator, and standard errors).
   Check the packaged-command traps catalogued in the `review` skill's
   `references/construction-validity.md` (Packaged-command traps) and
   `check_inference.py --help` — in particular: swallowed missing `boottest` p-values,
   clamped `rdrandinf` CI grids, unit-root critical values on cointegration residuals
   instead of `urca:::.urcval`, CKK/Conley FE/projection/Bartlett/boundary rules, and
   Shapley/LMG shares divided by the outcome's total sum of squares (individual-level
   on cells), never by $R^2$ or nested/partial $R^2$ or $\eta^2$.
d. **Propagation.** Every logged anomaly states which claims it weakens or voids. A
   failed shared input withdraws every finding built on it; a corrected one is re-run
   through every consumer family. Filing a variant of the paper's documented method as
   `invalid` instead of a measured discrepancy is the same failure.
e. **Traceability.** Every reported number traces to a script and log in the job tree.
f. **Generalization check.** Run
   `python3 <audit-review skill>/scripts/check_generalizations.py --root <job>`. Verify
   every universal or directional summary in `SYNTHESIS.md` against its table or log,
   and ensure directional-pattern claims print the full signed table beside them;
   contradictions FAIL (log verified dispositions in `work/audit/generalizations.csv`).
g. **Overclaim-verb check.** Run
   `python3 <audit-review skill>/scripts/check_overclaims.py --root <job>`. Whenever
   `results.csv` holds flagged non-correction sensitivity hazards (CI covering
   baseline, SE inflation, wide-CI inference collapse, stacked-only null, or partial
   `perturbation_group` survival), verify each flagged overclaiming verb in
   `SYNTHESIS.md` against `results.csv` and record dispositions in
   `work/audit/overclaims.csv` (`verified: <path>` or `na: <reason>`); rewording a
   verb resting on a flagged hazard is `TEXT` (or `→ VERDICT` if it moves a claim row
   or the bottom line).

## 3. The corrections list

One item per FAIL in `CHANGELOG.md`: `file · location · old → new`, with the new text
in final wording. Items are mechanical (number, quote, page, path, log row, stale gate
line, missing artifact). Mark each `EVIDENCE` (produce the number/artifact in this
audit) or `TEXT` (apply in step 5), and also mark `→ VERDICT` whenever an item could
change a claim row's `holds` or kernel, a design-level finding, or the bottom line.
Items leaving all of those intact are `TEXT` only (including in `SYNTHESIS.md`). Order
by consequence. Every `TEXT` item carries an **instance hunt** (grep every report and
`SYNTHESIS.md` for the wrong number, name, or phrase; preserve verbatim quotations of
tested evidence such as challenge headers, logging the exception in `CHANGELOG.md`).

**Open items are only what this audit cannot do:** (1) calls only the operator can
make, or (2) work blocked outside the job (undeposited code/data, uninstallable
software, or a cited source still unobtainable after every acquisition tier —
`unverified-here`; a non-published copy alone has not exhausted those tiers). State
blocker evidence, attempts, and what would close it. Everything else (missing module
reports/stubs, unclassified robustness claims, feasible unrun checks, missing stages)
is completeness work done now, never listed as open. Nothing is forced green.

## 4. Route to the verdict stage *(verdict)*

If any item is marked `→ VERDICT`, apply all `TEXT` items first (step 5, including in
`SYNTHESIS.md`), then run the review's `verdict` stage once, fresh, scoped to the
routed corrections (naming the `→ VERDICT` items, their `CHANGELOG.md` entry, and
applied `SYNTHESIS.md` `TEXT` fixes in its brief; see `verdict/SKILL.md`, "A re-run
after an audit correction"). Run it unscoped only when step 1 added missing stages or
claim rows (re-applying any `TEXT` fixes its new text omits). A verdict re-run that
cannot spawn fresh leaves the audit `INTERIM` with routed items open. Record moved
rows and reasons in `CHANGELOG.md`. Corrected rows go straight to `verdict`, never
back through `challenge`; genuinely missing claim rows added by step 1 are drafted by
`claims` and tested once by `challenge` before the verdict re-run. Classify errata
routed back from `review-digest` by step 3's own test (`TEXT` vs `→ VERDICT`), not by
its `finding-bearing` flag.

## 5. Apply

Apply every `TEXT` item with its instance hunt. Never infer: anything outside the list
that could change what a claim establishes is `→ VERDICT`. No narration.

## 6. Sweep

Grep reader-facing outputs — `SYNTHESIS.md` (except the verdict re-run's `## Counts`
change log), `CHANGELOG.md` open items, and messages to the operator — for draft
residue ("previously stated", "was corrected", "the audit found", "on re-examination")
and bare section numbers or bare row/finding IDs used as nouns. Fix hits as `TEXT`
items. Set the `Replication:` status word in `SYNTHESIS.md`'s header line (leaving the
verdict stage's counts unchanged, never adding a one-word paper verdict):

`Replication: TRUSTWORTHY | OPEN | UNSOUND · Headline: <e> error (<e_ne> not established, <e_nar> narrower) · <r> reach (<r_ne> not established, <r_nar> narrower) · <h> hold`

- `TRUSTWORTHY`: every load-bearing script re-ran clean in this audit and matches the
  reports and printed numbers.
- `UNSOUND`: a load-bearing script still fails or disagrees after audit corrections.
- `OPEN`: anything else (blocked/unrun load-bearing check, open items, or `INTERIM`).

`CHANGELOG.md` is append-only across audits and closes with the dated entry and open
items.

## 7. Handoff

Close corrections only once generated artifacts are regenerated, dependent reports
updated, and any verdict re-run complete. Write `HANDOFF.md` at the job root (once per
audit; errata rounds amend it and rebuild the manifest):

- `status:` `COMPLETE` (only when `## conflicts` is `none` and no claim row is
  `INTERIM`; list only finding-bearing conflicts) / `INTERIM` / `BLOCKED` (`# reason`);
- `audit:` date of this audit's `CHANGELOG.md` entry;
- `## inputs` — every artifact findings rest on (stage reports, fired module reports,
  `analysis/claims/chain-map.md` when applicable, ledgers, logs), one bare job-root
  path per bullet (`§locator` or `# note` optional); a directory (`work/logs/`) expands
  to every file beneath it, minus anything listed in `## excluded`;
- `## primaries` — published article and appendix, `review/extracts/`, relied-on
  working papers, deposited code and data;
- `## excluded` — `path | disposition | evidence` (`superseded`, `withdrawn`,
  `exploratory`, `unresolved` [bars `COMPLETE`], or `not-evidence` such as
  `00_INTAKE.md`, `PROGRESS.md`);
- `## conflicts`.

If `ERRATA.md` exists with `FOR-AUDIT-REVIEW` items, resolve every finding-bearing item
(routing `→ VERDICT` where step 3 requires) and mark it `status: closed` with
`resolution: <CHANGELOG.md entry>` before re-binding (`render_digest.py --finalize`
refuses open finding-bearing errata). Run `python3 build_manifest.py HANDOFF.md` (in
the `review-digest` skill's `scripts/`) to hash-bind it.

Be direct: a FAIL softened to a "minor note", a gate forced green, or a mechanical
error left unfixed because it would move a claim is a rubber stamp. When everything
the run got wrong is fixed in its own reports, you are done.
