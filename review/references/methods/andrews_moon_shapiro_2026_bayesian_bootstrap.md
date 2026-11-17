# The Bayesian bootstrap and the normal-approximation check — Andrews, Moon and Shapiro (2026); Andrews and Shapiro (2026)

Working distillation of two published papers, both audited against the
journal versions (PDFs not distributed with the skill):

- Isaiah Andrews, Sarah Moon and Jesse M. Shapiro, "In Praise of the
  Bayesian Bootstrap," *Journal of Economic Perspectives* 40(4), Fall
  2026, 137–158 (`Andrews_Moon_Shapiro_2026_BayesianBootstrap_JEP.pdf`).
  Cited below as **AMS**.
- Isaiah Andrews and Jesse M. Shapiro, "Communicating Scientific
  Uncertainty via Approximate Posteriors," *Econometrica* 94(3), May
  2026, 843–875 (`Andrews_Shapiro_2026_ApproximatePosteriors_Econometrica.pdf`).
  Cited below as **AS**. AS carries the theory; AMS is the practitioner
  version.

Use in this battery:

1. **The normal-approximation check** — whether a printed point estimate
   and standard error (or a delta-method or ±1.96·SE interval) describes
   the uncertainty in an object, read off a p-p plot against a bootstrap
   distribution (§§2–3).
2. **The dropped-observation audit** of an authors' resampling bootstrap
   — replicates in which a cell vanishes and the software silently zeroes
   or drops a coefficient (§4).
3. **What the check does not license** — it is not a frequentist test and
   does not replace the design-specific inference rules (§5).

## 1. The two bootstraps (AMS pp. 142–147)

- Any resampling bootstrap is a **weighted bootstrap**: draw a weight per
  unit, recompute the statistic on the reweighted sample, repeat
  (AMS p. 143; Exhibit 1, p. 145). The nonparametric bootstrap uses
  multinomial frequency weights, which are often **zero**.
- The **Bayesian bootstrap** (Rubin 1981) uses weights proportional to
  independent standard-exponential draws — strictly positive with
  probability one, so **no observation is ever dropped** (AMS p. 146–147).
  It is otherwise the same procedure and costs the same to run.
- Under the conditions that make bootstrap percentile intervals valid,
  the Bayesian bootstrap's are valid too; in AMS's turnout example both
  give [0.032, 0.064] for the treatment effect (AMS p. 149).
- Its distribution also approximates the posterior under a Dirichlet
  process prior with small concentration parameter (AMS p. 149; AS
  Lemma 2, pp. 860–861), or, more generally, the posterior of any prior
  that agrees with it on an underlying parameter satisfying a
  Bernstein–von Mises theorem (AS Lemma 3, p. 861). AS's results assume
  i.i.d. draws and a target θ = θ(P) identified from the data
  distribution (AS §5.2, pp. 859–860).
- The nonparametric bootstrap can stand in for the Bayesian one in that
  role under the same BvM conditions (AS Remark 2, p. 862). In AS's
  census, wherever both could be computed, they never rejected that the
  two gave the same distance to the normal (AS p. 864).

## 2. The signed Kolmogorov (SK) metric (AS §4, pp. 855–858)

**Definition** (AS Definition 1, p. 857). For two distributions on the
real line, d_SK = sup_t (F(t) − G(t))⁺ + sup_t (G(t) − F(t))⁺: the largest
vertical gap above the 45° line of the p-p plot plus the largest gap below
it. A one-signed gap of the same size scores the same as a Kolmogorov
distance, and gaps on both sides add.

**Why this metric.** Audience members have losses and prior density ratios
that are bounded and of bounded signed variation: single-peaked,
single-troughed or monotone in θ; repeated oscillation is ruled out (AS
§4.2, p. 856). For that class, the worst-case regret from treating the
normal report as the posterior is bounded above and below by multiples of
d_SK (AS Proposition 1, p. 855; Corollary 2, p. 858). **The lower bound
is the reviewer's reading:** if d_SK = τ and losses lie in [0, 1], some
agent with a loss in that class loses at least τ by trusting the normal
report (AS Corollary 3, p. 858). In AS's turnout example d_SK ≈ 0.052 for
the cost per vote: keeping the conventional report means accepting a 5.2
percentage-point higher chance of defeat for some campaign manager (AS
p. 858).

**No universal threshold.** τ is the value the analyst puts on keeping
the convention (AS Procedure 1, pp. 850–851). AMS call AS's 0.052 for
the cost per vote "large enough to be concerning" (AMS p. 152). The
census reports shares above 0.1 and 0.2 (§3). A review fixes and states
its τ before computing. The default in `code-and-data` is **0.1**, the
census's own cut-point: some agent relying on the printed SE loses at
least a tenth of the stakes. Even at 0.1 the flag fires on 72% of the
census's objects, and a lower τ on more, so the distance is a reported
fact about the printed SE, not by itself a finding against a claim. The
claim-bound test below carries the consequence.

**Claim bounds are tested directly, whatever the distance.** The turnout
example matters because a conclusion flips: the normal puts the cost per
vote below about $14, and the bootstrap's tail goes past it (§3). That
failure is visible only at the bound the claim uses. So every bound a
claim reads off the printed normal ("below $14", "excludes zero", "at
least X") is compared with the bootstrap's tail at the paper's interval
level: the bootstrap share beyond the bound against the tail the interval
allows (0.025 for a 95% interval). A bound that fails there is restated,
even when d̂_SK passes. A bound that holds there is not overturned by a
large d̂_SK alone. `scripts/sk_distance.py --claim below:14` runs the test
and calls a share within two Monte Carlo standard errors of the allowed
tail BORDERLINE.

**Estimating it from replicates.** With B sorted replicates r₍ᵢ₎ and the
normal CDF Φᵢ = Φ((r₍ᵢ₎ − θ̂)/ŝ), D⁺ = maxᵢ(i/B − Φᵢ), D⁻ = maxᵢ(Φᵢ −
(i−1)/B), d̂_SK = max(D⁺, 0) + max(D⁻, 0). The sum of the two maximal
distances is consistent in B (AS p. 864). The plug-in has Monte Carlo
noise, so AS's census plots carry a uniform 95% band for the empirical CDF
under the normal (AS Fig. 5 note, p. 865). The review calibrates the same
floor by drawing B values from N(θ̂, ŝ²) and computing d̂_SK, repeated (at
least 200 times); it reads d̂_SK only above that floor's 95th percentile.
The skill's `scripts/sk_distance.py` computes d̂_SK, the floor, the
quantiles and the split-half check, and returns a verdict. Its
`--floor-only` mode (400 draws, seed 1) puts the 95th-percentile floor at
0.058 for B = 1,000, above the example's 0.052, at 0.025 for B = 5,000 and
at 0.017 for B = 10,000. B ≥ 10,000 is therefore the minimum for a
review's own run.

**Which normal.** AS's main census analysis uses the reported point
estimate with the **bootstrap standard deviation**. Where a paper prints
a bootstrap interval instead, the variance is matched to the
2.5th–97.5th percentile range (AS p. 864; Supplemental Fig. 3). For a
review, the normal to test is the one the paper prints: its point
estimate and its printed SE (delta-method, analytic or bootstrap).

## 3. The census: how often the normal report fails (AS §6, pp. 863–864)

- Universe: AER 2021 articles that bootstrap a main object of interest
  (excluding methodological papers, p-value-only uses and
  appendix-only uses). Replicates were obtained for **81 objects across
  14 papers**; 1 paper was unrecoverable.
- Methods in use: 1 paper used the Bayesian bootstrap, 10 a nonparametric
  bootstrap (including block bootstraps), 3 a parametric bootstrap. All
  but one treat the data as i.i.d. across some unit (AS fn. 16, p. 864).
- **d̂_SK > 0.1 for 72% of objects; > 0.2 for 32%.** The distance can
  differ sharply between objects in the same paper (AS p. 864).
- Objects: technology parameters, structural welfare calculations,
  impulse responses, transformations of regression coefficients.

The reviewer's lesson: a bootstrapped object with a printed SE is not
thereby described by that SE, and nonlinear transformations are the
usual failures. AMS's turnout example is a ratio with an estimate in the
denominator, K/(β_T − β_C): the delta-method normal puts the cost per vote
below about $14, while the bootstrap's right tail goes past it (AMS
pp. 138–140). Its credible interval is [$6.59, $13.12], asymmetric about
the $8.78 point estimate (AMS Table 1, p. 153).

## 4. The dropped-observation pathology (AMS pp. 140–146)

- With person and time fixed effects, the leather-tanning premium is
  identified only by workers who switch into or out of that industry. A
  nonparametric replicate that draws none of them leaves the indicator
  collinear with the person effects; **the software drops it and records
  a coefficient of zero**, producing a second mode at zero in the
  replicate histogram (AMS pp. 141–142, Fig. 3). The Bayesian bootstrap's
  distribution has no such mode.
- The same mechanism removes small strata and rare cells: Angrist, Hull,
  Pathak and Walters (2017, appendix B.1) avoid the nonparametric
  bootstrap because "small lottery strata" would occasionally be dropped
  (AMS pp. 145–146).
- **Reviewer arithmetic.** Under observation-level resampling each
  observation is absent from a replicate with probability (1 − 1/n)ⁿ ≈
  e⁻¹. A cell identified by m observations therefore vanishes in about
  e⁻ᵐ of replicates: about 5% at m = 3 and 0.7% at m = 5. Under cluster
  resampling, m counts clusters, not observations.
- **Enough replicates** (AMS p. 150): split the replicates in half; if the
  conclusions from the halves differ substantively, B is too small.
  Formal rules: Hall (1986); Andrews and Buchinsky (2000).

## 5. What the check does not license

- **Not a frequentist test.** AS's approach "neither aims for, nor
  achieves, frequentist guarantees such as size control" (AS
  pp. 845–846). For describing the sampling distribution, the
  nonparametric bootstrap is more accurate than the Bayesian one (AS
  fn. 4, p. 846, citing Singh 1981 and Weng 1989). Where the normal
  approximation fails, bootstrap intervals may fail to cover too (AMS
  p. 154).
- **What it does establish.** A large d̂_SK means the printed SE
  misdescribes the uncertainty and some decision-maker relying on it is
  materially worse off (§2). A claim is restated when its own bound fails
  against the bootstrap tail (§2), not on the distance alone. Restating
  does not certify the bootstrap quantiles as a valid confidence
  interval.
- **Frequentist repairs are design-specific** (AMS p. 154): weak
  instruments, parameters near a boundary, matching estimators, highly
  nonlinear parameters, directionally differentiable parameters, heavy
  tails, subsampling, high-dimensional multiplier bootstraps. In a
  review they route to the design's module (weak IV to `iv-diagnostics`,
  few clusters to `small-n-diagnostics`).
- **Dependence** (AMS pp. 154–156). For clustered data draw one weight
  per cluster. For multiway clustering use the product of the cluster
  weights (Sanders 2025; the nonparametric analogue is the pigeonhole
  bootstrap). Time-series and spatial dependence without natural
  clusters need block, residual, wild or parametric bootstraps, which
  have no Bayesian interpretation. A cluster-weighted Bayesian bootstrap
  is a pairs-cluster scheme: with few or unequal clusters the
  few-cluster rules govern inference (`hansen_2026_jackknife_se.md`: the
  pairs-cluster bootstrap undercovers in DiD designs much as CV1 does).
- **Statistical uncertainty only** (AMS p. 156). The bootstrap says
  nothing about whether the estimand is causal.

## 6. Implementation

- **Stata 19+** (behaviour checked in StataNow 19.5):
  `bayesboot _b, reps(10000) rseed(#) [id(clustervar)]: regress …`.
  `bayesboot` runs `rwgen bayes` and passes the draws to `bootstrap` as
  **importance weights**, so the command must accept `iweight`s.
  `regress` does; **`areg` and `xtreg, fe` refuse `iweight`s**, every
  replicate fails, and `bayesboot` reports no results. `bayesboot` has no
  `cluster()` or `strata()` option; `id(clustervar)` makes every row
  sharing the id one observation, so the weight is constant within the
  cluster. That is the cluster Bayesian bootstrap. For fixed-effects
  commands, generate the weights with `rwgen bayes w, reps(B)
  id(clustervar) rseed(#)` and loop over `w1 … wB` as `aweight`s (`areg`
  and `xtreg, fe` accept them; `xtreg, fe` requires them constant within
  panel; `reghdfe` documents `aweight`s). Worked code:
  `../software-examples.md`. Under `iweight`s `regress` prints N = 0 and missing
  degrees of freedom because the weights sum to one. Read the replicate
  coefficients, never the per-replicate SEs.
- **R / Python:** draw `w <- rexp(G)` per cluster, expand it to rows, and
  pass it as the estimator's weights (`fixest::feols(..., weights = ~w)`);
  any weighted estimator works (AMS Exhibit 1, p. 145). AS's Python
  package and web app, BootstrapReport (AS p. 845), compute the p-p plot
  and d_SK from a point estimate, SE and replicates.
- A nonparametric replicate that cannot be computed shows in Stata as an
  `x` in the dots and as `e(N_misreps)`. A dropped coefficient is
  recorded as 0 and shows only in the saved replicates (`saving()`):
  tabulate exact zeros and look for a second mode.

## Reviewer checklist

- Every nonlinear headline object with a printed normal-type SE or
  interval (ratios with an estimate in the denominator, cost-per-unit,
  coefficient ratios, exp(b) − 1, NPV, welfare, multipliers, impulse
  responses) and every object the authors bootstrapped: Bayesian
  bootstrap at the paper's resampling level, p-p plot against
  N(printed θ̂, printed SE²), d̂_SK beside its Monte Carlo floor.
- d̂_SK above τ (default 0.1) and above the floor → the printed SE
  misdescribes the object; report the bootstrap quantiles beside it.
- Every bound a claim reads off the printed normal → test it against the
  bootstrap tail at the paper's interval level, whatever d̂_SK is; a bound
  that fails is restated with the bootstrap quantiles.
- Authors' resampling bootstrap with fixed effects, rare cells or small
  strata → count failed replicates and exact-zero coefficients, compute
  e⁻ᵐ for the thinnest identifying cell, rerun with the Bayesian
  bootstrap, report both.
- Never cite a Bayesian-bootstrap interval as a confidence interval with
  guaranteed coverage, and never let it override the few-cluster,
  weak-IV or boundary rules.
