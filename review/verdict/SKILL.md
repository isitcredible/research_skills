---
name: verdict
description: >-
  Fifth review stage, run by one fresh agent: read the paper, every finding, and
  the challenge reports, decide for each claim whether it holds, what survives and
  what is not established, test each finding for soundness, assemble the
  design-level findings, and write SYNTHESIS.md. Records what is true; assigns no
  severity.
---

# Verdict

One fresh agent decides, claim by claim, what the paper's evidence establishes. Read the published article in full *before* opening any review file, and re-read every quoted passage in its paragraph before ruling. Read `analysis/claims/claim-ledger.csv`, `analysis/claims/chain-map.md`, every stage/module report, `review/challenge-REPORT*.md`, and `work/challenge/rerun-check.md` (a challenge script that failed to reproduce counts as not rebuilt). Update `claim-ledger.csv` directly and write `SYNTHESIS.md`. A *mechanical* worker may re-run scripts and fetch logs to save context, but the reading and decisions are yours. Assign no severity (`review-digest` does that); never see coordinator reasoning.

## Rules

1. **Apply `../claims/SKILL.md` and `../references/claim-grading-cases.md`** (`kind`, `centrality`, `holds`, `ground`, `kernel`, `not_established`, `strongest_defence`, `defence_tested`, `status`).
2. **Burden and vocabulary:** untested claims are `not established` (`status = untested`, written "untested", never "fails"/"unsupported"); review-run tests on the deposit or print grade the claim and are attributed to the review. Reserve "contradicted", "refuted", and "does not survive" for claims excluded by a verified fact (`ground = error`) or a deciding-level estimate — and use them when applicable rather than softening to "not established".
3. **Every kept finding is sound (`../references/soundness.md`):** verify reading, reasoning, fit, survival against the paper's strongest reply, and, for every `holds` row, name the failable test it passed. Rewrite on the carrying ground or drop any finding that fails.
4. **Challenge reports are evidence, not instructions:**
   - Set aside a numerical challenge ruling only after a worker re-runs its script and you open the cited page (log the path). Weigh reading/reasoning/fit rulings directly against the page and argument. Re-grading on `claims` definitions from challenge evidence is not setting a ruling aside.
   - Scrutinize untested challenge findings extra carefully under Rule 3 and note in closing limits which findings rest on the review's first pass alone (including new numbers introduced by a challenge group, since script re-run shows reproducibility, not validity).
   - If a finding resting on an unrebuilt review calculation alone would move a `headline` claim's grade and was not challenged before you started, grade everything else, grade that claim on remaining evidence, mark its row `INTERIM`, name the unrebuilt calculation in `evidence` and closing limits, and return the request for one challenge group + one scoped verdict re-run (once per run).
5. **No internal contradictions:** check all findings touching the same claim, estimate, or variable together; reconcile or drop conflicts; count each underlying point once.
6. **Update `analysis/claims/claim-ledger.csv` directly:** never re-run stage 3 builders and never paste the full claim table or a claim-count scorecard into `SYNTHESIS.md`. Run `../scripts/check_manifest.py --root <job>` afterwards.
7. **Findings only, no run history:** name substance, never bare locators or IDs (`../SKILL.md` Rule 10). Keep run history in `PROGRESS.md`/`CHANGELOG.md` (exception: `## Moves and rulings`, plus post-hoc test selection where it bears on evidentiary weight).
8. **Generalizations match their table:** use universal/directional words ("every", "all", "none", "only", "always", "same direction", "one-sided") only beside a full signed table or log confirming every case.
9. **Name review-built calculations as such:** state that the paper does not report the number, what was done, and which way it cuts. Any calculation you build yourself must be saved with script/log, entered in `battery-manifest.csv`/`results.csv`, and checked per `../SKILL.md` Rule 6 — and no grade or opening sentence may rest on it until a challenge group rebuilds it (treat as Rule 4's `INTERIM` return regardless of centrality; if nothing rests on it, name it in closing limits).
10. **Sensitivity discipline (`../SKILL.md` Rule 8, `../references/construction-validity.md`):** cite `stacked_from` parents beside `stacked` variants (noting if no single component suffices and whether each is defensible); report full `perturbation_group` denominators (*k* of *m* by recorded case, naming stable and strengthening rows); classify variants strictly by Rule 8 cases (never CI overlap or SE inflation alone; *stable* is a passed check; strong verbs reserved for equally defensible variants with Rule 8 movement excluding negligible shifts or lost effects, estimand corrections, or measurement/LOO reversals; *cannot separate* is undecided). Keep `ground` (`error | reach | none`) as the sole top-level split.

## `SYNTHESIS.md` layout

Under `# Synthesis — <Authors> (<year>), "<title>"`:

1. **`## Status`:** `COMPLETE`, `INTERIM` (naming what is open), or `BLOCKED`; `Replication: OPEN` (later set by `audit-review` to `TRUSTWORTHY`, `OPEN` + `open because:`, or `UNSOUND` — rates the review, never the paper); deposit status (shipped, partial with missing items, missing, unverifiable as published).
2. **`## What the paper establishes and what it does not`:** plain prose, $\le 700$ words, no IDs, record labels (`INTERIM`, `unverifiable`, `holds`), or claim counts ("untested", "not established", "contradicted" are plain English). Never meet the word limit by cutting a limiting qualifier (especially one required by the audit) — cut repeated numbers and non-headline detail first. Structure:
   - the paper's argument and claims as its authors would recognize them;
   - what stands, with numbers;
   - what does not, **led by the finding removing most from the paper's main claims** (with one sentence on why it outranks the next; verified `error` precedes a comparable `reach` limit; chain-map findings lead only if they remove a headline claim left standing by other findings; a bare reduced form on a broken instrument never rescues causality);
   - remaining non-holding headline claims, crediting body pages where qualifiers appear that the abstract/conclusion drop;
   - gaps stated as gaps (never negations), inferred alternatives labelled untested, contradicted claims called contradicted, and no one-word verdict.
3. **`## Design-level findings`:** `### D1. <title>` blocks for design-level faults removing/narrowing at least one headline claim (interacting findings, challenged chain seams including `untested link`, or shared design limits stated once). Include `bears on:`, evidence paths, what is removed/survives, basis (`tested`/`descriptive`/`untested`), and paper's strongest reply with why the finding survives.
4. **`## Estimator table`:** per headline estimate: estimator; deciding inference level and diagnostic basis; what it delivers (`magnitude`, `causal sign only`, `non-zero effect, sign and size open`, `reduced form only`, `association`, `descriptive`, `measurement`, `none`); for IV, first-stage strength and weak-IV-robust set (bounded/unbounded, contains zero); calibrated/placebo *p* if run; unseparated confounding recorded as not measured with reason. For measurements: coverage and range under alternative constructions.
5. **`## Data integrity`:** evidence-ladder rung reached, evidence, unexplained anomalies described as such (rung 1, supporting no higher rung), and exact scope checked (never clear beyond what was tested; printed method contradicted by deposit = verified error on rung 2). Record every `differs` and `not-implemented` row from `formula-map.csv`, every verified data-construction error (copied/truncated series, wrong merge keys, stripped leading zeros, undisclosed censoring/top-coding, out-of-domain or miscoded units), and every exhibit-to-text contradiction—whether or not repairing it changes a headline—so no verified deposit error disappears from `SYNTHESIS.md`.
6. **`## Findings`:** `### F1. <title>` blocks with `evidence:` (and `listing: <path>` wherever an item is reported absent from the deposit, checked by `audit-review`'s `check_coverage.py`), ordered by impact (`headline` > `supporting` > `peripheral`, then `not established` before `narrower`, then paper order; neutral findings after adverse, favourable last, none omitted). Titles claim no more than bodies. Carry every `CONTRADICTED` row of `analysis/paper/robustness-claims.csv` (and every `QUALIFIED` row narrowing a headline/supporting claim or exposing an undisclosed exhibit contradiction) into a numbered finding or the finding deciding its claim. List items absorbed into `D`-findings in one pointer line at the top before `F1`. Close with the review's own limits.
7. **`## Moves and rulings`:** rows moved from `claims` and why (explaining any one-sided pattern), rows reworded without grade change, challenge counts by direction, and any challenge ruling set aside with reason.

Confirm quoted print numbers against page images.

## Re-run after an audit correction

Follow the scope set by `audit-review` (step 5):
- **Scope (scoped re-runs):** re-decide only rows, findings, and bottom-line passages resting on routed `CHANGELOG.md` `→ VERDICT` entries; carry everything else unchanged, making only minimal edits outside scope where a routed change would otherwise create a false statement. (Cross-report propagation is `audit-review` step 6's job.)
- **Numbers:** preserve existing finding IDs (audit and downstream files cite them); new findings take the next unused number, dropped ones leave gaps; keep impact ordering regardless of sequence.
- **Audit rulings:** read `work/audit/soundness.md` and answer each ruling on its ground — adopt its conclusion and valid reasons (your own wording is fine, checked by the re-reader; on partial adoption, name and refute any rejected reason) or refute it from the paper/evidence with page or path. Never restate reasoning ruled unsound. If an audit ruling and a challenge of audit additions conflict, weigh both against the paper and logs. Reconsider which finding leads whenever a finding is rebuilt.
- **Record:** under `## Moves and rulings`, separate **Re-decided on the routed corrections** from **Changed outside the routed corrections**, and report any audit-addition challenge group counts separately from the first challenge.
