# Construction-validity — design-specific checks

Reference for the challenge stage's checks on calculations the review built itself (the protocol
lives in `../challenge/SKILL.md`); this file carries construction checks for stochastic procedures,
rates over executions, paper-attributed constructions, derived quantities, packaged-command traps,
and reviewer sensitivity discipline. A construction bug reproduces cleanly on every re-run — these
checks exist because re-execution cannot see it.

## Stochastic procedures — resampling, permutation, simulated assignment

The question every check answers: **do the generated draws follow the experiment's assignment
distribution?** Not "do the draws look like the data" — the test's inference rests on
*off-observed* assignments, the configurations the data never showed.

- **Assignment and resampling units.** What was randomized, at which levels, and does the draw
  permute or resample *at* those levels? A three-level design (cluster on/off, sub-arm at an
  intermediate level, an arm at the unit level) needs draws that move each level at its own
  level. Drawing observation rows within policy groups resamples at a finer level than any
  randomization level and silently destroys within-unit dependence.
- **Eligibility and support.** When a permutation changes which units are eligible, do
  newly-eligible units receive draws from the correct operative arm distribution? A generator
  that retains each unit's *original* arm vector when eligibility moves can never create a
  treated observation where the experiment would have — it shrinks the treated support by
  construction. Enumerate the support: which values can a moved unit take under the generator,
  versus under the experiment.
- **Strata.** Permutations stay within the design's strata (within-district, within-cluster).
  A draw that crosses stratum boundaries produces assignments the experiment never allowed.
- **Hierarchy.** Moves must respect nesting — a lower-level arm draw stays inside its parent
  unit; resampled parents carry their children.
- **Join multiplicity.** Draws assembled by joining resampled keys back to observation rows
  must not fan out or collapse: count joined rows per draw against the original unit count. A
  unit–cell pair sample joined back on the unit alone over-represents units spanning several
  cells — the draws are not the claimed whole-unit resamples.
- **Statistic and tail.** Name the statistic (re-selection of a winner? the point estimate?)
  and the tail (upper-tail share, a percentile, a two-sided p) and verify the code computes
  *that* tail: an upper-tail share saved into a variable named for a percentile is a different
  quantity.

**Inspect generated draws independently of the reported p-value.** Dump a handful of permuted or
resampled assignment vectors and check them by eye against the design: newly-eligible units
carry operative arms, stratum sizes preserved, nothing outside the support. The generator's
output is the test; the p-value is downstream of it.

**Observed-data agreement is a control, not validity.** An anchor that reproduces or an arm
reconstruction matching observed data checks plumbing — the code reads the right files and
applies the same transform to the same inputs. It says nothing about draws the data never
showed: a generator can reproduce its anchor on every re-run while structurally unable to
produce a valid counterfactual draw.

## Rates over executions — completion, abort, exclusion shares across a fleet

A "success rate" over a fleet of runs is a claim about a denominator and a classification, not
just a count.

- **Define the categories operationally before counting:** completed / failed / excluded /
  timed-out — by what rule, recorded where? A rate whose categories were never defined cannot
  be checked and should not be reported.
- **Verify the definitions against actual executions.** Open draws from *each* category,
  including every exclusion class. An excluded draw that completes under the original reporting
  logic is a misclassification, not an abort — the count then describes the reporting filter,
  not the executions.
- **An unresolved timeout is not a machine artifact by default.** A non-terminating loop (an
  elimination routine that never satisfies its stopping test) reports as a timeout and is a
  property of the pipeline being measured — classify it only after reading what it was doing
  when it stopped.
- **A flag in the data is not an execution outcome by default.** A `mapped=FALSE`-style flag
  records a reporting event; check what the original code actually did with such rows before
  counting them as failures — language-level behaviors (vector recycling, coercion) can carry
  flagged rows through to completion.
- **Check rows are not draws.** Instrumentation rows (original-data refits recorded for control)
  are excluded by their marker, never silently pooled into success or failure tallies — and
  their exclusion must itself be verified, not assumed from the schema.

## Paper-attributed constructions — "the paper's own X" must be the paper's own X

A reviewer-authored construction presented as the paper's specification, column, or test object
carries a second validity burden beyond its own correctness: it must *be* the object it names.

- **Resolve the attribution against both primary objects before building on it.** The printed
  equation or method text AND the deposited code block that implements it — quoted, with page and
  `file:line` citations in the inventory row. The two disagreeing is itself a finding (record
  which the construction follows and why); either one unread is an unverified attribution.
- **Output resemblance is not specification evidence.** A reconstruction whose output drifts like
  the printed table's shares a shape, not a regressor list — the printed column's controls, fixed
  effects, and weights are read from the code, never inferred from what the output looks like.
  (An audit inferred a printed table's regressor list from its output shape,
  missed the fixed effects sitting in the deposited code block, and built the remediation the
  verdict rested on against a spec the authors never ran.)
- **An analogue is a proxy — label it.** Where the paper's exact object cannot be built
  (restricted data, missing inputs), the construction is a proxy and its sample/weight/estimator
  differences are stated. Prose built on it says "the closest feasible analogue", never "the
  paper's test."
- **The review's own earlier verdict is a claim to re-check, not inherit.** A `code-and-data` spec audit
  that marked the object a match is evidence about the comparison it ran — a later attribution
  contradicting it is an anomaly to propagate, not a verdict to override silently.
- **No packet may describe an unchecked construction as validated.** "Requirements met" applies
  only to constructions the challenge actually rebuilt, at the recorded revision — a construction
  added afterwards carries no inherited validity.

## Derived quantities — a ratio is arithmetic until the counterfactual is stated

A number derived from estimated quantities — a ratio, a share, an upper bound, a decomposition —
carries the validity burden of the inference it serves, not of the arithmetic.

- **A bound or causal share needs its counterfactual on the record:** what trend or level would
  have continued absent the shock, over what horizon, under what functional form, with the
  estimate's uncertainty propagated through the extrapolation. An "at most X%" claim without those
  is a point-estimate ratio — write it as descriptive arithmetic naming its inputs, or build the
  construction that makes it a bound.
- **The uncertainty is part of the quantity.** A pre-trend extrapolated seven years forward
  carries the pre-trend's confidence interval through the extrapolation; a bound computed off the
  point estimate alone understates what the confound could contribute and is a FAIL of the same
  kind as a missing SE.
- **Two estimates that agree are still two objects.** Values matching to several decimals across
  different windows, weights, or samples coincide until shown identical — never "statistically
  identical" on the numbers alone; the claim requires sample, window, weights, and estimator to
  match.

## Packaged-command traps — where default syntax silently computes the wrong statistic

Even when a review calls a standard community package, default options or post-estimation hooks can silently return a different estimator from the one named in prose (`check_inference.py` gates the mechanical signatures):

- **`vtf.ado` vs jackknife VtF:** Stata's `vtf.ado` is hard-wired to CR1/HC1 score covariances (`_vtf_avar`) and takes variable names, not pre-computed jackknife SEs. A few-cluster VtF check must form the $2 \times 2$ jackknife covariance matrix $\hat{\Sigma}_{\text{jack}}$ of $(\hat{\pi}, \hat{\delta})$ from the same delete-one-cluster pairs and pass $(\hat{F}_{\text{jack}}, \hat{r}_{\text{jack}})$ to the VtF critical-value function; any `vtf` call is a CR1 companion tagged `VtF-CR1-robustness`.
- **`boottest` defaults and version (`jk`, `nonull`, ≥ 4.5.4):** Plain `boottest` (including plain `boottest ..., ar`) runs WCR-C rather than WCR-S, and `nonull` runs unrestricted WCU (`check_inference.py` F1). Require `boottest` ≥ 4.5.4 (`which boottest`): from v4.5.4 onward, `boottest ..., jk` matches MNW WCR-S at non-zero nulls and inverted CIs, `boottest ..., ar jk` imposes the null in the AR auxiliary regression, and refusals (such as multiple or interacted absorbed FEs after `reghdfe`) propagate non-zero `_rc`. On `boottest` ≤ 4.5.3, all three fail silently, requiring `noci`, manual grid inversion on `y - b_0 x` / `y - b_0 d`, and `assert !missing(r(p))`.
- **`csdid` + `honestdid`:** `honestdid` requires a common (`universal`) baseline — pass `base_period(universal)` explicitly (`long2` on `csdid` 1.8x, which defaults to consecutive `short` pre-treatment comparisons; R `did::att_gt(..., base_period = "universal")`) and positive column indices in `e(b)` (`pre(a/b) post(c/d)`). On `csdid` ≥ 2.0 (`estat event, post`; `estore()` removed), `e(b)` includes the zero reference row (`Tm1`), which must be skipped in `pre()`/`post()` (including `Tm1` evaluates HonestDiD on zero), and defaults switched to `notyettreated` and multiplier bootstrap (`rseed(#)` required).
- **Shift-share delete-one-shock jackknife:** Dropping shock $k$ creates missing share $S_k$, so the unit-level IV regression must control $S_k$ (equivalently $S_{-k} = S - S_k$ when $S$ is in the model) and re-estimate in each leave-out step; a pre-built $Z_{-k}$ without controlling $S_k$ or a unit-level cluster jackknife is not the shock-level CV3.
- **Engle–Granger / Phillips–Ouliaris residual ADF:** R's `summary(urca::ur.df(e, ...))` and `urca::punitroot` use `niv = 1` unit-root critical values, which over-reject on fitted cointegration residuals; evaluate `adf_eg@teststat[1]` via `urca:::.urcval(..., niv = m)`.
- **Local-randomization RD (`rdrandinf`) CI grid clamping:** When the default or narrow `ci` grid does not bracket the acceptance region, `rdrandinf` clamps `ri$ci` to `min(grid)` or `max(grid)` without warning; verify `ri$ci[1] > min(grid)` and `ri$ci[2] < max(grid)`.
- **`fixest` uniform-kernel Conley (`vcov_conley` / `vcov_fix`) and CKK pre-whitening:** `fixest`'s uniform Conley kernel is non-PSD and its default `vcov_fix = TRUE` eigen-repairs the whole variance matrix, rewriting the focal SE; passing `vcov_fix = FALSE` to an estimation function (`feols()` and kin) is silently ignored (`check_inference.py` F14). Reported Conley SEs come from `../assets/conley_bartlett.R` without eigen-repair; any `fixest` uniform-kernel call is a companion tagged `conley-uniform-robustness` with `vcov_fix = FALSE` in `vcov()`/`summary()`/`se()`/`vcov_conley()`. CKK `spatial_prewhiten()` must include fixed effects (`fe`), use projected planar coordinates, and report estimates across `n_splines` plus a fixed-*k* path whenever `at_boundary` fires rather than presenting a boundary-saturated *k* as data-selected.
- **Shapley / LMG variance shares:** Reported Shapley/LMG shares divide each block's raw Shapley value by the outcome's total sum of squares on the estimation sample and weights (individual-level total sum of squares when the regression runs on collapsed cells), never by $R^2$ (`rela = TRUE`, "share of explained variance", "% of $R^2$") and never substituting nested $\Delta R^2$, partial $R^2$, or $\eta^2$ (`design-matrix.md`, `software-examples.md`).

## Reviewer degrees of freedom and sensitivity discipline

Anti-fishing discipline applies symmetrically to the review's own added controls, fixed-effect swaps, control stacks, sample cuts, and external proxies ("reverse *p*-hacking" manufactures nulls just as specification shopping manufactures significance). This discipline never softens genuine critiques: verified coding or data bugs, printed-method repairs, design-required inference corrections, principled single-axis confounder checks, removals of ad-hoc author controls, and well-powered external construct tests stay at full strength.

- **Correction versus test (`variant_class`).** Keep Rule 8's boundary (`../SKILL.md`). Classify each manifest row in `{baseline, correction, inference, single_change, stacked, subsample, external_data}`. A leave-one-out row is `subsample`, and a row the audit adds is classed like any other, by what it computes. A row that is no version of an estimate (a balance or placebo test on another outcome, a data-audit check, a rebuilt exhibit) has no class, because the movement test these classes call for does not fit it: leave the cell blank, which `check_manifest.py` accepts. Only `correction` (repairing a verified code/data defect or printed-method mismatch while leaving sample rule, controls, and estimand unchanged) and design-required `inference` corrections under Rule 8 carry the low-power exemption. `single_change`, `stacked`, `subsample`, and `external_data` are tests — an external construct proxy is never automatically zero-degree-of-freedom and must establish comparability and design precision (MDE, 95 per cent CI width, or simulated power against externally fixed benchmark effects — never observed/post-hoc power evaluated at an estimate's own point value) on the overlap sample.
- **What a row can decide (`row_role`).** A `verdict-bearing` row tests the estimand, specification, and identifying margin the claim needs, so its result bears on the claim's grade whichever way it comes out. A perturbation of the paper's own estimate (a unit left out, a confounder added, a sample changed) is `verdict-bearing` where that estimate is the one the claim needs. A `rebuttal` row tests something the paper puts forward that the claim does not rest on: a test on a margin the design is not defended on, the specification the paper printed where the claim needs another, or the data as shipped once a correction of them is verified. Whichever way it comes out, it bears on what the paper says of that result and not on the claim's grade, because the claim does not rest on what was tested. An exact re-run of a printed estimate tests neither: it shows only that the number reproduces. Enter it as `variant_class = baseline`, `row_role = verdict-bearing`; the class, not the role, keeps it from counting as a test of anything but a description. A calculation about how a test behaves (its rejection rate at stated effect sizes) tests the method and no claim: enter it as `rebuttal` with a blank `variant_class`, and name in `notes` the row whose reading it informs. Assign the role from what the row tests, before seeing the result, so that it cannot follow the result: two methods applied to the same coefficient and null, or a bootstrap run beside a jackknife, test the same thing and take the same role. A role found wrong later is corrected by the same definition, on every row that tests the same estimate at once, and `notes` says that it was changed after the result and gives the reason from the definition; a finding never comes to rest on a row by relabelling it alone, so cite beside it a row whose role was right from the start, or say that there is none.
- **Marginal decomposition of stacked variants (`stacked_from`).** Any multi-change specification (`variant_class = stacked`, such as adding finer fixed effects and a new control simultaneously, or unit trends plus cohort drops) cited against a claim must log each single-component parent variant in `battery-manifest.csv` and `results.csv` via semicolon-separated `stacked_from` IDs (leaving `variant_of` exclusively for Rule 6 code/data repairs so Check 4 does not demand `patch` and `moments` files on sensitivity regressions) and report those parent estimates alongside the stack. Judge the stack by the same three cases as any other variant (Rule 8). Where each component alone is *stable* and only the stack *moved*, say that no component is enough alone, and ask of each whether it is at least as defensible as the baseline. If every one is, the movement counts against the claim like any other, as one finding that names each part (`soundness.md`, *Together*); if one is a bad control, or was added only to absorb variation, name it: a stack that moves only with that component in it does not count against the claim. Lost degrees of freedom explain a wide interval, which is *cannot separate*, and never a movement whose interval excludes zero. The challenge packet flags such a stack from the recorded cases, never from *p*-values.
- **Causal timing and symmetric Cinelli–Forney–Pearl role (`causal_timing`).** Every reviewer-added control or fixed-effect swap receives the same causal-graph scrutiny applied to authors (`../modules/controls-samples-diagnostics/SKILL.md`, `methods/cinelli_forney_pearl_2024_bad_controls.md`). Record `causal_timing` in `{pre_treatment, contemporaneous, post_treatment, na}` and note whether the paper itself controls for covariates of the same class. Chronological timing is distinct from causal role: a `post_treatment` or `contemporaneous` addition is not banned, but must carry a documented causal-model / Cinelli–Forney–Pearl note explicitly distinguishing mediator or collider risk from an orthogonal post-treatment shock (for example, a later geopolitical boundary shock affecting modern survey outcomes without lying on the causal path from historical treatment).
- **Stable, moved, or cannot separate (test the paired difference).** Rule 8 (`../SKILL.md`) decides which case a non-`correction` variant gets, what movement would matter, and what a lost effect is. This entry gives the reason for testing the paired difference, how to test it, what to report with each case, and the record the scripts read.

  Why the paired difference. Whether a variant moved the estimate is judged on the movement itself, $\hat{\beta}_1 - \hat{\beta}_0$ with its own 95 per cent interval, never on whether the variant's 95 per cent CI still covers $\hat{\beta}_0$: both are computed on the same data, so their errors are correlated, neither interval gives the uncertainty of the difference, and coverage shows nothing in either direction. The difference can be far more precise than either estimate (a control nearly unrelated to the treatment) or no more precise than the baseline (a control strongly correlated with the treatment, or a sample split), so its interval is computed and never guessed. The same test applies where both specifications are the paper's own (two columns of one table): name as the baseline the column the claim rests on, and log the paired difference as a row of its own.

  How to test it. Estimate both specifications on the same bootstrap or jackknife resamples at the design's cluster level, or stack the two equations, so that the test counts the sampling error in everything the movement depends on. **Exception — leave-one-out (`subsample`, dropping 1–3 clusters or 1 unclustered unit):** deleting 1–3 clusters sets $\hat{\beta}_{(-g_0)} - \hat{\beta} = 0$ in omitted folds (bounding paired CV3 at $|t| \le \sqrt{kG/(G-1)} < 1.96$ for $k \le 3$ equal clusters, $G \ge 20$, and putting a $\approx 37\%$ point mass at zero in a single-cluster paired bootstrap), so a paired-resample CI cannot exclude zero even when those units drive the whole estimate. Report both estimates with their deciding CIs and log `matters: …; change: <from> to <to>; case: claim unaltered | claim narrowed | claim reversed` (the scripts reject `claim unaltered` whenever the numeric shift reaches `matters:`); dropping 4 or more clusters is a multi-unit `subsample` requiring a paired interaction / Gelman–Stern difference test. Read a jackknife interval of the movement against the reference distribution Rule 9 gives the estimate itself, with the same adjustment where few clusters are treated, and re-fit in each leave-out whatever the specification fits on the sample, the centring of an interacted covariate included. For one control added to a linear regression on the same sample, the movement $\hat{\beta}_1 - \hat{\beta}_0$ equals $-\hat{\gamma}\hat{\delta}$, minus the control's coefficient times its auxiliary slope on the focal regressor. The control's own test is a test of $\gamma = 0$. It is a test of the movement only if the regressors are treated as fixed, because it ignores the sampling error in $\hat{\delta}$: a control that predicts the outcome strongly and is unrelated to the treatment is significant in every sample and moves the estimate only by chance. A significant control is therefore not by itself a significant movement; test the product on the paired resamples or the stacked equations. The identity fails for nonlinear models (logit, probit, Poisson) and where the control changes the sample, so there always use paired resamples.

  What to report with the case. Always: what remains, $\hat{\beta}_1$, with its interval, and $\text{SE}_1 / \text{SE}_0$ with its source (lost identifying variance, fewer effective degrees of freedom), which is reported beside the case and never as one.
  - *Stable* is reported as a passed check, and what it supports follows the row's `row_role`.
  - *Moved*: give the direction (towards zero, away from it, or across it) and the ratio $\hat{\beta}_1 / \hat{\beta}_0$, and say if the interval also reaches sizes that would not matter. Whether a movement towards or across zero counts against the claim turns on whether the variant is at least as defensible as the baseline; a movement away from zero under such a variant is reported as plainly as an attenuation. "Collapses", "breaks", "fails", "disappears", "vanishes", and "refuted" are kept for a movement towards or across zero under such a variant whose interval also excludes negligible shifts (or where the effect is lost), and "refuted" needs more: an interval that excludes the effect the claim requires. Elsewhere state the movement and its interval plainly.
  - *Cannot separate*: say which form it takes and whether the interval excludes zero. The interval may include both no movement and a movement that would matter; it may exclude zero around an immaterial estimate and still reach sizes that would matter; the effect may be lost; or the inference method may have suffered small-cluster degree-of-freedom collapse (extremely wide intervals with undersized null rejection). It is undecided, and what that does to a grade is in `../claims/SKILL.md`, under `holds`.

  The lost effect at four baselines. Write $t = |\hat{\beta}_0| / \text{SE}_0$ and $c$ for the critical value of the deciding method. The effect is lost where $t > c$, $\hat{\beta}_1 / \hat{\beta}_0 < 0.75$, and $|\hat{\beta}_1| < c \cdot \text{SE}_0$. With $c = 1.96$:

  | Baseline $t$ | The effect is lost on a fall of more than | What then remains | What decides |
  |---|---|---|---|
  | 2.0 | 25 per cent | under 1.5 standard errors | the quarter |
  | 2.2 | 25 per cent | under 1.65 standard errors | the quarter |
  | 3 | 35 per cent | under 1.96 standard errors | the half-width |
  | 5 | (61 per cent) | under 1.96 standard errors | the default `matters:` of half, which is reached first |

  The quarter decides below $t = 2.6$, the half-width from there to $t = 3.9$, and above that the default half makes the movement one that matters before what remains falls inside the half-width. Without the quarter the rule would be a test of lost significance at the baseline's standard error, met by a fall of 2 per cent at $t = 2.0$ and of 11 per cent at $t = 2.2$. The figure is a judgement: it is the fall within which `check_manifest.py` already treats a coefficient as kept when it flags a standard error that grew.

  Record the test where a script can see it, in the manifest row's `notes`: before the run, `matters: <the size of movement that would matter to the claim>`, a bare number as Rule 8 has it written; after it, `movement: <estimate> [<low>, <high>]; case: stable | moved towards zero | moved across zero | moved away from zero | cannot separate`. A measurement rebuilt another way (or a leave-one-out check dropping 1–3 clusters or 1 unclustered unit, where a paired-resample CI cannot exclude zero) uses `matters: …; change: <from> to <to>; case: claim unaltered | claim narrowed | claim reversed`. Two scripts read the record, and neither reads significance in its place:
  - `check_manifest.py` warns on every finished `verdict-bearing` test row with no complete record, and on any test row that lost significance while its interval covers the baseline or while $|\hat{\beta}_1 / \hat{\beta}_0| \ge 0.75$ with $\text{SE}_1 / \text{SE}_0 > 1.25$, until the record is there. It fails a record that contradicts itself, where `matters:` is a plain number: `stable` with an interval that reaches that figure; a movement whose interval includes zero or whose estimate is smaller than the figure; or `cannot separate` where the figures give one of the other two and the effect is not lost. It warns on a record whose `matters:` is not a plain number, because nothing is then compared, and on a measurement recorded `claim unaltered` whose `change:` crosses zero.
  - Both scripts read a lost effect from the row's and the baseline's estimates in `results.csv`. They take the half-width of the baseline's interval from the baseline row: half the distance from `ci_low` to `ci_high` where both cells are filled, and 1.96 standard errors otherwise. Where the deciding method's interval is not ±1.96 standard errors, fill the two cells with it. On a lost effect the scripts accept `cannot separate`, and `check_manifest.py` warns on a `verdict-bearing` row recorded `stable`. They cannot see whether the claim needs the estimate to differ from zero, so the stage decides, with one exception that the record shows: no lost effect is read where `matters:` carries a sign saying that only a movement away from zero matters.
  - The challenge packet lists every test row with its `row_role`, its `matters:` and `movement:` text, and its recorded case, or as not tested, and counts each perturbation group by these cases. A row with no `case:` counts as not tested, and so does a row that records a `case:` with no `matters:` or `movement:` (or, for a measurement, `change:`), or a case that its own figures contradict. It flags a row recorded `stable` on a lost effect. Superseded and withdrawn rows are left out of the counts and named under the table. A count by which variants stay significant is the comparison this rule replaces.
- **Perturbation-group denominators (`perturbation_group`).** Whenever the same perturbation runs across sibling columns, tables, or outcomes, tag all sibling rows with one `perturbation_group` identifier and report the full denominator from the packet's table (of $m$ rows, how many are stable, moved towards or across zero, moved away from zero, cannot be separated, or were not tested, naming the rows). Selective citation of one weakened column while omitting surviving or strengthening siblings — or cherry-picking one rescuing column against the rest — fails in either direction.
- **Subsample discipline.** Pair any multi-unit group exclusion (`subsample`, dropping 4 or more clusters) used to argue subgroup dependence ("driven by region X", "fails outside X") with a direct between-group interaction / Gelman–Stern difference test, checking whether unpooling another regressor's slope explains any gap between a partial interaction and a split sample. Leave-one-out checks dropping 1–3 clusters or 1 unclustered unit (where an interaction is collinear or paired resamples cannot exclude zero) and measured-only or data-quality subsets (`../code-and-data/SKILL.md` §C) are exempt. Nested subset-then-leave-one-out (`subsample` chained onto a `subsample` parent in `stacked_from`) is barred as `verdict-bearing` unless tied to an explicit design partition stated in the paper.



