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
  version: "0.9.25"
---

# Audit a review

Answers one question: **is what the review says true?** Checks three failure modes:
1. **Incomplete:** missing stage, exhibit, claim, or script.
2. **Inaccurate:** wrong number, quotation, page, or row.
3. **Unsound:** traceable numbers and quotes whose conclusion still misreads the paper, fails logically, applies an unfitting test, or ignores the paper's reply — in either direction (including claims passed without valid support).

Soundness is the main judgement; downstream digest readers see only the article and digest, not scripts and logs. Working files go under `work/audit/`. Files written outside `work/audit/`: `CHANGELOG.md` (append-only), `coverage.csv`, `coverage-na.csv` (NA rulings), `inference-superseded.csv` (superseded scripts), `HANDOFF.md`, `HANDOFF.manifest.json`, and in-place corrections to review files (`SYNTHESIS.md`, ledger, chain map, stage/module reports) so they read as if right first time. List scripts superseded by manual ledger fixes in `HANDOFF.md`. Agent tiers follow `../review/references/coordinator-protocol.md` (completeness/accuracy = *mechanical*; rebuilds = *analysis*; soundness audit and verdict re-runs = *verdict*). A second worker confirms any mismatch. Report plainly (`../review/references/reporting-to-the-operator.md`).

## Ground rules

- **Verify against primary files only** (printed page, script, log, deposit); agreement between review files proves only copying.
- **Reproduction is not validity:** re-running confirms accuracy; soundness tests whether the calculation supports the finding.
- **Same bar both ways:** never withdraw a verified error to please authors, and never keep an unfair objection because it took work.
- **Fixes produce evidence:** never clear a check by editing text alone or fix away a real finding.
- **Back up before re-running:** local `git init` (gitignoring licensed data, PDFs, deposits) or copies in `work/audit/before/` (noted in `CHANGELOG.md`); archive gitignored logs first; never re-run a script that appends to a ledger in place.
- **Run unattended:** settle pauses by rule, log the call, continue. Another live session leaves the audit `INTERIM`; dead-worker orphans may be stopped.

## 1. Completeness

A *mechanical* worker lists gaps without deciding; an *analysis* worker executes missing work (never merely list gaps open). Read `ERRATA.md` first: open `finding-bearing: yes` items go to step 3; `finding-bearing: no` slips join the corrections list.

- **Stages & artefacts:** verify all four stage reports (`paper`, `code-and-data`, `claims`, `challenge`), `SYNTHESIS.md`, `drift-table.md`, `robustness-claims.csv`, `formula-map.csv`, `battery-manifest.csv`, `results.csv`, `source-coverage.csv`, `module-walk.md`, fired module reports, `chain-map.md`, `claim-ledger.csv`, two-sided `challenge-REPORT*.md`, and `test:` on every `holds` row. Rebuild anything missing.
- **Consistency & inference:** run `../review/scripts/check_manifest.py --root <job>` and `../review/scripts/check_inference.py --root <job>`. Fix inference failures by running the valid estimator (never tag as robustness to clear the gate); log superseded historical scripts in `inference-superseded.csv` (`path,reason,replaced_by`).
- **Printed surface & deposit:** run `scripts/check_coverage.py --root <job>`. Fix failures by deriving the row, proving `BLOCKED`, carrying uncovered `CONTRADICTED` robustness rows or `differs`/`not-implemented` `formula-map.csv` rows into `SYNTHESIS.md`, or recording a reasoned ruling in `coverage-na.csv` (`ref,reason`). Hand-check untagged display equations against `formula-map.csv`, prose-only exhibit warnings against ledger rows, and `QUALIFIED` robustness warnings for undisclosed print contradictions.
- **Challenge rulings & claims:** confirm every `ADD`, `WRONG`, and `STANDS WITH CHANGES` ruling was either adopted across affected files or set aside with a reason under `## Moves and rulings` (do not override verdict rejections here; step 3 tests their reasoning). List in `CHANGELOG.md` every stage/module report, chain map, or ledger note still carrying superseded wording for step 6. Have a worker re-read abstract, introduction, and conclusion (or opening/closing sections) to confirm every distinct load-bearing claim—plus every `CONTRADICTED` row and headline-narrowing `QUALIFIED` row in `analysis/paper/robustness-claims.csv`—maps to `claim-ledger.csv` and `SYNTHESIS.md` (adding pages to existing rows or opening new rows for genuine omissions).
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

**Who does it:** fresh *verdict*-tier agents that wrote none of the review and did not follow steps 1–2. Each reads the published article (and relevant appendix) in full *before* opening any review file. One auditor evaluates the review as a whole; on long reviews split remaining findings (~15–20 blocks each) into `work/audit/soundness_parts/`, joined by the coordinator into `work/audit/soundness.md`. Resolve auditor disagreements via a third auditor or step 5's challenge group (never the coordinator).

**Scope:** every `D`-finding and `F`-finding in `SYNTHESIS.md`; every `headline` and `supporting` row of `claim-ledger.csv` (and finding-bearing `peripheral` rows); relied-on chain-map findings; `### Opening section`; and `### Whole review`. Audit a claim row together with the finding that decides it (naming both in the heading); every `holds` row gets its own block. Audit other statements (status, estimator table, data integrity, limits, stage/module text) where a fault is found or alleged, inside the affected finding's block or `### Whole review`.

**Questions:** read and apply all seven questions of `../review/references/soundness.md` directly against the paper and evidence files (1 Reading, 2 Reasoning [*Alone*/*Together*/*Cured*], 3 Fit, 4 Reply, 5 Strength and scope, 6 Review's own calculations — open scripts and data definitions, 7 Consistency). For every `holds` row, name the failable test on `reasoning:` and inspect every `check_manifest.py` warning (`inference`/placebo/balance rows, unmapped `test:` text, directional movement warnings); plain undeposited statements follow `../review/SKILL.md` Rule 7.

**Whole review (`### Whole review`):** confirm the opening section states the paper's argument recognizably; the leading finding removes most from main claims (verified `error` before comparable `reach`); the recorded kind of argument and chain map fit the paper (`../review/references/chain-map-protocol.md`); and note anything major missed in either direction.

**Record (`work/audit/soundness.md`):** one block per item ("none" if not applicable):

```markdown
### <ID>. <heading as in SYNTHESIS.md, or claim as in ledger> (rows: <ids audited here only, or none>)
ruling: sound | reword | rebuild | withdraw
pages: <paper pages read>
reading: …
reasoning: …
fit: …
reply: …
strength: …
calculations: …
consistency: …
correction: <what must change, or none>
```

Rulings: `sound` (stands), `reword` (conclusion and reason stand; wording/scope/attribution fixed), `rebuild` (conclusion survives in whole/part on a different ground — state both), `withdraw` (does not survive). Missed faults use `### ADD. <title>` with `ruling: add`. `### Whole review` and `### Opening section` close only via `sound` or `operator: keep` (and reflect only their own scope, not individual findings' blocks).

**Closing blocks (update `ruling:` in place — never add a second `ruling:` line):**
- *Corrected & re-read:* set `ruling: sound`, update heading/answers for current text, append `corrected: <first ruling> — <what was wrong and changed>` (plus `was: <old heading>` if retitled; keep one `corrected:` line per change).
- *Withdrawn:* keep `ruling: withdraw` and finding ID once removed from `SYNTHESIS.md` and any originating stage/module report or chain map. Ledger-row blocks cannot close as `withdraw` while the row stays in the ledger (correct row and rule `sound`).
- *`ADD`:* if adopted as new finding, retitle with finding ID, set `ruling: sound`, add `corrected: add — adopted`; if folded into an existing finding, merge answers with `corrected: add — adopted into this finding` and delete the `ADD` block; if verdict's rejection is accepted, set `ruling: withdraw` with reason.
- *Verdict refuted ruling:* set `ruling: sound` with `answered: <first ruling> — <why wrong>` (use both `corrected:` and `answered:` if partially right).
- *Edited after `sound`:* an auditor who did not write the edit re-reads and updates answers with `corrected: sound — <what changed>`.
- *Operator override (step 5):* leave auditor's ruling intact and add `operator: keep — <their reason> (<yyyy-mm-dd>)` beneath it, ONLY from an explicit operator message (never unattended).

## 4. Corrections (`CHANGELOG.md`)

Append-only dated entries (`file · location · old → new`), ordered by consequence; record later outcomes as new dated entries. Tag `EVIDENCE` (new/changed number, run, or source reading) or `TEXT` (wording/argument on existing evidence). Every non-`sound` ruling gets an entry citing its soundness block.

Add `→ VERDICT` whenever an entry could change a finding's conclusion or reason (including a qualifier restoring/changing which test carries it), a claim's `holds`/`ground`/`kernel`, a `D`-finding, lead ordering, or any sentence in the opening section (a rebuilt argument with no new number is `TEXT → VERDICT`). Pure qualifier/attribution `reword` fixes outside the opening section that leave conclusions and reasons untouched carry no route.

Hunt every correction (including step 5 slips) across stage/module reports, chain map, ledger, and `SYNTHESIS.md` for step 6 propagation (routed ones wait until verdict decides). Never edit challenge reports: add a dated header note for overturned rulings or misstatements. Step 2 confirmed factual mismatches are fixed even inside `sound` findings (then re-read per step 3); accuracy workers report wording disagreements to soundness auditors without editing. **Open items** list only operator calls and external blockers (with what was tried and what closes them).

## 5. Route `→ VERDICT`

Before verdict re-runs:
- Apply unrouted `TEXT` entries (passages with both unrouted and routed edits go whole to verdict).
- Challenge every `EVIDENCE` entry adding/changing a calculation or source reading: log in `battery-manifest.csv`/`results.csv` (`row_role` per `../review/references/construction-validity.md`, `validity` per Rule 6), build packet with `../review/scripts/build_challenge_packet.py --findings <ids>` (`--module <name>` if needed), and have a *mechanical* worker re-run numerical challenge rulings before relying on them.
- If the chain map was ruled misfit, have `claims`'s chain-synthesis agent rewrite `analysis/claims/chain-map.md`.

Run `review/verdict` once fresh, scoped to routed `CHANGELOG.md` entries (unscoped only if step 1 added stages or > half of findings are touched), with `work/audit/soundness.md`. New or split claim rows are drafted `provisional` by `claims` and challenged once (`check_inference.py` clean) before verdict. Verdict must answer each ruling on its ground.

**Check the result once:** a soundness auditor who wrote none of the corrections re-reads every rewritten passage/finding and updates blocks (and verifies each `ADD`). Exceptions:
- *Slips* (wrong page, misquote, dropped qualifier in an otherwise sound finding): list all slips at once with exact checked replacements; blocks stay `reword` until applied, then one fresh auditor verifies the applied edits. **Cap slip-fix re-reads at two rounds:** if slips remain after the second applied check, stop, leave `INTERIM`, and report remaining slips to the operator.
- *New calculation by re-reader:* save script/log, enter in CSVs, check per Rule 6, and challenge before relying on it.
- *Still unsound* (or already decided twice by verdict): do not re-route; log both positions plainly as an open item for the operator and leave `INTERIM`.

**Operator decisions:** if the operator sides with the audit, fix and close normally; if with verdict, add `operator: keep — <reason> (<yyyy-mm-dd>)` beneath the unchanged ruling, leaving `Replication: OPEN` with an `open because:` line naming the dispute (refused beside `TRUSTWORTHY`). If no fresh context can start, set `INTERIM  # no independent context` in `HANDOFF.md` and keep `Replication: OPEN`.

## 6. Apply and sweep

An *analysis* worker carries settled corrections into stage/module reports, chain map, and ledger, removes `withdraw` findings from originating reports, and logs edits (routed ones after verdict check). Downstream propagation of already-verified fixes into stage/module reports and `chain-map.md` (and deleting `withdraw`-ruled blocks from originating reports) does not spawn another full-paper soundness auditor; any unreviewed substantive edit to `SYNTHESIS.md`, `claim-ledger.csv`, or `chain-map.md` (claims, numbers, scope, quotes, qualifiers, paper replies, attribution, or new page/table citations) is re-read and updated in `soundness.md` by an auditor who did not write the edit. Grep `SYNTHESIS.md` (excluding `## Moves and rulings`), open `CHANGELOG.md` items, and operator text for draft residue, run history, and bare locators/IDs (first-pass review limits stay).

A separate *analysis* worker that made none of the corrections sets `Replication:` under `## Status` in `SYNTHESIS.md` from the soundness record and re-run logs (re-running only where a correction changed scripts/data/numbers):
- `TRUSTWORTHY`: every load-bearing result re-ran clean matching reports and print, AND every `soundness.md` block is closed as `sound` or `withdraw` (with removed findings gone from synthesis and originating reports; no `operator: keep` blocks; undeposited author materials do not block).
- `UNSOUND`: a load-bearing result fails, or an uncorrected `rebuild`/`withdraw` finding (not closed by `operator: keep`) bears on a `headline` claim or lead ordering.
- `OPEN`: anything else, with `open because: <what was not re-run or settled, and why>` under `## Status`.

## 7. Handoff

Close resolved `ERRATA.md` items (`status: closed`, `resolution:`), carrying `finding-bearing: no` slips upstream. Write `HANDOFF.md`:
- `status:` `COMPLETE` only with `## conflicts: none`, no `INTERIM`/`provisional` rows, no open soundness ruling, and `Replication: TRUSTWORTHY` (or `OPEN` with `open because:`); else `INTERIM`/`BLOCKED` with `# reason`. Match `SYNTHESIS.md` `## Status` to the same word.
- `audit:` date.
- `## inputs`: accepted evidence paths (including `work/audit/soundness.md` and audit scripts/logs; apparatus files need no entry).
- `## primaries`: article, appendix, `review/extracts/`, working papers, deposit.
- `## excluded`: `path | disposition | evidence` (`superseded | withdrawn | exploratory | unresolved | not-evidence`; `unresolved` bars `COMPLETE`; exclude step 1–2 working logs as `not-evidence`).
- `## conflicts`: `none` (only after verifying zero contradictions and consistent numbers across evidence files; note adopted simulation run or untouched challenge rebuilds in plain prose, not list items) or unresolved conflicts.

Run `../review/scripts/check_manifest.py --root <job>` **after** writing `HANDOFF.md` (soundness and status gates enforce fully only once `HANDOFF.md` says `COMPLETE`) and fix every failure or lower status. Run `../review-digest/scripts/build_manifest.py HANDOFF.md`, then report plainly.

## Short paths

- **New evidence on an audited review:** save scripts/logs under `work/` with index → add `CHANGELOG.md` entry → run `check_inference.py`, `check_coverage.py`, and steps 2–3 on new/changed material → scoped verdict re-run if finding-bearing (direct text edits otherwise) → update `HANDOFF.md`, run `check_manifest.py`, rebuild manifest, report plainly.
- **Digest erratum (`ERRATA.md`):** run steps 3–7 on named findings only and close with a checkable `resolution:`. Uncovered faults become `ADD` blocks (or close explaining why not a fault); statements outside numbered findings follow step 3's unblocked-statement rule.
- **Pre-soundness audited review (no `work/audit/soundness.md`):** run step 3, then steps 4–7 for changes (rebuilding and fixing one number table first if a ruling exposes a numerical slip). Backfill the three schema requirements enforced at `COMPLETE`: (1) add any newer modules to `module-walk.md` (running any that fire from disk evidence; keep verdict scoped unless a new finding emerges), (2) populate `kind`, bare `status`, and `test:` on `holds` rows in `claim-ledger.csv`, and (3) backfill `sd`/`min`/`max`/`n` in `moments.json` files (or `exempt: outcome is a single figure`).
- **Older soundness record:** run `check_manifest.py --root <job>`, fix failures and soundness warnings, re-rule only blocks whose text or required fields drifted, then run steps 4–7.
- **Any re-audit of a finished review:** begin by setting `status: INTERIM  # re-audit in progress` in `HANDOFF.md` AND both `INTERIM` and `Replication: OPEN` under `## Status` in `SYNTHESIS.md` (so Check 14 sees both files agree during the re-audit), resetting them in steps 6–7. Never edit `ISSUES.md`; tell the operator to recompile the stale digest if any finding changed.
