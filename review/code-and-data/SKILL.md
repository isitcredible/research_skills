---
name: code-and-data
description: >-
  Second review stage: read the code against the text (with the formula map), run the
  replication package and reproduce its anchors, audit how the load-bearing variables
  were built from their sources, and stress-test every result family with the
  fragility battery and its design-specific modules.
---

# Code and data

Tests whether code matches text (A), whether the deposit reproduces print (B), whether data match their sources (C), and whether results survive defensible alternatives (D). The battery is a test, not a kill-generator: surviving results are reported as strong.

**Classify each result family first.** A result family is a set of related printed results (headline, mechanism, balance, placebo, robustness, appendix). Start from the kinds of claim recorded by the `paper` stage (`../references/design-matrix.md`, "What each kind of claim owes") and class each family as one of these, or as a hybrid:

- **estimates**;
- **measurements**: an index, series, aggregate, constructed dataset, or correction of an earlier estimate (`../modules/measurement-diagnostics/`);
- **theorems** (`../modules/theory-diagnostics/`);
- **calibrated or simulated numbers** (`../modules/quantitative-model-diagnostics/`).

Run on a result only the checks its kind owes, because a test built for another kind shows nothing about this one: a measurement is not tested for identification, and a regression is not excused by well-built data. Conclusions read through formal or calibrated models also fire `../modules/whimsical-assumptions-diagnostics/`. Where the code or the text shows a recorded kind to be wrong (a result the paper uses as an effect, filed as a description), correct it in the stage report with the sentence that shows it, and run what the corrected kind owes.

**Ground rules:**
- **No finding without something a reader can check:** an executed run, a counterexample, a `file:line` mismatch, a primary-source page that says otherwise, a coverage count, or a printed cell. A finding the reader cannot check rests on the reviewer's word alone. Where the effect on a result can be computed, compute it; where it cannot, say that its size is unknown.
- **Keep verification apart from reanalysis** (`../references/methods/clemens_2017_failed_replications.md`): deposited code that does not produce the printed cell is an error in the record, while a different defensible specification that disagrees leaves the printed number standing.
- **Data without code (`Deposit: partial`):** write the analysis from the printed methods and the data in `work/scripts/`, reproduce the print first, then run every check. Missing code blocks nothing while the data are there.
- **No deposit (`Deposit: none`):**
  - Exact vector-PDF coordinate extraction, calibrated to the printed axes and with a stated error budget, is eligible for reanalysis: the vector marks carry the plotted values.
  - Raster digitization stays diagnostic unless its error is propagated: numbers read off pixels carry a reading error of unknown size.
  - Rebuild printed equations in `work/scripts/` and log each as `no-code; review_rebuild` in `formula-map.csv`.
- **Blocked checks need proof:** the file, the command, the error, and the attempted repair. Without them "blocked" cannot be told from "not tried". Where the check is blocked because a file was never deposited, there is no command or error to give, and the proof is the listing the next rule asks for. In the manifest the proof goes in `notes` and `artifact` reads `NA`, because `check_manifest.py` expects a `results.csv` row for anything in `artifact`. Rebuild missing generated intermediates from raw inputs first; log failed repairs in the report for `PROGRESS.md`, so that a later agent does not repeat them.
- **Absences need a listing.** Every absence the stage reports ("not in the deposit", "no code for Table 3") carries, within two lines of it (in a CSV row, in `notes`), a line `listing: <path to a saved directory listing or grep output>`. `audit-review`'s `check_coverage.py` looks for that line; whether the listing covers the right folders it cannot tell. The rule is for what is missing from the deposit or the packet. A work the review could not obtain is shown by the log of routes tried (`../references/source-protocol.md`), and its row is `unverified-here` (`../SKILL.md` Rule 7).

## A. Code against text (before running)

1. **Trace specifications** from the displayed table rows to the estimation lines. Use the rows, not the notes: a note describes the table in general terms. Log at `file:line` every hidden drop, undocumented trim, difference in controls, fixed effects (FEs), or clustering, and convergence workaround.
2. **Formula map (`analysis/code-and-data/formula-map.csv`):** one row per printed equation, appendix definition, and data-construction rule. A formula missing from the map has not been audited. The columns are `printed_ref`, `implementing_file_line`, `status` (`identical`, `differs`, `not-implemented`, `no-code`, or `no-code; review_rebuild` for an equation with no code that the review rebuilt, with its script in `implementing_file_line`), and `discrepancy`, which states the exact difference. A data-construction rule with no code that can be checked against the deposited files is `identical` or `differs`, with the data file and line in `implementing_file_line`.
   - Grep the deposit for mirrors of every `differs` row, so that the discrepancy's full reach is known.
   - For load-bearing derived equations (first-order conditions, comparative statics, decompositions, and welfare or variance formulas, including in empirical and hybrid papers), check the algebra in a saved Python script: `sympy` plus seeded randomized and boundary numerical checks (`../references/software-examples.md`). Algebra checked by eye leaves no log.
   - Route full proofs and theorems to `theory-diagnostics`.
3. **Feasibility and provenance:** check `review/deposit-inventory.json`, probing `unknown` files before calling them simulated or restricted, and document the available inputs per exhibit in the report before declaring anything unverifiable. One genuine input is enough to falsify a blanket claim that an exhibit cannot be checked.
4. **Precise corrections:** confirm that the native baseline reproduces the print and make one named edit, so that any change in the number is that edit's. Propagate shared-input fixes across all consuming result families, since a defect in a shared input reaches every result built on it.

## B. Run the package and reproduce

- **Original software first (`../references/software-examples.md`):** exhaust and log the search for the native engine before translating. A translation can differ in defaults and conventions, and the difference can be mistaken for a fault in the paper. If Stata or MATLAB is genuinely unavailable, use the `code-translator` skill (when installed) to translate into `work/pkg_fast/` keeping author defects intact, verify against author logs and print, and log the missing native engine and any `GAP` (a command the translator does not support) or convention differences in `EQUIVALENCE.md`.
- **Fast copy first (`../references/fast-execution.md`):** the battery re-runs the package many times, so where a full run is slow enough to limit it, profile on a slice, optimize in `work/pkg_fast/`, and log equivalence, seeds, and timings in `work/pkg_fast/EQUIVALENCE.md`.
  - The copy keeps author defects intact so that its output matches theirs; a corrected version is a Rule 6 variant (`../SKILL.md`).
  - On a mismatch against both print and shipped output, run the unmodified code before calling `NONREPRODUCED`: a mismatch the original code does not share is the review's bug.
  - Slowness is never a finding.
- **Tables and figures alike ("descriptive" is no exemption):** a figure's filter, scale, or encoding can produce the impression the text reports.
  - Rebuild every printed exhibit from its drawing code or named data.
  - Audit figure filters, panel scales, encoding, and text hung on counts.
  - Redraw distorting figures, and recompute code-free curves.
  - Every exhibit ends in `battery-manifest.csv` as `done`, `NONREPRODUCED`, `PROXY`, `BLOCKED` (with proof), or `NOT_APPLICABLE` (with reason), and never `NOT_RUN` alone: an exhibit with only `NOT_RUN` rows was never examined.
- **Tolerances:** N and degrees of freedom (df) exact; estimates and standard errors (SEs) within `1e-4` relative or printed rounding. Never widen the tolerance: one widened after a mismatch has been fitted to the result. An unseeded stochastic number is `NONREPRODUCED` only when it falls outside the range of at least 199 seeded runs, because without its seed the printed number is one draw among many. Log the missing seed.
- **Resampling loops:** a resample can leave out a thin cell, and the software may then drop the draw or zero the coefficient silently. For each loop:
  - save the replicates, and count failed draws and exact zeros;
  - compute the vanishing share of the thinnest identifying cell ($\approx e^{-m}$ for a cell of $m$ observations);
  - split the replicates in half and compare the halves, which shows whether there are enough of them;
  - compare against a Bayesian bootstrap when draws fail or zero (`../references/methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`).
- **Cell-by-cell reconciliation:** verify the identifying variation, outcome transforms and units, the full subsample match matrices, `n_dropped`/`n_kept`, and fidelity to the cited method. Triage mismatches in the order rounding, base categories, SEs, code block: the cheapest explanation first. Confirm print on page images before writing "reproduces" (Rule 4).

## C. Data audit

Reproduction shows that the authors' file was run, not that the file is right.

**Lite pass (every empirical paper):**
- **Constructs & coverage (`analysis/code-and-data/source-coverage.csv`, template `../assets/source-coverage.csv`):** map each load-bearing variable along its chain (`source → extraction → cleaning → imputation → transform → merge → field`). Record `construct_composition` (who or what is counted), `coverage_weighting_design` (how it was sampled, linked, aggregated, or weighted), and `identifying_margin`, and check that the construct corresponds with what the adjacent causal-chain links require. A variable can be built exactly as described and still not measure what the argument needs.
- **File forensics:**
  - Inspect workbook `docProps`/`calcChain`, `.dta` timestamps, hidden sheets, and zip dates.
  - Run `python3 <review skill>/scripts/check_rng_streams.py <deposit>`, which screens numeric columns for seeded pseudo-random number generator (PRNG) streams; where it screens no column, the test did not apply, and "0 hit(s)" is not a pass. Include figure-only and "representative" sheets and digitized vector data: a sheet behind a figure is data the paper shows.
  - Reconcile sheet row counts against captions.
  - Check duplicates, impossible values, batch breaks, and digit and heaping tests (`../references/anomaly-tests.md`).
  - Recompute aggregates from cells: a total its cells do not make is an error in the build.
- **Second records:** row-diff any second copy of the data (`../references/source-protocol.md`) and re-run the headlines, to see which rows differ and whether the result depends on them.

**Escalate to full audit** if any of these holds:
- a load-bearing variable is imputed or reconstructed;
- an anomaly survives (including a confirmed PRNG match in empirical data once simulation and jitter are ruled out);
- missingness is material;
- the data are the paper's contribution (always, where `measurement-diagnostics` fires).

The full audit adds:
- **Exact cited editions** (`../references/source-protocol.md`): a later edition is not the cited source.
- **A sample audit:** check a reproducible random sample plus high-leverage cases against printed checksums. Keep the cited page, the searched corpus, and the truth distinct: silence in a corpus does not show that something did not happen.
- **Raw points:** re-plot the raw points, to see the data apart from the paper's presentation.
- **A rebuild across defensible coding ranges:** interval-code vague sources, run measured-only rows, and read the authors' coding against the range:
  - in the middle of the range, honest noise;
  - at the choice that most favours the result: report how far the result depends on it. One favourable choice shows nothing about how it was made, since an honest coder facing two options lands on the favourable one about half the time. Call it undisclosed discretion (rung 3 below) only where the choice is undisclosed and either the same lean runs across several independent choices, counted out of all the choices examined, or a document shows the selection;
  - outside the range, a value the sources as read cannot support. It is a verified error (rung 2) where the source the paper cites for that value has been opened and says otherwise. Until then it is an unexplained anomaly, on rung 1, because the value may come from a source the review has not read (a corrected edition, an erratum, the authors' coding notes).

**Source status.** Assign `SOURCE_CHECKED`, `PARTIAL`, `INTERNAL_ONLY` (internal coherence only, never source correspondence), `BLOCKED`, or `NOT_APPLICABLE` in the `coverage_status` column of `source-coverage.csv`, the word alone (`check_manifest.py` warns of any other). While any chain is open, report scoped facts, never "the data passed": a check of some chains shows nothing about the rest.

**Construction choices.** Quantify every construction choice reaching estimation, including strata, weight, and linkage sensitivity, logged in `battery-manifest.csv` and `results.csv`. Say for each how far the headline result moves under the defensible alternative, and whether it reverses. A rebuilt variable that an estimate is then run on gives two rows: the variable itself, recorded as a measurement (`change:`), and the estimate, recorded as a movement with its interval (`movement:`, Rule 8). Where the estimate is instrumented, `../modules/iv-diagnostics/SKILL.md` says which regression the movement is tested in.

**Evidence ladder.** Report data findings in `code-and-data-REPORT.md` on the **five-rung evidence ladder**:

1. documentation gap;
2. verified error;
3. undisclosed discretion;
4. misrepresentation;
5. fabrication.

Each rung is a graver charge than the one below it, and needs evidence that rules out the innocent readings below. So:
- Never use higher-rung language on lower-rung evidence.
- An unexplained anomaly lacking its underlying source sits on rung 1: describe it as an unexplained anomaly and assert no higher rung. The `verdict` stage reads the rung from this report, so the two must agree.
- Before rungs 4–5, rule out innocent explanations: a version difference, optical character recognition (OCR) error, or your own bug.

## D. Fragility battery

**Logging.** Log every check in `battery-manifest.csv` and `results.csv`. The column schemas are in `../assets/`, and `check_manifest.py` validates them.
- Summarize discretionary choices in the stage report.
- Reserve `variant_of` for Rule 6 repairs of the paper's own code or data: `check_manifest.py` demands a `patch` and a `moments` entry of every row that sets it, which a sensitivity regression does not have. A check run on already-repaired data is an ordinary test row that names the repaired row as its baseline, not a `variant_of` row.
- A split the review built is `variant_class = subsample` with its `moments` saved, because a split changes the sample (Rule 6).

**`validity`.** `check_manifest.py` requires one of three words on every row:
- `clean`.
- `unvalidated`: a review-built calculation not yet checked as Rule 6 requires. It stays `unvalidated` until all three hold: the baseline is reproduced by the same script; the specification is read from the paper and code and matched; and `patch`/`moments` are saved where sample or outcome changes. A correction computed from printed cells has no baseline to reproduce, and is checked by the three conditions Rule 6 gives for that case instead.
- `invalid`: the calculation is degenerate or capped, or it is a separate test the review added, such as a placebo, whose power was too low to detect an effect of the claimed size, as judged before its result was seen. Such a row shows nothing in either direction (Rule 8). A sensitivity variant that ran correctly but is imprecise is `clean`, with the case *cannot separate*.

Three things are never `invalid`: an unbounded weak-identification-robust set (such as a weak-instrument-robust one), which is a valid result and is reported as such; a correction of the paper's own estimand (Rule 8); and a run of the paper's documented method. The last two are the paper's own estimate computed as it should be, not tests the review chose. If a valid correction gives degenerate inference, such as zero residual variance, the point-estimate row stays `clean` and only the degenerate inference rows are `invalid`.

A row never run (`BLOCKED`, `NOT_APPLICABLE`, `NOT_RUN`) carries `not-run`, since nothing was computed that could be clean or faulty. So does a row whose script and log exist but whose inputs this run could not read: write "read from logs, not re-run" in `notes`, and let no finding rest on it alone. Where the `challenge` stage rules a test badly specified, the `verdict` stage sets the row to `invalid` and names the ruling in `notes`.

**Gates.** After fired modules finish, `check_manifest.py --root <job>` and `check_inference.py --root <job>` must pass before `COMPLETE`. The gates see that rows, files, and tags exist and agree; whether a check was the right one, rightly read, is the stage's judgement (Rule 11).

**Proportionality:** Size the battery to the paper's claims and sample. Once a verified upstream defect (such as exact collinearity, an empty deposit, or a broken variable) already settles an estimand, test only the margins still open rather than running exhaustive redundant permutations.

**Three dimensions for every empirical estimate (`../references/design-matrix.md`, `../references/software-examples.md`).** Statistical significance does not show that an effect matters: its size in outcome units shows what it does for a unit that receives it, and its share of the outcome's variance shows how much of the variation in the outcome it accounts for, which are different questions. Report all three:

1. practical magnitude in outcome units against baseline;
2. design-appropriate significance;
3. the Shapley/LMG share of the outcome's TOTAL variance (LMG is the Lindeman–Merenda–Gold decomposition): the raw Shapley value divided by the total sum of squares (SS), at the individual level where the regression runs on cells.
   - Never divide by $R^2$ or report a share of explained variance, and never substitute partial $R^2$, nested $\Delta R^2$, or $\eta^2$. A share of explained variance and a partial $R^2$ both divide by less than the outcome's total variation, so either can be large when the regressor accounts for little of it. Nested $\Delta R^2$ is a share of the total, but it depends on the order of entry: entered first the regressor takes everything it shares with the others, and entered last it is credited with none of that. An $\eta^2$ computed with other regressors in the model is one of these under another name: a nested $\Delta R^2$ in its classical form, a partial $R^2$ in its partial form.
   - The exception is a single-factor group contrast without other regressors, where Shapley/LMG equals $\text{SS}_{\text{between}}/\text{SS}_{\text{total}}$ and coincides algebraically with $\eta^2$; report it as the single-factor Shapley share of total variance.
   - Record `NOT_APPLICABLE` if the share is undefined.

**Checks:**
1. **Finish the authors' battery** across the omitted outcomes and columns where generality was claimed: a check run on some outcomes supports a general claim only for those.
2. **Inference:**
   - clustering or randomization inference (RI) at the level of assignment;
   - the few-cluster ladder (`../references/designs/few-clusters.md`; Rule 9);
   - multiple testing;
   - spatial and serial correlation (`../references/designs/spatial.md`, `../references/designs/time-series.md`);
   - the collapse test (`../references/design-matrix.md`);
   - direct A−B tests, because "significant in A, not in B" is not a tested difference (`../references/methods/gelman_stern_2006_difference_test.md`);
   - Gelman–Carlin Type S/M design analysis (errors of sign and of magnitude) and the Edlin factor, both defined in `../references/methods/gelman_carlin_2014_type_ms.md`, against externally plausible effects only, never observed/post-hoc power at the paper's estimate, which only restates its *p*-value;
   - Bayesian-bootstrap normal-approximation checks (`../scripts/sk_distance.py`) for nonlinear or bootstrapped headlines (`../references/design-matrix.md`).
3. **Stability:** leave-one-out, influence, undoing invertible transforms, subsets and timing, negative controls, and equivalence-tested placebos (`../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`): a placebo that merely passes is a failure to reject. Report levels and denominators beside percentages, since a percentage hides the size of its base.
4. **Avoided specs & sensitivity discipline (`../references/construction-validity.md`):** test defensible alternatives the authors omitted, naming the threat each addresses. Shopping for a specification that breaks a result is the same fault as shopping for one that makes it, so tag reviewer-added perturbations in `battery-manifest.csv`:
   - `variant_class`;
   - `stacked_from` parents;
   - `causal_timing`, with a Cinelli–Forney–Pearl (CFP) note on contemporaneous or post-treatment controls;
   - `perturbation_group`;
   - paired interactions for multi-unit exclusions.
5. **Diagnostic modules (`analysis/code-and-data/module-walk.md`):** walk the table below per result family after A–C.
   - Give every module in `../modules/` a table row of its own whether it fires or not, named by its exact folder name (`theory-diagnostics`, never `theory`) with `yes` or `no`. A module nobody considered is the omission the walk exists to show; `check_manifest.py` fails on one that is absent, and counts neither a row grouping several modules nor a mention in prose.
   - **Non-fired modules** give a 3+-word reason on their row, with no stub. A report an earlier run left for a module that does not fire now is moved out of `analysis/code-and-data/` to `work/bin/`, because `claims` and the challenge packet read every module report in that folder as this run's.
   - **Fired modules** are dispatched in parallel where the data or the modules are large; for a small deposit one worker may run them in turn. Each writes `<module>-REPORT.md` from `../assets/report-template.md` (so that each of its findings carries `bears on:`, `evidence:`, and `paper's answer:` like a stage finding), prefixes its scripts and logs, gives its manifest IDs a prefix distinct from its finding headings so that citations never collide, and appends to the shared CSVs under a file lock so that parallel workers do not overwrite each other's rows.
   - **Single owners for overlapping checks,** so that a check is run once and its result is not counted twice:
     - `small-n-diagnostics`: the few-cluster ladder, and minimum detectable effects (MDE) and equivalence;
     - `controls-samples-diagnostics`: omitted-variable bias (OVB);
     - the fired module for the design that produced the estimate, or the first of them in the table below where two fired: source accounting, leave-one-out influence, and the collapse test;
     - `shift-share-diagnostics`: the shock jackknife and the effective count $G^*$ (`../references/designs/few-clusters.md`);
     - a finding two modules both reach is written by the owner of its check, and the other module cites its ID with `counts once with <ID>`.

| Design feature | Module (`../modules/`) |
|---|---|
| Cutoff, threshold, running variable, kink, geographic boundary | `rdd-diagnostics` |
| Instrument / 2SLS / fuzzy design | `iv-diagnostics` |
| Cross-sectional regression on controls (esp. spatial units); the causal checks apply only where the claim is causal | `cross-sectional-diagnostics` |
| `ln(1+x)`, asinh, counts, per-capita scaling, weak denominators, in a regression (a measurement itself goes to `measurement-diagnostics`) | `scale-sensitive-diagnostics` |
| Few units or clusters, or load-bearing null | `small-n-diagnostics` |
| Horse race, mediator/same-source control, a control added to show robustness or claimed safe as pre-treatment, a control or sample the treatment or outcome may affect, subset cut, aggregate attribution, transported denominator, or a discretionary choice the headline depends on or that differs across the paper's own columns without a stated reason, in a regression (construction choices in a measurement go to `measurement-diagnostics`) | `controls-samples-diagnostics` |
| Panel variation without discrete treatment event | `panel-diagnostics` |
| Difference-in-differences / event study | `did-event-study-diagnostics` |
| Shift-share / exposure-weighted regressor or instrument | `shift-share-diagnostics` |
| Synthetic control / synthetic DiD | `synthetic-control-diagnostics` |
| Randomized assignment | `experiment-diagnostics` |
| Levels regression of trending series, or model fitted to trending aggregates | `time-series-diagnostics` |
| Headline or supporting result is itself a measurement: an index, series, aggregate, constructed dataset, or correction of an earlier estimate | `measurement-diagnostics` |
| Load-bearing theorem, proof, or derivation | `theory-diagnostics` |
| Headline number from solving, simulating, or calibrating a model | `quantitative-model-diagnostics` |
| Load-bearing conclusion, structural parameter, or policy claim from a formal/calibrated model | `whimsical-assumptions-diagnostics` |

Loops follow `../references/simulation-harness.md`.

**Account for survival** beside each claim, naming each surviving check's `estimand_id` (one id per outcome, treatment, and specification the claim needs) and `row_role` (defined in `../references/construction-validity.md`). A `verdict-bearing` survivor is a test the claim passed. A `rebuttal` row bears on what the paper says of the result it tests and not on the claim's grade, whichever way it comes out, because the claim does not rest on what it tested. Record untested margins, so that what was never tested is not read as having survived.

## Output

- `review/code-and-data-REPORT.md` (`../assets/report-template.md`, findings `C1, C2, …`), covering:
  - code vs text, including feasibility and discretionary choices;
  - reproduction, with fast-copy timings;
  - the data audit, with the ladder rung and findings;
  - the battery.
- `formula-map.csv`, `battery-manifest.csv`, `results.csv`, `source-coverage.csv`, `module-walk.md`, and the fired module reports.
- Feasible unresolved verdict-bearing items, each named. Run each one or obtain an operator waiver.
- Leads for `claims`.
