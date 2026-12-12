# [Stage] Report — [Paper Title]

This is the technical record of what the stage established, findings first. Every claim resolves to something a reader can re-run or check: a script and its log, a row in a ledger, or a printed cell with its page. Do not narrate the procedure.

Reports are the review's record. Their labels (finding IDs, status words, check names) are never used in messages to the operator; see `../references/reporting-to-the-operator.md`.

## Status

Give the status, then one or two sentences on what the stage found and on what evidence.

- `COMPLETE`: every applicable check ran and its output was inspected. It does not mean that a file exists.
- `INTERIM`: name what is missing.
- `BLOCKED`: give the exact evidence.

A `PROXY` (a substitute standing in for a required check) counts only if it actually covers the requirement and states its limits.

## Findings

Put the most important first (within each group, where the stage groups them), one block each.

Finding IDs:

- Stages number findings `P1` (paper), `C1` (code-and-data), and `L1` (claims).
- The chain map (`analysis/claims/chain-map.md`) uses `CH1`.
- A module report uses its own prefix: CTL controls-samples, XS cross-sectional, DID did-event-study, EXP experiment, IV iv, PAN panel, QM quantitative-model, RDD rdd, SCL scale-sensitive, SSH shift-share, SN small-n, SC synthetic-control, TH theory, TS time-series, WA whimsical-assumptions.

### [P1 / C1 / L1 / SN1]. [Title]
bears on: [the claims this finding touches, named]
evidence: [paths to script + log, ledger row, or page/cell]

Then say:

- what is wrong: the printed value against what was found;
- its effect on the result: the headline quantity before and after, in practical magnitude, significance, and (for estimates) variance share. A stage that runs no code gives the effect on the printed number and its direction, and passes the quantification to `code-and-data` as a lead. The variance share is of the outcome's total variance, never of R². For theory, give the consequence for the theorem;
- its direction: a defect that understates the paper's estimate is written as understating.

Say so plainly when a correction leaves the result unchanged or strengthens it. Where a rule combines several parts, decompose it so the report names which part moves the result.

Record here too a blocked check (exact file, command, error) and a justified `NOT_APPLICABLE`, so that the gap is visible.

## [Sections the stage requires]

Any section the stage's SKILL requires beyond these goes here, between Findings and Leads. For `claims`, these are the supportable story for each result family, the claim ledger, and the claim-test matrix.

## Leads for later stages

Checks to run, variables to trace, and claims to test, each naming its source.

## Scope assumptions

The limits this stage relied on ("the deposit cannot run Table 3", "inputs X are synthetic"), each with its evidence. A later stage that overturns one re-checks everything that rested on it.

## Coverage

The papers, data, and code examined; which result families this stage reached, and which it left open.
