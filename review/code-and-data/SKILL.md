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

Classify each result family (headline, mechanism, balance, placebo, robustness, appendix) as **estimates**, **theorems** (`../modules/theory-diagnostics/`), **calibrated/simulated numbers** (`../modules/quantitative-model-diagnostics/`), or hybrids; conclusions read through formal/calibrated models also fire `../modules/whimsical-assumptions-diagnostics/`.

**Ground rules:**
- **No finding without a construction** (executed run, counterexample, or `file:line` mismatch quantified on printed cells where code runs). Keep verification apart from reanalysis (`../references/methods/clemens_2017_failed_replications.md`).
- **Missing code vs missing deposit:** *Data without code (`Deposit: partial`):* write analysis from printed methods and data in `work/scripts/`, reproduce print first, then run every check. *No deposit (`Deposit: none`):* exact vector-PDF coordinate extraction (axis-calibrated, error-budgeted) is eligible for reanalysis; raster digitization stays diagnostic unless error is propagated; rebuild printed equations in `work/scripts/` and log `review_rebuild` beside `no-code` in `formula-map.csv`.
- **Blocked checks need proof** (file, command, error, attempted repair). Rebuild missing generated intermediates from raw inputs first; log failed repairs in the report for `PROGRESS.md`.

## A. Code against text (before running)

1. **Trace specifications** from displayed table rows (not notes) to estimation lines; log hidden drops, undocumented trims, differing controls/FEs/clustering, and convergence workarounds at `file:line`.
2. **Formula map (`analysis/code-and-data/formula-map.csv`):** one row per printed equation, appendix definition, and data-construction rule (`printed_ref | implementing file:line | identical/differs/not-implemented/no-code | exact discrepancy`). Grep the deposit for mirrors of every `differs` row. For load-bearing derived equations — first-order conditions, comparative statics, decompositions, and welfare or variance formulas, including in empirical and hybrid papers — check the algebra in a saved Python script (`sympy` plus seeded randomized and boundary numerical checks, `../references/software-examples.md`) rather than eyeballing prose; route full proofs and theorems to `theory-diagnostics`.
3. **Feasibility and provenance:** check `review/deposit-inventory.json` (probe `unknown` files before calling them simulated/restricted) and document available inputs per exhibit in the report before declaring anything unverifiable.
4. **Precise corrections:** confirm native baseline reproduces print, make one named edit, and propagate shared-input fixes across all consuming result families.

## B. Run the package and reproduce

- **Original software first (`../references/software-examples.md`):** exhaust and log native search before translating. If Stata or MATLAB is genuinely unavailable, use the `code-translator` skill (when installed) to translate into `work/pkg_fast/` keeping author defects intact, verify against author logs and print, and log the missing native engine and any `GAP` or convention differences in `EQUIVALENCE.md`.
- **Fast copy first (`../references/fast-execution.md`):** profile on a slice, optimize in `work/pkg_fast/` keeping author defects intact, and log equivalence, seeds, and timings in `work/pkg_fast/EQUIVALENCE.md`. On mismatch against both print and shipped output, run unmodified code before calling `NONREPRODUCED`. Slowness is never a finding.
- **Tables and figures alike ("descriptive" is no exemption):** rebuild every printed exhibit from drawing code or named data; audit figure filters, panel scales, encoding, and text hung on counts; redraw distorting figures; recompute code-free curves. Every exhibit ends in `battery-manifest.csv` as `done`, `NONREPRODUCED`, `PROXY`, `BLOCKED` (with proof), or `NOT_APPLICABLE` (with reason) — never `NOT_RUN` alone.
- **Tolerances:** N and df exact; estimates/SEs within `1e-4` relative or printed rounding (never widen). Unseeded stochastic numbers are `NONREPRODUCED` only outside ≥ 199 seeded runs (log missing seed).
- **Resampling loops:** save replicates, count failed draws and exact zeros, compute thinnest-cell vanishing share ($\approx e^{-m}$), split replicates in half, and compare against a Bayesian bootstrap when draws fail/zero (`../references/methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`).
- **Cell-by-cell reconciliation:** verify identifying variation, outcome transforms/units, full subsample match matrices, `n_dropped`/`n_kept`, and cited method fidelity (triage: rounding → base categories → SEs → code block). Confirm print on page images before writing "reproduces".

## C. Data audit

**Lite pass (every empirical paper):**
- **Constructs & coverage (`analysis/code-and-data/source-coverage.csv`, template `../assets/source-coverage.csv`):** map each load-bearing variable (`source → extraction → cleaning → imputation → transform → merge → field`) and record `construct_composition`, `coverage_weighting_design`, and `identifying_margin`, checking correspondence with adjacent causal-chain links.
- **File forensics:** inspect workbook `docProps`/`calcChain`, `.dta` timestamps, hidden sheets, zip dates; run `python3 <review skill>/scripts/check_rng_streams.py <deposit>` (incl. figure-only/representative sheets and digitized vector data) and reconcile sheet row counts against captions; check duplicates, impossible values, batch breaks, digit/heaping tests (`../references/anomaly-tests.md`), and recompute aggregates from cells.
- **Second records:** row-diff any second copy (`../references/source-protocol.md`) and re-run headlines.

**Escalate to full audit** if a load-bearing variable is imputed/reconstructed, an anomaly survives (incl. confirmed empirical PRNG match once simulation/jitter is ruled out), missingness is material, or data are the paper's contribution: obtain exact cited editions (`../references/source-protocol.md`), audit a reproducible random + high-leverage sample against printed checksums (keeping cited page, searched corpus, and truth distinct), re-plot raw points, and rebuild across defensible coding ranges (interval-coding vague sources; running measured-only rows; read authors' coding against the range: middle = honest noise, result-maximizing fork only = discretion, outside range = fabrication).

Assign `SOURCE_CHECKED`, `PARTIAL`, `INTERNAL_ONLY` (internal coherence only, never source correspondence), `BLOCKED`, or `NOT_APPLICABLE` in `source-coverage.csv`; while any chain is open, report scoped facts, never "the data passed". Quantify every construction choice reaching estimation (incl. strata/weight/linkage sensitivity logged in `battery-manifest.csv` and `results.csv`), apply the reversal test, and report data findings in `code-and-data-REPORT.md` on the **five-rung evidence ladder**: (1) documentation gap, (2) verified error, (3) undisclosed discretion, (4) misrepresentation, (5) fabrication. An unexplained anomaly lacking its underlying source sits on rung 1 (describe as an unexplained anomaly; assert no higher rung). Before rungs 4–5, rule out innocent explanations (version difference, OCR, or your own bug). Never use higher-rung language on lower-rung evidence.

## D. Fragility battery

Log every check in `battery-manifest.csv` and `results.csv` (column schemas in `../assets/`, validated by `check_manifest.py`; summarize discretionary choices in the stage report; reserve `variant_of` for Rule 6 repairs). Set `validity` to `clean`, `unvalidated` (review-built calculation awaiting `patch`/`moments`), or `invalid` (degenerate, unbounded, capped, or an underpowered reviewer-added test — never `invalid` for Rule 8 estimand corrections or variants implementing the paper's documented method; if a valid correction yields degenerate inference such as zero residual variance, the point-estimate row stays `clean` and only the degenerate inference rows are `invalid`). After fired modules finish, `check_manifest.py --root <job>` and `check_inference.py --root <job>` must pass before `COMPLETE`.

**Proportionality:** Size the battery to the paper's claims and sample. Once a verified upstream defect (such as exact collinearity, an empty deposit, or a broken variable) already settles an estimand, test only the margins still open rather than running exhaustive redundant permutations.

**Three dimensions for every empirical estimate (`../references/design-matrix.md`, `../references/software-examples.md`):** (1) practical magnitude in outcome units against baseline, (2) design-appropriate significance, and (3) Shapley/LMG share of the outcome's TOTAL variance (raw Shapley $\div$ total SS, individual-level on cells — never $\div R^2$, explained variance, partial $R^2$, nested $\Delta R^2$, or $\eta^2$, except a single-factor group contrast without other regressors where Shapley/LMG equals $\text{SS}_{\text{between}}/\text{SS}_{\text{total}}$ and coincides algebraically with $\eta^2$, reported as the single-factor Shapley share of total variance; `NOT_APPLICABLE` if undefined).

**Checks:**
1. **Finish the authors' battery** across omitted outcomes/columns where generality was claimed.
2. **Inference:** assignment clustering/RI, few-cluster ladder (`../references/designs/few-clusters.md`), multiple testing, spatial/serial (`../references/designs/spatial.md`, `../references/designs/time-series.md`), collapse test, direct A−B tests (`../references/methods/gelman_stern_2006_difference_test.md`), Gelman–Carlin Type S/M design analysis and Edlin factor against externally plausible effects only — never observed/post-hoc power at the paper's estimate (`../references/methods/gelman_carlin_2014_type_ms.md`), and Bayesian-bootstrap normal-approximation checks (`../scripts/sk_distance.py`) for nonlinear/bootstrapped headlines (`../references/design-matrix.md`).
3. **Stability:** leave-one-out, influence, undoing invertible transforms, subsets/timing, negative controls, equivalence-tested placebos (`../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`); report levels/denominators beside percentages.
4. **Avoided specs & sensitivity discipline (`../references/construction-validity.md`):** test defensible omitted alternatives, naming threats. Tag reviewer-added perturbations in `battery-manifest.csv` (`variant_class`, `stacked_from` parents, `causal_timing` + CFP note on contemporaneous/post-treatment controls, `perturbation_group`, paired interactions for multi-unit exclusions).
5. **Diagnostic modules (`analysis/code-and-data/module-walk.md`):** walk the table per result family after A–C, then dispatch fired modules in parallel (writing `<module>-REPORT.md`, prefixing scripts/logs and manifest IDs distinctly from finding headings, appending shared CSVs under file lock; non-fired modules give a 3+-word reason on their row with no stub). Single owners for overlapping checks: `small-n-diagnostics` (few-cluster ladder, MDE/equivalence), `controls-samples-diagnostics` (OVB), `shift-share-diagnostics` (shock jackknife and $G^*$).

| Design feature | Module (`../modules/`) |
|---|---|
| Cutoff, threshold, running variable, kink, geographic boundary | `rdd-diagnostics` |
| Instrument / 2SLS / fuzzy design | `iv-diagnostics` |
| Cross-sectional OLS on controls (esp. spatial units) | `cross-sectional-diagnostics` |
| `ln(1+x)`, asinh, counts, per-capita scaling, weak denominators | `scale-sensitive-diagnostics` |
| Few units or clusters, or load-bearing null | `small-n-diagnostics` |
| Horse race, mediator/same-source control, subset cut, transported denominator, discretionary choice | `controls-samples-diagnostics` |
| Panel variation without discrete treatment event | `panel-diagnostics` |
| Difference-in-differences / event study | `did-event-study-diagnostics` |
| Shift-share / exposure-weighted regressor or instrument | `shift-share-diagnostics` |
| Synthetic control / synthetic DiD | `synthetic-control-diagnostics` |
| Randomized assignment | `experiment-diagnostics` |
| Levels regression of trending series, or model fitted to trending aggregates | `time-series-diagnostics` |
| Load-bearing theorem, proof, or derivation | `theory-diagnostics` |
| Headline number from solving, simulating, or calibrating a model | `quantitative-model-diagnostics` |
| Load-bearing conclusion, structural parameter, or policy claim from a formal/calibrated model | `whimsical-assumptions-diagnostics` |

Loops follow `../references/simulation-harness.md`. Account for survival beside each claim (`estimand_id`, `row_role`; `rebuttal` shows stability, not corroboration) and record untested margins.

## Output

`review/code-and-data-REPORT.md` (`../assets/report-template.md`, findings `C1, C2, …`) covering code vs text (incl. feasibility & discretionary choices), reproduction with fast-copy timings, data audit (ladder rung & findings), and battery — plus `formula-map.csv`, `battery-manifest.csv`, `results.csv`, `source-coverage.csv`, `module-walk.md`, and fired module reports. Name feasible unresolved verdict-bearing items (run or obtain operator waiver) and pass leads to `claims`.
