# Controls, scale-sensitive transforms, and OVB sensitivity

Design-specific checklists, OVB-sensitivity reporting record, and tested code (`sensemakr`, `iv.sensemakr`) for control horse races, mediators, denominators, scale-sensitive transforms, and omitted-variable-bias sensitivity. Cross-design core: `../design-matrix.md`.

## Controls, samples, and denominators that define the estimand — checklist

Trigger: a control horse race, mediator control, aggregate attribution claim, subset restriction, or covariates built from the same source as the regressor.

Core:
- Time-invariant covariates under fixed effects entered as covariate-by-period where the claim requires their effect to vary.
- Coefficient shrinkage distinguished from SE inflation when a control "kills" a result — name the causal model (confounder / mediator / collider / confounded mediator) per Cinelli–Forney–Pearl and the reference specification before any prescription.
- Mediator controls built from the treatment machinery identified and removed — unless the mediator is itself confounded, in which case both specifications are biased.
- Multi-treatment contamination screen (Goldsmith-Pinkham, Hull, and Kolesár) where treatments horse-race in one regression.
- Same-source covariates checked for near-duplication and scale or no-data artefacts, reporting residualised correlation and construction-provenance diff.
- Treated shares and always-treated shares computed from the regression sample, not copied from text.
- Aggregate-denominator claims checked for a sign-homogeneous, transportable denominator (an ATE can hide constant, fanned, or sign-reversing effects: `../methods/gelman_hullman_kennedy_2024_causal_quartets.md`).

Conditional:
- Saturated group-by-period fixed effects or a sample restriction in place of single-group dummies where the question demands it.

## Scale-sensitive transforms and count outcomes — checklist

Trigger: `ln(1+x)`, asinh, counts, rates, per-capita scaling, floors, or ratios over weak denominators in the outcome or a load-bearing regressor.

Core:
- Unit-rescaling sweep inside `ln(1+x)` / asinh, with the extensive-margin regression beside it. With zeros and any effect on the extensive margin the estimate must move with units, so movement alone is expected: compare it with its prediction (extensive-margin effect × log of the scale factor), and say the transform is doing the work only where the substantive answer changes over defensible units (`../methods/chen_roth_2024_logs_with_zeros.md`).
- Count model (Poisson PML or negative binomial) on the full sample compared with the transformed specification and its implicit sample.
- Count-with-exposure-offset versus per-capita specification where population scales the outcome.
- Difference or probability statements in place of unstable ratios.
- Placebo and robustness checks run in the SAME corrected specification as the main effect, never in a convenient alternate framework.

Conditional:
- Bootstrap-through-the-model for long-run, NPV, or other quantities derived by pushing the estimate through further modelling.

## OVB-sensitivity record

Trigger: a causal claim resting on selection-on-observables (a control set) or on IV exogeneity/exclusion. Record:
- estimator on which sensitivity is computed (OLS with the paper's controls; IV / Anderson–Rubin fit for an instrument), treatment/instrument coefficient, SE, and residual degrees of freedom;
- robustness value at the relevant threshold (`rv_qa` / `rv_q`) and extreme robustness value (`xrv_qa`, where an unobserved confounder explains all residual outcome variation);
- partial $R^2$ of the treatment (or instrument) with the outcome — this is Cinelli–Hazlett sensitivity input, NOT the Shapley/LMG variance-explained dimension (`../design-matrix.md`), and must never be copied into that cell;
- benchmark bounds against named observed covariates (the multiple of a named covariate's strength a confounder would need to overturn the claim);
- for IV, whether sensitivity targets instrument exogeneity or exclusion, stated explicitly.

A robustness value is NOT a verdict: it quantifies how much unobserved confounding the claim can absorb, not whether such confounding exists. Always report it beside its observed-covariate benchmark, never as a bare number; where no observed covariate gives one (the only one is exactly balanced, so that every bound is zero), say so: the value then has no scale, and is evidence neither for nor against the claim.

Source-audited cribs: `../methods/cinelli_hazlett_2020_sensitivity.md` (RV formulas, extreme-scenario bounds, benchmarking) and `../methods/oster_2013_unobservable_selection.md` ($\delta$/$R_{\max}$ coefficient-stability parametrization — WP rule $R_{\max} = \min(2.2\tilde{R}, 1)$; published *JBES* 2019 convention $1.3\tilde{R}$).

## Software recipes: OVB sensitivity (`sensemakr` and `iv.sensemakr`)

```r
library(sensemakr)
fit <- lm(y ~ d + x1 + x2, data = df)
s <- sensemakr(fit, treatment = "d", benchmark_covariates = "x1", kd = 1)
robustness_value(fit, covariates = "d")   # defaults: q = 1, alpha = 0.05 (RV_qa; alpha = 1 for point null)
sensitivity_stats(fit, treatment = "d")   # rv_q, rv_qa, r2yd.x
ovb_minimal_reporting(s)                  # standard reporting table
```

`sensemakr` supports `lm` and `fixest` (confirm installed version). For IV exogeneity/exclusion:

```r
library(iv.sensemakr)
# x MUST be a numeric matrix WITH column names (unnamed matrix triggers colname-assignment error)
x <- matrix(cbind(x1, x2), ncol = 2, dimnames = list(NULL, c("x1", "x2")))
ivf <- iv_fit(y = y, d = d, z = z, x = x)
sensemakr(ivf)
sensitivity_stats(ivf)   # rv_qa and xrv_qa (extreme robustness value)
```

## Primary documentation

- R `sensemakr`: Cinelli and Hazlett, "Making Sense of Sensitivity: Extending Omitted Variable Bias," *Journal of the Royal Statistical Society Series B* 82(1), 2020; package by Cinelli, Ferwerda, and Hazlett (CRAN).
- R `iv.sensemakr`: Cinelli and Hazlett, *iv.sensemakr: Sensitivity Analysis Tool for Instrumental Variable Estimates*; confirm syntax in installed help.
