# Design and check matrix

Use this matrix to select checks. "Core" means mandatory whenever the design permits it; "Conditional" means mandatory when the stated feature is present. Design-specific checklists, reporting records, and tested software recipes live together by design family under `designs/` (indexed at the bottom).

## Cross-design core

| Check | Applies when | Minimum record |
|---|---|---|
| Published anchor | Always | Version, table cell, estimate, N, inference, executed artifact |
| Assignment/dependence level | Observations share treatment or shocks | Level, cluster count, size distribution, rationale |
| Collapse test (point estimate) | A load-bearing regressor or instrument is constant within a coarser unit than the rows carry it (assigned, measured, or imputed) | Collapse mode (`average` / `drop-to-source`), genuine-unit count vs nominal N, coefficient (and first-stage F for IV) before and after, and what movement means — see `designs/few-clusters.md` (Collapse-test record) |
| Leave-unit/group-out | Independent units or natural groups exist | Full coefficient range and influential omissions (check sign of $b_{\text{full}} - b_{\text{drop}}$) |
| Functional form | Transform or nonlinear coding is load-bearing | Original and defensible alternative forms |
| Normal approximation | A headline object is nonlinear in estimates and printed with a normal-type SE/interval (ratio with estimate in denominator, cost per unit, coefficient ratio, $\exp(b)-1$, NPV, welfare, multiplier, impulse response), or the authors bootstrapped it | Bayesian bootstrap weighted at the paper's resampling/cluster level, $B \ge 10{,}000$ (or largest feasible $B$ with noise floor); SK distance to $\mathcal{N}(\text{est}, \text{SE}^2)$, noise floor, $\tau$ (default 0.1), and verdict via `../scripts/sk_distance.py`; every bound a claim reads off the printed normal tested against the bootstrap tail (`--claim`) at the paper's interval level, whatever the distance; bootstrap 2.5/50/97.5 quantiles beside printed CI (`methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`). Large SK distance shows the printed SE misdescribes the object, not that bootstrap quantiles guarantee coverage |
| Sample/scope | Inclusion rules or components may drive result | Named subsets, sample counts, estimate movement |
| Multiple testing | A family of outcomes/specifications supports one claim | Family definition, raw and adjusted inference |
| Negative control/placebo | A causally inert analogue can be justified | Rationale established before result |
| Magnitude / significance / variance | Each substantive empirical family (formal/model families use `designs/theory-and-models.md`) | (a) Practical magnitude (outcome units with baseline, plus realistic dose and standardized effect size at the level the regressor varies — `methods/cohen_1988_effect_sizes.md`); (b) design-appropriate inference including multiplicity; (c) Shapley/LMG shares of outcome TOTAL variance (raw Shapley $\div$ total SS, never $\div R^2$; never partial $R^2$, semi-partial $R^2$, nested $\Delta R^2$, or $\eta^2$; `NOT_APPLICABLE` with reason if impossible). Never report (b) alone |
| Minimum detectable effect | A null or near-null carries interpretive weight, or MDE evidence surfaces in any check | MDE at conventional power against externally plausible effects (`methods/cohen_1988_effect_sizes.md`; Gelman–Carlin Type S/M design analysis in `methods/gelman_carlin_2014_type_ms.md` uses external benchmarks only — never observed/post-hoc power at the paper's own estimate) as a design diagnostic; for every load-bearing null, the equivalence interval (90% CI for a 5% test) and outer bound against a sourced threshold (`methods/fitzgerald_2026_equivalence_testing.md`, `claim-grading-cases.md` §5) — MDE never decides whether a null is informative; hand design-validity threats to `claims` regardless of whether the result is a null |
| Omitted-variable sensitivity | Causal claim rests on selection-on-observables or IV exogeneity/exclusion | Robustness value, extreme RV, partial $R^2$ of treatment/instrument, and benchmark bounds against named covariates (`designs/ovb-controls.md`); `NOT_APPLICABLE` otherwise |
| Variable semantics | Always, before quoting or correcting any number | Labels, generated columns, filters, and the file live code actually loads |

## Variable semantics and live-data gate

Before quoting or correcting any number, verify variable and value labels, generated-column semantics, subset filters, and the file the live code actually loads. A label mismatch or hidden build-step transformation is a battery finding when it changes a tested result; otherwise log it as a lead for the data audit in `code-and-data`.

## Magnitude, significance, and variance decomposition record

Run this for every substantive empirical result family. Statistical significance is not practical significance: report all three dimensions, never significance alone.

1. **Practical magnitude** — key to the design (mark unsupported items `NOT_APPLICABLE` with a reason):
   - **Outcome units, against a baseline** *(always)* — effect in units a reader can picture against the base rate or mean (elasticity for log-log).
   - **Realistic-dose counterfactual** *(whenever treatment has an observed real-world range)* — plug in the *actual* regressor shift (not a textbook 1-unit/1-SD move) and scale against the outcome's cross-unit SD or total observed period change. **Guardrail:** a within-FE/relative design identifies relative effects only; never scale its coefficient into a national aggregate total (the missing-intercept problem) — flag the ceiling instead.
   - **Standardized effect size** *(when outcome scale is non-interpretable or comparing across specs/papers)* — for continuous regressors, separate partial correlation $r = \text{cor}(\tilde{X}, \tilde{Y})$ from $f = \beta \cdot \text{SD}(\tilde{X}) / \text{SD}(\varepsilon)$ (note $r = f / \sqrt{1 + f^2}$ under common SS scaling; state raw vs residualized $X$ and df convention); for binary regressors, distinguish residual-SD contrast $\beta / \text{SD}(\varepsilon)$, conventional unadjusted pooled-SD Cohen's $d$, and df-corrected Hedges' $g$ (do not apply $r = d/\sqrt{d^2+4}$ blindly under unequal groups or covariate adjustment). **GATE:** compute at the level the regressor varies, and at the finer claim level if different; report both and say which the claim needs (individual-level idiosyncratic noise inflates $\text{SD}(\varepsilon)$ under group-level treatments).
   - **Benchmark** *(when a comparator exists)* — compare against an established driver in the same model or prior literature.
2. **Statistical significance** — under design-appropriate inference (plus multiplicity adjustment within claim families).
3. **Share of the outcome's total variance (Shapley / LMG only)** — whenever an $R^2$-style decomposition exists (`NOT_APPLICABLE` with reason otherwise; `NOT_RUN` if infeasible, never substituted). Track variance allocation separately from coefficient drivers.
   - **Forbidden substitutes [CRITICAL]:** never report partial $R^2$, semi-partial $R^2$, nested/incremental $\Delta R^2 = R^2_{\text{full}} - R^2_{\text{reduced}}$, or $\eta^2$ / partial-$\eta^2$ as "share of variance explained" or as a `PROXY` for Shapley/LMG (partial $R^2$ belongs only in `designs/ovb-controls.md`; exception: for a single-factor group contrast with no other regressors, Shapley/LMG equals $\text{SS}_{\text{between}}/\text{SS}_{\text{total}}$, which coincides algebraically with $\eta^2$ — report it as the single-factor Shapley share of total variance). Standardized effect sizes do not satisfy this requirement either.
   - **Denominator: total variance of the outcome, never $R^2$ [CRITICAL]:** divide each block's raw Shapley value by the outcome's total sum of squares on the estimation sample and paper's weights so block shares sum to model $R^2$ (reported beside them for scale). Never divide by $R^2$ (`rela = TRUE`, LMG $\div R^2$, "share of explained variance", "% of $R^2$"), even labelled or alongside the total share.
   - **Collapsed-cell regressions:** when estimating on size-weighted cell means, the denominator is the **individual-level** total sum of squares (between-cell plus within-cell SS from microdata or cell variances). If within-cell SS is unavailable, mark `NOT_RUN` with that reason; never substitute cell-level total SS.
   - **Required record fields:** method and software (`relaimpo`, `domir`, `shapley2`, or reconciled hand-coded LMG — recipes in `software-examples.md`); substantively defined blocks (no undifferentiated "other controls" dumping ground); FE handling (FE as explicit block, or within-FE shares scaled by $\text{SST}_{\text{within}} / \text{SST}_{\text{original}}$ on the same sample and weights with FE accounted separately); denominator (total SS, individual-level for cells, plus model $R^2$); hand-coded validation whenever weights are used; software version and seed if resampled.

## Source-accounting record

Trigger: any empirical module decomposing a pooled linear, IV, or fuzzy-RDD estimate along its natural identifying margin (regions or groups, cohorts or periods, sites or arms, episodes or regimes, or strata — not geography alone). Helper: `../scripts/source_accounting.py` (invocation in `software-examples.md`). Log every run in `analysis/code-and-data/battery-manifest.csv` and `results.csv`.

- **IV and fuzzy RDD:** after Frisch–Waugh–Lovell partialling out of controls and fixed effects (with kernel or regression weights $w_i$ where applicable), decompose both the first-stage numerator ($\sum w_i \tilde{z}_i \tilde{d}_i$) and the reduced-form numerator ($\sum w_i \tilde{z}_i \tilde{y}_i$), alongside instrument variation ($\sum w_i \tilde{z}_i^2$), across natural groups. Report whether both halves come from the same groups and their L1 share divergence.
- **OLS, DiD, panel, RCT, and time series:** decompose residual identifying variance ($\sum w_i \tilde{x}_i^2$) and covariance numerator ($\sum w_i \tilde{x}_i \tilde{y}_i$) across natural groups, cohorts/periods, sites/arms, or episodes/regimes (`shift-share-diagnostics` supplies Rotemberg weights on the shock margin).
- **Mandatory within-group vs between-group split:** whenever group fixed effects are absent, split each group's contribution into **within-group** ($\sum_{i \in g} w_i (\tilde{a}_i - \bar{\tilde{a}}_g)(\tilde{b}_i - \bar{\tilde{b}}_g)$) and **between-group** ($W_g \bar{\tilde{a}}_g \bar{\tilde{b}}_g$) components and report the raw within-group variance share of the focal regressor/instrument (otherwise a regressor collinear with group looks balanced despite zero within-group variation).
- **Opposite-sign cancellation:** flag any group share below 0 per cent or above 100 per cent (or $\sum_g |C_g|/|C| > 1.05$). Near a zero pooled estimate (null or placebo), percentage shares blow up mechanically — read group contributions in outcome units (`beta_contrib`) rather than shares.
- **Across-link alignment:** where a causal chain spans separate regressions ($X \to M$ and $X \to Y$), compare share profiles side by side (`--y m,y` or `--compare a.json b.json`).
- **Descriptive, never a test on its own (Rule 8):** source accounting describes where a pooled estimate comes from; a share split or underpowered subgroup null does not establish a broken chain without a direct between-group difference test (Gelman–Stern), joint common-ratio test, or equivalence interval excluding the pooled effect.

## Design-family reference index

Each file under `designs/` pairs that design family's core/conditional checklist, reporting record, and tested Stata/R/Python recipes:

| Design family / feature | Reference file (checklists + records + code) |
|---|---|
| Few clusters, small samples, MDE, collapse tests | `designs/few-clusters.md` |
| Cross-sectional observational studies, spatial dependence (Conley, SCPC/SPUR, SLX, Kelly, CKK) | `designs/spatial.md` |
| Regression discontinuity (sharp, fuzzy, discrete/local randomization, boundary `rd2d`, RKD, multi-cutoff, extrapolation, HTE, power) | `designs/rdd.md` |
| Controls, samples, denominators, scale-sensitive transforms, OVB sensitivity (`sensemakr` / `iv.sensemakr`) | `designs/ovb-controls.md` |
| Time-series and trending-levels designs (unit root, cointegration, ARDL, holdout, short-T MC) | `designs/time-series.md` |
| Difference-in-differences / event studies, panel models, synthetic control / SDID (`scpi`), randomized experiments | `designs/did-panel-sc.md` |
| Instrumental variables and shift-share / exposure-weighted designs | `designs/iv-shift-share.md` |
| Formal theory, quantitative/calibrated models, and model premises | `designs/theory-and-models.md` |
