# Software examples

Implementation illustrations for cross-design tools; design-specific recipes live alongside their check records under `designs/` (indexed below). Confirm syntax against installed versions, inspect returned objects, and validate on the reproduced anchor or a known test case.

**Find the estimand the estimator was built to produce — do not stop at the default printout.** Specialized packages surface specific target quantities outside default console output (`rd2d` reports a weighted boundary average treatment effect, not only a per-point curve; `sensemakr` reports robustness values; `rwolf` reports dependence-adjusted *p*-values). Read enough of the method reference to extract the quantity the reader needs.

## Find the original application first

Infer the application from the deposit before translating:

| Evidence | Likely application |
|---|---|
| `.do`, `.ado`, `.dta`, `.ster`, `.gph` | Stata |
| `.R`, `.Rmd`, `.Rproj`, `renv.lock` | R |
| `.m`, `.mat`, MATLAB project files | MATLAB |
| `.sas`, `.sas7bdat` | SAS |
| `.py`, notebooks, environment files | Python |
| `.jl`, `Project.toml`, `Manifest.toml` | Julia |

Confirm with readmes, launch scripts, logs, and saved outputs; mixed-language packages may need multiple applications. Search the local machine beyond `PATH` first:

```sh
type -a stata-mp stata-se stata 2>/dev/null
type -a R Rscript matlab python3 julia 2>/dev/null
```

On macOS, search application bundles and invoke the binary inside `.app/Contents/MacOS/` (Stata often lives under `/Applications/StataNow/StataSE.app`):

```sh
mdfind "kMDItemFSName == 'Stata*'c"
mdfind "kMDItemFSName == 'MATLAB*'c"
find /Applications ~/Applications -maxdepth 2 -name "Stata*.app" -o -name "MATLAB*.app" 2>/dev/null
/Applications/StataNow/StataSE.app/Contents/MacOS/stata-se -b do script.do
/Applications/MATLAB_R2023b.app/Contents/MacOS/MATLAB -batch "run('script.m')"
```

On Windows PowerShell:

```powershell
Get-Command StataMP-64.exe, StataSE-64.exe, Stata-64.exe -ErrorAction SilentlyContinue
Get-ChildItem 'C:\Program Files' -Directory -Filter 'Stata*' -ErrorAction SilentlyContinue
```

Inspect shell config, environment modules, package managers, containers, and launch scripts; record locations checked, chosen executable, version/edition, and licence status. Do not install or activate software without authorization; request permission if a sandbox blocks an installed executable; translate only after exhausting and logging native search. When Stata or MATLAB is genuinely absent, use the `code-translator` skill (if installed) to scan commands (`scripts/scan_package.py`), query `references/ports.sqlite` (`scripts/ports.py`), and draw on its bundled R/Python port library (`lib/common.R`, `lib/common.py`) or write Octave shims per its recipes, keeping author defects intact and verifying against author logs and print.

## Shared cross-design idioms

### Assignment-level clustered covariance

Retain the authors' estimator where possible and change only the inference level first; verify small-sample and degrees-of-freedom conventions.

```stata
regress outcome treatment controls, vce(cluster assignment_id)
tab assignment_id
```

```r
fit <- fixest::feols(outcome ~ treatment + controls | fixed_effect,
                     data = d, cluster = ~assignment_id)
```

```python
clustered = fitted.get_robustcov_results(
    cov_type="cluster", groups=data["assignment_id"],
    use_correction=True, df_correction=True,
)
```

### Leave-one-group-out

Preserve the original sample rule inside each iteration and save results to a table:

```stata
levelsof region_id, local(regions)
foreach r of local regions {
    quietly regress outcome treatment controls if region_id != `r', ///
        vce(cluster assignment_id)
    display "LOO,region_id,`r'," _b[treatment] "," _se[treatment] "," e(N)
}
```

### Multiple testing (Holm and Romano–Wolf)

Holm requires the full predeclared family of raw *p*-values and does not exploit dependence through resampling like Romano–Wolf:

```r
adjusted <- p.adjust(unadjusted_p_values, method = "holm")
```

```python
from statsmodels.stats.multitest import multipletests
rejected, adjusted, _, _ = multipletests(unadjusted_p_values, alpha=0.05, method="holm")
```

```stata
* Inspect installed rwolf/rwolf2 syntax for clustering, resampling, and null options
rwolf outcome1 outcome2 outcome3, indepvar(treatment) ///
    controls(control1 control2) reps(9999) seed(20260723)
```

### Equivalence and three-sided tests (`tsti` and `eqtesting::tst`)

Method and bound-setting rules: `methods/fitzgerald_2026_equivalence_testing.md` and `claim-grading-cases.md` §5. Read conclusions from the equivalence interval (ECI, inside bounds → practically zero) and classic CI (outside bounds → practically significant), never from the "TST confidence interval". Where the design's inference is not a *t* interval (wild bootstrap, RBC RD, Anderson–Rubin), take the method's own 90 per cent interval directly instead of `tsti`/`tst`.

```stata
* tsti (SSC v1.0.0): pass evaluated numeric bounds and design df (e(df_r) = G - 1 under cluster;
* ivreg2 sets e(df_r) only with small). Bad input exits rc 0 with empty r() -> assert catches it.
regress outcome treatment controls, vce(cluster assignment_id)
tsti `=_b[treatment]' `=_se[treatment]' -0.05 0.05, df(`=e(df_r)')
local eci_ub = real("`r(ECI_UB)'")   // r() macros are strings; table header prints "z" even with df()
assert !missing(`eci_ub')
```

```r
# CRAN eqtesting 0.1.1: scalar ROPE = symmetric +-half-width; omit df only for normal tests
ct <- fixest::coeftable(fit)
res <- eqtesting::tst(estimate = ct["treatment", "Estimate"],
                      se = ct["treatment", "Std. Error"],
                      ROPE = c(-0.05, 0.05),
                      df = fixest::degrees_freedom(fit, "t"), plot = FALSE)
res$bounds; res$test; res$conclusion
# Sanity check: tst(0.02, 0.1, ROPE = 0.2, df = 100) -> ECI [-0.146, 0.186]
```

### Bayesian bootstrap and normal-approximation check (`bayesboot`, `rwgen bayes`, `sk_distance.py`)

Checked in StataNow 19.5. Method and limits: `methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md`. Take quantiles from saved replicates, never from `bayesboot`'s printed normal-based CI (`iweight` makes `regress` print N = 0 and missing df — read coefficients, not per-replicate SEs; `bayesboot` has no `cluster()`/`strata()`). To audit an authors' own `bootstrap`, re-run with `saving()`, then count `e(N_misreps)` and exact-zero replicates.

```stata
* Commands accepting iweights (regress, most ML): id(cluster_id) = cluster-constant weights
bayesboot b = _b[treatment] r = (0.42/_b[treatment]), reps(10000) rseed(20261106) ///
    id(cluster_id) saving(work/logs/bb_reps, replace): regress outcome treatment controls
assert e(N_misreps) == 0

* areg and xtreg, fe refuse iweights -> generate weights and loop with aweights (reghdfe too)
rwgen bayes w, reps(10000) id(cluster_id) rseed(20261106)
tempname h
postfile `h' b using work/logs/bb_reps_fe, replace
forvalues j = 1/10000 {
    quietly areg outcome treatment controls i.year [aweight = w`j'], absorb(unit_id)
    post `h' (_b[treatment])
}
postclose `h'
```

Export saved `.dta` replicates to CSV and compare with the printed normal (one `--claim` per bound read off the printed interval):

```sh
python3 ../scripts/sk_distance.py --replicates bb_reps.csv --column r \
    --estimate <printed> --se <printed SE> --claim below:14 --plot pp.png
```

### Variance decomposition (Shapley / LMG only)

Denominator and forbidden-substitute rules: `design-matrix.md` (Magnitude, significance, and variance decomposition record). Never substitute partial $R^2$, nested $\Delta R^2$, or $\eta^2$, and never divide by $R^2$ (`rela = TRUE`).

```r
relaimpo::calc.relimp(fit, type = "lmg", rela = FALSE)   # sums to R^2; never rela = TRUE
```

`domir` generalizes dominance analysis to other model classes and block decompositions; Stata community `shapley2` covers the basic case. In Python/Julia or any weighted/FE specification where packages mishandle weights or FEs, hand-code exact LMG by weighting each subset $S$ of the other $p-1$ blocks by $|S|!(p-|S|-1)!/p!$ (an unweighted subset average is not Shapley/LMG) and reconcile against a known case. Convert within-FE shares to total-variance units by multiplying by $\text{SST}_{\text{within}}/\text{SST}_{\text{original}}$ on the same sample and weights (accounting separately for FE). On collapsed cell regressions, divide by **individual-level** total SS from microdata (`lmg[block] / tss_individual`, never `/ r2_full` or `/ tss_cells`). If it cannot be computed here, mark `BLOCKED` with the reason — never invent a `PROXY`.

### Nonparametric functional form (`binsreg`, `nprobust`, `lpdensity`)

Replace eyeballed scatters for linearity, monotonicity, or distributional shape claims with formal inference:

```r
library(binsreg); library(nprobust); library(lpdensity)
binsreg(y, x, w = controls)                       # binscatter + confidence/uniform bands
binstest(y, x, w = controls, testmodelpoly = 1)   # H0: linear (reject => form matters)
binspwc(y, x, by = group)                         # pairwise curve comparison across groups
lprobust(y, x); kdrobust(x)                       # local-polynomial regression / kernel density with RBC bands
lpdensity(data = x)                               # boundary-adaptive local-polynomial density
```

Stata: `binsreg y x controls`, `binstest`, `binspwc`. Reach for `lspartition` or `lpcde` only when series regression or conditional density is the paper's object (`portsort` is finance-specific and normally `NOT_APPLICABLE`).

### Source accounting (`../scripts/source_accounting.py`)

Frisch–Waugh–Lovell decomposition across natural groups with mandatory within/between split and opposite-sign cancellation flags (`design-matrix.md`, Source-accounting record):

```sh
# OLS / DiD / panel / RCT / time series (single or multi-outcome same-sample):
python3 <review skill>/scripts/source_accounting.py \
    --data work/data/est.csv --mode ols --x treat --y mediator,outcome \
    --controls c1,c2 --fe unit_fe,year_fe --group cohort \
    --csv work/results/sa_ols.csv --json work/results/sa_ols.json

# IV / fuzzy RDD (first-stage vs reduced-form numerator alignment):
python3 <review skill>/scripts/source_accounting.py \
    --data work/data/est.dta --mode iv --z instr --d endog --y outcome \
    --controls c1,c2 --fe region --weights kw --group group_id \
    --csv work/results/sa_iv.csv --json work/results/sa_iv.json

# Across-link comparison between two separate regressions / tables:
python3 <review skill>/scripts/source_accounting.py \
    --compare work/results/sa_mech.json work/results/sa_headline.json \
    --json work/results/sa_compare.json
```

### Symbolic and numerical algebra checks (SymPy + NumPy)

Verify every load-bearing closed-form derivation, FOC, comparative static, decomposition, and reviewer-proposed correction in a saved script — never in prose alone. Pair symbolic manipulation with randomized and boundary numerical evaluation: `sympy.simplify` can miss zero on radicals/logs or apply complex principal-branch rules when domain flags are omitted, while single "nice" test points (e.g. all parameters equal to 1 or 2) hide errors behind accidental cancellations.

```python
import numpy as np
import sympy as sp
from scipy.optimize import minimize

# 1. Declare exact paper domains and derive independently from primitives
a, b = sp.symbols("a b", positive=True, real=True)
s = sp.Symbol("s", positive=True, real=True)   # paper domain: s > 1
x = sp.Symbol("x", positive=True, real=True)
obj = a * x**(1 - 1/s) - b * x          # primitive objective (domain: s > 1)
x_star = sp.solve(sp.diff(obj, x), x)[0]
printed = ((a / b) * (1 - 1/s))**s      # paper's printed closed-form claim

diff_sym = sp.simplify(x_star - printed)
ratio_sym = sp.simplify(x_star / printed)  # spots dropped constant factors immediately

# 2. Seeded asymmetric randomized + near-boundary numerical check & gradient check
f_der = sp.lambdify((a, b, s), x_star, "numpy")
f_prt = sp.lambdify((a, b, s), printed, "numpy")
rng = np.random.default_rng(20261223)
A = 10.0**rng.uniform(-1, 1, 100)
B = 10.0**rng.uniform(-1, 1, 100)
S = np.concatenate([rng.uniform(1.05, 8.0, 96), [1.001, 1.01, 12.0, 20.0]])  # include edges
val_der, val_prt = f_der(A, B, S), f_prt(A, B, S)
# Scale relative errors by true value (never floor at 1e-12 on underflowed points); assert finite non-underflowed draws
mask = np.isfinite(val_der) & (np.abs(val_der) > 1e-300)
assert np.all(mask), "adjust parameter draw range to avoid float64 underflow/overflow"
rel_err = np.max(np.abs(val_der[mask] - val_prt[mask]) / np.abs(val_der[mask]))

# Central finite-difference check on a claimed comparative static dx*/da:
dx_da_printed = sp.lambdify((a, b, s), sp.diff(printed, a), "numpy")
eps = 1e-6 * A
fd = (f_der(A + eps, B, S) - f_der(A - eps, B, S)) / (2 * eps)
g_prt = dx_da_printed(A, B, S)
gmask = np.isfinite(fd) & (np.abs(fd) > 1e-300)
grad_err = np.max(np.abs(fd[gmask] - g_prt[gmask]) / np.abs(fd[gmask]))

# 3. Counterexample search for a sign/inequality claim g(theta) >= 0 on stated bounds
# Minimize g over the stated hypothesis region from several seeded starts. A point is a
# counterexample only if every stated hypothesis holds there; finding none proves nothing.
# res = minimize(g_fn, x0, bounds=stated_bounds, method="L-BFGS-B")
# counterexample = hypotheses_hold(res.x) and g_fn(res.x) < -1e-9
```

Check any proposed corrected formula with the same randomized/boundary block before citing it in a report.

## Design-specific software recipes

| Design family | File (checklist + record + code + docs) |
|---|---|
| Few clusters (`summclust`, `boottest` WCR-S, `fwildclusterboot`, `wildboottest`, collapse tests) | `designs/few-clusters.md` |
| Spatial dependence (`spur`/`scpc`, `spuR`/`scpcR`, Kelly `spatInfer`, CKK `prewhiten.R` + `conley_bartlett.R`, `conleyreg`, `acreg`) | `designs/spatial.md` |
| Regression discontinuity (`rdrobust`, `rdplot`, `rddensity`, `rdbounds`, `rdpower`, `rdmulti`, `rdhte`, `rdlocrand`, `rd2d`) | `designs/rdd.md` |
| OVB sensitivity (`sensemakr`, `iv.sensemakr`) | `designs/ovb-controls.md` |
| Time series (`urca`, `tseries`, `ARDL`, `prais`, Stata `dfuller`/`kpss`/`egranger`/`ardl`/`prais`) | `designs/time-series.md` |
| DiD & synthetic control (`csdid`, `honestdid`, `eventstudyinteract`, `pretrends`, `scpi`) | `designs/did-panel-sc.md` |
| IV & shift-share (`ivreg2`, `weakivtest`, `weakiv`, `ssaggregate`) | `designs/iv-shift-share.md` |

## Primary documentation (shared packages)

- Stata `rwolf`: Clarke, Romano, and Wolf, "The Romano–Wolf Multiple-Hypothesis Correction in Stata," *Stata Journal* 20(4), 2020.
- Python clustered covariance: installed `statsmodels` API documentation.
- `binsreg`: Cattaneo, Crump, Farrell, and Feng, "On Binscatter," *American Economic Review* 114(5), 2024; software in companion *Stata Journal* article.
- `nprobust`: Calonico, Cattaneo, and Farrell, "nprobust: Nonparametric Kernel-Based Estimation and Robust Bias-Corrected Inference," *R Journal* 11(2), 2019.
- `lpdensity`: Cattaneo, Jansson, and Ma, "lpdensity: Local Polynomial Density Estimation and Inference," *Journal of Statistical Software* 101(2), 2022.
