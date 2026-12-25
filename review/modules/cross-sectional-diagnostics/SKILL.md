---
name: cross-sectional-diagnostics
description: >-
  Diagnostics for cross-sectional observational designs: functional form,
  common support, influence and leave-region-out, dependence structure
  including geography, negative controls, and omitted-variable-bias
  robustness values benchmarked against named covariates. Invoke from
  `code-and-data` for cross-sectional claims resting on a control set.
---

# Cross-sectional diagnostics

Measure how much the claim depends on choices the reader cannot see — which
controls, which functional form, which observations, which error structure —
and, where the claim is causal, how much unobserved confounding it could
absorb. A causal reading of a cross-sectional regression rests wholly on its
control set, so the control set is a claim to be tested, not a given.

Trigger: a cross-sectional regression behind a target result. Where the claim
is causal and rests on the control set, every check below applies. Where the
regression describes, predicts, or constructs (a hedonic, a conditional mean
reported as such, an imputation), it owes the functional-form, influence,
dependence, and collapse checks only, because it claims no effect to confound:
negative controls, the robustness value, and the selection-on-observables
finding are `NOT_APPLICABLE` there. `NOT_APPLICABLE` for results whose
identification another module covers; OLS columns the claim leans on stay in
scope.

## Core checks

- **Functional form and common support.** Re-estimate under defensible
  alternative forms; check that treated and untreated observations overlap
  in covariate space, and report where the estimate comes from
  extrapolation. When support fails, route the answer: re-estimate on the
  supported region (trim or re-weight) and report whether the estimate
  survives on common support; an estimate carried by extrapolation is
  labelled descriptive, not verdict-bearing. Where a claim rests on an
  imposed shape (linearity,
  monotonicity), test it rather than eyeball a scatter: `binstest`
  (binscatter) formally rejects or clears the parametric form, and
  `nprobust`/`lpdensity` give a nonparametric conditional-mean or density
  alternative with valid inference — see the battery's software examples.
- **Influence and leave-region/group-out.** Cross-country and cross-region
  regressions are routinely carried by a continent or a handful of
  observations; report the full leave-out range. Leverage is a property of
  the functional form, not of the observation: reproduce the exact
  published column first, then run DFBETA/influence on *that* spec — the
  influential tail can sit at opposite ends under levels versus logs. Report
  the sign of `b_full − b_drop` with the range: a unit whose deletion
  strengthens the estimate is influence working against the result, not
  fragility of it.
- **Within-estimator source accounting and across-link alignment.** Decompose
  the residual identifying variance ($\sum w_i \tilde{x}_i^2$) and covariance
  numerator ($\sum w_i \tilde{x}_i \tilde{y}_i$) across natural groups
  (`../../scripts/source_accounting.py --mode ols`;
  `../../references/design-matrix.md`, "Source-accounting record"). Whenever
  group fixed effects are absent, separate **within-group** contributions from
  **between-group** contrasts and flag opposite-sign cancellation (shares below
  0 or above 100 per cent) — without that split, a regressor collinear with
  group reads as balanced despite zero within-group variation. Where the paper
  estimates separate mechanism ($X \to M$) and outcome ($X \to Y$) regressions,
  compare their source-accounting profiles side by side (`--y m,y` or
  `--compare`), and test composition/coverage sensitivity whenever a
  load-bearing variable is sampled, linked, or composite. Follow up stark splits
  with a direct between-group difference test (Rule 8) and log every run in
  `battery-manifest.csv` and `results.csv`.
- **Dependence structure, including geography.** Neighbors resemble
  neighbors; unit-level robust errors on spatially smooth data fake
  precision. What fakes it is spatial correlation in the score, x̃·ε̂ (the
  regressor after controls, times the residual): the variance of the
  coefficient depends on correlation in that product, so it needs both the
  regressor and the error to be correlated over space. Spatially correlated
  errors alone do not do it. Report Moran's *I*, with its permutation *p*, of
  x̃ and of the score, over distance bands out to the long range. The gate
  then has three tiers. (1) Where the regressor was assigned independently
  across units (a randomization or lottery documented in the design, not
  inferred from a low Moran's *I*, which has little power), say so, give the
  evidence, and mark the spatial record `NOT_APPLICABLE`: unit-level robust
  errors are then valid however smooth the outcome's errors are. (2)
  Otherwise the SE-side record is Conley **and** Müller–Watson SCPC. A
  regressor that merely looks rough is not exempt, since weak correlation
  at long range still matters. (3) When the regressor is *smooth or
  interpolated* over space, add the coefficient-side and noise rows: a
  spatial-lag/SLX refit, the Kelly matched-noise placebo, **and**
  Conley–Kelly–Kozbur pre-whitening — the "full spatial record" is all five
  rows (`../../references/designs/spatial.md`). Conley only repairs the standard errors; SLX/SAR
  split the association between a unit's own regressor and its neighbours'.
  Report the own-unit and spillover coefficients with their intervals, their
  sum, and the correlation of $X$ with $WX$. A smaller own-unit coefficient
  bears on a claim about a unit's own exposure; it does not show the published
  coefficient overstates a total effect, and where the regressor is spatially
  smooth the two terms are near-collinear, so the split is poorly determined.
  For CKK pre-whitening, select the basis
  on the estimated model's full design with fixed effects included
  (`../../assets/prewhiten.R`, argument `fe`) in projected planar
  coordinates, compute focal Conley SEs with the Bartlett kernel and no
  eigen-repair (`../../assets/conley_bartlett.R` — never report
  `fixest::vcov_conley` as the result, enforced by `check_inference.py` F14),
  and report estimates over several `n_splines` plus a fixed-$k$ path
  whenever `at_boundary` fires rather than treating a basis-bound $k$ as
  data-selected. In Stata, `scpc` aborts with
  `e(V_modelbased) missing` whenever the preceding regression omitted `robust`
  or `cluster()` (`e(V_modelbased)` is only stored under a sandwich VCE): never
  log `e(V_modelbased) missing` as "package failed / unavailable" — refit the
  levels regression with `robust`/`cluster()` and run `scpc`, and alongside it
  (or if levels SCPC fails on high-dimensional controls) run contrast-space SCPC
  (C-SCPC, the $h \to \infty$ benchmark) by applying `scpc` to the LBM-GLS
  transformed model from `spurtransform` (or in R via `spuR::spur` /
  `scpcR::scpc`). The audited space–time
  protocol behind the spatial record is
  `../../references/methods/spurious_space_time_unified_guide.md`.
- **Collapse test on the point estimate.** A cross-country or cross-region
  regressor is often one coarse value spread across many finer rows (a
  regional figure assigned to each country, a donor-substituted or
  interpolated value). Clustering the standard error does not touch the
  coefficient; name the collapse mode and report the coefficient before and
  after. For genuine rows carrying a coarse value, the collapse that keeps the
  original weights should reproduce the coefficient, and an equal-weight
  collapse gives one vote per unit, a different estimand, so its movement is a
  sensitivity and not a correction. For donor-substituted or imputed copies,
  drop-to-source is the correction. See `../../references/designs/few-clusters.md`, "Collapse-test record".
- **Transparent covariate sensitivity.** Report how the estimate moves
  across the defensible control sets — not the paper's preferred ladder
  only, and with shrinkage distinguished from standard-error inflation when
  a control "kills" the result (see `controls-samples-diagnostics` when
  horse races or mediators are in play).
- **Negative controls** where substantively justified: an outcome or
  exposure the mechanism cannot touch, run in the same design.

## Conditional checks

- **Omitted-variable-bias robustness value** — when the causal claim rests
  on the control set. Compute the robustness value and the treatment's
  partial R², and benchmark against named observed covariates: the multiple
  of a named covariate's strength an unobserved confounder would need to
  overturn the claim (`sensemakr` implements this; `../../references/designs/ovb-controls.md`
  lists the OVB-sensitivity fields and tested code).
  A robustness value near what a single named covariate already explains is
  a different finding from one no plausible confounder could reach — report
  which. The robustness value is NOT a verdict; it quantifies what the
  claim can absorb, not whether confounding exists. When
  `controls-samples-diagnostics` has also fired, it owns this record: name it
  as the owner and read its rows; do not compute a second set.

## Report back

Lead with what each check found and what it costs the claim, not a row for
every check. Still account for coverage: say what you ran, what was
`NOT_APPLICABLE` and why, and what was blocked (exact file, command, error). State the selection-on-observables result (for a causal claim) and any geography-carries-it result as findings under the module report's `## Findings`, the section the challenge packet is built from — a cross-sectional contrast that is really a
between-continent contrast is a story finding as much as a statistical one. List under `## Leads for later stages` only the checks a later stage must still run.
