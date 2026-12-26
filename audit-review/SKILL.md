---
name: audit-review
description: >-
  Audit of a completed `review` run. Checks that the review is complete, that its
  numbers, quotations, and pages are accurate, and that each finding is sound: the
  paper says what the finding alleges, the reason supports the conclusion, and the
  test fits the kind of claim. Corrects what is wrong and sends changed findings
  back to the review's verdict stage. Use after a review, before a digest, or to
  add new evidence to a finished review.
metadata:
  version: "0.10.1"
---

# Audit a review

Answers one question: **is what the review says true?** Checks three failure modes:
1. **Incomplete:** missing stage, exhibit, claim, or script.
2. **Inaccurate:** wrong number, quotation, page, or row.
3. **Unsound:** traceable numbers and quotes whose conclusion still misreads the paper, fails logically, applies an unfitting test, or ignores the paper's reply — in either direction (including claims passed without valid support).

Soundness is the main judgement; downstream digest readers see only the article and digest, not scripts and logs. Working files go under `work/audit/`. Files written outside `work/audit/`: `CHANGELOG.md` (append-only), `coverage.csv`, `coverage-na.csv` (NA rulings), `inference-superseded.csv` (superseded scripts), `HANDOFF.md`, `HANDOFF.manifest.json`, and in-place corrections to the authoritative review outputs (`SYNTHESIS.md` and `analysis/claims/claim-ledger.csv`, plus `battery-manifest.csv`, `results.csv`, `formula-map.csv`, `source-coverage.csv`, or `robustness-claims.csv` when underlying calculations or data rows change). Earlier stage reports, module reports, `chain-map.md`, and `challenge-REPORT*.md` are historical working records from their stages: do not chase settled wording tweaks or withdrawn findings back into them, and do not add dated header notes to challenge reports. List scripts superseded by manual ledger fixes in `HANDOFF.md`. Agent tiers follow `../review/references/coordinator-protocol.md` (completeness/accuracy = *mechanical*; rebuilds = *analysis*; soundness audit and verdict re-runs = *verdict*). A second worker confirms any mismatch. Report plainly (`../review/references/reporting-to-the-operator.md`).

## Ground rules

- **Verify against primary files only** (printed page, script, log, deposit); agreement between review files proves only copying.
- **Reproduction is not validity:** re-running confirms accuracy; soundness tests whether the calculation supports the finding.
- **Same bar both ways:** never withdraw a verified error to please authors, and never keep an unfair objection because it took work.
- **Fixes produce evidence:** never clear a check by editing text alone or fix away a real finding.
- **Back up before re-running:** local `git init` (gitignoring licensed data, PDFs, deposits) or copies in `work/audit/before/` (noted in `CHANGELOG.md`); archive gitignored logs first; never re-run a script that appends to a ledger in place.
- **Run unattended:** settle calls by rule, log them, and continue to completion. Only genuine external blockers (missing published article/appendix, unrun feasible headline test, or another live session) leave an audit `INTERIM`; dead-worker orphans may be stopped.

## 1. Completeness

A *mechanical* worker lists gaps without deciding; an *analysis* worker executes missing work (never merely list gaps open). Read `ERRATA.md` first: open `finding-bearing: yes` items go to step 3; `finding-bearing: no` slips join the corrections list.

- **Stages & artefacts:** verify all stage reports (`paper`, `code-and-data`, `investigate` on `v0.10+` runs, `claims`, `challenge`), `SYNTHESIS.md`, `drift-table.md`, `robustness-claims.csv`, `formula-map.csv`, `battery-manifest.csv`, `results.csv`, `source-coverage.csv`, `module-walk.md`, fired module reports, `chain-map.md`, `claim-ledger.csv`, two-sided `challenge-REPORT*.md`, and a named failable test in `evidence` on every `holds` row. Rebuild anything missing (pre-`v0.10` reviews do not require backfilling `investigate-REPORT.md` unless requested).
- **Consistency & inference:** run `../review/scripts/check_manifest.py --root <job>` and `../review/scripts/check_inference.py --root <job>`. Fix inference failures by running the valid estimator (never tag as robustness to clear the gate); log superseded historical scripts in `inference-superseded.csv` (`path,reason,replaced_by`).
- **Printed surface & deposit:** run `scripts/check_coverage.py --root <job>`. Fix failures by deriving the row, proving `BLOCKED`, carrying uncovered `CONTRADICTED` robustness rows or `differs`/`not-implemented` `formula-map.csv` rows into `SYNTHESIS.md`, or recording a reasoned ruling in `coverage-na.csv` (`ref,reason`). Hand-check untagged display equations against `formula-map.csv`, prose-only exhibit warnings against ledger rows, and `QUALIFIED` robustness warnings for undisclosed print contradictions.
- **Challenge rulings & claims:** confirm every `ADD`, `WRONG`, and `STANDS WITH CHANGES` ruling was either adopted in `SYNTHESIS.md` / `claim-ledger.csv` or set aside with a reason under `## Moves and rulings` (do not override verdict rejections here; step 3 tests their reasoning). Have a worker re-read abstract, introduction, and conclusion (or opening/closing sections) to confirm every distinct load-bearing claim — plus every `CONTRADICTED` row and headline-narrowing `QUALIFIED` row in `analysis/paper/robustness-claims.csv` — maps to `claim-ledger.csv` and `SYNTHESIS.md` (adding pages to existing rows or opening new rows for genuine omissions).
- **Gaps & version:** every `BLOCKED`, `NOT_RUN`, or absence claim needs concrete proof (file/error, or `listing: <path>` within 2 lines in stage/module reports and anywhere in the finding block in `SYNTHESIS.md`); `NOT_APPLICABLE` needs its written reason. Run feasible tests a verdict relies on. Findings must rest on the published version (except drift table).

## 2. Accuracy

Work from highest consequence downwards (`references/audit-cases.md`):
a. **Re-run** scripts behind load-bearing findings; widen on any discrepancy.
b. **Check print & code:** verify numbers, quotations, pages, and specs (`file:line`), checking author disclosures/errata first. Copy the full printed sentence beside any partial quotation for step 3.
c. **Check rows & traps:** confirm sample, estimator, SEs, packaged-command traps (`../review/references/construction-validity.md`, `check_inference.py --help`), and Shapley total-SS denominators.
d. **Propagate consequences:** link anomalies to affected claims; withdraw or re-run everything dependent on a failed/corrected shared input; reclassify any documented-method run wrongly filed as `invalid` and propagate its result.
e. **Trace every number** to a job script + log, or printed page image.
f. **Check generalizations:** verify universal/directional statements in `SYNTHESIS.md` against full signed tables, and verify Rule 8 movement/strong-verb wording (`../review/SKILL.md`).

## 3. Soundness

**Who does it:** fresh *verdict*-tier agents that wrote none of the review and did not follow steps 1–2. Each reads the published article (and relevant appendix) in full *before* opening any review file. One auditor evaluates the review as a whole; on long reviews split findings across 2–3 auditors into `work/audit/soundness_parts/`, joined by the coordinator into `work/audit/soundness.md`.

**Scope and questions:** read and apply all seven questions of `../review/references/soundness.md` directly against the published article and evidence files across every `D`-finding and `F`-finding in `SYNTHESIS.md`, every `headline` and `supporting` row of `claim-ledger.csv` (and finding-bearing `peripheral` rows), relied-on chain-map findings, the opening section, and the review as a whole:
1. Reading (full sentence and paragraph), 2. Reasoning (*Alone*/*Together*/*Cured*), 3. Fit (claim kind and what it owes), 4. Reply (strongest paper reply with page), 5. Strength and scope, 6. Review's own calculations (open scripts and data definitions), 7. Consistency.
For every `holds` row, confirm it passed a failable test recorded in `evidence` (plain undeposited statements follow `../review/SKILL.md` Rule 7). For the whole review and opening section, confirm the opening states the paper's argument recognizably, the leading finding removes most from main claims (verified `error` before comparable `reach`), the argument kind and chain map fit the paper, and note anything major missed in either direction.

**Exception-based record (`work/audit/soundness.md`):** do not write boilerplate 10-field forms for passing items. Write three short sections:
1. **`## Overall assessment`** — `Status: SOUND` (or `Status: NEEDS_REVISION` while open items remain) plus a concise paragraph covering the opening section, lead ordering, argument kind / chain-map fit, and any major omission in either direction.
2. **`## Findings and claims requiring changes`** — one short `### <ID>. <title>` block **only** for findings or claims that are wrong, borderline, need rewording, rebuilding, or withdrawal, or missed faults (`### ADD. <title>`), with:
   - `ruling: reword | rebuild | withdraw | add`
   - paper pages / evidence checked, which soundness question(s) fail, and the exact correction needed.
   Once an item is fixed or settled, mark it closed inline (`resolved: <what changed or why it stands>`, or update `ruling:` to `sound` / `resolved`).
3. **`## Standing findings and claims`** — one brief confirmation naming the findings and claim rows checked and confirmed sound (including that every holding claim passed a failable test), noting any close calls in 1–2 lines each.

## 4. Corrections (`CHANGELOG.md`)

Append-only dated entries (`file · location · old → new`), ordered by consequence; record later outcomes as new dated entries. Tag `EVIDENCE` (new/changed number, run, or source reading) or `TEXT` (wording/argument on existing evidence). Every non-`sound` ruling gets an entry citing its soundness block.

Add `→ VERDICT` whenever an entry could change a finding's conclusion or reason, a claim's `holds`/`ground`/`kernel`, a `D`-finding, lead ordering, or a substantive claim in the opening section (a rebuilt argument with no new number is `TEXT → VERDICT`). Mechanical slips (wrong page, typo, rounding slip, misquote, dropped qualifier or attribution fix leaving conclusion and reason untouched) carry no route and are fixed directly in `SYNTHESIS.md` and `claim-ledger.csv`.

Step 2 confirmed factual mismatches are fixed directly in `SYNTHESIS.md` and the authoritative CSV ledgers even inside sound findings; accuracy workers report substantive wording disagreements to soundness auditors without editing. **Open items** list only external blockers (with what was tried and what closes them).

## 5. Apply fixes and route `→ VERDICT`

- **Unrouted fixes and mechanical slips:** an *analysis* worker applies all unrouted `TEXT` entries and confirmed Step 2 factual/page/quote slips directly in `SYNTHESIS.md` and `claim-ledger.csv`, confirming every edited number/quote against the primary file or log, and marks the corresponding items `resolved:` in `work/audit/soundness.md`. Do not spawn another fresh full-paper soundness auditor for mechanical slips or qualifier fixes.
- **Before verdict re-runs (if any `→ VERDICT` entry exists):**
  - Challenge every `EVIDENCE` entry adding or changing a calculation or source reading: log in `battery-manifest.csv`/`results.csv` (`row_role` per `../review/references/construction-validity.md`, `validity` per Rule 6), build packet with `../review/scripts/build_challenge_packet.py --findings <ids>` (`--module <name>` if needed), and have a *mechanical* worker re-run numerical challenge rulings before relying on them.
  - Only if the chain map itself was missing or ruled misfit and verdict relies on it, have `claims`'s chain-synthesis agent rewrite `analysis/claims/chain-map.md`.
- **Run `review/verdict` once fresh**, scoped to routed `CHANGELOG.md` entries (unscoped only if step 1 added stages or > half of findings are touched), with `work/audit/soundness.md`. New or split claim rows are drafted `provisional` by `claims` and challenged once (`check_inference.py` clean) before verdict. Verdict must answer each ruling on its ground, updating `SYNTHESIS.md` and `claim-ledger.csv` (removing any `withdraw`-ruled finding from `SYNTHESIS.md`).
- **Verify rewritten substantive findings once:** the soundness auditor (or one fresh auditor if that context ended) checks only the rewritten findings/passages once and updates `work/audit/soundness.md` (`resolved:` + `Status: SOUND`).
  - If minor mechanical slips remain in the rewritten text (wrong page, rounding slip, typo), fix them directly against the primary file/log and mark them resolved — never freeze the run `INTERIM` over wording/number slips.
  - If verdict answered a substantive ruling from the primary evidence and the auditor still disagrees, do not loop back to verdict again: for a load-bearing headline dispute, one third *verdict*-tier agent breaks the tie once; otherwise verdict's evidence-backed ruling stands, log the competing view concisely in `CHANGELOG.md` (and in `SYNTHESIS.md` closing limits if it materially qualifies a headline), mark the soundness item `resolved:`, and continue.
  - If no fresh context can start at all, set `INTERIM  # no independent context` in `HANDOFF.md` and keep `Replication: OPEN`.

## 6. Final sweep and `Replication:` rating

Grep `SYNTHESIS.md` (excluding `## Moves and rulings`) and operator text for draft residue, run history, and bare locators/IDs (first-pass review limits stay). Do not propagate settled wording tweaks or withdrawn findings backwards into old stage reports, module reports, or `chain-map.md`.

A separate *analysis* worker that made none of the corrections sets `Replication:` under `## Status` in `SYNTHESIS.md` from the soundness record and re-run logs (re-running only where a correction changed scripts/data/numbers):
- `TRUSTWORTHY`: every load-bearing result re-ran clean matching `SYNTHESIS.md` and print, AND `work/audit/soundness.md` is closed (`Status: SOUND`, no unresolved findings; undeposited author materials do not block).
- `UNSOUND`: a load-bearing result fails, or an unresolved `rebuild`/`withdraw` finding bears on a `headline` claim or lead ordering.
- `OPEN`: anything else, with `open because: <what was not re-run or settled, and why>` under `## Status`.

## 7. Handoff

Close resolved `ERRATA.md` items (`status: closed`, `resolution:`), applying `finding-bearing: no` slips in `SYNTHESIS.md` / `claim-ledger.csv`. Write `HANDOFF.md`:
- `status:` `COMPLETE` only with `## conflicts: none`, no `INTERIM`/`provisional` rows in `claim-ledger.csv`, `work/audit/soundness.md` closed with no open rulings, and `Replication: TRUSTWORTHY` (or `OPEN` with `open because:`); else `INTERIM`/`BLOCKED` with `# reason`. Match `SYNTHESIS.md` `## Status` to the same word.
- `audit:` date.
- `## inputs`: accepted evidence paths (including `SYNTHESIS.md`, `claim-ledger.csv`, `work/audit/soundness.md`, and audit scripts/logs; apparatus files need no entry).
- `## primaries`: article, appendix, `review/extracts/`, working papers, deposit.
- `## excluded`: `path | disposition | evidence` (`superseded | withdrawn | exploratory | unresolved | not-evidence`; `unresolved` bars `COMPLETE`; exclude step 1–2 working logs as `not-evidence`).
- `## conflicts`: `none` (only after verifying zero contradictions across accepted authoritative outputs; note adopted simulation run or historical untouched stage/challenge reports in plain prose, not list items) or unresolved conflicts.

Run `../review/scripts/check_manifest.py --root <job>` **after** writing `HANDOFF.md` and fix any failure or lower status. Run `../review-digest/scripts/build_manifest.py HANDOFF.md`, then report plainly.

## Short paths

- **New evidence on an audited review:** save scripts/logs under `work/` with index → add `CHANGELOG.md` entry → run `check_inference.py`, `check_coverage.py`, and steps 2–3 on new/changed material → scoped verdict re-run if finding-bearing (direct edits to `SYNTHESIS.md`/`claim-ledger.csv` otherwise) → update `HANDOFF.md`, run `check_manifest.py`, rebuild manifest, report plainly.
- **Digest erratum (`ERRATA.md`):** run steps 3–7 on the named finding(s) only and close with a checkable `resolution:`.
- **Pre-soundness audited review (no `work/audit/soundness.md`):** run step 3, then steps 4–7 for any changes, backfilling `kind` in `claim-ledger.csv` and any missing modules in `module-walk.md`.
- **Re-audit of a finished review:** do the re-audit work first (updating `CHANGELOG.md`, `SYNTHESIS.md`, `claim-ledger.csv`, and `work/audit/soundness.md`), then update `HANDOFF.md` and rebuild `HANDOFF.manifest.json` once at the end (lowering status to `INTERIM` only if unresolved work remains). Never edit `ISSUES.md`; tell the operator to recompile the stale digest if any finding changed.
