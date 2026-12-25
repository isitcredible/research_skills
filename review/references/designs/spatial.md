# Cross-sectional observational studies and spatial dependence

Design-specific checklist, spatial implementation record, field lessons, and tested code for cross-sectional observational studies and spatially exposed regressions (Conley/HAC, Müller–Watson SCPC/SPUR, SLX/SAR, Kelly matched-noise placebos, and Conley–Kelly–Kozbur pre-whitening). Cross-design core: `../design-matrix.md`.

## Cross-sectional observational studies — checklist

Core:
- Functional form and common support (trim/re-weight on common support when support fails; label extrapolation descriptive).
- Influence and leave-region/group-out (check sign of $b_{\text{full}} - b_{\text{drop}}$).
- Dependence structure, including geography (five-row spatial record below; `NOT_APPLICABLE` where the regressor was assigned independently across units).
- Collapse test on the point estimate when a load-bearing regressor is constant within coarser units (`few-clusters.md`).
- Transparent covariate sensitivity (and OVB sensitivity via `ovb-controls.md`).
- Negative controls where substantively justified.

## Spatial implementation record

For every spatially exposed result, keep five manifest rows. What fakes precision is spatial correlation in the score, $\tilde{x}_i \hat{\varepsilon}_i$: it needs both the regressor (after controls) and the error to be correlated over space, so spatially correlated errors alone do not make unit-level robust standard errors wrong. Report Moran's *I* of $\tilde{x}$ and of the score, with permutation *p*, over distance bands out to the long range. Where the regressor or instrument was assigned independently across units (a documented randomization or lottery, not a low Moran's *I*, which has little power), say so and mark all five rows `NOT_APPLICABLE` with that rationale. Otherwise Conley/HAC and SCPC are required; a regressor that merely looks rough is not exempt, since weak correlation at long range still matters. The spatial-lag/SLX refit, Kelly matched-noise placebo, and CKK pre-whitening are additionally required for smooth or interpolated regressors or instruments. Other rows need an explicit `NOT_APPLICABLE` rationale. Required work the review can still do makes the family `INTERIM`; a row blocked because the authors never deposited coordinates is `BLOCKED` (*unverifiable as published*, Rule 7), not `INTERIM`. Neither is scientific falsification.

Record the sample, coordinate source, projection and units, distance metric, original coefficient and interval, residual diagnostics and reference procedure, region leave-outs, and a substantively justified spatial scale grid (a token short cutoff does not address longer-range dependence).

| Procedure | Required record | Interpretation |
|---|---|---|
| Conley/HAC | Kernel, cutoff grid and units, finite-sample convention, estimate and interval at each cutoff | Baseline dependence-robust inference under its assumptions; strong dependence can cause undercoverage. A Conley-only run does not complete this battery. |
| Müller–Watson SCPC | Model/transform, correlation model and `avc` grid (e.g. 0.03/0.10/0.25, with rationale), coordinate metric, interval, and implementation | Assumption-indexed inference. Assess validity and plausible bounds; losing significance at one bound does not prove no effect, spuriousness, or identification failure. Do not automatically privilege an unsupported bound. |
| Spatial-lag/SLX refit | Spatial weights (contiguity or distance band, cutoff and units, row standardization), lagged terms added ($WX$ of focal regressor; $WY$ if SAR), own-unit and spillover coefficients beside the published one, each with its interval under the same HAC record, their sum, and corr($X$, $WX$) | Splits the association between a unit's own regressor and its neighbours' — the coefficient side Conley and SCPC leave untouched. A smaller own-unit coefficient bears on a claim about a unit's own exposure; it does not show that the published coefficient overstates a total effect, and where the regressor is spatially smooth the two terms are near-collinear, so the split is poorly determined. Stability does not rule out spillovers outside the chosen weights. |
| Kelly matched-noise placebo | Estimated noise structure, basis choice, simulation count/seed, actual statistic and placebo distribution, clustering and numerical options, Monte Carlo uncertainty | Tests whether the specified matched-noise process mimics the association; validity depends on that process and implementation, not a universal causal test. |
| Conley–Kelly–Kozbur pre-whitening | Basis/knots, actual rank, selected PCs and selection curve, residual df, identifying variation before/after, coefficient/SE/interval, HAC support and bandwidth record; selection on full estimated design with FEs in projected coordinates; Bartlett-kernel HAC with no eigen-repair; boundary flag, and whenever `at_boundary` fires, estimates over several basis sizes and a fixed-*k* path | WP26/11 targets inference with spatial basis functions whose population coefficients are zero. Finite-sample chance correlation can remove identifying variation. Coefficient movement is sensitivity evidence, not proof of confounding; stability is not proof confounding is absent. A boundary *k* is set by basis size, not chosen by the data: read from the path across *k* and basis sizes. |

Read disagreements against the paper's claim. Separate coefficient movement from SE inflation, inspect retained identifying variation, and compare intervals to substantively meaningful effects. All applicable checks must run; their significance indicators are not a conjunction of necessary causal conditions. For ledger grading (`../../claims/SKILL.md`), Conley out to the residual correlation range (or county/region clustering) is the deciding level when spatial-persistence diagnostics support stationary residuals; SCPC at a stated, data-justified `avc` bound becomes deciding only when spatial-persistence diagnostics establish non-stationary or spatially persistent residuals (when persistence diagnostics are underpowered or ambiguous, grade on the corroborated level and report sensitivity at the stricter one). For interpolated surfaces also assess residual variogram range, a justified GLS/SEM refit, regional influence, and projection sensitivity. CKK Condition 6 concerns the support of the actual basis (quantile knots are non-uniform; PC mixtures can span the domain); use the same geometry and units as HAC and document whether the theoretical condition holds or the run is empirical sensitivity. Source-audited space–time protocol: `../methods/spurious_space_time_unified_guide.md`.

### Spatial field lessons

- **Three distinct test families — never net into one verdict:** Conley/HAC adjusts SEs only; Kelly placebos test distinguishability from spatially matched noise (ill-posed when treatment *is* geography: record the placebo `NOT_APPLICABLE` there and draw no finding from it; that an instrument and its confounders share a geography is a separate point that needs its own evidence, such as a balance or negative-control test on the instrument); Müller–Watson/SPUR tests spatial unit roots and spurious regression. "Survives Conley, fails SPUR" is coherent, not a conflict; report each verdict on its own question.
- **Never predict Conley direction:** negatively correlated scores ($\tilde{x}_i \hat{\varepsilon}_i$) at the cutoff scale *tighten* SEs, and signs can flip across cutoffs. Report the full cutoff profile. Because the OLS FOC ($\sum g_i = 0$) drives the quadratic form toward zero near the domain scale, large-cutoff variances go non-PSD (`acreg` returns nothing) and SEs below White near the domain scale are FOC artefacts, not passed corrections; consistency also requires $\text{cutoff}/\text{domain} \to 0$. At short cutoffs, show score-correlation sign ($\tilde{x}\hat{\varepsilon}$, not $\hat{\varepsilon}$ alone).
- **Cluster demeaning is itself a transform:** finding residuals stationary after group FEs is what MW spatial transforms produce, not proof of non-spuriousness. Run SPUR on raw within-group data, check sign stability across groups, treat LBM-GLS collapse as persistence sensitivity (not proof of zero effect), and route per the unified guide on both outcome I(0)/I(1) and focal regressor I(1). One SPUR verdict is low-power corroboration; a calibrated independent-fields Monte Carlo is the decisive standard.
- **Attribution:** spatial I(0)/I(1) tests are Müller–Watson (2024, *Econometrica*); Becker–Boll–Voth (2026, *Stata Journal*) ported them as SPUR and added the router. Credit the port as a port.
- **Interpolated/constructed regressors (acute Kelly case):** run residual Moran's *I* with permutation *p*, empirical variogram practical range vs domain (no in-domain sill → non-stationary; distrust Cressie auto-fitted ranges, trust empirical points), constructive spatial-error/GLS refit (coefficient vs star survival separately), smoothness-matched noise placebo at the same source points and power, region-dummy + leave-one-REGION-out, and equidistant/equal-area re-projection if the grid used Mercator.
- **Smooth/continental panel fields:** missed dependence is usually cross-sectional *within* a period (continental shock), not within-unit serial correlation. Cluster two-way (spatial unit and time), sweep Conley out to the field's true correlation range, and leave-one-REGION/country-out.
- **Binary treatments need Moran-matched placebos:** draw Gaussian random fields at unit locations, threshold top-*k* to treated count, run through the outcome's original estimator (Poisson as Poisson), and bisect the nugget until draws' mean Moran's *I* (same $W$) matches the real treatment's in every sample (mandatory acceptance test; binary total sill $\le p(1-p)$).
- **"Conley–Kelly inference" names two different statistics:** BCH-with-basis fails size on smooth treatments (0.15–0.27 at nominal 5%); Ibragimov–Müller per-cluster *t* is honest (0.03–0.07) and well powered. Always verify which statistic was run.

## Software recipes: spatial dependence

### Müller–Watson SCPC and spatial unit roots (SPUR)

**Stata** (`spur`, `scpc`):

```stata
* SPUR expects coordinate variables named s_1 (lat) and s_2 (lon); latlong = spherical distances
rename lat s_1
rename lon s_2
spur y x controls, latlong
```

`scpc` requires the preceding regression to run with `robust` or `cluster()` (otherwise Stata omits `e(V_modelbased)` and `scpc` aborts). Running `scpc` on the LBM-GLS transformed model from `spurtransform` yields contrast-space SCPC (C-SCPC, the $h \to \infty$ benchmark).

**R** (checked with `spuR` 0.1.2, `scpcR` 0.1.3; use complete-case sample; pass column names, not an unnamed matrix; use `coords_euclidean = c("X", "Y")` for projected coordinates):

```r
fmla <- y ~ x + z
fit <- lm(fmla, data = d)
scpc_res <- scpcR::scpc(fit, data = d, lon = "lon", lat = "lat", avc = 0.03)
# Repeat over the justified avc grid and save each result.
res <- spuR::spur(fmla, data = d, lon = "lon", lat = "lat",
                  q = 15L, nrep = 100000L, seed = 42L, avc = 0.03)
# res$tests = SPUR integration tests; res$fits = levels + transformed fits (label separately)
```

SPUR integration diagnostics and SCPC coefficient inference are separate procedures; failure of one never justifies silently substituting the other.

### Kelly (2019) Spatial Noise Placebo (`spatInfer`)

Checked with `spatInfer` 0.1.0 (GitHub-only: `morganwkelly/spatInfer`). Coordinates must be named `X` and `Y` in a recorded spatial system; focal regressor comes first in the formula. `optimal_basis` returns a plot — read its BIC subtitle for spline/PC counts rather than passing the plot to `placebo`:

```r
fmla <- y ~ x + z
basis_plot <- spatInfer::optimal_basis(fmla, d, max_splines = 5)
print(basis_plot)   # save plot; read selected spline/PC counts
run_kelly <- function(d, selected_splines, selected_pcs, n_sim = 1000L) {
  fmla <- y ~ x + z
  set.seed(20260723)
  bch <- spatInfer::placebo(fmla, d, splines = selected_splines, pc_num = selected_pcs,
                            nSim = n_sim, exact_cholesky = FALSE, Parallel = FALSE)
  set.seed(20260723)
  im <- spatInfer::placebo_im(fmla, d, splines = selected_splines, pc_num = selected_pcs,
                              nSim = n_sim, exact_cholesky = FALSE, Parallel = FALSE)
  list(bch = bch, im = im)
}
```

Use production simulation counts for conclusions; report cluster counts, noise calibration, simulation uncertainty, and the exact method/returned fields (BCH vs Ibragimov–Müller). If `spatInfer` cannot be installed in the environment, run a matched-noise spatial placebo (fit a spatial correlation kernel to the regressor, draw ≥ 1,000 Cholesky-correlated noise series, and report the share with $|t_{\text{noise}}| \ge |t_{\text{actual}}|$) and record it as `PROXY`.

### Conley–Kelly–Kozbur (2026) Spatial Pre-Whitening

Citation: Conley, Timothy G., Morgan Kelly, and Damian Kozbur (2026), *"Improved Spatial Dependence-Robust Inference via Pre-whitening"*, UCD Centre for Economic Research Working Paper WP26/11 (May 2026).

Helpers: `../../assets/prewhiten.R` (selects linear tensor-spline PCs by nearest-neighbour residual correlation, WP26/11 §5) and `../../assets/conley_bartlett.R` (computes exact FWL Bartlett-kernel Conley variance with no eigen-repair). Supply projected planar `X`/`Y` in km, `lon`/`lat` in degrees, `z_vars`, `fe_vars`, and a justified `cutoffs_km` grid (`assets_dir` = review skill's `assets/`):

```r
run_ckk <- function(d, assets_dir, z_vars, fe_vars = character(), cutoffs_km,
                    n_splines_grid = c(4, 6, 8, 10, 12), path_splines = 10,
                    path_k = c(3, 5, 10, 20, 40, 60, 80)) {
  stopifnot(length(cutoffs_km) > 0, all(is.finite(cutoffs_km)), all(cutoffs_km > 0))
  source(file.path(assets_dir, "prewhiten.R"), local = TRUE)
  source(file.path(assets_dir, "conley_bartlett.R"), local = TRUE)
  fe_part <- if (length(fe_vars)) paste("|", paste(fe_vars, collapse = " + ")) else ""
  fe_data <- if (length(fe_vars)) d[fe_vars] else NULL
  estimate <- function(pcs) {
    dd <- if (is.null(pcs)) d else cbind(d, pcs)
    pc <- if (is.null(pcs)) character() else colnames(pcs)
    rhs_x <- if (length(c(z_vars, pc))) c(z_vars, pc) else "1"
    fit <- fixest::feols(as.formula(paste("y ~", paste(c("x", z_vars, pc), collapse = " + "), fe_part)), dd)
    aux <- fixest::feols(as.formula(paste("x ~", paste(rhs_x, collapse = " + "), fe_part)), dd)
    stopifnot(nobs(fit) == nrow(d), nobs(aux) == nrow(d))
    xt <- resid(aux)
    x_tss <- sum((d$x - mean(d$x))^2)
    if (!("x" %in% names(coef(fit))) || is.na(coef(fit)["x"]) ||
        x_tss <= 0 || sum(xt^2) <= .Machine$double.eps * x_tss) {
      return(data.frame(k = length(pc), coef = NA_real_, x_resid_ss = 0,
                        cutoff_km = cutoffs_km, variance = NA_real_, se = NA_real_,
                        nonpositive = NA))
    }
    cbind(k = length(pc), coef = unname(coef(fit)["x"]), x_resid_ss = sum(xt^2),
          conley_bartlett_focal(xt, resid(fit), d$lon, d$lat, cutoffs_km))
  }
  select <- function(ns) spatial_prewhiten(d$y, as.matrix(d[c("x", z_vars)]), d[c("X", "Y")],
                                           n_splines = ns, fe = fe_data)
  baseline <- estimate(NULL)
  pws <- setNames(lapply(n_splines_grid, select), n_splines_grid)
  selected <- do.call(rbind, lapply(names(pws), function(ns) {
    pw <- pws[[ns]]
    cbind(n_splines = as.integer(ns), last_candidate = pw$last_candidate,
          at_boundary = pw$at_boundary, min_nn_corr = min(pw$nn_corrs, na.rm = TRUE),
          estimate(pw$PCs))
  }))
  pw_path <- if (as.character(path_splines) %in% names(pws)) pws[[as.character(path_splines)]] else select(path_splines)
  path <- do.call(rbind, lapply(path_k[path_k <= ncol(pw_path$candidates)], function(k)
    estimate(pw_path$candidates[, seq_len(k), drop = FALSE])))
  retained <- function(t) transform(t, x_variation_retained = x_resid_ss / baseline$x_resid_ss[1])
  list(baseline = baseline, selected = retained(selected), fixed_k_path = retained(path),
       selection = pws)
}
```

Three enforced rules (`../construction-validity.md`, `check_inference.py` F14): (1) pass all regressors and fixed effects (`fe`) into `spatial_prewhiten()` — partialling FEs out of `y`/`x` alone is not equivalent; (2) compute reported Conley SEs via `conley_bartlett.R` without eigen-repair (never `fixest::vcov_conley` as primary; any comparison call must carry `# conley-uniform-robustness` and pass `vcov_fix = FALSE` to `vcov()`/`summary()`/`se()`/`vcov_conley()`, never to `feols()` and kin); report non-positive Bartlett variances as `nonpositive`; (3) when `at_boundary` fires, report the grid across `n_splines` and the `fixed_k_path` with retained variation rather than reading the boundary *k* as data-selected. Save knot/support metadata, ranks, residual df, selection curves, and HAC intervals.

### Spatial implementation gotchas

- **`spatInfer`:** GitHub-only (pin commit); reset `set.seed` immediately before every `placebo()`/`placebo_im()` call; `Parallel = FALSE` headless (`detectCores()` returns `NA` under sandbox); `exact_cholesky = FALSE` beyond a few hundred obs (exact Cholesky can segfault R); `prin_comp`/`generate_clusters` are unexported (`spatInfer:::`); at small N (~44) BCH is noisy — report spread across settings, never cherry-pick.
- **`conleyreg` (R):** `ncores = 1` mandatory headless (`fixest` `nthreads=NA` crash); returns a `coeftest` matrix (index `r["x", "t value"]` directly); cross-checkable to 3dp against hand-rolled Bartlett HAC and Stata `acreg ..., latitude() longitude() dist(km) bartlett spatial`.
- **`acreg` distance convention:** with `latitude()`/`longitude()` uses local approximation $111\cdot\Delta\text{lat}$ and $111\cdot\cos(\text{origin lat})\cdot\Delta\text{lon}$, not haversine; mirror it in reconstructions.
- **Cutoff scale:** match treatment spatial scale (e.g. 500–1,000 km for ~200 km homelands; full correlation range for continental fields).
- **Centroids:** use real signed centroids (`rnaturalearth` + `sf::st_centroid` with `sf_use_s2(FALSE)`); watch for absolute latitudes (useless south of equator) and integer-rounded centroids.
- **`spuR` / `scpcR`:** verified against Stata `spur`; pin `set.seed` immediately before every stochastic arm; BLAS differences shift small-`nrep` MC *p* by ~0.01 (keep whole battery on one platform); great-circle "distance" is central angle $/(2\pi)$ ($\text{km} = d \cdot 2\pi \cdot 6371.000009$); run parsimonious specs at small N; if Stata's `scpc` aborts on raw OLS (`e(V_modelbased)` missing), re-run the regression with `robust` or `cluster()`; C-SCPC is a different procedure, never a fallback.
