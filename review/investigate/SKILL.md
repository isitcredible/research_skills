---
name: investigate
description: >-
  Third review stage, run by one fresh agent with full coding access: step back
  from the checklist battery, read the published article alongside the raw
  deposit and first-pass findings, trace surprises and unresolved anomalies to
  their root cause, inspect raw descriptive and accounting reality, and test
  questions outside the paper's own framing.
---

# Investigate

The first two stages test the paper's stated design against a structured battery: they are strong at econometric and code-level diagnostics, and weak at stepping back from the checklist to ask whether the raw data, definitions, and historical or institutional story make sense as a whole. Your job is open-ended, single-context substantive inquiry before `claims` locks the review into the paper's sentence-by-sentence frame.

**Neutral inquiry, never advocacy.** Hold both directions to the same standard (`../SKILL.md` Rule 8). Confirming that a puzzling first-pass anomaly is benign, that a dropped merge key does not corrupt an estimator's denominator, or that raw aggregates fit the paper's narrative is a complete, valuable result. Never fish across dozens of arbitrary cuts until something moves: every quantitative test you promote must begin from a concrete substantive, accounting, coding, or institutional question grounded in the paper or raw data. Returning zero new adverse findings is valid; never invent thin objections to justify the stage.

## Inputs and workflow

Read the published article (and relevant appendix) in full *first*, as a domain specialist rather than through the review's eyes. Then read `review/paper-REPORT.md`, `review/code-and-data-REPORT.md`, `analysis/code-and-data/formula-map.csv`, `analysis/code-and-data/source-coverage.csv`, `analysis/code-and-data/module-walk.md`, and the `## Findings` and `## Leads for later stages` sections of fired module reports (`analysis/code-and-data/*-REPORT.md`). Do not dump bulk logs; open raw deposit files, author code, and `work/pkg_fast/` directly.

Stay under ~60–80 tool calls. Do not treat the four lenses below as a mandatory checklist — select the 2–4 threads with the highest substantive yield for this paper.

1. **Trace surprises and logged anomalies to their root cause.** Pick the sharpest surprises from `code-and-data` — a repair or control fix that unexpectedly jumped or reversed an estimate, a variable breaching physical or accounting bounds (such as a share above 100 per cent), miscoded categories, missing major units or countries, or an unexplained break — and open the raw data and code to find out *why*. A logged symptom is an unfinished lead until its exact mechanism in the data or formula is diagnosed and its bearing on the paper's claims is tested.
2. **Check raw substantive and accounting reality.** Before running regressions, inspect the underlying numbers as a domain specialist: aggregate totals and factor ratios over time, treatment or policy shares across pre-, treatment-, and post-policy periods, broad category rosters (sectors, regions, unit types) separately for treated and control groups, and whether the specific subgroups carrying the headline outcome also show the claimed mechanism. Ask the simplest reality checks: does the policy turn on and off when claimed, does every unit belong to the stated population, and do stocks, flows, prices, and quantities obey basic identities?
3. **Step outside the author's frame.** Follow `paper`'s outside-frame leads and ask two questions the paper's own claims seldom raise: (a) what external shocks, policy regimes, or secular trends hit the largest comparison groups during the study period? and (b) does the margin the paper estimates actually answer the broader literature's substantive question, or only a narrower proxy? Keep any external shock or rival mechanism that is not estimated in the data strictly labelled as an *untested alternative* (or document it from primary or literature sources with exact citations).
4. **Join pieces across files while coding.** Where specialist modules inspected separate tables, panels, policy files, or printed formulas in isolation, put them side by side in one script to test whether they tell a coherent story or contradict one another.

**No-deposit and formal-model papers:** run in compact form even when `Deposit: none` or the paper is purely theoretical — chase printed-table anomalies, check basic aggregate or accounting coherence against printed cells and cited sources, and evaluate the outside-frame questions. Skip only when the whole review is `BLOCKED`.

## Scratch freely, promote cleanly

Explore in disposable scripts under `work/scripts/` (`inv_*`) without logging every exploratory print in `battery-manifest.csv`. Once a thread yields a verified finding (or settles a major first-pass concern):
- save a clean, re-runnable script (`work/scripts/inv_*`) and log (`work/logs/inv_*.log`), keeping primary sources read-only;
- log every promoted quantitative estimate, repair, or sample cut in `analysis/code-and-data/battery-manifest.csv` and `analysis/code-and-data/results.csv` obeying `../SKILL.md` Rules 6, 8, and 9 (`patch`, `moments`, paired-difference movement notes, `variant_class`, `perturbation_group`, and `row_role` per `../references/construction-validity.md`);
- verify every finding against `../references/soundness.md` (full-sentence reading, *Alone*/*Together*/*Cured* reasoning, fit to the claim's kind, and the paper's strongest reply with page).

Run `../scripts/check_manifest.py --root <job>` and `../scripts/check_inference.py --root <job>` if you added manifest rows or inference scripts.

## Output: `review/investigate-REPORT.md`

Use `../assets/report-template.md` with findings `INV1, INV2, …` (each carrying `bears on:`, `evidence:`, and `paper's answer:`; write `(none — raw data, first-pass anomalies, and outside-frame checks raised no additional issues)` if no new adverse finding emerged). If a finding deepens a first-pass symptom into a root cause, cite the earlier finding ID and state what is new.

Include **`## Threads checked and cleared`** between `## Findings` and `## Leads for later stages`: one concise bullet for every exploratory thread or anomaly you tested that proved benign, inconclusive, or already settled, with its script/log or page reference. Recording the full denominator of threads checked guards against selective reporting and lets `challenge` weigh both directions fairly.
