---
name: review
description: >-
  Review and replication of an academic paper. Reads the paper and its
  version history, audits the code against the text, executes the replication
  package, audits how the data were built, challenges every finding in a fresh
  context, and records what the evidence establishes claim by claim. Use when asked
  to review a paper, audit a draft, or start a replication.
metadata:
  version: "0.9.19"
---

# Review

Establishes what an academic paper's evidence supports, claim by claim. Inputs: published article, online appendix, earlier drafts, and replication package (`references/coordinator-protocol.md`). Outputs: `SYNTHESIS.md`, `analysis/claims/claim-ledger.csv`, and stage reports. `audit-review` checks the run; `review-digest` distils an HTML digest; when Stata or MATLAB is unavailable, `code-translator` translates the deposit.

**Stance.** The strongest critique is *"the data and analysis do not provide good evidence for the claim."* Assert the gap, never the negation. A full investigation finding no fault is valid, reported as survival. The review records what holds and assigns no severity (assigned in `review-digest`).

**Coordination and chat.** Coordinators read `references/coordinator-protocol.md` before starting. Operator updates follow `references/reporting-to-the-operator.md`: brief progress notes after each stage without pausing, and a plain final summary (no IDs, status codes, or check lists).

## Rules binding every stage

1. **The printed article is the record.** Check every PDF title page (volume/DOI = published; series/number = working paper; "Online Appendix" = appendix). Claims and numbers resolve to published article and appendix, never working papers.
2. **Coverage is a list, not an impression.** The formula map, battery manifest, module walk, and claim ledger record what was checked.
3. **Every reported number traces to a saved script and log**, re-run clean before citing.
4. **Pin every paper number, quotation, and page to the printed page image** (`Table 3 col 2, p. 2246`) — never package output, drafts, or memory. Keep qualifying clauses ("In our model", "of final goods"). Compare like for like (specification, sample, clustering) or state what differs.
5. **A blocked stage still reads the print.** Check printed cells even when code cannot run; a printed null under the paper's preferred estimator needs no code.
6. **Review-built calculations are unvalidated until checked** (repairs, new controls, splits, recodes, resamples).
   - Copy shipped code and patch only defective lines (if no code ships, write in `work/scripts/`); repair shipped data on a copy and save the diff.
   - Save `moments.json` (`assets/moments.json`) comparing baseline and variant outcome mean, SD, min, max, and N (exempt only when sample and outcome are unchanged, e.g. pure added controls or component splits).
   - Code-execution repairs follow the same rule: run unmodified first and diff; if it moves a number past reproduction tolerance, it is a variant, not the deposit's result. Exception: the validated fast copy (`work/pkg_fast/`, `references/fast-execution.md`).
7. **Status words (review files only, never operator chat).**
   - `COMPLETE`: every applicable check ran and was inspected.
   - `INTERIM`: feasible required work remains unfinished, named; rolls up to stage and run.
   - `BLOCKED`: nothing can be anchored, with exact evidence.
   - *Unverifiable as published* (`unverifiable`): undeposited materials — a finding against the paper, not `INTERIM`.
   - `unverified-here`: source unobtainable after every route or waived by the operator — review caveat only, not a finding or `INTERIM` once waived.
8. **Two-sided evidentiary bar.** Evidence for and against meets the same bar; tests that cannot fail support nothing. State precision at the design's required inference level.
   - **Power, precision, and nulls:** Never compute observed (post-hoc) power — power evaluated at an estimator's own observed point estimate and SE is a monotone transform of its *p*-value and adds nothing. Judge whether a reviewer-added test is uninformative by its 95% CI overlap with the baseline, SE inflation, or (for non-Wald tests) its design MDE / simulated power over externally grounded plausible effects (`references/construction-validity.md`); low-power non-rejection says nothing. Nulls rule out only values outside their 90% equivalence interval (never MDE ranges) and show negligibility only inside a threshold fixed before results, a cost–benefit break-even, or an external benchmark (`references/claim-grading-cases.md` §5).
   - **Weak identification:** A two-sided unbounded weak-IV-robust set, or insignificant first stage at the deciding level, establishes neither magnitude nor causal sign (at most reduced form remains).
   - **Exemptions:** Corrections of the paper's own estimand (bug fixes, the paper's printed method as written, or required inference with unchanged sample/controls) keep only the support the corrected estimate gives, regardless of power.
   - **Inference charges & scope:** Quantify inference flaws with re-estimated SE ratios and significance shifts (or design effects at a stated ICC without data). SEs cover sampling error only; name dominant measurement or specification error.
   - **Design & disclosures:** Use the specification the design's literature requires. Engage stated author justifications on their own terms; check print–code mismatches against disclosures and quantify them on printed cells before counting against claims.
9. **Few clusters or shocks.** Lead with cluster jackknife (`CV3`, re-fitting controls and non-cluster FEs inside each leave-out), then `WCR-S` beside `WCR-C` (never bare `WCR-C`), and randomization inference for few treated clusters or shift-share shocks (`references/designs/few-clusters.md`, `references/construction-validity.md`; enforced by `scripts/check_inference.py`).
10. **Name the substance, never bare locators or IDs.** Write "the wage simulation (Section 3.6, p. 48)", never "§3.6", "Stage 1 §2", or bare "CL08" as a noun.

## Job tree and source protection

```
<job>/
├── 00_INTAKE.md · AGENTS.md · PROGRESS.md · packet PDFs · 04_replication_*/ · lit/
├── review/    paper-REPORT.md · code-and-data-REPORT.md · claims-REPORT.md ·
│              challenge-REPORT*.md · deposit-inventory.json · extracts/
├── analysis/  paper/{drift-table.md, robustness-claims.csv}
│              code-and-data/{formula-map.csv, battery-manifest.csv, results.csv,
│                             source-coverage.csv, module-walk.md, <module>-REPORT.md}
│              claims/{chain-map.md, claim-ledger.csv}
├── work/      pkg/ · pkg_fast/ · scripts/ · logs/ · results/ · challenge/
└── SYNTHESIS.md
```

**Primary sources are read-only:** never edit `04_replication_*/`, `lit/`, or external archives. Copy small external sources to `lit/` (log origins in `lit/ACQUISITION.md`); read large collections in place. Write all derived files under `work/`; never write to `/tmp`, overwrite an input, or run in-place transforms (`mogrify`, `sed -i`). Run review-added bootstraps from `work/scripts/`.

## Stages

Run in order; decide applicability per result family (`NOT_APPLICABLE`, with reason).

1. **`paper/`** *(analysis)*: version history, printed-exhibit consistency, research-design critique (`paper/SKILL.md`).
2. **`code-and-data/`** *(analysis + fired modules)*: code vs text, fast execution and reproduction, data audit, fragility battery (`code-and-data/SKILL.md`).
3. **`claims/`** *(analysis)*: bounded chain-map subagent (`references/chain-map-protocol.md`), driver decomposition, initial `claim-ledger.csv` (`claims/SKILL.md`).
4. **`challenge/`** *(verdict)*: fresh rebuild from pristine deposit in both directions via `scripts/build_challenge_packet.py` (`challenge/SKILL.md`).
5. **`verdict/`** *(verdict)*: one fresh agent writes `SYNTHESIS.md` and finalizes `claim-ledger.csv` (`verdict/SKILL.md`).

Reports use `assets/report-template.md`; worked cases in `references/worked-cases.md`; methods notes in `references/methods/`.
