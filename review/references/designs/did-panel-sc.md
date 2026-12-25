# DiD, panel, synthetic control, and experiments

Design-specific checklists, tested DiD (`csdid`, `honestdid`, `eventstudyinteract`, `pretrends`) and synthetic-control (`scpi`) recipes, and primary documentation. Cross-design core: `../design-matrix.md`.

## Difference-in-differences and event studies — checklist

Core:
- Adoption/timing inventory (absorbing vs reversible treatment).
- Estimator valid for the observed timing structure (staggered / clean-control / switching estimators).
- Event-time coefficient path with uncertainty, plus Roth pre-test power (`pretrends`) and HonestDiD breakdown $\bar{M}$ (a non-rejected pre-trend is not validation).
- In-sample placebo cutoff: with > 2 pre-treatment dates, re-run the headline specification on the pre-period alone with the cutoff moved inside it; a placebo effect of the headline's size shows that a pre-existing difference could account for it, and a null placebo clears the design only as far as its interval excludes effects of that size (`../../modules/did-event-study-diagnostics/SKILL.md`).
- Alternative comparison groups.
- Cluster level aligned with treatment assignment (report treated/control clusters separately plus G*).
- Anticipation and terminal-period sensitivity.

Conditional:
- Heterogeneous-effect decomposition with staggered adoption.
- Balanced-panel check when composition changes over event time.
- Spillover checks when untreated units may be exposed.

### Software recipes: DiD robust estimators and pre-trend honesty

`honestdid` requires a common (`universal`) baseline; always specify it explicitly (`csdid …, base_period(universal)` on `csdid` ≥ 2.0, `long2` on `csdid` 1.8x where varying is the default, or R `did::att_gt(..., base_period = "universal")`, enforced by `check_inference.py` F11; `../construction-validity.md`). Note that `csdid` ≥ 2.0 changed defaults (now `notyettreated`, `base_period(universal)`, and multiplier bootstrap — pass `rseed(#)` and name the comparison group explicitly), removed `estore()` in favour of `estat event, post`, and includes the zero reference row (`Tm1`) inside `e(b)`. `pre()`/`post()` take positive column positions in `e(b)` (read from `matrix list e(b)`, skipping `Tm1`), never negative event times.

```stata
* Callaway–Sant'Anna (csdid >= 2.0; name estimand, comparison group, and rseed;
* on csdid 1.8x use method(dripw) long2 and estat event, estore(cs) + estimates restore cs)
csdid y controls, ivar(unit) time(t) gvar(first_treated) method(dr) ///
    base_period(universal) rseed(20260723)
estat event, window(-5 4) post         // estat simple for overall ATT
matrix list e(b)                       // v2.0+: Tm5..Tm2 Tm1(=0) Tp0..Tp4 Post_avg — skip Tm1
honestdid, pre(1/4) post(6/10) mvec(0.5(0.5)2)   // breakdown M-bar

* Sun–Abraham / event-study interaction (control_cohort() required; pass b() and vcov() to honestdid explicitly)
eventstudyinteract y leads lags, vce(cluster unit) absorb(unit time) ///
    cohort(g) control_cohort(never_treated)
```

`pretrends` (R) computes Roth pre-test power from the event-study covariance matrix; `did_imputation` (BJS) handles imputation; `did_multiplegt_dyn` covers non-absorbing/reversible treatment. State each estimator's estimand and control-group convention explicitly.

## Panel models without a treatment event — checklist

Core:
- Unit and time dependence (unit clustering + persistence; Pesaran CD → two-way or Driscoll–Kraay; CCE or interactive FE when common factors may correlate with the regressor).
- Serial-correlation-robust inference (report "uninformative at this $T$/$\rho$" when no valid correction exists).
- Unit/group leave-outs with the sign of $b_{\text{full}} - b_{\text{drop}}$ checked before any "one unit drives it" claim.
- Balance, attrition (Lee bounds / IPW if entry/exit correlates with outcome), and timing-path checks.
- Sensitivity to fixed-effect structure (Mundlak between–within contrast; within-vs-total variance share for attenuation).
- Collapse test when a load-bearing regressor is constant within coarser units (`few-clusters.md`).

## Synthetic control and synthetic difference-in-differences — checklist

Core:
- Pre-period length adequacy with routed consequence (short $T_0 \to$ penalized/augmented estimator + placebo-resolution limits).
- Placebo-unit effect distribution and treated rank on post/pre RMSPE ratio over a pre-fit-screened pool, reporting $J$ and smallest attainable $p$ (resolution-limited grid = "uninformative", not a null).
- Weight diagnostics (sparse, extreme, or degenerate weights), donor leave-one-out, and placebo-pool contamination screening.
- Terminal-period sensitivity.
- Alternative-estimator refit (augmented SC / SDID / generalized SC) and conformal inference beside placebo rank.
- Model-based prediction interval (`scpi`) beside placebo rank, with weight constraint stated and varied (`simplex` / `lasso` / `ridge` / `ols`).

Conditional:
- Lagged-outcome covariates: check whether they collapse weights mechanically onto the outcome path.
- In-time (backdated) placebo treatments.
- Staggered adoption or multiple treated units via `scdataMulti` (`scpi`).

### Software recipes: synthetic control prediction intervals (`scpi`)

`scpi` (R, Stata, Python) provides a model-based prediction interval around the synthetic counterfactual — answering "given the fit, how much of this gap lies inside the estimator's own uncertainty?" beside the donor placebo rank. A gap clearing the placebo rank while the treated outcome sits inside its `scpi` band is not a clean effect.

```r
library(scpi)
# constant = FALSE replicates ADH (constant = TRUE is a labelled sensitivity); state cointegrated.data explicitly
sc <- scdata(df = d, id.var = "unit", time.var = "year", outcome.var = "y",
             period.pre = pre_years, period.post = post_years,
             unit.tr = treated, unit.co = donors,
             constant = FALSE, cointegrated.data = TRUE)
est <- scest(data = sc, w.constr = list(name = "simplex"))
summary(est)                                  # donor weights (degeneracy check)
pi <- scpi(data = sc, w.constr = list(name = "simplex"),
           sims = 500, e.method = "gaussian", u.missp = TRUE)
scplot(pi)                                    # gap with prediction bands
# Vary w.constr = list(name = "lasso") / "ridge" / "ols" to check weight-constraint sensitivity.
# Staggered / multiple treated units: scdataMulti() -> scest()/scpi() -> scplotMulti().
```

Stata: `scdata` → `scest` → `scpi` → `scplot` (confirm option names in installed `.ado` help).

## Randomized experiments — checklist

Core:
- Assignment and analysis-unit match (check for post-randomization conditioning; route to `controls-samples-diagnostics`).
- Attrition and missingness (overall and by arm; Lee bounds or worst-case bounds when differential).
- Prespecified outcome family and multiplicity adjustment.
- Intent-to-treat estimate.
- Randomization inference when feasible (name permuted statistic; permute within strata/re-randomization criteria; re-derive assignment-descended columns per permutation).

Conditional:
- Treatment-on-treated or IV analysis for noncompliance.
- Interference/spillover analysis when treatment can cross units.

## Primary documentation

- `scpi`: Cattaneo, Feng, and Titiunik, "Prediction Intervals for Synthetic Control Methods," *JASA* 116(536), 2021, 1865–1880; staggered-adoption software in Cattaneo, Feng, Palomba, and Titiunik, "scpi: Uncertainty Quantification for Synthetic Control Methods" (rdpackages / nppackages).
