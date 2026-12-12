---
name: review
description: >-
  Review and replication of an academic paper. Reads the paper and its
  version history, audits the code against the text, executes the replication
  package, audits how the data were built, challenges every finding in a fresh
  context, and records what the evidence establishes claim by claim. Use when asked
  to review a paper, audit a draft, or start a replication.
metadata:
  version: "0.9.12"
---

# Review

**What this does.** It establishes what a paper's evidence supports, claim by claim. It reads the paper and its earlier versions, checks the code against the text, runs the replication package, audits how the data were built, has a fresh agent challenge every finding, and then decides what holds.

**What you give it.** A folder with the published article, its online appendix, any working-paper versions, and the replication package (`references/coordinator-protocol.md`, *Intake*, gives the file names).

**What you get back.** `SYNTHESIS.md`, which states what the paper establishes and what it does not, together with the stage reports and ledgers behind it. `audit-review` then checks the run, and `review-digest` turns it into a short digest.

**What you will be told.** A short note after each stage on what the review now knows about the paper, and at the end a plain account of what the evidence shows, what the review could not check, and anything that needs you. No IDs, status words, or lists of checks (`references/reporting-to-the-operator.md`).

**The stance.** The strongest form the critique takes is *"the data and analysis do not provide good evidence for the claim"*. Assert the gap in the evidence, never the opposite claim: asserting the negation is the same overclaim the review exists to catch. A full investigation that finds no fault is a valid outcome, reported as survival.

The review records what the evidence supports and rates nothing. Each claim is recorded as holding, holding only in a narrower form, or not established, with what survives. How much a finding matters to a reader is decided later, in the digest.

**Running a review:** the coordinator reads `references/coordinator-protocol.md` before starting. It covers update checks, intake, dispatching the stages, stage reports, `PROGRESS.md`, how to run things, talking to the operator, and *Agents and cost*.

## Rules that bind every stage

1. **The printed article is the record.**
   - Check every PDF's title page. A journal volume or DOI means published; a series name and number means a working paper; "Online Appendix" means the appendix.
   - Every claim and number resolves to the published article and appendix, never to a working paper's values.

2. **Coverage is a list, not an impression.** The formula map, the ledgers, the battery manifest, and the claim ledger are the record of what was checked. "I looked carefully" is not.

3. **Every reported number traces to a saved script and its log** in the review folder. Re-run each script clean before citing its number.

4. **Pin every number, quotation, and page attributed to the paper to the printed cell or page** (`Table 3 col 2, p. 2246`), and check it against the page image: never against the package's output, a draft, or memory.
   - A quotation keeps its qualifying clause ("In our model", "of final goods"); dropping one attacks a claim the paper does not make.
   - Numbers compared as like for like share specification, sample, and clustering level. A comparison across them says what differs and draws no conclusion that needs them to match.

5. **A blocked stage still reads the print.** A result that cannot be re-estimated still has its printed cells checked. A printed null under the paper's preferred estimator is a finding that needs no code.

6. **A calculation the review builds itself is unvalidated until checked.** That covers a corrected variant, a new control, a split, a recode, or a resample.
   - **Build from the shipped code.** Where code ships, build the calculation as a copy of the shipped code with only the defective lines changed (where no code shipped, write the analysis in `work/scripts/` without a shipped-code patch). Re-deriving from raw inputs silently drops the shipped sample rules.
   - **Repair shipped data the same way.** Copy the shipped tree, change only the defective cells, run the shipped code unmodified, and save the data diff as the variant's patch.
   - **Save a moments file.** It holds the mean, standard deviation, minimum, maximum, and N of the corrected object and the outcome, before and after, as JSON in the layout of `assets/moments.json`. `check_manifest.py` reads its `baseline` and `variant` `outcome_mean` and `outcome_sd` to flag a variant that moves the outcome implausibly far. Only a pure added-control or component-split check whose sample and outcome are unchanged is exempt from writing a redundant identical moments file.
   - **Name the consumers.** When a variant is shared, list every result family that uses it (its `consumers:` line; see `code-and-data/SKILL.md`).
   - **A repair made only to get the authors' code to run is held to the same rule.**
     - Run the unmodified code first and diff every output it produces.
     - A repair is a variant, never the deposit's result, if it moves a number beyond the reproduction tolerance, or moves it off the printed cell where the unmodified code cannot run.
     - The exception is the fast copy that `code-and-data` builds (`work/pkg_fast/`; `references/fast-execution.md`). It replaces the shipped code once it reproduces the printed results or the deposit's own outputs, and the unmodified package is then run only for an exhibit the fast copy fails to reproduce.

7. **Status words mean what they say.** These are record labels for the review's files; they are never used in messages to the operator.
   - `COMPLETE`: every applicable check ran and its output was inspected.
   - `INTERIM`: required work the review can still do is unfinished, and it is named. That includes a stage the harness cannot start and a source awaiting the operator's access.
   - **Undeposited materials:** work whose materials the authors never deposited is recorded *unverifiable as published*. That is a finding, not an `INTERIM` gap.
   - **Unobtainable or operator-waived sources:** a cited source still unobtainable after every acquisition route, or explicitly waived by the operator (such as a registration-gated third-party survey the operator chooses not to fetch), is recorded `unverified-here`. That is a limit on the review (placed in Caveats), not a finding against the paper and not an `INTERIM` gap once waived.
   - `BLOCKED`: nothing can be anchored; give the exact evidence.
   - **Status rolls up.** One `INTERIM` check makes its stage `INTERIM`, and one `INTERIM` stage report or claim-ledger row makes the run `INTERIM`.

8. **A test counted for or against the paper must be able to count.** Evidence for the paper meets the same bar as evidence against it. A test that could not fail supports nothing. State strength and precision at the inference level the design's literature requires, and name that level.

   A mismatch between print, prose, and code needs no power or specification check. Check it against the paper's own disclosures and errata, and where the code runs, measure its effect on the printed cell before counting it against a claim.

   Record three things beside every test.

   - **Power, equivalence, and the scope of the uncertainty.**
     - **Power.** Where no formula exists, simulate power against the paper's own estimate. A low-power or degenerate test says nothing by failing to reject.
     - **What a null rules out.** A null, the paper's or the review's, rules out only values outside its equivalence interval: the 90 per cent interval for a 5 per cent test, at the design's inference level and method. Never use a minimum-detectable-effect range.
     - **When a null shows an effect is negligible.** Only inside a threshold set before the results, a break-even point, or an external benchmark (`references/methods/fitzgerald_2026_equivalence_testing.md`, `references/claim-grading-cases.md`). Otherwise state the outer bound in the outcome's units.
     - **An unbounded weak-identification-robust set measures no magnitude.** When it is unbounded on both sides, or the first stage is insignificant at the deciding inference level, it establishes no causal sign either. At most the reduced-form association remains. Say what the data cannot show, with the numbers; never a double negative or "not refuted".
     - **Corrections of the paper's own estimate are exempt.** That covers its own estimand under the inference it requires, its printed method as written, and a fix to a code or transcription bug that leaves its sample, controls, and estimand unchanged. Each keeps only the support the corrected estimate gives, whatever its power.
     - **Charges about inference.** Quantify them with the re-estimated ratio of standard errors and whether significance flips, never from reading the code alone. The `paper` stage, which runs no code, states the design error and a design effect at a stated intra-cluster correlation, labelled unquantified, and passes the re-estimate to `code-and-data` as a lead. Without deposited data, state the design error and the cluster count from the print, and give a design effect only at a stated intra-cluster correlation, labelled unquantified.
     - **What an interval leaves out.** A tight standard error covers sampling error only. Where measurement or specification error dominates, name what the interval leaves out.
   - **The specification the design's literature requires.** For example, a shift-share shock leave-out keeps the recomputed exposure-sum control; with complete shares, that is the dropped shock's share (`modules/shift-share-diagnostics/SKILL.md`). A mis-specified test is the review's error, whatever it returns. Depart from convention only when a construction shows its premise fails here, and report the conventional version beside it.
   - **What the paper already did.**
     - **Choices the paper states and justifies** are engaged on their own terms: rebut the check, or show the alternative is at least as defensible. Never count one as an omission.
     - **A printed test** is evidence once it is reproduced.
     - **A test that cannot be run** is unverified, but is still read on its printed terms.
     - **A test that does not reproduce, or whose code contradicts the text,** is itself a finding.

9. **With few clusters or few shocks: jackknife first, then a restricted wild bootstrap; randomization for shift-share.**
   - **CV3 leads when the effective number of clusters is small.** The wild cluster bootstrap is not the default answer to few clusters. CV3 re-fits every control and non-cluster fixed effect inside each leave-out; never partial them out once on the full sample.
   - **The restricted wild bootstrap comes second, led by WCR-S.** In Stata, `boottest …, jk noci` at zero, followed immediately by `assert !missing(r(p))`; in R or Python, `bootstrap_type = "31"`. Always run WCR-C and report it beside WCR-S. Plain `boottest` (WCR-C) is never cited alone.
   - **Invert non-zero nulls and Anderson–Rubin sets** over a grid on the transformed outcome, and cite every bootstrap with its variant.
   - **Few treated clusters or few effective shocks go to randomization inference.**
   - **Shift-share designs** use delete-one-shock CV3, and report placebo-shock rejection rates beside the randomization *p* before any unit-level *p* counts.
   - **Where to find the rest.** The full flags, the packaged-command traps, and recipes are in `modules/small-n-diagnostics/SKILL.md`, `modules/shift-share-diagnostics/SKILL.md`, `references/construction-validity.md`, and `references/designs/few-clusters.md`. `scripts/check_inference.py` must pass.

10. **Name the substance, never a bare locator or ID.** Every report, `SYNTHESIS.md`, and message to the operator is written for a reader who does not have the paper's table of contents, the stage reports, the cribs (methods notes), or this skill's section numbers in mind.
    - Name the thing in words: "the wage simulation (Section 3.6, p. 48)", "the microcredit application (Section 7.3, p. 35)".
    - Never use as a noun a bare section number ("§7.3", "the §3.6 results", "matches §3.4"), a review-internal section ("Stage 1 §2", "CALIBRATION §4a", "crib §2"), or a bare claim or finding ID ("CL08", "C14").
    - A section number, page, or ID may follow in parentheses as a locator, after the thing has been named.

## The review folder

```
<job>/
├── 00_INTAKE.md · AGENTS.md · PROGRESS.md · packet files · original archives ·
│                  inference-superseded.csv (only where scripts are declared superseded)
├── review/            paper-REPORT.md · code-and-data-REPORT.md · claims-REPORT.md · challenge-REPORT.md ·
│   │                  deposit-inventory.json
│   └── extracts/      pdftotext dumps of the packet and of every quoted source
├── analysis/
│   ├── paper/         drift-table.md · robustness-claims.csv
│   ├── code-and-data/ formula-map.csv · feasibility-matrix.csv · construction-ledger.md ·
│   │                  battery-manifest.csv · results.csv · source-coverage.csv ·
│   │                  data-findings.csv · module-walk.md · <module>-REPORT.md
│   └── claims/        chain-map.md · driver-matrix.csv · claim-ledger.csv
├── work/              pkg/ (working copy of the deposit) · pkg_fast/ (the fast copy the review runs) · scripts/ ·
│                      logs/ · results/ · challenge/
└── SYNTHESIS.md       the verdict stage's statement of findings (ISSUES.md and DIGEST.html land here later)
```

**What is never touched.**
- `04_replication_*/`, `lit/`, and external collections of primary sources stay as they are.
- Copy small external sources into `lit/`, with their origins logged in `lit/ACQUISITION.md`.
- Read large external archives in place.

**Where work happens.**
- Repairs and re-runs happen in `work/pkg/`, with diffs saved; the fast copy lives in `work/pkg_fast/`.
- Every derived output is a new file under `work/`. Never write to `/tmp`, never pass an output path equal to an input path, and never run in-place transforms on deposit or source files.
- `scripts/check_inference.py` skips `work/pkg/` as the authors' code, so bootstraps the review adds run from `work/scripts/`.

## Stages

Run in order. Whether a stage applies is decided for each result family (`NOT_APPLICABLE`, with a reason). The full rules for dispatch, handoffs, `PROGRESS.md`, and *Agents and cost* are in `references/coordinator-protocol.md`.

1. **`paper/`** *(analysis)*: the version history, whether the printed tables and figures support the prose, and a critique of the research design (`paper/SKILL.md`).
2. **`code-and-data/`** *(analysis, plus any fired modules)*: the code against the text (the formula map), fast execution and reproduction of the anchors, the data audit, and the fragility battery with its diagnostic modules (`code-and-data/SKILL.md`).
3. **`claims/`** *(analysis)*: a bounded chain-map subagent (`references/chain-map-protocol.md`), the driver matrix, and the provisional claim ledger (`claims/SKILL.md`).
4. **`challenge/`** *(verdict)*: a fresh agent rebuilds the evidence from the untouched deposit and tests it in both directions, with mechanical re-run checks, using the packet from `scripts/build_challenge_packet.py` (`challenge/SKILL.md`).
5. **`verdict/`** *(verdict)*: one fresh agent writes `SYNTHESIS.md` and writes the final grades back to `analysis/claims/claim-ledger.csv` (`verdict/SKILL.md`).

Stage reports use `assets/report-template.md`; challenge uses its own format. Worked examples of the procedures are in `references/worked-cases.md`, and methods notes in `references/methods/`.
