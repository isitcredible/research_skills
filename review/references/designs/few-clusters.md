# Few clusters, small samples, and collapse tests

Design-specific checklist, reporting records, and tested code for small samples, minimum detectable effects, few effective clusters, and coarse-regressor collapse tests. Cross-design core: `../design-matrix.md`.

## Small samples and minimum detectable effects — checklist

Core:
- Minimum detectable effect at conventional power against externally plausible effect sizes (design diagnostic only — never observed/post-hoc power evaluated at the paper's own observed point estimate) — underpowered does not mean refuted, and an underpowered null is uninformative; adequate power does not make a null informative either: what a null rules out is its equivalence interval (`../methods/fitzgerald_2026_equivalence_testing.md`, `../claim-grading-cases.md` §5). Hand every design-validity threat (power, identification, isolation, measurement, discriminating power) to `claims` as it appears, not only when the result is a null.
- Lean or bivariate re-tests when saturated controls overfit a small sample.
- Estimator-specific small-sample standard-error artefacts (for example, quantile-regression SEs at small N).

## Few-cluster implementation record

Do not reduce "wild bootstrap" to a command name. Record:
- nominal cluster count G AND partial-leverage effective count G* (Carter et al. 2017; $\rho = 0$ when the spec carries cluster fixed effects; without cluster FEs, report both $\rho = 0$ and $\rho = 1$ and take the smaller as the worst case), plus cluster-size distribution and top-leverage clusters;
- statistic and null hypothesis;
- bootstrap variant: WCR-S (Stata `boottest …, jk` on `boottest` ≥ 4.5.4; R/Python `bootstrap_type = "31"`) is the only primary bootstrap; WCR-C (plain `boottest`, tagged `WCR-C-robustness`) is always reported beside it, never alone; WCU (unrestricted / `nonull`, tagged `WCU-robustness`) is a robustness row; the bootstrap ranks below CV3 and below randomization inference when treated clusters or effective shocks are few (`../../SKILL.md` Rule 9; `../../modules/small-n-diagnostics/SKILL.md`);
- weight distribution, repetitions or exact enumeration, random seed, finite-sample adjustment, p-value and interval construction, software and version, and validation against a test case or independent implementation.

If no validated implementation is available, mark the check `NOT_RUN` and the module `INTERIM`.

## Software recipes: few effective clusters or shocks

**YOUR DEFAULT IS WRONG HERE.** Plain `boottest` is WCR-C (ordinary restricted residuals, CV1 *t*-statistic). When one cluster or shock carries most variation (small G*, whatever nominal G), its draws mostly re-sign that unit, making *p* far too small or too large. `../../scripts/check_inference.py` fails untagged calls without `jk`. Run in this order:

1. **Diagnose G* and partial leverages** (`summclust` in Stata, or directly per `../methods/mackinnon_nielsen_webb_2023_few_clusters.md`; partial leverage = cluster's share of residualised regressor SS, $G^* = 1/\sum L_g^2$). Name the top-leverage clusters.
2. **Lead with cluster jackknife (CV3)** beside CV1 (the CV1→CV3 gap is the leverage finding). Re-fit every control and non-cluster FE inside every leave-out (`((G-1)/G) * sum((b_(g) - b)^2)`):

```stata
* varlist: outcome, focal regressor, controls
summclust y treatment controls, cluster(state) fevar(year) jackknife gstar table
```

3. **Restricted wild bootstrap, second, led by WCR-S** (always run WCR-C beside it tagged `WCR-C-robustness`; tag WCU as `WCU-robustness`; cite the variant, weights, B ≥ 9,999 (or full enumeration where the weights allow fewer distinct draws, such as 2^G Rademacher draws with G = 12, reported with Webb weights at B ≥ 9,999 beside it), and seed every time — "WCR-S p .03", never bare "WCR p .03"):

```stata
* Require boottest >= 4.5.4 (`which boottest`)
boottest treatment = 0, jk weight(webb) reps(9999) seed(20260723)   // WCR-S
```

```r
# R: fwildclusterboot (default "fnw11" is WCR-C; "31" = WCR-S = MNW WCR31)
# Current R implementation uses a separate dqrng seed for Webb weights.
set.seed(20260723)
dqrng::dqset.seed(20260723)
boot <- fwildclusterboot::boottest(
  fit, clustid = "assignment_id", param = "treatment",
  B = 9999, type = "webb", impose_null = TRUE,
  bootstrap_type = "31"   # WCR-S
)
```

Python: `wildboottest(model, param=..., cluster=..., B=9999, bootstrap_type="31")`. Note: R's `fwildclusterboot` `bootstrap_type = "31"` can error on single-regressor (`y ~ treatment`) models; use Stata `boottest …, jk` or CV3 / randomization inference there and record the limitation.

**Packaged-command version and limits (`../construction-validity.md`, `check_inference.py` F1):**
- Require Stata `boottest` ≥ 4.5.4 (`which boottest`; current 4.5.5). From v4.5.4 onward, `boottest …, jk` matches MNW WCR-S at all nulls and for inverted confidence intervals, `boottest …, ar jk` imposes the null for WCR-S Anderson–Rubin sets, and refusals return a non-zero `_rc`.
- `boottest` still refuses multiple or interacted absorbed FEs after `reghdfe` (`_rc = 198`); collapse interacted FEs via `egen fe_ab = group(a b)`, verify an identical point estimate, and re-run (or use CV3/RI and record the substitution).
- If stuck on `boottest` ≤ 4.5.3 (upgrade first whenever possible), `jk` is WCR-S only at zero (pass `noci`), `ar` runs an unrestricted DGP, and refusals exit `_rc = 0` with `r(p) = .` (require `assert !missing(r(p))`); invert non-zero nulls or AR sets manually on `y - b0*x` / `y - b0*endog` tested at zero over a grid.

4. **One or few treated clusters, or shift-share with few effective shocks:** randomization inference over actual assignment (clusters or shocks across industries), naming both studentized and raw permuted statistics. In shift-share, the unit is the shock, never the region.
5. **IV with weak or leverage-dependent first stage:** tF/VtF or null-imposed AR set built on CV3/WCR-S inputs; grid the null and invert (an unbounded set is the correct answer, not a bug).

## Collapse-test record

Clustering, wild bootstrap, and randomization inference repair the *standard error* while leaving the *point estimate* on the pooled fit. That suffices only when non-independence lives purely in the error term (Moulton 1990). When a load-bearing regressor or instrument is constant within a coarser unit than the rows carry it — aggregate regressor merged onto micro rows ($\text{ICC} \approx 1$), coarse-resolution variable, or donor-substituted / interpolated / imputed values — the pooled coefficient is row-weighted, and whether that is wrong depends on the case:

- **Genuine rows carrying a coarse attribute (`average` mode):** the row-weighted pooled coefficient is a valid estimate for a defined estimand. First run the **estimand-preserving** collapse (retaining original row-count/analytical weights and controls) to confirm it reproduces the pooled coefficient (exact when all regressors including controls are constant within the coarse unit, approximate otherwise) and clustered SE (up to CV1 small-sample factor; compare under CV0 or rescale). The equal-weight unit mean is then a *named specification sensitivity with a different estimand*, not a correction — unless (a) the claim assumes a common effect (a gap large relative to sampling error shows heterogeneity, requiring the paper to specify which average it means), or (b) residual intraclass correlation within the coarse unit is high (extra rows add little information, so the equal-weight fit is more precise; report that ICC beside both fits).
- **Donor-substituted, fabricated, or imputed copies (`drop-to-source` mode):** copies carry zero independent information, so their true weight is zero — keep only sourced rows; here movement *is* a correction.

Always name the mode (never let "collapse" default to averaging) and record:
- which mode and why (`average` vs `drop-to-source`);
- genuine-unit count vs nominal N;
- coefficient before and after collapse (and first-stage F before and after for IV);
- interpretation by variable role: for a **regressor** on genuine rows, confirm the estimand-preserving match first, then read equal-weight movement as one-vote-per-unit re-weighting (Hurlbert 1984) toward a different estimand (say which estimand the paper's claim needs, never assuming one-vote-per-unit is automatically right); for donor/imputed copies (`drop-to-source`), the movement is a correction; for an **instrument**, a collapsed first-stage F means lost identification and 2SLS bending toward OLS.

Do **not** re-describe this as informative cluster size, $\text{Cov}(n,\beta)/\bar{n}$, effective-sample weighting, or within-cluster-resampling: those fold an estimand/point-estimate issue back into variance adjustment. This check is the estimate-side complement of the few-cluster record; run both whenever dependence lives in the regressor.

## Primary documentation

- Stata `boottest`: Roodman, Nielsen, MacKinnon, and Webb, "Fast and Wild: Bootstrap Inference in Stata Using boottest," *Stata Journal* 19(1), 2019.
- R `fwildclusterboot`: package reference site and installed help.
