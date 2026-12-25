---
name: rdd-diagnostics
description: >-
  Diagnostics for regression-discontinuity and regression-kink designs —
  sharp, fuzzy, discrete-score, multi-cutoff and geographic: which output row
  carries the verdict, bandwidth sensitivity, density and manipulation tests
  with manipulation-robust bounds, covariate continuity and covariate
  adjustment, placebo cutoffs, donut checks, RD plots, local-randomization
  inference, boundary-discontinuity estimation, extrapolation claims,
  heterogeneity and power. Invoke from `code-and-data` whenever a target
  result uses a cutoff, a kink in a policy schedule, or a boundary.
---

# RDD diagnostics

Re-run the design as its method's authors prescribe, then test whether units could
sort across the cutoff. Hold the published fit to robust bias-corrected (RBC)
inference at data-driven bandwidths and the falsification battery to decide whether
the design identifies at all.

Trigger: any target result identified off a cutoff, kink, or boundary (sharp, fuzzy,
discrete-score, multi-cutoff, or geographic). `NOT_APPLICABLE` when no meaningful
cutoff exists (never run placebo cutoffs without one).

Method cribs (source-audited; index in `../../references/methods/rdd_methods_guide.md`
§0): cite the underlying methods work (author, year, page/section) behind every
verdict-bearing rule, never crib filenames or section numbers. Full reporting records
and tested package recipes: `../../references/designs/rdd.md`.

## Software versions

Record the installed version of every RD package run (`packageVersion()` in R, `which`
in Stata; verify after installing because binaries lag source) beside the version the
deposit used. Never allege an author error before matching the version or showing the
gap survives it; run the current release for the review's own estimates and say so:

- **`rdrobust` 3.0.0:** HC2/HC3 bias residuals use *q*-order leverage.
- **`rdrobust` 4.0.0:** with `cluster`, `"nn"`/`"hc0"`/`"hc1"` remap silently to CR1 and `"hc2"`/`"hc3"` to CR2/CR3 (moving clustered bandwidths, SEs, and *p*); `all`/`detail` moved to `summary()`; `rdbwselect_2014` removed.
- **`rdrobust` 4.1.1 (Python 2.1.x, Stata 11.1.x):** bandwidth standardisation on by default; padded `bwcheck`; `ginv.tol = 1e-15`; fixed halved sharp estimate for covariates + `deriv >= 2`; stops on low score variability; warns at < 10 clusters/side in window.
- **`rdlocrand` 3.0:** fixes 1.1/2.0 window/mass-point bugs; `p > 0` uses HC-robust large-sample inference (HC3 default, no permutation *p*); unsupported polynomials fall back to `p = 0`.
- **`rddensity` 2.5/3.0:** identical numbers; mass-point adjustment and binomial table on by default.
- **`rdpower` / `rdhte`:** require `rdrobust` ≥ 4.0.0 (keep legacy `rdrobust` in a separate library when reproducing old deposits).

## Core checks

- **Headline row and RBC traps (`calonico_cattaneo_farrell_rbc_bandwidth.md`).**
  Replace high-order global polynomials with local linear fits (triangular kernel) at
  data-driven bandwidths. Headline = conventional point estimate at $h_{\text{MSE}}$
  with RBC CI/*p*, plus RBC CI at $h_{\text{CER}}$. Quote the RBC CI as printed
  (centred on the bias-corrected point; never re-centre on conventional). In
  `rdrobust` ≥ 4.0.0 default `summary()` prints conventional point + robust z/p/CI
  (`summary(f, all = TRUE)` prints all three rows; `f$coef`/`se`/`pv`/`ci` keep the
  same order across versions; `vcov()` is diagonal placeholder zeros — never use for
  cross-row tests). Conventional SEs at the MSE bandwidth are invalid, because the
  smoothing bias does not vanish there (diagnostic only). At a CER bandwidth, which
  shrinks faster, they are asymptotically valid but cover less accurately than RBC:
  report RBC, and do not call a paper's interval invalid on this ground alone. Watch
  four traps: (1) conventional coef / robust SE mixes rows (check
  printed *z*/*p* against midpoint and half-width/1.96 of printed RBC CI); (2) point
  estimates from `cerrd`/`certwo` are undersmoothed, not MSE-optimal; (3) local
  quadratic at local-linear $h_{\text{MSE}}$ is just RBC with $\rho = 1$, not an
  independent check; (4) bootstrapping conventional fits or ad hoc smaller bandwidths
  with conventional SEs does not remove bias.
- **Bandwidth and order sensitivity (`rd_practice_guide.md` §6.5).** Report $\hat{\tau}$
  and RBC CI at $h_{\text{CER}}$, $h_{\text{MSE}}$, $2\cdot h_{\text{CER}}$,
  $2\cdot h_{\text{MSE}}$, and $p = 1, 2$, passing `b` or `rho` explicitly whenever
  `h` is set manually. Judge the movement between bandwidths on the paired difference
  (Rule 8), never on whether the intervals overlap: wider CIs at
  $h_{\text{CER}}$ are not fragility, drift far above $h_{\text{MSE}}$ is smoothing
  bias, and significance confined to a hand-picked bandwidth far from $h_{\text{MSE}}$
  is fragile (kernel choice carries little weight).
- **Density test (`cattaneo_jansson_ma_2020_density_test.md`).** Run `rddensity`
  (not McCrary binned tests) and quote the **Robust** row only, reporting bandwidths,
  effective $N$, both side densities, and $\hat{\tau} = 1 - \hat{f}(c^-)/\hat{f}(c^+)$.
  Flag rejections appearing only under `fitselect = "restricted"`; rule out mechanical
  calendar/rounding heaps before alleging manipulation. Non-rejection is never
  clearance: report the review's detectable jump ($\approx 2.80 \times \text{sd\_jk\$diff}$
  at 80% power, two-sided 5%) against side densities. Mass points decide routing: with
  few distinct values near cutoff, continuity density is not verdict-bearing (binomial
  test in smallest and chosen windows + in-window covariate balance decide); with many,
  run `rddensity` with mass-point adjustment and state the count.
- **Manipulation-robust bounds (`rdd_methods_guide.md` §2).** Whenever one-sided
  manipulation is institutionally possible, run Gerard–Rokkanen–Rothe bounds
  (`rdbounds`) regardless of the density test, reporting $\hat{\tau}$, CI, breakdown
  $\tau^*$ (if upper CI for $\tau$ exceeds $\tau^*$, result is not robust to
  unruled-out manipulation), and institutional justification of manipulation direction.
- **Predetermined covariates and placebo outcomes (`rd_practice_guide.md` §6.1,
  `calonico_etal_2019_rd_covariates.md` §6).** Run `rdrobust` with RBC inference on
  every covariate expected to move under manipulation at its **own** bandwidth
  (CER preferred, MSE acceptable), plus at the **headline bandwidth** as a labelled
  supplement (which determines the exact covariate-adjustment shift). Grade rejections
  by magnitude and outcome relevance, and count the covariates tested: one rejection
  among many is expected by chance. A joint test that rejects, or a jump that survives
  adjustment for the number of covariates, is evidence of sorting or of a second
  discontinuity at the cutoff (another policy that changes there), and it counts even
  where the density is continuous; say which the setting makes likelier. In `rd2d`,
  test covariates point by point along the border.
- **Placebo cutoffs.** Estimate at artificial cutoffs on each side using **only that
  side's observations** (re-do any paper placebo pooling across the true cutoff),
  reselecting bandwidths and reporting effective $N$. Scan IMSE-binned means for jumps
  away from the cutoff and test any found.
- **Donut.** Drop $|X - c| < r$ across small radii, reselecting bandwidths and
  reporting $h$, estimate, RBC CI, effective $N$, and dropped counts per side. Flips
  after dropping a handful of nearest units signal fragility; note that donuts change
  the estimand.
- **RD plot (`calonico_cattaneo_titiunik_2015_rd_plots.md`).** Log the paper's bin
  type/count, order, and window; re-plot with data-driven bins (ES-MV, IMSE `es`,
  `qsmv`) and the local linear fit inside the `rdrobust` window (default `rdplot`
  draws a global quartic over full support). Jumps visible only in the paper's bins
  or global polynomial are presentation findings; RBC settles the jump.

## Conditional checks

Full required record fields for local randomization, boundary discontinuity, RKD, and
extrapolation live in `../../references/designs/rdd.md`.

- **Covariate-adjusted headline (`calonico_etal_2019_rd_covariates.md`).** Benchmark
  against unadjusted RBC at its own $h_{\text{MSE}}$. Adjusted fits target the same
  estimand only if covariates are predetermined, balanced, entered additively without
  side interaction/demeaning, and included in bandwidth/RBC selection (`covs` in both
  `rdbwselect` and `rdrobust`). Decompose adjusted–unadjusted shifts by refitting the
  adjusted model at the unadjusted bandwidth (adjustment part $= -\hat{\tau}_Z(h)'\tilde{\gamma}_Y(h)$);
  shifts driven by unbalanced covariates are design-validity findings, not better
  controls. Check sample shrinkage from missing covariates.
- **Fuzzy RD (`rd_practice_guide.md` §7).** Report first stage first with RBC CI and
  stated $F$ definition. At any $F$, report the weak-identification-robust set for the
  ratio (`iv-diagnostics`, which asks for it whatever $F$ says) beside the RBC ratio
  and the ITT, since the ratio's magnitude is established only as far as that set is
  bounded. An $F$ below about 20 is the source's rule of thumb for RD, given without
  saying which $F$ it means, for when the ratio should not be the headline at all and
  the ITT leads. Estimate the ratio at one bandwidth with RBC (`rdrobust(..., fuzzy = d)`), run
  falsification on assignment, plot first stage beside reduced form, and keep the
  complier-at-cutoff estimand explicit. Where the bandwidth sample spans natural
  groups (cutoffs, regions, cohorts, sites), run kernel-weighted source accounting on
  first-stage and reduced-form numerators (`../../scripts/source_accounting.py --mode iv
  --weights ...`, separating within- vs between-group when group FEs are absent and
  flagging opposite-sign cancellation), test composition sensitivity for composite or
  unevenly covered take-up/outcomes, and log runs in `battery-manifest.csv` and
  `results.csv`.
- **Regression kink design (`regression_kink_guide.md`).** Reconstruct the statutory
  policy rule and denominator slope change (flag level jumps at the kink). Test
  covariates for both level (`deriv = 0`) and slope (`deriv = 1`) changes; test density
  level via `rddensity(..., fitselect = "unrestricted")` (never restricted) plus binned
  density slope; visible bunching fails the design. Run $p = 1, 2$ across default,
  `scaleregul = 0`, and (fuzzy) ratio-targeted selectors with RBC CIs, scaling
  `deriv = 1` output by the policy slope change and setting `p` explicitly. Run ≥ 100
  placebo kinks using the paper's estimator and report rejection share plus the
  Ganong–Jäger permutation *p*-value (RBC alone fails size under curvature; fuzzy kinks
  require heavy concentration on the statutory schedule, single-sign kinks, and a
  bias-corrected first stage). Null kinks need power from the placebo distribution.
- **Discrete score and local randomization (`rd_local_randomization_guide.md` §7,
  `kolesar_rothe_2018_discrete_rdd.md`).** Count mass points per side inside the window
  to route: with few mass points, binomial test + in-window balance replace continuity
  density, local randomization is verdict-bearing, and continuity estimates are
  parametric extrapolations (record both in the estimand record). Select windows by
  predetermined-covariate balance (`rdwinselect`, $\alpha^* = 0.15$, never $< 0.10$,
  small step; or adjacent mass points enlarged one step at a time) — never MSE/CER
  bandwidths. Re-test windows *inside* the chosen window; report labelled Fisherian
  (sharp null) and large-sample (average effect) *p*-values plus effect model.
  **Assert no silent CI grid clamping:** verify neither bound of `rdrandinf` `ci()` /
  `rdsensitivity` `tlist()` equals `min(grid)` or `max(grid)` (widen grid or report
  unbounded if hit). Label window average $\theta$ vs cutoff $\tau$; note $p = 1$
  local randomization equals uniform-kernel local linear at $h = w$ (not independent).
  If the paper clusters SEs by the running variable, recompute unclustered EHW SEs
  (significance surviving only under running-variable clustering fails) and apply
  narrower-window EHW or Kolesár–Rothe BSD intervals over a justified curvature bound
  $K$. Continuous-score heaping goes to the donut check.
- **Boundary-discontinuity designs (`rd_boundary_designs_guide.md`,
  `../../references/designs/rdd.md`).** **GATE: incomplete until WBATE is on disk
  (one `results.csv` row per estimator/weighting, each under its own `estimand_id`:
  `rd2d_WBATE_density_location`, `rd2d_WBATE_equal_location`,
  `rd2d_WBATE_density_distance`, `rd2d_BATEC_point`; `rd2d_LBATE` is optional and
  owed only where the paper makes a largest-effect claim).** No script
  checks for these rows, so confirm them by reading `results.csv`; the IDs stay
  distinct because `check_manifest.py` compares rows that share an `estimand_id`.
  1. Classify pooled border specs under Cattaneo–Titiunik–Yu (segment FEs alone ≠ RD;
     missing treatment × polynomial, ad hoc bandwidth, or conventional inference at
     MSE+ bandwidth are findings; contiguous pairs still owe compound-treatment,
     sorting, and balance checks).
  2. Fit location-based `rd2d` in projected coordinates (`params.cov = "main"`, paper
     clustering with `hc0`/`hc1`, joint fit, arc-length grid with kinks/corners where
     both sides have data).
  3. Report **WBATE** (density-type weights for like-for-like comparison to pooled
     local difference-in-means / interacted specs; note common-coefficient segment-FE
     weights differ; equal-weight WBATE as second average) with RBC CI as printed
     (never hand-average points for SEs).
  4. Report **BATEC** with uniform band (`cbands`; missing band or `params.cov` =
     incomplete — repair or `BLOCKED` with proof); judge segment claims on the uniform
     band, never pointwise counts. Run **LBATE** only for largest-effect claims.
  5. Refit distance-based points (`rd2d.distance`) near border kinks/corners
     location-based and with kink options (first-order bias survives RBC).
  6. Overlay administrative borders segment by segment (coinciding borders require
     restriction, pre-period placebos, or compound-treatment relabelling).
  7. Run covariate BATEC (uniform band) + covariate WBATE; route shared-centroid mass
     points to discrete check. Mark genuinely 1D designs `NOT_APPLICABLE`.
- **Multiple cutoffs or scores (`rd_multiple_cutoffs_guide.md`).** Classify
  cumulative vs non-cumulative. Normalised pooled fits weight cutoffs by frequency ×
  cutoff density (× complier share if fuzzy): report `rdmc` per-cutoff estimates and
  weights beside the headline, test cross-cutoff differences on RBC objects (`out$B`,
  `out$V`), and run density/covariate checks within each cutoff. Restrict cumulative
  doses to neighbouring intervals (cutoff ignorability fails under cumulative doses).
  Two non-geographic scores use `rdms` (boundary points + pooled distance); geographic
  coordinates go to `rd2d`.
- **Extrapolation away from the cutoff (`rd_multiple_cutoffs_guide.md` §6).** External
  validity claim — unsupported unless an extrapolation assumption is named and
  defended. For multi-cutoff constant-bias extrapolation, check target range,
  direction, both falsification tests with power, cross-period/place differences, and
  cross-fit covariance; populations beyond extreme cutoffs or unexposed to cutoffs are
  unidentified (failure makes the claim assumed/unsupported, not refuted). Hand to
  `claims`.
- **Heterogeneous RD effects (`calonico_etal_2025_rd_hte.md`).** Require RBC CIs per
  subgroup AND an RBC test of the difference (`rdhte_contrast` vs `rdhte_lincom` —
  name which; sharp only; defaults to `vce = "hc3"`, match paper's VCE/clustering).
  Test the heterogeneity variable for a cutoff jump, toggle common vs group-specific
  bandwidths, re-run at the smallest bandwidth, compare continuous modifiers with
  binned fits, and never average subgroup effects into an overall effect.
- **Minimum detectable effect (`cattaneo_titiunik_vazquezbare_2019_rd_power.md`,
  `fitzgerald_2026_equivalence_testing.md`).** Run RBC power (`rdpower`/`rdmde`) at
  the paper's exact bandwidth/order/kernel/covariates/clustering against an external
  effect (never the paper's estimate; without data, MDE ≈ 0.71 × printed RBC CI width;
  randomization power for local-randomization headlines). MDE is a diagnostic only;
  what a null rules out is its 90 per cent RBC equivalence interval (`rdrobust …,
  level(90)`) against a sourced threshold.
- **Spatial dependence.** Apply `../../references/designs/spatial.md` to pooled border
  regressions; for `rd2d`, report clustered (joint) results and note no source-backed
  spatially robust uniform band exists; count area-level assignment units.
- **Clustering.** `rdbwselect` re-selects $h$ and $b$ under cluster VCE (CER rescales
  by cluster count), so clustered SEs can shrink or grow: name the `vce` (`cr1`/`cr2`/
  `cr3`), compare SEs at fixed $h$ and $b$ before attributing moves to clustering,
  never claim "clustering enlarges every SE" without sweeping the full grid, and route
  < 10 clusters per side inside the window to `small-n-diagnostics`.
- **Unstated bandwidth: back out from printed $N$.** Identify which $N$ is printed,
  sort $|X - c|$ per side in the estimation sample (post-donut) to find the implied
  window edge (interval if tied), validate on stated-bandwidth columns, and sweep
  selectors (`rdbwselect`, legacy `rdbwselect_2014` in `rdrobust` ≤ 3.0.0, Fan–Gijbels
  for kinks × kernel × order × covariates × VCE/cluster × `scaleregul` × fuzzy × donut
  × package version) on both published and rebuilt data, demanding a joint hit across
  all columns (no joint hit → "optimal" label is unrationalizable).

## Report back

Lead with findings and what each costs the claim; still account for coverage (ran,
`NOT_APPLICABLE` with reason, `BLOCKED` with exact command/error). State sorting,
confounded boundaries, estimand shifts (complier, window, density-weighted,
non-manipulator), and extrapolation claims as findings under `## Findings`, the section
the challenge packet is built from; list under `## Leads for later stages` only the
checks a later stage must still run.
