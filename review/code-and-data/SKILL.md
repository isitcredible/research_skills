---
name: code-and-data
description: >-
  Second review stage: read the code against the text (with the formula map), run the
  replication package and reproduce its anchors, audit how the load-bearing variables
  were built from their sources, and stress-test every result family with the
  fragility battery and its design-specific modules.
---

# Code and data

Tests whether code matches text (A), the deposit reproduces print (B), data match sources (C), and results survive defensible alternatives (D). Surviving results are reported as strong.

**Classify each result family first** (headline, mechanism, balance, placebo, robustness, appendix) from `paper`'s claim kinds (`../references/design-matrix.md`) as **estimates**, **measurements** (`../modules/measurement-diagnostics/`), **theorems** (`../modules/theory-diagnostics/`), **calibrated/simulated numbers** (`../modules/quantitative-model-diagnostics/`), or hybrid. Conclusions from formal/calibrated models also fire `../modules/whimsical-assumptions-diagnostics/`. Run only the checks each kind owes; if code or text shows a misclassified kind, correct it in the report with the supporting sentence and run what the new kind owes.

**Ground rules:**
- **Verifiable evidence only:** executed run, counterexample, `file:line` mismatch, primary-source page, coverage count, or printed cell. Quantify effects where computable; else state size is unknown.
- **Verification vs reanalysis (`../references/methods/clemens_2017_failed_replications.md`):** deposit code failing to match print is a record error; a differing defensible alternative leaves the printed cell standing.
- **Data without code (`Deposit: partial`):** write scripts in `work/scripts/` from printed methods, reproduce print first, then run all checks.
- **No deposit (`Deposit: none`):** calibrated vector-PDF coordinate extraction with stated error budget is eligible for reanalysis; raster digitization stays diagnostic unless reading error is propagated. Rebuild printed equations in `work/scripts/` as `no-code; review_rebuild` in `formula-map.csv`.
- **Blocked checks need proof:** file, command, error, and attempted repair (or the listing below if undeposited), written in manifest `notes` with `artifact = NA`. Rebuild missing generated intermediates from raw inputs first; log failed repairs for `PROGRESS.md`.
- **Absences need a listing:** within two lines of any deposit/packet absence ("not in the deposit", "no code for Table 3"; in `notes` for CSV rows), include `listing: <path to saved directory listing or grep output>` (checked by `audit-review`'s `check_coverage.py`). Unobtainable external works use logged search routes and `unverified-here` (`../SKILL.md` Rule 7).

## A. Code against text (before running)

1. **Trace specifications** from displayed table rows (not general table notes) to estimation lines; log at `file:line` every hidden drop, trim, control/FE/clustering difference, and convergence workaround.
2. **Formula map (`analysis/code-and-data/formula-map.csv`):** one row per printed equation, appendix definition, and data-construction rule (`printed_ref`, `implementing_file_line`, `status` in `identical | differs | not-implemented | no-code | no-code; review_rebuild`, `discrepancy`). Check code-free data rules directly against deposited data files (`identical`/`differs`). Verify every fixed-effect term, control interaction (e.g. flat controls vs period-interacted controls), loop branch, and estimator–outcome pairing (flagging multiplicative/count estimators such as Poisson/PPML run on log- or IHS-transformed outcomes) against both the printed equation and the exhibit note. Grep the deposit for mirrors of every `differs` row. Verify load-bearing derived algebra (FOCs, comparative statics, decompositions, welfare/variance formulas) in a saved Python script (`sympy` + seeded randomized/boundary checks, `../references/software-examples.md`). Route proofs/theorems to `theory-diagnostics`.
3. **Feasibility and provenance:** inspect `review/deposit-inventory.json`, probing `unknown` files before calling them simulated/restricted, and document available inputs per exhibit before declaring anything unverifiable.
4. **Precise corrections:** verify native baseline reproduces print, make one named edit at a time, and propagate shared-input fixes across all consuming result families.

## B. Run the package and reproduce

- **Native software first (`../references/software-examples.md`):** exhaust and log the search for Stata/MATLAB before translating. If genuinely unavailable, use `code-translator` into `work/pkg_fast/` keeping author defects intact, verify against author logs and print, and log the missing engine, any `GAP`, and convention differences in `EQUIVALENCE.md`.
- **Fast copy (`../references/fast-execution.md`):** when runtime limits the battery, profile on a slice, optimize in `work/pkg_fast/` keeping author defects intact, and log equivalence, seeds, and timings in `work/pkg_fast/EQUIVALENCE.md`. Before calling `NONREPRODUCED`, re-run unmodified code on any mismatch. Slowness is never a finding.
- **Tables and figures alike:** rebuild every printed exhibit from code or data (no "descriptive" exemption); audit figure filters, panel scales, encoding, and text hung on counts; redraw distorting figures and recompute code-free curves. Every exhibit ends in `battery-manifest.csv` as `done`, `NONREPRODUCED`, `PROXY`, `BLOCKED` (with proof), or `NOT_APPLICABLE` (with reason) — never `NOT_RUN` alone.
- **Tolerances:** N and df exact; estimates and SEs within `1e-4` relative or printed rounding (never widen after a mismatch). An unseeded stochastic number is `NONREPRODUCED` only outside the range of $\ge 199$ seeded runs (log the missing seed).
- **Resampling loops:** save replicates, count failed draws and exact zeros, compute the vanishing share of the thinnest identifying cell ($\approx e^{-m}$), split replicates in half to check stability, and compare with a Bayesian bootstrap when draws fail or zero (`../references/methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`).
- **Cell-by-cell reconciliation:** verify identifying variation, outcome transforms/units, subsample match matrices, `n_dropped`/`n_kept`, and method fidelity. Triage mismatches in order: rounding → base categories → SEs → code block. Confirm print on page images (Rule 4).

## C. Data audit

**Lite pass (every empirical paper):**
- **Constructs & coverage (`analysis/code-and-data/source-coverage.csv`, template `../assets/source-coverage.csv`):** map each load-bearing variable (`source → extraction → cleaning → imputation → transform → merge → field`), recording `construct_composition`, `coverage_weighting_design`, and `identifying_margin`, and check alignment with adjacent causal-chain links.
- **File forensics:** inspect workbook `docProps`/`calcChain`, `.dta` timestamps, hidden sheets, and zip dates; run `python3 <review skill>/scripts/check_rng_streams.py <deposit>` including figure-only/"representative" sheets and digitized vector data ("0 hit(s)" is not a pass if no numeric column was screened); reconcile row counts against captions; check duplicates, impossible values, batch breaks, and digit/heaping tests (`../references/anomaly-tests.md`); recompute aggregates from cells.
- **Domain, identity, and merge sanity:** before running regressions, print raw aggregate totals and treatment/policy shares by year across pre-, treatment-, and post-policy periods (checking whether the policy or exposure actually turns on and off when claimed); tabulate broad categories (e.g. 1-/2-digit industry, sector, region, unit type) separately for treated and control samples to verify every unit belongs to the claimed population (and test excluding out-of-domain units when present); check stock–flow consistency (e.g. investment vs capital stock, factor ratios), accounting/share bounds (shares exceeding 100% flag wrong-denominator indices such as Leontief row sums vs Ghosh allocation shares), and deflator consistency across variables; check integer-stored hierarchical codes (SITC, HS, ISIC, FIPS, ZIP) for stripped leading zeros causing cross-category misassignment, and list the largest absent units/countries in multi-unit panels to catch silent merge drops from non-standard numeric/ISO codes. Whenever a variable breaks a physical/accounting bound, misclassifies units, or drops major units, diagnose the root cause in the code or raw data rather than logging the symptom alone.
- **Second records:** row-diff any second copy (`../references/source-protocol.md`) and re-run headlines.

**Escalate to full audit** if a load-bearing variable is imputed/reconstructed, an anomaly survives (including confirmed PRNG hits after ruling out simulation/jitter), missingness is material, or data are the paper's contribution (always when `measurement-diagnostics` fires):
- **Exact cited editions** (`../references/source-protocol.md`), **reproducible random sample + high-leverage audit** against printed checksums (keeping cited page, searched corpus, and truth distinct), and **re-plotted raw points**.
- **Defensible coding ranges:** interval-code vague sources, run measured-only rows, and locate author coding: middle = honest noise; favourable edge = report dependence (call undisclosed discretion, rung 3, only when undisclosed AND either consistent across several independent choices out of all examined or documented); outside range = verified error (rung 2) once the cited source is opened and contradicts it, else unexplained anomaly (rung 1).

**Source status:** assign bare `SOURCE_CHECKED`, `PARTIAL`, `INTERNAL_ONLY`, `BLOCKED`, or `NOT_APPLICABLE` in `coverage_status`. Never say "the data passed" while any chain is open.

**Construction choices:** quantify every construction choice reaching estimation (strata, weights, linkage) in `battery-manifest.csv`/`results.csv`. A rebuilt variable used in estimation gets two rows: the rebuilt variable (before/after change) and the estimate run on it (paired-difference movement, Rule 8; see `../modules/iv-diagnostics/SKILL.md` for IV).

**Five-rung evidence ladder** (report in `code-and-data-REPORT.md`; `verdict` inherits the rung):
1. documentation gap; 2. verified error; 3. undisclosed discretion; 4. misrepresentation; 5. fabrication.

Never use higher-rung language on lower-rung evidence. Unexplained anomalies lacking their underlying source stay on rung 1. Before rungs 4–5, rule out version differences, OCR errors, and review bugs.

## D. Fragility battery

**Logging & `validity`:** log every check in `battery-manifest.csv` and `results.csv` (schemas in `../assets/`). Summarize discretionary choices in the report. Reserve `variant_of` strictly for Rule 6 code/data repairs (requires `patch` + `moments`); checks on already-repaired data name the repaired row as baseline instead. Splits use `variant_class = subsample` with `moments` saved.

Set `validity` to one of:
- `clean`;
- `unvalidated`: review-built calculation not yet checked under Rule 6;
- `invalid`: degenerate/capped calculation, or a review-added test (e.g. placebo) whose pre-result power was too low to detect the claimed effect. Never mark `invalid`: an unbounded weak-IV-robust set, a Rule 8 estimand correction, or a run of the paper's documented method (if a valid correction yields zero residual variance, the point estimate stays `clean` and only the degenerate inference row is `invalid`). An imprecise sensitivity variant that ran cleanly is `clean` (`cannot separate`). `verdict` marks a test `invalid` if `challenge` rules it mis-specified.
- `not-run`: `BLOCKED`, `NOT_APPLICABLE`, `NOT_RUN`, or unreadable inputs ("read from logs, not re-run" in `notes`; rest no finding on it alone).

**Gates & proportionality:** `check_manifest.py --root <job>` and `check_inference.py --root <job>` must pass before `COMPLETE` (structural checks only; substance is Rule 11). Size the battery to claims and sample: once a verified upstream defect (exact collinearity, empty deposit, broken variable) settles an estimand, test only open margins rather than running redundant permutations.

**Three dimensions (`../references/design-matrix.md`, `../references/software-examples.md`):** report (1) practical magnitude in outcome units against baseline and (2) design-appropriate significance for every empirical estimate, and (3) **Shapley/LMG share of outcome TOTAL variance** (raw Shapley $\div$ total SS, individual-level for collapsed cells; never $\div R^2$, partial $R^2$, nested $\Delta R^2$, or $\eta^2$, except single-factor group contrasts where $\text{SS}_{\text{between}}/\text{SS}_{\text{total}}$ coincides with $\eta^2$) for **headline estimates and any claim about how much a factor explains** (`NOT_APPLICABLE` on auxiliary rows or when undefined).

**Checks:**
1. **Finish the authors' battery** across omitted outcomes/columns where generality was claimed.
2. **Inference:** clustering/RI at assignment level; few-cluster ladder (`../references/designs/few-clusters.md`, Rule 9); multiple testing; spatial/serial correlation (`../references/designs/spatial.md`, `../references/designs/time-series.md`); collapse test (`../references/design-matrix.md`); direct A−B tests (`../references/methods/gelman_stern_2006_difference_test.md`); Gelman–Carlin Type S/M and Edlin factor against external plausible effects only (`../references/methods/gelman_carlin_2014_type_ms.md`, never observed power); Bayesian-bootstrap normal-approximation checks (`../scripts/sk_distance.py`) for nonlinear/bootstrapped headlines.
3. **Stability:** leave-one-out, influence, undoing invertible transforms, subsets/timing, negative controls, equivalence-tested placebos (`../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`); report levels and denominators beside percentages.
4. **Avoided specs & sensitivity discipline (`../references/construction-validity.md`):** tag reviewer perturbations in `battery-manifest.csv` with `variant_class`, `stacked_from` parents, `causal_timing` (with CFP note on contemporaneous/post-treatment controls), `perturbation_group`, and paired interactions for multi-unit exclusions (4+ clusters).
5. **Diagnostic modules (`analysis/code-and-data/module-walk.md`):** give every folder in `../modules/` its own table row by exact folder name (`yes` or `no`; non-fired rows give a 3+-word reason with no stub; move any stale report from an earlier run to `work/bin/`). Dispatch fired modules in parallel on large deposits (each writes `<module>-REPORT.md` from `../assets/report-template.md`, prefixes scripts/logs and manifest IDs distinctly from finding headings, and appends to shared CSVs under a file lock). Single owners for overlapping checks (other modules cite `<ID>` with `counts once with <ID>`):
   - `small-n-diagnostics`: few-cluster ladder, MDE/equivalence;
   - `controls-samples-diagnostics`: OVB;
   - primary design module (first matching row below): source accounting, leave-one-out influence, collapse test;
   - `shift-share-diagnostics`: shock jackknife and effective count $G^*$.

| Design feature | Module (`../modules/`) |
|---|---|
| Cutoff, threshold, running variable, kink, geographic boundary | `rdd-diagnostics` |
| Instrument / 2SLS / fuzzy design | `iv-diagnostics` |
| Cross-sectional regression on controls (esp. spatial; causal checks only if claim is causal) | `cross-sectional-diagnostics` |
| `ln(1+x)`, asinh, counts, per-capita scaling, weak denominators in a regression | `scale-sensitive-diagnostics` |
| Few units or clusters, or load-bearing null | `small-n-diagnostics` |
| Horse race, mediator/same-source control, robustness/pre-treatment control, treatment/outcome-affected control or sample, subset cut, aggregate attribution, transported denominator, or headline-bearing or unjustified cross-column discretionary choice in a regression | `controls-samples-diagnostics` |
| Panel variation without discrete treatment event | `panel-diagnostics` |
| Difference-in-differences / event study | `did-event-study-diagnostics` |
| Shift-share / exposure-weighted regressor or instrument | `shift-share-diagnostics` |
| Synthetic control / synthetic DiD | `synthetic-control-diagnostics` |
| Randomized assignment | `experiment-diagnostics` |
| Levels regression of trending series, or model fitted to trending aggregates | `time-series-diagnostics` |
| Headline or supporting result is a measurement (index, series, aggregate, dataset, estimate correction) | `measurement-diagnostics` |
| Load-bearing theorem, proof, or derivation | `theory-diagnostics` |
| Headline number from solving, simulating, or calibrating a model | `quantitative-model-diagnostics` |
| Load-bearing conclusion, structural parameter, or policy claim from a formal/calibrated model | `whimsical-assumptions-diagnostics` |

Loops follow `../references/simulation-harness.md`.

**Account for survival** beside each claim with each check's `estimand_id` and `row_role` (`../references/construction-validity.md`): `verdict-bearing` survivors count for the claim; `rebuttal` rows bear only on what the paper says of that result, never on the claim's grade. Record untested margins explicitly.

## Output

- `review/code-and-data-REPORT.md` (`../assets/report-template.md`, findings `C1, C2, …`): code vs text (feasibility, discretionary choices), reproduction (with fast-copy timings), data audit (ladder rung and findings), and battery.
- `formula-map.csv`, `battery-manifest.csv`, `results.csv`, `source-coverage.csv`, `module-walk.md`, and fired module reports.
- Named feasible unresolved verdict-bearing items (run each or get an operator waiver) and leads for `investigate` (especially surprising estimate movements, unresolved anomalies, broken bounds, and cross-file puzzles) and `claims`.
