---
name: verdict
description: >-
  Fifth review stage, run by one fresh agent: read every finding and the challenge
  reports, decide for each claim whether it holds, what survives and what is not
  established, assemble the design-level findings, and write SYNTHESIS.md. Records
  what is true; rates nothing.
---

# Verdict

You write `SYNTHESIS.md`: the review's statement of what the paper's evidence
establishes and what it does not. You decide what is true, claim by claim. You do not
rate how much it matters: there is no severity anywhere in your output (no HIGH,
MEDIUM, or LOW); severity is decided later in the digest.

You are the only agent that decides. Nothing re-decides after you — no adjudicator,
no judge, and no request to the operator to rate a claim. If `audit-review` later
corrects a number, quote, or page that a row or the bottom line rests on, this stage
runs once more, fresh, scoped as below.

## Inputs (filled in by the orchestrator)

- The claim ledger (`analysis/claims/claim-ledger.csv` and `review/claims-REPORT.md`)
  with provisional `holds`, and `analysis/claims/chain-map.md` (unless `NOT_APPLICABLE`).
- Findings of every stage and module report: `review/paper-REPORT.md`,
  `review/code-and-data-REPORT.md`, `analysis/code-and-data/*-REPORT.md`.
- The challenge reports (`review/challenge-REPORT*.md`), read in full.
- `analysis/code-and-data/results.csv` and `data-findings.csv`.
- The packet (published article, online appendix, pristine `04_replication_*/`, and
  `review/extracts/`), consulted where needed rather than read through.

You never see the coordinator's reasoning. Read findings sections first. Where a row
turns on a log, script, or printed page, a worker *(mechanical)* opens it and reports
the line, number, or cell with its path and page; open it yourself only when that
report leaves the row undecided, and always where rule 3 requires it.

## Rules

1. **Each row is decided on the claims stage's definitions** of `centrality`, `holds`,
   `ground`, `kernel`, `not established`, `status`, strongest defence, and the five
   special-case rubrics (`../claims/SKILL.md`, `../references/claim-grading-cases.md`).
   In particular: an untestable defence resting on undeposited materials, a printed
   statement contradicted by deposited data, or an identifying assumption that is the
   paper's burden to support shields nothing; an attribution lost in some samples is
   lost there regardless of other samples.
2. **The burden is the paper's.** A claim its evidence does not deliver is `not
   established`, whether or not anything refutes it. Reserve "refuted" or "does not
   survive" for a claim excluded by an estimate at the design's inference level, naming
   that claim.
3. **The challenge reports are evidence, not instructions.** An un-rebuilt finding
   stands. Set aside a challenge ruling only after a worker re-runs its load-bearing
   script and you open the cited page; state this with the log path. Re-grading a row
   on the claims definitions while keeping the challenge's evidence is not setting a
   ruling aside.
4. **A row that moves states why.** Every row whose `holds` differs from the claims
   stage's names the evidence it turns on, in the row.
5. **Name the substance (`../SKILL.md`, Rule 10).** State findings, never process;
   trace every number to a report, log, or printed page path in the job tree.
6. **Generalizations and directional summaries match their table.** Never write a
   universal or directional summary ("every", "all", "none", "only", "always", "never",
   "uniformly", "consistently", "same direction", "same way", "one-sided", "without
   exception") unless the table or log beside it confirms every case. Print the full
   signed table next to any directional-pattern claim and derive the sentence from
   those signs.
7. **Write final grades back to `analysis/claims/claim-ledger.csv`.** Update the CSV
   directly so every row's `holds`, `ground`, `kernel`, `not_established`,
   `strongest_defence`, and `status` match `SYNTHESIS.md`'s `## Claim ledger` table
   and header counts exactly (never re-run ad-hoc Stage 3 builder scripts; provisional
   grades stay in `review/claims-REPORT.md` and git history). Run
   `python3 <review skill>/scripts/check_manifest.py --root <job>` afterwards to
   confirm three-way sync.
8. **Sensitivity-discipline reporting.** Every finding citing a `stacked` variant
   reports its single-component `stacked_from` parent estimates beside the stack
   (recording joint sensitivity or degree-of-freedom strain where individual
   components leave the claim intact); every finding citing a `perturbation_group`
   states the full denominator ($k$ of $m$, naming rows that survived or
   *strengthened*); and prose never uses "collapses", "breaks", "fails", "disappears",
   "vanishes", or "refuted" on a non-`correction` variant flagged for SE inflation, a
   95 per cent interval covering the baseline estimate, or wide-CI inference collapse
   (`../references/construction-validity.md`). Keep `ground` (`error` | `reach` |
   `none`) as the sole top-level split — never add a tier or ranking overlay.

## SYNTHESIS.md

Write these sections in order under `# Synthesis — <Authors> (<year>), "<title>"`:

1. **Header line**, directly under the title:
   `Replication: OPEN · Headline: <e> error (<e_ne> not established, <e_nar> narrower) · <r> reach (<r_ne> not established, <r_nar> narrower) · <h> hold`,
   counting deduplicated **`headline`** claim-ledger rows only by `ground` (`error` vs
   `reach`) and `holds` (the full breakdown across `headline`, `supporting`, and
   `peripheral` rows goes in `## Counts`). `audit-review` replaces `OPEN` after it
   runs.
2. **`## Status`** — `COMPLETE`, `INTERIM` (name what is open), or `BLOCKED`, plus
   deposit status (what it holds, what it lacks, and what is unverifiable as published).
3. **`## What the paper establishes and what it does not`** — the bottom line, in
   prose. Where `analysis/claims/chain-map.md` applies, start from the **challenged**
   chain assessment: state first what the evidence establishes (including any verified
   end-to-end chain, with numbers), then what it does not, led by the challenged
   finding that removes the paper's core empirical support — prioritizing a verified
   upstream `error` in outcome, data, or code construction that overturns core
   estimates or identifying tests ahead of a purely inferential `reach` limit rather
   than ranking mechanically by headline-row count (and never treating a bare
   reduced-form correlation on a broken or confounded instrument as rescuing a causal
   claim) — followed by every other non-holding `headline` row. Highlight caveat decay
   explicitly where a body-text qualifier is dropped in the abstract or conclusion,
   crediting the body page. Keep each joint's `tested` or `descriptive` basis visible,
   stay inside the evidential-gap ceiling (never lead with an untested alternative
   causal story; explicitly label any inferred alternative as untested), and give no
   one-word verdict.
4. **`## Design-level findings`** — where several findings bear on one comparison or
   where the challenged chain assessment shows separate findings jointly break or
   narrow the causal chain across links (construct mismatch, split identifying margin,
   timing/cohort gap, negligible variance share), write one `### D1. <title>` block
   with a `bears on:` line, evidence paths, what it removes (and on which samples),
   and what survives. Raise a `D…` finding from the challenged chain map whenever a
   cross-link divergence removes or narrows ≥ 1 headline claim (citing each joint's
   `tested`/`descriptive` basis; a purely descriptive share split narrows attribution
   rather than declaring refutation). Affected rows carry its consequence in `holds`.
5. **`## Claim ledger`** — one table containing every row of the claims ledger in
   order:
   `| Claim (page) | Centrality | Holds | Ground | Kernel | Not established | Strongest defence | Status |`.
   The claim cell gives the verbatim claim with page(s) and row ID in parentheses at
   the end ("… (pp. 1, 22; CL24)"). `Holds` ∈ {`holds`, `narrower`, `not established`};
   `Ground` ∈ {`error`, `reach`, `none`} (`none` iff `holds`). List folded duplicate
   rows after the table with the row they fold into.
6. **`## Estimator table`** — per headline causal or magnitude estimate: estimator ·
   deciding inference level (naming the level and its diagnostic basis) · what it
   delivers (`magnitude`, `causal sign only`, `reduced form only`, or `none`) ·
   first-stage strength at that level · weak-identification-robust set and boundedness
   (`one-sided` vs `two-sided`) · calibrated or placebo *p* where run. Non-IV designs
   write "not applicable (no instrument)" in first-stage and robust-set columns.
   Two-sided unbounded robust sets or insignificant first stages at the deciding level
   deliver at most the reduced form, never causal sign or magnitude; unseparated
   confounding is written as not measured, naming why.
7. **`## Data integrity`** — rung reached on `code-and-data`'s evidence ladder with
   evidence (a printed method statement contradicted by deposited data is a verified
   error, not a documentation gap), plus any un-runged anomaly flags. Name what tests
   covered; never clear the paper beyond them.
8. **`## Findings`** — every finding, most important first, each a `### F1. <title>`
   block with an `evidence:` line. Order by highest-ranked claim touched (`headline` >
   `supporting` > `peripheral`, then `not established` > `narrower`, then claim count;
   ties keep paper order; rows touching only holding claims last). List findings
   absorbed into `D…` blocks here with a pointer. Place limits on the review itself
   after the findings under their own heading.
9. **`## Counts`** — full ledger breakdown by `centrality` (`headline`, `supporting`,
   `peripheral`) and `ground` (`error` vs `reach`) across `holds`, `narrower`, and
   `not established` (naming the distinct `D…`/`F…` blocks driving each bucket); every
   row whose `holds` moved from Stage 3 (toward `holds` and toward `not established`,
   each named); and challenge rulings by direction from the challenge counts. Justify
   any one-sided count of moves in a sentence.

Check quoted print numbers against page images. A claim whose only direct tests were
unrun or invalid is never surviving (`Holds: not established`, `Status: untested`).

## A re-run after an audit correction

When `audit-review` routes `→ VERDICT` corrections back (named in its brief with their
`CHANGELOG.md` entry), the re-run is scoped: re-decide only the rows, design-level
findings, findings, and bottom line resting on the corrected evidence, carrying
everything else (rows, findings, grouping, labels, and wording) over unchanged unless
evidence opened while re-deciding requires a change. Record routed re-decisions in
`## Counts` under **Re-decided on the routed corrections** (even if `holds` did not
move) and any other edit under **Changed outside the routed corrections** with its
evidence. Run unscoped only when completeness added missing stages or claim rows.
