---
name: audit-review
description: >-
  Mechanical audit-and-fix pass over a completed `review` run: checks that every
  stage ran and every printed equation, table, figure, claim, and script was covered,
  and that numbers re-run, match print, and trace to logs. Rates no claim; a
  correction a verdict rests on goes back to the review. Use after a review or to
  add new evidence to a finished review.
metadata:
  version: "0.9.18"
---

# Audit a review

Checks a completed `review` run for completeness and mechanical accuracy, fixes errors in the review's files, and routes claim-changing fixes back to `review/verdict/`. Rates no claim; writes no self-report; scripts/logs go under `work/audit/`.

**Files written outside `work/audit/`:** `CHANGELOG.md` (append-only sole correction log), `coverage.csv`, `coverage-na.csv` (only when recording N/A rulings), `inference-superseded.csv` (only when superseding scripts), `HANDOFF.md` + `HANDOFF.manifest.json`. Check updates and route agents by `../review/references/coordinator-protocol.md` (checks = *mechanical*, rebuilt stages = *analysis*, verdict re-runs = *verdict*; keep coordinator thin; second worker confirms reported mismatches). Report plainly (`../review/references/reporting-to-the-operator.md`).

## Ground rules

- **Verify against primary files** (printed page, script, log). Re-running proves reproducibility, never valid construction or inference.
- **A fix produces evidence:** never mark a check passed by editing text; never fix away a real finding against the paper.
- **Git backup, never copies** (`git init` locally if needed, gitignoring licensed data/PDFs/deposits). Re-run in place and read `git diff` (archive gitignored logs first; never re-run ledger-appending scripts in place).
- **Run unattended:** settle pauses by rule, log the call, continue. Another session's live job leaves the audit `INTERIM` (orphaned dead-worker processes may be stopped).

## 1. Completeness

Fix gaps by doing missing work, never listing them open:
- **Stages & artifacts:** confirm all four stage reports, `SYNTHESIS.md`, and required files (`drift-table.md`, `robustness-claims.csv`, `formula-map.csv`, `battery-manifest.csv`, `results.csv`, `source-coverage.csv`, `module-walk.md`, fired module reports, `chain-map.md`, `claim-ledger.csv`, two-sided `challenge-REPORT*.md`). Rebuild missing items now.
- **Consistency & inference:** run `check_manifest.py --root <job>` and `check_inference.py --root <job>` (`<review skill>/scripts/`). Fix inference failures by running the valid estimator and restating rows — never tag a call as robustness just to clear the check (recomputed historical scripts may be listed in `inference-superseded.csv`: `path,reason,replaced_by`).
- **Printed surface & deposit:** run `<audit-review skill>/scripts/check_coverage.py --root <job>`. Fix each failure by deriving the row, proving `BLOCKED`, or recording a reasoned ruling/waiver in `coverage-na.csv` (`ref,reason`). Manually verify untagged display equations against `formula-map.csv` and prose-only exhibit warnings against ledger rows.
- **Challenge fixes & claims:** fold `challenge` `ADD`/`WRONG`/`STANDS WITH CHANGES` ledger fixes into Step 3. Have a worker re-read abstract, introduction, and conclusion so every distinct load-bearing claim maps to `claim-ledger.csv` (restatements add pages; genuinely missing claims are added).
- **Gaps & version:** every `BLOCKED`/`NOT_RUN`/absent claim carries concrete proof (file, error, or `listing:` path); run feasible verdict-bearing gaps now. Findings must rest on the published version (except drift rows).

## 2. Mechanical errors

Work highest-consequence findings first (cases: `references/audit-cases.md`):
a. **Re-run** scripts load-bearing findings rest on; widen on any discrepancy.
b. **Check print:** verify numbers, quotations, pages, and specification attributions against the printed article and code (`file:line`), checking author disclosures/errata first.
c. **Check rows & traps:** confirm cited numbers match the claim's sample/estimator/SEs, checking packaged-command traps (`../review/references/construction-validity.md`, `check_inference.py --help`) and Shapley $\div$ total SS.
d. **Follow consequences:** anomalies name affected claims; failed shared inputs withdraw dependents; corrected ones re-run through all dependent families; filing a variant of the paper's documented method as `invalid` rather than a measured discrepancy is the same failure.
e. **Trace every number** to a script and log in the job folder.
f. **Check prose discipline in `SYNTHESIS.md`:** confirm universal/directional claims match a full signed table beside them, and no non-correction variant flagged for SE inflation, baseline-covering CI, or wide-CI collapse is called "collapsing", "breaking", or "refuted".

## 3. Corrections (`CHANGELOG.md`)

Append one dated entry (`file · location · old → new`, ordered by consequence): tag `EVIDENCE` (produce and confirm in this audit) or `TEXT` (apply in Step 5); add `→ VERDICT` if it could move `holds`, `kernel`, a `D…` finding, or the bottom line. Every `TEXT` item gets a grep instance hunt across all reports and `SYNTHESIS.md` (leave verbatim challenge-header quotes alone). **Open items** hold only operator calls or external blockers (what was tried and what closes it).

## 4. Route `→ VERDICT` *(verdict)*

Apply `TEXT` items first, then run `review/verdict` once, fresh, scoped to routed `CHANGELOG.md` entries (unscoped only if Step 1 added missing stages or claim rows). If no fresh context can start, set `status: INTERIM  # no independent context` in `HANDOFF.md` and keep `Replication: OPEN`. Corrected rows go straight to `verdict`; new claim rows added in Step 1 are drafted by `claims` (`status: provisional`) and tested once by `challenge` (`check_inference.py` clean) before `verdict`. Classify returned `review-digest` errata by Step 3's test.

## 5. Apply and sweep

Apply `TEXT` items with instance hunts so files read as if right first time. Grep `SYNTHESIS.md` (excluding `## Moves and rulings`), `CHANGELOG.md` open items, and operator text for draft residue, run history, or bare section numbers/IDs as nouns, and fix hits.

Set `Replication:` under `SYNTHESIS.md`'s `## Status` (`TRUSTWORTHY`: all load-bearing review results re-ran clean and match reports/print — undeposited author materials do not block `TRUSTWORTHY`; `UNSOUND`: a load-bearing result fails; `OPEN`: anything else). Confirm `SYNTHESIS.md` and `HANDOFF.md` statuses match via `check_manifest.py`.

## 6. Handoff

Resolve any open `ERRATA.md` items (carrying `finding-bearing: no` slips upstream; closing each with `status: closed`, `resolution:`). Write `HANDOFF.md`: `status:` (`COMPLETE` only with `## conflicts: none` and no unfinished/provisional rows, else `INTERIM`/`BLOCKED` with `# reason`), `audit:` date, `## inputs` (accepted evidence paths; folders cover descendants minus excluded), `## primaries` (article, appendix, `review/extracts/`, working papers, deposit), `## excluded` (`path | disposition | evidence`, where `disposition` ∈ {`superseded`, `withdrawn`, `exploratory`, `unresolved`, `not-evidence`}; `unresolved` bars `COMPLETE`), `## conflicts` (`none` or finding-bearing conflicts). Run `<review-digest skill>/scripts/build_manifest.py HANDOFF.md`, then send the plain final message.

## Short path for new evidence

For operator-supplied new results on an audited review: (1) save scripts/logs under `work/` with an index; (2) add one `CHANGELOG.md` entry; (3) run `check_inference.py`, `check_coverage.py`, and Step 2 on new/changed material only; (4) route claim-changing results to scoped `verdict`, apply text fixes directly; (5) run `check_manifest.py`, update `HANDOFF.md`, rebuild manifest, and report plainly.
