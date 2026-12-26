---
name: iv-diagnostics
description: >-
  Diagnostics for instrumented specifications: first-stage strength at the
  design's inference level, reduced form, weak-instrument-robust inference,
  exclusion threats, and omitted-variable-bias sensitivity on the exclusion
  restriction. Invoke from `code-and-data` whenever any target
  specification uses an instrument. Strength is not exogeneity.
---

# IV diagnostics

Test the two claims an instrument makes — strength and exclusion — as
separate claims. Papers lead with the first-stage F because it is easy to
make large, but IV identification stands or falls on the exclusion
restriction, and exclusion needs its own evidence: a large first-stage
statistic proves nothing about it.

Trigger: any instrumented specification among the target results. If no
target specification is instrumented, this skill is `NOT_APPLICABLE` — do
not run IV diagnostics on an OLS paper to fill a checklist.

## Core checks — run for every instrumented target

- **First stage**, with inference at the level the instrument actually
  varies. An instrument that varies at the region level clustered at the
  unit level has an overstated first stage; report the cluster count at the
  instrument-variation level — nominal G AND the partial-leverage
  effective count G* (`../../references/methods/mackinnon_nielsen_webb_2023_few_clusters.md`),
  since leverage imbalance is what the F counts wrong.
- **Collapse the instrument to its genuine values** (the point estimate, not
  just the cluster count). Clustering at the instrument-variation level
  repairs the first-stage's precision and leaves the estimate untouched.
  Where the instrument is donor-substituted, interpolated, or otherwise
  constant within a coarser unit, drop-to-source (or average genuine
  replicates) and re-read the first-stage F and the 2SLS coefficient.
  Compare the collapsed F with the original F *clustered at the
  instrument's level*, never with the unclustered one: averaging rows to
  the assigned unit lowers an unclustered F mechanically, and where the
  clustered F was already low nothing has been lost by collapsing. A fall
  between those two after dropping imputed rows is lost identification,
  and the estimate then bends towards OLS under the weak instrument. A fall
  after equal-weight averaging of genuine rows reflects a change of
  weights. An F that was high and stays high shows no problem. See
  `../../references/designs/few-clusters.md`, "Collapse-test record".
- **The IV-precision sanity check.** The analogous-OLS comparison is a
  free diagnostic: with homoskedastic SEs on the same sample, 2SLS cannot
  beat OLS on precision, so a 2SLS standard error *below* the comparable
  OLS SE under clustering suggests the clustered variance collapsing under
  leverage (a dominant cluster's residuals set the whole CV1 meat) rather
  than extra precision. Robust/clustered SEs carry no such ordering, so it
  is a tell, not proof: re-read both SEs under CV3/jackknife first, and
  escalate if the ordering survives only under CV1; do not let the table read
  "IV is more precise than OLS" (see the few-clusters crib's Hansen
  2026 section).
- **Reduced form.** The outcome regressed on the instrument directly. If the
  reduced form is fragile, the IV estimate is fragile no matter what the
  two-stage output says. And probe confounding on the *reduced form*, not
  the structural equation: the exclusion restriction is about the
  instrument, so "is the IV confounded by X" is tested as instrument→outcome
  with X controlled — not endogenous→outcome.
- **Weak-instrument-robust inference** — an Anderson–Rubin confidence set or
  equivalent, reported beside the conventional interval. For any instrumented
  estimate the robust set is the one that decides (`../../SKILL.md` Rule 9):
  it is valid whatever the strength of the first stage, and the 2SLS
  t-interval is not.
  - *Reading the set.* If the robust set is unbounded or much wider, that is
    the finding. An unbounded set can still reject zero: where the accepted
    values are those outside a gap, check whether zero lies in the gap, and if
    it does, report that the test rejects a zero effect while fixing neither
    sign nor size.
  - *Under a weak first stage* (MOP effective F below its critical value, or
    below the claim-matched threshold in the weak-IV guides crib, whichever
    the claim needs) the 2SLS point and t-interval are unstable under trivial
    spec changes: say what "the IV does" from the AR/tF set, and quote a 2SLS
    point only from a column that reproduces exactly.
  - *When clusters are few or unequal in leverage,* report the first-stage F
    under **both** the CV1 the paper prints and the CV3/jackknife variance
    the leverage warrants — the same instrument can read F ≈ 2,400 on CV1 and
    F ≈ 26 on CV3, and the honest number is the second. Then pair the AR set
    with a tF/VtF set: critical values are a function of the first-stage F̂
    and, for VtF, the null-imposed residual correlation r̂ — computed on
    cluster-robust inputs (CV3 SEs and a cluster-consistent first-stage F);
    see `../../references/methods/mackinnon_nielsen_webb_2023_few_clusters.md`
    — the AR set inherits the cluster asymptotics that G* measures. When
    clusters or shocks are few or unequal, the **null-imposed AR set**
    (WCR-S `boottest …, ar jk` or delete-one-cluster/shock jackknife AR)
    decides (`../../SKILL.md` Rule 9), with the jackknife VtF set reported
    beside it as a companion.
- **VtF on jackknife inputs — companion check, and not what `vtf` does.**
  Lee et al.'s `vtf95.mmat` critical values are derived under large-$G$
  normal asymptotics ($1.96^2 = 3.84$), so at small $G$ they are
  anti-conservative (e.g., at $G = 10$, $t_{9,0.975}^2 = 5.12$, where
  CV3-AR is properly unbounded for $\hat{F}_{\text{jack}} = 4.5$ while
  `vtf95.mmat` returns a bounded set). Report the jackknife VtF set beside
  the deciding null-imposed AR set for single-instrument designs where
  clusters or shocks are few or unequal: compute $(\hat{\pi}, \hat{\gamma})$
  from the same leave-out fits as CV3 (and, for shift-share, from the
  delete-one-shock fits), $\hat{F} = \hat{\gamma}^2/\hat{V}_{\gamma\gamma}$
  and $\hat{r}(b_0)$ from that matrix, and invert over $b_0$. Stata's
  `vtf.ado` takes only `robust` or `cluster()` and returns the CR1/HC1 set
  (run it only as a companion row tagged `VtF-CR1-robustness`). With
  jackknife $\hat{F} \le 3.84$ the VtF set is unbounded; report it so.
  `check_inference.py` F6/F7 require either a null-imposed jackknife/WCR-S
  AR set or a jackknife VtF set (or `VtF-jackknife: not applicable — <reason>`
  where neither applies, such as large-$N$ unclustered or multi-instrument
  models where standard AR/CLR decides).
- **Null-imposed Anderson–Rubin sets (`boottest` ≥ 4.5.4 or manual grid).**
  Require Stata `boottest` ≥ 4.5.4 (`which boottest`): from v4.5.4 onward,
  `boottest …, ar jk` imposes the null in the AR auxiliary regression and
  matches MNW's WCR-S at all nulls and for inverted AR confidence sets
  (`boottest …, ar` without `jk` runs null-imposed WCR-C and is a companion
  row tagged `WCR-C-robustness`; `ar nonull` runs unrestricted WCU and is
  never primary, enforced by `check_inference.py` F1). When `boottest` refuses
  the estimator (for example, multiple or interacted absorbed FEs after
  `ivreghdfe`), when computing a delete-one-cluster / delete-one-shock
  jackknife AR set, or on environments stuck on `boottest` ≤ 4.5.3 (where
  `ar` ran an unrestricted DGP and `jk` was WCR-S only at zero), build the
  AR set by hand: for each candidate `b₀` on a wide grid, form the transformed
  outcome `y_b0 = y − b₀ · endog`, regress `y_b0` on the instrument(s) and
  exogenous controls (re-absorbing fixed effects), test the instrument
  coefficient(s) against `0` with `boottest …, jk` (with `noci` +
  `assert !missing(r(p))` on ≤ 4.5.3) or with the cluster/shock jackknife F,
  and bisect the grid crossings.
- **Weak-IV statistic matched to the VCE.** Under clustered or robust errors
  judge strength by the Montiel Olea–Pflueger effective F (`check_inference.py`
  F13 requires every `iv-diagnostics` report to state the MOP effective F or
  `Effective-F: not applicable — <reason>`). Just-identified with one
  endogenous regressor, `F_eff` equals the robust first-stage F and the
  Kleibergen–Paap rk Wald F (`e(widstat)` under `robust`/`cluster()`) and may
  be read against Stock–Yogo t-size critical values (Andrews–Stock–Sun 2019,
  pp. 738–739) — but a 16.38 pretest certifies only an 85% interval (Lee et
  al. 2022), so the inference itself comes from tF/VtF or AR. Overidentified,
  use MOP's bias-based critical values (τ = 10%: up to 23.1); KP is then a
  different statistic and neither table fits it.
  Cragg–Donald (`e(cdid)`, or `e(widstat)` without `robust`/`cluster()`) is
  the i.i.d.-error statistic and is never quoted as the first-stage F of a
  clustered or robust model; a paper's printed F that matches Cragg–Donald
  while the second stage is clustered is itself a finding. When Stata's
  `weakivtest` fails or refuses an `ivreghdfe` / multi-way-FE fit (because
  `weakivtest` rejects absorbed FEs or `ivreghdfe` post-estimation), never
  log MOP effective F as "unavailable in the tools used": either partial out
  the exogenous controls and absorbed FEs from `y`, `endog`, and `Z` via
  `reghdfe …, absorb(…) resid` and run `ivreg2` + `weakivtest` on the
  residualised variables, or compute `F_eff = π̂' Q̂_ZZ π̂ / tr(Σ̂_ππ Q̂_ZZ)`
  directly from the first-stage regression of the endogenous variable on the
  excluded instruments under the design's VCE (MOP 2013 eq. 3; for a single
  instrument this is the robust/clustered Kleibergen–Paap first-stage F).
  The source-audited cribs for this row:
  `../../references/methods/stock_yogo_2002_weak_instruments.md` (i.i.d.-error
  bias and size critical values, and why "F > 10" is a one-cell folklore
  rule) and `../../references/methods/montiel_olea_pflueger_2013_weak_iv.md`
  (the effective-F test under robust/clustered/HAC errors — the version
  that applies when the second stage isn't i.i.d.). The survey-level crib
  `../../references/methods/weak_iv_guides_andrews_stock_sun_keane_neal.md`
  adds the claim-matched thresholds (F ≥ 50 for "2SLS beats OLS" in the
  archetype, F > 104.7 for exact 5% t-test size) and the
  contaminated-subsample warning: 2SLS SEs run artificially small precisely
  where the estimate is most OLS-contaminated, so an IV estimate near the
  OLS point estimate with a smaller SE is the signature of that failure
  mode, not precision. Same crib: Anderson–Rubin (or CLR) in lieu of the
  t-test even at strong first stages — t/Wald IV output alone is a gap
  whatever F says.
- **Sensitivity to plausible controls.** Add the controls the exclusion
  story implies should be innocuous, and judge the movement on the reduced
  form, by its own paired interval (Rule 8). A reduced form that moves
  materially and distinguishably under such a control is evidence that the
  instrument reaches the outcome through what the control measures.
  Movement in the 2SLS point alone is not: the ratio moves erratically
  whenever the first stage weakens, and it also moves when the control
  changes who the compliers are. The sharp version: when the paper
  controls a continuous confounder with coarse bins, re-run varying only
  that control to finer bins or continuous, and report the first stage, the
  reduced form, and the weak-instrument-robust set under the finer control.
  A reduced form that moves materially and distinguishably is evidence that
  the coarse control left confounding. If only the first-stage F has
  collapsed, the instrument's usable variation lay within the confounder's
  bins: the finding is lost identification, and movement in the 2SLS point
  shows nothing about exclusion. An estimate that stays put inside a wider
  robust set has not been shown to move, nor shown to be stable: a wider
  set is not by itself a case, and the case is read from the interval of
  the movement
  (`../../references/construction-validity.md`).
- **A rebuilt variable in an instrumented regression.** Where the review
  rebuilds a constructed variable the regression uses (a recoded treatment
  series, another deflator), record two rows: the variable itself, as a
  measurement (before/after change, `../measurement-diagnostics/SKILL.md`), and the
  regression run on it (paired-difference movement, Rule 8). Test the movement in each
  regression the variable enters. A rebuilt treatment does not enter the
  reduced form, which therefore cannot move and would record every recoding
  as stable: test the movement in the first stage, where what matters is the
  change in its coefficient that would move the ratio by the amount that
  matters to the claim, and recompute the weak-instrument-robust set on the
  rebuilt series. A rebuilt outcome enters the reduced form only, and a
  rebuilt instrument enters both the reduced form and the first stage.
- **Instrument validity has a test where it applies — run it, don't assume
  exclusion.** For a binary treatment with a discrete instrument
  (randomized-encouragement designs are the canonical case), the LATE
  identifying assumptions have testable implications: the implied complier
  outcome densities must be nonnegative, and Kitagawa's variance-weighted
  KS statistic tests this with a single instrument — no overidentifying
  restriction needed, so it works exactly where Sargan/Hansen is vacuous.
  A rejection means at least one of the identifying assumptions fails:
  exclusion, monotonicity, or the instrument not being as good as randomly
  assigned; the test does not say which. A non-rejection does not validate
  the instrument, because the implication tested is necessary and not
  sufficient. A paper that asserts "the instrument is plausibly exogenous"
  where this test applies and does not run it has an unchecked assumption.
  Crib:
  `../../references/methods/kitagawa_2015_instrument_validity.md` (scope:
  binary treatment, discrete instrument; Huber–Mellace and Mourifié–Wan
  are alternative tests for the same binary/discrete case, Mourifié–Wan
  with covariates — for a continuous instrument, state the gap).
- **A constructed treatment may BE the instrument.** When the treatment
  variable was built using the instrument (or geography collinear with it —
  e.g. treatment attributed by where the instrument is measured), the first
  stage is mechanical and the just-identified 2SLS is circular: it keeps
  only the instrument-projected component and identifies the instrument's
  effect relabelled, not the treatment's. Test the conjecture, don't assert
  it — the RF/FS decomposition: re-estimate dropping the leverage units and
  report β beside its first-stage (instrument→treatment, where construction
  enters) and reduced-form (instrument→outcome, construction-free)
  components. A collapse running through the RF is a geography/
  external-validity finding; through the FS, a construction artifact.
- **Leave-group-out first stages.** Where the instrument's variation has
  natural groups (regions, cohorts, industries), re-estimate leaving each
  out; an instrument whose strength lives in one group is a different design
  from the one described.
- **Within-estimator source accounting (FS vs RF) and composition sensitivity.**
  Decompose both the first-stage numerator ($\sum w_i \tilde{z}_i \tilde{d}_i$)
  and the reduced-form numerator ($\sum w_i \tilde{z}_i \tilde{y}_i$) across
  natural groups (regions, cohorts, sites, or strata) after partialling out the
  paper's controls and fixed effects (`../../scripts/source_accounting.py
  --mode iv`; `../../references/design-matrix.md`, "Source-accounting record").
  When group fixed effects are absent, separate within-group contributions from
  between-group contrasts and flag opposite-sign cancellation (shares below 0 or
  above 100 per cent). Check whether both halves of the 2SLS ratio come from the
  same groups; where they diverge sharply, follow up with a direct between-group
  difference test or weak-IV-robust common-ratio test (Rule 8 — shares alone are
  descriptive). When the instrument or endogenous treatment comes from a sampled,
  unevenly covered, linked, or composite source, also test sensitivity to its
  sampling strata, component weights, or coverage margin, and log every run in
  `battery-manifest.csv` and `results.csv`.

## Conditional checks — run when the trigger is present

- **Overidentification diagnostics** — when multiple instruments exist.
  Passing overidentification tests under correlated invalidity proves
  little; say so if the instruments share a source.
- **Monotonicity and treatment margins** — when the paper makes LATE claims:
  who are the compliers, and is the no-defiers assumption plausible?
- **Spatial dependence** — when the instrument is geographically smooth. A
  smooth instrument sails through unit-level clustering untouched; apply the
  spatial checks from the battery's spatial record.
- **Placebo conditioning on the instrument.** Diff each placebo
  regression's actual controls against its table note. A placebo that
  silently conditions on the real instrument (or a close correlate) can pass
  for the wrong reason — the genuine signal is partialled out. Re-run it
  exactly as the note describes, without the hidden control, before
  believing it.
- **Implausible magnitudes: weakness and invalidity read apart.** They are
  separate defects, as the opening of this module says, and they leave
  different things standing. An implausible elasticity from a *weak*
  instrument is what weakness produces, because the 2SLS point is erratic
  under a weak first stage, and it is not evidence of invalidity. From an
  instrument that also fails a placebo or balance test, it is consistent
  with invalidity. IV above OLS is not by itself a sign of either, since
  measurement error in the treatment and larger effects for compliers both
  produce it: it counts against validity only beside a failed placebo or
  balance test. Then say what remains. If the instrument is valid and the
  weak-identification-robust test rejects zero, the evidence is against no
  effect, while the size (and, if the robust set is unbounded, the sign)
  is not established: say that, and do not quote the
  2SLS point as the magnitude. If validity fails, only the reduced-form
  association remains, stated as a fact about the units, not the treatment.
- **Omitted-variable-bias sensitivity on the exclusion restriction** — when
  identification rests on an assumed-as-good-as-random instrument. Compute
  the robustness value for the instrument (the `iv.sensemakr` approach on
  the Anderson–Rubin fit; formulas and the benchmarking protocol in
  `../../references/methods/cinelli_hazlett_2020_sensitivity.md`): how strong an
  unobserved confounder of the
  instrument would have to be, benchmarked against named observed
  covariates, to overturn the finding. A robustness value near what a single
  named covariate already explains is a different finding from one no
  plausible confounder could reach — report which. The robustness value is
  NOT a verdict; it quantifies how much confounding the claim can absorb,
  not whether such confounding exists.

See `../../references/designs/ovb-controls.md` for the OVB-sensitivity record and
`iv.sensemakr` recipes, and `../../references/designs/iv-shift-share.md` for IV
checklists and tested weak-IV command patterns.

## Report back

Lead with what each check found and what it costs the claim, not a row for
every check. Still account for coverage: say what you ran, what was
`NOT_APPLICABLE` and why, and what was blocked (exact file, command, error). State exclusion threats and identification results as findings under the module report's `## Findings`, the section the challenge packet is built from —
they bear on what story the estimate can support, not
only on the battery verdict. List under `## Leads for later stages` only the checks a later stage must still run.
