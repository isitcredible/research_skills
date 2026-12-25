---
name: did-event-study-diagnostics
description: >-
  Diagnostics for difference-in-differences and event-study designs:
  treatment-timing inventory, estimator validity under heterogeneous
  effects, pre-period paths, anticipation, alternative comparison groups,
  and terminal-period sensitivity. Invoke from `code-and-data` whenever a
  target result compares units across treatment timing.
---

# DiD and event-study diagnostics

Interrogate the estimator, the comparison group, and the timing structure
each on its own terms. A two-way fixed-effects regression on staggered
adoption can put negative weights on some treatment effects, and where
effects differ across cohorts or over time it then averages them into a
number that represents no group's experience — so "parallel trends look
fine" plus a TWFE coefficient is not yet a validated design.

Trigger: any target result identified off treatment timing across units.
`NOT_APPLICABLE` when there is no adoption event or timing variation.

Method crib (source-audited):
`../../references/methods/did_event_study_guide.md` — estimand
decomposition, pre-test power, HonestDiD bounds, Conley–Taber routing.
`../../references/methods/schmidheiny_siegloch_2023_event_studies.md` —
endpoint binning is the identifying restriction when there are no
never-treated units; an unbinned saturated event study is underidentified
and "we bin at ±k" is an assumption to defend (are effects flat beyond
k?), not a footnote. Event-study and distributed-lag parameterizations
are numerically identical under correct reparametrization.
`../../references/methods/callaway_goodmanbacon_santanna_2024_continuous_did.md` —
continuous/dose treatments: even with two periods a TWFE dose coefficient
suffers from "at least one of three problems: negative weights, selection
bias, or non-intuitive weighting" (negative weights in its level-effect
decompositions), and the dose-response gradient mixes effect with
selection into dose — a dose gradient is not causal evidence by itself.
`../../references/methods/olden_moen_2022_triple_difference.md` (interim)
— DDD needs one parallel-trend assumption, not two, but only because
equal biases cancel across the third margin; the cancellation is an
assumption to defend, not a free robustness argument.

## Core checks

- **Adoption and timing inventory.** Which units adopt, when, whether
  adoption is staggered, whether treatment is absorbing or units switch
  out (reversible treatment invalidates the standard event-study estimators
  differently — it routes to dCDH's DID_M, which separates joiners from
  leavers), and whether any units are always- or never-treated.
  This inventory decides which estimators are valid; do it first. Count
  always/never-treated from the estimation sample itself (`frac_treated =
  mean(treat)` by unit on the exact regression frame) — not from the paper's
  text or a prior memo. Units that enter the panel already treated are
  always-treated. Establish why from the adoption dates: either the panel
  opens after early adoption (those units add no identifying variation, so
  check whether they serve as controls), or the treatment is a standing
  classification and not a discrete intervention. Report which.
- **Treatment intensity and third-margin variants.** If the treatment is
  continuous or multi-valued (dose, exposure, spending level), the binary
  toolkit does not carry over: even in two periods the TWFE dose
  coefficient carries at least one of negative weights (level-effect
  readings), selection bias (cross-dose readings), or non-intuitive
  weighting, and comparing ATT across doses
  mixes effect with selection into dose — route to the CGBS estimators or
  a defensible discretization, and demand the stronger assumption that
  handles selection into dose. For a staggered dose, the event-study ATT
  averaged over doses, or within a dose band, needs only ordinary parallel
  trends and is estimated with the binary staggered estimators (zero-dose
  units as never-treated, the sample cut to the band; CGBS 2024 AEA P&P,
  Thm 1); dose-response and causal-response claims still need the stronger
  assumption. If the design is triple-difference
  (group × post × eligibility margin), name the single load-bearing
  parallel-trend assumption and check the bias-cancellation condition —
  equal bias across the third margin — rather than accepting "three
  differences so it's robust"; heterogeneous selection across the margin
  kills the cancellation. And for any event-study figure without a
  never-treated group, ask what endpoint-binning normalization identifies
  the path and whether the plotted coefficients include the binned
  endpoints or suppress them.
- **Estimator validity under heterogeneous effects.** With staggered
  adoption and effects that vary by cohort or over time, re-estimate with an
  estimator robust to that heterogeneity and compare it with the TWFE
  number. First name the claimed estimand and its aggregation — overall ATT,
  event-time path, or cohort×time grid — because Callaway–Sant'Anna,
  Sun–Abraham, imputation, and stacked estimators embed different
  control-group defaults and different aggregations; "the robust number" is
  not one number. State which identifying assumption the chosen estimator
  adds (no-anticipation, conditional vs unconditional parallel trends) and
  which control-group convention it defaults to. Then test the gap between
  the TWFE coefficient and the robust estimate directly: both on the same
  cluster resamples, or stacked, for the same aggregation, sample, and
  comparison group, with the gap's own interval (Rule 8). Whether the
  published coefficient lies inside the robust estimate's confidence
  interval decides nothing in either direction, because the two are computed
  on the same data: a narrow robust interval can exclude a number that
  differs immaterially, and a wide one can cover a badly weighted number. A
  change of sign between two imprecise estimates near zero, or a change of
  significance, decides nothing either. Read the gap beside the
  decomposition:
  - *Weights material and gap material.* Negative-weighted or forbidden
    comparisons carry a material share of the estimate, and the gap is
    material and distinguishable from zero. Record in the published
    coefficient's `results.csv` row's `notes` that it does not estimate the
    average effect the paper names (the forbidden comparisons, the weight
    they carry, and the gap with its interval), and grade the claim on the
    robust estimate. A gap of this kind is a finding about the published
    estimate.
  - *Gap material, weights not.* The forbidden comparisons carry little
    weight, so they do not explain the gap. Look for another cause (the
    comparison group, the sample, covariates, period weights) and report the
    gap without blaming the weighting.
  - *Gap imprecise.* The gap's interval includes both no gap and one that
    would matter. Say that the data cannot show whether the weighting
    matters, and report both estimates.
  - *Gap immaterial.* The gap's interval excludes any gap that would matter.
    The weighting does not change the answer for this claim, however large
    the forbidden-comparison share, and the published coefficient stands for
    the estimand named.

  Do not mark the published coefficient `validity = invalid` on the weights
  alone, nor on a change of sign or significance. Under parallel trends the
  TWFE coefficient is a weighted sum of the cohort-and-period effects, and it
  is a consistent estimate of the effect when effects are homogeneous,
  whatever the signs of the weights. The fault, where there is one, is that
  it estimates a different weighted sum from the one the paper names, and
  that is shown by the gap, not by the weights.
- **Event-time coefficient path with uncertainty — and its power.** Every
  event-time coefficient, not a pooled post dummy (endpoint bins stay, with their
  normalization defended as above). Pre-period coefficients test the design;
  post-period dynamics test the story's timing. Two readings:
  (a) read the pre-period coefficients against their base period. Under a
  universal base (one omitted reference period; `csdid` ≥ 2.0 default
  `base_period(universal)`, `csdid` 1.8x `long2`, R `did`
  `base_period = "universal"`), a common non-zero offset is a
  step at the reference period — anticipation or a violation, not a pass;
  test the *slope* (last 2–3 pre-period coefficients equal to each other,
  or a linear pre-trend) and the step against the reference period
  separately. Under a varying base (the `csdid` 1.8x / R `did` default;
  `base_period(varying)` in `csdid` ≥ 2.0), each
  pre-period coefficient is a one-period change, so a common non-zero
  offset is a linear trend: test the coefficients' equality to zero —
  equality to each other passes a trend; (b) when the published "post"
  indicator pools three or more treated dates into one dummy, the averaged coefficient can be
  carried entirely by the latest date — read the post-period event-study
  coefficients individually; a flat-then-terminal-spike path is also what a
  late cross-sectional correlation averaged into a long-window DiD looks
  like.
  Then grade the pre-trend read honestly — a non-rejection is NOT
  validation: (i) report what violations the pre-test could detect — the
  Roth (2022, AER:I) pre-test power analysis at the observed coefficient
  covariance (`pretrends`), since a flat path consistent with violations
  large enough to generate the post effect is uninformative; (ii) report the
  HonestDiD sensitivity — the breakdown M̄/Δ (Rambachan–Roth 2023) at which
  the headline conclusion flips — as the quantified version of "how much
  trend violation does this survive". **When feeding `csdid` or R `did` into
  HonestDiD, pass an explicit universal base period** (`csdid …, base_period(universal)`
  on `csdid` ≥ 2.0, `long2` on 1.8x; R `did::att_gt(..., base_period = "universal")`):
  running `honestdid` on a varying base executes without error on period-to-period
  first differences rather than cumulative deviations from the reference period
  (and on `csdid` 1.8x, `long` reverses pre-period signs). In Stata
  `honestdid`, `pre()` and `post()` take positive vector positions in `e(b)`
  (read from `matrix list e(b)` after `estat event, post` on `csdid` ≥ 2.0,
  skipping the zero `Tm1` reference column that v2.0+ places in `e(b)`), never
  negative event times (`pre(-4/-1)`). `check_inference.py` F11 enforces both; (iii) read the
  path under the paper's
  transform AND under the claim's required scale — parallel trends in levels
  does not imply parallel trends in logs/asinh (Roth–Sant'Anna 2023), so a
  claim needing log-PT is not cleared by a flat levels path; (iv) read it
  under the paper's conditioning set — a path computed without the
  time-varying controls is a different object than the headline's
  identifying assumption.
- **Placebo cutoff inside the pre-period.** When the panel has more than
  two pre-treatment dates, re-run the exact headline spec on the
  pre-period-only sample with the treatment cutoff reassigned to a date
  inside it (mid-pre-period, not on the eve of real treatment; truncate
  year-interacted controls to in-sample years). A placebo "effect"
  comparable in sign, magnitude, and significance shows that a pre-existing
  difference or a change in sample composition could account for an effect
  of the headline's size. It does not show that the treatment did nothing.
  The converse is as limited: a null placebo clears the design only as far
  as its interval excludes effects of the headline's size. Either way it is
  a single-number result directly comparable to the printed headline.
- **Anticipation — with a differential diagnosis.** Effects that begin
  before treatment are a design problem, not an early success — but name
  which problem: anticipation proper (an "effect of announcement" estimand
  — legitimate if claimed, tested by shifting the event window), an
  Ashenfelter dip (selection into treatment on a transitory shock, which
  biases the post-treatment estimate in the direction of the recovery:
  upward after a downward dip, downward after a spike), a mis-coded
  adoption date, or a
  genuine trend failure. They carry different verdicts.
- **Alternative comparison groups.** Re-estimate against never-treated,
  not-yet-treated, and any natural regional comparison; the choice of
  comparison should not carry the result silently. Not-yet-treated controls
  are clean only within pre-adoption windows under no-anticipation — run
  them through the clean-control machinery (Callaway–Sant'Anna / stacked
  specifications), not a second TWFE.
- **Cluster level aligned with treatment assignment**, with the cluster
  counts reported — treated and control clusters separately. G=50 states
  with 3 treated states is a 3-cluster design for the coefficient's
  asymptotics: clustered SEs read against t(G−1), CV3 among them, and the
  wild bootstrap do not fix it; hand the case to `small-n-diagnostics`.
  With three or more treated states and assignment that was not random,
  Rule 9 gives the decision to CV3 read with Hansen's adjusted interval or
  Bell–McCaffrey degrees of freedom (below), and Conley–Taber /
  assignment-permutation inference is one reading beside it: that inference
  assumes treated and control clusters are exchangeable, and rejects far
  too often or too seldom where their variances differ. Where assignment
  was random and few states are treated, randomization inference decides.
  With one or two treated states the adjusted interval
  excludes almost nothing, and Rule 9 lets permutation inference decide
  where there is a case for exchangeability (with the heteroskedasticity
  adjustment where the clusters differ in size), with the assumption
  stated. Only where no method's assumptions can be defended is the
  inference uninformative. Report the partial-leverage effective count G*
  beside the nominal counts where leverages are unequal — the nominal G is
  the wrong object when one treated state carries the weight. With enough
  clusters to cluster at all, CV1 intervals still undercover when treated
  and control counts are unequal or effects are heterogeneous, and more
  control clusters make it worse (Hansen 2025, JAE, cribbed under "DiD
  application" in `../../references/methods/hansen_2026_jackknife_se.md`:
  worst-case coverage 61% in the baseline design, 36% with unequal
  treated-cluster sizes; the wild bootstrap fails under large
  heterogeneity). Report the jackknife (CV3) SE with Hansen's adjusted
  interval, θ̂ ± (t_K quantile / a)·ŝ_jack with K and a from the
  Bell–McCaffrey reference model, or the Bell–McCaffrey interval, beside the
  paper's (`../../references/designs/few-clusters.md`, recipe 2).
- **Collapse test on the point estimate.** The cluster-level check fixes
  precision only. Where the treatment or a key regressor is constant within a
  coarser unit than the analysis rows, also collapse to the genuine units and
  report the coefficient before and after, not just whether the interval
  widens. Name the mode: for genuine rows, the collapse that keeps the
  original weights should reproduce the coefficient, and an equal-weight
  collapse is a sensitivity with a different estimand; for imputed values,
  drop-to-source is the correction. See
  `../../references/designs/few-clusters.md`, "Collapse-test record".
- **Terminal-period sensitivity.** Drop the last period or two; results
  that live in the terminal periods deserve to say so.
- **Source accounting across cohorts, periods, and chain links.** Alongside the
  event-time path and staggered-weight decompositions, decompose residual
  identifying variance ($\sum w_i \tilde{x}_i^2$) and covariance contributions
  ($\sum w_i \tilde{x}_i \tilde{y}_i$) across cohorts, periods, or natural unit
  groups (`../../scripts/source_accounting.py`, separating within-group from
  between-group when group fixed effects are absent and flagging opposite-sign
  cancellation). Whenever the paper estimates separate mechanism ($X \to M$)
  and headline ($X \to Y$) regressions, compare their cohort, period, and group
  share profiles side by side to check whether the same cohorts and periods
  carry both links; follow up stark divergences with a direct difference test
  (Rule 8), and test composition/coverage sensitivity where a load-bearing
  variable is sampled, linked, or composite (log runs in `battery-manifest.csv`
  and `results.csv`).

## Conditional checks

- **Heterogeneous-effect decomposition** — when adoption is staggered:
  decompose the TWFE estimate into its 2×2 comparison components
  (`bacondecomp`; those weights are non-negative) and report the
  forbidden-comparison share; report negative weights on cell-level ATTs
  from `twowayfeweights` (dCDH).
- **Balanced-panel check** — when composition changes over event time:
  re-estimate on the balanced panel to separate composition from dynamics.
- **Spillover checks** — when untreated units may be exposed through
  markets, borders, or networks: an exposed control group biases the
  comparison toward or away from the finding, and the direction is
  knowable.
- **Coincident differential shock.** Trajectory matching — parallel-trends
  tests, SDID weights, in-time placebos — neutralises a *pre-existing
  differential trend* with a pre-period footprint. It does NOT neutralise a
  shock that lands at the same time as the treatment and is correlated with
  treatment status: that shock has no pre-period signature, and flat
  pre-trends are fully consistent with it. When treatment timing coincides
  with a macro shock, ask whether the confound is a trend (matchable) or a
  coincident differential shock (not), whether treatment correlates with
  exposure to the shock, and whether shock controls enter the *preferred*
  estimator.
- **No-event negative-control treatment** — for exposure×post designs
  (suitability, endowment, exposure interacted with post): take a
  same-family variable that had no treatment/introduction event at the
  cutoff (another suitability or endowment variable), which is cleaner than
  a substitute *treated* variable, whose loading is ambiguous. Enter
  placebo × post **beside** treatment × post. If the placebo loads there,
  or the treatment's coefficient falls by a material and distinguishable
  amount (Rule 8), the design may be capturing the family gradient and not
  the event. Draw no conclusion from the placebo entered alone in the
  treatment's place: a same-family variable is chosen because it resembles
  the treatment, so it is correlated with it, and entered alone it picks up
  the true effect through that correlation and loads even when the design
  is valid. Report the correlation between the two (after the design's
  fixed effects and controls). Where they are too collinear to separate,
  say so: the check is then uninformative in both directions. A placebo that does not load beside the treatment
  supports the design only as far as its interval excludes a loading of the
  headline's size. Where the paper already controls for the placebo
  variable, the side-by-side regression is the paper's own: read the
  placebo's coefficient in it. Loadings on both variables may mean two
  effects and not that the treatment label is arbitrary; the second
  reading needs the placebo to have had no event of its own, which is
  argued from the history. Report which outcomes the placebo does and does
  not touch; it may bear on one and not another.

## Report back

Lead with what each check found and what it costs the claim, not a row for
every check. Still account for coverage: say what you ran, what was
`NOT_APPLICABLE` and why, and what was blocked (exact file, command, error). State pre-trend violations, anticipation, and comparison-group fragility as findings under the module report's `## Findings`, the section the challenge packet is built from —
the timing path is also the mechanism's timeline, and a mismatch between
them is story evidence. List under `## Leads for later stages` only the checks a later stage must still run.
