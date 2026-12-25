---
name: small-n-diagnostics
description: >-
  Diagnostics for small samples and minimum detectable effects: MDE at
  conventional power against externally plausible effect sizes (never
  observed/post-hoc power), lean
  re-tests when saturated controls overfit, and estimator-specific
  small-sample artifacts. Invoke from `code-and-data` whenever units or
  clusters are few, or a null carries interpretive weight.
---

# Small-N diagnostics

Establish what the design could actually detect and what its reported
precision is worth. A small sample cuts in both directions at once: too
little power to detect a plausible effect, and too few degrees of freedom
to survive the controls piled on it — so a null proves nothing on its own,
and a precise-looking estimate may owe its precision to a small-sample
artifact of the estimator. The checks below put numbers on both directions
so the result can be read at its true weight.

Trigger: few units or few clusters behind any target result, or a null or
near-null that carries interpretive weight — whether the paper leans on the
null or the battery produced it. `NOT_APPLICABLE` when the design has ample
units and no null is load-bearing.

When this module fires it owns the few-cluster ladder below (G*, CV3, the
restricted wild bootstraps, randomization inference) and the MDE and
equivalence intervals for every result it covers: the stage's battery and
the other modules cite these rows rather than computing their own. A
shift-share regressor's shock-level jackknife stays with the shift-share
module, as below.

## Core checks

- **Minimum detectable effect at conventional power (design diagnostic only —
  never observed power).** Compute the design's MDE (80% power, two-sided
  $\alpha = 0.05$, from the design's SE and df alone) and compare it only
  against effects grounded **outside the data** (the specialist literature,
  mechanism or policy benchmarks, or Cohen's conventions as a labelled last
  resort — **never** compute observed/post-hoc power at the paper's own
  observed point estimate, which is just a monotone transform of its *p*-value).
  State the comparison in the same units as the claim: "this design could detect
  an effect of X; the plausible effect from [source] is Y." Underpowered does
  not mean refuted — and a null from an underpowered design says only what its
  equivalence interval excludes (next bullet). That interval always rules
  something out, and it can exclude the plausible effect even at low power,
  when the estimate lies on the other side of zero from it.
- **Equivalence interval for every load-bearing null.** Beside the MDE,
  report the 90% CI (the equivalence interval for a 5% test) at the
  design's inference level and its outer bound in outcome units: the
  smallest effect the data rule out. Adequate power with an insignificant
  estimate does not show the effect is below the MDE; the interval does.
  This is the evidence `claims` needs to decide whether a null is
  informative (`../../references/methods/fitzgerald_2026_equivalence_testing.md`;
  `tsti` / `eqtesting::tst()` in `../../references/software-examples.md`).
- **Lean and bivariate re-tests** — when saturated controls sit on a small
  sample: re-estimate with the few controls the causal argument most needs,
  naming them. In a small sample, a control set approaching the number of
  observations manufactures fit, so the lean fit is worth seeing. But
  dropping a confounder to save degrees of freedom biases the estimate, so
  a difference from the full model may be overfitting in the full model or
  omitted-variable bias in the lean one, and agreement does not settle it
  either. Test the movement (Rule 8), and use the lean fit as a sensitivity
  and not as the better estimate. In an experiment with random assignment
  the unadjusted estimate is itself unbiased, and there it stands as an
  estimate beside the adjusted one.
- **Effective number of clusters, not nominal.** For every clustered
  target compute the partial-leverage effective count G* (Carter et al.
  2017; $\rho = 0$ when the spec carries cluster FEs; without cluster FEs,
  report both $\rho = 0$ and $\rho = 1$ and take the smaller as the worst
  case, since $G^*(1)$ can exceed $G^*(0)$ when cluster sizes and
  within-cluster leverages negatively covary) —
  see `../../references/methods/mackinnon_nielsen_webb_2023_few_clusters.md`.
  The prior question — *whether and at what level* clustering is owed —
  is a design question, not a residual-correlation test: it is answered
  from how clusters entered the sample and how treatment was assigned
  (`../../references/methods/abadie_athey_imbens_wooldridge_2023_clustering.md`); a design can fail at either stage — cluster at the right
  level and still have G* ≈ 2, or cluster on residual correlation alone
  where the design carries no cluster-level assignment.
  A shift-share regressor is a clustered target at the shock level
  whatever the unit-level SEs are. Heteroskedasticity-robust SEs over
  units that look independent do not exempt it, because the units share
  the shocks. Run this check there, through the shift-share module's
  shock-level jackknife row. A few-cluster tool applied to unit-level
  cells (a wild bootstrap over demographic or regional cells) is not the
  shock-level answer, and must not be reported as one.
  Fifty nominal clusters with one dominant leverage behave as ~1–2.

  **Plain `boottest` is not the few-clusters answer.** It runs WCR-C, the variant
  that is weakest when G* is small: with one dominant cluster its draws mostly re-sign
  that cluster, and its p-value can be far too small or far too large. A restricted
  wild bootstrap still belongs in the record (MacKinnon–Nielsen–Webb recommend one
  almost always), in its WCR-S form and beside the jackknife.
  `../../scripts/check_inference.py` fails a run whose `boottest` call neither uses
  `jk` nor carries its variant's robustness tag. When G* is small or leverages are
  unequal, do this, in this order:

  1. **G\* and partial leverages**, top clusters named.
  2. **CV3 (delete-one-cluster jackknife) leads**, beside CV1. Re-fit non-cluster FEs
     and controls in each leave-out; partial out only FEs nested within the clusters.
     When coding CV3 by hand (because `summclust` is unavailable or the specification
     uses multi-way FEs or weights), re-estimate the absorbed FEs and controls inside
     every leave-one-cluster-out iteration — never demean or partial out non-cluster
     FEs once on the full sample before the loop, which leaks the omitted cluster into
     the fixed effects and corrupts the leave-out variance. In Stata, never rely
     on `jackknife …, cluster(…): reghdfe` without `assert e(N_reps) == <clusters>`
     (`check_inference.py` F15): `reghdfe` singleton dropping can silently discard
     leave-out replications while returning `_rc = 0`. The jackknife emits a
     *variance*, which the battery carries downstream: SE ratios against the paper's
     CV1, VtF/tF inputs, the quantify-inference rule. Its β̂^(g) leave-out distribution
     shows which cluster carries the estimate. The CV1→CV3 gap is the leverage finding.
     Where the regressor is a treatment that few clusters receive, do not read
     the CV3 t-statistic against t(G−1): its variance rests mostly on the treated
     clusters, and the test then rejects too often when the true effect is zero.
     Read it with Hansen's adjusted interval or Bell–McCaffrey degrees of freedom
     (`../../references/designs/few-clusters.md`, recipe 2, gives the sizes and
     the commands).
  3. **Restricted wild bootstrap, second, led by WCR-S** (Stata `boottest …, jk` on
     `boottest` ≥ 4.5.4 — confirm with `which boottest`; R/Python
     `bootstrap_type = "31"`). On `boottest` ≥ 4.5.4 (current 4.5.5), `jk` matches
     MNW's WCR-S at both zero and non-zero nulls (including inverted confidence sets),
     `ar jk` imposes the null for WCR-S Anderson–Rubin sets, and refusals propagate a
     non-zero return code. On `boottest` ≤ 4.5.3, upgrade first; if forced to run on
     ≤ 4.5.3, pass `noci` + `assert !missing(r(p))` and invert non-zero nulls or AR
     sets manually on transformed outcomes (`y − b₀·x` or `y − b₀·endog`, tested at
     zero over a grid). `boottest` still refuses multiple or interacted absorbed FEs
     after `reghdfe` (`_rc = 198`); collapse each interacted FE pair into a single
     group id (`egen fe_ab = group(a b)`), verify the point estimate is identical,
     and re-run, or fall back to CV3/randomization. Always also run WCR-C and report
     its p beside WCR-S (MNW advise computing both whenever CV1 and CV3 differ, and
     the cost is one more call); it is never cited alone as the result. WCR-C and
     unrestricted (WCU, `nonull`) calls are tagged `WCR-C-robustness` / `WCU-robustness`
     in the code. Name the variant, the weights and B ≥ 9999 every time a bootstrap
     number is cited ("WCR-S p .03", never "WCR p .03"). Log its known failure modes
     as pathology evidence: coarse p-value granularity at small G (support bounded by
     2^G Rademacher / 6^G Webb draws), `boottest` non-attachment to the estimator,
     unbounded inversion, and under-rejection with few treated clusters.
  4. **One or few treated clusters, or few effective shocks: randomization inference**
     over the actual assignment. It is exact where assignment was random, and there
     it outranks every bootstrap. In an observational design it assumes the clusters
     are exchangeable, and its p can be too small or too large when treated clusters
     differ from controls in size or variance (Ferman–Pinto 2019; MacKinnon–Webb
     2020): state the exchangeability case, use a heteroskedasticity-adjusted
     version where sizes differ, and report it as one of the spread in step 5
     unless step 5 makes it the deciding method.
  5. **Fix the deciding method before computing any p-value**, so that it is not
     chosen for its result: randomization inference where assignment was random and
     treated clusters are few; for any instrumented estimate, the weak-instrument-
     robust set, built on jackknife inputs where clusters or shocks are few or
     unequal (null-imposed AR decides, `../iv-diagnostics/`; where a randomized
     trial with few treated clusters is also instrumented, randomization inference
     on the Anderson–Rubin statistic meets both); otherwise CV3, using Hansen's
     adjusted CV3 interval or the Bell–McCaffrey CR2 Satterthwaite interval where
     few clusters are treated (`../../references/designs/few-clusters.md`). Where
     assignment was not random and only one or two clusters are treated, CV3 is
     undefined or its adjusted interval has about one degree of freedom, and it
     cannot decide: name instead, still before computing anything,
     the method whose assumptions this design can best defend (randomization
     inference where there is a case that treated and untreated units are
     exchangeable in both size and error variance — plain permutation over-rejects
     severely when treated clusters are more variable; or a conformal or prediction
     interval where the pre-treatment period is long and the errors are stable over
     it, `../synthetic-control-diagnostics/`), and state that assumption in the row.
     Only where none can be defended is the inference uninformative
     (`../../SKILL.md` Rule 9). Grade on the deciding method and report the
     others beside it. Where CV3, WCR-S, WCR-C and randomization disagree, report the
     spread: the disagreement is a finding about how far the inference can be
     trusted, and it does not move the deciding method. Where the grade would change
     under another valid method, say so in the row and lower the certainty of the
     wording, not the grade a second time. Never pick the most favourable p-value
     for either side.
  6. **Size checks must model the dependence that matters.** A simulation that draws
     errors independently across clusters cannot certify a test when units in
     different clusters share a treatment source. A shift-share design defended on
     its shocks is the standard case: commuting zones with the same industry mix are
     dependent across states. Such a simulation is no size evidence there (see the
     shift-share module's placebo-shock rejection table, which also says why a design
     defended on its shares is judged by the sampling of locations instead).

  For IV coefficients under a weak first stage, tF/VtF confidence sets (conditioned on
  F̂, and r̂ for VtF) go honestly unbounded instead of printing a discounted p-value.
  An unbounded set is reported as unbounded, not smoothed over: it is uninformative
  about size at this cluster count, and about whether there is an effect too, unless
  its accepted values are those outside a gap and zero lies in the gap, in which case
  the test rejects a zero effect while fixing neither sign nor size.
- **Estimator-specific small-sample artifacts.** Check whether the
  estimator's standard errors are known to misbehave at this N — for
  example, quantile-regression standard errors at small N — and substitute
  or supplement with resampling or exact methods where a validated
  implementation exists. Specifically: `statsmodels` `quantreg` SEs are
  sparsity-based and unreliable at small N under a saturated or
  near-degenerate design (they can come out *smaller* than OLS — a fake
  strengthening); for a median/L1 check, fit the full specification in a
  second toolchain (R `quantreg::rq`, using `method = "sfn"` for sparse
  fixed effects, or `fequantreg` / `qregpd`), or report `BLOCKED` if
  high-dimensional fixed effects cannot be absorbed in L1 — never
  FWL-partial by OLS before an L1 fit (the Frisch–Waugh–Lovell theorem
  holds for L2/OLS, not L1/quantile regression). Never quote a full-design
  quantile-reg t at small N without an independent-implementation check.
- **Deposited data without cluster identifiers.** When only unit- or
  cell-level observations are deposited without specimen, litter, or batch IDs,
  do not take unit-level SEs at face value: bound sensitivity by searching
  plausible contiguous or equal-size partitions over the unknown membership,
  and compute the exact randomization p-value floor implied by the caption's
  stated cluster counts.
- **Unclustered small-$n$ nonlinear fits.** Where small-$n$ curves or
  nonlinear parameters are fitted on unclustered points or time averages,
  replace asymptotic normal SEs and inconsistent delete-1 jackknifes (especially
  on non-smooth shares or thresholds) with profile-likelihood intervals and a
  parametric residual bootstrap rather than a cluster-inference ladder.

## Report back

Lead with what each check found and what it costs the claim, not a row for
every check. Still account for coverage: say what you ran, what was
`NOT_APPLICABLE` and why, and what was blocked (exact file, command, error). State every power and design-validity result as a finding under the module report's `## Findings`, the section the challenge packet is built from, whether or not the
result is a null — the equivalence interval of each load-bearing null,
with the MDE beside it as the design diagnostic, is the central input to
the informative-null decision, and it is this skill's job to compute it,
not `claims`' job to wish for it. List under `## Leads for later stages` only the checks a later stage must still run.
