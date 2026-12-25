# Regression discontinuity and regression kink designs

Design-specific checklist, reporting records (local randomization, boundary discontinuity, regression kink, extrapolation), tested code for the Cattaneo et al. package suite (`rdrobust`, `rdplot`, `rddensity`, `rdbounds`, `rdpower`, `rdmulti`, `rdhte`, `rdlocrand`, `rd2d`), and primary documentation. Cross-design core: `../design-matrix.md`; RD method-crib index: `../methods/rdd_methods_guide.md` §0.

## Regression discontinuity — checklist

Core:
- Local linear fit at a data-driven bandwidth (`rdrobust` / `rdbwselect`): conventional point estimate at $h_{\text{MSE}}$ with RBC interval at $h_{\text{MSE}}$ and $h_{\text{CER}}$. Conventional inference at $h_{\text{MSE}}$ is invalid, because the smoothing bias does not vanish there. At $h_{\text{CER}}$ it is asymptotically valid but covers less accurately than RBC: report RBC, and do not call a paper's interval invalid on that ground alone.
- Bandwidth and order sensitivity over $h_{\text{CER}}$, $h_{\text{MSE}}$, $2\cdot h_{\text{CER}}$, $2\cdot h_{\text{MSE}}$, and $p = 1, 2$ (passing `b` or `rho` explicitly whenever `h` is set by hand).
- Density test (`rddensity`, Robust row, effective N and density estimates per side; binomial test in smallest and chosen window when mass points are few).
- Manipulation-robust bounds (Gerard–Rokkanen–Rothe breakdown via `rdbounds`) for every load-bearing estimate where one-sided manipulation is possible.
- Predetermined covariates and placebo outcomes through the headline's procedure at each variable's own bandwidth (CER/MSE), plus at the headline bandwidth as a labelled supplement; rejections read jointly or with adjustment for the number of covariates tested, as evidence of sorting or of a second discontinuity at the cutoff.
- Placebo cutoffs on each side using one side's observations only, bandwidth reselected at each.
- Donut at several small radii with bandwidth reselected.
- RD plot with data-driven bins and the local fit inside the estimation window, not the default global quartic polynomial alone.
- Package versions recorded for every RD package run (`packageVersion()` in R, `which` in Stata).

Conditional:
- Covariate-adjusted headline: predetermined, balanced, additive covariates, bandwidth reselected with them, adjusted–unadjusted gap decomposed into bandwidth vs adjustment parts.
- Fuzzy RDD: first stage reported first with its $F$; at any $F$, the weak-identification-robust set for the ratio beside the RBC ratio and the ITT, since the magnitude is established only as far as that set is bounded (an $F$ below about 20 is the source's rule of thumb for when the ratio should not be the headline at all); single-bandwidth ratio with RBC (`rdrobust(..., fuzzy = d)`), falsification on assignment, complier estimand, kernel-weighted source accounting (`../../scripts/source_accounting.py --mode iv`).
- Regression kink design — see the regression-kink record below.
- Discrete running variable or local-experiment reading — mass-point count decides the route; see the local-randomization RD record below; EHW against running-variable-clustered SEs.
- Boundary-discontinuity designs (pooled distance-to-border and contiguous-pair regressions included) — see the boundary-discontinuity record below.
- Multiple cutoffs, cumulative cutoffs, multi-candidate elections, or non-geographic multiple scores — cutoff-specific estimates and pooling weights (`rdmc`); boundary-point plus pooled distance estimates for two scores (`rdms`).
- Extrapolation claims away from the cutoff — see the RD extrapolation record below.
- Heterogeneous RD effects: RBC intervals per subgroup and for the difference (`rdhte`), never two subgroup intervals compared by eye.
- RD-specific minimum detectable effect (`rdmde`, `rdpower`) at the paper's specification when a null or small RD result is load-bearing, alongside the 90 per cent RBC equivalence interval (`level(90)`).
- Geographic/spatial dependence for the paper's pooled border regression (`spatial.md`).

## Local-randomization RD record

Trigger: a running variable with few distinct mass points near the cutoff, or a paper that reads its design as a local experiment or reports randomization inference. Does NOT fire on a genuinely continuous, densely sampled score not read as a local experiment (`NOT_APPLICABLE`). Record:

- estimand of every number: $\theta$ (average effect in the window, naming the window) or $\tau$ (effect at the cutoff; with a discrete score, state that $\tau$ rests on extrapolation from adjacent mass points);
- distinct mass points inside the window on each side and observations per point;
- window-selection rule: balance statistic, predetermined covariates, $\alpha^*$ (default 0.15; below 0.10 unsupported), minimum observations per side, step size, Fisherian or approximate balance *p*-values, and selected window per side — or adjacent-mass-point start and enlargements for discrete scores (an MSE/CER bandwidth is not a local-randomization window);
- observations inside the window per side;
- manipulation test: binomial *p*-value in chosen and smallest windows, assignment probability $q$ (normally $1/2$), and tool (`rdwinselect` or `rddensity` binomial output);
- covariates and placebo outcomes tested in the window, including covariates not used to select it;
- test statistic, randomization mechanism (fixed margins, or Bernoulli with passed probabilities), repetitions or exact enumeration, seed, and outcome model ($p = 0$, or defended polynomial);
- Fisherian *p*-value (sharp null) and large-sample *p*-value (average effect), each labelled, plus any interval with its inverted effect model (asserting no grid clamping against `min(grid)`/`max(grid)`);
- sensitivity in windows *inside* the chosen one (wider windows only as stress tests) and, where unobserved confounding inside the window is a threat, `rdrbounds` ($\Gamma$ grid, window, statistic, and breakdown $\Gamma$ — bounds the sharp-null *p*-value, not the effect);
- where the paper clusters by the running variable: EHW SEs beside clustered ones, plus any Kolesár–Rothe BSD interval with its curvature bound $K$.

Report local-randomization and continuity estimates together, each with its estimand. Where they differ, first ask whether they differ by more than their sampling error, and recall that they estimate different quantities (the average effect in the window, and the effect at the cutoff) with very different precision, so that chance, heterogeneity of the effect within the window, or curvature can each separate them without either being wrong. With a dense continuous score, give the continuity estimate more weight, because the window assumption (no effect of the score on the outcome inside the window) is the stronger one. With few mass points, give more weight to local randomization, because the continuity estimate extrapolates from the adjacent mass points.

## Boundary-discontinuity record

Trigger: an RD whose score is a two-dimensional location or distance to a border, including pooled distance-to-border regressions and contiguous-pair comparisons. **Incomplete without a WBATE:** no script checks for it, so before marking the manifest row `done` confirm by reading `results.csv` that a WBATE row is there. Mark `NOT_APPLICABLE` for genuinely one-dimensional designs. Record (required unless marked optional):

- paper's pooled specification classified under Cattaneo–Titiunik–Yu taxonomy (treatment × polynomial interaction, segment FEs, bandwidth source, inference);
- **`estimand_id`** for every number named by estimator and weights — at least `rd2d_WBATE_density_location` and `rd2d_BATEC_point`, plus `rd2d_WBATE_equal_location`, `rd2d_WBATE_density_distance`, and `rd2d_LBATE` where run (never mix a pooled distance RD and a WBATE in one "survives" sentence);
- score: location-based bivariate `(x, y)` via `rd2d`, and/or distance-based via `rd2d.distance` ($N \times J$ signed distances to each evaluation point); coordinate projection and distance metric (chordal or geodetic, never Euclidean on raw lat/lon);
- evaluation points: arc-length spacing including border kinks and corners, restricted to where both sides have data, path to points file, and one grid refinement checking stability;
- bandwidths (pointwise `mserd` or integrated `imserd`), kernel, VCE/cluster level, `fitmethod` (joint default), and whether controls/FE enter (with fit without them beside it if so);
- **WBATE:** weights (density-type proportional to nearby observations — the pooled limit for local difference-in-means and treatment-interacted specs, though common-coefficient segment-FE specs have their own implicit weights; equal weights as a second average), conventional and RBC estimates, RBC SE/*p*/CI, and path to `summary()` artefact;
- **BATEC:** point estimate, SE, pointwise CI per point, **plus** uniform confidence band (`cbands`; empty bands leave the check `BLOCKED` with command proof, `INTERIM` while an untried repair remains);
- **LBATE** (optional unless a largest-effect claim is made): estimate and CI;
- treated/control effective $N$ and minimum distances per point (trim thin-support segments and relabel estimand);
- kinks: location-based refit and kink-option refit for distance-based points within a bandwidth of a kink/corner;
- compound treatment: overlaid administrative borders, coinciding segments, and response (restriction, pre-period placebos, or relabelled compound estimand);
- covariate balance along the border: covariate BATEC with uniform band and covariate WBATE;
- shared-centroid mass-point check;
- heterogeneity across boundary points judged on the uniform band (never substituting for WBATE);
- optional: interference check dropping units nearest the border on both sides.

## Regression-kink record

Trigger: identification from a slope change in a policy rule, or any `deriv = 1` estimate or slope-change ratio. Record:
- statutory policy rule reconstructed, denominator slope change, whether the rule's level also jumps at the kink, and (fuzzy) share of observations on the statutory schedule;
- density and covariate tests for both level jump (`deriv = 0`) and slope change (`deriv = 1`), using `rddensity(..., fitselect = "unrestricted")` plus binned-density slope test; note visible bunching;
- order × selector grid ($p = 1, 2$; default, `scaleregul = 0`, and ratio-targeted selectors for fuzzy kinks), each with conventional point and RBC CI (and first stage for fuzzy kinks);
- placebo-kink test: support, count ($\ge 100$), placebos dropped because their window hits a real kink, share significant under paper's inference, and two-sided Ganong–Jäger permutation *p*-value;
- scaling applied to `deriv = 1` output and explicit `p`;
- for a load-bearing null, detection rate of a meaningful kink from the placebo distribution.

## RD extrapolation record

Trigger: any claim about the RD effect for units away from the cutoff. Record:
- quoted claim and target population;
- stated extrapolation assumption (or "none stated");
- for the multi-cutoff constant-bias method: target group and score range between cutoffs, extrapolation direction, both falsification tests with their power, whether cutoff groups differ by period or place, and RBC inference incorporating cross-fit covariance;
- verdict: estimated, assumed (unsupported), or outside the method's reach (beyond highest/lowest cutoff, or never exposed to a cutoff).

## Software recipes: Cattaneo et al. RD package suite

Check `packageVersion()` for every package (`rdrobust` 4.0.0 moved `all`/`detail` to `summary()`, remapped clustered VCEs, and removed `rdbwselect_2014`; 4.1.1 changed bandwidth defaults; 4.1.2/4.1.3 and Stata 11.1.2 fix R row-order dependence and Fuzzy RD `scalepar != 1` variance scaling; `rdlocrand` ≥ 3.0 fixes window-selection bugs; current `rdpower`/`rdhte` require `rdrobust` ≥ 4.0.0).

### `rdrobust` and `rdplot`

```r
library(rdrobust)
f <- rdrobust(y, x, c = 0, kernel = "triangular", p = 1, bwselect = "mserd")
summary(f)                 # >= 4.0.0: conventional point + robust z/p/CI
summary(f, all = TRUE)     # Conventional / Bias-Corrected / Robust (<= 3.0.0: rdrobust(..., all = TRUE))
f$coef; f$se; f$pv; f$ci   # rows 1-3 in all versions; vcov() is diagonal placeholder (never use for cross-row tests)
summary(rdrobust(y, x, c = 0, bwselect = "cerrd"))
rdbwselect(y, x, c = 0, all = TRUE)
# Bandwidth sensitivity: pass b (or rho) explicitly whenever h is set
h <- f$bws[1, 1]; b <- f$bws[2, 1]
summary(rdrobust(y, x, c = 0, h = 2 * h, b = 2 * b))
# Covariate-adjusted fit and balance tests (own bandwidth, then headline bandwidth)
summary(rdrobust(y, x, c = 0, covs = Z))
summary(rdrobust(Z[, j], x, c = 0, bwselect = "cerrd"))
summary(rdrobust(Z[, j], x, c = 0, h = h, b = b))
# Clustered (>= 4.0.0: name "cr1"/"cr2"/"cr3"; "nn"/"hc0"/"hc1" silently remap to CR1)
summary(rdrobust(y, x, c = 0, cluster = g, vce = "cr1"))
# Fuzzy (single bandwidth for ratio) and Kink (scaled by slope change; explicit p)
summary(rdrobust(d, x, c = 0)); summary(rdrobust(y, x, c = 0, fuzzy = d))
summary(rdrobust(y, x, c = 0, deriv = 1, p = 2, scalepar = 1 / kink_size))
# RD plots: default is global quartic over full support (NOT the local fit)
rdplot(y, x, c = 0); rdplot(y, x, c = 0, binselect = "es"); rdplot(y, x, c = 0, binselect = "qsmv")
rdplot(y, x, c = 0, p = 1, h = h, kernel = "triangular", subset = abs(x) <= h)
plot(f, y, x)              # >= 4.0.0: local fit with conventional bands
```

Stata: `rdrobust y x, c(0) p(1) kernel(triangular)` · `rdbwselect y x, all` · `rdrobust y x, covs(z1 z2)` · `rdrobust y x, fuzzy(d)` · `rdrobust y x, deriv(1) p(2)`. For binary outcomes in `rdplot`, use polynomial-based bin selectors rather than spacings-based ones.

### `rddensity` and `rdbounds`

```r
library(rddensity)
r <- rddensity(X = x, c = 0)    # mass-point adjustment and binomial table on by default
summary(r)                      # quote Robust row only
r$hat$left; r$hat$right         # manipulation share 1 - left/right
2.80 * r$sd_jk$diff             # detectable jump at 80% power, two-sided 5%
rdplotdensity(r, X = x)
summary(rddensity(X = x, c = 0, fitselect = "restricted"))  # relies on slope-equality restriction
```

Stata: `rddensity x, c(0)` · `rdbwdensity x, c(0)`. For Gerard–Rokkanen–Rothe bounds (`github.com/francoisgerard/rdbounds`, v1.01, requires `moremata` in Stata; read help for separate density/outcome bandwidths):

```stata
net install rdbounds, from(https://raw.githubusercontent.com/francoisgerard/rdbounds/master/Stata/)
rdbounds y x, c(0) treatment(d) bwsx(.2, .5) bwy(.1) orders(1) ///
    kernel(triangular) type(ate) potential_taus(.025 .05 .1 .2) num_bootstraps(500)
```

### `rdlocrand` (local-randomization RD; use ≥ 3.0)

```r
library(rdlocrand)
win <- rdwinselect(R, Z, wobs = 2, seed = 20260803)   # default alpha* = 0.15
wl <- win$w_left; wr <- win$w_right
stopifnot(is.numeric(wl), is.numeric(wr))             # never fall back to full range
grid <- seq(-20, 20, by = 0.25)
ri <- rdrandinf(Y, R, wl = wl, wr = wr, seed = 20260803, ci = c(0.05, grid))
ri$p.value; ri$asy.pvalue; ri$ci                      # sharp-null Fisherian (NA for p > 0 in 3.0), large-sample, inverted CI
stopifnot(ri$ci[1] > min(grid), ri$ci[2] < max(grid)) # guard against silent grid clamping
# Bernoulli: pass length-N unit-probability vector (1/2 inside window, NA outside)
rdsensitivity(Y, R, wlist = seq(wr / 2, wr, length.out = 5),
              tlist = seq(-10, 10, 1) + ri$obs.stat, seed = 20260803)
rdrbounds(Y, R, expgamma = c(1.5, 2, 2.5, 3), wlist = seq(wr / 2, wr, length.out = 5),
          fmpval = TRUE, seed = 20260803)             # defaults to rank-sum statistic
```

### `rd2d` (boundary-discontinuity design)

```r
library(rd2d)
# Project coordinates first; b = J x 2 arc-length grid incl. kinks/corners where both sides have data
est <- rd2d(Y, X, assignment, b, params.cov = "main", vce = "hc1", cluster = clusterid)  # cluster needs hc0/hc1
m <- est$main; w_dens <- m$N.Co + m$N.Tr
ss <- summary(est, output = "main", WBATE = w_dens, LBATE = TRUE, cbands = "main")
ss$tables$main; ss$cbands$main   # BATEC + WBATE + LBATE; cbands empty unless passed; summary() errors without params.cov
summary(est, output = "main", WBATE = rep(1, nrow(b)))   # equal-weight WBATE (labelled)
# Covariate balance: own bandwidths, then outcome bandwidths as supplement
#   rd2d(Z1, X, assignment, b, params.cov = "main")
#   rd2d(Z1, X, assignment, b, h = as.matrix(m[, c("h01","h02","h11","h12")]))
# Distance-based: D must be N x J signed distances to EACH evaluation point (never 1 nearest distance recycled J times)
#   est_d <- rd2d.distance(Y, D, b = b, vce = "hc1", cluster = clusterid)
#   summary(est_d, output = "main", WBATE = w_dens, cbands = "main")
```

Never report a hand average of `estimate.p` (no valid SE); quote the WBATE point and RBC CI as printed (centred on bias-corrected aggregate, so conventional point may sit outside CI).

### `rdpower`, `rdmulti`, and `rdhte`

```r
library(rdpower)  # pass paper's exact spec (defaults reselect unclustered mserd); beta = power
rdmde(data = cbind(Y, R), h = h_paper, p = 1, kernel = "triangular", covs = Z, vce = "cr1", cluster = g)
rdpower(data = cbind(Y, R), tau = tau_A, h = h_paper)   # tau_A fixed outside data, never paper's estimate
rdsampsi(data = cbind(Y, R), tau = tau_A)
# Stata: install from rdpackages GitHub (ssc install rdpower is an UNRELATED package); legacy command is rdpow

library(rdmulti)
out <- rdmc(Y, X, C)           # C = per-unit cutoff; out$W = pooling weights; out$B, out$V = RBC cross-cutoff tests
rdmcplot(Y, X, C)
rdms(Y, X, cvec, rangemat = rng, xnorm = Xnorm)   # check length(cvec); per-unit vector runs silently as N RDs
# Two non-geographic scores: rdms(Y, X1, cvec1, X2 = X2, zvar = Zvar, C2 = cvec2, xnorm = Xnorm)

library(rdhte)    # sharp only; defaults to vce = "hc3" (CR1 if clustered) and bw.joint = FALSE
zf <- factor(z)   # factor = per-group effects; numeric = single linear slope
h <- rdhte(y = y, x = x, covs.hte = zf, vce = "cr1", cluster = g)
summary(h)
rdhte_contrast(h, c(-1, 1))                          # refit at contrast-optimal bandwidth
rdhte_lincom(h, linfct = c("zf1 - zf0 = 0"))         # per-group bandwidths (name which interval is reported)
rdbwhte(y = y, x = x, covs.hte = zf)
```

## Primary documentation

- `rdrobust`: Calonico, Cattaneo, and Titiunik, *Econometrica* 82(6), 2014; software in Calonico, Cattaneo, Farrell, and Titiunik, *Stata Journal* 17(2), 2017. Coverage-error bandwidths: Calonico, Cattaneo, and Farrell, *Econometrics Journal* 23(2), 2020. Covariate adjustment: Calonico, Cattaneo, Farrell, and Titiunik, *REStat* 101(3), 2019. RD plots: Calonico, Cattaneo, and Titiunik, *JASA* 110(512), 2015.
- `rddensity`: Cattaneo, Jansson, and Ma, *JASA* 115(531), 2020; software in *Stata Journal* 18(1), 2018.
- `rdlocrand`: Cattaneo, Frandsen, and Titiunik, *Journal of Causal Inference*, 2015; Cattaneo, Titiunik, and Vázquez-Bare, CRAN `rdlocrand`.
- `rd2d`: Cattaneo, Titiunik, and Yu, *Journal of Econometrics* 256, 2026, 106266 (distance-based), companion *JASA* paper (location-based), and software article WP (2026).
- `rdmulti`: Cattaneo, Titiunik, and Vázquez-Bare, *Stata Journal* 20(4), 2020.
- `rdhte`: Calonico, Cattaneo, Farrell, Palomba, and Titiunik, WP (2025).
- `rdpower`: Cattaneo, Titiunik, and Vázquez-Bare, *Stata Journal* 19(1), 2019.
