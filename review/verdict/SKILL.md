---
name: verdict
description: >-
  Fifth review stage, run by one fresh agent: read every finding and the challenge
  reports, decide for each claim whether it holds, what survives and what is not
  established, assemble the design-level findings, and write SYNTHESIS.md. Records
  what is true; rates nothing.
---

# Verdict

**What this does.** This is the review's fifth and last stage, run by one fresh agent. It reads the claim ledger, the chain map, every stage and module report, and the challenge reports. It decides, claim by claim, whether each claim holds, what survives, and what is not established. It writes `SYNTHESIS.md`, the review's statement of what the paper's evidence establishes and what it does not, and writes the final grades back to `analysis/claims/claim-ledger.csv`.

You decide what is true, claim by claim. You do not rate how much it matters: there is no severity anywhere in your output (no HIGH, MEDIUM, or LOW). Severity is decided later, in the digest.

You are the only agent that decides. Nothing re-decides after you: no adjudicator, no judge, and no request to the operator to rate a claim or approve a centrality change. If `audit-review` later corrects a number, quotation, or page that a row or the bottom line rests on, this stage runs once more, fresh, scoped as described under "A re-run after an audit correction" below.

## Inputs (filled in by the orchestrator)

- The claim ledger (`analysis/claims/claim-ledger.csv` and `review/claims-REPORT.md`) with its provisional `holds`, and `analysis/claims/chain-map.md` (unless it is `NOT_APPLICABLE`).
- The findings of every stage and module report: `review/paper-REPORT.md`, `review/code-and-data-REPORT.md`, and `analysis/code-and-data/*-REPORT.md`.
- The challenge reports (`review/challenge-REPORT*.md`), read in full.
- `analysis/code-and-data/results.csv` and `data-findings.csv`.
- The packet (the published article, the online appendix, the pristine `04_replication_*/`, and `review/extracts/`), consulted where needed rather than read through.

You never see the coordinator's reasoning. Read the findings sections first.

Where a row turns on a log, script, or printed page, a worker *(mechanical)* opens it and reports the line, number, or cell, with its path and page. A *mechanical* task checks by looking and decides nothing; the routing may give it a cheaper model (`../references/coordinator-protocol.md`, *Agents and cost*). Open the source yourself only when that report leaves the row undecided, and always where rule 3 requires it.

## Rules

1. **Each row is decided on the claims stage's definitions.** These are the definitions of `centrality`, `holds`, `ground`, `kernel`, `not established`, `status`, the strongest defence, and the five special-case rubrics (`../claims/SKILL.md`, `../references/claim-grading-cases.md`). In particular:
   - an untestable defence shields nothing when it rests on undeposited materials, on a printed statement contradicted by deposited data, or on an identifying assumption that is the paper's burden to support;
   - an attribution lost in some samples is lost there, regardless of other samples.
2. **The burden is the paper's.** A claim that its evidence does not deliver is `not established`, whether or not anything refutes it. Reserve "refuted" or "does not survive" for a claim excluded by an estimate at the design's inference level, and name that claim.
3. **The challenge reports are evidence, not instructions.**
   - A finding the challenge did not rebuild stands.
   - Set aside a challenge ruling only after a worker re-runs its load-bearing script and you open the cited page. State this, with the log path.
   - Re-grading a row on the claims definitions while keeping the challenge's evidence is not setting a ruling aside.
4. **A row that moves states why.** Every row whose `holds` differs from the claims stage's names, in the row, the evidence it turns on.
5. **Name the substance (`../SKILL.md`, Rule 10).**
   - State findings, never process. Trace every number to a report, log, or printed page path in the job tree.
   - `SYNTHESIS.md` is a statement of what the evidence shows, not a record of the run. It holds no counts of re-runs, no account of which pages or logs were opened, and no history of earlier drafts, audits, or corrections. That history lives in `PROGRESS.md`, `CHANGELOG.md`, and git. The exceptions are the change record this file requires under `## Counts` (rows that moved, rulings by direction, and after an audit the two re-run lists) and the log path given where a challenge ruling is set aside (rule 3).
   - A corrected passage reads as if it had been right first time.
6. **Generalizations and directional summaries match their table.**
   - Never write a universal or directional summary ("every", "all", "none", "only", "always", "never", "uniformly", "consistently", "same direction", "same way", "one-sided", "without exception") unless the table or log beside it confirms every case.
   - Print the full signed table next to any directional-pattern claim, and derive the sentence from those signs.
7. **Write final grades back to `analysis/claims/claim-ledger.csv`.**
   - Update the CSV directly, so that every row's `centrality`, `holds`, `ground`, and `status` match `SYNTHESIS.md`'s `## Claim ledger` table and header counts exactly. The CSV holds `kernel`, `not_established`, and `strongest_defence` in full; the table may give each in a short form a reader can scan, which must say the same thing.
   - Never re-run ad-hoc Stage 3 builder scripts (the claims stage's). The provisional grades stay in `review/claims-REPORT.md` and git history.
   - Afterwards, run `python3 <review skill>/scripts/check_manifest.py --root <job>` to confirm three-way sync: the CSV, the `## Claim ledger` table, and the header counts agree.
8. **Sensitivity-discipline reporting.** These rules govern how sensitivity results are reported (`../references/construction-validity.md`).
   - Every finding citing a `stacked` variant (one that makes several changes at once) reports its single-component `stacked_from` parent estimates beside the stack. Where the individual components leave the claim intact, record joint sensitivity or degree-of-freedom strain.
   - Every finding citing a `perturbation_group` (the same perturbation run across sibling columns, tables, or outcomes) states the full denominator ($k$ of $m$), naming the rows that survived or *strengthened*.
   - Prose never uses "collapses", "breaks", "fails", "disappears", "vanishes", or "refuted" on a non-`correction` variant flagged for SE inflation, a 95 per cent interval covering the baseline estimate, or wide-CI inference collapse.
   - Keep `ground` (`error` | `reach` | `none`) as the sole top-level split. Never add a tier or ranking overlay.

## SYNTHESIS.md

Write these sections in order under `# Synthesis — <Authors> (<year>), "<title>"`:

1. **Header line**, directly under the title:
   `Replication: OPEN · Headline: <e> error (<e_ne> not established, <e_nar> narrower) · <r> reach (<r_ne> not established, <r_nar> narrower) · <h> hold`
   - It counts deduplicated **`headline`** claim-ledger rows only, by `ground` (`error` vs `reach`) and by `holds`.
   - The full breakdown across `headline`, `supporting`, and `peripheral` rows goes in `## Counts`.
   - `audit-review` replaces `OPEN` after it runs.
2. **`## Status`**: `COMPLETE`, `INTERIM` (name what is open), or `BLOCKED`. Add the deposit status: what it holds, what it lacks, and what is unverifiable as published.
3. **`## What the paper establishes and what it does not`**: the bottom line, in prose.
   - **Where to start.** Where `analysis/claims/chain-map.md` applies, start from the **challenged** chain assessment (the chain map's joined-up assessment as the challenge stage left it).
   - **Order.** State first what the evidence establishes, including any verified end-to-end chain, with numbers. Then state what it does not, led by the challenged finding that removes the paper's core empirical support, followed by every other non-holding `headline` row.
   - **Choosing the lead.** Put a verified upstream `error` in outcome, data, or code construction that overturns core estimates or identifying tests ahead of a purely inferential `reach` limit. Do not rank mechanically by the count of headline rows. Never treat a bare reduced-form correlation on a broken or confounded instrument as rescuing a causal claim.
   - **Caveat decay.** Highlight it explicitly where a body-text qualifier is dropped in the abstract or conclusion, crediting the body page.
   - **Basis of each joint.** Keep each joint's `tested` or `descriptive` basis visible.
   - **The ceiling.** Stay inside the evidential-gap ceiling: the strongest critique is that the evidence does not support the claim (`../SKILL.md`). Never lead with an untested alternative causal story, and explicitly label any inferred alternative as untested.
   - **No one-word verdict.**
   - **Length and register.** Keep this section to about 600 words of plain prose that a reader who knows the paper but not the review can follow: claims named in words, no row or finding IDs, no status words, and no counts of claims. Give each joint's basis in words ("tested directly", "descriptive only"). The operator's final message and the digest are built from it.
4. **`## Design-level findings`**: findings that act together.
   - **When to write one.** Where several findings bear on one comparison, or where the challenged chain assessment shows that separate findings jointly break or narrow the causal chain across links (construct mismatch, split identifying margin, timing/cohort gap, negligible variance share), write one `### D1. <title>` block.
   - **What it holds.** A `bears on:` line, evidence paths, what it removes (and on which samples), and what survives.
   - **Raising one from the chain map.** Raise a `D…` finding from the challenged chain map whenever a cross-link divergence removes or narrows ≥ 1 headline claim. Cite each joint's `tested`/`descriptive` basis. A purely descriptive share split narrows attribution rather than declaring refutation.
   - Affected rows carry its consequence in `holds`.
5. **`## Claim ledger`**: one table containing every row of the claims ledger, in order, with this header:
   `| Claim (page) | Centrality | Holds | Ground | Kernel | Not established | Strongest defence | Status |`
   - The claim cell gives the verbatim claim, with the page(s) and row ID in parentheses at the end ("… (pp. 1, 22; CL24)"). The ID comes last inside them.
   - `Holds` ∈ {`holds`, `narrower`, `not established`}.
   - `Ground` ∈ {`error`, `reach`, `none`}, and it is `none` if and only if the row `holds`.
   - List folded duplicate rows after the table, each with the row it folds into. A folded row still appears in the table; its `not_established` says it is the same limit as the row it folds into.
6. **`## Estimator table`**: one entry per headline causal, descriptive, or magnitude estimate, giving:
   - the estimator;
   - the deciding inference level, naming the level and its diagnostic basis;
   - what it delivers: `magnitude`, `causal sign only`, `reduced form only`, `association`, `descriptive`, or `none`;
   - for IV designs: first-stage strength at that level, and the weak-identification-robust set with its boundedness (`one-sided` vs `two-sided`); non-IV designs may drop those two instrument columns;
   - the calibrated or placebo *p*, where run.

   A robust set unbounded on both sides, or a first stage insignificant at the deciding level, delivers at most the reduced form, never causal sign or magnitude. Unseparated confounding is written as not measured, naming why.
7. **`## Data integrity`**: the rung reached on `code-and-data`'s evidence ladder, with the evidence, plus any un-runged anomaly flags (flags that sit on no rung). A printed method statement contradicted by deposited data is a verified error, not a documentation gap. Name what the tests covered, and never clear the paper beyond them.
8. **`## Findings`**: every finding, most important first, each a `### F1. <title>` block with an `evidence:` line.
   - **Order.** Order by the highest-ranked claim touched: `headline` > `supporting` > `peripheral`, then `not established` > `narrower`, then claim count. Ties keep paper order. Findings touching only holding claims go last.
   - List findings absorbed into `D…` blocks here, with a pointer that names the design-level finding in words, its ID in parentheses ("absorbed into the finding that training and region coincide (D2)").
   - Place limits on the review itself after the findings, under their own heading.
9. **`## Counts`**:
   - the full ledger breakdown by `centrality` (`headline`, `supporting`, `peripheral`) and `ground` (`error` vs `reach`) across `holds`, `narrower`, and `not established`, naming the distinct `D…`/`F…` blocks driving each bucket;
   - every row whose `holds` moved from Stage 3 (the claims stage), toward `holds` and toward `not established`, each named;
   - challenge rulings by direction, from the challenge counts.

   Justify any one-sided count of moves in a sentence.

Check quoted print numbers against page images. A claim whose only direct tests were unrun or invalid is never surviving (`Holds: not established`, `Status: untested`).

## A re-run after an audit correction

When `audit-review` routes `→ VERDICT` corrections back, its brief names them with their `CHANGELOG.md` entry. The re-run is scoped:

- Re-decide only the rows, design-level findings, findings, and bottom line that rest on the corrected evidence.
- Carry everything else over unchanged (rows, findings, grouping, labels, and wording), unless evidence opened while re-deciding requires a change.
- In `## Counts`, record the routed re-decisions under **Re-decided on the routed corrections**, even if `holds` did not move. Record any other edit under **Changed outside the routed corrections**, with its evidence.
- Run unscoped only when completeness work added missing stages or claim rows; list every row whose grade moved from the previous verdict under **Re-decided on the routed corrections** and any newly added rows under **Changed outside the routed corrections**. A scoped re-run does not trim carried-over prose merely to stay under the ~600-word guidance.
