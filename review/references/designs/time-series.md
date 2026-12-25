# Time-series and trending-levels designs

Design-specific trigger, checklist, synthesis record, and tested R/Stata unit-root and cointegration code for regressions on trending or highly persistent time series. Cross-design core: `../design-matrix.md`; full source-audited protocols: `../methods/spurious_regressions_guide.md` and `../methods/spurious_space_time_unified_guide.md`.

## Trigger and checklist

Trigger: any headline or mechanism result regresses one **trending or highly persistent time-indexed series** on another (aggregate GDP, prices, wages, skill premia, money, population, national ratios, indices, market-integration price gaps), or a structural/calibrated model is fitted to such trending aggregates over time. Fires alongside `panel-diagnostics` for dynamic panels and alongside `cross-sectional-diagnostics` for market-access designs with time-indexed price series. Does NOT fire for pure spatial cross-sections, geographic RDDs, or DiD/event studies with no aggregate time-series relationship in levels — temporal and spatial spurious-regression batteries are distinct, and SPUR/SCPC never substitutes for this one. For a panel it fires only where the time dimension is long enough to test persistence (as a guide, 20 or more consecutive periods per unit); in a shorter panel a unit-root test has no power, so persistence is left to `panel-diagnostics`.

Core:
- Integration order on each series in levels and first differences via **opposite-null** tests (ADF/PP $H_0$: unit root; KPSS $H_0$: stationarity) with deterministics matched to the claim (and the alternate deterministic case as sensitivity); test differences to exclude $I(2)$; classify the *evidence*, not the series.
- Endogenous-break unit-root test (Zivot–Andrews) with selected date and break-valid critical values; its null has no break, so a rejection is not proof of stationarity and is confirmed with a test that allows a break under the null (Lee–Strazicich).
- Cointegration when outcome and regressor(s) are $I(1)$: residual test (Engle–Granger and/or Phillips–Ouliaris) **with MacKinnon / Phillips–Ouliaris response-surface critical values matched to the number of stochastic regressors and deterministic case — never ordinary ADF/KPSS tables**; system test (Johansen trace with VAR order, deterministic case, rank); and **reversed-null** test (Shin on Stock–Watson DOLS residuals with Shin's own critical values).
- Granger–Newbold $R^2$-vs-Durbin–Watson fingerprint for every levels specification.
- Coefficient survival under iterative Prais–Winsten (report $\hat{\rho}$, before/after coefficient, SE, DW, and $\rho$-grid path) and first differences with Newey–West HAC SEs (and FM-OLS/DOLS for $I(1)$ long-run levels coefficients).
- Order-agnostic ARDL/ECM bounds test (Pesaran–Shin–Smith), counting all regressors in the tested levels relationship in $k$ (including $I(0)$, excluding lagged dependent variable and deterministics) and matching the deterministic case.
- Out-of-sample validation on a frozen training window (holdout RMSE and $R^2_{\text{OOS}}$ against a pre-declared benchmark including a random walk for persistent series), with both forecasts given the same information: the frozen static fit against the last training observation projected forward, and an error-correction model against a one-step random walk. Losing to a random walk counts against a long-run relation only if a simulated true relation at the estimated speed of adjustment would seldom lose.

Conditional:
- Break-robust cointegration (Gregory–Hansen / Maki) when a regime shift in the long-run relation is plausible.
- Persistence-matched **noise-regressor placebos** where feasible (how often an unrelated series with matched length, missingness, drift, volatility, and persistence reproduces the published coefficient/*t*/$R^2$).
- **Calibrated size-and-power Monte Carlo — mandatory at short $T$ ($T \lesssim 40$) and before citing any non-rejection at any $T$:** no-cointegration tests can have near-zero power (~1%) at short $T$ (underpowered non-rejection = no evidence); Shin is undersized at short $T$ with weak persistence and oversized at high residual persistence (weigh rejections against size MC at observed $\hat{\rho}$); Engle–Granger with a constant only can be mildly oversized when both series drift and loses power when only one does, so include a trend where the series drift; fitted residuals are not stationary by construction and require critical values accounting for estimation/selection (calibrate the full procedure if standard tables do not cover it); under cross-sectional dependence use Pesaran CIPS (`xtcips`/`pescadf`), never first-generation `xtunitroot` tests.

## Time-series synthesis record

Trigger: `time-series-diagnostics` fired. Do not count test statistics as independent votes when they reuse the same residuals or assumptions; organize the verdict by distinct identifying information:

| Evidence class | Question it answers |
|---|---|
| Opposite-null unit-root tests (ADF/PP vs KPSS, + Zivot–Andrews) | Is each series stationary, integrated, or unresolved? |
| Residual + system + reversed-null + break cointegration tests | Is any stable long-run combination supported? |
| $R^2$ beside Durbin–Watson | Does the levels fit show the Granger–Newbold fingerprint? |
| Prais–Winsten and first differences | Does a relation survive removal of persistence (the short-run response, not the long-run coefficient)? |
| ARDL/ECM bounds test | Is a levels relation supported without an exact $I(0)$/$I(1)$ call? |
| Holdout + noise placebos | Does it work beyond its own data; can matched noise reproduce it? |
| Calibrated Monte Carlo | Which rejections/non-rejections are informative at this $T$? |

A defensible long-run relationship rests on convergence across these classes: stationary residuals or positive cointegration evidence, ARDL bounds $F$ above its upper $I(1)$ bound and bounds $t$ more negative than its upper bound ($t < t_U < 0$; PSS 2001, Cases I, III, V only), stable corrected estimates, and acceptable holdout performance. The holdout is always attempted and reported; where the calibrated Monte Carlo shows that a true relation at the estimated speed of adjustment would often fail it (a short $T$ is one cause; slow adjustment against a one-step random walk is another, and a longer holdout does not cure it), a poor holdout limits the finding and does not defeat it. An underpowered element limits the finding rather than defeating it if a powered element supports it. Where cointegration is supported, judge the long-run coefficient on DOLS or FM-OLS and on the error-correction term, not on the first-difference coefficient, which estimates the short-run response and need not match it. When classes disagree, report the disagreement — a high in-sample $R^2$ never resolves it. Record every load-bearing series's integration order explicitly (module GATE).

## Software recipes: unit-root and cointegration battery

Preserve the paper's sample, spacing, deterministics, and lags (a non-consecutive "annual" series breaks every method below). Never use raw `ur.df` or `urca::punitroot` (`niv = 1`) tables for Engle–Granger residuals (`../construction-validity.md`; `check_inference.py` warns on `ur.df()` without `.urcval`).

**R** (`urca`, `tseries`, `dynlm`, `ARDL`, `prais`, `lmtest`):

```r
library(urca); library(tseries); library(ARDL); library(prais); library(lmtest)
# 1. Integration order — opposite nulls, levels and first differences
pmax <- floor(12 * (length(y) / 100)^0.25)   # without lags=, AIC searches only 1 lag
summary(ur.df(y, type = "trend", lags = pmax, selectlags = "AIC"))  # H0: unit root; never tries 0 lags
summary(ur.pp(y, type = "Z-tau", model = "trend"))                  # H0: unit root
summary(ur.kpss(y, type = "tau"))                                   # H0: trend-stationarity
summary(ur.za(y, model = "both"))                                   # one endogenous break
# 2. Cointegration — MacKinnon response-surface CVs via urca:::.urcval (NOT summary(ur.df) / punitroot)
# Deterministic case for drifting series: constant + trend in the cointegrating regression (= Stata `egranger y x, trend`).
# For series without drift use lm(y ~ x) with itv = 2 (= Stata `egranger y x`); keep R and Stata on the same case.
tt <- seq_along(y)
eg <- lm(y ~ x + tt); e <- resid(eg)
adf_eg <- ur.df(e, type = "none", lags = floor(12 * (length(e) / 100)^0.25), selectlags = "AIC")
# niv = total variables in cointegrating regression (outcome + stochastic regressors); itv = 1/2/3 (none/const/trend)
urca:::.urcval(arg = adf_eg@teststat[1], nobs = length(e), niv = 2, itt = 1, itv = 3, nc = 2)
po.test(cbind(y, x))                                                # Phillips–Ouliaris (constant only: tseries has no trend case)
# Johansen, restricted trend (= Stata trend(rtrend)); ecdet = "none" when the series drift but the relation has no trend (= trend(constant))
summary(ca.jo(cbind(y, x), type = "trace", ecdet = "trend", K = 2))
# 3. Order-agnostic bounds (Pesaran–Shin–Smith)
m <- ardl(y ~ x, data = d, order = c(2, 2))
bounds_f_test(m, case = 3); bounds_t_test(m, case = 3)              # t-bounds in Cases 1, 3, 5 (t < t_U < 0)
# 4. Prais–Winsten AR(1) FGLS & Durbin–Watson beside R^2
summary(prais_winsten(y ~ x, data = d, index = "year"))
dwtest(lm(y ~ x))                                                   # the levels specification itself, not the trend-augmented eg
```

For Shin's reversed-null ($H_0$: cointegration), estimate the cointegrating vector via Stock–Watson DOLS (`dynlm` with leads/lags of $\Delta x$), compute the KPSS-type statistic on DOLS residuals, and evaluate against **Shin (1994) critical values** for the number of stochastic regressors (never `ur.kpss`). Gregory–Hansen / Maki break-robust cointegration: community `gregory.hansen` / `maki.cointegration` packages or hand-coded with recomputed CVs.

**Stata:**

```stata
dfuller y, trend lags(2)           // H0: unit root (ADF)
pperron y, trend                   // H0: unit root (Phillips–Perron)
kpss y, trend                      // H0: stationarity (reversed null)
dfgls y                            // ADF-GLS, efficient at short T
zandrews y, break(both)            // one endogenous break
egranger y x, trend                // Engle–Granger, constant + trend (community egranger); = R lm(y ~ x + tt), itv = 3; drop `trend` for series without drift
vecrank y x, trend(rtrend) lags(2) // Johansen trace rank, restricted trend (= R ecdet = "trend"); trend(trend) would add a quadratic trend in the undifferenced data
                                   // use trend(constant) when the series drift but the relation has no trend (= R ecdet = "none")
ardl y x, lags(2 2) ec             // ARDL/ECM; estat ectest for bounds
prais y x, rhotype(regress)        // prints original & transformed DW itself (estat dwatson fails)
```
