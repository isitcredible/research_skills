# Few clusters, small samples, and collapse tests

Design-specific checklist, reporting records, and tested code for small samples, minimum detectable effects, few effective clusters, and coarse-regressor collapse tests. Cross-design core: `../design-matrix.md`.

## Small samples and minimum detectable effects — checklist

Core:
- Minimum detectable effect at conventional power against externally plausible effect sizes (design diagnostic only — never observed/post-hoc power evaluated at the paper's own observed point estimate) — underpowered does not mean refuted, and a null says only what its equivalence interval excludes, whether the design is underpowered or adequately powered: the interval always rules something out, and can exclude the plausible effect when the estimate lies on the other side of zero from it (`../methods/fitzgerald_2026_equivalence_testing.md`, `../claim-grading-cases.md` §5). Hand every design-validity threat (power, identification, isolation, measurement, discriminating power) to `claims` as it appears, not only when the result is a null.
- Lean or bivariate re-tests when saturated controls overfit a small sample, with the retained controls named: a sensitivity and not the better estimate, since dropping a confounder biases the lean fit, so a gap from the full model is tested as a movement (Rule 8) and may be overfitting or omitted-variable bias. Under random assignment the unadjusted estimate is itself unbiased.
- Estimator-specific small-sample standard-error artefacts (for example, quantile-regression SEs at small N).

## Few-cluster implementation record

Do not reduce "wild bootstrap" to a command name. Record:
- nominal cluster count G AND partial-leverage effective count G* (Carter et al. 2017; $\rho = 0$ when the spec carries cluster fixed effects; without cluster FEs, report both $\rho = 0$ and $\rho = 1$ and take the smaller as the worst case), plus cluster-size distribution and top-leverage clusters;
- statistic and null hypothesis;
- the deciding method, fixed before any *p*-value is computed so that it is not chosen for its result: randomization inference where assignment was random and treated clusters are few; for any instrumented estimate, the weak-instrument-robust set, built on jackknife inputs where clusters or shocks are few or unequal (null-imposed AR decides, with jackknife VtF beside it; where a randomized trial with few treated clusters is also instrumented, randomization inference on the Anderson–Rubin statistic meets both); otherwise CV3, using Hansen's adjusted CV3 interval or the Bell–McCaffrey CR2 Satterthwaite interval where the regressor is a treatment that few clusters receive (item 2 of the recipes gives the reason and the sizes). Where assignment was not random and only one or two clusters are treated, CV3 is undefined or its adjusted interval has about one degree of freedom, and it cannot decide: name instead, still before computing anything, the method whose assumptions the design can best defend (randomization inference where there is a case that treated and untreated units are exchangeable in both size and variance — plain permutation over-rejects severely when treated clusters have higher error variance; or a conformal or prediction interval where the pre-treatment period is long and the errors are stable over it, `../../modules/synthetic-control-diagnostics/`), and state that assumption in the row. Only where none can be defended is the inference uninformative and the claim `not established` on precision (`../../SKILL.md` Rule 9). The grade follows the deciding method and the others are reported beside it; where another valid method would change the grade, the row says so and the wording is tempered, with the grade not lowered a second time;
- bootstrap variant: WCR-S (Stata `boottest …, jk` on `boottest` ≥ 4.5.4; R/Python `bootstrap_type = "31"`) is the only primary bootstrap; WCR-C (plain `boottest`, tagged `WCR-C-robustness`) is always reported beside it, never alone; WCU (unrestricted / `nonull`, tagged `WCU-robustness`) is a robustness row; the bootstrap ranks below CV3, and below randomization inference where assignment was random and treated clusters or effective shocks are few (item 4 of the recipes below gives the condition for observational designs; `../../SKILL.md` Rule 9; `../../modules/small-n-diagnostics/SKILL.md`);
- weight distribution, repetitions or exact enumeration, random seed, finite-sample adjustment, p-value and interval construction, software and version, and validation against a test case or independent implementation.

If no validated implementation is available, mark the check `BLOCKED`, name what was tried, and grade on the methods that ran: `INTERIM` is for work that can still be done.

**No residual variance.** If a valid correction leaves no residual variance, the ladder gives nothing usable. Report that, mark only the inference rows `invalid`, and use randomization inference or exact enumeration, which is then the deciding method on the terms Rule 9 gives it: exact where assignment was random; where it was not, resting on exchangeable clusters, with that assumption stated in the row and the wording of the grade tempered. The method then tests only the sharp null of no effect and cannot test a size. Adjusted for any size other than the estimate, the outcome is still split exactly by the actual assignment (and its mirror) and by no other, so the method rejects every size except the estimate itself, and rejects them all equally firmly, at the smallest *p*-value the enumeration can give. If the estimate is 3, it rejects 2.99 as firmly as 4. The rejection therefore says nothing about how far the size is from the claim: judge a claim about size on the corrected point estimate, and say in the row that it has no interval. It is still a test that could have failed, and a claim that the difference is distinguishable from zero may hold on it: had the clusters within an arm differed as much as the arms do, other assignments would have split the outcome as well and the *p*-value would have been larger. Say both things in the row. Where the paper also prints the estimate in a specification that keeps residual variance (the same coefficient without the control that produces the exact fit), the ladder is usable there: name, before computing either, which specification the claim rests on, and report the other beside it. A movement test on the exact fit returns an interval of no width, because no resample changes the estimate: record the case the figures give, and say in the row that the interval has no width and why.

A resampled or enumerated *p*-value is never zero. With $B$ draws of which none is as extreme as the estimate, report "0 of $B$ draws" and $p \le 1/(B+1)$; an exact enumeration includes the actual assignment, so its smallest value is one over the number of assignments, or two over that number for a two-sided test with arms of equal size, where the mirror assignment gives the same statistic with its sign reversed. `summclust` refuses a model with a single regressor: hand-code the jackknife there and check the code against `summclust` on a column that has controls.

## Software recipes: few effective clusters or shocks

**YOUR DEFAULT IS WRONG HERE.** Plain `boottest` is WCR-C (ordinary restricted residuals, CV1 *t*-statistic). When one cluster or shock carries most variation (small G*, whatever nominal G), its draws mostly re-sign that unit, making *p* far too small or too large. `../../scripts/check_inference.py` fails untagged calls without `jk`. Run in this order:

1. **Diagnose G* and partial leverages** (`summclust` in Stata, or directly per `../methods/mackinnon_nielsen_webb_2023_few_clusters.md`; partial leverage = cluster's share of residualised regressor SS, $G^* = 1/\sum L_g^2$). Name the top-leverage clusters.
2. **Lead with cluster jackknife (CV3)** beside CV1 (the CV1→CV3 gap is the leverage finding). Re-fit every control and non-cluster FE inside every leave-out (`((G-1)/G) * sum((b_(g) - b)^2)`):

```stata
* varlist: outcome, focal regressor, controls
summclust y treatment controls, cluster(state) fevar(year) jackknife gstar table
```

   **Which reference distribution.** Read the CV3 *t*-statistic against *t*(G−1) only where treated and untreated clusters are both many. Where the regressor is a treatment that few clusters receive, its variance rests mostly on those clusters and has about as many degrees of freedom as there are of them, whatever G is. In a simulation of 50 equal clusters with a cluster-level treatment, normal errors, and no true effect, a 5 per cent test on CV3 with *t*(G−1) rejected about 18 per cent of the time with two treated clusters, 12 with three, 9 with four, 7 with six, and 6 with ten, and a little more where the treated clusters were the more variable; CV1 rejected more often still at every count. So where few clusters are treated (as a guide, fewer than about ten on the smaller side), read CV3 with one of two adjustments, which converge on *t*(G−1) as the two groups become equal in number:
   - Hansen's adjusted CV3 interval, $\hat{\theta} \pm (t_K / a)\cdot\hat{s}_{\text{jack}}$, with $K$ and $a$ from the Bell–McCaffrey reference model (`jregress`, Stata and R; `../methods/hansen_2026_jackknife_se.md`; note `jregress` uses unscaled $\hat{V}_{\text{jack}}$ without $(G-1)/G$ whereas `summclust` includes $(G-1)/G$ — never mix $a$ from one convention with $\hat{s}_{\text{jack}}$ from the other, and never read raw CV3 against $t_K$ without dividing by $a$); where `jregress` is not installed, use the Bell–McCaffrey CR2 interval below, which rests on the same reference model;
   - the Bell–McCaffrey interval, **CR2** with Satterthwaite degrees of freedom (R `clubSandwich::coef_test(fit, vcov = "CR2", cluster = ..., test = "Satterthwaite")`).

   In the same simulation both rejected 3 to 6 per cent of the time from three treated clusters upwards, and less where the treated clusters were the less variable. Both rest on errors that are roughly normal: with strongly skewed errors they too rejected too often, though less often than *t*(G−1) where few clusters were treated, so say what the cluster-level residuals look like. With one or two treated clusters K is about one or undefined, the interval excludes almost nothing, and Rule 9 sends the decision to another method.

3. **Restricted wild bootstrap, second, led by WCR-S** (always run WCR-C beside it tagged `WCR-C-robustness`; tag WCU as `WCU-robustness`; put the tag in a comment on the command's own line, or inside the call in R or Python, because `check_inference.py` reads the call and not the line above it; cite the variant, weights, B ≥ 9,999 (or full enumeration where the weights allow fewer distinct draws, such as 2^G Rademacher draws with G = 12, reported with Webb weights at B ≥ 9,999 beside it), and seed every time — "WCR-S p .03", never bare "WCR p .03"):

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

4. **One or few treated clusters, or shift-share with few effective shocks:** randomization inference over actual assignment (clusters or shocks across industries), naming both studentized and raw permuted statistics. It is exact where assignment was random. In an observational design it needs exchangeable clusters, and its *p* can be too small or too large where treated clusters differ from controls in size or variance (Ferman–Pinto 2019; MacKinnon–Webb 2020): state the exchangeability case, use a heteroskedasticity-adjusted version where treated clusters differ in size, and report it as one reading among the ladder's unless Rule 9 makes it the deciding method. In shift-share, the unit follows the margin the design is defended on (`iv-shift-share.md`): the shock, never the region, where shock exogeneity is claimed, because regions exposed to the same shocks are not independent draws; the location where share exogeneity is claimed, with shock-level tests run only as `rebuttal` rows.
5. **IV with weak or leverage-dependent first stage:** the **null-imposed Anderson–Rubin set** built on jackknife or WCR-S inputs (`boottest …, ar jk` or delete-one-cluster/shock jackknife AR) decides; grid the null and invert (an unbounded set is the correct answer, not a bug), and report the jackknife VtF set beside it as a companion (`vtf95.mmat` uses large-$G$ normal $1.96^2 = 3.84$ and is anti-conservative at small $G$). `check_inference.py` F7 requires a jackknife/WCR-S AR set or jackknife VtF set, or the line `VtF-jackknife: not applicable — <reason>` (`../../modules/iv-diagnostics/SKILL.md`).

## Collapse-test record

Clustering, wild bootstrap, and randomization inference repair the *standard error* while leaving the *point estimate* on the pooled fit. Whether that suffices depends on what the rows are. When a load-bearing regressor or instrument is constant within a coarser unit than the rows carry it — aggregate regressor merged onto micro rows ($\text{ICC} \approx 1$; Moulton 1990), coarse-resolution variable, or donor-substituted / interpolated / imputed values — the pooled coefficient is row-weighted. Where genuine rows carry the aggregate value (Moulton's case), clustering at the aggregate level is the correction and the coefficient is a valid row-weighted estimate. Where the rows are copies or imputations, the point estimate must be corrected too:

- **Genuine rows carrying a coarse attribute (`average` mode):** the row-weighted pooled coefficient is a valid estimate for a defined estimand. First run the **estimand-preserving** collapse (retaining original row-count/analytical weights and controls) to confirm it reproduces the pooled coefficient (exact when all regressors including controls are constant within the coarse unit, approximate otherwise) and clustered SE (up to CV1 small-sample factor; compare under CV0 or rescale). The equal-weight unit mean is then a *named specification sensitivity with a different estimand*, not a correction — unless (a) the claim assumes a common effect (a gap large relative to sampling error shows heterogeneity, requiring the paper to specify which average it means), or (b) residual intraclass correlation within the coarse unit is high (extra rows add little information, so the equal-weight fit is more precise; report that ICC beside both fits).
- **Donor-substituted, fabricated, or imputed copies (`drop-to-source` mode):** copies carry zero independent information, so their true weight is zero — keep only sourced rows; here movement *is* a correction.

Always name the mode (never let "collapse" default to averaging) and record:
- which mode and why (`average` vs `drop-to-source`);
- genuine-unit count vs nominal N;
- coefficient before and after collapse (and, for IV, first-stage F before and after, the "before" clustered at the instrument's level);
- interpretation by variable role: for a **regressor** on genuine rows, confirm the estimand-preserving match first, then read equal-weight movement as one-vote-per-unit re-weighting (Hurlbert 1984) toward a different estimand (say which estimand the paper's claim needs, never assuming one-vote-per-unit is automatically right); for donor/imputed copies (`drop-to-source`), the movement is a correction; for an **instrument**, compare the collapsed first-stage F with the original F *clustered at the instrument's level*, never with the unclustered one, which falls mechanically when rows are averaged to the assigned unit. A fall between those two after dropping imputed rows is lost identification, with 2SLS bending towards OLS; a fall after equal-weight averaging reflects a change of weights; and a clustered F that was already low has lost nothing by the collapse.

Do **not** re-describe this as informative cluster size, $\text{Cov}(n,\beta)/\bar{n}$, effective-sample weighting, or within-cluster-resampling: those fold an estimand/point-estimate issue back into variance adjustment. This check is the estimate-side complement of the few-cluster record; run both whenever dependence lives in the regressor.

## Primary documentation

- Stata `boottest`: Roodman, Nielsen, MacKinnon, and Webb, "Fast and Wild: Bootstrap Inference in Stata Using boottest," *Stata Journal* 19(1), 2019.
- R `fwildclusterboot`: package reference site and installed help.
