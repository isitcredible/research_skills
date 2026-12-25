---
name: code-translator
description: "Translate a Stata or MATLAB replication package to run licence-free: Stata to R (fixest-first) or Python, MATLAB under GNU Octave with shims; verify against author logs, paper tables, and fixtures with planted edge cases. Use when the operator says \"translate this package\", \"run this without Stata\", or \"port this to R/Octave\", or converts a replication package to open-source code. Whole packages only, not one-line command lookups."
metadata:
  version: "0.5.0"
---

# code-translator — Stata/MATLAB → R/Python/Octave

Port-and-translate, never interpret: the output is ordinary R/Python/.m code
a human can read and rerun, not a Stata runtime. R is the default target for
estimation (fixest, ivreg2r are ahead of linearmodels/pyfixest on IV and FE
diagnostics); Python is the default for data plumbing when pandas is clearer.
When called from a `review` run because Stata or MATLAB is unavailable, write
into `work/pkg_fast/` leaving the deposit read-only, keep author defects intact
so baseline outputs match print/logs, and record the missing engine and any
`GAP`s in `EQUIVALENCE.md`. With no native engine a difference from print or
logs cannot be attributed to the paper or to the translation; section 5 says
how to report it.

## Workflow

### 1. Intake — inventory before translating

Run `scripts/scan_package.py <package-dir>` first. It lists every command the
package calls with its support class (OPEN / PARTIAL / GAP / MATLAB-SHIM /
MATLAB-GAP), every block of Mata code (MATA, with file, line, and length), and
every file that needs work. Mata is a language of its own and no command map
covers it: read each block and translate it by hand, because a home-made
estimator is often written there and is then the hardest part of the package.
The scanner sees command names, not options, except for the known gaps named in
section 2. Look up each estimator's options with `scripts/ports.py cmd
<command>`: OPEN means that a port exists, not that it covers the options this
package uses. Then read the package's own
README/log files — author logs are the cheapest verification you will get.

Decide per file:

- `.do` files → R by default; Python when the file is mostly data plumbing
  (merge/reshape/egen pipelines) or the R side lacks the estimator.
- `.m` files → copy to `.m` for Octave with shims; do NOT translate MATLAB.
  MATLAB code is numerically fine in Octave; the work is API shims.
- `.ado` the package vendors → find the open equivalent or flag a port.

### 2. Translate per command — the mapping table

**The knowledge base is a database.** `references/ports.sqlite` holds every command route, R port, convention and waiver class; `COMMANDS.md` and `CONVENTIONS.md` are views generated from it. Query it instead of reading the views whole:

- `python3 scripts/ports.py cmd <stata-command>`: the route to R, the ports that exist, and every convention that applies;
- `python3 scripts/ports.py search <words>`: full-text search, e.g. `search collinearity xi`;
- `python3 scripts/ports.py show <id>`: one convention in full, e.g. `show L6`;
- `python3 scripts/ports.py package <author>`: the conventions a replication package established, found by the authors of the paper it replicates, e.g. `package Nunn`. Full references are at the end of `CONVENTIONS.md`.

To change the knowledge base, edit the database (or `ports.sql`, then `ports.py load`), run `ports.py render`, and commit `ports.sql` with it. Conventions learned on a package start as `ports.py propose` rows and become conventions once a passing package confirms them.

`references/COMMANDS.md` carries the corpus-measured mapping: every
estimation command seen across 184 packages, its open equivalent, and its
documented convention differences. Look up every command the package uses
with `ports.py cmd` before writing any case code.
"The port library" below means the bundled files `lib/common.R` (R) and
`lib/common.py` (Python) inside this skill folder (GPL-3; see `lib/LICENSE`
and `lib/NOTICE`): about 330 public functions across 91 modules, from
estimators to data management and post-estimation, each verified against
Stata on randomized synthetic datasets. Look a command up with
`scripts/ports.py cmd <command>` (or a function with `scripts/ports.py show <function>`);
source `lib/common.R` / import `lib/common.py` directly, or copy the functions
you need into the translation. Headline entries:

| Stata | Target |
|---|---|
| `xi: <cmd> ... i.a i.a*x` | `stata_xi()` (port library), then pass `x$df` and `x$varlist` to the estimator |
| `regress y x, vce(robust/cluster/hc2/hc3)` | `stata_reg()` (port library; all VCEs, `aw`/`pw`/`fw`, `i.`/`c.`/`#`, `noconstant`, `beta`, `rank`/`df_m`); or `fixest::feols` (`vcov='hetero'`/`~cl`) |
| `reghdfe y x, absorb(fe) vce(cluster c)` | `reghdfe_stata()` (port library; Kaczmarz/CG, singletons, multiway CGM VCE, `a#c.x` slopes); or `fixest::feols(y ~ x | fe, vcov = ~c)` + `ssc()` |
| `areg y x, absorb(fe)` | `stata_areg()` (port library; within transform, `version < 11` switch, `aw`/`pw`/`fw`, all scalars); or `feols(fixef.rm='none')` (`_cons = mean(m$sumFE)`) |
| `xtreg y x, fe` | `xtreg_fe_stata()` (port library; singletons kept, `version < 11` switch, `aw`/`pw`/`fw`, all scalars); or `feols(fixef.rm='none')` |
| `ivreg2` | `ivreg2_stata()` (port library; wraps `ivreg2r::ivreg2(small = FALSE)` in R, full port in Python; `small = TRUE` only when the do-file says `, small`) |
| `ivregress 2sls` / `gmm` | `ivregress_2sls_stata()` / `ivregress_gmm_stata()` (port library; `small = TRUE` for `, small` or old `ivreg`), or `ivreg2r::ivreg2(small = FALSE)`: without `small`, robust/cluster VCEs carry NO dof factor |
| `ivreg28` | `iv28_stata()` (port library): `e(idstat)` is the Anderson LR statistic `-(N-dofminus)*ln(1-cc)` and there is no `e(widstat)` |
| `ivreghdfe` | `ivreghdfe_stata()` (port library; within-R², `idstat`, `widstat`, `j`, `cdf`); or `feols(y ~ x | fes | end ~ inst)` |
| `logit`/`probit`/`poisson` | `logit_stata()` / `probit_stata()` / `poisson_stata()` (port library; `_binperfect` separation, `moptimize` NR stepper, observed Hessian, `N/(N-1)` robust and `G/(G-1)` cluster VCE); or `glm` |
| `ologit` / `oprobit` | `ologit_stata()` / `oprobit_stata()` (port library; cutpoints, all VCEs, `e(N_cd)` rule H7) |
| `cgmreg y x i.g` | `cgmreg_stata()` (port library): expand factor terms with `stata_rmcoll()` and pass `keep =`; K counts omitted and base columns (F7) |
| `clogit` | `survival::clogit` (needs `library(survival)`) |
| `qreg` | `quantreg::rq` |
| `newey` | `sandwich::NeweyWest(adjust=TRUE)` if no gaps; `newey_stata()` with `force` (time-index lags) |
| `ppmlhdfe` | `fixest::fepois` |
| `stset` + `stcox` | `survival::coxph(..., ties='breslow', robust=TRUE)` + `*(N/(N-1))` |
| `sureg` | `sureg_stata()` (Zellner two-step FGLS, port library) |
| `binscatter` / `binscatter2` | `binscatter_stata()` (port library) |
| `x_ols` / `x_ols2` / `x_gmm` / `x_gmm2` | `x_ols_stata()` / `x_gmm_stata()` (port library); `x_ols` takes only the first `xreg()` regressors, and Stata posts no se for a negative Conley variance (I4) |
| `ols_spatial_HAC` / `acreg` | `ols_spatial_hac_stata()` / `acreg_stata(..., bartlett = FALSE)` (port library; acreg's default kernel is uniform) |
| `moransi` / `spatwmat` + `spatgsa` / `spgrid` + `spkde` | `moransi_stata()` / `spatgsa_stata()` / `spkde_stata()` (port library) |
| `weakiv` / `rivtest` / `condivreg` | `weakiv_stata()` (port library) |
| `plausexog` / `psacalc` / `mypsacalc` | `plausexog_stata()` / `psacalc_stata()` (port library) |
| `ivprobit` / `biprobit` / `tobit` / `heckman` | `ivprobit_stata()` / `biprobit_stata()` / `tobit_stata()` / `heckman_twostep_stata()` (port library) |
| `suest` / `cnsreg` / `prais` / `xtivreg2` / `cgmreg` / `xtscc` / `xtabond2` | `suest_regress_stata()` / `cnsreg_stata()` / `prais_corc_stata()` / `xtivreg2_fe_stata()` / `cgmreg_stata()` / `xtscc_stata()` / `xtabond2_stata()` (port library) |
| `ssaggregate` / `bartik_weight` / `reg_ss` / `ivreg_ss` | `ssaggregate_stata()` / `bartik_weight_stata()` / `reg_ss_stata()` / `ivreg_ss_stata()` (port library) |
| `ebalance` / `nnmatch` / `cem` / `psmatch2` | `ebalance_stata()` / `nnmatch_stata()` / `cem_stata()` / `psmatch2_stata()` (port library) |
| `did_imputation` / `eventstudyinteract` / `csdid` | `did_imputation_stata()` / `eventstudyinteract_stata()` / `csdid_stata()` (port library) |
| `ineqdeco` / `sgini` / `shapley2` / `bfmcorr` | `ineqdeco_stata()` / `sgini_stata()` / `shapley2_stata()` / `bfmcorr_stata()` (port library) |
| `qreg2` / `rangestat` / `swindex` / `icw_index` / `synth` / `synth_runner` / `reclink` + `nysiis` / `lassoShooting` / `rlasso` / `pdslasso` / `ivlasso` | `qreg2_stata()` / `rangestat_stata()` / `swindex_stata()` / `icw_index_stata()` / `synth_stata()` / `synth_runner_stata()` / `reclink_nysiis_stata()` / `lasso_shooting_stata()` / `pdslasso_stata()` / `ivlasso_stata()` (port library) |
| `boottest` / `ritest` / `rwolf` / `wyoung` / `bootstrap` / `simulate` | `boottest_ols()` / `ritest_stata()` / `rwolf_stata()` / `wyoung_stata()` / `stata_bootstrap()` / `simulate_stata()` on `stata_rng()` (port library) |
| `teffects` / `did_multiplegt` / `felsdvreg` / `reg2hdfespatial` / `mmoulton` / `mixed` / `ml` / `nl` / `gmm` / `ivpoisson` / `var` / `dfuller` | `teffects_nnmatch_stata()` / `dm_run()` / `felsdvreg_stata()` / `reg2hdfespatial_stata()` / `mmoulton_stata()` / `mixed_stata()` / `ml_maximize()` / `nl_stata()` / `gmm_stata()` / `ivpoisson_gmm()` / `var_stata()` / `stata_dfuller()` (port library) |

**Check each function's catalogue row for its exact coverage and limits.**
Every library function has a row in `references/ports.sqlite` stating which
options, VCEs, weights and `version` rules it covers, where it stops, and the
fixture cases that proved it (`python3 scripts/ports.py cmd <command>` or
`ports.py show <function>`). Commands with no library port yet (`gsem`,
`postbfm`, `spmat`, `xgmlt`, random-effects panel models beyond `xtlogit, re`
and `mixed`, and `acreg`'s network/links/weights modes) are `GAP`:
`references/COMMANDS.md` lists them, and the scanner flags them. For `xtreg`,
`xtivreg`, `xtivreg2`, `xtpoisson`, `xtlogit`, and `acreg` it reads the options
to do so (`xtreg` with no model option is `xtreg, re`), and it marks the command
PARTIAL where the options sit in a macro, which you must then read yourself.

### 3. Match conventions, not just coefficients

`references/CONVENTIONS.md` is the full catalogue: about 90 Stata behaviours
learned from real packages checked against fresh Stata output, each with a
working R implementation to copy and its evidence. Do not read it whole:
`ports.py cmd <command>` names the conventions that apply to each command, and
`ports.py show <id>` gives one in full. Below is the short form. Check every
one that applies before declaring a match.

Some rules below, and sections J and K of the catalogue, speak of the gate,
the harvest, a gate reference (`reference.jsonl`), and waiver classes K1–K9.
These belong to the development harness, in which fresh Stata output for the
package exists; its harvest and gate scripts are not shipped in this skill.
Apply those rules only where you hold a harvested Stata reference. Without
one there is nothing to waive against, and section 5 says what a difference
then means.

- **Collinearity: which column Stata omits.** Factor-variable terms and
  ado-level `_rmcoll` screens drop the LATER member of a dependency, in
  varlist order with `_cons` first (CONVENTIONS A1). Plain variables
  collinear inside `regress`'s compiled sweep follow a largest-pivot rule
  instead (A2; `syminv_keep()` in the port library). Never omit `_cons`.
  Inside an exactly tied group, which member Stata picks depends on
  floating-point order: match the group and count, and waive the member (A4).
- **Noise that is Stata's, not yours.** Some records no correct port
  matches: the omitted count at the tolerance edge (A4), the rank counts of
  a structurally singular clustered V (F2, waiver class K7), and Stata's own
  solve precision on wide, ill-conditioned dummy designs (K8), and SEs
  along near-separated directions of an ML model (K9). Waive them
  with the evidence the waiver class names; never tune a tolerance to the
  reference. Pin the BLAS thread count (`OPENBLAS_NUM_THREADS=1`, set before
  R or Python starts: it is read only at start-up) so rank-borderline
  results do not change between runs. Expect a regression on ~1,700
  dummy columns × 13,000 rows to take about a minute in R.
- **Storage type.** `gen`/`egen` results take the session type; `replace`
  keeps the variable's existing type, so values replaced in a float column
  are re-rounded to float32 (CONVENTIONS D1, D2). Which session type
  applies depends on what you are matching. **A gate reference
  (`reference.jsonl` from the harvest) is made under `set type double`**,
  so `gen`, `egen`, `predict` and `collapse` results are doubles there,
  whatever the do-file says. The authors' own logs came from their session,
  usually `float` unless the do-file sets `type double`. Round to float32
  with `to_float32()` only where the matched session stored floats.
- **What the reference does not record.** The harvest records estimation
  commands only (J2). A record your translation writes that the reference
  lacks shows as EXTRA and fails the gate: if Stata does run that estimation
  (for example one behind an inline `if <exp>` in a reference made before
  2026-11-08), keep it and report it rather than delete it. A failed
  `capture`d estimation has no record in new references (J3).
- **`capture { … }` blocks stop at their first error** (C6): work out which
  statement fails in Stata's state and skip the rest of the block.
- **Rebuild intermediate datasets; never read the shipped copies.** When a
  do-file builds and saves a dataset that a later do-file loads, translate
  the build and use your result. The authors' saved copy was written in
  their session (usually float); a reference made under `set type double`
  rebuilds it in double, and coefficients then differ at 1e-6 to 1e-4
  relative — small enough to look like noise, and not waivable.
- **Factor variables and `xi:`.** `i.x` levels and the base come from the
  estimation sample; `xi:` dummies from the whole dataset in memory, so empty
  levels still appear (omitted) and count in K for some ados (B1–B5).
- **Abbreviations.** Resolve variable names as Stata does: exact match,
  else a unique prefix (B6).

- **Cluster dof**: Stata `df_r = G-1`. All clustered scalars use it.
- **Absorbed-FE dof**: `df_resid = N - k - (Σ nfe_i - (n_fe - 1))` — first FE
  costs all levels (absorbs the constant), each further FE `nfe_i - 1` —
  EXCEPT that `reghdfe` and `xtreg, fe` charge nothing for a fixed effect
  nested in the cluster variable (`fixest::ssc(fixef.K = "nested")`).
  Stata `rmse = sqrt(rss/df_resid)`. This is not `reghdfe`'s `e(df_a)`, which
  is the number of degrees of freedom absorbed. Use post-drop level counts
  (`m$fixef_sizes` / `m.fixef()` lens), never raw `nunique`.
- **`areg`/`xtreg` constants**: `_cons = mean(sumFE)` = `mean(y - Xβ)` on
  the estimation sample.
- **Robust F**: Stata's F under `vce(robust|cluster)` is a **Wald** stat on
  the slope coefs using the reported robust V — `b'V⁻¹b/q` — not classical F.
  Exclude the intercept from the restriction set (watch `(Intercept)` vs
  `_cons` naming).
- **`ll_0`**: intercept-only model refit **on the estimation sample**
  (`model.frame(m)`), not `update(m, .~1)` on the full data. Exception:
  `areg`'s `ll_0` is the absorbed-effects-only model, from the within sum of
  squares of y (F4).
- **`version` matters**: read the do-file's `version` line. Under `version`
  10.x or earlier `areg` drops collinear columns order-independently, not in
  varlist order (A1).
- **Robust chi2** (`e(chi2)` under `vce(robust)`): Wald `b'V⁻¹b`, not LR.
- **Non-canonical ML (`probit`) robust/cluster V**: R's `glm` + `sandwich::vcovCL` uses expected Fisher-scoring weights as the bread; Stata's `probit` uses the **observed** Hessian (Newton-Raphson) as bread AND scales clustered meat by `G/(G-1)` without `(N-1)/(N-k)` (whereas `statsmodels` `cov_type='cluster'` includes `(N-1)/(N-k)` — multiply by `(N-k)/(N-1)`). For canonical links (`logit`, `poisson`), observed == expected Hessian so `glm` matches once scaled by `G/(G-1)`.
- **`ppmlhdfe`**: `fixest::fepois(..., ssc = ssc(adj = FALSE, cluster.adj = TRUE))` / `pyfixest.fepois(..., ssc = ssc(k_adj = False, G_adj = True))` — both automatically detect and drop separated FE groups (all-zero outcomes within an FE level) identically to `ppmlhdfe`, and use `G/(G-1)` without `(N-1)/(N-k)`.
- **`egen` missing-value rules**: `egen group(g1 g2)` drops rows where ANY key is missing unless `, missing` is passed; `egen rowtotal(x1 x2)` returns `0` (not `NA`) on rows where ALL inputs are missing; `bysort g1: egen m = mean(x1)` treats `g1 == .` as its own by-group.
- **`ivreghdfe` r2**: within-R² on the fully FE-partialled dependent
  variable — `1 - rss / sum((yw - mean(yw))²)` where `yw` is y residualized
  on the FEs alone. `fixest::r2(m,'r2')` is NOT it.
- **`qreg` `sum_rdev`**: Stata's internal check-function objective.
  `qreg_stata()` in the port library reproduces it; `quantreg::rq` does not
  report it.
- **Missing values**: Stata `.` compares **greater than** every number, and
  a Stata condition is never missing. Apply Stata's semantics to EVERY
  comparison in the translated code — `gen … if`, `replace … if`,
  `keep`/`drop if`, `cond()` — not only to estimation subsets: `x > c` and
  `x >= c` are TRUE for missing, `<`, `<=`, `==` FALSE, and an R `NA` from a
  condition must become FALSE. Arithmetic that gives `Inf`/`NaN` in R is
  missing in Stata (CONVENTIONS C1–C3).
- **`sort`**: Stata's `sort` is NOT stable on ties; R/Python radix sorts
  are. If a later command depends on within-key row order, the outputs may
  legitimately differ. Translate deterministically and waive the affected
  records with evidence. Never choose a tie-breaking rule, or hard-code a
  list of omitted columns, because it happens to reproduce the reference:
  that is fitting to the answer (CONVENTIONS E1, policy note).
- **`merge`**: Stata's `_merge` carries value labels; export numeric codes
  (`label values`/`label drop _merge`) before comparing. `m:1`/`1:m`
  matching is on code values; duplicates on the using side multiply.
- **`clogit` scalars**: Stata `e(N)` counts rows in groups WITH outcome variation (all-0/all-1 groups are dropped), R `nobs()` counts events —
  use `nrow(model.frame(m))`. `ll_0 = -Σ ln C(n_s, k_s)` over strata.
- **`stset` + `stcox, robust`**: Stata defaults to Breslow ties (`ties = 'breslow'` in `survival::coxph` and `statsmodels` `PHReg`; R's `coxph` defaults to `'efron'`) and multiplies the Lin-Wei score-residual sandwich VCE by `N / (N - 1)`. When `stset t` has no `failure()` option, every row with `t > 0` fails at `t` (`_d = 1`).
- **Weights** (`[aw]`/`[pw]`, ~27-29% of corpus `regress`/`reghdfe` lines;
  the original suite had no weighted case): `feols(weights=~w)` matches b/V;
  Stata normalises the weights to sum to N, so `rmse` (and anything built on
  `sum(w e^2)`) needs `w/mean(w)`; `_cons` under absorb is the WEIGHTED mean
  of `sumFE`; use the weight-aware `vcov_fe_stata()`/`rmse_stata()`. Inline
  IV diagnostics (KP idstat/widstat, within r2) in the cases ignore weights.
- **Time-series gaps**: `prais`/`newey` use the time index, not row order —
  `prais, corc` restarts rho at each gap; `newey` refuses gaps without `force`.
- **Singletons**: `xtreg, fe` and `areg` KEEP singleton groups; fixest and
  pyfixest drop them by default (`fixef.rm='none'` / `fixef_rm='none'`).
- **Singletons (reghdfe)**: fixest/pyfixest drop FE singletons like reghdfe but the
  dropped row SETS can differ → residual sums (and `rmse`) diverge by ~0.1%.
  Coefficients/V still match; flag `rmse` as a documented difference.
- **pyfixest with ≥ 2 absorbed effects**: load `lib/common.py` before calling
  `pf.feols`/`pf.fepois`. `pyfixest` 0.60 orders absorbed effects via a Python
  set, so the last digits move with `PYTHONHASHSEED`; loading the port library
  pins formula order on 0.60 and is a no-op on `pyfixest` ≥ 0.70 (KB J9).

### 4. MATLAB → Octave

Run the package's `.m` files under Octave 11 verbatim where possible. Shims
to expect: `optimoptions`, `readtable`/Excel I/O (→ `dlmread`/io pkg),
newer plotting calls, and `RandStream`, `sobolset`, `createOptimProblem` with
`GlobalSearch`, and `smoothdata`, which Octave lacks and for which working shims
have been written. `ports.py cmd <function>` describes each shim. The shim files
themselves are not shipped in this skill: use the operator's copies if they have
them, and otherwise write the shim to that description and test it. One portable script should run in both
engines — avoid Octave-only syntax (`!`, `endif`, `fputs`) and MATLAB-only
calls; test in Octave.

### 5. Verify

Three tiers, in order of strength:

1. **Author logs** — if the package ships .log/.smcl, parse and compare
   coefficients/SEs row by row.
2. **Paper tables** — extract the reported numbers from the paper and match
   against the translated run.
3. **Synthetic fixtures** — for any mapping not already covered, build a
   planted-edge-case dataset (missing, ties, singletons, collinearity,
   duplicate merge keys) and compare engines through the fixture-harness
   pattern (structured JSON dump of coefs/V/scalars + per-observation CSVs).
   If the operator's environment has the fixture suite, extend it; each new
   command needs a case dir + reference fixture.

Random-number-dependent results (bootstrap, simulation) can only match
within simulation error across engines — report as such; never chase
digit-equality there.

**With no native engine**, the only references are the authors' logs and the
printed tables. A difference from them is then unattributed: it may come from
the paper, the deposit, or the translation, and nothing in hand can tell
which. Report it as "differs under translation, native run not available",
with both numbers. Never waive it: every waiver class rests on a Stata re-run
that cannot be made, and the translator would be excusing its own work.
Never report it as the paper failing to reproduce either; in a `review` run
it is not `NONREPRODUCED`, which needs the unmodified code to have been run.

### 6. Report

Per-file, not per-run: for each translated file list the commands it used,
the mapping applied, verified matches (with tolerances), documented
convention differences (what differs and why), and open gaps. A translation
that silently differs is worse than one that loudly fails — every
difference lands in the report or in the package's waiver list (`EXPECTED`,
one line per record with its reason). The waiver list exists only where a
harvested Stata reference does; without one, every difference goes in the
report.
