---
name: review
description: >-
  Review and replication of an academic paper. Reads the paper and its
  version history, audits the code against the text, executes the replication
  package, audits how the data were built, challenges every finding in a fresh
  context, and records what the evidence establishes claim by claim. Use when asked
  to review a paper, audit a draft, or start a replication.
metadata:
  version: "0.10.1"
---

# Review

Establishes what an academic paper's evidence supports, claim by claim. Inputs: published article, online appendix, earlier drafts, and replication package (`references/coordinator-protocol.md`). Outputs: `SYNTHESIS.md`, `analysis/claims/claim-ledger.csv`, and stage reports. `audit-review` audits the run for completeness, accuracy, and soundness; `review-digest` distils an HTML digest; when Stata or MATLAB is unavailable, `code-translator` translates the deposit.

**Stance.** The strongest critique is *"the data and analysis do not provide good evidence for the claim."* Assert gaps, never negations; say *contradicted* only when a verified fact or an estimate at the deciding inference level excludes the claim. Survival under full testing is a valid result. Assign no severity here (`review-digest` does that).

**Soundness over traceability.** Traceability to logs and pages is necessary but insufficient: a traceable finding can still misread the paper, fail logically, or apply a test the claim's kind does not owe. Every stage answers for the soundness of what it writes (Rule 11).

**Coordination and chat.** Read `references/coordinator-protocol.md` before starting. Follow `references/reporting-to-the-operator.md`: brief progress notes after each stage without pausing, and a plain final summary (no IDs, status codes, or check lists).

## Rules binding every stage

1. **The printed article is the record.** Check every PDF title page (volume/DOI = published; series/number = working paper; "Online Appendix" = appendix). Resolve claims and numbers to the published article and appendix, never working papers.
2. **Coverage is a list, not an impression.** The formula map, battery manifest, module walk, and claim ledger record what was checked.
3. **Every reported number traces to a saved script and log**, re-run clean before citing.
4. **Pin every paper number, quotation, and page to the printed page image** (`Table 3 col 2, p. 2246`) — never package output, drafts, or memory. Quote whole sentences where meaning is in question, keep qualifying clauses ("In our model", "of final goods"), read the surrounding paragraph, and compare like for like (specification, sample, clustering) or state differences.
5. **A blocked stage still reads the print.** Check whether printed tables and figures support the prose even when code cannot run; a printed null under the paper's preferred estimator needs no code.
6. **Review-built calculations are unvalidated until checked** (repairs, new controls, splits, recodes, resamples). A calculation is checked (`clean`) once its builder has:
   - reproduced the paper's baseline with the same script before the change;
   - verified from the paper and code that the variant matches the required specification apart from the stated change (sample and N reconciled to print, resampling at the assignment level);
   - saved the patch and moments where sample or outcome changes.

   Rules by kind:
   - **Code & data:** copy shipped code and patch only defective lines (if no code ships, write in `work/scripts/`); repair shipped data on a copy and save the diff.
   - **Moments:** save `moments.json` (`assets/moments.json`) comparing baseline and variant outcome mean, standard deviation (SD), min, max, and N (validated by `scripts/check_manifest.py`; compare SD yourself). Exempt only when sample and outcome are unchanged (`exempt: sample and outcome unchanged` in `moments`, still keeping `patch`). For a single-figure outcome (one percentage or index value), report the figure as mean with `N = 1` (SD, min, and max are not required when `N = 1`).
   - **Code-execution repairs:** run unmodified first and diff (or compare with print if unmodified code cannot run); if the repair moves a number past reproduction tolerance, treat it as a variant. Exception: the validated fast copy (`work/pkg_fast/`, `references/fast-execution.md`).
   - **Corrections from printed cells:** confirm inputs against page images, verify the formula on simulated data with a known answer, and recover any implied printed quantity (or state none exists). Label as computed from printed cells and pass a lead to `code-and-data` if data exist.
7. **Status words** (record labels for review files only; never expose in operator chat):
   - `COMPLETE`: every applicable check ran and was inspected (blocked checks with proof do not prevent `COMPLETE`).
   - `INTERIM`: feasible required work remains unfinished and named; rolls up to stage and run.
   - `BLOCKED`: nothing can be anchored, with exact evidence.
   - `unverifiable`: undeposited materials (a finding against the paper, not `INTERIM`). State which deposit policy applied (journal, year, restricted data; or that it could not be established). Missing deposits neither lower nor raise claim grades by themselves: grade on the print; a claim whose kind owes an unrun test is `not established` (`status = untested`); if the review ran the test on the deposit or print, grade on that result and attribute the test to the review; a plain statement resting only on undeposited material and uncontradicted in print keeps the grade comparison earns (`status = unverifiable`, naming passages compared in `evidence` and noting any unexplained anomaly).
   - `unverified-here`: source unobtainable after every logged route (caveat on the review, not against the paper); request in final message and reopen if obtained. Exception: in an interactive run where that source alone decides a `headline` claim, hold `INTERIM` until answered or waived (unattended runs use `unverified-here`).
   - `untested-here`: feasible test left unrun under the `claims` stopping rule (`supporting` or `peripheral` rows only; unrun `headline` tests are `INTERIM`).
8. **Two-sided evidentiary bar.** Evidence for and against meets the same bar; tests that cannot fail support nothing. State precision at the design's required inference level.
   - **Variant movement (`references/construction-validity.md`):** test the paired difference $\hat{\beta}_1 - \hat{\beta}_0$ with its own 95 per cent CI on matched cluster resamples or stacked equations (whether the variant's CI covers $\hat{\beta}_0$ decides nothing, and a significant control is not a significant movement). Read the size of movement that would matter from the claim — a change of sign, or of the size or comparison the paper's sentence asserts (default: half the estimate if the sentence asserts an effect without a size; write another figure only with the reason for it). Pre-specify what movement would matter before running and record the threshold, paired movement with its 95 per cent CI, and classification clearly in `notes`:
     1. *Stable*: movement CI excludes every movement that would matter and the effect is not lost. Passed check (even if SE grew).
     2. *Moved* (towards / across / away from zero): movement CI excludes zero and the point movement matters. Give direction and note if the CI reaches immaterial sizes; reserve "collapses", "breaks", "fails", "disappears", "refuted" for movements whose CI excludes negligible shifts (or lost effects).
     3. *Cannot separate*: anything else (undecided; state whether CI excludes zero; grading impact in `claims/SKILL.md`).
     Always report what remains ($\hat{\beta}_1$ and CI).
   - **Lost effect** (when the claim needs $\beta \ne 0$): baseline is distinguishable from zero at the deciding level, variant removes $> 25$ per cent of the baseline estimate, and $|\hat{\beta}_1|$ is smaller than the baseline CI half-width. Never *stable* (*moved* if case 2 holds, else *cannot separate*; details in `references/construction-validity.md`).
   - **Leave-one-out (`subsample`, dropping 1–3 clusters or 1 unclustered unit) & rebuilt measurements:** paired-resample CIs cannot exclude zero on 1–3 dropped clusters, and measurements have no sampling CI. Report baseline and variant estimates (with deciding CIs where applicable) and record the threshold, before/after change, and whether the claim is unaltered, narrowed, or reversed in `notes` (dropping 4+ clusters requires a paired interaction / Gelman–Stern difference test; grade measurements by `references/claim-grading-cases.md` §6).
   - **Power and nulls:** never compute observed (post-hoc) power at an estimate's own point value. Use MDE or simulated power over external plausible effects for non-Wald tests. A null rules out only values outside its 90 per cent equivalence interval against a pre-fixed threshold (`references/claim-grading-cases.md` §5), never MDE ranges.
   - **Weak identification:** an unbounded weak-IV-robust set or insignificant first stage establishes neither sign nor magnitude; if zero lies in the rejected gap and the instrument is valid, record "non-zero effect, sign and size open"; else at most the reduced form remains.
   - **Exemptions:** corrections of the paper's own estimand (bug fix, printed method run as written, or design-required inference with sample and controls unchanged) keep only the support the corrected estimate gives, regardless of power.
   - **Inference charges & disclosures:** quantify inference flaws by SE ratio and significance shift (or design effects at a stated ICC without data); name dominating measurement or specification error. Use literature-required specifications; engage stated author justifications; check print–code mismatches against disclosures and quantify them on printed cells.
9. **Few clusters or shocks (`references/designs/few-clusters.md`).** Fix the deciding method before computing any *p*-value:
   - randomization inference (RI) when assignment was random and treated clusters are few;
   - for any instrumented estimate, the weak-IV-robust set (valid regardless of first-stage strength), built on jackknife inputs when clusters or shocks are few or unequal: the **null-imposed Anderson–Rubin set** (WCR-S `boottest …, ar jk` or delete-one-cluster/shock jackknife AR) decides because `vtf95.mmat` assumes large-$G$ asymptotics, with jackknife VtF reported beside it as a companion (`modules/iv-diagnostics/`); combine RI + AR for randomized few-cluster IV;
   - otherwise CV3. With few treated clusters (guide: $< 10$ on the smaller side), do not read CV3 against $t(G-1)$: use Hansen's adjusted CV3 interval (`jregress`, $\hat{\theta} \pm (t_K/a)\hat{s}_{\text{jack}}$) or Bell–McCaffrey CR2 Satterthwaite (`clubSandwich`), never raw CV3 against Bell–McCaffrey $K$ without $1/a$ (`references/methods/hansen_2026_jackknife_se.md`).
   - In non-random designs with 1–2 treated clusters (where CV3 fails), pre-specify the best-defended method: RI over units (heteroskedasticity-adjusted if sizes/variances differ, stating the exchangeability case in `evidence` and tempering the wording if partial) or conformal/prediction intervals with long stable pre-periods (`modules/synthetic-control-diagnostics/`); only if no method is defensible is the claim `not established` on precision. See `references/designs/few-clusters.md` when a correction leaves zero residual variance.

   Grade on the deciding method and note if another valid method changes the grade. Report in order: CV3 (re-fitting controls and non-cluster FEs in each leave-out), then WCR-S beside WCR-C (never WCR-C bare), plus RI where few clusters are treated or over shift-share shocks. `scripts/check_inference.py` enforces commands and bootstrap variant labels (paper quotes exempt).
10. **Name the substance, never bare locators or IDs.** Write "the wage simulation (Section 3.6, p. 48)", never "§3.6", "Stage 1 §2", or bare "CL08" as a noun.
11. **Every finding is sound (`references/soundness.md`).** Before writing, grading, or passing on any finding (including claims that hold), confirm from the paper itself: accurate full-sentence reading; valid reasoning (the defect defeats or narrows the claim alone or jointly in one combined finding); fit to what the claim's kind owes (`references/design-matrix.md`); survival against the paper's strongest reply; accurate strength ("untested" vs "not established" vs "contradicted"); and explicit attribution + direction for review-built calculations.

## Job tree and source protection

```
<job>/
├── 00_INTAKE.md · AGENTS.md · PROGRESS.md · packet PDFs · 04_replication_*/ · lit/
├── review/    paper-REPORT.md · code-and-data-REPORT.md · investigate-REPORT.md ·
│              claims-REPORT.md · challenge-REPORT*.md · deposit-inventory.json · extracts/
├── analysis/  paper/{drift-table.md, robustness-claims.csv}
│              code-and-data/{formula-map.csv, battery-manifest.csv, results.csv,
│                             source-coverage.csv, module-walk.md, <module>-REPORT.md}
│              claims/{chain-map.md, claim-ledger.csv}
├── work/      pkg/ · pkg_fast/ · scripts/ · logs/ · results/ · challenge/
└── SYNTHESIS.md
```

**Primary sources are read-only:** never edit `04_replication_*/`, `lit/`, or external archives; `challenge` rebuilds from the pristine deposit. Copy small external sources to `lit/` (log origins in `lit/ACQUISITION.md`); read large collections in place. Write all derived files under `work/` (never `/tmp`, never overwrite inputs or run in-place transforms like `sed -i`/`mogrify`). `work/pkg/` is the working copy and `work/pkg_fast/` the fast copy. Run review-added bootstraps from `work/scripts/` (`scripts/check_inference.py` skips `work/pkg/` as author code).

## Stages

Run in order; mark inapplicable result families `NOT_APPLICABLE` with reason. Tiers *(analysis)* / *(verdict)* follow `references/coordinator-protocol.md`.

1. **`paper/`** *(analysis)*: version history, printed-exhibit consistency, kind of argument, research-design critique, and outside-frame leads (`paper/SKILL.md`).
2. **`code-and-data/`** *(analysis + fired modules)*: code vs text, fast execution and reproduction, data audit, fragility battery (`code-and-data/SKILL.md`).
3. **`investigate/`** *(verdict)*: fresh single-context substantive inquiry — traces first-pass surprises and anomalies to their root cause, inspects raw descriptive and accounting reality, and tests questions outside the author's frame (`investigate/SKILL.md`).
4. **`claims/`** *(analysis)*: bounded chain-map subagent (`references/chain-map-protocol.md`), driver decomposition, initial `claim-ledger.csv` (`claims/SKILL.md`).
5. **`challenge/`** *(verdict)*: fresh agent reads the paper, rebuilds evidence from the pristine deposit, and tests findings in both directions from the packet built by `scripts/build_challenge_packet.py` (`challenge/SKILL.md`).
6. **`verdict/`** *(verdict)*: one fresh agent reads the paper, writes `SYNTHESIS.md`, and finalizes `claim-ledger.csv` (`verdict/SKILL.md`).

Reports use `assets/report-template.md`; worked cases in `references/worked-cases.md`; methods notes in `references/methods/`.
