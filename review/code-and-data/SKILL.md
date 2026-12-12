---
name: code-and-data
description: >-
  Second review stage: read the code against the text (with the formula map), run the
  replication package and reproduce its anchors, audit how the load-bearing variables
  were built from their sources, and stress-test every result family with the
  fragility battery and its design-specific modules.
---

# Code and data

**What this stage does.** It finds out whether the code does what the paper says, whether the data are what the paper says, and whether each result survives defensible alternatives. It works in four parts: read the code against the text (A), run the package and reproduce the printed results (B), audit how the data were built (C), and stress-test every result with the fragility battery and its modules (D).

**What it reads.** The printed article and appendix, the replication package (worked on as a copy in `work/pkg/`), the deposit inventory in `review/deposit-inventory.json`, and the sources the data were built from.

**What it writes.** `review/code-and-data-REPORT.md`, the ledgers and manifests in `analysis/code-and-data/`, a report for each module it fires, and the fast copy of the package in `work/pkg_fast/`.

**A test, not a hunt.** A result that survives every valid check is reported as strong. The battery is a test, not a kill-generator.

**Classify each result family.** A result family is a set of related printed results: the headline, a mechanism, balance, placebo, robustness, or appendix results. Its contribution may be:

- **estimates**;
- **theorems** (`../modules/theory-diagnostics/`);
- **calibrated or simulated model numbers** (`../modules/quantitative-model-diagnostics/`);
- or hybrids.

Any of them that is read through a model also has its premises tested (`../modules/whimsical-assumptions-diagnostics/`).

**Ground rules.**

- **No finding without a construction.** A construction is an executed regression, a counterexample, a re-run sweep, or a code–text mismatch cited at `file:line`. Where the code runs, the mismatch's effect on the printed cell is run before it counts against a claim. A verbal argument is never a finding.
- **The anchor is the authors' code, executed.** It runs in `work/pkg/`, or in its validated fast copy in `work/pkg_fast/`.
  - Log every repair. Log failed repairs too: in the stage report, from which the coordinator copies them to "Tried and failed" in `PROGRESS.md`.
  - Rebuild missing generated intermediates from raw inputs rather than treating them as blockers.
- **Data without code: write the analysis and run it.** Where the deposit holds the data for a result but not the code (source-data spreadsheets, a data-only archive, code for only some results), write the analysis yourself from the printed methods and the data, in `work/scripts/`, and run it.
  - That rebuilt analysis is the anchor for those results. Reproduce the printed numbers from it first, then run every check you would run on shipped code.
  - Where the printed methods leave a choice open, take the reading that reproduces the print, and record the choice and the alternatives.
  - Record the missing code (`Deposit: partial`), but it is never a reason to stop. A result is blocked only when the data it needs are not deposited either.
- **No deposit (plotted-only or equation-only papers).** Where neither code nor data ship (`Deposit: none`), exact vector-PDF coordinate extraction (marker paths calibrated to printed axes, validated against printed tables or duplicate panels within a stated error budget) is eligible for numerical reanalysis; raster digitization stays diagnostic unless digitization error is propagated. Rebuild models from printed equations in `work/scripts/`, omit shipped-code patches where nothing shipped (Rule 6), and record `review_rebuild` and `rebuild_result` beside `no-code` in `formula-map.csv`.
- **A blocked check needs proof:** the exact file, command, error, and attempted repair.
- **Verification is not reanalysis.** Keep "deposited code does not produce the printed cell" separate from "a different defensible specification disagrees" (`../references/methods/clemens_2017_failed_replications.md`).

## A. Code against text (before running anything)

1. **Extract the claimed specifications.** Record the outcome, regressors, controls, fixed effects, filters and sample restrictions, weights, and variance estimator. Take them from the displayed coefficient rows, not from the table notes.
2. **Trace the code** to its filtering and estimation lines. Log every mismatch at `file:line`, including:
   - hidden drops;
   - undocumented trims;
   - differing controls, fixed effects, or clustering;
   - convergence workarounds (raised iterations, relaxed tolerances, try/skip).
3. **Formula map.** Write `analysis/code-and-data/formula-map.csv`, with one row per printed formula. Printed formulas include numbered or lettered equations, appendix definitions, and data-construction rules (compounding, normalization, indices and shares, deflators, back-casting). Each row reads:
   `printed_ref | implementing file:line | identical/differs/not-implemented/no-code | exact discrepancy`.
   List the printed side from the text. A formula missing from the map has not been audited.
4. **Mirror sweep.** For every row marked `differs`, grep the deposit for other implementations of the same transform, so that the discrepancy's full reach is captured.
5. **Feasibility matrix.** Write `analysis/code-and-data/feasibility-matrix.csv`: `exhibit | required inputs | input status`. It is required before any claim that something "cannot be validated". One genuine input is enough to falsify such a blanket claim.
6. **Provenance.** Read every input's type from `review/deposit-inventory.json`. Probe any file of type `unknown` before calling it "simulated" or "restricted".
7. **Prescribe each correction precisely.**
   - First show that the native baseline reproduces the print.
   - Then make one named edit.
   - Carry the correction through every printed cell the corrected object feeds.

   Check a discrepancy in a shared input once for each result family that consumes it.

## B. Run the package and reproduce

**Make the package fast before running it** (`../references/fast-execution.md`). This applies whatever the runtime: there is no runtime threshold.

- Before the first full run, read the code for inefficiencies, profiling on a slice or a single pass.
- Rewrite them in `work/pkg_fast/`. The review runs this fast copy in place of the shipped deposit.
- The fast copy may use any algorithm or language, but it computes the same thing: the same samples, specifications, estimators, variance estimators, resampling level, and replication counts.
- It **keeps the authors' defects**, so that its output matches theirs. Corrected versions are separate Rule 6 variants (calculations the review builds itself, governed by Rule 6 in `../SKILL.md`).
- Save its diff, or a script mapping, against `work/pkg/`.
- Record reproduction in `work/pkg_fast/EQUIVALENCE.md`: the exhibit, the script, the comparison target (the print, or the deposit's shipped outputs), any seeds added for unseeded code, and timings.
- Where the fast copy matches neither the print nor a shipped output, run the authors' own code for that exhibit before recording `NONREPRODUCED`. A mismatch the original code does not share is the review's bug.
- Slowness is not a finding. Report timings in the reproduction section.

**Map the package.** Inventory the software and resources. Map every result family (headline, mechanism, balance, placebo, robustness, and appendix), covering every printed table and figure.

**Figures are reproduced like tables; "descriptive" is no exemption.**

- Rebuild the plotted data from the drawing code or the named data.
- Check the figure note's sample, windows, and filters against the code.
- Compare the rebuilt series and counts with the printed figure.
- Check the encoding: shared panel scales, size, width, and colour mappings, binning, cropping, and excluded areas.
- Check every sentence of text hung on the figure against the plotted counts.
- Redraw the figure where the encoding carries the impression (a shared scale, value against count, top units dropped).
- Check reprinted figures against their source.
- Recompute code-free theoretical or simulated curves from the printed formulas. Route them to `theory-diagnostics` when they are load-bearing.

**Every printed table and figure ends in a recorded state** in `battery-manifest.csv`:

- `done` (reproduced);
- `NONREPRODUCED`;
- `PROXY`;
- `BLOCKED`, with evidence;
- `NOT_APPLICABLE`, with a reason (a schematic, photograph, or non-data figure).

An exhibit with only `NOT_RUN` rows was never examined. "Available, not run" is not a status: run it, prove it `BLOCKED`, or obtain a recorded waiver from the operator.

**Reproduce the anchors natively.** The anchors are the printed results the review's runs are checked against. Reproduce the estimate, N, standard error or *p*-value, fixed effects, weights, and clustering.

- **The tolerance is fixed.** N and degrees of freedom match exactly. Estimates and standard errors differ by less than 1e-4 in relative terms, or agree to the printed rounding.
- **Outside tolerance**, record `NONREPRODUCED` with the difference and the repair log. Never widen the tolerance or drop cells.
- **Exception: an unseeded stochastic number.** Record it `NONREPRODUCED` only if it falls outside the range of at least 199 seeded runs. With fewer runs, report its rank and make no call. Log the missing seed as a documentation gap.

**Audit every resampling loop the authors run** (`bootstrap`, `bsample`, `boot`, or hand-written loops):

- save the replicates;
- count failed draws, and coefficients equal to exactly zero;
- state the size *m* of the thinnest identifying cell, and the expected vanishing share ($\approx e^{-m}$);
- split the replicates in half and compare the conclusions;
- where draws failed or zeroed, report a Bayesian-bootstrap rerun at the same resampling level beside theirs (`../references/methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`).

**Reconcile code with paper cell by cell.** Check:

- the identifying variation;
- the outcome, its transform, and its units;
- every claimed subsample, rebuilt against *all* published columns (the full match matrix, not just its diagonal);
- subset labels, checked with `n_dropped`/`n_kept`;
- that the code implements the cited method, not a lookalike.

Triage mismatches in this order: rounding, then base categories, then the variance estimator, then the code block. Transcribe printed cells from page images before writing "reproduces".

## C. Data audit

Reproduction proves you ran the authors' file, not that the file is right. Guard against both false charges of fraud and credulity.

**Always (lite pass, every empirical paper):**

- **Fix the target and map the chain.**
  - Fix the target: the anchored headline specification, the load-bearing variables, and the version.
  - Map each load-bearing variable's chain: `stated source → extraction → transcription → cleaning → imputation → transformation → merge → estimation field`.
  - Identify the regressor numerically against its source (denominators, deflators, populations).
  - Note how auditable it is: field-collected, hand-coded, or third-party.
- **Construct composition and coverage or weighting design.** Do this for every load-bearing variable (the exposure or treatment, instrument, mediator, headline outcome, or key denominator). Record:
  - who or what is counted: subgroups, numerator against denominator, intensive against extensive margin, coding and ascertainment rules, and composite weights;
  - how it was sampled, linked, aggregated, or weighted: strata and frames, linkage rates and selection, and geographic and temporal coverage;
  - its identifying margin;
  - whether that measured construct matches what the adjacent link in the causal chain requires.

  Record `construct_composition`, `coverage_weighting_design`, and `identifying_margin` in `analysis/code-and-data/source-coverage.csv` and in the data-audit section of the report.
- **File forensics.**
  - Check workbook `docProps`/`calcChain`, `.dta` timestamps, hidden sheets, names, and links, and zip dates.
  - Run `python3 <review skill>/scripts/check_rng_streams.py <deposit>` (and any digitized vector-plot data) to screen every numeric column for seeded PRNG streams and emit per-sheet numeric summaries; reconcile every deposited sheet's sample size against figure and table captions. Never waive figure-only or "representative" sheets from forensics or caption-count checks.
  - Check for duplicates, impossible values, excess similarity, and seam or batch breaks, and run digit and heaping tests (`../references/anomaly-tests.md`).
  - Recompute aggregates from subgroup cells. An unexplained residual is a finding.
- **Second records.** Match any second copy of the observations (the author's site, a later pooled dataset, an earlier deposit; `../references/source-protocol.md`) row by row. Diff the matched cells, list the unmatched rows, and re-run the headlines on each version.

**Escalate to the full audit** when any of these holds:

- a load-bearing variable is imputed or reconstructed;
- an anomaly or construction concern survives (including a confirmed PRNG match on purported empirical data once disclosed simulation, plot jitter, or placeholder data are ruled out);
- missingness is material;
- the data are the paper's contribution.

The full audit adds:

- **The exact cited sources.** Obtain them (`../references/source-protocol.md`); a later edition is not the cited source. Log each source's identity and hash, and map digital pages to printed pages.
- **A fidelity audit.** Audit a reproducible random sample plus high-leverage cases against printed checksums.
  - Keep three things separate: the cited page, the cited corpus searched, and historical truth. Silence in a corpus is not "didn't happen".
  - Cover each load-bearing variable separately.
- **Raw plots.** Re-plot the raw points without fitted curves, and check the figure furniture against the data.
- **A rebuilt construction.** Rebuild the construction and propagate defensible coding ranges. Read the authors' coding against the range:
  - in the middle of the range is honest noise;
  - only at the result-maximizing fork is discretion;
  - outside the range is fabrication.

  Interval-code vague sources. Re-run on measured-only rows. Document the missingness: its fields, share, pattern, and implied estimand.

**Record the status of each variable** in `analysis/code-and-data/source-coverage.csv`:

- `SOURCE_CHECKED`;
- `PARTIAL`;
- `INTERNAL_ONLY` (internal coherence only, never correspondence with the source);
- `BLOCKED`;
- `NOT_APPLICABLE`.

Record findings in `analysis/code-and-data/data-findings.csv`, laid out as `../assets/data-findings.csv`. While any chain is open, report scoped facts, never "the data passed".

**Quantify every construction choice that reaches an estimation field** (caps, fills, weights, rescales). Re-run every table it feeds under the defensible alternative, or log `BLOCKED` naming the missing input. State the direction: defects that understate the result still count.

**Composition and construction sensitivity.** Whenever a load-bearing variable comes from a sampled, unevenly covered, linked, or composite source, test sensitivity to its sampling strata, component weights, or linkage and coverage margins. Log the runs in `battery-manifest.csv` and `results.csv`.

Check the full pipeline before calling a choice a defect. Apply the reversal test: would the same error running the other way be dismissed?

**Evidence ladder.** Data findings sit on five rungs:

1. documentation gap;
2. verified error;
3. undisclosed discretion;
4. misrepresentation;
5. fabrication.

An anomaly that survives every innocent explanation but cannot be characterized (for lack of the source behind it) sits on rung 1, described as an unexplained anomaly; no higher rung is asserted.

Never use a higher rung's language on lower-rung evidence. Before rungs 4 and 5, rule out innocent explanations: a version difference, OCR, or your own bug. Feed corrections that move a result straight into D before reporting.

## D. Fragility battery

The battery tests each result against defensible alternatives. It is recorded in three files: the construction ledger, the manifest, and the results file.

**Construction ledger** (`analysis/code-and-data/construction-ledger.md`). It lists:

- every analytic choice: transforms, sample restrictions (with dropped counts against the stated N), variable constructions, simulation machinery (with seeds), winsorizing, imputation, and rescaling;
- every discretionary specification choice not forced by theory.

Keep choices the text justifies, with their justification beside them, and test whether an alternative is as defensible. Re-run each alternative in every column it enters. List the users of a shared object on a `consumers: F1, F2` line.

**Manifest** (`analysis/code-and-data/battery-manifest.csv`, header in `../assets/battery-manifest.csv`). It has one row per check, including checks that could not be run. The columns are `id | family | hypothesis | spec | artifact | seed | state | validity | row_role`, plus `variant_of | patch | moments | ledger_item | consumer` and the sensitivity-discipline columns `variant_class | stacked_from | causal_timing | perturbation_group`, where applicable. Allowed values: `variant_class` ∈ {`baseline`, `correction`, `inference`, `single_change`, `stacked`, `subsample`, `external_data`}; `causal_timing` ∈ {`pre_treatment`, `contemporaneous`, `post_treatment`, `na`}. Keep `variant_of` for Rule 6 repairs of code or data (see `../references/construction-validity.md` and `check_manifest.py --help`, Check 13).

- `state`:
  - `done`: executed and inspected;
  - `NONREPRODUCED`;
  - `PROXY`: name the substitute and its limits;
  - `BLOCKED`;
  - `NOT_RUN`;
  - `NOT_APPLICABLE`;
  - `superseded` / `withdrawn`: retired placeholder or superseded row (no artifact or `results.csv` row required).
- `validity`:
  - `clean`;
  - `unvalidated`: a review-built calculation awaiting its `patch` and its `moments` JSON (per `../assets/moments.json`). Once both are present it is `clean` here, and `challenge` later rebuilds it against its requirements;
  - `invalid`: degenerate, unbounded, capped, or lacking power against the paper's estimate. State which in the notes.

  Corrections of the paper's own estimate (Rule 8) and variants implementing the paper's own documented method are never `invalid` for low power or for the distance they move the result. Where such a correction has a well-defined point estimate but degenerate inference (a zero residual variance, say), the point-estimate row is `clean` and the degenerate inference rows on it are `invalid`, with the reason.
- `row_role`:
  - `verdict-bearing`;
  - `rebuttal`: a re-run of the paper's selected estimate. If it holds, it corroborates nothing; if it fails, it counts against.

**Results** (`analysis/code-and-data/results.csv`, schema in `../assets/results.csv`). Every check that produces a number goes here, and so does every `done` manifest row with an artifact (a plot gets a row with the estimate left blank), because `check_manifest.py` matches them.

**The gates.** Once the fired modules have reported, run `python3 <review skill>/scripts/check_manifest.py --root <job>` and `python3 <review skill>/scripts/check_inference.py --root <job>`. Both must pass before the stage is `COMPLETE`. Missing module reports leave the stage `INTERIM`.

**Three dimensions for every empirical estimate** (`../references/design-matrix.md`, `../references/software-examples.md`):

1. **Practical magnitude:** the effect in outcome units against the baseline, for a realistic dose or standardized at the regressor's level of variation.
2. **Significance** appropriate to the design.
3. **The Shapley/LMG share of the outcome's TOTAL variance:** raw Shapley $\div$ total SS, at the individual level for cell regressions.
   - Never $\div R^2$, and never a share of explained variance, even when labelled as such.
   - Never partial $R^2$, nested $\Delta R^2$, or $\eta^2$ (for a single-factor group contrast without other regressors, Shapley/LMG equals $\text{SS}_{\text{between}}/\text{SS}_{\text{total}}$, which coincides algebraically with $\eta^2$; report it as the single-factor Shapley share of total variance).
   - Record `NOT_APPLICABLE` if no $R^2$-style decomposition exists, and `NOT_RUN` if it is infeasible.

**The checks:**

1. **Finish the authors' own battery** first. Where they ran a check on a subset but claimed it generally, extend it to the omitted cells by editing their script.
2. **Inference.** Run:
   - cluster or randomization inference at the real level of assignment;
   - few-cluster tools: the effective number of clusters G*, the CV3 jackknife, and the restricted wild cluster bootstrap WCR-S (`../references/designs/few-clusters.md`, `../references/methods/mackinnon_nielsen_webb_2023_few_clusters.md`, `../references/methods/hansen_2026_jackknife_se.md`);
   - a multiple-testing correction for each claim family;
   - checks for spatial and serial correlation (`../references/designs/spatial.md`, `../references/designs/time-series.md`);
   - a collapse test when a regressor is constant within coarser units (`../references/designs/few-clusters.md`);
   - a direct A−B test for "significant in A, not in B" (`../references/methods/gelman_stern_2006_difference_test.md`);
   - Type M and the Edlin factor on headlines (`../references/methods/gelman_carlin_2014_type_ms.md`).

   **Normal-approximation check.** Run it for every headline object that is nonlinear in estimates and printed with a normal-type standard error or interval, and for every object the authors bootstrapped. The trigger list and recipes are in `../references/design-matrix.md` and `../references/software-examples.md`.
   - Run a Bayesian bootstrap with $B \ge 10{,}000$, or the largest feasible $B$ with its noise floor, weighted at the resampling or cluster level.
   - Compare it with $\mathcal{N}(\text{est}, \text{SE}^2)$ using `../scripts/sk_distance.py` ($\tau = 0.1$ by default). Save the p-p plot, and record the SK distance, floor, verdict, and quantiles in `results.csv`.
   - Whatever the distance, test every claim bound (`--claim`) against the bootstrap tail at the paper's interval level. Restate failing bounds with bootstrap quantiles. Do not overturn holding bounds on SK distance alone.
   - The quantiles carry no coverage guarantee, and never override the few-cluster, weak-IV, or boundary rules (`../references/methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`).
3. **Stability.** Run:
   - leave-one-out, checking the sign of $b_{\text{full}} - b_{\text{drop}}$;
   - influence;
   - transforms, undoing load-bearing invertible transforms;
   - subsets and timing;
   - negative controls;
   - placebos inside the corrected specification. A passing placebo is only a failure to reject unless it is equivalence-tested (`../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`).

   Always state levels and denominators beside percentages.
4. **Specifications the authors avoided.** Their robustness menu is the floor. Run defensible alternatives they did not try, such as pre-treatment level × period, a separate numerator and denominator, or untried comparison groups or fixed-effect structures. Name the threat beside the word "robust".

   Controls, fixed effects, stacks, sample cuts, and external proxies that the review adds obey the sensitivity discipline in `../references/construction-validity.md`:
   - single-component parents in `stacked_from`;
   - `causal_timing` and a Cinelli–Forney–Pearl (CFP) note;
   - `perturbation_group` tags across sibling columns and outcomes;
   - paired interactions for exclusions of more than one unit.
5. **Modules.** A module fires for a result family when the family has the design feature in its row of the table below.
   - Walk the table for each result family. Record each module as fired or not fired, with evidence, in `analysis/code-and-data/module-walk.md`.
   - Dispatch each fired module as its own job, writing `analysis/code-and-data/<module>-REPORT.md`.
   - For a module that does not apply, the reason on its walk row is the record (the condition that failed); it needs no stub file.
   - State outcomes in each module's own terms (for example, a whimsical effect `UNTESTED` with a `warrant` grade).

   **Parallel execution and one owner per check.**
   - **Order.** Complete A–C, the construction ledger, and the module walk first. Run the fired modules in parallel while finishing D. Then fold the module leads into the stage report and run the gates.
   - **One owner.** Overlapping checks run once, under their owner. Other modules cite the owner's rows by `id` and state any disagreement in prose, without writing competing rows. The owners are:
     - `small-n-diagnostics`: the few-cluster ladder (G*, CV3, restricted wild bootstraps, RI), plus MDE and equivalence intervals for the results it covers;
     - `controls-samples-diagnostics`: OVB sensitivity, when it fires (`cross-sectional-diagnostics` names it);
     - `shift-share-diagnostics`: a shift-share regressor's shock-level jackknife and G*.
   - **Module workers:**
     - put leads under `## Leads for later stages`;
     - prefix their scripts and logs in `work/scripts/` and `work/logs/`;
     - give manifest rows an ID prefix distinct from their narrative finding headings (for example `M-CTL1` in `battery-manifest.csv` against `CTL1` in the module report), so that citations never collide;
     - append to `results.csv` and `battery-manifest.csv` under a file lock, and never regenerate shared ledgers from scratch once modules have appended.

   | Design feature in any result family | Module (`../modules/`) |
   |---|---|
   | Cutoff, threshold, running variable, kink in a policy schedule, geographic boundary | `rdd-diagnostics` |
   | Instrument / 2SLS / fuzzy design | `iv-diagnostics` |
   | Cross-sectional OLS on a control set (esp. spatial units) | `cross-sectional-diagnostics` |
   | `ln(1+x)`, asinh, counts, per-capita scaling, weak denominators | `scale-sensitive-diagnostics` |
   | Few units or clusters, or a load-bearing null | `small-n-diagnostics` |
   | Horse race, mediator control, same-source covariate, subset restriction, transported denominator, any discretionary choice | `controls-samples-diagnostics` |
   | Panel variation without a discrete treatment event | `panel-diagnostics` |
   | Difference-in-differences / event study | `did-event-study-diagnostics` |
   | Shift-share / exposure-weighted regressor or instrument | `shift-share-diagnostics` |
   | Synthetic control / synthetic DiD | `synthetic-control-diagnostics` |
   | Randomized assignment | `experiment-diagnostics` |
   | Levels regression of trending series, or a model fitted to trending aggregates | `time-series-diagnostics` |
   | A load-bearing theorem, proof, or derivation | `theory-diagnostics` |
   | A headline number from solving, simulating, or calibrating a model | `quantitative-model-diagnostics` |
   | Any load-bearing conclusion, structural parameter reading, or policy prescription derived from a formal or calibrated model (not purely reduced-form contrasts; identifying assumptions belong to empirical modules) | `whimsical-assumptions-diagnostics` |

   Simulation and resampling loops follow `../references/simulation-harness.md`.
6. **Account for survival.** Beside each claim, name each surviving check's `estimand_id` and `row_role`. A `rebuttal` survivor shows stability, not corroboration. Record untested margins explicitly.

## Output

**The report** is `review/code-and-data-REPORT.md`, written from `../assets/report-template.md`, with findings numbered `C1, C2, …`. It covers:

- code against text;
- reproduction, with the fast-copy timings;
- the data audit, with the statuses and the rung of the evidence ladder reached;
- the battery.

Alongside it go every artifact above and the module reports.

- **Unresolved items.** Each states whether it is feasible and whether it bears on the verdict. Feasible, verdict-bearing items are run, or waived by the operator.
- **Leads for `claims`:** the surviving estimates, the conditions under which they survive, and the untested margins.

**Status.**

- `COMPLETE`: every family is anchored, the ledger and manifest are built, the applicable checks are done with their output inspected, and `check_manifest.py` and `check_inference.py` pass.
- `INTERIM`: a required check or artifact is missing. Name it, and keep working on independent items.
- `BLOCKED`: nothing can be anchored. Give the exact evidence. The printed tables and figures are still read.
