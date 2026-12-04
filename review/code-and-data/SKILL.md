---
name: code-and-data
description: >-
  Second review stage: read the code against the text (with the formula map), run the
  replication package and reproduce its anchors, audit how the load-bearing variables
  were built from their sources, and stress-test every result family with the
  fragility battery and its design-specific modules.
---

# Code and data

Find out whether the code does what the paper says, whether the data are what the
paper says, and whether each result survives defensible alternatives. A result that
survives every valid check is reported as strong — the battery is a test, not a
kill-generator. Contributions may be **estimates**, **theorems**
(`../modules/theory-diagnostics/`), **calibrated or simulated model numbers**
(`../modules/quantitative-model-diagnostics/`), or hybrids; classify each result
family. Any of them read through a model also has its premises tested
(`../modules/whimsical-assumptions-diagnostics/`).

Ground rules:
- **No finding without a construction** — an executed regression, counterexample,
  re-run sweep, or code-text mismatch cited at `file:line` (with its effect on the
  printed cell run before counting against a claim, where code runs); never a verbal
  argument.
- **The anchor is the authors' code, executed** in `work/pkg/` (or its validated fast
  copy in `work/pkg_fast/`), every repair logged — failed repairs too, under "Tried
  and failed" in `PROGRESS.md`. Rebuild missing generated intermediates from raw
  inputs rather than treating them as blockers.
- **A blocked check needs proof** — exact file, command, error, and attempted repair.
- **Verification is not reanalysis.** Keep "deposited code does not produce the
  printed cell" separate from "a different defensible specification disagrees"
  (`../references/methods/clemens_2017_failed_replications.md`).

## A. Code against text (before running anything)

1. **Extract claimed specifications** — outcome, regressors, controls, fixed effects,
   filters/sample restrictions, weights, and variance estimator — from displayed
   coefficient rows, not table notes.
2. **Trace the code** to filtering and estimation lines, logging every mismatch at
   `file:line`: hidden drops, undocumented trims, differing controls/FE/clustering,
   and convergence workarounds (raised iterations, relaxed tolerances, try/skip).
3. **Formula map** — `analysis/code-and-data/formula-map.csv`, one row per printed
   formula (numbered/lettered equations, appendix definitions, and data-construction
   rules: compounding, normalisation, indices/shares, deflators, back-casting):
   `printed_ref | implementing file:line | identical/differs/not-implemented/no-code | exact discrepancy`.
   Enumerate the printed side from the text; an unmapped formula has not been audited.
4. **Mirror sweep** — for every `differs`, grep the deposit for other implementations
   of the same transform so its full reach is captured.
5. **Feasibility matrix** — `analysis/code-and-data/feasibility-matrix.csv`:
   `exhibit | required inputs | input status`. Required before any "cannot be
   validated" claim; one genuine input falsifies the blanket.
6. **Provenance** — read every input's type from `review/deposit-inventory.json`;
   probe any `unknown` file before calling it "simulated" or "restricted".
7. **Prescribe each correction precisely**: native baseline reproduces print first;
   one named edit; every printed cell the object feeds. Check shared-input
   discrepancies once per consuming result family.

## B. Run the package and reproduce

- **Make the package fast before running it** (`../references/fast-execution.md`).
  Read the code for inefficiencies before the first full run (profiling on a slice or
  single pass) and rewrite them in `work/pkg_fast/`, which the review runs in place
  of the shipped deposit (no runtime threshold). The fast copy may use any algorithm
  or language but computes the same thing (same samples, specifications, estimators,
  variance estimators, resampling level, and replication counts) and **keeps the
  authors' defects** so its output matches theirs (corrected versions are separate
  Rule 6 variants). Save its diff or script mapping against `work/pkg/` and record
  reproduction in `work/pkg_fast/EQUIVALENCE.md` (exhibit, script, comparison target —
  print or deposit's shipped outputs — seeds added for unseeded code, and timings).
  Where the fast copy matches neither print nor a shipped output, run the authors'
  own code for that exhibit before recording `NONREPRODUCED` (a mismatch the original
  does not share is the review's bug). Slowness is not a finding; report timings in
  the reproduction section.
- Inventory software and resources; map every result family (headline, mechanism,
  balance, placebo, robustness, appendix — every printed table and figure).
- **Figures are reproduced like tables; "descriptive" is no exemption.** Rebuild
  plotted data from drawing code or named data, verify the note's sample/windows/
  filters against code, compare rebuilt series/counts to the printed figure, check
  encoding (shared panel scales, size/width/colour mappings, binning, cropping,
  excluded areas), and check every text sentence hung on the figure against plotted
  counts. Redraw where encoding carries the impression (shared scale, value vs count,
  top units dropped). Check reprinted figures against their source; recompute
  code-free theoretical/simulated curves from printed formulas and route to
  `theory-diagnostics` when load-bearing.
- **Every printed table and figure ends in a recorded state** in
  `battery-manifest.csv`: `done` (reproduced), `NONREPRODUCED`, `PROXY`, `BLOCKED`
  with evidence, or `NOT_APPLICABLE` with a reason (schematic, photograph, non-data
  figure). An exhibit with only `NOT_RUN` rows was never examined; "available, not
  run" is not a status (run, prove `BLOCKED`, or obtain a recorded operator waiver).
- **Reproduce anchors** natively: estimate, N, SE/p, fixed effects, weights, and
  clustering. Fixed tolerance: exact match on N and df; relative difference < 1e-4
  on estimates and SEs or agreement to printed rounding. Outside tolerance →
  `NONREPRODUCED` with delta and repair log (never widen tolerance or drop cells).
  Exception for an unseeded stochastic number: `NONREPRODUCED` only outside the range
  of ≥ 199 seeded runs (with fewer, report rank and make no call); log the missing
  seed as a documentation gap.
- **Audit every resampling loop the authors run** (`bootstrap`, `bsample`, `boot`,
  hand-written loops): save replicates; count failed draws and coefficients equal to
  exactly zero; state the thinnest identifying cell's size *m* and expected vanishing
  share ($\approx e^{-m}$); split replicates in half and compare conclusions; where
  draws failed or zeroed, report a Bayesian-bootstrap rerun at the same resampling
  level beside theirs (`../references/methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`).
- **Reconcile code with paper cell by cell**: identifying variation; outcome,
  transform, and units; every claimed subsample rebuilt against *all* published
  columns (match matrix, not diagonal); subset labels checked with `n_dropped`/
  `n_kept`; code implements the cited method, not a lookalike. Triage mismatches via
  rounding → base categories → variance estimator → code block, transcribing printed
  cells from page images before writing "reproduces".

## C. Data audit

Reproduction proves you ran the authors' file, not that it is right. Guard against
both false fraud charges and credulity.

**Always (lite pass, every empirical paper):**
- Fix the target (anchored headline spec, load-bearing variables, version) and map
  each load-bearing variable's chain (`stated source → extraction → transcription →
  cleaning → imputation → transformation → merge → estimation field`). Identify the
  regressor numerically against its source (denominators, deflators, populations) and
  note auditability (field-collected, hand-coded, or third-party).
- **Construct composition and coverage or weighting design:** for every load-bearing
  variable (exposure/treatment, instrument, mediator, headline outcome, key
  denominator), record who/what is counted (subgroups, numerator vs denominator,
  intensive vs extensive margin, coding/ascertainment rules, composite weights), how
  it was sampled, linked, aggregated, or weighted (strata/frames, linkage rates and
  selection, geographic/temporal coverage), its identifying margin, and whether that
  measured construct matches what the adjacent causal-chain link requires. Record
  `construct_composition`, `coverage_weighting_design`, and `identifying_margin` in
  `analysis/code-and-data/source-coverage.csv` and the data-audit report section.
- **File forensics:** workbook `docProps`/`calcChain`, `.dta` timestamps, hidden
  sheets/names/links, zip dates; duplicates, impossible values, digit/heaping tests
  (`../references/anomaly-tests.md`), excess similarity, seam/batch breaks; recompute
  aggregates from subgroup cells (an unexplained residual is a finding).
- **Second records:** match any second copy of the observations (author site, later
  pooled dataset, earlier deposit; `../references/source-protocol.md`) row by row,
  diff matched cells, list unmatched rows, and re-run headlines on each version.

**Escalate to the full audit** when a load-bearing variable is imputed or
reconstructed, an anomaly or construction concern survives, missingness is material,
or the data are the paper's contribution:
- Obtain exact cited sources (`../references/source-protocol.md`; a later edition is
  not the cited source), log identity/hash, map digital to printed pages.
- Audit fidelity on a reproducible random sample plus high-leverage cases against
  printed checksums; separate cited page, cited corpus searched, and historical truth
  (corpus silence is not "didn't happen"); cover each load-bearing variable
  separately.
- Re-plot raw points without fitted curves and check figure furniture against data.
- Rebuild construction and propagate defensible coding ranges (middle = honest noise;
  result-maximising fork only = discretion; outside range = fabrication);
  interval-code vague sources; re-run on measured-only rows; document missingness
  fields, share, pattern, and implied estimand.

Record per-variable status in `analysis/code-and-data/source-coverage.csv`
(`SOURCE_CHECKED`, `PARTIAL`, `INTERNAL_ONLY` [coherence only, never source
correspondence], `BLOCKED`, `NOT_APPLICABLE`) and findings in
`analysis/code-and-data/data-findings.csv` (`../assets/data-findings.csv`). While any
chain is open, report scoped facts, never "the data passed".

**Quantify every construction choice reaching an estimation field** (caps, fills,
weights, rescales) by re-running every table it feeds under the defensible
alternative, or log `BLOCKED` naming the missing input; state direction (understating
defects still count). **Composition and construction sensitivity:** whenever a
load-bearing variable comes from a sampled, unevenly covered, linked, or composite
source, test sensitivity to its sampling strata, component weights, or
linkage/coverage margins and log the runs in `battery-manifest.csv` and `results.csv`.
Check the full pipeline before calling a choice a defect, and apply the reversal test
(would the same error running the other way be dismissed?).

**Evidence ladder:** (1) documentation gap → (2) verified error → (3) undisclosed
discretion → (4) misrepresentation → (5) fabrication. Never use a higher rung's
language on lower-rung evidence; rule out innocent explanations (version, OCR, your
own bug) before rungs 4–5. Feed result-moving corrections straight into D before
reporting.

## D. Fragility battery

**Construction ledger** (`analysis/code-and-data/construction-ledger.md`): every
analytic choice (transforms, sample restrictions with dropped counts against stated N,
variable constructions, simulation machinery with seeds, winsorising, imputation,
rescaling) and every discretionary specification choice not forced by theory (keep
text-justified choices with their justification beside them: test whether an
alternative is as defensible). Re-run each alternative in every column it enters; list
shared-object users on a `consumers: F1, F2` line.

**Manifest** (`analysis/code-and-data/battery-manifest.csv`, header
`../assets/battery-manifest.csv`): one row per check (including unrunnable checks):
`id | family | hypothesis | spec | artifact | seed | state | validity | row_role`,
plus `variant_of | patch | moments | ledger_item | consumer` and sensitivity-discipline
columns `variant_class | stacked_from | causal_timing | perturbation_group` where
applicable (keep `variant_of` for Rule 6 code/data repairs; see
`../references/construction-validity.md` and `check_manifest.py --help`, Check 13).
- `state`: `done` (executed and inspected) · `NONREPRODUCED` · `PROXY` (name
  substitute and limits) · `BLOCKED` · `NOT_RUN` · `NOT_APPLICABLE`.
- `validity`: `clean` · `unvalidated` (review-built calculation awaiting `patch` and
  `moments` JSON per `../assets/moments.json`; once present it is `clean` here, and
  `challenge` later rebuilds it against its requirements) · `invalid` (degenerate,
  unbounded, capped, or lacking power against the paper's estimate — state which in
  notes). Corrections of the paper's own estimate (Rule 8) and variants implementing
  the paper's own documented method are never `invalid` for low power or distance moved.
- `row_role`: `verdict-bearing`, or `rebuttal` (re-run of the paper's selected
  estimate — holding corroborates nothing, failing counts against).

**Results** (`analysis/code-and-data/results.csv`, schema `../assets/results.csv`):
every check producing a number. Run `python3 <review skill>/scripts/check_manifest.py
--root <job>` and `python3 <review skill>/scripts/check_inference.py --root <job>`
once fired modules have reported; both must pass before `COMPLETE` (missing module
reports leave the stage `INTERIM`).

**Three dimensions for every empirical estimate** (`../references/design-matrix.md`,
`../references/software-examples.md`): (1) practical magnitude (outcome units vs
baseline; realistic dose / standardised at regressor's variation level), (2)
design-appropriate significance, and (3) Shapley/LMG share of the outcome's **TOTAL**
variance (raw Shapley $\div$ total SS, at individual level for cell regressions;
never $\div R^2$, never a share of explained variance even labelled, and never
partial $R^2$, nested $\Delta R^2$, or $\eta^2$; `NOT_APPLICABLE` if no $R^2$-style
decomposition exists, `NOT_RUN` if infeasible).

**The checks:**
1. **Finish the authors' own battery** first: extend checks run on a subset but
   claimed generally to omitted cells by editing their script.
2. **Inference:** cluster or randomization inference at the real assignment level;
   few-cluster tools (G*, CV3, WCR-S — `../references/designs/few-clusters.md`,
   `../references/methods/mackinnon_nielsen_webb_2023_few_clusters.md`,
   `../references/methods/hansen_2026_jackknife_se.md`); multiple-testing correction
   per claim family; spatial and serial correlation (`../references/designs/spatial.md`,
   `../references/designs/time-series.md`); collapse test when a regressor is constant
   within coarser units (`../references/designs/few-clusters.md`); direct A−B test for
   "significant in A, not B" (`../references/methods/gelman_stern_2006_difference_test.md`);
   Type M / Edlin factor on headlines (`../references/methods/gelman_carlin_2014_type_ms.md`).
   **Normal-approximation check:** for every headline object nonlinear in estimates
   printed with a normal-type SE/CI and every object the authors bootstrapped (trigger
   list and recipes in `../references/design-matrix.md` and
   `../references/software-examples.md`), run a Bayesian bootstrap ($B \ge 10{,}000$,
   or largest feasible $B$ with noise floor, weighted at the resampling/cluster level)
   and compare against $\mathcal{N}(\text{est}, \text{SE}^2)$ via
   `../scripts/sk_distance.py` ($\tau = 0.1$ default; save p-p plot and record SK
   distance, floor, verdict, and quantiles in `results.csv`). Whatever the distance,
   test every claim bound (`--claim`) against the bootstrap tail at the paper's
   interval level: restate failing bounds with bootstrap quantiles, and do not overturn
   holding bounds on SK distance alone. Quantiles carry no coverage guarantee and
   never override few-cluster, weak-IV, or boundary rules
   (`../references/methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`).
3. **Stability:** leave-one-out (check sign of $b_{\text{full}} - b_{\text{drop}}$),
   influence, transforms (undo load-bearing invertible transforms), subsets, timing,
   negative controls, placebos inside the corrected specification (passing placebo =
   failure to reject unless equivalence-tested,
   `../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`); always state
   levels and denominators beside percentages.
4. **Specifications the authors avoided:** their robustness menu is the floor — run
   defensible untried alternatives (pre-treatment level × period, separate numerator/
   denominator, untried comparison groups or FE structures). Name the threat beside
   "robust". Reviewer-added controls, fixed effects, stacks, sample cuts, and external
   proxies obey the sensitivity discipline in `../references/construction-validity.md`
   (single-component parents in `stacked_from`, `causal_timing` and CFP note,
   `perturbation_group` tags across sibling columns/outcomes, and paired interactions
   for multi-unit exclusions).
5. **Modules:** walk the table below per result family, record fired/not-fired with
   evidence in `analysis/code-and-data/module-walk.md`, and dispatch each fired module
   as its own job (`analysis/code-and-data/<module>-REPORT.md`; inapplicable modules
   write a stub with `Status: NOT_APPLICABLE — <failed condition>`). State outcomes in
   each module's own terms (e.g. whimsical effect `UNTESTED` with `warrant` grade).

   **Parallel execution and one owner per check:** complete A–C, the construction
   ledger, and the walk first; run fired modules in parallel while finishing D, then
   fold module leads into the stage report and run the gates. Overlapping checks run
   once under their owner (others cite by `id` and state any disagreement in prose
   without writing competing rows): `small-n-diagnostics` owns the few-cluster ladder
   (G*, CV3, restricted wild bootstraps, RI) plus MDE and equivalence intervals for
   covered results; `controls-samples-diagnostics` owns OVB sensitivity when fired
   (`cross-sectional-diagnostics` names it); `shift-share-diagnostics` owns a
   shift-share regressor's shock-level jackknife and G*. Module workers put leads
   under `## Leads for later stages`, prefix scripts/logs in `work/scripts/` and
   `work/logs/`, give manifest rows a distinct ID prefix from narrative finding
   headings (for example `M-CTL1` in `battery-manifest.csv` against `CTL1` in the
   module report) so citations never collide, and append to `results.csv` and
   `battery-manifest.csv` under a file lock (never regenerate shared ledgers from
   scratch once modules have appended).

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
   | Randomised assignment | `experiment-diagnostics` |
   | Levels regression of trending series, or a model fitted to trending aggregates | `time-series-diagnostics` |
   | A load-bearing theorem, proof, or derivation | `theory-diagnostics` |
   | A headline number from solving, simulating, or calibrating a model | `quantitative-model-diagnostics` |
   | Any load-bearing conclusion, structural parameter reading, or policy prescription derived from a formal or calibrated model (not purely reduced-form contrasts; identifying assumptions belong to empirical modules) | `whimsical-assumptions-diagnostics` |

   Simulation and resampling loops follow `../references/simulation-harness.md`.
6. **Account for survival:** name each surviving check's `estimand_id` and `row_role`
   beside the claim (a `rebuttal` survivor is stability, not corroboration) and record
   untested margins explicitly.

## Output

`review/code-and-data-REPORT.md` from `../assets/report-template.md`, findings `C1, C2,
…`, covering code against text, reproduction (with fast-copy timings), data audit
(statuses and ladder rung reached), and the battery; every artifact above; module
reports. Each unresolved item states feasibility and verdict relevance (feasible,
verdict-bearing items are run or operator-waived). Leads for `claims`: surviving
estimates, under what conditions, and untested margins.

`COMPLETE` = every family anchored, ledger and manifest built, applicable checks done
with inspected output, `check_manifest.py` and `check_inference.py` passing.
`INTERIM` = required check or artifact missing (name it, keep working on independent
items). `BLOCKED` = nothing anchorable, with exact evidence — printed tables and
figures still read.
