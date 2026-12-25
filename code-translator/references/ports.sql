BEGIN TRANSACTION;
CREATE TABLE commands (
  cmd TEXT PRIMARY KEY,          -- as written in the command map, e.g. "areg y x, absorb(fe) vce(cluster fe)"
  keyword TEXT NOT NULL,         -- the Stata command word(s) it covers, space-separated, e.g. "areg"
  section TEXT NOT NULL,         -- Estimation | Data commands | MATLAB
  class TEXT NOT NULL,           -- OPEN | PARTIAL | GAP | SHIM
  target TEXT, notes TEXT, position INTEGER);
INSERT INTO "commands" VALUES('`regress y x, vce(robust)`','regress reg','Estimation','OPEN','`stata_reg()` in the library (R and Python), any VCE (`iid`, `robust`, `cluster`, `hc2`, `hc3`), weight (`aw`/`pw`/`fw`) and rhs (`i.`, `c.`, `#`, `##`). Without the library: `fixest::feols(y ~ x, vcov=''hetero'')` / statsmodels OLS `cov_type=''HC1''`','F is Wald on robust V; `ll_0` = null model on estimation sample; `e(rank)` = numerical rank of V (F2); rss below 1e-14 of tss is reported as 0, and `e(sum_w)` is posted on every fit (F2)',1);
INSERT INTO "commands" VALUES('`regress y x, vce(cluster g)`','regress reg','Estimation','OPEN','`stata_reg(..., cluster=''g'')` in the library (R and Python). Without the library: `feols(vcov=~g)` / pyfixest `CRV1`','`df_r = G-1`; `N_clust` = used-cluster count; `e(rank)` = numerical rank of V (at most G-1), F missing when rank < k (F2)',2);
INSERT INTO "commands" VALUES('`reghdfe y x, absorb(fe) vce(cluster g)`','reghdfe','Estimation','OPEN','`reghdfe_stata()` in the library (R and Python): Kaczmarz/CG solver, cyclic singleton drop, multiway CGM cluster VCE + PSD clamp, absorbed slopes `a#c.x`. Or `feols(y ~ x | fe, vcov=~g, ssc=ssc(adj=T, fixef.K=''nested'', cluster.adj=T))` + `vcov_fe_stata()`','`_cons = mean(m$sumFE)`; `vcov_fe_stata()` gives exact `_cons` V row/col; rmse dof = `Σnfe_i-(n_fe-1)` less mobility groups, and an FE nested in the cluster variable costs nothing (`fixef.K=''nested''`); `reghdfe_stata(df, "y", c("x1", "i.year"), c("id", "year", "id#c.trend"), cluster = c("id", "year"), weight = "w", wtype = "aweight")` covers multiway clustering and absorbed slopes (F6). `reghdfe_stata()` drops zero-weight rows, takes `wtype = ''fweight''` (N = Σw; a singleton is a level whose total frequency is 1), `fes = character(0)` for `noabsorb`, `cluster = ''a#b''`, and `''a##c.x''` as ONE absvar; collinear regressors are decided by reghdfe''s own ordered invsym on the partialled X''X, not regress''s rule (x1 x2 x3 = x1 − 2·x2 → `o.x3`); it posts every e() scalar reghdfe posts (incl. `ll`, `ll_0`, `mss`, `tss_within`, `r2_a_within`, `ic`, `N_clust1/2`). Do not hand-build fixest calls for weights, collinear designs or interaction absvars (adv-reghdfe-a/b/c, 10/10 R and Python). Python `feols`/`fepois` route: pyfixest 0.60 orders the absorbed effects by a hash-seeded set; loading the port library (its `reghdfe` module) patches pyfixest to keep formula order, so call `pf.feols`/`pf.fepois` only after the library is loaded (J9).',3);
INSERT INTO "commands" VALUES('`areg y x, absorb(fe) vce(cluster fe)`','areg','Estimation','OPEN','`stata_areg()` in the library (R and Python), any `version`, weight and VCE. Without the library: `feols(..., ssc=ssc(adj=T, fixef.K=''full'', cluster.adj=T), fixef.rm=''none'')` / pyfixest `k_fixef=''full'', fixef_rm=''none''`','`fixef.K=''full''` + `vcov_fe_stata()` matches `areg` b, V, and F; `areg` keeps singleton groups, fixest/pyfixest drop them by default (F4). `stata_areg()` posts e(rank) as Stata counts it (iid/robust: the columns invsym keeps in V; cluster: a pivot below 1e-9 of V''s largest diagonal drops), reports rss = 0 below 1e-14 of tss under iid/robust, and names interaction cells factor-first, `2.occ#c.x1` (F4, B8; adv-areg-b, adv-areg-d, adv-fe-areg-d)',4);
INSERT INTO "commands" VALUES('`xtreg y x, fe vce(cluster id)`','xtreg xtreg_fe','Estimation','OPEN','`xtreg_fe_stata()` in the library (R and Python), any `version`, weight (`aw`/`pw`/`fw`), VCE (`conventional`, `robust`, `cluster`) and rhs (`i.`, `c.`, `#`). Without the library: `feols(y ~ x | id, vcov=~id, fixef.rm=''none'')` + `vcov_fe_stata()`','`xtreg` keeps singleton panels (fixest drops them by default: N, N_g, `_cons`, V, sigma_u all change); `vce(robust)` = `vce(cluster id)`; with the default VCE `e(df_m)` = N_g-1+k, under robust/cluster `df_m` = rank-1; `sigma_e = sqrt(rss/(N-K-G))`, `sigma_u = sd(ybar_i - xbbar_i)`, `rho = sigma_u^2/(sigma_u^2+sigma_e^2)`, `r2_b = cor(ybar, xbbar)^2`, `r2_o = cor(y, xb)^2` (F5, L4). `xtreg, fe` stops with r(199) when a weight varies within a panel and r(498) when panels are not nested within the cluster variable (judged on the estimation sample); `xtreg_fe_stata()` raises both (adv-xtreg-a).',5);
INSERT INTO "commands" VALUES('`ivreg2 y x (e = z), cluster(g)`','ivreg2','Estimation','OPEN','`ivreg2_stata()` in the library (R and Python; wraps `ivreg2r::ivreg2(small=FALSE)` in R, full transcription in Python)','KP `underid`→idstat, `weak_id_robust`→widstat, `overid`→J; `ivreg2_stata()` orders `b`/`V` as `(endog, exog, _cons)`, drops missing cluster/weight rows, and decides collinearity by ivreg2''s own sweep, `ivreg2_collin()` (G4, G5). `ivreg2_stata()` (R and Python, same arguments and return shape) takes factor terms in `exog`, `instr` and `partial`, `weight`/`wtype` (aweight/pweight/fweight), `small`, `vcov = ''iid''`, `nocon` and two-way `cluster = c(''g'', ''h'')`; it posts a collinear exogenous regressor as `o.x` (zero), drops a collinear instrument silently, and returns every e() scalar ivreg2 posts in `$scalars` (`df_r` only under `small`; `cd` is the minimum eigenvalue; G10). Two-way clustering, any number of endogenous regressors and any weight type: KP idstat/widstat/rkf follow ranktest (G11: standardised partialled Y and Z, a possibly non-PSD S₁ + S₂ − S₁₂ inverted by the sweep; rank-0 branch for one endogenous regressor, SVD branch for two or more). `[fw]` under robust or cluster: idstat/widstat/rkf come from the same ranktest port, and cd/cdf from it where ivreg2r posts none (two or more endogenous regressors). e(j)/e(jp) are missing whenever the robust/cluster S has rank below the instrument count (e(rankS) < e(rankzz)), exactly identified models included; under two-way clustering rank S can exceed the smaller cluster count, so J can be posted when e(N_clust) < L (G11). Any legal Stata name (`_Icity_2` from `xi`) may be passed (adv-ivreg2-h). Evidence: adv-ivreg2-a/b/c/d/e/g/h/i/j (10/10 R and Python; -i and -j also 30/30).',6);
INSERT INTO "commands" VALUES('`ivreghdfe y x (e = z), absorb(fes) cluster(g)`','ivreghdfe','Estimation','OPEN','`ivreghdfe_stata()` in the library (R and Python), or `feols(y ~ x | fes | e ~ z, vcov=~g)`','`ivreghdfe_stata(df, y, endo, exexog, inexog, absorb, cluster, wvar, robust)` (data frame first) posts the whole ivreg2 scalar set (idstat, widstat, j, cd, cdf, rkf, F, r2, …) in both twins: ivreghdfe is ivreg2 with `small` on the partialled variables, no constant, sdofminus for the absorbed dof (df_m = rankxx, partial_ct = partialcons = sdofminus, r2_a with N not N−1). The fixest + `.ivreghdfe_diag` route (a fixest fit as the first argument) is no longer needed for the diagnostics; `feols` alone lacks `idstat`/`j` (adv-ivreghdfe-a). Two-way clustering, any number of endogenous regressors: idstat/widstat/rkf follow ranktest on the partialled data (rank-0 branch for one endogenous regressor, SVD branch for two or more, the absorbed dof as sdofminus in rkf; G11). e(j)/e(jp) are missing when the robust/cluster S has rank below the instrument count, exactly identified models included (G11). `wvar` is an aweight: `[fw]` and `[pw]` ivreghdfe calls are not ported. Python `feols` route: load the library first (J9). Evidence: adv-ivreghdfe-a..d (10/10 R and Python; -c and -d also 30/30).',7);
INSERT INTO "commands" VALUES('`ivregress 2sls` / `gmm` / `liml`','ivregress ivreg','Estimation','OPEN','`ivregress_2sls_stata()`, `ivregress_gmm_stata()`, `ivregress_liml_stata()` and `ivregress_2sls_hac_stata()` in the library (R and Python)','Without `small`, iid σ² = RSS/N and robust/cluster V carry NO dof factor (no G/(G-1), no (N-1)/(N-K)): `AER::ivreg` + `vcovCL` defaults are wrong. Pass `small = TRUE` when the do-file says `, small` (or for old `ivreg`, G1, G2, G3). `ivregress_2sls_stata()` and `ivregress_liml_stata()` take factor terms and `weight`/`wtype`; `ivregress_gmm_stata()` takes no weights. A collinear exogenous regressor is posted `o.`, a collinear instrument dropped; under `small` e(chi2) is not posted (F is); e(kappa) is 1 for 2sls (adv-ivregress-a). `ivregress_gmm_stata(..., cluster = ''g'')` is `vce(cluster g)` with the weight matrix clustered as well (Stata gives the same b and J with or without `wmatrix(cluster g)`; adv-ivregress-b, probe24.do).',8);
INSERT INTO "commands" VALUES('`ivreg28` / unclustered `ivreg2`','ivreg2 ivreg28','Estimation','OPEN','`iv28_stata()` in the library (R and Python) for `ivreg28`; `ivreg2_stata(..., vcov=''iid'')` for unclustered `ivreg2`','Without `, small`, both report asymptotic (divisor `N`) V and `rmse`, Cragg-Donald F (`cdf`) and Sargan J. `ivreg2` 4.x: `idstat` = Anderson LM, posts `widstat`. `ivreg28` 2.1.22 (`iv28_stata()`): `idstat` = Anderson canonical-correlation **LR**, `-(N-dofminus)*ln(1-cc)`, and NO `widstat` (G6, A8)',9);
INSERT INTO "commands" VALUES('`xtivreg, fe` / `xtivreg2, fe`','xtivreg xtivreg2','Estimation','OPEN','`xtivreg_fe_stata()` for official `xtivreg, fe`; `xtivreg2_fe()`, `xtivreg2_fe_ls()` and `xtivreg2_fe_stata()` for `xtivreg2, fe` in the library (R and Python)','`xtivreg, fe` keeps singletons and uses `(G/(G-1))*((N-1)/(N-K-1))` (G7); `xtivreg2, fe` drops singletons and runs `ivreg2` on demeaned variables with `dofminus(N_g)` (G8). `xtivreg2, fe` keeps rows with a MISSING panel id as one more panel (its sample is a first ivreg2 run''s), refuses factor variables (r(101)), and with `cluster(c)` stops (r(198)) when more than one sample row lies outside its panel''s first c block (the "." panel counts); e(sigma_e) = √(rss/(N − N_g)); `xtivreg2_fe()` reproduces all of this (adv-xtivreg2-a). `xtivreg_fe_stata(..., cluster = NULL)` is the conventional VCE: V = σ_e²(X''P_Z X)⁻¹ with σ_e² = rss/df_rz, e(rank) = K+1 and e(chi2) tests all K+1 coefficients including `_cons`; the default (`cluster` = the panel variable) is vce(cluster panel); `tvar = NULL` when no lags are used; the Python twin''s argument order is R''s (`endog, exog, inst`) (adv-xtivreg-a).',10);
INSERT INTO "commands" VALUES('`sureg (y1 x1) (y2 x2) ...`','sureg','Estimation','OPEN','`sureg_stata()` and `sureg_full()` in the library (R and Python)','Common complete-case sample across equations; unadjusted `Sigma = (e''e)/N`; equation-prefixed `depvar:var` names; `rmse_m = sqrt(rss_m/N)`; `small`, `dfk`, `corr` (chi2_bp) ported; dfk2, isure, weights and constraints are not',11);
INSERT INTO "commands" VALUES('`logit` / `probit` / `ologit` / `oprobit`','logit probit ologit oprobit oglm','Estimation','OPEN','`logit_stata()`, `probit_stata()`, `ologit_stata()` and `oprobit_stata()` in the library (R and Python). Without the library: `glm(..., family=binomial)` + `vcov_probit_stata()`','`stata_perfect_pred()` separation + collinearity passes, `moptimize` NR stepper (`stata_logit_fit` / `stata_probit_fit`), observed-Hessian bread, `conventional`/`robust` (`N/(N-1)`)/`cluster` (`G/(G-1)`) VCE, `pweight`, `if`; returns fields for `predict_logit()` / `predict_probit()` (H1, H2, L6)',12);
INSERT INTO "commands" VALUES('`clogit` / `xtlogit, fe` / `xtlogit, re`','clogit xtlogit','Estimation','OPEN','`clogit_stata()`, `xtlogit_fe_stata()` and `xtlogit_re_stata()` in the library (R and Python), or `survival::clogit(y ~ x + strata(s))`','`e(N)` = rows in groups with outcome variation; `ll_0 = -Σ ln C(n_s, k_s)`; `clogit_stata()` evaluates the exact conditional likelihood by log-space DP and supports `cluster` VCE (H6); `xtlogit_re_stata()` runs 12-point adaptive Gauss-Hermite quadrature + `melogit`/`gsem` robust VCE',13);
INSERT INTO "commands" VALUES('`stset` + `stcox y, robust`','stcox stset','Estimation','OPEN','`survival::coxph(Surv(t, d) ~ x, ties=''breslow'', robust=TRUE)` * `N/(N-1)` in R; `stcox_robust()` in Python (`common.py`)','Stata defaults to `ties=''breslow''` (R defaults to `''efron''`) and scales the Lin-Wei sandwich VCE by `N/(N-1)`',14);
INSERT INTO "commands" VALUES('`poisson` / `nbreg` / `xtpoisson, fe` / `glm` / `ivpoisson`','poisson nbreg xtpoisson glm ivpoisson','Estimation','OPEN','`poisson_stata()`, `nbreg_stata()`, `xtpoisson_fe_stata()`, `glm_binomial_stata()`, `glm_poisson_robust_stata()` and `ivpoisson_gmm()` in the library (R and Python)','Stata ML robust VCE scales by `N/(N-1)` and cluster VCE by `G/(G-1)` (`xtpoisson, fe vce(robust)` clusters on panel with no dof factor, H5); `e(chi2)` = robust Wald `b''V⁻¹b`, NOT LR (H1, H3, L6)',15);
INSERT INTO "commands" VALUES('`ppmlhdfe`','ppmlhdfe','Estimation','OPEN','`fixest::fepois(ssc=ssc(adj=F,cluster.adj=T))` / `pyfixest.fepois(ssc=ssc(k_adj=F,G_adj=T))`','Automatically drops separated FEs like `ppmlhdfe`; uses `G/(G-1)` only (robust: `N/(N-1)`). For exact VCE parity (~7e-6 in fixest), build V from scores × `G/(G-1)` as in `count-ppmlhdfe`. Python: call `pyfixest.fepois` only after the port library is loaded, which pins pyfixest''s absorbed-effect order; a bare pyfixest script moves in the last bits with `PYTHONHASHSEED` (J9).',16);
INSERT INTO "commands" VALUES('`qreg y x` / `qreg2`','qreg qreg2','Estimation','OPEN','`qreg_stata()` and `qreg2_stata()` in the library (R and Python)','`qreg_stata(..., version = )` reproduces Barrodale-Roberts point estimates, Stata''s `e(q_v) = y_(floor((N+1)*tau))` and `e(sum_rdev)`, Hall-Sheather fitted-density VCE (`version >= 13`) and Stata 12 sparsity VCE (`version <= 12`, I7)',17);
INSERT INTO "commands" VALUES('`newey y x, lag(k) [force]`','newey','Estimation','OPEN','`newey_stata()` in the library (R and Python), or `sandwich::NeweyWest(adjust=TRUE)` for gap-free single series','`newey_stata(df, y, xvars, timevar, lag, panelvar = , scaled = )` pairs observations `l` time units apart (within each panel when `panelvar` is set), scales by `N/(N-k)`, and computes `e(rank)` and Wald `F` (I1, I2, L5). Collinearity is `_rmcoll`''s rule (in order, 1e-9 of the uncentred diagonal, A3); near that margin newey posts `o.x` with a filled V row, which is not reproduced',18);
INSERT INTO "commands" VALUES('`lincom` / `nlcom` / `test` / `testparm` / `margins` / `predict`','lincom nlcom test testparm margins predict','Estimation','OPEN','`lincom_stata()`, `nlcom_stata()`, `stata_test()`, `stata_testparm()`, `st_margins()`, `predict_regress()`, `areg_predict()`, `rh_predict()`, `ivreg2_predict()`, `predict_logit()`, `predict_probit()` in the library (R and Python)','Full post-estimation suite verified across 22 `post-*` synth cases (10/10 R and Python)',19);
INSERT INTO "commands" VALUES('`suest m1 m2, vce(cluster g)`','suest','Estimation','OPEN','`suest_regress_stata()` in the library (R and Python)','Stacks influence vectors on the union sample including `m_lnvar:_cons` (`ln(rss/(n-k))`) and scales by `G/(G-1)` (or `N/(N-1)`, I10)',20);
INSERT INTO "commands" VALUES('`did_imputation` / `eventstudyinteract` / `csdid` / `did_multiplegt`','did_imputation eventstudyinteract csdid csdid2 did_multiplegt did_multiplegt_dyn','Estimation','OPEN','`did_imputation_stata()`, `eventstudyinteract_stata()`, `csdid_stata()` and `dm_run()` in the library (R and Python)','Imputation DiD (`horizons`, `pretrends`, `minn`), Sun-Abraham IW (`e(V_iw)`), Callaway-Sant’Anna panel ATT(g,t), and de Chaisemartin-D''Haultfoeuille switchers DiD (`dm_run` with mt64 bootstrap)',21);
INSERT INTO "commands" VALUES('`synth` / `synth_runner`','synth synth_runner','Estimation','OPEN','`synth_stata()` and `synth_runner_stata()` in the library (R and Python)','Clean-room interior-point QP (`synth_pr_loqo`) + Nelder-Mead (`synth_nm`) + BFGS (`synth_fit`) and placebo-in-space `synth_runner_stata()` (`scm-synth`, `cov-synth-1`)',22);
INSERT INTO "commands" VALUES('`cgmreg`','cgmreg','Estimation','OPEN','`cgmreg_stata()` in the library (R and Python)','Includes `syminv_keep()` collinearity screen, `[aw]` weights, `N_clus*` counted on `touse`, `k_extra` for empty `xi:` levels, and `r2_a` from `regress, mse1` (F7)',23);
INSERT INTO "commands" VALUES('`acreg` / `ols_spatial_HAC` / `reg2hdfespatial` / `x_ols` / `x_gmm`','acreg ols_spatial_hac ols_spatial_HAC reg2hdfespatial x_ols x_ols2 x_gmm x_gmm2','Estimation','OPEN','`acreg_stata()`, `ols_spatial_hac_stata()`, `reg2hdfespatial_stata()`, `x_ols_stata()` and `x_gmm_stata()` in the library (R and Python)','`acreg_stata()` defaults to `bartlett = FALSE` (uniform kernel) and covers both 2SLS and OLS (`x_end = character(0)`, I3); `x_ols_stata()` computes in row blocks above 3,000 obs (I4); `reg2hdfespatial_stata()` pairs `iteralg_stata()` with Hsiang spatial HAC (I5). x_gmm has no optimiser (closed-form two-step GMM with Stata''s matrix `inv()`): an exactly singular design (zero or collinear regressor, zero or repeated instrument) is r(504), raised before the r(2000) for missing values, and ill-conditioned matrices are inverted as Stata does; Stata''s x_gmm.ado leaves `dis1..disD` and `zubar1..zubarK` in the data, so a second call without `cap drop dis* zubar*` is r(110) there, while the port creates no variables (adv-x-gmm-b)',24);
INSERT INTO "commands" VALUES('`moransi` / `spatwmat` + `spatgsa` / `spgrid` + `spkde`','moransi spatwmat spatgsa spgrid spkde','Estimation','OPEN','`moransi_stata()`, `spatgsa_stata()` and `spkde_stata()` in the library (R and Python)','Global Moran''s I (Vincenty and great-circle), Geary''s c, and 2D quartic kernel density',25);
INSERT INTO "commands" VALUES('`weakiv` / `rivtest` / `condivreg` / `plausexog` / `psacalc`','weakiv rivtest condivreg plausexog psacalc mypsacalc','Estimation','OPEN','`weakiv_stata()`, `plausexog_stata()` and `psacalc_stata()` in the library (R and Python)','Weak-IV `AR`/`K`/`J`/`CLR` tests, Conley, Hansen, and Rossi 2012 LTZ/UCI bounds, and Oster 2019 δ and β*',26);
INSERT INTO "commands" VALUES('`ivprobit` / `biprobit` / `tobit` / `heckman`','ivprobit biprobit tobit heckman','Estimation','OPEN','`ivprobit_stata()`, `biprobit_stata()`, `tobit_stata()` and `heckman_twostep_stata()` in the library (R and Python)','Two-step and MLE `ivprobit`, bivariate probit, censored `tobit`, and two-step/MLE `heckman` (including `doopt` first-step probit)',27);
INSERT INTO "commands" VALUES('`ebalance` / `nnmatch` / `teffects` / `cem` / `psmatch2`','ebalance nnmatch teffects cem psmatch2','Estimation','OPEN','`ebalance_stata()`, `nnmatch_stata()`, `teffects_nnmatch_stata()`, `teffects_ra_atet()`, `teffects_ipw_atet()`, `teffects_ipwra_atet()`, `cem_stata()` and `psmatch2_stata()` in the library (R and Python)','Entropy balancing (`_rmcoll, forcedrop`), Abadie-Imbens `nnmatch` and `teffects`, coarsened exact matching, and `psmatch2`',28);
INSERT INTO "commands" VALUES('`ssaggregate` / `bartik_weight` / `reg_ss` / `ivreg_ss`','ssaggregate bartik_weight reg_ss ivreg_ss','Estimation','OPEN','`ssaggregate_stata()`, `bartik_weight_stata()`, `reg_ss_stata()` and `ivreg_ss_stata()` in the library (R and Python)','Borusyak, Hull, and Jaravel 2022 shift-share aggregation, Goldsmith-Pinkham, Sorkin, and Swift 2020 Rotemberg weights, and Adão, Kolesár, and Morales 2019 shift-share OLS/2SLS',29);
INSERT INTO "commands" VALUES('`ineqdeco` / `sgini` / `shapley2` / `bfmcorr` / `swindex` / `icw_index`','ineqdeco sgini shapley2 bfmcorr swindex icw_index','Estimation','OPEN','`ineqdeco_stata()`, `ineqdeco_port()`, `sgini_stata()`, `shapley2_stata()`, `bfmcorr_stata()`, `swindex_stata()` and `icw_index_stata()` in the library (R and Python)','`bfmcorr_stata()` includes `thetalimit`/`minbracket` regrouping, household calibration and default `replace` (`ineq-bfmcorr-a1..a6`, 10/10 R and Python). `ineqdeco_stata()` is a one-line call of `ineqdeco_port(..., full = FALSE)`; both take `wtype = ''aweight''|''fweight''|''pweight''|''iweight''` and raise Stata''s r(402)/r(401)/r(459)/r(2000) from one sample rule (pass the if/in sample as df; adv-ineqdeco-c)',30);
INSERT INTO "commands" VALUES('`boottest` / `ritest` / `rwolf` / `wyoung` / `bootstrap` / `simulate`','boottest ritest rwolf rwolf2 wyoung bootstrap bsample simulate','Estimation','OPEN','`boottest_ols()`, `ritest_stata()`, `rwolf_stata()`, `wyoung_stata()`, `stata_bootstrap()`, `stata_bootstrap_cluster()` and `simulate_stata()` in the library (R and Python)','All reproduce Stata''s exact resampled statistics on `stata_rng()` (Stata''s 64-bit `mt64` Mersenne Twister + `bsample_plain()` / `bsample_cluster()`, K6)',31);
INSERT INTO "commands" VALUES('`lassoShooting` / `rlasso` / `pdslasso` / `ivlasso`','lassoshooting lassoShooting rlasso pdslasso ivlasso','Estimation','OPEN','`lasso_shooting_stata()`, `pdslasso_stata()` and `ivlasso_stata()` in the library (R and Python)','Belloni et al. shooting Lasso and Ahrens-Hansen-Schaffer post-double-selection OLS/IV (`cov-lasso-1`, `cov-rlasso-1`)',32);
INSERT INTO "commands" VALUES('`gmm` / `mixed` / `ml` / `nl` / `var` / `dfuller` / `felsdvreg` / `mmoulton`','gmm mixed xtmixed ml nl var dfuller felsdvreg mmoulton','Estimation','OPEN','`gmm_stata()`, `mixed_stata()`, `ml_maximize()`, `nl_stata()`, `var_stata()`, `stata_dfuller()`, `felsdvreg_stata()` and `mmoulton_stata()` in the library (R and Python)','Each verified 10/10 in R and Python against Stata in `cov-*` synth cases. `gmm_stata(vce = ''cluster'', cluster = )` for `vce(cluster)`; `nl_stata(version = 14)` for `nl` under `version` < 15 (H17), where `vce =` other than the default and `cluster =` are refused (not ported); `nl_stata(maxiter = NULL)` is Stata''s iteration limit (300 for the current nl, 16000 under `version` < 15) and reaching a limit is r(430) (H14, H17). Values a do-file passes to an `nl`/`ml` evaluator through `global`/`local` macros go through `.stata_macro_num()` (H18)',33);
INSERT INTO "commands" VALUES('`xi: <cmd> ... i.a i.a*x`','xi','Estimation','OPEN','`stata_xi()` in the library (R and Python), then the estimator on its varlist','`x <- stata_xi(df, "i.year*x i.region")`, then e.g. `stata_areg(x$df, "y", x$varlist, "fe", version = 10.1)`. Expands over the data in memory, not the estimation sample (B2); names, coding, stub collisions and repeats as `xi` (B3)',34);
INSERT INTO "commands" VALUES('`gsem`, `postbfm`, `spmat`, `xgmlt`; `xtreg, re` and RE panel models beyond `xtlogit, re` / `mixed`; `acreg`''s network/links/weights modes','gsem postbfm spmat xgmlt xtreg xtivreg xtpoisson acreg','Estimation','GAP','port needed','No library port yet; flag at intake and write a verified port if a package requires one',36);
INSERT INTO "commands" VALUES('`merge 1:1` / `m:1` / `1:m` / `m:m` / `joinby` / `append`','merge joinby append','Data commands','OPEN','`stata_merge()`, `merge_capture()`, `stata_joinby()` and `stata_append()` in the library (R and Python)','Byte-exact string and `NA` key matching, `_merge` 1..5 codes, `keep()`, `assert()`, `keepusing()`, `update`/`replace` (`cov-merge-1..8`, `cov-joinby-1`, `cov-append-1`, E7)',37);
INSERT INTO "commands" VALUES('`collapse` / `gcollapse`','collapse gcollapse','Data commands','OPEN','`stata_collapse()` in the library (R and Python)','Marks positive-weight sample once (L3, E8), `(sum)`/`(rawsum)` of all-missing is 0 (E9), Hyndman-Fan type-2 percentiles (`stata_quantile()`, E11), dataset-order wildcards and C-collation group sort (`cov-collapse-1`, `cov-gcollapse-1`)',38);
INSERT INTO "commands" VALUES('`egen` / `gegen`','egen gegen','Data commands','OPEN','`egen_key()`, `egen_total()`, `egen_mean()`, `egen_max()`, `egen_min()`, `egen_count()`, `egen_rank()`, `egen_pctile()`, `egen_rowtotal()`, `egen_rowmax()`, `egen_rowmean()`, `egen_if()`, `egen_cut()`, `egen_cut_group()`, `egen_pc()`, `egen_group_label()`, `egen_wtmean()`, `egen_mode()`, `egen_mode_max()`, `egen_sd()`, `egen_median()`, `egen_iqr()`, `egen_std()`, `egen_skew()`, `egen_kurt()`, `egen_mad()`, `egen_mdev()`, `egen_tag()`, `egen_nvals()`, `egen_rowmin()`, `egen_rownonmiss()`, `egen_rowmiss()`, `egen_rowsd()`, `egen_rowmedian()`, `egen_rowfirst()`, `egen_rowlast()`, `egen_rowpctile()`, `egen_anymatch()`, `egen_anycount()`, `egen_anyvalue()`, `gegen_group()`, `gegen_mean_w()` in the library (R and Python)','Missing `by`-keys form their own group in `egen` (dropped in `gegen group()` without `missing`), `egen total()`/`rowtotal()` return 0 on all-missing (`cov-egen-1..4`, `cov-gegen-1`, C4, E9, E10). Numeric egen functions (total, sum, mean, min, max, sd, rank, pctile, median, iqr, std, skew, kurt, mad, mdev, row*) on a string are r(109); `egen count()` accepts a string and counts non-empty values (case adv-errors-a). gegen''s total, sum, mean, max, min, count, sd, median, iqr, pctile, tag and group agree with egen''s on missing keys, all-missing groups and singletons, so the `egen_*` ports serve `gegen` calls (0 mismatches over 12 functions).',39);
INSERT INTO "commands" VALUES('`reshape long` / `reshape wide`','reshape','Data commands','OPEN','`stata_reshape_long()` and `stata_reshape_wide()` in the library (R and Python)','Orders `(i, j)` with `""` first for strings and missing last for numerics (`cov-reshape-1/2`, C5, E3)',40);
INSERT INTO "commands" VALUES('`expand` / `fillin` / `tsfill` / `duplicates`','expand fillin tsfill duplicates','Data commands','OPEN','`stata_expand()`, `stata_fillin()`, `stata_tsfill()`, `stata_duplicates_drop()` and `stata_duplicates_tag()` in the library (R and Python)','Each verified 10/10 in R and Python (`cov-expand-1`, `cov-fillin-1`, `cov-tsfill-1`, `cov-duplicates-1`)',41);
INSERT INTO "commands" VALUES('`destring` / `tostring` / `encode` / `recode`','destring tostring encode recode','Data commands','OPEN','`st_destring_replace()`, `st_destring_gen()`, `st_tostring()`, `st_encode()` and `st_recode()` in the library (R and Python)','`st_encode()` orders strings by byte value (C collation, E3); `cov-destring-1`, `cov-encode-1`, `cov-recode-1`',42);
INSERT INTO "commands" VALUES('`xtile` / `pctile` / `summarize, detail` / `winsor2` / `rangestat` / `reclink` + `nysiis`','xtile pctile summarize sum su winsor2 winsor rangestat reclink nysiis','Data commands','OPEN','`xtile_stata()`, `pctile_stata()`, `summarize_stata()`, `winsor2_stata()`, `rangestat_stata()`, `reclink_nysiis_stata()` and `nysiis_stata()` in the library (R and Python)','`xtile_stata()` and `pctile_stata()` use integer `N*j/nq` cutpoints (`cov-xtile-1/2`, `cov-pctile-1`, E11); `summarize_stata()` covers `aw`/`fw` moments and percentiles (`cov-summarize-detail`)',43);
INSERT INTO "commands" VALUES('`sort` / `bysort` / `unab` / `mi`','sort gsort bysort unab mi','Data commands','OPEN','`stata_sort()`, `stata_unab()`, `mi_set()`, `mi_register()`, `mi_drop()`, `mi_unset()`, `mi_stack()` in the library (R and Python)','Stata `sort` randomises tied keys (declare waivers, E1); `stata_sort()` sorts strings by byte value (`""` first) and numerics with missing last (C5, E3); `stata_unab()` expands wildcards and unique prefix abbreviations in dataset column order (B6, B7)',44);
INSERT INTO "commands" VALUES('`x > k` filters, `if flag`, `replace` float32, dates (`mdy`, `td`), panel lags (`L.`, `F.`, `tssmooth ma`), `pca`','if replace generate mdy td tsset xtset tssmooth pca','Data commands','OPEN','`st_gt()`, `st_ge()`, `st_lt()`, `st_le()`, `st_eq()`, `st_neq()`, `st_inrange()`, `st_cond()`, `stata_if_flag()`, `to_float32()`, `st_div()`, `st_log()`, `st_sqrt()`, `st_mdy()`, `st_td()`, `st_trim()`, `st_substr()`, `st_strlen()`, `st_locf()`, `center_stata()`, `lag_panel()`, `lag_panel_k()`, `tssmooth_ma()`, `pca_score_stata()` in the library (R and Python)','Stata missing `.` compares `> +Inf` (`st_gt`/`st_ge` are TRUE on missing, C1); bare `if flag` is TRUE on missing (`stata_if_flag()`, C2); `replace` on a float column rounds through `to_float32()` (D1)',45);
INSERT INTO "commands" VALUES('`bcskew0 newvar = x`','bcskew0','Data commands','OPEN','`bcskew0_stata()` in the library (R and Python)','Finite-difference Newton-Raphson from L = 1 with delta = 0.01, zero = 0.001; matched 7/7 in Alsan 2015 out of sample',46);
INSERT INTO "commands" VALUES('`for @ in any a b c : cmd @`','for','Data commands','OPEN','a loop over the elements','The pre-version-8 loop: runs cmd once per element with @ replaced; `for var`, `for num`, `for new` likewise',47);
INSERT INTO "commands" VALUES('backslash `A\b`, `qr`, `svd`, `eig`, `chol`','A\b chol eig qr svd','MATLAB','OPEN','core — identical','',48);
INSERT INTO "commands" VALUES('`rand`, `randn`, `rng`','rand randn rng','MATLAB','OPEN','core (streams differ → simulation-error comparisons only)','',49);
INSERT INTO "commands" VALUES('`fmincon`-style opt','fmincon','MATLAB','SHIM','`optim` pkg / `sqp`','',50);
INSERT INTO "commands" VALUES('`optimoptions`','optimoptions','MATLAB','SHIM','map to optim pkg option struct','',51);
INSERT INTO "commands" VALUES('`readtable`/`writetable`/`xlsread`/`readmatrix`','readmatrix readtable writetable xlsread','MATLAB','SHIM','`dlmread`/io pkg (`csv2cell`, `xlsread`)','',52);
INSERT INTO "commands" VALUES('`table`/`array2table`','array2table table','MATLAB','SHIM','struct/cell arrays or io pkg','',53);
INSERT INTO "commands" VALUES('`fplot`/newer plotting','fplot','MATLAB','SHIM','`plot`/`fplot` in current Octave mostly fine (`gnuplot-nox` + `fonts-freefont-otf` for headless container runs)','',54);
INSERT INTO "commands" VALUES('`fsolve(fun, x0, opts, p1, p2, ...)`','fsolve(fun','MATLAB','SHIM','Octave shim `fsolve.m` forwards trailing positional args','',55);
INSERT INTO "commands" VALUES('`RandStream`','RandStream','MATLAB','SHIM','Octave shim `RandStream.m` (`classdef` setting `rand`/`randn` state)','',56);
INSERT INTO "commands" VALUES('`sobolset` + `net`','net sobolset','MATLAB','SHIM','Octave shims `{sobolset,net}.m` (20-bit Bratley-Fox direction table, bit-exact match to MATLAB)','',57);
INSERT INTO "commands" VALUES('`createOptimProblem` + `GlobalSearch`','GlobalSearch createOptimProblem','MATLAB','SHIM','Octave shims `{createOptimProblem,GlobalSearch}.m`','',58);
INSERT INTO "commands" VALUES('`smoothdata`','smoothdata','MATLAB','SHIM','Octave shim `smoothdata.m` (`''gaussian''` with $\sigma=w/5$, `''movmean''`, `''movmedian''`)','',59);
INSERT INTO "commands" VALUES('`insheet using f.csv [, names double]`','insheet','Data commands','OPEN','`read.csv()` / `pandas.read_csv()`','Lower-cases the header names (`GWNOA` → `gwnoa`, `Country Code` → `countrycode`); old CSVs are often latin-1. Non-integer columns are float unless `double` is given, but a gate reference (`set type double`) stores them as double (D1).',60);
INSERT INTO "commands" VALUES('`mmerge id using f, type(1:1) [ukeep()]`','mmerge','Data commands','OPEN','`stata_merge()` in the library, or a base merge','Old community merge: keeps master values on overlapping variables (no `update`), creates `_merge` with merge''s codes; keep only what the do-file keeps.',61);
INSERT INTO "commands" VALUES('`tabulate x, generate(d)`','tabulate tab','Data commands','OPEN','one dummy per observed level, in sorted level order','The dummies are missing where x is missing; `r(r)` is the number of levels (a `numcountry = r(r) - 1` idiom leaves the last level out).',62);
INSERT INTO "commands" VALUES('`merge varlist using f, unique` (old syntax)','merge','Data commands','OPEN','`stata_merge()` in the library','Pre-11 syntax: `unique`/`uniqmaster`/`uniqusing` assert key uniqueness; no `_merge` filtering unless the do-file does it.',63);
INSERT INTO "commands" VALUES('`import excel f.xlsx, sheet() cellrange() firstrow`','import','Data commands','OPEN','R `readxl::read_excel()`; Python `pandas.read_excel()` (needs `openpyxl`)','`firstrow` takes names from the first row (Stata cleans them to valid names); `cellrange` limits rows. If `openpyxl` is not installed, install it or read the xlsx''s XML.',64);
INSERT INTO "commands" VALUES('`cnsreg y x, constraints(…)`','cnsreg','Estimation','OPEN','`cnsreg_stata()` in the library (R and Python)','Constraints as `R_mat`/`r_vec` over (xvars, _cons); `robust = TRUE` (default) or FALSE (iid); `cluster =` (rows with a missing id leave; e(df_r) = G−1; the model test''s p uses N−p+ncns); `weight =` with `wtype =`: `''aweight''` (w > 0 rows, normalised to sum to N; e(ll) is regress''s aweight ll on the constrained residuals, but its ½·Σ ln w'' term runs over the WHOLE dataset (L1), so for `cnsreg … [aw=w] if/in` pass the full data and `subset = <if/in mask>`: a pre-subset df gives the right b, V, F and rmse but the wrong ll; adv-cnsreg-b, adv-cnsreg-d), `''pweight''` (b, V, F, p as aweights with the robust VCE; rmse and ll on the raw weights, no Jacobian term; adv-cnsreg-c), `''fweight''` (frequency expansion: the `expand`ed data''s scalars and V) or `''iweight''` (N = Σw, non-integer; adv-cnsreg-e); r(401)/r(402) on bad fweights are not ported. Collinear regressors are posted `o.` (adv-cnsreg-a; ols-cnsreg, adv-ols-cnsreg-a..h; adv-cnsreg-a..e 10/10 R and Python).',35);
INSERT INTO "commands" VALUES('`hausman` / `xttest0`','hausman xttest0','Estimation','PARTIAL','no library port: compute by hand from the fitted models','`hausman`: `(b1-b2)''(V1-V2)⁻¹(b1-b2)` over the coefficients the two fits share, `_cons` left out. `xttest0`: the Breusch-Pagan LM statistic for random effects. Both usually follow `xtreg, re`, which is itself a GAP. Not checked against Stata output: compare with the authors'' log, and otherwise report the result as unverified',65);
CREATE TABLE convention_keywords (convention TEXT, keyword TEXT, PRIMARY KEY (convention, keyword));
INSERT INTO "convention_keywords" VALUES('A1','regress');
INSERT INTO "convention_keywords" VALUES('A1','probit');
INSERT INTO "convention_keywords" VALUES('A1','xtreg');
INSERT INTO "convention_keywords" VALUES('A1','logit');
INSERT INTO "convention_keywords" VALUES('A1','areg');
INSERT INTO "convention_keywords" VALUES('A1','rmcollright');
INSERT INTO "convention_keywords" VALUES('A1','rmcoll_order');
INSERT INTO "convention_keywords" VALUES('A1','keep_seq');
INSERT INTO "convention_keywords" VALUES('A1','seq_keep');
INSERT INTO "convention_keywords" VALUES('A1','pre');
INSERT INTO "convention_keywords" VALUES('A1','greaterthan5');
INSERT INTO "convention_keywords" VALUES('A1','_rmcoll');
INSERT INTO "convention_keywords" VALUES('A1','ivreg28');
INSERT INTO "convention_keywords" VALUES('A1','ivregress');
INSERT INTO "convention_keywords" VALUES('A1','_cons');
INSERT INTO "convention_keywords" VALUES('A1','_rmcollright');
INSERT INTO "convention_keywords" VALUES('A1','stata_sweep');
INSERT INTO "convention_keywords" VALUES('A2','regress');
INSERT INTO "convention_keywords" VALUES('A2','xtreg');
INSERT INTO "convention_keywords" VALUES('A2','sweep_flag');
INSERT INTO "convention_keywords" VALUES('A2','reg2hdfespatial');
INSERT INTO "convention_keywords" VALUES('A2','sweep_keep');
INSERT INTO "convention_keywords" VALUES('A2','cons_keep');
INSERT INTO "convention_keywords" VALUES('A2','keep_syminv');
INSERT INTO "convention_keywords" VALUES('A2','ivreg');
INSERT INTO "convention_keywords" VALUES('A2','stata_omit');
INSERT INTO "convention_keywords" VALUES('A2','common');
INSERT INTO "convention_keywords" VALUES('A2','omit_iv');
INSERT INTO "convention_keywords" VALUES('A2','omit_reg');
INSERT INTO "convention_keywords" VALUES('A2','_regress');
INSERT INTO "convention_keywords" VALUES('A2','syminv_keep');
INSERT INTO "convention_keywords" VALUES('A2','_cons');
INSERT INTO "convention_keywords" VALUES('A3','regress');
INSERT INTO "convention_keywords" VALUES('A3','invsym');
INSERT INTO "convention_keywords" VALUES('A3','omit');
INSERT INTO "convention_keywords" VALUES('A3','ivreg');
INSERT INTO "convention_keywords" VALUES('A3','_rmcoll');
INSERT INTO "convention_keywords" VALUES('A3','_regress');
INSERT INTO "convention_keywords" VALUES('A4','_cons');
INSERT INTO "convention_keywords" VALUES('A5','regress');
INSERT INTO "convention_keywords" VALUES('A5','areg');
INSERT INTO "convention_keywords" VALUES('A5','ivreg');
INSERT INTO "convention_keywords" VALUES('A5','_cons');
INSERT INTO "convention_keywords" VALUES('A5','stata_sweep');
INSERT INTO "convention_keywords" VALUES('A6','regress');
INSERT INTO "convention_keywords" VALUES('A6','ivreg');
INSERT INTO "convention_keywords" VALUES('A6','dump_est');
INSERT INTO "convention_keywords" VALUES('A7','regress');
INSERT INTO "convention_keywords" VALUES('A7','_cons');
INSERT INTO "convention_keywords" VALUES('A7','flag_old');
INSERT INTO "convention_keywords" VALUES('A7','ivreg28');
INSERT INTO "convention_keywords" VALUES('A8','stata_syminv');
INSERT INTO "convention_keywords" VALUES('A8','syminv');
INSERT INTO "convention_keywords" VALUES('A8','mat');
INSERT INTO "convention_keywords" VALUES('A8','ivreg28');
INSERT INTO "convention_keywords" VALUES('A8','iv28_coef');
INSERT INTO "convention_keywords" VALUES('A9','regress');
INSERT INTO "convention_keywords" VALUES('A10','ivreg_stata');
INSERT INTO "convention_keywords" VALUES('A10','ivreg');
INSERT INTO "convention_keywords" VALUES('A10','omit_iv');
INSERT INTO "convention_keywords" VALUES('A10','fit_iv');
INSERT INTO "convention_keywords" VALUES('A10','_rmcoll');
INSERT INTO "convention_keywords" VALUES('A10','_regress');
INSERT INTO "convention_keywords" VALUES('B1','fvset');
INSERT INTO "convention_keywords" VALUES('B1','expand_rhs');
INSERT INTO "convention_keywords" VALUES('B1','design_cols');
INSERT INTO "convention_keywords" VALUES('B1','decade_dummies');
INSERT INTO "convention_keywords" VALUES('B2','keep');
INSERT INTO "convention_keywords" VALUES('B6','absorb');
INSERT INTO "convention_keywords" VALUES('B6','provid');
INSERT INTO "convention_keywords" VALUES('B7','min_dist');
INSERT INTO "convention_keywords" VALUES('B7','reg');
INSERT INTO "convention_keywords" VALUES('B8','dump_est');
INSERT INTO "convention_keywords" VALUES('B8','_cons');
INSERT INTO "convention_keywords" VALUES('B8','stata_t_names');
INSERT INTO "convention_keywords" VALUES('B8','fit_');
INSERT INTO "convention_keywords" VALUES('B9','version');
INSERT INTO "convention_keywords" VALUES('C1','replace');
INSERT INTO "convention_keywords" VALUES('C1','cond');
INSERT INTO "convention_keywords" VALUES('C1','drop');
INSERT INTO "convention_keywords" VALUES('C1','gen');
INSERT INTO "convention_keywords" VALUES('C1','keep');
INSERT INTO "convention_keywords" VALUES('C2','mif');
INSERT INTO "convention_keywords" VALUES('C2','keep');
INSERT INTO "convention_keywords" VALUES('C2','drop');
INSERT INTO "convention_keywords" VALUES('C2','dropif');
INSERT INTO "convention_keywords" VALUES('C3','sqrt');
INSERT INTO "convention_keywords" VALUES('C3','slog');
INSERT INTO "convention_keywords" VALUES('C3','sdiv');
INSERT INTO "convention_keywords" VALUES('C4','min');
INSERT INTO "convention_keywords" VALUES('C4','max');
INSERT INTO "convention_keywords" VALUES('C4','egen');
INSERT INTO "convention_keywords" VALUES('C4','rowmean');
INSERT INTO "convention_keywords" VALUES('C5','sort');
INSERT INTO "convention_keywords" VALUES('C5','bysort');
INSERT INTO "convention_keywords" VALUES('D1','replace');
INSERT INTO "convention_keywords" VALUES('D1','collapse');
INSERT INTO "convention_keywords" VALUES('D1','egen');
INSERT INTO "convention_keywords" VALUES('D1','flt');
INSERT INTO "convention_keywords" VALUES('D1','gen');
INSERT INTO "convention_keywords" VALUES('D1','fl32');
INSERT INTO "convention_keywords" VALUES('D1','f32');
INSERT INTO "convention_keywords" VALUES('D1','set');
INSERT INTO "convention_keywords" VALUES('D2','egen');
INSERT INTO "convention_keywords" VALUES('D2','set');
INSERT INTO "convention_keywords" VALUES('D2','gen');
INSERT INTO "convention_keywords" VALUES('D3','replace');
INSERT INTO "convention_keywords" VALUES('D4','forvalues');
INSERT INTO "convention_keywords" VALUES('D5','display');
INSERT INTO "convention_keywords" VALUES('D5','local');
INSERT INTO "convention_keywords" VALUES('D6','s_mdy');
INSERT INTO "convention_keywords" VALUES('D6','mdy');
INSERT INTO "convention_keywords" VALUES('D6','stm');
INSERT INTO "convention_keywords" VALUES('D6','s_td');
INSERT INTO "convention_keywords" VALUES('E1','sort');
INSERT INTO "convention_keywords" VALUES('E1','bysort');
INSERT INTO "convention_keywords" VALUES('E2','bysort');
INSERT INTO "convention_keywords" VALUES('E3','sort');
INSERT INTO "convention_keywords" VALUES('E3','encode');
INSERT INTO "convention_keywords" VALUES('E3','reshape');
INSERT INTO "convention_keywords" VALUES('E3','stata_sort');
INSERT INTO "convention_keywords" VALUES('E4','regexm');
INSERT INTO "convention_keywords" VALUES('E4','egen');
INSERT INTO "convention_keywords" VALUES('E4','reenc_utf8');
INSERT INTO "convention_keywords" VALUES('E4','inlist');
INSERT INTO "convention_keywords" VALUES('E4','dta_raw_strings');
INSERT INTO "convention_keywords" VALUES('E5','trimws');
INSERT INTO "convention_keywords" VALUES('E6','areg');
INSERT INTO "convention_keywords" VALUES('E6','absorb');
INSERT INTO "convention_keywords" VALUES('E7','assert');
INSERT INTO "convention_keywords" VALUES('E7','merge');
INSERT INTO "convention_keywords" VALUES('E7','_merge');
INSERT INTO "convention_keywords" VALUES('E7','stata_merge');
INSERT INTO "convention_keywords" VALUES('E7','keep');
INSERT INTO "convention_keywords" VALUES('E8','regress');
INSERT INTO "convention_keywords" VALUES('E8','cgmreg');
INSERT INTO "convention_keywords" VALUES('E8','collapse');
INSERT INTO "convention_keywords" VALUES('E9','egen');
INSERT INTO "convention_keywords" VALUES('E9','collapse');
INSERT INTO "convention_keywords" VALUES('E9','egen_');
INSERT INTO "convention_keywords" VALUES('E9','total');
INSERT INTO "convention_keywords" VALUES('E9','max');
INSERT INTO "convention_keywords" VALUES('E9','mean');
INSERT INTO "convention_keywords" VALUES('E10','egen_if');
INSERT INTO "convention_keywords" VALUES('E10','egen');
INSERT INTO "convention_keywords" VALUES('E10','cond');
INSERT INTO "convention_keywords" VALUES('E10','by_mean_if');
INSERT INTO "convention_keywords" VALUES('E11','egen');
INSERT INTO "convention_keywords" VALUES('E11','collapse');
INSERT INTO "convention_keywords" VALUES('E11','xtile');
INSERT INTO "convention_keywords" VALUES('E11','_pctile');
INSERT INTO "convention_keywords" VALUES('E11','s_pctile');
INSERT INTO "convention_keywords" VALUES('E11','xtile100');
INSERT INTO "convention_keywords" VALUES('E11','common');
INSERT INTO "convention_keywords" VALUES('E11','stata_quantile');
INSERT INTO "convention_keywords" VALUES('E11','sum');
INSERT INTO "convention_keywords" VALUES('E11','stata_xtile');
INSERT INTO "convention_keywords" VALUES('E12','center_stata');
INSERT INTO "convention_keywords" VALUES('E12','egen');
INSERT INTO "convention_keywords" VALUES('E12','sum');
INSERT INTO "convention_keywords" VALUES('E12','center');
INSERT INTO "convention_keywords" VALUES('E13','plead');
INSERT INTO "convention_keywords" VALUES('E13','tssmooth');
INSERT INTO "convention_keywords" VALUES('E13','plag');
INSERT INTO "convention_keywords" VALUES('E13','panel_shift');
INSERT INTO "convention_keywords" VALUES('E13','tssmooth_ma');
INSERT INTO "convention_keywords" VALUES('E13','tsset');
INSERT INTO "convention_keywords" VALUES('E14','replace');
INSERT INTO "convention_keywords" VALUES('E14','locf');
INSERT INTO "convention_keywords" VALUES('F1','regress');
INSERT INTO "convention_keywords" VALUES('F1','r2_a');
INSERT INTO "convention_keywords" VALUES('F1','df_r');
INSERT INTO "convention_keywords" VALUES('F1','stata_reg');
INSERT INTO "convention_keywords" VALUES('F1','robust');
INSERT INTO "convention_keywords" VALUES('F1','rmse');
INSERT INTO "convention_keywords" VALUES('F1','fixest');
INSERT INTO "convention_keywords" VALUES('F1','cluster');
INSERT INTO "convention_keywords" VALUES('F1','reg_sw');
INSERT INTO "convention_keywords" VALUES('F1','noconstant');
INSERT INTO "convention_keywords" VALUES('F2','regress');
INSERT INTO "convention_keywords" VALUES('F2','wald_f');
INSERT INTO "convention_keywords" VALUES('F2','common');
INSERT INTO "convention_keywords" VALUES('F2','df_m');
INSERT INTO "convention_keywords" VALUES('F2','stata_reg_scalars');
INSERT INTO "convention_keywords" VALUES('F3','regress');
INSERT INTO "convention_keywords" VALUES('F3','xtreg');
INSERT INTO "convention_keywords" VALUES('F3','rmse');
INSERT INTO "convention_keywords" VALUES('F3','cgmreg_sw');
INSERT INTO "convention_keywords" VALUES('F3','cgmreg');
INSERT INTO "convention_keywords" VALUES('F4','areg');
INSERT INTO "convention_keywords" VALUES('F5','xtreg');
INSERT INTO "convention_keywords" VALUES('F5','fit_xtreg');
INSERT INTO "convention_keywords" VALUES('F5','xtreg_stata');
INSERT INTO "convention_keywords" VALUES('F5','xtreg_fe_stata');
INSERT INTO "convention_keywords" VALUES('F5','fixest');
INSERT INTO "convention_keywords" VALUES('F5','_cons');
INSERT INTO "convention_keywords" VALUES('F5','vcov_fe_stata');
INSERT INTO "convention_keywords" VALUES('F6','reghdfe_vce_stata');
INSERT INTO "convention_keywords" VALUES('F6','est_plain');
INSERT INTO "convention_keywords" VALUES('F6','absorb');
INSERT INTO "convention_keywords" VALUES('F6','fixest');
INSERT INTO "convention_keywords" VALUES('F6','reghdfe_cg');
INSERT INTO "convention_keywords" VALUES('F6','_cons');
INSERT INTO "convention_keywords" VALUES('F6','reghdfe');
INSERT INTO "convention_keywords" VALUES('F6','reghdfe_full');
INSERT INTO "convention_keywords" VALUES('F6','drop_singletons');
INSERT INTO "convention_keywords" VALUES('F7','regress');
INSERT INTO "convention_keywords" VALUES('F7','marksample');
INSERT INTO "convention_keywords" VALUES('F7','r2_a');
INSERT INTO "convention_keywords" VALUES('F7','cgmreg_stata');
INSERT INTO "convention_keywords" VALUES('F7','common');
INSERT INTO "convention_keywords" VALUES('F7','cgmreg_sw');
INSERT INTO "convention_keywords" VALUES('F7','stata_cgmreg');
INSERT INTO "convention_keywords" VALUES('F7','cgm_dump');
INSERT INTO "convention_keywords" VALUES('F7','cgmreg');
INSERT INTO "convention_keywords" VALUES('F8','regress');
INSERT INTO "convention_keywords" VALUES('F9','regress');
INSERT INTO "convention_keywords" VALUES('F9','xtreg');
INSERT INTO "convention_keywords" VALUES('F9','sandwich');
INSERT INTO "convention_keywords" VALUES('F9','newey');
INSERT INTO "convention_keywords" VALUES('G1','ivreg2r');
INSERT INTO "convention_keywords" VALUES('G1','small');
INSERT INTO "convention_keywords" VALUES('G1','ivreg_stata');
INSERT INTO "convention_keywords" VALUES('G1','vce');
INSERT INTO "convention_keywords" VALUES('G1','est_iv');
INSERT INTO "convention_keywords" VALUES('G1','ivregress_2sls_hac_stata');
INSERT INTO "convention_keywords" VALUES('G1','ivregress');
INSERT INTO "convention_keywords" VALUES('G1','sandwich');
INSERT INTO "convention_keywords" VALUES('G2','ivregress');
INSERT INTO "convention_keywords" VALUES('G3','ivreg_stata');
INSERT INTO "convention_keywords" VALUES('G3','robust');
INSERT INTO "convention_keywords" VALUES('G3','ivreg');
INSERT INTO "convention_keywords" VALUES('G3','ivreg_sw');
INSERT INTO "convention_keywords" VALUES('G3','mmoulton_run');
INSERT INTO "convention_keywords" VALUES('G3','cluster');
INSERT INTO "convention_keywords" VALUES('G4','ivreg2r');
INSERT INTO "convention_keywords" VALUES('G4','small');
INSERT INTO "convention_keywords" VALUES('G4','ivreg2');
INSERT INTO "convention_keywords" VALUES('G4','kernel');
INSERT INTO "convention_keywords" VALUES('G4','cluster');
INSERT INTO "convention_keywords" VALUES('G5','ivreg2r');
INSERT INTO "convention_keywords" VALUES('G5','partial');
INSERT INTO "convention_keywords" VALUES('G5','run_ivreg2_partial');
INSERT INTO "convention_keywords" VALUES('G5','ivreg2');
INSERT INTO "convention_keywords" VALUES('G6','ivreg210');
INSERT INTO "convention_keywords" VALUES('G6','ivreg29');
INSERT INTO "convention_keywords" VALUES('G6','ivreg2');
INSERT INTO "convention_keywords" VALUES('G6','ivreg28');
INSERT INTO "convention_keywords" VALUES('G7','_cons');
INSERT INTO "convention_keywords" VALUES('G7','xtivreg');
INSERT INTO "convention_keywords" VALUES('G7','xtivreg_fe_stata');
INSERT INTO "convention_keywords" VALUES('G8','xtivreg2_xi');
INSERT INTO "convention_keywords" VALUES('G8','small');
INSERT INTO "convention_keywords" VALUES('G8','xtivreg2_fe_stata');
INSERT INTO "convention_keywords" VALUES('G8','xtivreg2');
INSERT INTO "convention_keywords" VALUES('G8','rmcollright2');
INSERT INTO "convention_keywords" VALUES('G9','mmoulton');
INSERT INTO "convention_keywords" VALUES('G9','mmoulton_run');
INSERT INTO "convention_keywords" VALUES('G9','_cons');
INSERT INTO "convention_keywords" VALUES('H1','probit');
INSERT INTO "convention_keywords" VALUES('H1','vcov_probit_stata_obs');
INSERT INTO "convention_keywords" VALUES('H1','vcov_probit_stata');
INSERT INTO "convention_keywords" VALUES('H1','logit');
INSERT INTO "convention_keywords" VALUES('H1','poisson');
INSERT INTO "convention_keywords" VALUES('H1','fit_logit');
INSERT INTO "convention_keywords" VALUES('H1','common');
INSERT INTO "convention_keywords" VALUES('H1','poisson_stata');
INSERT INTO "convention_keywords" VALUES('H1','est_logit');
INSERT INTO "convention_keywords" VALUES('H1','stata_poisson');
INSERT INTO "convention_keywords" VALUES('H2','probit');
INSERT INTO "convention_keywords" VALUES('H2','sep_drop');
INSERT INTO "convention_keywords" VALUES('H2','logit');
INSERT INTO "convention_keywords" VALUES('H3','probit');
INSERT INTO "convention_keywords" VALUES('H3','glm');
INSERT INTO "convention_keywords" VALUES('H3','logit');
INSERT INTO "convention_keywords" VALUES('H3','poisson');
INSERT INTO "convention_keywords" VALUES('H3','xtpoisson_fe_stata');
INSERT INTO "convention_keywords" VALUES('H3','xtpoisson');
INSERT INTO "convention_keywords" VALUES('H3','stata_poisson');
INSERT INTO "convention_keywords" VALUES('H4','probit');
INSERT INTO "convention_keywords" VALUES('H4','swp');
INSERT INTO "convention_keywords" VALUES('H4','logit');
INSERT INTO "convention_keywords" VALUES('H5','xtpoisson');
INSERT INTO "convention_keywords" VALUES('H5','xtpoisson_fe_stata');
INSERT INTO "convention_keywords" VALUES('H6','survival');
INSERT INTO "convention_keywords" VALUES('H6','logit');
INSERT INTO "convention_keywords" VALUES('H6','iterate');
INSERT INTO "convention_keywords" VALUES('H6','clogit');
INSERT INTO "convention_keywords" VALUES('H6','coxph');
INSERT INTO "convention_keywords" VALUES('H6','clogit_stata_cluster');
INSERT INTO "convention_keywords" VALUES('H6','fe_logit');
INSERT INTO "convention_keywords" VALUES('H6','lse');
INSERT INTO "convention_keywords" VALUES('I1','newey_panel_stata');
INSERT INTO "convention_keywords" VALUES('I1','force');
INSERT INTO "convention_keywords" VALUES('I1','common');
INSERT INTO "convention_keywords" VALUES('I1','dump_est');
INSERT INTO "convention_keywords" VALUES('I1','newey');
INSERT INTO "convention_keywords" VALUES('I1','newey_stata');
INSERT INTO "convention_keywords" VALUES('I1','tsset');
INSERT INTO "convention_keywords" VALUES('I2','newey_stata_scaled');
INSERT INTO "convention_keywords" VALUES('I2','newey');
INSERT INTO "convention_keywords" VALUES('I3','nbclust');
INSERT INTO "convention_keywords" VALUES('I3','common');
INSERT INTO "convention_keywords" VALUES('I3','widstat');
INSERT INTO "convention_keywords" VALUES('I3','spatial');
INSERT INTO "convention_keywords" VALUES('I3','bartlett');
INSERT INTO "convention_keywords" VALUES('I3','acreg');
INSERT INTO "convention_keywords" VALUES('I3','acreg_stata');
INSERT INTO "convention_keywords" VALUES('I3','acreg_ols');
INSERT INTO "convention_keywords" VALUES('I4','x_ols_stata');
INSERT INTO "convention_keywords" VALUES('I4','x_ols');
INSERT INTO "convention_keywords" VALUES('I4','x_ols_rec');
INSERT INTO "convention_keywords" VALUES('I4','common');
INSERT INTO "convention_keywords" VALUES('I4','xreg');
INSERT INTO "convention_keywords" VALUES('I4','reg');
INSERT INTO "convention_keywords" VALUES('I5','reg2hdfespatial_stata');
INSERT INTO "convention_keywords" VALUES('I5','syminv_keep');
INSERT INTO "convention_keywords" VALUES('I5','reg2hdfespatial');
INSERT INTO "convention_keywords" VALUES('I6','_cons');
INSERT INTO "convention_keywords" VALUES('I6','felsdvreg');
INSERT INTO "convention_keywords" VALUES('I6','fe_resid');
INSERT INTO "convention_keywords" VALUES('I7','vce');
INSERT INTO "convention_keywords" VALUES('I7','method');
INSERT INTO "convention_keywords" VALUES('I7','qreg_stata_12');
INSERT INTO "convention_keywords" VALUES('I7','qreg');
INSERT INTO "convention_keywords" VALUES('I7','quantreg');
INSERT INTO "convention_keywords" VALUES('I7','qreg_stata');
INSERT INTO "convention_keywords" VALUES('I7','version');
INSERT INTO "convention_keywords" VALUES('I8','qreg');
INSERT INTO "convention_keywords" VALUES('I8','do_sqreg');
INSERT INTO "convention_keywords" VALUES('I8','sqreg');
INSERT INTO "convention_keywords" VALUES('I9','pca_score_stata');
INSERT INTO "convention_keywords" VALUES('I9','predict');
INSERT INTO "convention_keywords" VALUES('I9','pca');
INSERT INTO "convention_keywords" VALUES('I10','cap');
INSERT INTO "convention_keywords" VALUES('I10','suest');
INSERT INTO "convention_keywords" VALUES('I10','suest_med');
INSERT INTO "convention_keywords" VALUES('J1','dump_est');
INSERT INTO "convention_keywords" VALUES('J1','program');
INSERT INTO "convention_keywords" VALUES('J2','quietly');
INSERT INTO "convention_keywords" VALUES('J2','esttab');
INSERT INTO "convention_keywords" VALUES('J2','capture');
INSERT INTO "convention_keywords" VALUES('J2','harvest');
INSERT INTO "convention_keywords" VALUES('J2','margins');
INSERT INTO "convention_keywords" VALUES('J2','eststo');
INSERT INTO "convention_keywords" VALUES('J2','simulate');
INSERT INTO "convention_keywords" VALUES('J2','nnmatch');
INSERT INTO "convention_keywords" VALUES('J2','svy');
INSERT INTO "convention_keywords" VALUES('J3','capture');
INSERT INTO "convention_keywords" VALUES('J3','_harvest_dump');
INSERT INTO "convention_keywords" VALUES('J4','use');
INSERT INTO "convention_keywords" VALUES('J5','esttab');
INSERT INTO "convention_keywords" VALUES('J5','ado');
INSERT INTO "convention_keywords" VALUES('J5','capture');
INSERT INTO "convention_keywords" VALUES('J5','log');
INSERT INTO "convention_keywords" VALUES('J5','outreg2');
INSERT INTO "convention_keywords" VALUES('J5','set');
INSERT INTO "convention_keywords" VALUES('J6','check');
INSERT INTO "convention_keywords" VALUES('J7','reference');
INSERT INTO "convention_keywords" VALUES('L1','regress');
INSERT INTO "convention_keywords" VALUES('L1','ll_0');
INSERT INTO "convention_keywords" VALUES('L1','areg');
INSERT INTO "convention_keywords" VALUES('L1','rmse');
INSERT INTO "convention_keywords" VALUES('L1','mss');
INSERT INTO "convention_keywords" VALUES('L1','rss');
INSERT INTO "convention_keywords" VALUES('L2','regress');
INSERT INTO "convention_keywords" VALUES('L3','collapse');
INSERT INTO "convention_keywords" VALUES('L3','manufacturing');
INSERT INTO "convention_keywords" VALUES('L4','xtreg');
INSERT INTO "convention_keywords" VALUES('L4','corr');
INSERT INTO "convention_keywords" VALUES('L5','newey');
INSERT INTO "convention_keywords" VALUES('L6','probit');
INSERT INTO "convention_keywords" VALUES('L6','glm');
INSERT INTO "convention_keywords" VALUES('L6','logit');
INSERT INTO "convention_keywords" VALUES('L6','reldif');
INSERT INTO "convention_keywords" VALUES('L6','_cons');
INSERT INTO "convention_keywords" VALUES('L7','glm');
INSERT INTO "convention_keywords" VALUES('L7','logit');
INSERT INTO "convention_keywords" VALUES('L8','capture');
INSERT INTO "convention_keywords" VALUES('L8','nocons');
INSERT INTO "convention_keywords" VALUES('L8','foreach');
INSERT INTO "convention_keywords" VALUES('L8','reg');
INSERT INTO "convention_keywords" VALUES('L9','haven_labelled');
INSERT INTO "convention_keywords" VALUES('L9','xtset');
INSERT INTO "convention_keywords" VALUES('L9','duplicated');
INSERT INTO "convention_keywords" VALUES('L9','match');
INSERT INTO "convention_keywords" VALUES('L10','invsym');
INSERT INTO "convention_keywords" VALUES('L10','syminv');
INSERT INTO "convention_keywords" VALUES('L10','mat');
INSERT INTO "convention_keywords" VALUES('L10','ivreg28');
INSERT INTO "convention_keywords" VALUES('L11','regress');
INSERT INTO "convention_keywords" VALUES('L11','which');
INSERT INTO "convention_keywords" VALUES('L11','syminv_keep');
INSERT INTO "convention_keywords" VALUES('L11','_rmcoll');
INSERT INTO "convention_keywords" VALUES('L12','rangestat');
INSERT INTO "convention_keywords" VALUES('B2','xi');
INSERT INTO "convention_keywords" VALUES('B2','stata_xi');
INSERT INTO "convention_keywords" VALUES('B3','xi');
INSERT INTO "convention_keywords" VALUES('B3','stata_xi');
INSERT INTO "convention_keywords" VALUES('B3','stata_unab');
INSERT INTO "convention_keywords" VALUES('F4','stata_areg');
INSERT INTO "convention_keywords" VALUES('E6','xi');
INSERT INTO "convention_keywords" VALUES('C2','egen');
INSERT INTO "convention_keywords" VALUES('C2','xtile');
INSERT INTO "convention_keywords" VALUES('C2','duplicates');
INSERT INTO "convention_keywords" VALUES('C2','recode');
INSERT INTO "convention_keywords" VALUES('C2','encode');
INSERT INTO "convention_keywords" VALUES('C2','expand');
INSERT INTO "convention_keywords" VALUES('C2','summarize');
INSERT INTO "convention_keywords" VALUES('C7','egen');
INSERT INTO "convention_keywords" VALUES('C7','gegen');
INSERT INTO "convention_keywords" VALUES('C7','collapse');
INSERT INTO "convention_keywords" VALUES('C7','reshape');
INSERT INTO "convention_keywords" VALUES('C7','duplicates');
INSERT INTO "convention_keywords" VALUES('C7','encode');
INSERT INTO "convention_keywords" VALUES('C7','merge');
INSERT INTO "convention_keywords" VALUES('C7','joinby');
INSERT INTO "convention_keywords" VALUES('E15','merge');
INSERT INTO "convention_keywords" VALUES('E15','joinby');
INSERT INTO "convention_keywords" VALUES('E15','duplicates');
INSERT INTO "convention_keywords" VALUES('E15','fillin');
INSERT INTO "convention_keywords" VALUES('E15','egen');
INSERT INTO "convention_keywords" VALUES('E15','gegen');
INSERT INTO "convention_keywords" VALUES('D8','round');
INSERT INTO "convention_keywords" VALUES('D8','gen');
INSERT INTO "convention_keywords" VALUES('D8','generate');
INSERT INTO "convention_keywords" VALUES('D8','replace');
INSERT INTO "convention_keywords" VALUES('D2','collapse');
INSERT INTO "convention_keywords" VALUES('C8','destring');
INSERT INTO "convention_keywords" VALUES('C8','recode');
INSERT INTO "convention_keywords" VALUES('C8','insheet');
INSERT INTO "convention_keywords" VALUES('C8','import');
INSERT INTO "convention_keywords" VALUES('C8','use');
INSERT INTO "convention_keywords" VALUES('D9','tostring');
INSERT INTO "convention_keywords" VALUES('D9','string');
INSERT INTO "convention_keywords" VALUES('D9','egen');
INSERT INTO "convention_keywords" VALUES('D9','concat');
INSERT INTO "convention_keywords" VALUES('E16','use');
INSERT INTO "convention_keywords" VALUES('E16','egen');
INSERT INTO "convention_keywords" VALUES('E16','merge');
INSERT INTO "convention_keywords" VALUES('E16','sort');
INSERT INTO "convention_keywords" VALUES('E16','collapse');
INSERT INTO "convention_keywords" VALUES('E16','encode');
INSERT INTO "convention_keywords" VALUES('D10','merge');
INSERT INTO "convention_keywords" VALUES('D10','joinby');
INSERT INTO "convention_keywords" VALUES('I11','nnmatch');
INSERT INTO "convention_keywords" VALUES('I11','ebalance');
INSERT INTO "convention_keywords" VALUES('I11','ritest');
INSERT INTO "convention_keywords" VALUES('I11','sgini');
INSERT INTO "convention_keywords" VALUES('I11','summarize');
INSERT INTO "convention_keywords" VALUES('G10','ivreg2');
INSERT INTO "convention_keywords" VALUES('K10','boottest');
INSERT INTO "convention_keywords" VALUES('L7','tobit');
INSERT INTO "convention_keywords" VALUES('L7','ivprobit');
INSERT INTO "convention_keywords" VALUES('L7','stcox');
INSERT INTO "convention_keywords" VALUES('L7','ologit');
INSERT INTO "convention_keywords" VALUES('A1','ologit');
INSERT INTO "convention_keywords" VALUES('A1','oprobit');
INSERT INTO "convention_keywords" VALUES('A1','poisson');
INSERT INTO "convention_keywords" VALUES('A1','tobit');
INSERT INTO "convention_keywords" VALUES('A1','nbreg');
INSERT INTO "convention_keywords" VALUES('A1','clogit');
INSERT INTO "convention_keywords" VALUES('A1','ivprobit');
INSERT INTO "convention_keywords" VALUES('H1','ologit');
INSERT INTO "convention_keywords" VALUES('H1','oprobit');
INSERT INTO "convention_keywords" VALUES('H1','tobit');
INSERT INTO "convention_keywords" VALUES('H8','logit');
INSERT INTO "convention_keywords" VALUES('H8','probit');
INSERT INTO "convention_keywords" VALUES('H8','ologit');
INSERT INTO "convention_keywords" VALUES('H8','oprobit');
INSERT INTO "convention_keywords" VALUES('H8','poisson');
INSERT INTO "convention_keywords" VALUES('H8','nbreg');
INSERT INTO "convention_keywords" VALUES('H9','tobit');
INSERT INTO "convention_keywords" VALUES('H10','poisson');
INSERT INTO "convention_keywords" VALUES('H10','nbreg');
INSERT INTO "convention_keywords" VALUES('H11','nbreg');
INSERT INTO "convention_keywords" VALUES('H12','heckman');
INSERT INTO "convention_keywords" VALUES('H13','ologit');
INSERT INTO "convention_keywords" VALUES('H13','oprobit');
INSERT INTO "convention_keywords" VALUES('H14','nl');
INSERT INTO "convention_keywords" VALUES('H15','mixed');
INSERT INTO "convention_keywords" VALUES('H15','xtmixed');
INSERT INTO "convention_keywords" VALUES('H16','xtlogit');
INSERT INTO "convention_keywords" VALUES('E17','var');
INSERT INTO "convention_keywords" VALUES('E17','dfuller');
INSERT INTO "convention_keywords" VALUES('E17','xtabond2');
INSERT INTO "convention_keywords" VALUES('E17','tsset');
INSERT INTO "convention_keywords" VALUES('E17','xtset');
INSERT INTO "convention_keywords" VALUES('J8','xtabond2');
INSERT INTO "convention_keywords" VALUES('E8','gmm');
INSERT INTO "convention_keywords" VALUES('A3','newey');
INSERT INTO "convention_keywords" VALUES('B8','regress');
INSERT INTO "convention_keywords" VALUES('B8','_rmcoll');
INSERT INTO "convention_keywords" VALUES('B8','areg');
INSERT INTO "convention_keywords" VALUES('B8','xtreg');
INSERT INTO "convention_keywords" VALUES('B8','reghdfe');
INSERT INTO "convention_keywords" VALUES('J9','reghdfe');
INSERT INTO "convention_keywords" VALUES('J9','ivreghdfe');
INSERT INTO "convention_keywords" VALUES('J9','ppmlhdfe');
INSERT INTO "convention_keywords" VALUES('G5','ivreg2_collin');
INSERT INTO "convention_keywords" VALUES('H17','nl');
INSERT INTO "convention_keywords" VALUES('K11','reghdfe');
INSERT INTO "convention_keywords" VALUES('D5','global');
INSERT INTO "convention_keywords" VALUES('L1','cnsreg');
INSERT INTO "convention_keywords" VALUES('G11','ivreg2');
INSERT INTO "convention_keywords" VALUES('G11','ivreghdfe');
INSERT INTO "convention_keywords" VALUES('G11','ranktest');
INSERT INTO "convention_keywords" VALUES('H18','nl');
INSERT INTO "convention_keywords" VALUES('H18','ml');
INSERT INTO "convention_keywords" VALUES('H18','global');
INSERT INTO "convention_keywords" VALUES('K12','nl');
CREATE TABLE convention_packages (convention TEXT, package TEXT, PRIMARY KEY (convention, package));
INSERT INTO "convention_packages" VALUES('A1','chaney-2013');
INSERT INTO "convention_packages" VALUES('A1','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('A1','dippel-2014');
INSERT INTO "convention_packages" VALUES('A1','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('A1','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('A1','nakamura-steinsson-2014');
INSERT INTO "convention_packages" VALUES('A1','enke-2019');
INSERT INTO "convention_packages" VALUES('A1','michalopoulos-papaioannou-2016');
INSERT INTO "convention_packages" VALUES('A1','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('A1','alsan-2015');
INSERT INTO "convention_packages" VALUES('A1','nunn-qian-2011');
INSERT INTO "convention_packages" VALUES('A2','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('A2','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('A2','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('A2','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('A2','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('A2','matranga-2024');
INSERT INTO "convention_packages" VALUES('A2','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('A2','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('A3','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('A3','ashraf-galor-2013');
INSERT INTO "convention_packages" VALUES('A3','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('A3','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('A3','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('A3','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('A3','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('A4','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('A4','tabellini-2020');
INSERT INTO "convention_packages" VALUES('A4','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('A4','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('A4','pascali-2017');
INSERT INTO "convention_packages" VALUES('A4','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('A4','nunn-qian-2011');
INSERT INTO "convention_packages" VALUES('A5','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('A5','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('A6','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('A7','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('A8','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('A9','eggers-etal-2015');
INSERT INTO "convention_packages" VALUES('A10','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('A10','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('B1','paker-stephenson-wallis-2025');
INSERT INTO "convention_packages" VALUES('B1','enke-2019');
INSERT INTO "convention_packages" VALUES('B1','schulz-etal-2019');
INSERT INTO "convention_packages" VALUES('B2','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('B2','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('B2','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('B2','matranga-2024');
INSERT INTO "convention_packages" VALUES('B2','schulz-etal-2019');
INSERT INTO "convention_packages" VALUES('B3','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('B3','nakamura-steinsson-2014');
INSERT INTO "convention_packages" VALUES('B3','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('B3','alsan-2015');
INSERT INTO "convention_packages" VALUES('B3','nunn-qian-2011');
INSERT INTO "convention_packages" VALUES('B4','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('B5','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('B6','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('B6','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('B6','banerjee-etal-2015');
INSERT INTO "convention_packages" VALUES('B6','lennard-paker-2026');
INSERT INTO "convention_packages" VALUES('B6','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('B6','acemoglu-restrepo-2019');
INSERT INTO "convention_packages" VALUES('B6','alesina-miano-stantcheva-2023');
INSERT INTO "convention_packages" VALUES('B6','eggers-etal-2015');
INSERT INTO "convention_packages" VALUES('B6','matranga-2024');
INSERT INTO "convention_packages" VALUES('B6','chen-kung-ma-2020');
INSERT INTO "convention_packages" VALUES('B6','jedwab-johnson-koyama-2022');
INSERT INTO "convention_packages" VALUES('B6','schulz-etal-2019');
INSERT INTO "convention_packages" VALUES('B7','nunn-puga-2012');
INSERT INTO "convention_packages" VALUES('B7','autor-etal-2020');
INSERT INTO "convention_packages" VALUES('B7','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('B7','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('B9','banerjee-etal-2019');
INSERT INTO "convention_packages" VALUES('C1','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('C1','paker-stephenson-wallis-2025');
INSERT INTO "convention_packages" VALUES('C1','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('C1','alesina-miano-stantcheva-2023');
INSERT INTO "convention_packages" VALUES('C1','enke-2019');
INSERT INTO "convention_packages" VALUES('C1','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('C1','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('C1','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('C2','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('C2','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('C2','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('C3','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('C3','lennard-paker-2026');
INSERT INTO "convention_packages" VALUES('C3','pascali-2017');
INSERT INTO "convention_packages" VALUES('C3','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('C3','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('C3','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('C4','acemoglu-restrepo-2019');
INSERT INTO "convention_packages" VALUES('C4','cantoni-dittmar-yuchtman-2018');
INSERT INTO "convention_packages" VALUES('C5','cantoni-dittmar-yuchtman-2018');
INSERT INTO "convention_packages" VALUES('D1','ashraf-galor-2013');
INSERT INTO "convention_packages" VALUES('D1','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('D1','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('D1','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('D3','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('D4','banerjee-etal-2015');
INSERT INTO "convention_packages" VALUES('D5','alesina-miano-stantcheva-2023');
INSERT INTO "convention_packages" VALUES('D6','banerjee-etal-2015');
INSERT INTO "convention_packages" VALUES('D6','lennard-paker-2026');
INSERT INTO "convention_packages" VALUES('D6','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('E1','pascali-2017');
INSERT INTO "convention_packages" VALUES('E1','hassell-holbein-2025');
INSERT INTO "convention_packages" VALUES('E2','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('E3','lennard-paker-2026');
INSERT INTO "convention_packages" VALUES('E3','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('E4','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('E4','pascali-2017');
INSERT INTO "convention_packages" VALUES('E4','cantoni-dittmar-yuchtman-2018');
INSERT INTO "convention_packages" VALUES('E5','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('E6','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('E6','cantoni-dittmar-yuchtman-2018');
INSERT INTO "convention_packages" VALUES('E7','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('E7','acemoglu-restrepo-2019');
INSERT INTO "convention_packages" VALUES('E7','nakamura-steinsson-2014');
INSERT INTO "convention_packages" VALUES('E7','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('E8','acemoglu-autor-2011');
INSERT INTO "convention_packages" VALUES('E8','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('E8','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('E8','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('E8','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('E9','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('E9','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('E9','paker-stephenson-wallis-2025');
INSERT INTO "convention_packages" VALUES('E9','lennard-paker-2026');
INSERT INTO "convention_packages" VALUES('E9','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('E10','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('E10','nakamura-steinsson-2014');
INSERT INTO "convention_packages" VALUES('E10','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('E11','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('E11','pascali-2017');
INSERT INTO "convention_packages" VALUES('E11','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('E12','juhasz-2018');
INSERT INTO "convention_packages" VALUES('E12','alesina-miano-stantcheva-2023');
INSERT INTO "convention_packages" VALUES('E13','palma-2022');
INSERT INTO "convention_packages" VALUES('E13','nakamura-steinsson-2014');
INSERT INTO "convention_packages" VALUES('E13','michalopoulos-papaioannou-2016');
INSERT INTO "convention_packages" VALUES('E14','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('F1','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('F1','chen-kung-ma-2020');
INSERT INTO "convention_packages" VALUES('F1','matranga-natkhov-2026');
INSERT INTO "convention_packages" VALUES('F1','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('F1','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('F2','jedwab-johnson-koyama-2022');
INSERT INTO "convention_packages" VALUES('F2','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('F2','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('F2','alsan-2015');
INSERT INTO "convention_packages" VALUES('F3','autor-dorn-hanson-2013');
INSERT INTO "convention_packages" VALUES('F3','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('F3','bernini-etal-2025');
INSERT INTO "convention_packages" VALUES('F3','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('F3','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('F4','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('F4','nakamura-steinsson-2014');
INSERT INTO "convention_packages" VALUES('F4','michalopoulos-papaioannou-2016');
INSERT INTO "convention_packages" VALUES('F4','cantoni-dittmar-yuchtman-2018');
INSERT INTO "convention_packages" VALUES('F4','alsan-2015');
INSERT INTO "convention_packages" VALUES('F4','nunn-qian-2011');
INSERT INTO "convention_packages" VALUES('F4','heblich-trew-zylberberg-2021');
INSERT INTO "convention_packages" VALUES('F5','juhasz-2018');
INSERT INTO "convention_packages" VALUES('F5','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('F5','tabellini-2020');
INSERT INTO "convention_packages" VALUES('F5','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('F5','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('F6','flandreau-pietrosanti-schuster-2024');
INSERT INTO "convention_packages" VALUES('F6','hassell-holbein-2025');
INSERT INTO "convention_packages" VALUES('F7','pascali-2017');
INSERT INTO "convention_packages" VALUES('F7','michalopoulos-papaioannou-2016');
INSERT INTO "convention_packages" VALUES('F7','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('F7','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('F7','schulz-etal-2019');
INSERT INTO "convention_packages" VALUES('F7','alsan-2015');
INSERT INTO "convention_packages" VALUES('F7','dell-jones-olken-2012');
INSERT INTO "convention_packages" VALUES('F8','hanlon-2015');
INSERT INTO "convention_packages" VALUES('F9','palma-2022');
INSERT INTO "convention_packages" VALUES('F9','ashraf-galor-2013');
INSERT INTO "convention_packages" VALUES('F9','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('G1','autor-dorn-hanson-2013');
INSERT INTO "convention_packages" VALUES('G1','palma-2022');
INSERT INTO "convention_packages" VALUES('G1','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('G1','nakamura-steinsson-2014');
INSERT INTO "convention_packages" VALUES('G2','nakamura-steinsson-2014');
INSERT INTO "convention_packages" VALUES('G3','angrist-lavy-1999');
INSERT INTO "convention_packages" VALUES('G3','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('G3','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('G3','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('G4','chaney-2013');
INSERT INTO "convention_packages" VALUES('G4','mokyr-sarid-vanderbeek-2022');
INSERT INTO "convention_packages" VALUES('G4','ashraf-galor-2013');
INSERT INTO "convention_packages" VALUES('G4','autor-etal-2020');
INSERT INTO "convention_packages" VALUES('G4','chen-kung-ma-2020');
INSERT INTO "convention_packages" VALUES('G5','chaney-2013');
INSERT INTO "convention_packages" VALUES('G5','dippel-2014');
INSERT INTO "convention_packages" VALUES('G5','heblich-trew-zylberberg-2021');
INSERT INTO "convention_packages" VALUES('G7','palma-2022');
INSERT INTO "convention_packages" VALUES('G8','tabellini-2020');
INSERT INTO "convention_packages" VALUES('G8','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('G9','angrist-lavy-1999');
INSERT INTO "convention_packages" VALUES('H1','chaney-2013');
INSERT INTO "convention_packages" VALUES('H1','banerjee-etal-2019');
INSERT INTO "convention_packages" VALUES('H1','dippel-2014');
INSERT INTO "convention_packages" VALUES('H1','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('H1','banerjee-etal-2015');
INSERT INTO "convention_packages" VALUES('H1','matranga-2024');
INSERT INTO "convention_packages" VALUES('H2','paker-stephenson-wallis-2025');
INSERT INTO "convention_packages" VALUES('H2','matranga-2024');
INSERT INTO "convention_packages" VALUES('H3','dippel-2014');
INSERT INTO "convention_packages" VALUES('H3','banerjee-etal-2015');
INSERT INTO "convention_packages" VALUES('H4','banerjee-etal-2015');
INSERT INTO "convention_packages" VALUES('H4','vandolder-etal-2015');
INSERT INTO "convention_packages" VALUES('H5','juhasz-2018');
INSERT INTO "convention_packages" VALUES('H5','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('H6','banerjee-etal-2019');
INSERT INTO "convention_packages" VALUES('H6','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('I1','hanlon-2015');
INSERT INTO "convention_packages" VALUES('I2','palma-2022');
INSERT INTO "convention_packages" VALUES('I3','matranga-natkhov-2026');
INSERT INTO "convention_packages" VALUES('I3','drelichman-vidalrobert-voth-2021');
INSERT INTO "convention_packages" VALUES('I4','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('I4','chen-kung-ma-2020');
INSERT INTO "convention_packages" VALUES('I4','alsan-2015');
INSERT INTO "convention_packages" VALUES('I4','nunn-qian-2011');
INSERT INTO "convention_packages" VALUES('I5','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('I6','pascali-2017');
INSERT INTO "convention_packages" VALUES('I7','banerjee-etal-2019');
INSERT INTO "convention_packages" VALUES('I7','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('I8','lowes-etal-2017');
INSERT INTO "convention_packages" VALUES('I9','lowes-etal-2017');
INSERT INTO "convention_packages" VALUES('I10','schulz-etal-2019');
INSERT INTO "convention_packages" VALUES('J1','cantoni-dittmar-yuchtman-2018');
INSERT INTO "convention_packages" VALUES('J2','squicciarini-voigtlander-2015');
INSERT INTO "convention_packages" VALUES('J2','juhasz-2018');
INSERT INTO "convention_packages" VALUES('J2','banerjee-etal-2015');
INSERT INTO "convention_packages" VALUES('J2','enke-2019');
INSERT INTO "convention_packages" VALUES('J2','drelichman-vidalrobert-voth-2021');
INSERT INTO "convention_packages" VALUES('J3','schulz-etal-2019');
INSERT INTO "convention_packages" VALUES('J4','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('J4','acemoglu-restrepo-2019');
INSERT INTO "convention_packages" VALUES('J4','michalopoulos-papaioannou-2016');
INSERT INTO "convention_packages" VALUES('J4','eggers-etal-2015');
INSERT INTO "convention_packages" VALUES('J4','chen-kung-ma-2020');
INSERT INTO "convention_packages" VALUES('J4','spolaore-wacziarg-2009');
INSERT INTO "convention_packages" VALUES('J4','spolaore-wacziarg-2018');
INSERT INTO "convention_packages" VALUES('J4','hassell-holbein-2025');
INSERT INTO "convention_packages" VALUES('K1','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('K1','tabellini-2020');
INSERT INTO "convention_packages" VALUES('K1','andersen-etal-2017');
INSERT INTO "convention_packages" VALUES('K1','banerjee-iyer-2005');
INSERT INTO "convention_packages" VALUES('K1','pascali-2017');
INSERT INTO "convention_packages" VALUES('K1','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('K2','palma-2022');
INSERT INTO "convention_packages" VALUES('K2','nunn-qian-2014');
INSERT INTO "convention_packages" VALUES('K2','dippel-2014');
INSERT INTO "convention_packages" VALUES('K2','tabellini-2020');
INSERT INTO "convention_packages" VALUES('K2','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('K2','banerjee-etal-2015');
INSERT INTO "convention_packages" VALUES('K2','cantoni-dittmar-yuchtman-2018');
INSERT INTO "convention_packages" VALUES('K3','paker-stephenson-wallis-2023');
INSERT INTO "convention_packages" VALUES('K3','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('K3','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('K4','pascali-2017');
INSERT INTO "convention_packages" VALUES('K4','hassell-holbein-2025');
INSERT INTO "convention_packages" VALUES('K5','pascali-2017');
INSERT INTO "convention_packages" VALUES('K5','hassell-holbein-2025');
INSERT INTO "convention_packages" VALUES('K6','lowes-etal-2017');
INSERT INTO "convention_packages" VALUES('L1','acemoglu-autor-2011');
INSERT INTO "convention_packages" VALUES('L1','acemoglu-restrepo-2019');
INSERT INTO "convention_packages" VALUES('L1','galor-ozak-2016');
INSERT INTO "convention_packages" VALUES('L2','acemoglu-autor-2011');
INSERT INTO "convention_packages" VALUES('L3','acemoglu-autor-2011');
INSERT INTO "convention_packages" VALUES('L3','acemoglu-restrepo-2019');
INSERT INTO "convention_packages" VALUES('L4','hanlon-2015');
INSERT INTO "convention_packages" VALUES('L5','hanlon-2015');
INSERT INTO "convention_packages" VALUES('L6','kuhn-schularick-steins-2020');
INSERT INTO "convention_packages" VALUES('L7','paker-stephenson-wallis-2025');
INSERT INTO "convention_packages" VALUES('L7','kuhn-schularick-steins-2020');
INSERT INTO "convention_packages" VALUES('L8','galor-ozak-2016');
INSERT INTO "convention_packages" VALUES('L9','markevich-zhuravskaya-2018');
INSERT INTO "convention_packages" VALUES('L9','matranga-2024');
INSERT INTO "convention_packages" VALUES('L10','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('L11','galor-ozak-2016');
INSERT INTO "convention_packages" VALUES('L12','acemoglu-restrepo-2019');
INSERT INTO "convention_packages" VALUES('K7','alsan-2015');
INSERT INTO "convention_packages" VALUES('K7','nunn-qian-2011');
INSERT INTO "convention_packages" VALUES('K8','nunn-qian-2011');
INSERT INTO "convention_packages" VALUES('K8','heblich-trew-zylberberg-2021');
INSERT INTO "convention_packages" VALUES('C6','dell-jones-olken-2012');
INSERT INTO "convention_packages" VALUES('D7','drelichman-vidalrobert-voth-2021');
INSERT INTO "convention_packages" VALUES('H7','vandolder-etal-2015');
INSERT INTO "convention_packages" VALUES('K9','vandolder-etal-2015');
INSERT INTO "convention_packages" VALUES('H17','heblich-trew-zylberberg-2021');
INSERT INTO "convention_packages" VALUES('H18','heblich-trew-zylberberg-2021');
INSERT INTO "convention_packages" VALUES('K12','heblich-trew-zylberberg-2021');
INSERT INTO "convention_packages" VALUES('A1','matranga-2024');
INSERT INTO "convention_packages" VALUES('A1','koudijs-voth-2016');
INSERT INTO "convention_packages" VALUES('A1','pascali-2017');
INSERT INTO "convention_packages" VALUES('A1','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('A2','pascali-2017');
INSERT INTO "convention_packages" VALUES('B8','lennard-paker-2026');
INSERT INTO "convention_packages" VALUES('F5','palma-2022');
INSERT INTO "convention_packages" VALUES('G6','baten-crayen-voth-2014');
INSERT INTO "convention_packages" VALUES('H3','becker-pascali-2019');
INSERT INTO "convention_packages" VALUES('D2','huning-wolf-2026');
CREATE TABLE conventions (
  id TEXT PRIMARY KEY,           -- A1 ... L12, or K1..K6 for waiver classes
  topic TEXT NOT NULL,           -- section letter + title
  title TEXT NOT NULL,           -- the one-line rule
  body TEXT NOT NULL,            -- the full entry, markdown
  confidence TEXT,               -- CONFIRMED | TENTATIVE | mixed
  kind TEXT NOT NULL DEFAULT 'convention',  -- convention | waiver-class
  position INTEGER);
INSERT INTO "conventions" VALUES('A1','A. Collinearity and omitted (`o.`) columns','When collinearity comes from factor-variable terms or from ado-level screens, run a sequential sweep with `_cons` kept first, ordered by term degree, then varlist position, with base-carrying cells last.','- Rule: order the columns as below, then omit a column iff it lies in the span of `_cons` plus the columns already kept. The LATER-tried member of a dependency is the one omitted. For areg the order is `[_cons, absorb dummies, X]`.
- Order of the pass for fv varlists (`regress`, `_rmcoll`):
 - Terms by degree (number of elements in the term) first, then by varlist position: `regress y i.g#i.h i.g` posts what `regress y i.g i.g#i.h` posts, and `ibn.g#i.h dup` keeps `dup` (degree 1) and omits the collinear cell `2o.g#3o.h`.
 - Within one degree, varlist position decides: `i.hn i.g` with hn nested in g omits `4o.g`.
 - Inside a pure-factor term one of whose factors has a main effect in the model, and in every factor×continuous term (B4), the cells that carry a base level are tried LAST and so are the ones omitted: `i.g i.h i.g#i.h` (and `i.g##i.h`) omits `1b.g#2o.h 1b.g#3o.h 2o.g#1b.h 3o.g#1b.h 4o.g#1b.h`. With no main effect in the model the expansion order stands, and only the base cell and empty cells are out. A `bn` level (from `ibn.`) does not join the base-last group.
 - Plain (non-fv) variables are all degree 1, so for them this reduces to varlist order.
- ML commands use the sequential pass on PLAIN varlists too: with x3 = x1 + x2 on one scale, `ologit`, `oprobit`, `logit`, `poisson`, `tobit`, `nbreg`, `clogit` post `x1 x2 o.x3`, while `regress` (pivot sweep, A2) posts `o.x1 x2 x3` on the same data (cases adv-ologit-f, adv-heckman-b). `ivprobit` decides the omission instruments-first on the joint list (exogenous + instruments) and omits the column in BOTH equations: x3 = x1 + z1 omits x3 (an exogenous-first pass would omit z1, cases adv-ivprobit-c/d). R: `stata_ml_design()` (module stata_perfect_pred) = `stata_rmcoll()` expansion + the sequential pass + Stata''s names.
- Version control: under `version` 10.x or earlier, `areg` does NOT use this order. Its omissions are order-independent, as in A2: sweep the demeaned cross-product, with each column''s tolerance relative to its raw centred sum of squares (relative to the demeaned one, time-invariant columns survive as noise). From `version 11` on, `areg` follows the in-order rule above. Exact duplicates (the same variable twice) lose the later copy under both versions; when diagonals tie to rounding, the pick can flip (A4).
- Not reproduced: a plain variable that duplicates a cell with no main effect (`i.g#i.h z43`). Stata omits the cell `4.g#3.h` and keeps `z43`.
- Applies to: `regress` with `i.`/`c.#i.` terms; `areg`; `ivregress` (`_rmcoll` on the regressor list, then Z); `logit`/`probit` (`_rmcoll`); `xtreg` explicit regressors; `ivreg28`''s `_rmcollright` on `[_cons, exexog, inexog]`. Not `_rmcoll, forcedrop` on plain variables (A3). The order is shared; the tolerance is not: `regress` with a factor term, `areg` and `xtreg, fe` drop at 1e-8 of the centred (within) diagonal, `_rmcoll` and the commands that call it (`logit`, `probit`, `poisson`, `qreg`, `ivregress`, `newey`) at 1e-9 of the uncentred diagonal (A3).
- R: `stata_rmcoll()` in the library (Python twin `stata_rmcoll`) expands factor terms and runs the sequential pass in `(degree, varlist position, base-carrying cells last)` order, with `absorb =` for absorbed indicators; `stata_areg(..., version = )` and `xtreg_fe_stata(..., version = )` apply the `version >= 11` vs `< 11` switch automatically.
- Evidence (CONFIRMED):
 - Nunn and Qian 2011, Alsan 2015: Nunn and Qian 2011 sets `version 10.1`; across 95 `xi: areg` records the in-order sweep gave 22 wrong picks in one record, and the A2 sweep reproduced every record without tied diagonals. That still leaves 19–23 of the paper''s 109 records with exactly tied or tolerance-edge groups, each needing an A4 waiver (re-run 2026-11-08: the 12 Table 3 cut-off windows, whose balanced panels give identical diagonals; Table 7''s `i.year*cont_*`; Europe''s `i.year*i.isocode`; France''s `i.BIRTHDEC*i.REGION`).
 - Fixture case ols-rmcoll (R and Python 10/10).
 - Verified in Bernini et al. 2025 ("_cons-first varlist-order flag-on-collapse, NOT magnitude-pivot"); Nakamura and Steinsson 2014; Markevich and Zhuravskaya 2018.
 - Green packages that use it: Nakamura and Steinsson 2014 (100/100); Michalopoulos and Papaioannou 2016 (62/62); Bernini et al. 2025 (273/273); Markevich and Zhuravskaya 2018 (11/11); Enke 2019 (181/181); Dippel 2014; Becker and Pascali 2019.
 - Chaney 2013: `logit … y1-y5 greaterthan5` drops `greaterthan5`.
 - Screen findings on Nunn and Qian 2014: "`_rmcoll` itself drops later-positioned members — verified".','CONFIRMED','convention',1);
INSERT INTO "conventions" VALUES('A2','A. Collinearity and omitted (`o.`) columns','When plain (non-fv) variables are collinear inside compiled `_regress`, the omission is order-independent. Reproduce it with a max-diagonal symmetric sweep.','- Rule: sweep the cross-product pivoting on the largest remaining diagonal. Flag a column when its residual diagonal is ≤ 1e-9 × its OWN original diagonal; use a per-column tolerance, not a global-max one.
- For `regress`, sweep the CENTRED (deviation) cross-product, so `_cons` is never a candidate, and rebuild `_cons` and its V row afterwards by partitioned inverse.
- For old `ivreg`, sweep the RAW X''X with `_cons` as an ordinary but force-kept column.
- Applies to: `areg` under `version` 10.x or earlier (A1); `regress` and `xi: regress` with `_I*`/user dummies, old `ivreg`, `xtreg`''s internal syminv (applied to the demeaned X), and the screen inside `reg2hdfespatial`.
- Counter-example: commands that run `_rmcoll` in varlist order (ivreg2, ivregress, qreg, weakiv, ivreg28, and reghdfe''s ordered invsym after partialling) omit the LATER member (A1): of `x1 x2 x3` with x3 = x1 − 2·x2 they omit x3, where `regress` omits x2.
- R: `stata_rmcoll()` in the library (on plain varlists without factor terms or `absorb =`), `syminv_keep()` (max-diagonal symmetric sweep on a cross-product matrix, per-column tolerance `1e-9`), and `stata_invsym()`. Called automatically by `stata_reg()`, `stata_areg(..., version = 10)` and `xtreg_fe_stata(..., version = 10)`.
- Evidence (CONFIRMED):
 - Screen findings on Nunn and Qian 2014: "Varlist order does NOT affect picks … max-diag-style screen".
 - Green packages: Squicciarini and Voigtländer 2015 (204/204); Matranga 2024 (23/23); Spolaore and Wacziarg 2009, 2018 (74/74, `screen_X` uses `syminv_keep`); Banerjee and Iyer 2005; Nunn and Qian 2014; Andersen et al. 2017; Markevich and Zhuravskaya 2018 (`xtreg`).
 - The per-column tolerance fix came from Banerjee and Iyer 2005.','CONFIRMED','convention',2);
INSERT INTO "conventions" VALUES('A3','A. Collinearity and omitted (`o.`) columns','Which collinearity rule applies: fv terms take the sequential sweep (A1); plain `_rmcoll` is in order at 1e-9 of the uncentred diagonal; compiled `_regress`/`invsym` and `_rmcoll, forcedrop` on plain variables take a magnitude pivot.','- Rule:
 - fv-notation terms: the sequential sweep in A1''s order (degree, position, base-carrying cells last).
 - `_rmcoll …, forcedrop` (abbreviated `force`, as ebalance calls it) on plain variables: a PIVOTED sweep on the RAW scale. At each step keep the variable with the largest remaining residual sum of squares after the constant and the variables already kept. Drop a variable whose residual falls below 1e-9 of its own variance (1−R² ≤ 7.5e-10 dropped, ≥ 1.06e-9 kept). Exact duplicates: the EARLIER variable wins the tie. Form the pivot matrix as `cross(X,X) − s s''/n` in double, not by centring first, because the sign of a 1e-13 difference decides some picks.
 - Plain-variable dependencies resolved inside compiled `_regress` or `invsym`: the magnitude rule (A2).
 - Plain-variable `_rmcoll` WITHOUT `forcedrop`: IN ORDER. `_cons` first, then the columns in varlist order; a column goes when its pivot is below 1e-9 of its UNCENTRED (weighted) diagonal Σw·x², which is invsym''s test without the pivoting. `_rmcoll x1 x2 x3` with x3 = x1 + x2 omits x3, and `x3 x1 x2` omits x2 (`regress` omits x2 in the first). A column with 1 − R² = 1.2e-9 on the column before it is kept, one at 1e-9 dropped. Not shift-invariant: with x1 = 1000 + N(0,1) the cut moves to 1 − R² ≈ 1e-3 (kept at 1.1e-3, dropped at 9e-4). `r(k_omitted)` counts base levels as well as omitted columns.
- The three tolerances, by command (verified on StataNow 19.5):

 | rule | tolerance | commands |
 |---|---|---|
 | pivot sweep (A2) | 1e-9 of the centred diagonal (uncentred under `noconstant`), largest pivot first | `regress` on a plain varlist |
 | in order (A1), regress''s | 1e-8 of the centred (within) diagonal, shift-invariant | `regress` with a factor term, `areg`, `xtreg, fe` |
 | in order (A1), `_rmcoll`''s | 1e-9 of the uncentred diagonal | `_rmcoll` itself, `newey`, `logit`, `probit`, `poisson`, `qreg`, `ivregress` |

 At 1 − R² = 5e-9 every command in the last row, and `ivreg2`, keeps the column; regress-with-a-factor, `areg` and `xtreg, fe` drop it. `ivreg2` runs its own in-order invsym sweep on the DEMEANED cross-product (G5), so its tolerance is relative to the centred diagonal; the shifted-x probe was read for `_rmcoll` and `newey` only.
- ebalance.ado v1.5.5 runs `_rmcoll fvarlist if touse & D==0, force` (which decides what is balanced) and then `_rmcoll varlist …, expand` (labels only), so its printed labels can name the wrong variables (match-ebalance-a6: the row labelled x1 carries x2).
- Working procedure for a translator:
 1. fv terms → A1; `forcedrop` on plain variables → the pivot above; plain `_rmcoll` (called directly, or inside `newey`) → in order at 1e-9 of the uncentred diagonal.
 2. If the reference''s `o.` set differs, try A2: centred for `regress`, raw for old `ivreg`.
 3. If only the identity of a member inside a tied group still differs, waive it (A4).
- R: `stata_rmcoll()` in the library selects A1 when any factor term or `absorb =` is present and A2 on plain varlists; `ebalance_stata()` implements `_rmcoll, forcedrop` on control-group moments. `stata_rmcoll(..., sequential = TRUE)` applies `_rmcoll`''s own rule (the table''s last row; `newey_stata()` uses it); `sequential = NULL` (the default) is regress''s choice and `FALSE` the pivot sweep whatever the varlist. Ports that sweep an uncentred cross-product with `_cons` forced first themselves (ivregress, qreg, weakiv, the xtreg IV paths, the ML `.ppred_dependent`) already apply the last row.
- Not reproduced: `newey` at the 1e-9 margin. With 1 − R² = 3e-9 it posts `o.xm` with b = 0 but a filled V row, so it applies a second check after `_rmcoll`; keep fixtures away from that margin (cases/adv-rmcoll-b/NOTES.md).
- Evidence: Bernini et al. 2025 (fv) needs A1 and A2 fails there; Squicciarini and Voigtländer 2015; Banerjee and Iyer 2005; Spolaore and Wacziarg 2009, 2018 (plain) use A2. Ashraf and Galor 2013; Koudijs and Voth 2016 both show in-order failing on plain variables. Fixture cases: library notes (probes on match-ebalance-a6 control rows: `x1 x2 x4 x3` drops x1 in all six orders tried; `x11 x1 x2` with x11 = x1 + 3·x2 drops x2; `x10 = .001·x1` keeps x1 in either order; a duplicate `x6 = x1` loses to the earlier variable; 30 random designs, port = Stata in all 30); cases match-ebalance, match-ebalance-a1–a4, a6, a3w. Plain `_rmcoll`: synth case adv-rmcoll-b (direct `_rmcoll` calls and `newey`; 10/10 R and Python, 32 diffs under the old centred 1e-8 rule).
- Confidence: CONFIRMED for each named rule, plain `_rmcoll` without `forcedrop` included (verified on Stata 19.5).','CONFIRMED','convention',3);
INSERT INTO "conventions" VALUES('A4','A. Collinearity and omitted (`o.`) columns','Do not chase the omitted member inside an exactly tied collinear group. Match the group and the count, and waive the member identity.','- Rule: the member Stata picks depends on the floating-point path. Its choice varies with y on an identical X, and between Stata machines on identical data.
- Applies to: `xi:` dummy blocks whose sum equals `_cons` (base level absent from the sample), year/pair dummy traps, and duplicate columns.
- The omitted COUNT can differ as well, at the tolerance edge: Stata can keep an exactly collinear column. Nunn and Qian’s (2011) France `xi: reg … i.BIRTHDEC*i.REGION i.BIRTHYR i.TOWNBIRT` (version 10.1, about 1,700 columns) has 19 exact null directions (pivoted-QR |r_ii|/max ≈ 1e-19, the next 3.3e-6); the A2 sweep omits 19 and Stata 18, posting `e(rank)` 1643 below `df_m + 1` = 1718. rss, r2 and ll still match; `df_r` is one smaller, so every se is off by exactly sqrt((N−K_stata)/(N−K_port)) and F likewise. Waive with that evidence; never tune the tolerance to reproduce the count.
- Equal-weight dependencies under an invsym/sweep pivot (x3 = x1 + x2, a dummy trap, a full set of period dummies once differenced, `test x1 = x2` accumulated onto `test x1 x2`): the last two candidates'' pivots tie exactly in exact arithmetic, and Stata''s rounding decides which is dropped; no rule reproduces it (Mata `invsym()` on demeaned x1, z1, x3 = x1 + z1 dropped z1 in 39 of 60 draws and x1 in 21, unrelated to their variances). Synthetic cases must use distinct-magnitude weights (x3 = x1 + 2·x2) to be identifiable; on real data the mismatch is a reparametrisation of the collinear block only. `_rmcoll`''s sequential pass (A1) has no such tie.
- R: waiver lines in `EXPECTED`.
- Evidence (CONFIRMED, gate green via waiver):
 - Nunn and Qian 2011 France lines 37, 39, 64 and 66, in both the R and the Python translation (the count case).
 - `EXPECTED` of Andersen et al. 2017 (18); Banerjee and Iyer 2005 (8; "this machine''s own Stata … also omits _Iyear_1979"); Nunn and Qian 2014 (A); Pascali 2017 (4); Koudijs and Voth 2016 (2); Tabellini 2020 (A).
 - Andersen et al. 2017, note `COLLINEARITY_MEMBER_SWAP.md` (the pick changes with y on the same X).','CONFIRMED','convention',4);
INSERT INTO "conventions" VALUES('A5','A. Collinearity and omitted (`o.`) columns','Never omit `_cons` in OLS-type commands.','- Rule: if a screen flags `_cons`, re-sweep with `_cons` protected so that a regressor takes the flag.
- Applies to: `regress`, `xi: regress`, `areg`, old `ivreg`.
- R: `stata_rmcoll()` in the library (with `constant = TRUE`, the default) sweeps `_cons` first so it is never omitted.
- Evidence: Andersen et al. 2017; Nunn and Qian 2014 headers, green via waivers. CONFIRMED.','CONFIRMED','convention',5);
INSERT INTO "conventions" VALUES('A6','A. Collinearity and omitted (`o.`) columns','Stata''s old `ivreg` and `regress` post omitted columns as zeros in `e(b)`/`e(V)`. Emit them as b = 0 (or drop them) rather than NA.','- Applies to: `ivreg`, `regress`.
- R: `stata_reg()`, `stata_areg()`, `xtreg_fe_stata()`, `ivreg2_fit()`, `logit_stata()` and `probit_stata()` in the library post omitted and base columns as zero `o.`/`b.` rows in `b` and `V`; `dump_est()` drops `NA`, and `check.py` ignores 0/0 entries.
- Evidence: Nunn and Qian 2014 (green via waivers). CONFIRMED.','CONFIRMED','convention',6);
INSERT INTO "conventions" VALUES('A7','A. Collinearity and omitted (`o.`) columns','Under version ≤10 (`xi:`-prefixed `ivreg28` and `regress` in old-version context), all-zero columns are flagged first; each remaining exact dependency then drops the member with the smallest X''X diagonal (ties go to the last index). `_cons` is never the victim.','- Applies to: `xi: reg`, `xi: ivreg28`.
- R: `stata_areg(..., version = 10)`, `xtreg_fe_stata(..., version = 10)` and `iv28_stata()` in the library.
- Evidence: Baten, Crayen, and Voth 2014 (36/36). CONFIRMED.','CONFIRMED','convention',7);
INSERT INTO "conventions" VALUES('A8','A. Collinearity and omitted (`o.`) columns','`ivreg28` coefficients come from a `mat accum` plus `syminv` path. On ill-conditioned dummy designs, replicate that path (syminv sweeping in reverse column order) rather than QR.','- Applies to: `ivreg28`.
- R: `iv28_stata()`, `st_syminv()` and `stata_invsym()` in the library.
- Evidence: Baten, Crayen, and Voth 2014 (36/36). CONFIRMED.','CONFIRMED','convention',8);
INSERT INTO "conventions" VALUES('A9','A. Collinearity and omitted (`o.`) columns','A regressor that duplicates the dependent variable stays in the Stata model (b ≈ 1, all other coefficients ≈ 0). R''s formula machinery silently removes it.','- Rule: alias the right-hand-side copy and rename it back afterwards.
- Applies to: `regress`.
- R: `stata_reg()` in the library builds the design matrix directly (not through R''s `formula`), so a regressor duplicating `y` stays in the model.
- Evidence: Eggers et al. 2015 (134/134). CONFIRMED.','CONFIRMED','convention',9);
INSERT INTO "conventions" VALUES('A10','A. Collinearity and omitted (`o.`) columns','Old `ivreg` screens only the EXCLUDED instruments with `_rmcoll`. All other collinearity is resolved inside compiled `_regress`, which sweeps Z''Z and then X''PzX.','- Applies to: `ivreg`.
- R: `ivregress_2sls_stata(..., small = TRUE)` and `stata_rmcoll()` / `syminv_keep()` in the library.
- Evidence: Nunn and Qian 2014; Banerjee and Iyer 2005. CONFIRMED.','CONFIRMED','convention',10);
INSERT INTO "conventions" VALUES('B1','B. Factor variables, `xi:`, names, abbreviations','Build `i.x` levels on the ESTIMATION SAMPLE.','- Rule: the base is the lowest level present in the estimation sample (unless `ib#.`/`fvset` says otherwise). Name columns `<lev>.<var>` and the base `<lev>b.<var>`.
- Applies to: all commands that accept fv.
- R: `stata_rmcoll()` in the library (Python twin `stata_rmcoll`) builds `i.` levels and chooses the base on the estimation sample (`rows`).
- Evidence: Enke 2019; Schulz et al. 2019; Paker, Stephenson, and Wallis 2025 (all green). CONFIRMED.','CONFIRMED','convention',11);
INSERT INTO "conventions" VALUES('B2','B. Factor variables, `xi:`, names, abbreviations','Build `xi: i.x` dummies over the whole IN-MEMORY dataset, not the estimation sample.','- Rule: the base is the smallest value (or `char <var>[omit]`). Nonnegative integers are coded by their values; a string, or a variable with any negative or non-integer value, is coded by rank 1..k in sort order (byte order for strings). Name dummies `_I` + first 9 characters of the variable + `_` + code. `""` and missing are not levels; a dummy is missing where its variable is.
- A level that is empty in the estimation sample still appears in `e(b)` as an omitted column, and community ados count it in K.
- After the dataset shrinks (`keep if`), `xi` renumbers.
- Applies to: the `xi:` prefix, `xi i.x`.
- R: `stata_xi()` in the library (Python twin `stata_xi`); pass it the in-memory data frame, not the estimation sample.
- Evidence: Baten, Crayen, and Voth 2014; Banerjee and Iyer 2005; Andersen et al. 2017; Matranga 2024 (`xi i.geogroup` "on the FULL collapsed data"); Schulz et al. 2019; probes and cases data-xi-1, fv-xi-regress in fixture suite (10/10 R and Python). CONFIRMED.','CONFIRMED','convention',12);
INSERT INTO "conventions" VALUES('B3','B. Factor variables, `xi:`, names, abbreviations','`xi:` expands only the `i.` terms of the varlist; everything else passes through verbatim.','- Rule: `xi` interaction names are truncated as `_I` + first 3 characters of the categorical + `X` + first max(3, 6 − d) characters of the continuous variable + `_` + level, where d is the number of digits of the categorical''s LARGEST level (1 digit: 5 characters, `_IlonXabcde_2`; 2 digits: 4; 3 or more: 3, `_IyeaXlnp_2000`). Main effects are `_I` + first 9 characters + `_` + level (`_Icountryco_2`).
- `xi: i.a*i.b` and `i.a*x` emit the main effects once, then the interactions with a outer.
- Stub collisions: when a later term truncates to a stub already in use, `xi` replaces the `_` after the stub with `a`, `b`, `c`, … for the second, third, … term: `_IyeaXln__1200` then `_IyeaXln_a1200`; `_IyeaXleg_1100` then `_IyeaXlega1100`, `_IyeaXlegb1100`. Main-effect stubs collide the same way (`_Icountryco_2`, then `_Icountrycoa2`).
- `i.year` repeated across terms (`i.year*x1 i.year*x2 i.year`) puts the same `_Iyear_*` variable in the varlist several times; only one copy is estimable (A1).
- Applies to: `xi:`.
- R: `stata_xi()` in the library (Python twin `stata_xi`): returns the data with the dummies and the expanded varlist in the order `xi` hands it to the command; `stata_unab()` for the non-`i.` tokens (wildcards, ranges, abbreviations).
- Evidence: Nakamura and Steinsson 2014 (100/100); Bernini et al. 2025; Nunn and Qian 2014. CONFIRMED; collisions and repeats from Nunn and Qian 2011, Alsan 2015. Stub lengths probed 2026-10-30 for 1- to 6-digit levels (fixture suite/verified against Stata x3.do); the earlier min(4, 7 − digits) rule was wrong for 1- and 3-digit levels.','CONFIRMED','convention',13);
INSERT INTO "conventions" VALUES('B4','B. Factor variables, `xi:`, names, abbreviations','`c.x#i.y` without an `i.y` main effect gets a column for EVERY level, including the base; when plain x is also in the model the base cell is omitted and posted `<lev>b.y#co.x`.','- Rule: when this is redundant with a plain `x`, Stata omits the base-level cell. To get that, order the columns non-base first and base last before the sequential sweep (A1''s base-last rule for factor×continuous terms).
- Names: the omitted base cell is `<lev>b.y#co.x`, with `b` on the factor and `co.` on the continuous element. `c.x1 i.g#c.x1` and `i.g##c.x1` post `1b.g#co.x1 2.g#c.x1 …`, and `ib(last).g##c.x1` posts `… 4b.g#co.x1`. The name is `<lev>b.y#c.x` only when the base slope is ESTIMATED, i.e. with no x main effect: `i.g#c.x1` → `1b.g#c.x1 2.g#c.x1 …`. A further duplicate of x is `o.`: `i.g##c.x1 x1b` → `1b.g#co.x1 … o.x1b`.
- The factor element is named first whatever the typed order: `c.x2#i.occ` posts `1b.occ#c.x2` (B8).
- Standard coefficient-comparison gates that skip zero `<n>b.` and `o.` columns will miss name discrepancies there; check coefficient names explicitly.
- Applies to: fv interactions.
- R: `stata_rmcoll()` in the library (Python twin `stata_rmcoll`) orders non-base cells before base cells in `c.x#i.y` terms and names omitted base cells `<lev>b.y#co.x`.
- Evidence: Bernini et al. 2025 (273/273, order). Fixture case ols-rmcoll (R and Python 10/10).','CONFIRMED','convention',14);
INSERT INTO "conventions" VALUES('B5','B. Factor variables, `xi:`, names, abbreviations','`i.a#i.b` without main effects includes every cell except the joint base cell (both levels at base).','- Applies to: fv interactions.
- R: `stata_rmcoll()` in the library (Python twin `stata_rmcoll`).
- Evidence: Bernini et al. 2025. CONFIRMED.','CONFIRMED','convention',15);
INSERT INTO "conventions" VALUES('B6','B. Factor variables, `xi:`, names, abbreviations','Resolve variable-name abbreviations the way Stata does: an exact match first, else a UNIQUE prefix (error if ambiguous).','- Rule: this applies inside `i.`, `cl()`, `absorb()` and generated-variable references too (e.g. `i.prov` resolves to `provid`).
- Applies to: every command.
- R: `stata_unab(df, tokens)` in the library (Python twin `stata_unab`).
- Evidence: Schulz et al. 2019 (1166/1166); Chen, Kung, and Ma 2020; Squicciarini and Voigtländer 2015; Paker, Stephenson, and Wallis 2023; Banerjee et al. 2015; Lennard and Paker 2026; Andersen et al. 2017; Acemoglu and Restrepo 2019; Alesina, Miano, and Stantcheva 2023; Eggers et al. 2015; Matranga 2024; Jedwab, Johnson, and Koyama 2022 — all green. CONFIRMED.','CONFIRMED','convention',16);
INSERT INTO "conventions" VALUES('B7','B. Factor variables, `xi:`, names, abbreviations','Varlist wildcards (`reg*`, `min_dist*`, `year_Iid*`) expand in DATASET column order, not alphabetical order.','- Applies to: every command.
- R: `stata_unab(df, pattern)` and `stata_collapse()` in the library expand `*`, `?`, `~` and `a-b` ranges in dataset column order.
- Evidence: Autor et al. 2020; Banerjee and Iyer 2005; Markevich and Zhuravskaya 2018; Nunn and Puga 2012. CONFIRMED.','CONFIRMED','convention',17);
INSERT INTO "conventions" VALUES('B8','B. Factor variables, `xi:`, names, abbreviations','Dump coefficient names exactly as Stata writes them, factor-variable names included (factor elements first, `##` in binary-counting order, sticky bases).','- Rule: `L.x`, `L2.x`, `F.x`; `(Intercept)` becomes `_cons`; strip fixest/ivreg2r backticks and the ivreg2r `fit_` prefix.
- The gate accepts `1.x` ≡ `x` and strips a single equation prefix.
- Factor-variable names follow Stata''s expansion:
 - A cell lists its FACTOR elements first, then its continuous ones, each group in varlist order: `c.x2#i.occ` posts `1b.occ#c.x2 2.occ#c.x2 …`; `c.x##i.f` posts `1b.f#co.x 2.f#c.x`; `c.x#i.f#c.z` posts `1b.f#c.x#c.z`; `i.g#c.x#i.f` posts `1b.g#1b.f#c.x`. The cells are still enumerated with the first factor varying slowest.
 - `##` expands in binary-counting order: a, b, a#b, c, a#c, b#c, a#b#c, d, a#d, …; `c.x1##i.f##i.h##c.z` posts x1, f, x1#f, h, x1#h, f#h, x1#f#h, z, x1#z, f#z, x1#f#z, h#z, …. This is not "all main effects first". Only the posted order changes: the collinearity pass still takes terms by degree (A1).
 - A base is sticky: an explicit `ib#.`, `ib(first|last|freq|#k).` or `ibn.` on a variable is its base in every term, typed before or after it. `x1 ib(last).occ i.occ#c.x2` and `i.occ#c.x2 x1 ib(last).occ` both post `4b.occ#c.x2`; `i.occ#i.h ib2.h` posts `1b.occ#2b.h`; `i.occ ib2.occ` collapse into one term.
 - Two different explicit specs on one variable are r(198) "factor variable base category conflict", even when they name the same level (`ib1.` with `ib(first).`, `ib4.` with `ib(last).` on four levels, `ib(#2).` with `ib2.`); `ib(none).` and `ibn.` are one spec.
 - Inside an interaction a variable with no operator is a factor: `g#h` is `i.g#i.h`, `g##h` posts the main effects `1b.g 2.g …` too, `g#c.x` is `i.g#c.x`, and `x#g` with a continuous x is r(452). Alone, a bare variable stays continuous.
- Gate remark: a suite that compares names only for the last e(b) of a case, and keys the other fits by position, misses all of the above. To compare names across several fits, post one e(b) whose names are spelled `m<k>_<name>` (`.` → `_`, `#` → `__`), as adv-rmcoll-a does; one Stata matrix cannot carry two bases for one variable.
- Applies to: all commands.
- R: `.clean_stata_coef_names()` in `dump_est.R` and `.stata_names()` in the library. `stata_rmcoll()` (Python twin `stata_rmcoll`) applies every factor-variable rule above, `ib(#k).` included; the older workarounds (reghdfe''s `.rh_sticky_base`, the ML modules'' `.ppred_fv_first`/`.ppred_fv_expand`, the name reordering in `stata_areg`, `stata_xtreg` and `ivreg2`) are now redundant but harmless.
- Evidence: all packages; synth case adv-rmcoll-a, which compares every fit''s names (10/10 R and Python; the old module had 38 wrong names per engine). CONFIRMED.','CONFIRMED','convention',18);
INSERT INTO "conventions" VALUES('B9','B. Factor variables, `xi:`, names, abbreviations','A `version 12` statement in a do-file changes defaults (e.g. qreg''s VCE; see I7). Read and honour `version` lines.','- Applies to: any command.
- R: pass `version =` to `stata_areg()`, `xtreg_fe_stata()` and `qreg_stata()` in the library.
- Evidence: Banerjee et al. 2019 (`version 12` at analysis_cell_RCT.do:9; 112/112). CONFIRMED.','CONFIRMED','convention',19);
INSERT INTO "conventions" VALUES('C1','C. Missing values and expression semantics','Treat missing as +∞ in EVERY comparison, not only in `if` subsets.','That covers `gen … if`, `replace … if`, `keep`/`drop if`, and conditions inside `cond()`.
- Truth table: `x > c` and `x >= c` are TRUE for missing; `<`, `<=` and `==` are FALSE; `~=` is TRUE; `. == .` is TRUE.
- Examples: `gen type=1 if s>=.25` sets type = 1 on rows where s is missing; `drop if pence>18` drops rows where pence is missing.
- Estimation samples too: a translated `if year >= 2002` must keep rows with a missing year (adv-xtreg-a model 6 failed until it did).
- R: `st_gt()`, `st_ge()`, `st_lt()`, `st_le()`, `st_eq()`, `st_neq()`, `st_inrange()` and `st_cond()` in the library (Python twins in `common.py`).
- Evidence: Spolaore and Wacziarg 2009, 2018; Bernini et al. 2025; Enke 2019; Baten, Crayen, and Voth 2014; Alesina, Miano, and Stantcheva 2023; Paker, Stephenson, and Wallis 2025; Paker, Stephenson, and Wallis 2023 (translation, `data_prep.R:230`). CONFIRMED.','CONFIRMED','convention',20);
INSERT INTO "conventions" VALUES('C2','C. Missing values and expression semantics','A Stata condition is never missing: a comparison built with C1 is TRUE or FALSE, and a bare variable or expression used as a condition is TRUE when missing (missing ≠ 0).','- Rule: build comparisons with C1 and do not let R''s NA propagate. An NA from a C1-style comparison maps to FALSE (`keep if`) or to not-dropped (`drop if`).
- Exception: a bare numeric variable or expression used as a truth value (`if insample`, `if flag`, `& nobaltics`) means `v != 0`, and missing ≠ 0, so a MISSING value is TRUE. The row is kept by `keep if v`, counted by `count if v`, enters estimation under `cmd … if v`, gets the value under `gen y = 99 if v`, and is dropped by `drop if v`. R: `is.na(v) | v != 0`; never `!is.na(v) & v` or `as.logical(v)` with NA → FALSE. Only an explicit comparison (`if flag == 1`) excludes missing.
- Library ports: the condition argument of `egen_if()`, `xtile_stata()`/`pctile_stata()`, `stata_duplicates_tag()`/`stata_duplicates_drop()`, `st_recode(touse =)`, `st_encode(subset =)`, `stata_expand(if_subset =)` and `stata_gen_runiform()` reads a NUMERIC vector as a bare `if v` (`stata_if_flag()`) and a LOGICAL one as given (NA = out). Pass the raw 0/1 variable for `if flag` (never `df$flag == 1`, which drops the missing rows) and build every other condition with C1''s `st_gt()`/`st_eq()`. `summarize_stata()` takes no condition: subset its input with `stata_if_flag()`. Cases adv-egen-a (`egen m = mean(x) if flag, by(g)`: 173 cells differed before the fix), adv-egen-b, adv-xtile-a, adv-dataops-a, adv-recode-a, adv-util-a (10/10 R and Python)
- R: `stata_if_flag(v)` (`is.na(v) | v != 0`) and `st_if(df, expr)` in the library (Python twins `stata_if_flag`, `st_if`), plus `st_gt()`..`st_neq()` for C1 comparisons.
- Evidence: Baten, Crayen, and Voth 2014; Andersen et al. 2017; Markevich and Zhuravskaya 2018. Fixture cases: post-test-ivreghdfe. 3 missing; 251 rows pass the model''s nonmissing filter with `insample` vs 248 with `insample == 1`; a port written `!is.na(x) & x` failed F 66.49 vs 71.21; NOTES item 9); post-margins-probit/fixture probe (`count if flag` 297 vs `count if flag == 1` 293; 260 vs 256 within the model sample); cases/cov-xtile-1/NOTES.md 49-55 (`smp = 1,1,1,1,0,.` → `count if smp` = 5; moving 3 rows into the sample relabelled xtile bins). FUZZ r 10/10 (ivreghdfe), GATE r 20/20 (all three). CONFIRMED.','CONFIRMED','convention',21);
INSERT INTO "conventions" VALUES('C3','C. Missing values and expression semantics','Arithmetic producing ±Inf or NaN in R is missing in Stata.','- Rule: x/0 → `.`; `ln(x≤0)` → `.`; `sqrt(x<0)` → `.`.
- R: `st_div()`, `st_log()` and `st_sqrt()` in the library (Python twins in `common.py`).
- Evidence: Squicciarini and Voigtländer 2015; Lennard and Paker 2026; Pascali 2017; Koudijs and Voth 2016; Spolaore and Wacziarg 2009, 2018. CONFIRMED.','CONFIRMED','convention',22);
INSERT INTO "conventions" VALUES('C4','C. Missing values and expression semantics','Stata''s `max()`/`min()` functions and `egen rowmax`/`rowmean` ignore missings; the result is missing only if ALL inputs are missing.','- Applies to: `max()`, `egen rowmax/rowmean`.
- R: `egen_rowmax()` and `egen_rowmean()` in the library (Python twins in `common.py`).
- Evidence: Cantoni, Dittmar, and Yuchtman 2018; Acemoglu and Restrepo 2019. CONFIRMED.','CONFIRMED','convention',23);
INSERT INTO "conventions" VALUES('C5','C. Missing values and expression semantics','Under Stata''s sort rule, numeric missing sorts LAST but the empty string (string missing) sorts FIRST.','So `bysort g (x): replace x = x[1]` picks the smallest non-missing value when x is numeric.
- Numeric keys: `.` sorts after every number. R: `order(..., na.last = TRUE)`.
- String keys: Stata''s string missing is `""`, an ordinary value that sorts FIRST, and strings sort by bytes (`" alpha" < "Alpha" < "alpha" < "Beta"`). R reads `""` as `NA_character_`, so map it back to `""` (or a `"\001"` sentinel) before ordering, and use `method = "radix"` for byte order. One `na.last` setting cannot serve both key types.
- Applies to: `sort`, `by`/`bysort`, and every command that orders groups: `collapse`/`gcollapse` output order, `reshape` i() order, `fillin`, `egen`/`gegen group()` codes (with `missing`, `""` gets the first code and `.` the last), and `tsset`/`xtset` (a missing panel id or time sorts last).
- R: `stata_sort(df, vars)`, `stata_collapse()`, `stata_reshape_long()`/`stata_reshape_wide()`, `stata_fillin()`, `egen_key()` and `gegen_group()` in the library (Python twins in `common.py`).
- Evidence: Cantoni, Dittmar, and Yuchtman 2018 (16/28 + 12 waived; the waivers concern SEs, not this rule). Fixture cases: cov-reshape-2, cov-collapse-1, cov-gcollapse-1, cov-fillin-1, cov-gegen-1 and cov-tsfill-1 (each FUZZ r 10/10, GATE r 20/20, python 10-20/20); cases/cov-fillin-1/NOTES.md 52-56; cases/cov-gegen-1/NOTES.md 33-38. The mutation "missing string key sorted last" is caught by cov-reshape-2. CONFIRMED.','CONFIRMED','convention',24);
INSERT INTO "conventions" VALUES('D1','D. Storage type, floats, and display rounding','A new variable takes the session type `c(type)`. `replace` keeps the variable''s existing storage type unless the new values do not fit; then the type WIDENS, and it never narrows or truncates.','- Rule: under the gate''s `set type double`, `gen`, `egen` and `collapse` results are doubles. A `replace` on a float column read from a `.dta` stays float and is re-rounded to float32, so round replaced values through a 4-byte float.
- Widening: a longer string widens the str# (`replace s = "a much longer string value"` on a str12 prints "variable s was str12 now str26"). `append`/`merge` widen to hold the using data ("variable s was str8, now str13 to accommodate using data''s values"; "variable uid was byte, now int"). A port that truncates strings to the imported width is wrong; R/pandas strings need no fix.
- Integer types receiving non-integers (TENTATIVE; recorded in cov-spatgsa-1/NOTES.md 49-58 without a saved log): byte/int are promoted to FLOAT, not double (`gen byte b = 1 … replace b = b - 0.7` gives b[1] = .30000001192092896), and long to double, even under `set type double`. Consequence: an all-integer CSV column, which `import delimited` types byte/int/long even with `asdouble`, carries float32 deviations when an ado demeans it in place (spatgsa''s Moran I was 3.3e-6 relative off a double computation). Probe to confirm: `clear` / `set type double` / `set obs 3` / `gen byte b = 1` / `gen int i = 1` / `gen long l = 1` / `replace b = b - 0.7` / `replace i = i - 0.7` / `replace l = l - 0.7` / `describe b i l` / `di %21x b[1] _n %21x i[1] _n %21x l[1]`.
- Applies to: `gen`, `egen`, `replace`, `collapse`, `append`, `merge`.
- R: `to_float32()` in the library (Python twin `to_float32`).
- Evidence: Spolaore and Wacziarg 2009, 2018; Koudijs and Voth 2016 ("reference run computes gen/egen/collapse results in double (verified)… replace … keeps float"), Ashraf and Galor 2013. Fixture cases: cases/cov-replace-1/run_stata.log 342-343, cases/cov-append-1/run_stata.log 301, cases/cov-merge-3/run_stata.log 582 (each FUZZ r 10/10, GATE r 20/20); cases/cov-spatgsa-1/NOTES.md 49-75 (integer promotion, not logged). CONFIRMED (float stays float; types widen). TENTATIVE (byte/int → float).','CONFIRMED','convention',28);
INSERT INTO "conventions" VALUES('D2','D. Storage type, floats, and display rounding','Under the default `set type float` (an author''s own environment, outside the harness), every `gen`/`egen` result is float, even from a double source; `collapse` has its own rule.','- Rule: `egen m = mean(x)` with x double is float unless the do-file writes `gen double`/`egen double`. `collapse` does not follow c(type) alone: (mean)/(sd)/(median)/(p#) take the wider of c(type) and the source''s type (float source → float; double source → double; under `set type double` → double); (first)/(last)/(min)/(max) keep the source''s type (a byte stays byte); (sum) is always double; (count) is long.
- Round with `to_float32()` accordingly when matching an author''s log or any run without `set type double` (an `egen std()` gave a 3e-8 gap until float rounding was applied). Gate references run with `set type double` (D1), so no gate tests this.
- R: `to_float32()` in the library (Python twin `to_float32`).
- Evidence: verified with `describe` after each step; an independent audit of a pilot package (Huning and Wolf 2026). CONFIRMED.','CONFIRMED','convention',29);
INSERT INTO "conventions" VALUES('D3','D. Storage type, floats, and display rounding','Accumulating `replace s = s + L`i''.x` in a loop stores to float on every iteration. Round after each step, not once at the end.','- Applies to: loops over `replace`.
- R: call `to_float32()` in the library after each `replace` step inside the loop.
- Evidence: Koudijs and Voth 2016 (green with 3 unrelated waivers). CONFIRMED.','CONFIRMED','convention',30);
INSERT INTO "conventions" VALUES('D4','D. Storage type, floats, and display rounding','A `forvalues i = a(step)b` loop with a non-integer step accumulates in floating point, so the endpoint can be skipped.','Example: `.05(.02).97` runs 46 iterations, not 47.
- Rule: generate the sequence the way Stata does and count the records.
- Applies to: `forvalues`.
- R: `stata_rangen()` in the library, or `i <- a; while (i <= b + 1e-15) { ...; i <- i + step }` matching IEEE double addition.
- Evidence: Banerjee et al. 2015 (479/480; the waived record is unrelated). CONFIRMED.','CONFIRMED','convention',31);
INSERT INTO "conventions" VALUES('D5','D. Storage type, floats, and display rounding','Values that pass through a macro are rounded to text before reuse: `display %fmt` (e.g. `local x : di %5.3f …`) to that format, and an unformatted `local m = exp` / `global m = exp` to `%18.0g`.','- Applies to: `display`, extended macro functions, `local`/`global m = exp`.
- `%18.0g` as Stata renders it (what `local m = exp` stores, identical to `string(exp, "%18.0g")`): fixed notation for 1e-4 ≤ |v| < 1e16, with 16 significant digits from 0.1 up and one fewer for each zero after the decimal point below 0.1 (13 at 1e-4); e-notation with 12 significant digits outside that range.
- Stata forms the digits by writing the number to 20 significant digits and rounding that decimal half away from zero, not by C''s round-half-even on the binary value, so `sprintf("%.16g")` misses some values: `1859285716852862.5` → `1859285716852863`, `-0.45127269806463155` → `-.4512726980646316`.
- The re-parsed value can differ from the original by an ulp (about 0.3% of values). A written constant is re-rendered too: `global beta = .9303303` stores the text `.9303303000000001` (which here parses back to the same double).
- It matters where a do-file compares data against a macro, or passes values into an `nl`/`ml` evaluator through macros (H18).
- R: `as.numeric(sprintf("%5.3f", x))` for a display format; `.stata_macro_num()` in `common.R` (Python `_stata_macro_num()` in `common.py`) for an unformatted `local`/`global m = exp`. It implements the 20-digit rule: 0 mismatches over 4,511 probed values from 1e-28 to 1e24, where the earlier sprintf version missed 15.
- Evidence: Alesina, Miano, and Stantcheva 2023 (89/89); verified across 4,511 values; case adv-nl-g (10/10 R and Python). CONFIRMED.','CONFIRMED','convention',32);
INSERT INTO "conventions" VALUES('D6','D. Storage type, floats, and display rounding','Stata dates count days from 1960-01-01; haven returns R Dates counting from 1970.','- Rule: add 3653 when a date enters arithmetic or a regression. `tm()`/`ym()` = (y − 1960)·12 + m − 1.
- Applies to: date variables, `mdy()`, `td()`.
- R: `st_mdy(m, d, y)` and `st_td(txt)` in the library (Python twins `st_mdy`, `st_td`).
- Evidence: Banerjee et al. 2015; Koudijs and Voth 2016; Lennard and Paker 2026. CONFIRMED.','CONFIRMED','convention',33);
INSERT INTO "conventions" VALUES('E1','E. Sorting, ties, strings, merge, encode, collapse/egen','Stata''s `sort`/`bysort` randomises the order of tied keys.','Anything positional after it (`_n==1` dedup, `_n-k` backfills, `by g: gen _n`) can differ between Stata runs.
- Rule: translate deterministically and WAIVE the affected records with evidence. Do not tune a stand-in to the reference (see the policy above).
- Applies to: `sort`, `by … sort`, `bysort`.
- R: `EXPECTED` waivers.
- Evidence (CONFIRMED via waiver): `EXPECTED` of Pascali 2017 (dedup `by vojage year, sort: keep if _n==1`, "two identical Stata runs keep different rows"); `EXPECTED` of Hassell and Holbein 2025 (A) (`bysort anyshooting: sum` scrambles the panel before `_n-k` backfills).','CONFIRMED','convention',38);
INSERT INTO "conventions" VALUES('E2','E. Sorting, ties, strings, merge, encode, collapse/egen','When the data are already sorted on the by-key, `bysort` does not reorder them, so a prior within-key order survives into `_n`.','- Applies to: `bysort`.
- R: preserve current row order within keys (`ave(..., FUN = seq_along)` without re-sorting when already sorted on the key).
- Evidence: Paker, Stephenson, and Wallis 2023 data prep (the gate is green, but this specific mechanism is not isolated). TENTATIVE.','TENTATIVE','convention',39);
INSERT INTO "conventions" VALUES('E3','E. Sorting, ties, strings, merge, encode, collapse/egen','`encode`, `xi`''s string ranks, and `reshape i()` order strings by BYTE value (C/ASCII collation), not by locale.','- Applies to: `encode`, `xi`, `reshape`, `sort` on strings.
- R: `st_encode()`, `stata_xi()`, `stata_sort()` and `stata_reshape_long()`/`stata_reshape_wide()` in the library (Python twins in `common.py`).
- Evidence: Koudijs and Voth 2016; Lennard and Paker 2026 (87/87). CONFIRMED.','CONFIRMED','convention',40);
INSERT INTO "conventions" VALUES('E4','E. Sorting, ties, strings, merge, encode, collapse/egen','Stata compares strings byte-for-byte.','A `.dta` with UTF-8 bytes under a legacy encoding declaration is surfaced by haven as latin-1 mojibake.
- Rule: group, compare and `regexm` on the raw bytes, or re-decode, so that `egen group()`, `==` and `inlist` agree with Stata.
- Applies to: string operations.
- R: `egen_key()` and `stata_sort()` in the library compare raw UTF-8 bytes (`enc2utf8` + `method = "radix"`); when `haven::read_dta()` mis-decodes a legacy `.dta` string column, re-encode with `iconv(x, from = "latin1", to = "UTF-8")` or read the variable''s raw bytes from the `<data>` block of the v118 `.dta` file.
- Evidence: Pascali 2017 (86/95 + 9 waived); Cantoni, Dittmar, and Yuchtman 2018; Andersen et al. 2017. CONFIRMED.','CONFIRMED','convention',41);
INSERT INTO "conventions" VALUES('E5','E. Sorting, ties, strings, merge, encode, collapse/egen','Raw `.dta` strings can carry trailing spaces that Stata keeps.','Check whether the do-file''s literals match before relying on `trimws`.
- Applies to: string merge keys and comparisons.
- R: `st_trim()` in the library only when the do-file calls `trim()`/`strtrim()`; otherwise keep raw strings untouched.
- Evidence: Koudijs and Voth 2016. CONFIRMED.','CONFIRMED','convention',42);
INSERT INTO "conventions" VALUES('E6','E. Sorting, ties, strings, merge, encode, collapse/egen','An empty string `""` is a missing value for `absorb()` and `xi`; `areg` drops those rows. fixest keeps `""` as a level, so set it to NA first.','- Applies to: `areg absorb()`, `xi`.
- R: `stata_areg()`, `stata_reg()`, `xtreg_fe_stata()` and `stata_xi()` in the library treat `""` as missing automatically.
- Evidence: Cantoni, Dittmar, and Yuchtman 2018; Andersen et al. 2017. CONFIRMED.','CONFIRMED','convention',43);
INSERT INTO "conventions" VALUES('E7','E. Sorting, ties, strings, merge, encode, collapse/egen','`merge` semantics.','- Rules:
 - non-key variables from the using file never overwrite the master''s;
 - `keep(3)` is an inner join, `keep(1 3)` a left join;
 - `assert(2 3)` keeps unmatched using rows (`_merge==2`);
 - old-style `merge <keys> using` is a sorted match-merge producing `_merge` 1/2/3.
- Applies to: `merge`.
- R: `stata_merge()` and `merge_capture()` in the library (Python twins in `common.py`).
- Evidence: Banerjee and Iyer 2005; Acemoglu and Restrepo 2019; Nakamura and Steinsson 2014; Koudijs and Voth 2016. CONFIRMED.','CONFIRMED','convention',44);
INSERT INTO "conventions" VALUES('E8','E. Sorting, ties, strings, merge, encode, collapse/egen','`collapse [aw=w]` and weighted estimation exclude rows where w == 0. Weighted regressions also drop w ≤ 0.','- Applies to: `collapse`, `regress`/`cgmreg` with `[aw=]`.
- `gmm` aweights/pweights too: a zero weight takes the observation out of e(N), and the weights are normalised over w > 0 only (`gmm_stata(wvar =, wtype =)`; case adv-gmm-a).
- R: `stata_collapse()`, `stata_reg()`, `stata_areg()`, `xtreg_fe_stata()` and `cgmreg_stata()` in the library drop rows with `w <= 0` or missing `w` automatically.
- Evidence: Acemoglu and Autor 2011; Bernini et al. 2025; Squicciarini and Voigtländer 2015; Spolaore and Wacziarg 2009, 2018. CONFIRMED.','CONFIRMED','convention',45);
INSERT INTO "conventions" VALUES('E9','E. Sorting, ties, strings, merge, encode, collapse/egen','`collapse (sum)` and `egen sum()`/`total()` treat missing as 0, so an all-missing group gives 0.','`collapse (mean|max|min|first)` and `egen mean/max/min` give missing for an all-missing group.
- Rule: R''s `mean`/`max` return NaN or -Inf there, so map them to NA.
- Applies to: `collapse`, `egen`.
- R: `egen_total()`, `egen_mean()`, `egen_max()`, `egen_min()`, `egen_count()` and `stata_collapse()` in the library (Python twins in `common.py`).
- Evidence: Paker, Stephenson, and Wallis 2023; Lennard and Paker 2026; Paker, Stephenson, and Wallis 2025; Squicciarini and Voigtländer 2015; Koudijs and Voth 2016. CONFIRMED.','CONFIRMED','convention',46);
INSERT INTO "conventions" VALUES('E10','E. Sorting, ties, strings, merge, encode, collapse/egen','`egen … , by(g)` and `egen … if cond, by(g)`: compute only on the `cond` rows and assign only there; a missing g forms its own group.','- Applies to: `egen`.
- R: `egen_if(x, egen_key(...), cond, fun)` and `egen_key()` in the library (Python twins `egen_if`, `egen_key`).
- Evidence: Nakamura and Steinsson 2014; Koudijs and Voth 2016; Squicciarini and Voigtländer 2015. CONFIRMED.','CONFIRMED','convention',47);
INSERT INTO "conventions" VALUES('E11','E. Sorting, ties, strings, merge, encode, collapse/egen','Percentiles: `_pctile`, `xtile`, `collapse (p#)` and `sum, d` use Hyndman–Fan type 2.','Official `xtile, nq(n)` returns 1 + #{type-2 cutpoints < x}. The egenmore `egen xtile(), n(100)` is a DIFFERENT rule: floor(100·#{obs strictly below x}/N) + 1.
- Applies to: `xtile`, `egen xtile`, `_pctile`.
- Weights and limits: `xtile`/`pctile` accept `[aw|fw|pw]`; zero and missing weights leave the sample, and cutpoint j follows the weighted rule in the next bullet. `xtile, cutpoints(v)` uses every non-missing value of v, duplicates included, not restricted by the if. `xtile` refuses nq() > N + 1 on the sample, `pctile` nq() > _N + 1 on the whole dataset (it writes rows 1..nq−1): r(198). `xtile_stata(x, nq, cond, w =, wtype =, cutpoints =)`, `pctile_stata(x, nq, cond, w =, wtype =)`. Probes verified against Stata p35.do, p43.do; case adv-xtile-a (integer fweights land on W·j/nq) 10/10 R and Python.
- Weighted (`[aw]`/`[fw]`) percentiles in `_pctile`, `pctile`, `xtile` and `collapse (p#)`/`(median)`: zero weights leave first; on the cumulative weights W(i) of the sorted values the two neighbours are averaged when W(i)/W is within 1e-7 of p (an ABSOLUTE tolerance on the proportion, the same for W = 6, 60 and 6000, for aweights of 0.1 and uneven weights), otherwise the value at the first W(i)/W > p. Unweighted percentiles use the exact type-2 rule, with no tolerance. So p = 1/3, 1/6, 1/7 tie exactly where the cumulative weight is W·j/nq. `stata_quantile()` implements this (and through it `summarize_stata()` and `stata_collapse()`; `summarize, detail` itself was not probed). `xtile_stata()`/`pctile_stata()` apply it too; case adv-xtile-b 10/10 R and Python). Probes verified against Stata; case adv-quantile-a (10/10 R and Python; the old rule gave 17 for Stata''s 16.5 at p = 6/7).
- R: `xtile_stata()`, `pctile_stata()`, `egen_pctile()` and `stata_quantile()` in the library (Python twins in `common.py`). For egenmore `egen xtile(), n(100)`: `floor(100 * (rank(x, ties.method = "min") - 1) / sum(!is.na(x))) + 1`.
- Evidence: Pascali 2017; Koudijs and Voth 2016; Paker, Stephenson, and Wallis 2023. CONFIRMED.','CONFIRMED','convention',48);
INSERT INTO "conventions" VALUES('E12','E. Sorting, ties, strings, merge, encode, collapse/egen','Standardising with `sum`/`egen std`/`center, standardize` uses N−1 sd computed on the stated subsample, e.g. `if e(sample)`. Values outside that subsample are missing.','- Applies to: `center`, `egen std`, `sum`-based z-scores.
- R: `center_stata(x, cond)` in the library (Python twin `center_stata`).
- Evidence: Juhász 2018 (745/745); Alesina, Miano, and Stantcheva 2023. CONFIRMED.','CONFIRMED','convention',49);
INSERT INTO "conventions" VALUES('E13','E. Sorting, ties, strings, merge, encode, collapse/egen','Lag and lead operators work on the `tsset` time VALUE within the panel; a gap gives missing.','- Rule: `tssmooth ma, window(l 0 0)` averages the non-missing lagged values (missing values get weight 0) and uses short windows at panel starts.
- Applies to: `L.`, `F.`, `tssmooth`.
- `tssmooth ma` windows are in TIME, not rows: with t = 1, 2, 4, `window(2 0 0)` at t = 4 is x(2) alone. `tssmooth_ma(x, id, t, l, current = 0, f = 0)` looks values up by (panel, time) and takes `window(l c f)` (`current = 1`, `f = #`); the earlier port averaged the previous ROWS.
- R: `lag_panel(x, id, t)`, `lag_panel_k(x, id, t, k)` (`k < 0` for leads) and `tssmooth_ma(x, id, t, l, current, f)` in the library (Python twins in `common.py`).
- Evidence: Nakamura and Steinsson 2014; Palma 2022; Michalopoulos and Papaioannou 2016. CONFIRMED.','CONFIRMED','convention',50);
INSERT INTO "conventions" VALUES('E14','E. Sorting, ties, strings, merge, encode, collapse/egen','A chained `replace x = x[_n-1] if x >= .` fills forward along the CURRENT row order and ignores groups unless the do-file uses `by`.','- Applies to: `replace` with `_n` subscripts.
- R: `st_locf(x)` in the library (Python twin `st_locf`).
- Evidence: Paker, Stephenson, and Wallis 2023. CONFIRMED.','CONFIRMED','convention',51);
INSERT INTO "conventions" VALUES('F1','F. OLS-family VCE, dof and scalars','`regress` small-sample factors.','- Rule: iid uses s² = RSS/(N−k); `robust` is HC1, i.e. N/(N−k); `cluster` uses (N−1)/(N−k)·G/(G−1).
- `rmse` and `r2_a` keep N−k even when clustered; `df_r` = G−1 under clustering; `noconstant` has df_r = N−k.
- Applies to: `regress`.
- R: `stata_reg()` in the library (Python twin `stata_reg`); `fixest::feols(vcov=~g)`.
- Evidence: synth cases ols-regress-core, cov-regress-1/2/3; Bernini et al. 2025; Spolaore and Wacziarg 2009, 2018; Matranga and Natkhov 2026; Chen, Kung, and Ma 2020. CONFIRMED.','CONFIRMED','convention',55);
INSERT INTO "conventions" VALUES('F2','F. OLS-family VCE, dof and scalars','`regress` scalars.','- Rule: ll = −N/2·(ln(2π·RSS/N) + 1); ll_0 uses TSS (and + ½·Σ ln w'' under `[aw]` only, L1).
- Under any non-iid VCE (`robust`, `cluster`, `hc2`, `hc3`), `e(rank)` = numerical rank of the posted V (counted with `stata_invsym()`, capped at G−1 when clustered), `df_m` = rank − 1 (`rank` under `noconstant`), and F is MISSING when rank < k. Otherwise F is the Wald b''V⁻¹b/df_m on the slopes.
- Not reproducible when the clustered V has a structural null space (more slopes than clusters with support: Alsan''s placebo regressions put the African rows in 5–9 of 35–36 language clusters, leaving 4–5 eigenvalues of the correlation-scaled V at 1e-11 to 1e-14 and the next at ≥ 1e-6). Stata''s invsym pivot count is then decided by rounding: its own records break `df_m = rank − 1` (`rank − df_m` is 0, 1 and 2 within one do-file), and the port''s count changes with the BLAS thread count. Match b, V and every other scalar, and waive `rank`/`df_m` with the eigen-spectrum as evidence (waiver class K7).
- Exact fit to rounding: when rss < 1e-14 of tss (centred; uncentred under `noconstant`) Stata REPORTS rss = 0. Then rmse = 0, `e(ll)` is not posted, F is missing, and the iid V (s² = 0) is 0, so `e(rank)` = 0 while `df_m` stays k − 1 under iid. Robust and clustered V still come from the actual residuals (a clustered fit posts rank G − 1 beside rss = 0). The cut lies between 9.5e-15 and 1.08e-14 of tss, is shift-invariant and the same at n = 200 and n = 2000. It catches outcomes the regressors explain to within rounding, not only constant outcomes.
- `e(sum_w)` is posted on EVERY `regress` fit: N when unweighted (also robust, cluster, noconstant, beta), Σw under weights.
- Applies to: `regress`; clustered or robust `areg` (F4).
- R: `stata_reg()` in the library (Python twin `stata_reg`).
- Evidence: synth cases ols-regress-core, post-test-regress; Alsan 2015 (101/105 fully; the other 4 differ only in `rank`/`df_m`, the structural-null-space case above); Jedwab, Johnson, and Koyama 2022 (6/6); Spolaore and Wacziarg 2009, 2018 (74/74). Exact-fit rule and e(sum_w): verified against Stata p13.do–p17.do; cases adv-ols-regress-d (10/10 R and Python; the old port posted rmse ~1e-7 and F ~6e20), adv-post-predict-a/-c (sum_w now extracted). CONFIRMED.','CONFIRMED','convention',56);
INSERT INTO "conventions" VALUES('F3','F. OLS-family VCE, dof and scalars','`[aw]` weights are normalised to sum to N.','- Rule: `[aw]` and `[pw]` weights are normalised to w'' = w·N/Σw; V and b are built on X''WX with w'', and `rmse` uses Σ w''·e². `[pw]` implies `vce(robust)`. `[fw]` weights are replication counts: N = Σw, w'' = w, and the `vce(robust)`/`hc2`/`hc3` meat uses w_i·e_i² (not (w_i·e_i)²).
- Applies to: `regress`, `areg`, `cgmreg`, `xtreg`.
- R: `stata_reg()` and `stata_areg()` in the library (R and Python).
- Evidence: synth cases ols-regress-core, fe-areg-core (10/10 R and Python); Bernini et al. 2025; Spolaore and Wacziarg 2009, 2018; Becker and Pascali 2019; Autor, Dorn, and Hanson 2013 (174/174). CONFIRMED.','CONFIRMED','convention',57);
INSERT INTO "conventions" VALUES('F4','F. OLS-family VCE, dof and scalars','`areg`: within-transform on the absorbed variable and drop collinear columns in the order `[_cons, absorb dummies, X]`.','- Rule: clustered V = (M/(M−1))·((N−1)/(N−Kx−G)), where G counts the absorbed levels; iid uses s² = RSS/(N−Kx−G).
- Collinear columns: in `[_cons, absorb dummies, X]` order from `version 11` on; order-independent under `version` 10.x or earlier (A1, A2).
- Clustered `areg`: `e(rank)` is the numerical rank of the posted V, `e(df_m)` the rank `test` keeps on the slopes, and F is missing when the slope V is rank-deficient (as F2 for `regress`). The rank counts a column unless its sweep pivot falls below 1e-9 × the LARGEST diagonal of V, not 1e-9 of its own diagonal. Many singleton clusters make V singular with smoothly decaying eigenvalues; then Stata''s counts depend on its tolerance and can disagree with each other (rank 44 with df_m 45). Match b, se and the fit; waive rank/df_m with that evidence (E1).
- iid and robust `areg`: `e(rank)` is the number of columns `invsym()` keeps in the posted V. A regressor with a huge mean and tiny within variation (1e4·g + 0.01·z) leaves V''s `_cons` block singular to that tolerance: rank 3 with 4 estimated columns. Under iid `df_m` stays p and F is posted; under robust `df_m` = rank − 1 and F is missing when that falls short of p.
- Exact fit to rounding, iid and robust: rss < 1e-14 of tss is reported as 0 (as F2). Then rmse = 0, there is no `e(ll)`, and F, F_absorb and p_absorb are missing. The iid V is 0, so rank 0. The robust V comes from the residuals: rank 0 and df_m 0 when its entries are below invsym''s 1e-19 floor, full rank with F posted otherwise. A clustered `areg` reports the actual rss and ll. Seen in Heblich, Trew, and Zylberberg 2021, GMM do-file l.108 (time-invariant pollution bins absorbed by LSOA effects). Case adv-areg-d.
- Waive `e(ll_0)` of an outcome the absorbed effects explain EXACTLY: it is the log of the within sum of squares of y, which is rounding noise (Stata 11083.05 against the port''s 10452.60 on one draw).
- `e(ll_0)` is the model with the absorbed effects only, from the within sum of squares of y, not an intercept-only refit. `F_absorb` tests the absorbed effects against pooled OLS on the kept regressors.
- Applies to: `areg`.
- R: `stata_areg()` in the library (Python twin `stata_areg`): within transform without a dummy block, `version` switch for the omission rule, aweights/pweights/fweights, `if`, iid/robust/cluster, and every scalar Stata posts. Pass `version` when the do-file sets one.
- Evidence: Nakamura and Steinsson 2014; Michalopoulos and Papaioannou 2016; Cantoni, Dittmar, and Yuchtman 2018; Squicciarini and Voigtländer 2015; Nunn and Qian 2011, Alsan 2015 (rank/df_m, ll_0, F_absorb); case fe-areg-core in fixture suite (13 calls, 10/10 R and Python); synth cases adv-areg-b, adv-areg-d and adv-fe-areg-d (rank and exact fit; 10/10 R and Python). CONFIRMED.','CONFIRMED','convention',58);
INSERT INTO "conventions" VALUES('F5','F. OLS-family VCE, dof and scalars','`xtreg, fe` VCE.','- Rule: clustered V = G_c/(G_c−1)·(N−1)/(N−K−1), where K counts kept slopes and the 1 is the reported `_cons`. This equals `fixest::ssc(adj=TRUE, fixef.K="nested", cluster.adj=TRUE)`. Default VCE: σ² = RSS/(N−K−G).
- `_cons` = ȳ − x̄''b (weighted). Its V row is `Cov(b, _cons) = −V_x x̄`, and `Var(_cons) = x̄''V_x x̄ + σ²/N` under the conventional VCE and `x̄''V_x x̄` under `robust`/`cluster` (even when `cluster ≠ panel`, because panels are nested in clusters and within residuals sum to zero in every panel; verified to 15 digits on `MSA_dataset.dta` (Tabellini 2020) and in `fe-xtreg-core`).
- Collinearity: under `version >= 11`, `xtreg, fe` sweeps `[_cons, panel indicators, rhs]` in sequential order (A1); under `version < 11`, it sweeps the demeaned cross-product by max-diagonal pivot (A2).
- Applies to: `xtreg, fe`.
- R: `xtreg_fe_stata()` in the library (Python twin `xtreg_fe_stata`).
- Evidence: synth cases fe-xtreg-core, cov-xtreg-1, post-nlcom-xtreg (10/10 R and Python); Juhász 2018 (745/745); Markevich and Zhuravskaya 2018; Becker and Pascali 2019; Paker, Stephenson, and Wallis 2023; Tabellini 2020. CONFIRMED.','CONFIRMED','convention',59);
INSERT INTO "conventions" VALUES('F6','F. OLS-family VCE, dof and scalars','`reghdfe` with plain `absorb(a b)` and one-way clustering matches `fixest::feols` exactly. Two other cases need ports.','- Multiway clustering needs the reghdfe5 VCE: CGM inclusion–exclusion meat built on [(x̃ + x̄)e, e] with a `_cons` score; a single dof factor (N−1)/(N−1{nested}−df_m−df_a)·G_min/(G_min−1); and the PSD eigen-clamp applied to V of the STANDARDISED regressors, then rescaled.
- `absorb(c.x#i.g)` (varying slopes) needs the reghdfe5 conjugate-gradient symmetric-Kaczmarz partial-out with tolerance 1e-8. Absvar ORDER matters; standardise the slope covariates inside their factor after dropping singletons; df_a = (levels of the non-nested FE − 1) + Σ slope-factor levels.
- FEs nested in a cluster variable are not counted in `df_a` (they move to `df_a_nested`).
- Singletons are dropped iteratively until none remain (`keepsingletons` skips this).
- Not reproduced: reghdfe''s multiway CGM fix is applied to the full V and, separately, to the slope block; Stata may then refuse the resulting full V at post time ("nonsymmetric or highly singular") and post zeros (open case adv-reghdfe-d).
- Applies to: `reghdfe`.
- R: `reghdfe_stata()` in the library (Python twin `reghdfe_stata`): `reghdfe_stata(df, "y", c("x1", "i.year"), c("id", "year", "id#c.trend"), cluster = c("id", "year"), weight = "w", wtype = "aweight")`.
- Evidence: synth cases cov-reghdfe-1/2/3, post-lincom-reghdfe, post-test-reghdfe, post-margins-reghdfe, post-predict-reghdfe (10/10 R and Python); Flandreau, Pietrosanti, and Schuster 2024 (135/135); Hassell and Holbein 2025. CONFIRMED.','CONFIRMED','convention',60);
INSERT INTO "conventions" VALUES('F7','F. OLS-family VCE, dof and scalars','`cgmreg` (Gelbach v3.0.0, the version vendored in ~25 corpus deposits).','- b: OLS after a syminv collinearity screen.
- V = Σ over cluster combinations of ±(G_s/(G_s−1))·((N−1)/(N−K))·bread·meat·bread, then the eigenvalue clamp. K is colsof(e(b)): every column `regress` posts, omitted (`o.`) and base (`1b.`) columns included, not the kept count (Dell, Jones, and Olken 2012: K = 499 with 421 kept, an se ratio of exactly sqrt(4503/4425)).
- Collinearity: `cgmreg` hands its varlist to `regress`, so with factor-variable terms the omission follows A1 (varlist order), not the A2 screen; plain varlists follow A2.
- The eigenvalue clamp acts on V in the variables'' own scale: rescaling columns before the call and unscaling after is not an exact reparametrisation, and SEs move by up to 50%.
- `r2_a` = 1 − (1 − r2)(N−1)/N, from `regress, mse1`. It exceeds r2, and the translation must reproduce it.
- `N_clus*` is counted on `marksample` touse: the `if` condition plus non-missing cluster variables, NOT y, x or weights.
- `[aw]` is normalised.
- Under `xi:`, dataset-level dummy levels that are empty in the sample still count in K.
- Applies to: `cgmreg`.
- R: `cgmreg_stata(df, y, xvars, clusters, weight = , subset = , k_extra = , keep = )` in the library (Python twin `cgmreg_stata`). It takes no factor-variable terms: expand them with `stata_rmcoll(df, terms)`, pass every expanded column (base and omitted ones included) as `xvars` and `keep = rc$keep`; K is then counted right. Without `keep` it applies the `syminv_keep()` screen (A2). It solves by QR (`.reg_qr_ls`), not by inverting X''X (cond(X''X) reached 3e13 with year × country trends). `k_extra` is only for `e(b)` columns not passed in `xvars` (empty `xi:` levels): do not also pass the omitted count.
- `cgmreg` posts each count twice, as `N_clus<i>` and `N_clus_<varname>`; `cgmreg_stata()` returns both.
- Evidence: Dell, Jones, and Olken 2012 (R and Python, 84/88 + 4 K8 waivers each; synth case ols-cgmreg-fv, `cgmreg y x1 x2 i.fe2 x3` with x3 collinear, 10/10 R and Python). Alsan 2015 re-run 2026-11-08: Alsan 2015 posts 44 clusters where `e(sample)` has 43/41 (outcomes with missing values); both cold translations found the library counting on the estimation sample, fixed the same day (synth case adv-ols-cgmreg-c, where 40 clusters are posted and 37 are in the sample, 10/10 R and Python). Spolaore and Wacziarg 2009, 2018 (r2_a 0.028290 > r2 0.028186 at bilateral_cluster.do:249, matched); Pascali 2017; Schulz et al. 2019 (1166/1166); Michalopoulos and Papaioannou 2016. CONFIRMED.','CONFIRMED','convention',61);
INSERT INTO "conventions" VALUES('F8','F. OLS-family VCE, dof and scalars','`regress, vce(hc2)` and `vce(hc3)`.','- Rule: V = (X''WX)⁻¹ [Σ m_i x_i x_i''] (X''WX)⁻¹ with m_i = (w''_i e_i)²/(1 − h_i)^p (p = 1 for HC2, 2 for HC3) and leverage h_i = w''_i x_i''(X''WX)⁻¹x_i for unweighted/`[aw]`/`[pw]` fits; under `[fw]`, m_i = w_i e_i²/(1 − h_i)^p with unweighted h_i = x_i''(X''WX)⁻¹x_i. `[pw]` with `vce(hc3)` is refused with r(198).
- Applies to: `regress`.
- R: `stata_reg(..., vce = "hc2" | "hc3")` in the library (Python twin `stata_reg`).
- Evidence: synth case ols-regress-core (10/10 R and Python); Hanlon 2015 (17/17). CONFIRMED.','CONFIRMED','convention',62);
INSERT INTO "conventions" VALUES('F9','F. OLS-family VCE, dof and scalars','On huge-scale or near-collinear designs, fixest''s VCE path loses digits.','- Rule: compute b by QR and V from `lm` + `sandwich`, or rescale columns by their norms before inverting. Example: Ashraf and Galor 2013 "b via QR (matches Stata to ~1e-10 where solve(X''X) drifts at 1e-6)".
- Applies to: `regress`, `newey`, `xtreg`.
- R: `stata_reg()`, `stata_areg()`, `xtreg_fe_stata()` and `newey_stata(..., scaled = TRUE)` in the library solve by pivoted QR / column-scaled QR rather than unscaled normal equations.
- Evidence: Andersen et al. 2017; Palma 2022; Ashraf and Galor 2013. CONFIRMED.','CONFIRMED','convention',63);
INSERT INTO "conventions" VALUES('G1','G. IV family','`ivregress 2sls` without `small` is asymptotic.','- Rule: iid uses σ² = RSS/N; `vce(cluster)` is the UNADJUSTED sandwich (no G/(G−1), no (N−1)/(N−K)); robust has no N/(N−K).
- With `small` (e.g. `vce(hac nw L) small` or `, small`) the factor is N/(N−K) for robust and (G/(G−1))·(N−1)/(N−K) for cluster.
- R: `ivregress_2sls_stata()` in the library (Python twin `ivregress_2sls_stata`, with `small = FALSE` default and `small = TRUE` option), or `ivreg2_stata()`. Never use `AER::ivreg` + `sandwich::vcovCL` defaults, which add the CR1 factors.
- Applies to: `ivregress 2sls`.
- Evidence: synth cases cov-ivregress-1, cov-ivregress-2 (10/10 R and Python); Markevich and Zhuravskaya 2018; Nakamura and Steinsson 2014; Autor, Dorn, and Hanson 2013 (174/174); Palma 2022. CONFIRMED.','CONFIRMED','convention',64);
INSERT INTO "conventions" VALUES('G2','G. IV family','The `ivregress liml` VCE bread is (X''K_mX)⁻¹, with K_m built from the LIML κ (the smallest generalised eigenvalue), and the scores are the same Pz X-based scores as 2SLS.','- Applies to: `ivregress liml`.
- R: `ivregress_liml_stata()` in the library (Python twin `ivregress_liml_stata`).
- Evidence: Nakamura and Steinsson 2014 (100/100). CONFIRMED.','CONFIRMED','convention',65);
INSERT INTO "conventions" VALUES('G3','G. IV family','Old `ivreg` (pre-ivregress) is small-sample.','- Rule: iid uses s² = RSS/(N−K) with V = s²(X''PzX)⁻¹; `robust` is the sandwich × N/(N−K); `cluster` is the sandwich × (G/(G−1))·(N−1)/(N−K).
- Residuals use the raw endogenous regressors.
- Applies to: `ivreg`.
- R: `ivregress_2sls_stata(..., small = TRUE)` in the library (Python twin `ivregress_2sls_stata(..., small=True)`).
- Evidence: Spolaore and Wacziarg 2009, 2018; Banerjee and Iyer 2005 ("verified bit-exact"); Angrist and Lavy 1999. CONFIRMED.','CONFIRMED','convention',66);
INSERT INTO "conventions" VALUES('G4','G. IV family','`ivreg2` without `small` is large-sample: use `ivreg2r::ivreg2(small=FALSE)`. Only `, small` means `small=TRUE`.','- `ivreg2` with no `(endog=iv)` block is OLS under ivreg2''s VCE conventions.
- `ivreg2r` reproduces two-way `cluster(a b)` with `[aw]`, and `bw()`/`kernel()` HAC.
- Applies to: `ivreg2`.
- R: `ivreg2_stata()` in the library (Python twin `ivreg2_stata`), or `ivreg2r::ivreg2(..., small = FALSE)`. Do not use `small = TRUE` unless the do-file says `, small`.
- Evidence: synth cases cov-ivreg2-1, cov-ivreg2-2, post-predict-ivreg2 (10/10 R and Python); Autor et al. 2020 (458/458); Chaney 2013 (139/139); Chen, Kung, and Ma 2020; Ashraf and Galor 2013; Mokyr, Sarid, and van der Beek 2022. CONFIRMED.','CONFIRMED','convention',67);
INSERT INTO "conventions" VALUES('G5','G. IV family','`ivreg2` decides collinearity by its own sweep, not by a QR rank test: the weighted, demeaned cross-product of [inexog, exexog, endog] swept by invsym in varlist order. `partial(vars)` gives the same coefficients as including the variables, but they disappear from `e(b)`.','- Passes: with endogenous regressors, the endogenous alone first, then all together. An endogenous regressor dropped against the instruments is reclassified as exogenous and posted first among the exogenous, and the sweep is rerun; `inexog_ct`/`endog_ct` count after the reclassification.
- Posting: under `partial()` a collinear regressor is not posted at all; without it, it is `o.<name>` in its varlist place (an intra-endogenous duplicate too). Collinear instruments are never posted.
- Float shares that sum to one up to float noise are collinear by this rule; a QR test at 1e-7 keeps them and gives share coefficients of order 1e5.
- The weights are ivreg2''s normalised ones (aw/pw rescaled to sum to N); the sweep''s tolerance is relative to the centred diagonal (the cross-product is demeaned unless `nocon`; compare A3''s table).
- Applies to: `ivreg2`.
- R: `ivreg2_stata(..., partial = vars)` applies the rule itself through `ivreg2_collin()` (Python twins `ivreg2_stata`, `ivreg2_collin`). Do not pre-screen by hand, and do not use `rmcoll_keep()` for ivreg2.
- Evidence: Chaney 2013; Dippel 2014; synth case adv-ivreg2-g (float shares as controls with `partial(i.city)`, partialled under aweights, as instruments, with `small`; 10/10 R and Python); Heblich, Trew, and Zylberberg 2021, reduced.do (share_manager_1817). CONFIRMED.','CONFIRMED','convention',68);
INSERT INTO "conventions" VALUES('G6','G. IV family','`ivreg28` (2.1.22) `e(idstat)` is the Anderson canonical-correlation LR statistic, −(N−dofminus)·ln(1−cc_min), NOT the LM statistic N·cc. `ivreg28` posts `e(cd)`/`e(cdf)` but NO `e(widstat)`.','- `ivreg2` 4.1.12 posts the LM form (`r(chi2)/r(N)*(N-dofminus)`) and `e(widstat)`.
- Applies to: `ivreg28` (likely also `ivreg29`/`ivreg210`; I did not check those).
- R: `iv28_stata()` in the library (Python twin `iv28_stata`).
- Evidence: `ivreg28.ado` lines 1736, 2110-2114, 2383 ("Anderson canon. corr. LR statistic"); `ivreg2.ado` lines 1671, 2053-2057. An audit re-run of a pilot package matched 130/130 after converting LM to LR. CONFIRMED (ado source plus audit re-run).','CONFIRMED','convention',69);
INSERT INTO "conventions" VALUES('G7','G. IV family','Official `xtivreg, fe vce(cluster)` uses the factor G/(G−1)·(N−1)/(N−K−1). `_cons` = ȳ − x̄''b, and its SE comes from the augmented meat.','- Applies to: `xtivreg, fe`.
- R: `xtivreg_fe_stata()` in the library (Python twin `xtivreg_fe_stata`).
- Evidence: Palma 2022 (338/350; the waivers concern xtreg). CONFIRMED.','CONFIRMED','convention',70);
INSERT INTO "conventions" VALUES('G8','G. IV family','`xtivreg2, fe`.','- Rule: drop singleton panels (one observation in the estimation sample) first; the cluster sandwich gets NO dof factor without `small`.
- Collinearity (`rmcollright2`) is checked in the order inexog (variables, then dummies), exexog, endo.
- Applies to: `xtivreg2`.
- R: `xtivreg2_fe()`, `xtivreg2_fe_ls()` and `xtivreg2_fe_stata()` in the library (Python twins in `common.py`).
- Evidence: Becker and Pascali 2019; Tabellini 2020 (green via waivers that concern other records). CONFIRMED.','CONFIRMED','convention',71);
INSERT INTO "conventions" VALUES('G9','G. IV family','`mmoulton` 2SLS path.','- V = s²(X''PzX)⁻¹ with s² = RSS/(N−kr), residuals from the raw endogenous variables.
- The intraclass-correlation tokens are depvar, then the fitted endogenous variables, then `e(insts)` (included exogenous, then excluded); the excluded instruments fall off the tail.
- `_cons` gets the factor 1 + K·ρ_e.
- Applies to: `mmoulton`.
- R: `mmoulton_stata()` in the library (Python twin `mmoulton_stata`; `endog =` and `inst =` select the 2SLS branch).
- Evidence: Angrist and Lavy 1999 (62/62). CONFIRMED.','CONFIRMED','convention',72);
INSERT INTO "conventions" VALUES('H1','H. Maximum-likelihood and nonlinear','For logit/probit/poisson cluster VCE: V = G/(G−1)·H⁻¹(ΣS_gS_g'')H⁻¹ with no (N−1)/(N−k).','probit uses the OBSERVED Hessian. For logit and poisson the canonical link makes the observed Hessian equal the expected one.
- Rank-deficient cluster V: e(rank) is the rank of e(V) (at most G−1). When that is short of the parameter count, Stata posts df_m = rank − (number of constants/cut points) and chi2 = "." for `logit`, `probit`, `ologit`, `oprobit` and `poisson` (cases adv-probit-e, adv-logit-e: 4 clusters, rank 3, df_m 2, chi2 .; one exception waived under K7).
- A missing cluster id drops the row from e(sample), but under `vce(cluster)` the constant-only fit behind e(ll_0) uses the rows WITH a missing id for `poisson` and `tobit`.
- Applies to: `logit`, `probit`, `poisson`.
- R: `logit_stata()`, `probit_stata()`, `vcov_probit_stata()` and `poisson_stata()` in the library (Python twins in `common.py`).
- Evidence: synth cases cov-logit-1, post-predict-logit, cov-probit-1, post-nlcom-probit, post-predict-probit, cov-poisson-1 (10/10 R and Python); Chaney 2013; Banerjee et al. 2019; Dippel 2014; Paker, Stephenson, and Wallis 2023; Banerjee et al. 2015; Matranga 2024. CONFIRMED.','CONFIRMED','convention',75);
INSERT INTO "conventions" VALUES('H2','H. Maximum-likelihood and nonlinear','Perfect prediction (`_binperfect`): compare each column''s range over failures with its range over successes, drop the rows the rule names, omit the column, and repeat until stable.','- Rule, with m0/M0 the min/max of x over failures and m1/M1 over successes (restarting from the first column after every drop):
 1. Failures constant at m0, and m0 equal to m1 or M1: "x != m0 predicts success perfectly". Drop the rows with x ≠ m0 and omit x. Symmetrically, successes constant at m1 and m1 equal to m0 or M0: "x != m1 predicts failure perfectly".
 2. Otherwise, if M0 == m1 (or M1 == m0), keep only the rows with x == M0 (resp. M1) and omit x.
 3. Otherwise, if the ranges are disjoint (M0 < m1 or M1 < m0): "predicts data perfectly", no row survives, r(2000).
- For a 0/1 indicator (a factor level or dummy), rule 1 is the familiar case: when every observation with x ≠ 0 has the same outcome, omit x and drop those observations. A continuous x is covered too: `c` equal to 2.5 for every failure, with successes ≥ 2.5, gives "c != 2.5 predicts success perfectly; c omitted and 51 obs not used".
- A constant outcome is "outcome does not vary", r(2000).
- `e(N)` and `e(sample)` shrink accordingly.
- Factor levels that predict perfectly are dropped observation-wise first; the collinearity drop (A1) follows.
- Interaction varlists: the rule walks every column of the expanded varlist in order: plain variables, the levels of `i.` factors, and every interaction cell (`c.x1#c.x1`, `2.f#c.x`, `2.f#1.d`). Base cells are zero columns and never fire. A separating cell is r(2000) ("outcome = f#x1 > .29 predicts data perfectly"); a cell constant on one outcome drops its rows and is posted omitted (`2o.f#co.x`, `2o.f#1o.d`, `co.x3#co.x3`). The varlist is expanded on the sample BEFORE the rule (levels, base levels, order) and collinearity runs on the sample AFTER it: with `i.f i.f#c.x` (or `c.x##i.f`) and 2.f separated, the rule drops 2.f''s rows and the all-zero `2.f#c.x` is then omitted for collinearity, posted `2o.f#co.x`. Not established: whether Stata tests a base-marked cell that is not a zero column (none arises from the expansion). R: `stata_perfect_pred()` takes `c.v`, `c.a#c.b` and `c.a##c.b` terms; `stata_perfect_pred_fv()` passes every cell to the scan, and `logit_stata()`/`probit_stata()` use it automatically for `#`/`##`/`c.` varlists (`pp = FALSE` skips the rule). Before 2026-11-09 the port tested degree-one terms only. Verified on cases adv-logit-d, adv-probit-d, adv-logit-fvrule-a..d, adv-margins-inter-a (10/10 R and Python).
- Completely determined outcomes (e(N_cds), e(N_cdf)): a success counts when its fitted index exceeds 18 (logit) or 6 (probit), strictly, and a failure when it is below −18/−6; observations on the wrong side are not counted; under fweights the count is the weight sum. Verified across threshold boundary checks (index at 17.99/17.9999/18/18.0001/18.01: only the last two count); cases adv-logit-f, adv-probit-f.
- Applies to: `logit`, `probit`.
- R: `stata_perfect_pred()` in the library (called automatically by `logit_stata()` and `probit_stata()`; Python twin `stata_perfect_pred`).
- Evidence: synth cases bin-perfect-pred, post-predict-logit, post-predict-probit, post-nlcom-probit (10/10 R and Python); Paker, Stephenson, and Wallis 2025 (14/14); Matranga 2024 (23/23). CONFIRMED.','CONFIRMED','convention',76);
INSERT INTO "conventions" VALUES('H3','H. Maximum-likelihood and nonlinear','Converge harder than glm''s default, then polish with Newton steps.','- Rule: use `glm.control(epsilon=1e-12..1e-15)`. Stata''s `ml` stops at nrtol g''H⁻¹g < 1e-5 together with ptol/vtol.
- To hit Stata''s stopping point (needed only on flat directions), replicate moptimize''s d2 stepper: a full NR step, then forward extensions of size step/8 that double while they improve, halving on failure; initial values from Stata''s Poisson starting-value search or a constant-only model.
- Applies to: `poisson`, `probit`, `logit`, `xtpoisson`.
- R: `stata_ml_nr()`, `poisson_stata()`, `logit_stata()`, `probit_stata()` and `xtpoisson_fe_stata()` in the library (Python twins in `common.py`).
- Evidence: Dippel 2014 (91/92); Banerjee et al. 2015 (479/480). CONFIRMED.','CONFIRMED','convention',77);
INSERT INTO "conventions" VALUES('H4','H. Maximum-likelihood and nonlinear','Use the Hessian inverse from Stata''s symmetric sweep on the FULL Hessian, with the collinear columns left unswept. This reproduces SEs along near-separated directions.','- Applies to: `probit`/`logit` with omitted columns.
- R: `moptimize_invsym()` and `stata_invsym()` in the library (used by `stata_ml_nr()`, `logit_stata()` and `probit_stata()`).
- Limits: on an ordered probit with clustered VCE and near-separated categories (van Dolder et al. 2015, Analyses.do lines 60/62) the sweep inverse is still 4.9e-3 from Stata, and other exact inverses land 2.5e-3 to 5.3e-3 away: the sandwich amplifies rounding along the weak direction. Waive those SEs as K9.
- Evidence: Banerjee et al. 2015 (one remaining waiver, condition number 6e16). CONFIRMED.','CONFIRMED','convention',78);
INSERT INTO "conventions" VALUES('H5','H. Maximum-likelihood and nonlinear','`xtpoisson, fe`: the default VCE is OIM; `vce(robust)` clusters on the panel variable with NO dof adjustment.','- Stata''s DEFAULT (no vce option) is OIM: V = the inverse conditional information, and the model chi2 is the Wald statistic (an LR test against b = 0 gives a different number: adv-xtpoisson-a, Wald 34.61, LR 36.99). The port''s default is `vce = ''robust''` (the corpus''s usual spelling): pass `xtpoisson_fe_stata(..., vce = ''oim'')` for a bare `xtpoisson, fe`.
- Singleton and all-zero panels are dropped, and collinear or within-panel-constant regressors are left out of e(b) altogether; base columns stay, including the base cell of `i.f#c.x2` beside `x2` (`1b.f#co.x2`). Probe verified against Stata; cases adv-xtpoisson-a/b/c.
- Applies to: `xtpoisson, fe`.
- R: `xtpoisson_fe_stata()` in the library (Python twin `xtpoisson_fe_stata`).
- Evidence: Juhász 2018 (745/745); Becker and Pascali 2019. CONFIRMED.','CONFIRMED','convention',79);
INSERT INTO "conventions" VALUES('H6','H. Maximum-likelihood and nonlinear','`clogit` maximises the EXACT conditional likelihood.','- Likelihood: ll_g = Σ_cases η − ln E_k(e^η), using elementary symmetric polynomials. This equals `survival::clogit(method="exact")` or `coxph(ties="exact")`; it is NOT McFadden''s likelihood.
- Groups with k = 0 or k = n are dropped. ll_0 = −Σ ln C(n_g, k_g).
- Robust/cluster V = (G/(G−1))·D·ΣS_gS_g''·D, with group or cluster scores from a dynamic-programming recursion.
- With `iterate(n)`, start from the ado''s initial `logit y x` and replay n Newton steps with step-halving.
- Order of the passes: collinearity on the full sample (`o.x3`), then the groups without outcome variation are dropped (e(N_drop), e(N_group_drop)), then columns with no within-group variance are omitted (`o.z`, "omitted because of no within-group variance"). `vce(robust)` clusters on the group and leaves e(N_clust) missing. `xtlogit, fe` is the same; factor variables are allowed. R: `clogit_stata(..., vce = ''robust'')`. Probe verified against Stata; cases adv-clogit-a/b/c, adv-xtlogit-fe-a.
- Applies to: `clogit`.
- R: `clogit_stata()` and `xtlogit_fe_stata()` in the library (Python twins `clogit_stata`, `xtlogit_fe_stata`).
- Evidence: Paker, Stephenson, and Wallis 2023 (19/24 + 5 waived); Banerjee et al. 2019 (112/112). CONFIRMED.','CONFIRMED','convention',80);
INSERT INTO "conventions" VALUES('I1','I. Time series, spatial, quantile and other community commands','`newey` with `force` on a `tsset` PANEL sums the autocovariances WITHIN each panel. V carries the factor N/(N−k).','- Applies to: `newey`.
- R: `newey_stata(df, y, xvars, timevar, lag, panelvar = )` in the library (Python twin `newey_stata`).
- Evidence: Hanlon 2015 (17/17). CONFIRMED.','CONFIRMED','convention',93);
INSERT INTO "conventions" VALUES('I2','I. Time series, spatial, quantile and other community commands','For numerical parity on near-collinear lag designs, invert `newey`''s bread through a column-scaled QR.','- Applies to: `newey`.
- R: `newey_stata(..., scaled = TRUE)` in the library (Python twin `newey_stata`).
- Evidence: Palma 2022. CONFIRMED.','CONFIRMED','convention',94);
INSERT INTO "conventions" VALUES('I3','I. Time series, spatial, quantile and other community commands','`acreg` defaults.','- Kernel: UNIFORM, w = 1(d ≤ dist); Bartlett only with the `bartlett` option. Without `spatial`, V is HC0.
- `widstat` must reproduce acreg''s own formula: the KP rk F × (N_clust−1)/N_clust with N_clust = 100 (`nbclust` default), and the dof term N − iv_ct − sdofminus, which double-counts the included exogenous variables and the constant.
- With an empty instrument set, the port''s KP block is singular; use the OLS path.
- `pfe1(g)`: y and every regressor are demeaned within g on the estimation sample; the constant stays (≈ 0) and no degrees of freedom are charged for g (`Fdf2 = N − k`). `acreg_stata(..., pfe1 = ''g'')`. IV mode with `pfe1` is untested; `pfe2` is not ported.
- Applies to: `acreg`.
- R: `acreg_stata()` in the library (Python twin `acreg_stata`; `bartlett = FALSE` is the default, and `x_end = character(0)` / `None` runs the OLS spatial path).
- Evidence: Drelichman, Vidal-Robert, and Voth 2021 (16/16 `pfe1` records, R and Python; synth case sp-acreg-pfe1 10/10). Matranga and Natkhov 2026 (86/86; 19 reference acreg records carry widstat and match). CONFIRMED.','CONFIRMED','convention',95);
INSERT INTO "conventions" VALUES('I4','I. Time series, spatial, quantile and other community commands','A harvested `x_ols` record holds either the ado''s internal regression or the Conley V: read its coefficient names.','- Tempvar names (`__000005…`): the harvest hooked `x_ols` generically and recorded the ado''s internal `reg Y X1-Xk, noconstant`, with conventional SEs. Reproduce that regression.
- The regressors'' own names: the harvest re-posted the spatially corrected covariance `x_ols` leaves in `cov_dep`, so the SEs are the Conley SEs, equal to the "s.e. corrected for spatial dependence" column of `x_ols`''s printed table. The estimator is not positive semi-definite: a negative variance (seen on a near-zero `constant`) is recorded as a missing se.
- `x_ols` copies only the FIRST `xreg()` regressors, so it truncates an `xi`-expanded varlist.
- Old `x_ols_JP` variants reject `if`.
- Applies to: `x_ols`.
- R: `x_ols_stata()` in `common.R` gives the Conley V (Python twin in `common.py`). Above 3,000 observations it sums the kernel in row blocks over distinct locations (rows sharing coordinates and cutoffs are added first: Nunn and Qian’s (2011) 13,646 people in 1,480 towns take seconds, not minutes). A negative variance is returned as is in V; Stata posts no se for it, and the gate skips an se the reference lacks.
- Evidence: Chen, Kung, and Ma 2020 (70/70, internal-regression records); Markevich and Zhuravskaya 2018 (the reference died at the old variant); Nunn and Qian 2011, Alsan 2015: `x_ols_stata()` matched 7/7 (Alsan 2015) and 6/6 (Nunn and Qian 2011) Conley records. CONFIRMED.','CONFIRMED','convention',96);
INSERT INTO "conventions" VALUES('I5','I. Time series, spatial, quantile and other community commands','`reg2hdfespatial`.','- Rule: demean y and X on the (panel, time) FEs; drop collinear demeaned X with `syminv_keep`; then take the Hsiang `ols_spatial_HAC` VCE (Bartlett spatial kernel within each period plus Bartlett serial kernel within each panel).
- Applies to: `reg2hdfespatial`.
- R: `reg2hdfespatial_stata()` and `iteralg_stata()` in the library (Python twins in `common.py`).
- Evidence: Becker and Pascali 2019 (2 waived at the 1e-5 SE level). CONFIRMED.','CONFIRMED','convention',97);
INSERT INTO "conventions" VALUES('I6','I. Time series, spatial, quantile and other community commands','`felsdvreg` (AKM two-way FE residuals) can be ported by alternating projections. The `_cons` of a fully demeaned outcome is floating-point dust; waive it.','- Applies to: `felsdvreg`.
- R: `felsdvreg_stata()` in the library (Python twin `felsdvreg_stata`).
- Evidence: Pascali 2017. CONFIRMED.','CONFIRMED','convention',98);
INSERT INTO "conventions" VALUES('I7','I. Time series, spatial, quantile and other community commands','`qreg`''s default VCE depends on version.','- StataNow (≥13): `vce(iid)` with `method(fitted)` and the Hall–Sheather bandwidth at the 95% level.
- `version 12`: the old sparsity estimator f = (2√N − k)/(N·(r₍j1₎ − r₍j2₎)), with w = round(√N).
- Point estimates come from `quantreg::rq`.
- Applies to: `qreg`.
- R: `qreg_stata(df, y, xvars, tau = , level = , version = )` in the library (Python twin `qreg_stata`; `version <= 12` selects Stata 12''s sparsity VCE, `version >= 13` StataNow''s fitted Hall–Sheather VCE).
- Evidence: Baten, Crayen, and Voth 2014 (36/36); Banerjee et al. 2019 (112/112). CONFIRMED.','CONFIRMED','convention',99);
INSERT INTO "conventions" VALUES('I8','I. Time series, spatial, quantile and other community commands','`sqreg, reps()`: the LP has alternate optima, and the bootstrap draws come from Stata''s mt64 stream with compiled vertex selection. Use `rq(method="br")` and waive both b and SE diffs.','- Applies to: `sqreg`, `qreg` with ties.
- R: `qreg_stata()` (`quantreg::rq(..., method = "br")` in R, `_rq_br` in Python) with `EXPECTED` waiver lines for LP vertex ties.
- Evidence: `EXPECTED` of Lowes et al. 2017. CONFIRMED (via waiver).','CONFIRMED','convention',100);
INSERT INTO "conventions" VALUES('I9','I. Time series, spatial, quantile and other community commands','`pca` + `predict score`.','- Rule: standardise with the N−1 sd on complete cases and project all rows. The eigenvector sign rule used in the port is "flip if the loadings sum to < 0".
- Applies to: `pca`.
- R: `pca_score_stata(df, vars, comp = 1L)` in the library (Python twin `pca_score_stata`).
- Evidence: Lowes et al. 2017. TENTATIVE for the sign rule.','TENTATIVE','convention',101);
INSERT INTO "conventions" VALUES('I10','I. Time series, spatial, quantile and other community commands','`suest` of two regressions: when a later `cap reg` fails, `e()` still holds the suest results, so the harvester records them again (see J3).','- Applies to: `suest`.
- R: `suest_regress_stata()` in the library (Python twin `suest_regress_stata`); re-emit the previous result when a subsequent `capture` estimation fails (J3).
- Evidence: Schulz et al. 2019. CONFIRMED.','CONFIRMED','convention',102);
INSERT INTO "conventions" VALUES('J1','J. Environment, harvest and gate gotchas','Records are keyed by (file, START line of the statement, k-th execution).','Emit one dump per execution, in Stata''s execution order: loop iterations, repeated program calls and both sides of `if` branches.
- Estimations inside `program define … end` are harvested at the line inside the program. Every call fires them, in call order.
- R: `dump_est()` in `dump_est.R`.
- Evidence: Cantoni, Dittmar, and Yuchtman 2018, all packages. CONFIRMED.','CONFIRMED','convention',104);
INSERT INTO "conventions" VALUES('J2','J. Environment, harvest and gate gotchas','Only statements whose command is in `harvest.py` `EST` produce records.','- Prefixes that are stripped: `quietly`, `capture`, `xi:`, `by…:`, `eststo:`, `svy:`.
- Commands that produce NO records: `bs/bootstrap:`-prefixed estimations, `mi estimate`, `simulate` (reps forced to 2), `nnmatch`, `esttab`, `margins`.
- Inline `if <exp> <estimation>` (`if `i'' < 3 xi: reg …`): hooked from 2026-11-08, guarded by the same condition. References harvested before that have NO record for them (Drelichman, Vidal-Robert, and Voth 2021: 23 records); a translation that dumps them shows EXTRA. Report such an EXTRA rather than drop the estimation.
- `ols_spatial_HAC` (mixed case) was never matched before 2026-11-08 (harvest.py lower-cased the command but not its list), so older references have no record for it.
- Rule: do not dump those.
- Evidence: Enke 2019; Juhász 2018; Squicciarini and Voigtländer 2015; Banerjee et al. 2015. CONFIRMED.','CONFIRMED','convention',105);
INSERT INTO "conventions" VALUES('J3','J. Environment, harvest and gate gotchas','A failed `capture <estimation>` leaves `e()` from the previous estimation. References harvested before 2026-11-08 recorded that lingering result at the failed line; from 2026-11-08 the hook is skipped when `_rc != 0`, so there is no record.','- Old references (the flash-pilot packages): re-emit the earlier result at the failed line, as Schulz et al. 2019 does.
- New references: dump nothing for a failed captured estimation.
- Tell them apart by the record: a record at a captured line whose coefficients equal the previous estimation''s is the old behaviour.
- Evidence: Schulz et al. 2019 (translation, `run_all.R:396-397`; old); harvest.py `hook()` (new, 2026-11-08). CONFIRMED.','CONFIRMED','convention',106);
INSERT INTO "conventions" VALUES('J4','J. Environment, harvest and gate gotchas','The reference stops at the first uncaught error. Translate and dump only what executed; dumping past the stop gives EXTRA.','- Typical stops: missing data, an unknown command, an old ado variant, a `use` of a file never shipped.
- Evidence: Markevich and Zhuravskaya 2018; Acemoglu and Restrepo 2019; Michalopoulos and Papaioannou 2016; Eggers et al. 2015; Chen, Kung, and Ma 2020; Spolaore and Wacziarg 2009, 2018; Hassell and Holbein 2025. CONFIRMED.','CONFIRMED','convention',107);
INSERT INTO "conventions" VALUES('J5','J. Environment, harvest and gate gotchas','The harness environment differs from the authors''.','- `set type double` is prepended (see D1, D2).
- The gate''s ado path (the gate''s ado path) and a vendored-ado store take precedence; vendored `ado/` folders are added to the adopath.
- Author paths are rewritten line-for-line, and output commands (`outreg2`, `esttab`, `log`) are wrapped in `capture`.
- Consequence: a translation tuned to the reference can disagree with the authors'' own logs on float-sensitive values.
- Evidence: the reference harness. CONFIRMED (as a fact about the harness).','CONFIRMED','convention',108);
INSERT INTO "conventions" VALUES('J6','J. Environment, harvest and gate gotchas','`check.py` does not compare scalars that the translation omits.','Emit `e()` scalars (N_clust, r2_a, F, rank, widstat…) wherever possible, or the scalar conventions go unverified.
- Evidence: the gate (`check.py`). CONFIRMED (as a gate property).','CONFIRMED','convention',109);
INSERT INTO "conventions" VALUES('J7','J. Environment, harvest and gate gotchas','Never read `reference.jsonl` or `.log` files from R. The gate greps for this.','- Hard-coding Stata''s observed `o.` set or tie order is not caught by the grep, and is against the policy above.
- Evidence: the gate''s code-hygiene check. CONFIRMED.','CONFIRMED','convention',110);
INSERT INTO "conventions" VALUES('K1','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Member swap inside a tied collinear group (A4)','Waived in: Nunn and Qian 2014; Tabellini 2020; Andersen et al. 2017; Banerjee and Iyer 2005; Pascali 2017; Koudijs and Voth 2016','CONFIRMED','waiver-class',113);
INSERT INTO "conventions" VALUES('K2','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','SEs on numerically degenerate or zero-variance directions (se ~1e-7 to 1e-10, b ~1e-14), and cluster-score cancellation with few clusters (condition number ~6e6)','Waived in: Palma 2022; Nunn and Qian 2014 (B); Dippel 2014; Tabellini 2020 (C); Becker and Pascali 2019; Banerjee et al. 2015; Cantoni, Dittmar, and Yuchtman 2018','CONFIRMED','waiver-class',114);
INSERT INTO "conventions" VALUES('K3','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','ML stopping point on flat likelihood ridges, and non-converged `iterate(n)` values (dependent on floating-point order: Stata re-runs differ)','Waived in: Paker, Stephenson, and Wallis 2023; Becker and Pascali 2019; Koudijs and Voth 2016; synth adv-ml-b seed 7 (`ml model lf` on a flat direction: Python stops one iteration later, e(ic) 6 vs 5, b 1.6e-6 relative, ll equal; per-observation second differences at h ≈ 6e-7 carry rounding noise ~eps·abs(f)/h², so H differs at ~1e-4 between engines)','CONFIRMED','waiver-class',115);
INSERT INTO "conventions" VALUES('K4','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Iterative-solver stopped-iterate divergence (reghdfe CG, alternating projections) at 1e-6 to 5e-5','Waived in: Hassell and Holbein 2025 (B); Pascali 2017','CONFIRMED','waiver-class',116);
INSERT INTO "conventions" VALUES('K5','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Positional operations after a tie-randomising sort (E1)','Waived in: Pascali 2017; Hassell and Holbein 2025 (A)','CONFIRMED','waiver-class',117);
INSERT INTO "conventions" VALUES('K6','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Linear-programming vertex choices (I8). Bootstrap and permutation draws are NOT in this class: they reproduce.','- Waive: alternate optima of the LP in `qreg`/`sqreg` (vertex selection inside compiled code). A sqreg SE waiver must rest on the vertex, not on the random-number stream.
- Also a factor level with an integer τ·n_g in `qreg`: its coefficient has an interval of equal objective, and Stata''s LP and Barrodale-Roberts pick different points (adv-qreg-a draw 2 at q(.9), objective identical to 1e-14).
- Do not waive resampling. Stata''s default RNG (mt64) reproduces bit for bit: `set seed #` is `init_genrand64(#)`, and the i-th `runiform()` is ((x >> 11) | 1)·2^−53 for the i-th 64-bit Mersenne-Twister output x (the `| 1` changes about half the draws by 2^−53). `invnorm(uniform())` is `qnorm` (AS 241) of the same uniform.
 - Inspect draws with `di %21x runiform()`, never through a local macro: `local u = runiform()` stores the `%18.0g` text (D5) and can be an ulp off.
 - Python: implement mt64 directly; numpy''s `Generator(MT19937)` is the 32-bit generator with different seeding.
- With the mt64 stream and `bsample` (plain and `cluster()`) and the permutation draws ported, `bootstrap`, `simulate`, `ritest`, `rwolf`, `wyoung`, `boottest` and `did_multiplegt` reproduce Stata''s resampled statistics to the gate tolerances on every fuzz draw. A do-file that seeds once and runs several resampling commands needs ONE shared stream object, advanced exactly as Stata advances it.
- Not yet shown: `sqreg` uses its own weighted bootstrap resampling routine, which is not ported; its SEs need that as well as the vertex. `rnormal()` is not reproduced (stata_rng.md).
- `gen u = runiform() if cond` draws only on the if-sample rows, in row order; the rows outside consume no draw: `stata_gen_runiform(rng, cond)` (case adv-rng-a).
- `bsample, cluster(c)` inside `rwolf`/`wyoung`: rows with a missing cluster id are ONE more cluster, sorted last, drawn like any other, and its copies get real new ids under idcluster() (`rwolf_stata()`, `wyoung_stata()`). The bare `bsample, cluster()` command does the same (numeric missing last, string "" first): `stata_bsample()` (adv-bsample-b, 10/10 R and Python). The `bootstrap` prefix refuses a missing id inside the sample, r(459).
- R: `stata_rng()`, `stata_runiform()`, `stata_invnorm_uniform()`, `bsample_plain()` and `bsample_cluster()` in the library (Python twins in `common.py`); `qreg_stata()` with an `EXPECTED` waiver for the `sqreg` LP vertex.
- Evidence: waived in Lowes et al. 2017 (sqreg vertex). Verified against 700 consecutive draws for seeds 12345, 777 and 20160218 (crossing two 312-word twists) and 20 invnorm draws; cases cov-bootstrap-1/2, cov-simulate-1, cov-ritest-1, cov-rwolf-1, cov-wyoung-1, cov-boottest-1, cov-did_multiplegt-1. CONFIRMED.','CONFIRMED','waiver-class',118);
INSERT INTO "conventions" VALUES('L1','L. Additional estimator, weight, and implementation conventions','Weighted `regress` scalars.','`[aw]` and `[pw]` weights are normalised to w'' = w·N/Σw for every reported sum of squares (`rss`, `mss`, `rmse`, `F`, `r2`); `e(sum_w)` is the RAW weight sum. Under `[aw]`, `e(ll)` = −N/2·(ln(2π·rss/N) + 1) + ½·Σ ln w'' and `ll_0` takes the same form on the TSS (or within SS for `areg`). Under `[pw]` or `[fw]`, NEITHER `regress` nor `areg` adds the ½·Σ ln w'' Jacobian term (`ols-regress-core`, `fe-areg-core`, 10/10 R and Python). Calling `stata_reg()` or `stata_areg()` with `wtype = "aweight" | "pweight" | "fweight"` handles all three; on probe k4.do''s data (zero weights, missing y, x and w, and `if`) `stata_reg()` reproduces Stata''s `regress [aw]` e(ll) on the estimation sample. `cnsreg [aw]` takes the same form on its constrained residuals, but its ½·Σ ln w'' term runs over the WHOLE dataset: every row with w > 0, whatever the if/in sample and whatever else is missing on it, with w'' normalised by the count and sum of all non-missing weights, zeros included. The two coincide only when every row is in the sample (no if/in, no missing values, no zero weights): use `cnsreg_stata(..., subset =)` with the full data. CONFIRMED (Acemoglu and Autor 2011; Acemoglu and Restrepo 2019; Galor and Özak 2016, ols-regress-core, fe-areg-core).','CONFIRMED','convention',125);
INSERT INTO "conventions" VALUES('L2','L. Additional estimator, weight, and implementation conventions','`regress, noconstant`.','TSS is uncentred (Σ w'' y²), `df_m = rank`, `r2_a = 1 − (rss/df_r)/(tss/N)` (uses N, not N−1), and `e(ll_0)` is not posted. `stata_reg(..., nocon = TRUE)` in the library implements all four. CONFIRMED (Acemoglu and Autor 2011, cov-regress-1/2/3, ols-regress-core).','CONFIRMED','convention',126);
INSERT INTO "conventions" VALUES('L3','L. Additional estimator, weight, and implementation conventions','`collapse … [aw=w]` marks its sample once.','Rows with w ≤ 0 or missing w are excluded from EVERY statistic, including `(rawsum)` of other variables. Inside that sample, `(mean)` skips missing x and `(rawsum)` treats missing as 0. Output columns take the RESOLVED variable name, not the typed abbreviation (`(mean) manuf` → `manufacturing`). CONFIRMED (Acemoglu and Autor 2011; Acemoglu and Restrepo 2019).','CONFIRMED','convention',127);
INSERT INTO "conventions" VALUES('L4','L. Additional estimator, weight, and implementation conventions','`xtreg, fe` scalar block (depends on the VCE).','- σ_u = `e(ui)` = sd(a_i) over the G panels (denominator G−1), with a_i = ȳ_i − x̄_i''b and UNWEIGHTED panel means even under `[aw]`/`[pw]`/`[fw]`.
- `corr(u_i, Xb)`, `r2_b = cor(ȳ_i, x̄_i''b)²` and `r2_o = cor(y_it, x_it''b)²` are unweighted correlations on the level predictions; `g_min`, `g_avg` = `Tbar` = n_obs/G, and `g_max` use unweighted observation counts.
- mss = within TSS − rss; ll_0 uses the within TSS; `[aw]` adds +½·Σ ln w'' to `ll` and `ll_0`, `[pw]` and `[fw]` do not (L1).
- σ_e = √(rss/(N−K−G)) under every VCE.
- Default (conventional) VCE: rmse = σ_e = √(rss/(N−K−G)); r2_a = 1 − (1−r2_w)(N−1)/(N−K−G); df_m = N_g−1+K; df_b = K; rank = K+1; df_r = N−K−G; F = (mss/K)/(rss/(N−K−G)); F_f tests panel effects against pooled OLS.
- `robust` or `cluster()`: rmse = √(rss/(N−K−1)); r2_a = 1 − (1−r2_w)(N−1)/(N−K−1); rank = min(K, G_c−1, invsym_rank(V_x)); df_b = rank; df_m = max(0, rank−1); rank_mb = K+1; df_r = G_c−1; df_r_mb = N−K−G (when cluster = panel) or N−K−1 (when cluster ≠ panel); F = b''V⁻¹b/K over the slopes (missing when rank < K), with p from F(K, G_c−1).
- R: `xtreg_fe_stata()` in the library (Python twin `xtreg_fe_stata`).
- Evidence: synth cases fe-xtreg-core (12 calls, 10/10 R and Python), cov-xtreg-1; Hanlon 2015. CONFIRMED.','CONFIRMED','convention',128);
INSERT INTO "conventions" VALUES('L5','L. Additional estimator, weight, and implementation conventions','`newey` rank.','`e(rank)` is the numerical rank of the posted V and can be below the number of columns: a dummy that is non-zero in one observation has a zero score, which leaves a null direction in the HAC meat. Find the kept set with a max-diagonal sweep on the slope block of V; F = b''V_kk⁻¹b/df_m. Use `newey_stata(..., scaled = TRUE)` in the library. CONFIRMED (Hanlon 2015).','CONFIRMED','convention',129);
INSERT INTO "conventions" VALUES('L6','L. Additional estimator, weight, and implementation conventions','Where `ml`/moptimize estimators stop (`glm`, `logit`, `probit`, `ivprobit`, `tobit`, `mixed`, `ml maximize`, …), and the `doopt` exception.','- Default rule (version ≥ 11 sends every `ml` fit to moptimize; no tolerance options given): at the END of each iteration, evaluated at the NEW point, converged iff (mreldif(b, b_prev) ≤ 1e-6 OR reldif(ll, ll_prev) ≤ 1e-7) AND −H concave AND |g·invsym(−H)·g''| < 1e-5.
 - Note: although `[R] maximize` states `tolerance(1e-4)` and `ltolerance(0)` for ml-programmed estimators, in practice version ≥ 11 moptimize runs with ptol 1e-6, vtol 1e-7, and nrtol 1e-5 unless the caller explicitly passes `tolerance()`/`ltolerance()`.
 - `reldif(a,b) = |a−b|/(|b|+1)` and `mreldif` is its max over elements; the denominator is the PRIOR value + 1 (measured: mreldif((1.0001,2.0002,.0001),(1,2,0)) = .0001). `|a−b|/|b|` or `|a−b|/(|a|+|b|)` stop at a different iteration (iv-ivprobit-mle: chi2 off 1.03e-6).
 - The ll leg is live, and on large samples it usually decides: reldif ≤ 1e-7 on ll ≈ −38,000 is |Δll| ≤ 0.004.
- `doopt` exception: `logit`, `probit`, `ologit`, `mlogit` with the undocumented `doopt` option set ptol 1e-4, vtol 0 and `halfsteponly`. Callers that pass it include heckman''s first-step probit unless `robust`, clogit''s logit fallback, and ivprobit''s passthrough. On this path:
 - pconvtol = max(max_i |Δ_i|/(|b_i|+.001), mreldif(b, b_prev)).
 - Early stop: before the proposed point is evaluated, if max_i |Δ_i|/(|b_i|+.001) ≤ ptol and |g·Δ| ≤ nrtol (gradient and step from the OLD point), b + Δ is accepted without a line search. The posted e(V) = invsym(−H) is then the Hessian at the PREVIOUS iterate, one Newton step behind e(b). If the iteration cap is hit instead, V is at the final point.
- Starting values matter as much as the rule. `glm` (ml path) starts from one IRLS/WLS step with mu0 = (y + ȳ_w)/2 for the binomial family, passed as `init(b0) search(off)`, not from the constant-only fit. Check a port''s start and stop by comparing its iteration count with e(ic).
- Reproduce moptimize''s `nr` stepper: the direction comes from a symmetric sweep with `_cons` LAST; take the full step if it improves, then forward extensions d/8, d/4, … while improving; halve on failure.
- `glm` aweights enter normalised to mean 1. Standard errors come from the observed Hessian at the reported point, except on the doopt early-stop path above.
- `ml model lf` derivatives: lf differentiates each EQUATION''s linear predictor (every observation''s θ_ij shifted by one step per equation). The step comes from the d0 search with two differences: narrow goals from iteration 0, and a base step (|x| + 1e-4)·1e-4 (d0: (|x| + 1e-3)·1e-3), where x is the equation''s MEAN linear predictor. The Hessian''s cross terms come from the (+,+)/(−,−) points, and g, H from the per-observation differences by the chain rule. R: `ml_maximize(..., method = ''lf'')` for lf evaluators (d0/d2 keep the default), built on `stata_deriv_pass(..., unit = 1e-4)`. Verified on cases adv-ml-a and adv-ml-b.
- R: `moptimize_conv()`, `moptimize_invsym()` and `stata_ml_nr()` in the library (Python twins in `common.py`).
- Evidence:
 - Kuhn, Schularick, and Steins 2020 (`glm …, family(binomial) link(probit)`): matching the glm IRLS start and ptol 1e-6 / vtol 1e-7 brings 202/218 records into exact agreement (vs 201/218 with ptol 1e-4 / vtol 0 from a constant-only start).
 - Fixture verification: cov-mixed-1 (call 6 stops at iterate 2 on the ll leg, Δll 4.0e-12 relative while b moved 6.9e-6; with `ltolerance(0)` it takes one more iteration), cov-logit-1, iv-ivprobit-mle, adv-iv-ivprobit-mle-a/b, lim-heckman, adv-lim-heckman-a/b, cov-ml-1 (`probit ..., iter(4) doopt` confirms the one-step V lag to 5e-15).
- Open: several per-case ports (logit, probit, poisson, ologit, nbreg, xtpoisson) stop on |Δll|/|ll| < 1e-7 AND nrtol with no ptol leg; that rule and `moptimize_conv` stop at different iterates on many datasets, and the fuzz runs have not told them apart against Stata. Use `moptimize_conv`.

CONFIRMED (verified against Stata''s `showtolerance` output and fixture suite).','CONFIRMED','convention',130);
INSERT INTO "conventions" VALUES('L7','L. Additional estimator, weight, and implementation conventions','`logit`/`glm` posted counts.','`e(k)` counts every `e(b)` column, including `o.` and `b.`. `e(k_autoCns)` counts base levels plus separated and collinear `o.` columns. A level emptied by separation in an `if e(sample)` re-run disappears from `e(b)` altogether, so rebuild factor expansions per call. CONFIRMED (Paker, Stephenson, and Wallis 2025); TENTATIVE for glm (Kuhn, Schularick, and Steins 2020).

- `tobit` posts e(k_autoCns) = the number of base plus omitted columns, and e(k) counts them (`tobit_stata()`; adv-tobit-a).
- `ivprobit` (MLE and two-step) posts e(N_cds)/e(N_cdf) by the STRUCTURAL index (x_end, the exogenous regressors and the constant at the posted b) with the logit threshold |index| > 18, not probit''s 6 (`ivprobit_stata()`) and 28/17 (two-step), where the conditional index or the 6 threshold give hundreds; adv-iv-ivprobit-*, iv-ivprobit-* agree on every draw).
- `stcox` posts no e(p) (adv-stcox-a).','mixed','convention',131);
INSERT INTO "conventions" VALUES('L8','L. Additional estimator, weight, and implementation conventions','Parsing traps.','- `reg y x,` with a bare trailing comma is an ordinary regression, not `nocons`.
- `foreach v of varlist …` iterates in the written order, with wildcards expanded in dataset order at their position.
- `capture gen x = …` on an existing variable fails silently and old values persist.

TENTATIVE (Galor and Özak 2016, partial).','TENTATIVE','convention',132);
INSERT INTO "conventions" VALUES('L9','L. Additional estimator, weight, and implementation conventions','R traps.','`match()`/`duplicated()` misbehave on `haven_labelled` vectors; apply `as.numeric()` before group indexing. Sort rows as Stata has them in memory (e.g. panel id then time after `xtset`): accumulation order moves ill-conditioned dummy designs by ~1e-9. CONFIRMED (Markevich and Zhuravskaya 2018) / TENTATIVE (Matranga 2024).','mixed','convention',133);
INSERT INTO "conventions" VALUES('L10','L. Additional estimator, weight, and implementation conventions','`ivreg28` 2.1.22 matrix path.','- `mat accum` orders Z as [exexog, inexog, _cons].
- XX, ZZ and X''PzX are symmetrised (M+M'')/2 and inverted with `syminv`, not `invsym`.
- b = XPZy''·XPZXinv''.

TENTATIVE (Baten, Crayen, and Voth 2014; that attempt was rejected for waiving a record the A7–A8 path reproduces).','TENTATIVE','convention',134);
INSERT INTO "conventions" VALUES('L11','L. Additional estimator, weight, and implementation conventions','`regress` collinearity on plain variables (refines A2–A3).','One partial attempt found plain `which.max` pivot order reproduces Stata''s picks where `syminv_keep`''s tie rule did not, and confirmed that an `i.` term in the varlist switches the screen to in-order `_rmcoll`. TENTATIVE (Galor and Özak 2016).','TENTATIVE','convention',135);
INSERT INTO "conventions" VALUES('L12','L. Additional estimator, weight, and implementation conventions','`rangestat (mean) x, interval(t -2 2) by(g)`','averages non-missing x over the closed window; a row with missing x still gets its neighbours'' mean. CONFIRMED (Acemoglu and Restrepo 2019).','CONFIRMED','convention',136);
INSERT INTO "conventions" VALUES('K7','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Rank counts of a structurally singular clustered V (`e(rank)`, `e(df_m)` under few clusters with support; F2)','Waived in: Alsan 2015 placebo regressions (lines 92, 102, 112, 132), Nunn and Qian 2011 France 32/59/71, Europe 45, country 338. Evidence to show: the eigen-spectrum of the correlation-scaled V (a gap between near-zero and the rest), and that b, se and every other scalar match. Pin the BLAS thread count (`OPENBLAS_NUM_THREADS`, read only at start-up) so the port''s own count does not change between runs; a waiver on these records can otherwise go stale on another machine. Also `ologit`/`oprobit` e(df_m) under few clusters: usually rank − (J−1), but on one draw Stata posts 1 where that gives 0 while `test [y]` gives df 3 and invsym keeps all three cuts (verified against Stata on pod.csv; cut-point block condition number 1e7); chi2 is "." either way.','CONFIRMED','waiver-class',119);
INSERT INTO "conventions" VALUES('K8','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Precision of Stata''s own solves and Wald tests on ill-conditioned designs (about 1,650 dummy columns, cond(X) ~ 3e7; a slope V with cond ~ 1e13)','Waived in: Nunn and Qian 2011 France lines 27, 52, 54 (`xi: reg` on town and birth-year dummies, no collinearity), R and Python. A handful of coefficients, mostly dummies near zero, differ from Stata by 1e-6 to 4e-4 relative. Evidence to show: three independent accurate solvers (pivoted QR, scaled Cholesky with one refinement step, unpivoted Householder QR) agree with one another to ~1e-9 and all miss Stata by the same amount, and N, rss, r2 and ll match. Do not imitate Stata''s sweep arithmetic to close the gap. Also Stata''s own Wald F on an ill-conditioned V: its robust F is accurate to only ~6 digits when cond(V_slopes) ~ 1e13. `regress y c.year##i.cat x1, vce(robust)` with year = 2001..2010 (as written in Heblich, Trew, and Zylberberg 2021) gives F = 47.712958546 in exact rational arithmetic (verified against Stata); Stata posts 47.71313, the port 47.712958716. The same for `areg`''s robust and clustered F on a regressor with between spread 1e4 and within spread 0.01: the within-design formula gives 49.6652 (robust) and 44.35517 (cluster), Stata posts 49.6277 and 44.355886, the port 49.7078 and 44.35403; there Stata''s robust e(rank) is 4 and the port''s 3. Evidence to show for these: the exact or within-formula value, and that b, V and the other scalars match.','CONFIRMED','waiver-class',120);
INSERT INTO "conventions" VALUES('C6','C. Missing values and expression semantics','`capture { … }` abandons the whole block at its first error: the later statements in the block do not run, and the earlier ones keep their effects.','- Example: Dell, Jones, and Olken 2012, Table 4 column 8 drops `wtem* wpre*`, regenerates `wtem`/`wpre` from area-weighted data, then re-runs its lag block inside `capture { for var wtem* wpre*: g fdX = …; g L1X = … }`. `drop wtem*` does not drop `fdwtem`, `L1wtem`, …, so the first `g fdwtem` fails (variable already defined) and the lags keep their population-weighted values. A translation that regenerates the lags gets four wrong records.
- Rule: translate a `capture {}` block by asking which statement fails first in Stata''s state at that point; run the statements before it, skip the rest, and carry on after the block.
- Applies to: `capture { … }`, `capture noisily { … }`.
- Evidence: Dell, Jones, and Olken 2012 (both translations found it; all four records match when translated this way). CONFIRMED.','CONFIRMED','convention',25);
INSERT INTO "conventions" VALUES('D7','D. Storage type, floats, and display rounding','Stata computes group means (`egen mean()`, `summarize`, an ado''s internal demeaning) in double, even over `float` columns. pandas `groupby().transform(''mean'')` on a float32 column returns float32: cast to double first.','- Symptom: a demeaned float32 variable keeps a mean of ~1e-7; acreg''s `_cons` comes out at 6.6e-8 against Stata''s 1e-16, which fails the gate''s 1e-10 absolute floor.
- R: `as.numeric()` is already double.
- Evidence: Drelichman, Vidal-Robert, and Voth 2021, Python translation (`log_gdppc`, `adj_impact` are float in the .dta). CONFIRMED.','CONFIRMED','convention',34);
INSERT INTO "conventions" VALUES('H7','H. Maximum-likelihood and nonlinear','`oprobit`/`ologit`: `e(N_cd)`, the completely determined observations, counts those whose observed outcome has 1 − P < 1e-6; `e(b)` names are `<depvar>:<x>` and `/cut1` … `/cut(J−1)`.','- `N_cd`: verified across 300 near-separated fits: every observation with 1 − P(observed) up to 9.72e-7 counted, none from 1.06e-6 up. The Base Reference Manual says only that such probabilities are "almost 1".
- Names: the gate strips a single equation prefix and reads `/cut1` and `cut1:_cons` as `cut1`, so the port''s bare `age`, `cut1` match.
- `ologit` follows the same `N_cd` rule (1 − P(observed) < 1e-6), and fweighted fits of both count by weight (`ologit_stata()`, `oprobit_stata()`).
- R: `oprobit_stata()` (Python twin) posts `N_cd` by this rule.
- Evidence: van Dolder et al. 2015 (6 counted, the next at 0.10); synth case cov-oprobit-1 (0; nearest 0.0078; 10/10 R and Python). CONFIRMED.','CONFIRMED','convention',81);
INSERT INTO "conventions" VALUES('K9','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','SEs (and Wald chi2) along near-separated directions of an ML model, especially under a cluster sandwich (H4 limits)','Waived in: van Dolder et al. 2015 (`oprobit … vce(cluster team)`, lines 60/62; R and Python). Evidence to show: several exact Hessian inverses (sweep, solve, Cholesky, scaled solve) disagree with one another by more than the gap to Stata, and b, ll and the other SEs match. Candidate: synth adv-ivprobit-b seed 18 of 20 (two-step on a steep design: chi2 agrees to 3.2e-7 relative, e(p) to 2.7e-6, just outside the scalar tolerance; 10/10 at the standard seeds).','CONFIRMED','waiver-class',121);
INSERT INTO "conventions" VALUES('C7','C. Missing values and expression semantics','Stata has one string missing value, `""`. R and pandas carry it as NA or as `""`, often both in one column: treat the two as one value in every key, missing test and sort.','- Sources: NA from the suite''s `read_data`, a merge, an append or `rbind`; `""` from `haven::read_dta` and `pandas.read_stata`.
- Rule: one by-group; no `encode` code; skipped by `(firstnm)` and `mode()`; missing for `egen group()`/`tag()`/`nvals()` without `missing`; filled by `merge, update`; sorts first (C5).
- Hand-written code: `x[is.na(x)] <- ""` before keying, and test `is.na(x) | x == ""` for missing.
- Applies to: `egen`, `gegen`, `collapse`, `reshape`, `duplicates`, `encode`, `merge`, `joinby`.
- R: the library ports normalise both (`egen_key()`, `egen_mode()`, `gegen_group()`, `stata_collapse()`, `stata_duplicates_tag()`, `st_encode()`, `stata_merge()`, `stata_joinby()`, `stata_reshape_wide()`; Python twins).
- Evidence: synth case adv-strmiss-a (before the fixes: two groups where Stata has one; `merge, update` gave conflict code 5 where Stata fills, code 4), 10/10 R and Python. CONFIRMED.','CONFIRMED','convention',26);
INSERT INTO "conventions" VALUES('E15','E. Sorting, ties, strings, merge, encode, collapse/egen','Numeric keys compare by value, so -0 equals 0. A key encoded as text must map -0 to 0 first.','- Sources of -0: R''s `ceiling(-0.2)`, `round(-0.3)`, `-1 * 0` and numpy''s equivalents. Stata''s own `round(-0.2)` is +0 (D8).
- Rule: add `+ 0` (R) / `+ 0.0` (Python) before `sprintf("%.17g")`, `sprintf("%a")` or `float.hex()`.
- Applies to: `merge`, `joinby`, `duplicates`, `fillin`, `egen`, `gegen`.
- R: `stata_merge()`, `stata_joinby()`, `stata_duplicates_tag()`/`stata_duplicates_drop()`, `stata_fillin()`, `egen_key()` and `gegen_group()` normalise the key (Python twins).
- Evidence: synth cases adv-merge-a (m:1 on `ceil(z)`), adv-dataops-a (`duplicates drop` on `ceil(z)`, `fillin`), adv-joinby-a, 10/10 R and Python; the old encodings kept -0 apart. CONFIRMED.','CONFIRMED','convention',52);
INSERT INTO "conventions" VALUES('D8','D. Storage type, floats, and display rounding','Stata''s `round(x [, y])` is `y * floor(x/y + 0.5)`: halves round UP. Never translate it with R''s `round()` or numpy''s, which round half to even.','- Examples: 2.5 → 3, −2.5 → −2, 0.125 at .01 → .13, −0.125 at .01 → −.12; `round(-0.2)` is +0 (E15).
- Applies to: `round()` in `gen`, `replace` and any expression.
- R: `st_round(x, y = 1)` in the library (Python twin `st_round`).
- Evidence: verified against Stata (bit-exact against Stata''s `%21x`, including 2.675 at .01 → 2.68 and 0.35 at .1 → .30000000000000004); found when R''s `round(2.5)` broke a merge key in adv-merge-a''s first draft. CONFIRMED.','CONFIRMED','convention',35);
INSERT INTO "conventions" VALUES('C8','C. Missing values and expression semantics','Two missing-value limits: extended missing values `.a`–`.z` become plain missing in R and Python; and `import delimited` reads only an empty field as missing, so the strings "NA", "n/a", "NULL" stay data.','- Extended missings: R''s NA and numpy''s NaN cannot hold `.a`–`.z` (`destring` of ".a", survey codes), so `if x == .a`, comparisons among the missing codes and by-groups that split `.` from `.a` cannot be reproduced with plain columns. haven keeps them as `tagged_na()` values (`haven::na_tag()` reads the letter); `pandas.read_stata(..., convert_missing=True)` keeps them as `StataMissingValue` objects. Flag such packages at intake.
- `import delimited` keeps the strings "NA" (Namibia''s ISO code), "n/a", "NULL", "None" and "nan" as data: only an empty field is missing, and a column of digits that holds "NA" imports as a string column. R''s default `na.strings = "NA"` and pandas'' default missing list turn some of these into missing. Read CSVs with `na.strings = ""` (R) / `na_values=[''''], keep_default_na=False` (pandas); numeric columns with empty fields still read as numeric with NA/NaN. The library''s `read_data()` does this from 2026-11-09 (before, it read "NA" as missing).
- Evidence: adv-recode-a''s first draft (extended missings); `read_data` in synth adapters/r/common.R and adapters/python/common.py; case adv-readdata-a (10/10 R and Python; before the fix both engines differed on `egen group()` of the codes). CONFIRMED.','CONFIRMED','convention',27);
INSERT INTO "conventions" VALUES('D9','D. Storage type, floats, and display rounding','Stata''s number-to-text formats are not C''s. Translate `tostring`, `string()` and `egen concat()` with `st_tostring()`/`egen_concat()`, never with `sprintf()`/`format()`.','- `%12.0g` keeps up to 10 significant digits and turns exponential only when the value does not fit; C''s `%.0g` keeps ONE digit (R `sprintf("%12.0g", 1234.5678)` is "1e+03").
- Ties: Stata''s `%g` rounds exact ties away from zero, but its `%w.df` is C''s printf, ties to even (6.5 at %05.0f → "00006", 0.125 at %9.2f → "0.12"; −0.125 at %05.0f → "-0000").
- A `%w.df` text wider than w AND longer than 8 characters turns exponential with 2 significant digits (w ≤ 8) or 3 (w ≥ 9): 1e8 at %9.2f → "1.00e+08", 123456.7 at %8.2f → "1.2e+05", but 12345683 at %5.0f stays.
- Defaults: `tostring` writes %12.0g (12345678 → "12345678", 1234567.891 → "1234567.891"); the `string(x)` function %9.0g ("1.23e+07", "1234568"); `egen concat()` writes numbers with %9.0g whatever the variable''s display format, so 8-digit ids become "1.23e+07" and can collide (reproduce it, do not repair it), and trims the joined text of leading and trailing blanks.
- R: `st_tostring(x, fmt = ''%12.0g'')` (`gen s = string(x)` is `st_tostring(x, ''%9.0g'')`) and `egen_concat(cols, punct, format)` in the library (Python twins).
- Evidence: cases adv-egen-c, adv-recode-a, 10/10 R and Python. CONFIRMED.','CONFIRMED','convention',36);
INSERT INTO "conventions" VALUES('E16','E. Sorting, ties, strings, merge, encode, collapse/egen','Read Stata files so that labelled numerics keep their codes: every group, sort and merge on a label text follows the labels'' alphabetical order, not Stata''s codes.','- R: `haven::read_dta()`; a `haven_labelled` column is numeric, so do not `as_factor()` it (L9: apply `as.numeric()` before `match()`/`duplicated()`).
- Python: `pandas.read_stata(..., convert_categoricals=False)`. With pandas'' default a labelled variable becomes a Categorical of label texts (`egen group(region)` is 1,2,3,1 in Stata and 3,1,2,3 on the default read).
- The library''s key encoders stop on a factor/categorical key.
- Both readers give `""` for an empty string (C7). Extended missings `.a`–`.z`: haven keeps them as `tagged_na()`; pandas only with `convert_missing=True` (C8).
- Applies to: `use`, and every key built on a labelled variable (`egen group()`, `sort`, `merge`, `collapse … , by()`).
- Evidence: verified on Stata `.dta` reads in pandas. CONFIRMED.','CONFIRMED','convention',53);
INSERT INTO "conventions" VALUES('D10','D. Storage type, floats, and display rounding','Stata compares a float key with a double key at double precision, so a float 0.1 does not match a double 0.1.','- Rule: 0.1 stored as float is 0.100000001490116…; only values exact in float (0.5) match. Real packages hit this when one file was saved without `double`.
- haven and pandas read the float exactly, so a translation from the .dta files reproduces the non-match as long as it does not round keys. A translation from CSV exports (or one that rounds) must apply `to_float32()` to the float file''s key and not to the double file''s.
- Applies to: `merge`, `joinby` keys of mixed storage type.
- Evidence: verified with master double `k = .1 .5 1.7` vs using float `k = .1 .5 1.7` (only `.5` matches). CONFIRMED.','CONFIRMED','convention',37);
INSERT INTO "conventions" VALUES('I11','I. Time series, spatial, quantile and other community commands','Community commands often compute on a different list or sample from the one they report. Probe messy data (collinear, missing, zero-weight, `if`) before trusting a port written on complete, positive-weight data.','- Examples: `nnmatch` measures distance on the raw varlist but runs `_rmcoll` for the bias-adjustment regressions; `ebalance` builds `i.` indicators with fvrevar over the whole dataset, not the if-sample; `ritest` codes the strata/clusters on the if-sample but pools everything else.
- `summarize [aweight=w]`''s r(N) excludes zero weights, which feeds n/(n−1) factors (`ebalance` with `basewt()`, `sgini`''s N).
- R: `nnmatch_stata()`, `ebalance_stata()`, `ritest_stata(touse =)`, `sgini_stata()` in the library reproduce these (Python twins).
- Evidence: synth cases adv-nnmatch-a/b, adv-ebalance-a/b/c, adv-ritest-a, adv-sgini-a (10/10 R and Python). CONFIRMED.','CONFIRMED','convention',103);
INSERT INTO "conventions" VALUES('G10','G. IV family','`ivreg2` posts `e(df_r)` only under `small`, and its weak-identification scalars depend on the VCE.','- `e(cd)` is the smallest Cragg-Donald eigenvalue (with several endogenous regressors it was posted as a vector by the old port).
- Under the conventional (iid) VCE, `idstat` is Anderson''s LM and `widstat` the Cragg-Donald F; `e(rkf)` is not posted.
- Applies to: `ivreg2`.
- R: `ivreg2_stata()` in the library (Python twin `ivreg2_stata`).
- Evidence: synth cases adv-ivreg2-b, adv-ivreg2-d (10/10 R and Python). CONFIRMED.','CONFIRMED','convention',73);
INSERT INTO "conventions" VALUES('K10','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Wild-bootstrap p-values and CIs under Rademacher weights with few clusters (boottest): the all-±1 sign patterns reproduce abs(t) exactly, boottest counts abs(t*) > abs(t) strictly, so the count depends on the last bit (1/B differences)','Waived in: boottest with ≤ ~13 clusters. Evidence to show: the replications with abs(t*) equal to abs(t) to rounding, and that every other statistic matches. Avoid in fixtures: use ≥ 24 clusters or Webb weights.','CONFIRMED','waiver-class',122);
INSERT INTO "conventions" VALUES('H8','H. Maximum-likelihood and nonlinear','Weights in the ML commands: `aweight` is r(101) for `logit`, `probit`, `ologit`, `oprobit`, `poisson`, `nbreg`; `fweight` gives N = Σw and OIM by default; `pweight` gives robust by default and N = rows; a zero or missing weight takes the row out of e(sample).','- fweight: robust meat Σ w s s''. Under pweights `poisson` leaves e(ll_0) and e(r2_p) MISSING, but `nbreg` posts them.
- Probed for logit, ologit and poisson (same parser for the others).
- R: `weight =`, `wtype =` in `logit_stata()`, `probit_stata()`, `ologit_stata()`, `oprobit_stata()`, `poisson_stata()`, `nbreg_stata()` (Python twins).
- Evidence: cases adv-logit-b/c, adv-probit-b/c, adv-ologit-b/c, adv-oprobit-b/c, adv-poisson-b/c, adv-nbreg-e/f. CONFIRMED.','CONFIRMED','convention',82);
INSERT INTO "conventions" VALUES('H9','H. Maximum-likelihood and nonlinear','`tobit` aweights are inverse-variance weights: σᵢ² = σ²/wᵢ (w normalised to sum to N) in an UNWEIGHTED likelihood. The weighted-sum likelihood gives the iweight answer instead.','- Fit it as the unweighted model on √w-scaled y, X and limits.
- R: `tobit_stata(..., weight =, wtype = ''aweight'')` (Python twin).
- Evidence: verified against Stata (aw: ll −291.730103, b .512765; the weighted-sum fit −276.420149 / .510587 equals `[iw=]` normalised); case adv-tobit-d. CONFIRMED.','CONFIRMED','convention',83);
INSERT INTO "conventions" VALUES('H10','H. Maximum-likelihood and nonlinear','Exposure in `poisson`/`nbreg`: a missing exposure drops the row; a zero or negative exposure on the sample stops with r(459) "exposure() must be greater than zero".','- R: `poisson_stata(..., exposure =)`, `nbreg_stata(..., exposure =)` (Python twins).
- Evidence: cases adv-poisson-a/e. CONFIRMED.','CONFIRMED','convention',84);
INSERT INTO "conventions" VALUES('H11','H. Maximum-likelihood and nonlinear','`nbreg` under fweights starts the full model at the constant-only point (iteration 0''s log likelihood equals the constant-only one), even when the shifted Poisson start would be better; pweighted and unweighted fits use the shifted start.','- R: `nbreg_stata()` (Python twin).
- Evidence: case adv-nbreg-f (e(ic) matches on every draw only with this rule). CONFIRMED.','CONFIRMED','convention',85);
INSERT INTO "conventions" VALUES('H12','H. Maximum-likelihood and nonlinear','`heckman, twostep` sample: the selection indicator and its regressors are required on every row; the outcome and its regressors only on SELECTED rows.','- A non-selected row with a missing outcome regressor stays; a selected row with a missing outcome is dropped altogether.
- R: `heckman_twostep_stata(..., subset =)` (Python twin).
- Evidence: case adv-heckman-a. CONFIRMED.','CONFIRMED','convention',86);
INSERT INTO "conventions" VALUES('H13','H. Maximum-likelihood and nonlinear','`ologit`/`oprobit` categories are the outcome''s distinct values in order (0, 2, 3, 7 is four categories), and there is no perfect-prediction rule.','- A level all in one category is estimated: its coefficient runs off until the optimiser stops (K9 territory), and its rows count in N_cd (H7).
- R: `ologit_stata()`, `oprobit_stata()` (Python twins).
- Evidence: case adv-ologit-a. CONFIRMED.','CONFIRMED','convention',87);
INSERT INTO "conventions" VALUES('H14','H. Maximum-likelihood and nonlinear','`nl`: a fitted function missing on sample rows at the starting values is r(1400) "initial values not feasible" (not r(480)); `vce(robust)` and `vce(cluster)` scale as regress does.','- `vce(robust)` = invsym(J''J)(Σ r²JJ'')invsym(J''J)·n/(n−k). `vce(cluster)` uses G/(G−1)·(n−1)/(n−k), posts e(df_r) = G−1 and e(df_t) = G (used in r2_a); msr/rmse keep the unclustered df.
- Iteration limit: the current nl stops at min(300, c(maxiter)), i.e. 300 under the default c(maxiter) = 16000 (200 under `set maxiter 200`); `iterate(#)` overrides it. Reaching the limit is r(430) "convergence not achieved"; Stata also posts e() with e(converged) = 0, while the port raises. `nl_stata(maxiter = NULL)` applies this default (the port used 100 and posted the unconverged fit until round 3).
- Not matched: from a start far from the optimum (y = a·exp(−b x) started at a = 1e4, b = 60) the port''s moptimize emulation and Stata part ways draw by draw, one converging where the other reaches the limit.
- R: `nl_stata(..., subset =, vce = ''robust''|''cluster'', cluster =, maxiter =)` (Python twin).
- Evidence: cases adv-nl-a/b/c; iteration limit: case adv-nl-h (10/10 R and Python). CONFIRMED.','CONFIRMED','convention',88);
INSERT INTO "conventions" VALUES('H15','H. Maximum-likelihood and nonlinear','`mixed` with zero weights keeps the row in e(N) but it contributes nothing (the fit equals the one without the row). A port gap must stop with a plain error, never a `stata_error` with an r() code Stata does not raise.','- Agents read a port''s `stata_error` as Stata''s own failure: the mixed port once raised r(430) for an unported random-intercept shape. Unported covariance() structures now stop with a plain error.
- R: `mixed_stata()` (Python twin).
- Evidence: case adv-mixed-b. CONFIRMED.','CONFIRMED','convention',89);
INSERT INTO "conventions" VALUES('H16','H. Maximum-likelihood and nonlinear','`xtlogit, re` default (no vce option) is OIM: e(V) is the model-based inverse Hessian, the Wald chi2 is taken on it, and there is no e(N_clust).','- The port''s default is `vce = ''robust''`: pass `xtlogit_re_stata(..., vce = ''oim'')` for a bare `xtlogit, re`.
- R: `xtlogit_re_stata()` (Python twin).
- Evidence: case adv-xtlogit-re-b. CONFIRMED.','CONFIRMED','convention',90);
INSERT INTO "conventions" VALUES('E17','E. Sorting, ties, strings, merge, encode, collapse/egen','With time-series operators, `if` restricts the estimation sample, never the rows the lags are read from. Pass the `if` to the port as `subset`; never filter the data frame before calling it.','- Example: `var y1 y2 if t > 5` still reads L.y1 at t = 5; `dfuller y if c, trend` starts the trend at the first period with y inside the if.
- Applies to: `var`, `dfuller`, `xtabond2`, and every port whose command uses `L.`/`D.`/`F.`.
- R: `var_stata(..., subset =)`, `stata_dfuller(..., subset =)`, `xtabond2_stata(..., subset =)` (Python twins).
- Evidence: verified on gapped panels (var: N 348 vs 345; xtabond2: N 108 vs 65); case adv-dfuller-a. CONFIRMED.','CONFIRMED','convention',54);
INSERT INTO "conventions" VALUES('J8','J. Environment, harvest and gate gotchas','A port given an option or suboption it does not implement must refuse it (R `stop()`, Python `ValueError`), never compute the default.','- Use a plain error, not `stata_error()` with a return code Stata would not raise (H15).
- Found in the messy-data sweep: `xtabond2` ignored `collapse` and ran one-step non-robust as robust; both now stop.
- Evidence: synth `xtabond2_gmm()` refusals (adapters/r/lib/xtabond2_stata.R), cases adv-pan-xtabond2-*. CONFIRMED.','CONFIRMED','convention',111);
INSERT INTO "conventions" VALUES('J9','J. Environment, harvest and gate gotchas','Python: pyfixest 0.60 orders absorbed fixed effects by a Python `set`, so with two or more absorbed effects a pyfixest fit moves in the last bits with `PYTHONHASHSEED`. Loading the port library removes this; a script that calls pyfixest without it does not.','- Cause: `_encode_fixed_effects` in pyfixest''s `estimation/formula/utils.py` builds the effect list from `set(...)`, so the order of the alternating projections follows the interpreter''s string-hash seed. `OPENBLAS_NUM_THREADS=1` does not remove it.
- Size: ~2e-15 on post-predict-reghdfe, up to ~1e-8 on the two-FE singleton cases (fe-reghdfe-2fe-sing, adv-fe-reghdfe-2fe-sing-*); the Python ivreghdfe and ppmlhdfe paths move the same way. Inside the gate''s tolerances, but reruns and byte comparisons differ.
- Fixed at the source (round 3): loading the Python port library (its `reghdfe` module, `_rh_pin_pyfixest_fe_order()`, run when the module loads) replaces that function, in `formula/utils` and in `formula/model_matrix`, with one that encodes the effects the same way but keeps them in the order the formula writes them. Every `pf.feols`/`pf.fepois` call made after the library is loaded, in the library or in the translated script, is then independent of the hash seed; with one absorbed effect the formula string is unchanged.
- Rule: load the library (or, when copying functions, `_rh_pin_pyfixest_fe_order()` and a call of it) before the first pyfixest call. A script that imports pyfixest without it is still hash-seed dependent: run it with `PYTHONHASHSEED=0` set before the interpreter starts (setting it inside the script has no effect). The synth harness (run.py) still pins `PYTHONHASHSEED=0` for its Python engine, so fuzz and bankcheck runs cannot see a new hash-order dependence.
- Evidence: before the patch, PYTHONHASHSEED 1 and 5 give one byte variant of post-predict-reghdfe, 0, 2, 3 and 4 another (dataout md5 506d588e vs 7da825bf); pyfixest alone (`feols` of `y ~ x1 + x2 | unit + yr`) reproduces it; verified against Stata on fe-reghdfe-2fe-sing draw 2 gives two byte outputs. After it, verified against Stata (each case''s Python script run directly under PYTHONHASHSEED 0..5) gives one output for every one of the 87 hdfe-family cases (seedcheck_rest.txt plus the item-1 runs in REPORT_hdfe); against the old seed-0 variant only post-predict-reghdfe''s bytes moved (≤ 9e-14 relative). CONFIRMED.','CONFIRMED','convention',112);
INSERT INTO "conventions" VALUES('H17','H. Maximum-likelihood and nonlinear','`nl` under `version` < 15 is a different algorithm (the pre-moptimize Gauss-Newton loop) and posts e(delta) and e(cj): port it with `nl_stata(..., version = 14)`.','- Iterations: forward differences h_j = 4e-7(|b_j| + 4e-7) (e(delta) = 4e-7); the step is the coefficient vector of `regress r J_1 … J_k, noconstant` (r the residual, J the derivative columns), so a zero or collinear derivative column takes no step; halving while rss rises or cannot be evaluated; convergence when every |Δb_j| ≤ 1e-5(|b_j| + 1e-3) and |Δrss| ≤ 1e-5(rss + 1e-3); e(ic) counts Gauss-Newton iterations, not halvings.
- The step: reproduces Stata''s first trial point bit for bit with `regress`, and not with `mat accum` + `invsym`, Mata `invsym`, `cholsolve`, `qrsolve` or `lusolve`. The port solves it by pivoted QR on the columns the sweep keeps, as the library''s regress does; that is not Stata''s arithmetic to the last bit. Whether a step is accepted after k halvings can turn on two rss values equal to ~1e-12 relative (Heblich 202#1375: Stata accepts at factor 2^-13 and converges at iteration 14; the QR step matches, the former invsym step needed 15; ic1.R), and next to a log singularity the 1–4-ulp step difference reaches rss (K12).
- Iteration limit: `maxiter = NULL` is c(maxiter) = 16000 under `version` < 15 (no lower cap found); reaching the limit is r(430).
- Posted: e(cj) = the LAST parameter whose derivative column has sd < 1e-5(|mean| + 1e-3), so an all-zero (capped) column counts; tss is centred when cj > 0; df_m = estimable − (cj > 0), which can be −1; df_r = N − estimable; V = msr·invsym(J''J) on the last iteration''s J and e(rank) = rank of V; r2 = mss/tss can be negative; msr, rmse and r2_a only when df_r > 0; e(converge) and e(k_aux) for evaluator programs only.
- Sample: the expression''s variables are NOT marked out; a missing regressor is r(480).
- Use `nl_stata(..., version = 14)` (with `program = TRUE` for an evaluator program `nl name @ y, parameters()`) whenever the do-file sets `version` < 15 before `nl`; the default is the Stata 19 path (H14). The version-14 path computes only the default (gnr) VCE: a `vce =` other than `''gnr''`, or any `cluster =`, is refused (R `stop()`, Python `NotImplementedError`, "not ported"; J8).
- Values fed to the evaluator through `global`/`local` macros: H18.
- Not established by a probe: the tiny-step rule (below a factor of 1e-10 the step is taken) and the r(430) exits when the derivatives or the rss cannot be computed; both come from the Heblich, Trew, and Zylberberg 2021 translation''s 5,026-call evidence. The r(430) at the iteration limit is probed (it1.do, it2.do, it4.do).
- Seen in: Heblich, Trew, and Zylberberg 2021, about 26,000 `nl` calls under `version 14`.
- Evidence: verified on Stata 19 under `version 14`; cases adv-nl-d, adv-nl-e (degenerate fits: cj 1/2/3, df_m −1, rank 0), adv-nl-f (r(480)), adv-nl-g, adv-nl-h, 10/10 R and Python. CONFIRMED.','CONFIRMED','convention',91);
INSERT INTO "conventions" VALUES('K11','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Stata''s `ereturn post` check zeroing a singular V on rounding (`reghdfe`, and any command posting through `ereturn post b V`)','Waived in: synth adv-reghdfe-d (documented non-identified in its case.json). On full-rank matrices the check is pairwise: V is replaced by zero, with the warning "variance matrix is nonsymmetric or highly singular", when some abs(V_ij) > (1 + 1e-10)·sqrt(V_ii·V_jj) (threshold between 1 + 0.95e-10 and 1 + 1.05e-10). When the posted V has an exactly singular block (reghdfe''s `_cons` row is a linear combination of the slopes) the decision flips on 1e-20 perturbations: adv-reghdfe-a seed 8 keeps a V with corr −1.00096, and the same matrix rebuilt from its 17-digit values is zeroed. Evidence to show: Stata printed the warning (e(V) all zero) and the port''s V has abs(corr) > 1 in the singular block; b and the other scalars match. Probes verified against Stata (e7.do: re-posting the rebuilt matrix).','TENTATIVE','waiver-class',123);
INSERT INTO "conventions" VALUES('G11','G. IV family','`ivreg2` (and `ivreghdfe`) compute the robust and cluster KP statistics with the community `ranktest`, including its sweep inverse of a possibly indefinite matrix; and e(j) is missing whenever the robust/cluster S is rank-deficient.','- ivreg2 4.x calls ranktest 2.0 for idstat, widstat and rkf. ranktest partials the included exogenous out of Y (the endogenous regressors) and Z (the excluded instruments) on the weighted sample, divides each column by its UNWEIGHTED sd (N − 1 divisor), and inverts with invsym, the sweep that skips non-positive pivots.
- One endogenous regressor: ranktest''s rank-0 branch. Two or more (K1): its SVD branch for the test of rank K1 − 1 (T = chol(Qzz)′π chol(Qyy)′⁻¹ and its full SVD; A and B from the trailing blocks; λ = (B⊗A′)vec T; Var = (B⊗A′)Ω(B⊗A′)′ with Ω the score covariance rotated by the Cholesky inverses; J = N λ′ invsym(Var) λ).
- Two-way clustering: S = S₁ + S₂ − S₁₂ need not be PSD, so the sweep''s pivot choices decide the statistic. A port using `solve`/`inv`/`pinv` matches only where S is PSD: on adv-ivreg2-i a pseudo-inverse in place of invsym is off on rkf by 0.22 relative (draw 1) and by a relative error of 30 (draw 6, Var indefinite), while the sweep port is within 4e-14.
- fweights under robust or cluster: N = Σfw; the robust meat is Σ w s s′, the cluster meat sums w s within each cluster; without clusters rkf = J/N·(N − L − sdofminus)/L1; Cragg-Donald cd = r²/(1 − r²) from the smallest canonical correlation, cdf = cd·(N − L − sdofminus)/L1.
- e(j): after J is computed (and set to 0 for an exactly identified model), ivreg2 posts e(j) and e(jp) missing whenever a robust or cluster S has rank below the instrument count, e(rankS) < e(rankzz), so an exactly identified model can post j = . instead of 0. The bound is rank S, not the cluster count: under two-way clustering rank S can exceed the smaller cluster count (adv-ivreg2-i draw 8: 5 × 69 clusters, rank S = 6 = L, J posted).
- Applies to: `ivreg2`, `ivreghdfe` (on the partialled data, no constant, the absorbed dof as sdofminus in rkf).
- R: `ivreg2_stata()`, `ivreghdfe_stata()` in the library (internals `.ivreg2_kp_2way()`, `.ivreg2_jmissing()`; Python twins).
- Evidence: ranktest.ado 2.0.04 (community package); cases adv-ivreg2-c, adv-ivreg2-i, adv-ivreg2-j, adv-ivreghdfe-b, adv-ivreghdfe-c, adv-ivreghdfe-d (10/10 R and Python; the four round-3 cases also 30/30). CONFIRMED.','CONFIRMED','convention',74);
INSERT INTO "conventions" VALUES('H18','H. Maximum-likelihood and nonlinear','Values a do-file passes to an `nl`/`ml` evaluator through macros (`global x = var[i]`, `global c = .93`) reach it as `%18.0g` text, not as the variable''s double: translate each with `.stata_macro_num()`.','- Rule: apply `.stata_macro_num()` (Python `_stata_macro_num()`, D5) to every value the do-file stores with `global`/`local m = exp` before the evaluator reads it, constants included. With the macro texts, every derivative evaluation of a Heblich, Trew, and Zylberberg 2021 fit matches Stata bit for bit; with the variables it does not.
- Check the session too: the Heblich reference ran under `set type double` (reproduces bit for bit under `set type double`, not under default float).
- Observed, not isolated by a probe: Stata''s `egen mean()` differed from the translation''s own mean by an ulp on some rows.
- Applies to: `nl` and `ml` evaluator programs, and any program a loop feeds through macros.
- Seen in: Heblich, Trew, and Zylberberg 2021, Replication_experiments.do.
- Evidence: case adv-nl-g (all inputs and start values through `%18.0g` macros, 10/10 R and Python). CONFIRMED.','CONFIRMED','convention',92);
INSERT INTO "conventions" VALUES('K12','K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase','Gauss-Newton step rounding amplified at a log singularity (`version 14: nl`)','Waived in: candidate for the Heblich, Trew, and Zylberberg 2021 translation, Replication_experiments.do lines 115/202/288/381 (181 records with the library''s current step, 180 with the former one); no synth case passes through it (adv-nl-g does not draw such rows). An `nl` fit of an exactly identified system whose root lies outside the domain stops beside the log singularity; there a 1–4-ulp difference in a Gauss-Newton step (Stata''s internal regress arithmetic, H17) moves b by 1e-13..1e-11 relative and rss, mss, mms, ll and dev by up to 1e-6..5e-4. Evidence to show: b matches; rss evaluated at Stata''s own b equals Stata''s rss to ~1e-15; e(rss) > 1e-10 and the fit stops within reach of the singularity. Waive the rss-derived scalars only. Evidence: synth adapters/r/lib/nl.md (Round 3); scripts verified against Stata heb2.R (their outputs are not in the synth tree).','TENTATIVE','waiver-class',124);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
INSERT INTO "meta" VALUES('waiver_intro','Every waiver needs an `EXPECTED` line with a reason. Show the substrate: N matches, the drop group and count match, and every key outside the affected set matches.');
INSERT INTO "meta" VALUES('library_fixes','');
INSERT INTO "meta" VALUES('ports_intro','');
INSERT INTO "meta" VALUES('intro:L. Additional estimator, weight, and implementation conventions','Additional Stata conventions verified against Stata output.');
INSERT INTO "meta" VALUES('commands_footer','*Corpus basis: 184 economics replication packages.*');
INSERT INTO "meta" VALUES('references_intro','The list covers works credited in the conventions, command map, and port notes (`scripts/ports.py cmd <command>`).');
INSERT INTO "meta" VALUES('conventions_preamble','# Stata conventions a translation must reproduce

Learned from about 45 real replication packages translated to R and checked against fresh Stata output at tight numerical tolerances (b 1e-6, se 1e-5, scalars 1e-6 relative). Read this before translating; SKILL.md''s checklist is the short form.

**How to read an entry.** Each lesson gives the rule, the commands it applies to, where a working R implementation lives, the evidence, and a confidence grade:
- **CONFIRMED**: a package that passes the gate depends on it, or passes only through a waiver whose stated reason is this mechanism.
- **TENTATIVE**: stated in code or notes, but no passing record isolates it.

`lib/common.R` (with its Python twin `lib/common.py`) is the bundled port library: every `- R:` line names the library function to call. Replication packages in `- Evidence:` are cited by the paper they replicate (full references, with package DOIs, at the end), and test cases by case id (`ols-regress-core`, `fe-areg-core`, etc.); `EXPECTED` is a package''s list of approved waivers.

**What the gate does and does not prove.**
1. Scalars are compared only when the translation emits them. Emit `e()` scalars wherever you can, or their conventions go unchecked.
2. Columns marked `o.` or `#b.`, or with b = 0 and se = 0, are ignored. A different omitted member still fails, because the reference''s surviving member then shows as missing on the R side.
3. `_cons` is skipped for areg, xtreg, reghdfe and ivreghdfe.
4. The reference run is not the authors'' environment. It runs under `set type double` and harvests only estimation commands (J2, J5).

**Policy on chasing Stata''s arbitrary choices.** When Stata''s result depends on an arbitrary internal choice (which member of a tied collinear group it omits, how it orders tied sort keys), translate deterministically and waive the affected records with evidence. Do not pick a rule, or hard-code a column list, because it happens to reproduce the reference: that is fitting to the answer, and it fails on the next dataset.

');
CREATE TABLE ports (
  name TEXT NOT NULL,            -- R function name
  location TEXT NOT NULL,        -- "common.R" (shared library) or "<package>:<file>:<line>" (package-local)
  status TEXT NOT NULL,          -- library | package-local
  keywords TEXT,                 -- Stata command words it implements
  note TEXT,                     -- the catalogue row's description cell
  grp TEXT, row_loc TEXT, position INTEGER,  -- catalogue grouping, as rendered
  PRIMARY KEY (name, location, position));
INSERT INTO "ports" VALUES('read_data','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`). Reads only an empty field as missing (`na.strings = ""` / `na_values=[''''], keep_default_na=False`), as `import delimited` does (C8).','Matrix, ML & Semantic Helpers',NULL,1);
INSERT INTO "ports" VALUES('fit_result','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,2);
INSERT INTO "ports" VALUES('flat_mat','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,3);
INSERT INTO "ports" VALUES('dump_result','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,4);
INSERT INTO "ports" VALUES('dump_pred','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,5);
INSERT INTO "ports" VALUES('esample_col','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,6);
INSERT INTO "ports" VALUES('wald_f','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,7);
INSERT INTO "ports" VALUES('dump_dataout','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,8);
INSERT INTO "ports" VALUES('stata_quantile','common.R','library','_pctile pctile summarize collapse','Stata Hyndman-Fan type-2 quantiles: unweighted exact type 2; `[aw]`/`[fw]` cumulative-weight rule with zero weights dropped and a tie when abs(W(i)/W − p) < 1e-7 (E11). Evidence: adv-quantile-a (10/10 R and Python).','Data & Varlist',NULL,9);
INSERT INTO "ports" VALUES('stata_winsor','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,10);
INSERT INTO "ports" VALUES('winsor2_stata','common.R','library','winsor2 winsor','`winsor2` v1.1 (Lian Yujun): `cuts(low high)` via `.pctile_stata` (with `%18.0g` macro rounding when `by = NULL`), `trim`, `by()`, `replace`/`suffix()`. Evidence: synth cases data-winsor2, adv-data-winsor2-a..d (10/10 R and Python).','Data & Varlist',NULL,11);
INSERT INTO "ports" VALUES('rmse_stata','common.R','library','reghdfe areg xtreg','Computes Stata `e(rmse)` from a `fixest::feols` model (normalising `[aw]`/`[pw]` weights to sum to `N`, F3).','OLS & Fixed Effects',NULL,12);
INSERT INTO "ports" VALUES('vcov_fe_stata','common.R','library','reghdfe areg xtreg','Augments a `fixest::feols` slope VCE with Stata''s absorbed-FE `_cons` row and column (weight-aware, F4, F5, F6).','OLS & Fixed Effects',NULL,13);
INSERT INTO "ports" VALUES('vcov_probit_stata','common.R','library','probit','Computes Stata''s observed-Hessian `vce(robust)` (`N/(N-1)`) or `vce(cluster)` (`G/(G-1)`) VCE from an R `glm(..., family = binomial(''probit''))` fit (H1).','Binary, Count & ML',NULL,14);
INSERT INTO "ports" VALUES('binscatter_stata','common.R','library','binscatter binscatter2','`binscatter` (Stepner CC0 binned scatterplot: FWL residualization with `fixef.rm = ''none''` for `absorb()`, add-back sample mean, `_pctile` type-2 cutpoints, right-closed `irecode` bins, discrete mode, and unbinned OLS slope). Evidence: synth cases viz-binscatter, adv-viz-binscatter-a..e (10/10 R and Python).','Resampling, Lasso & Indices',NULL,15);
INSERT INTO "ports" VALUES('suest_regress_stata','common.R','library','suest','`suest` for linear regressions on (possibly different) subsamples: stacks score influence vectors including `m_lnvar:_cons` on the union sample and scales by `G/(G-1)` (clustered) or `N/(N-1)` (unclustered). Evidence: synth cases post-suest, adv-post-suest-a/b, cov-suest-1 (10/10 R and Python).','OLS & Fixed Effects',NULL,16);
INSERT INTO "ports" VALUES('plausexog_stata','common.R','library','plausexog','`plausexog` (Conley, Hansen, and Rossi 2012 plausibly exogenous IV): `ltz` local-to-zero Gaussian prior and `uci` union-of-confidence-intervals grid bounds. Evidence: synth cases iv-plausexog, adv-iv-plausexog-a/b (10/10 R and Python).','IV & GMM',NULL,17);
INSERT INTO "ports" VALUES('stata_error','common.R','library','common','Harness and shared helper in `common.R` (Python twin in `common.py`).','Matrix, ML & Semantic Helpers',NULL,18);
INSERT INTO "ports" VALUES('moransi_stata','common.R','library','moransi','`moransi` v1.31 (Kondo global Moran''s I under spatial randomization, exact WGS84 Vincenty or great-circle `approx`, `bin`/`knn`/`exp`/`pow` weights). Evidence: synth cases sp-moransi, adv-sp-moransi-a..d (10/10 R and Python).','Spatial & Time-Series',NULL,19);
INSERT INTO "ports" VALUES('spatgsa_stata','common.R','library','spatgsa spatwmat','`spatwmat` + `spatgsa` (Pisati STB-60 global Moran''s I and Geary''s c). Evidence: synth cases sp-spatgsa, cov-spatgsa-1 (10/10 R and Python).','Spatial & Time-Series',NULL,20);
INSERT INTO "ports" VALUES('cgmreg_stata','common.R','library','cgmreg','`cgmreg` (Cameron, Gelbach & Miller multiway-cluster OLS): `syminv_keep()` collinearity screen, inclusion-exclusion cluster VCE over all `2^C - 1` cluster combinations with `(G_s/(G_s-1))*((N-1)/(N-K-k_extra))` and PSD eigen-clamp, `r2_a` from `regress, mse1`, `N_clus*` counted on `touse` (the `if` condition plus non-missing cluster variables, never the estimation sample) and posted as both `N_clus<i>` and `N_clus_<varname>`, optional `weight` (`[aw]`), `subset`, `k_extra` and `keep` (from `stata_rmcoll()` for factor varlists, F7); K = colsof(e(b)); QR solve. Evidence: synth cases ols-cgmreg, adv-ols-cgmreg-a/b/c (10/10 R and Python; -c drops whole clusters from the sample); Spolaore and Wacziarg 2009, 2018; Schulz et al. 2019.','OLS & Fixed Effects',NULL,21);
INSERT INTO "ports" VALUES('xtscc_stata','common.R','library','xtscc','`xtscc` (Hoechle 2007 Driscoll-Kraay spatial-correlation-consistent SEs for pooled OLS and FE panels): Bartlett lag window `floor(4*(T/100)^(2/9))` by default, `(T/(T-1))*((N-1)/(N-K))` factor. Evidence: synth cases xt-xtscc-fe, adv-xt-xtscc-fe-a/b (10/10 R and Python).','OLS & Fixed Effects',NULL,22);
INSERT INTO "ports" VALUES('ssaggregate_stata','common.R','library','ssaggregate','`ssaggregate` (Borusyak, Hull, and Jaravel 2022 shift-share shock aggregation, wide `s_stub` and long `shares` formats, `controls`/`absorb`, `addmissing`). Evidence: synth cases ss-ssaggregate, adv-ss-ssaggregate-a..d (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,23);
INSERT INTO "ports" VALUES('bartik_weight_stata','common.R','library','bartik_weight','`bartik_weight` (Goldsmith-Pinkham, Sorkin, and Swift 2020 Rotemberg weights `alpha` and just-identified IV estimates `beta`). Evidence: synth cases ss-bartik-weight, adv-ss-bartik-weight-a/b (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,24);
INSERT INTO "ports" VALUES('reg_ss_stata','common.R','library','reg_ss','`reg_ss` (Adão, Kolesár, and Morales 2019 shift-share OLS with AKM1 and AKM0 standard errors and CIs). Evidence: synth cases ss-reg-ss, adv-ss-reg-ss-a..c (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,25);
INSERT INTO "ports" VALUES('ivreg_ss_stata','common.R','library','ivreg_ss','`ivreg_ss` (Adão, Kolesár, and Morales 2019 shift-share 2SLS with AKM1/AKM0 SEs and `firststage`). Evidence: synth cases ss-ivreg-ss, adv-ss-ivreg-ss-a..c (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,26);
INSERT INTO "ports" VALUES('did_imputation_stata','common.R','library','did_imputation','`did_imputation` (Borusyak, Jaravel, and Spiess 2024 imputation DiD): untreated FE/control regression, `horizons`/`allhorizons`, `pretrends`, `minn`, `autosample`, `leaveout`, `avgeffectsby`, cluster VCE. Evidence: synth cases did-imputation, adv-did-imputation-a..e (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,27);
INSERT INTO "ports" VALUES('eventstudyinteract_stata','common.R','library','eventstudyinteract','`eventstudyinteract` (Sun and Abraham 2021 interaction-weighted event-study estimator): cohort shares, interacted FE regression with singleton drop, full `e(V_iw)` covariance including share-estimation uncertainty. Evidence: synth cases did-eventstudyinteract, adv-did-eventstudyinteract-a..c (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,28);
INSERT INTO "ports" VALUES('ineqdeco_stata','common.R','library','ineqdeco','`ineqdeco` (Jenkins generalized entropy `ge(-1,0,1,2)`, Gini, Atkinson `a(0.5,1,2)` and within/between `bygroup()` decomposition), 20 basic scalars. `ineqdeco_stata(df, inc, bygroup = NULL, weight = NULL, wtype = ''aweight'')` is a one-line call of `ineqdeco_port(..., full = FALSE)` (same arguments, `list(r_scalars = …)` return): the sample and its errors (r(402), r(401), r(459), r(2000)) are implemented once, in lib/ineqdeco (see `ineqdeco_port`). Evidence: verified against Stata p4b.do, p4c.do; verified against Stata req1.py (the call reproduces the former body on 70 adv-ineqdeco-b calls, errors included); synth cases adv-ineqdeco-a, adv-ineqdeco-b, adv-ineqdeco-c, ineq-ineqdeco, ineq-ineqdeco-a1..a3, cov-ineqdeco-1 (10/10 R and Python).','Resampling, Lasso & Indices',NULL,29);
INSERT INTO "ports" VALUES('shapley2_stata','common.R','library','shapley2','`shapley2` (Chavez Juarez exact R² Shapley value decomposition across regressors or regressor `groups`). Evidence: synth cases ineq-shapley2, adv-ineq-shapley2-a/b (10/10 R and Python).','Resampling, Lasso & Indices',NULL,30);
INSERT INTO "ports" VALUES('qreg2_stata','common.R','library','qreg2','`qreg2` (Machado, Parente & Santos Silva clustered quantile regression + PSS intra-cluster correlation test `pss_t`, `pss_p`). Evidence: synth cases q-qreg2, adv-q-qreg2-a/b (10/10 R and Python).','Binary, Count & ML',NULL,31);
INSERT INTO "ports" VALUES('rangestat_stata','common.R','library','rangestat','`rangestat` 1.1.1 (Picard, Cox & Ferrer): rolling window `(mean)`, `(sd)`, `(sum)`, `(min)`, `(max)`, `(count)` over `[key+low, key+high]` within `by()` groups, with `excludeself`. Evidence: synth cases data-rangestat, adv-data-rangestat-a..c (10/10 R and Python).','Data & Varlist',NULL,32);
INSERT INTO "ports" VALUES('prais_corc_stata','common.R','library','prais','`prais ..., corc` (iterated Cochrane-Orcutt AR(1) regression): restarts autocorrelation at time-index gaps, drops first observation of each contiguous segment, posts `rho`, `dw`, `dw_0`. Evidence: synth cases ts-prais, adv-ts-prais-a/b/c (10/10 R and Python).','OLS & Fixed Effects',NULL,33);
INSERT INTO "ports" VALUES('xtivreg2_fe_stata','common.R','library','xtivreg2','`xtivreg2 ..., fe cluster(id) small`: within-demeaned 2SLS with `(G/(G-1))*((N-1)/(N-K))` cluster VCE and `rmse = sqrt(rss/(N-N_g-K))`. Evidence: synth cases xt-xtivreg2-fe, adv-xt-xtivreg2-fe-a/b (10/10 R and Python).','IV & GMM',NULL,34);
INSERT INTO "ports" VALUES('csdid_stata','common.R','library','csdid csdid2','`csdid` (Callaway and Sant’Anna 2021 panel ATT(g,t) with never-treated control group, varying pre-period base and influence-function VCE). Evidence: synth cases did-csdid, adv-did-csdid-a/b (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,35);
INSERT INTO "ports" VALUES('nysiis_stata','common.R','library','nysiis','`nysiis` phonetic string encoder (`str-reclink-nysiis`).','Data & Varlist',NULL,36);
INSERT INTO "ports" VALUES('newey_stata','common.R','library','newey','`newey y x, lag(L) [force]`: OLS + Bartlett HAC pairing observations `l` time-index units apart (within each panel when `panelvar =` is given, or across a single series), scaled by `N/(N-k)`, with optional column-scaled QR bread (`scaled = TRUE`), `e(rank)` from `stata_invsym(V)` and Wald `F` (I1, I2, L5). Also accepts a formula as first argument. Evidence: synth case adv-ts-newey-c (10/10 R and Python); Hanlon 2015; Chaney 2013; Palma 2022. Collinearity by `_rmcoll`''s rule (A3): in order, a column kept down to 1 − R² ≈ 1e-9 of its uncentred diagonal (`stata_rmcoll(sequential = TRUE)`). Waive the 1e-9 margin, where newey posts `o.x` with b = 0 and a filled V row (adv-rmcoll-b NOTES).','OLS & Fixed Effects',NULL,37);
INSERT INTO "ports" VALUES('bfmcorr_stata','common.R','library','bfmcorr','`bfmcorr` (Blanchet, Flores & Morgan tax-tabulation survey calibration: generalized Pareto interpolation, `thetalimit`/`minbracket` bracket regrouping, household weight calibration and top-tail replacement). Evidence: synth cases ineq-bfmcorr, ineq-bfmcorr-a1..a6 (10/10 R and Python).','Resampling, Lasso & Indices',NULL,38);
INSERT INTO "ports" VALUES('biprobit_stata','common.R','library','biprobit','Official Stata `biprobit` (seemingly unrelated bivariate probit): joint bivariate-normal MLE with `/athrho`, observed Hessian, `vce(robust)` and `vce(cluster)`. `cluster =`; factor/interaction varlists through `stata_ml_design()`; the full e() list. Evidence: synth cases bin-biprobit, adv-bin-biprobit-a/b, adv-biprobit-a/b (10/10 R and Python).','Binary, Count & ML',NULL,39);
INSERT INTO "ports" VALUES('cem_stata','common.R','library','cem','`cem` (Iacus, King & Porro coarsened exact matching: Sturges/explicit cutpoints and multivariate `L1` statistic). `cem_stata()` returns `cem_strata`, `cem_matched`, `cem_weights` and r(n_strata), r(n_mstrata), r(n_matched), r(n_groups). Strata are numbered in the byte order of the row keys (each value through `%9.0g`, missing as ".", joined by spaces): `-1 2` < `. 3` < `1 10` < `1 2` < `10 1`. A missing covariate value is its own bin (not the top bin); `fd`/`scott`/`ss` count every row, missing included, in n; quartiles index the sorted vector with missing last; fd with IQR 0 is one class. A missing treatment is a third group: a stratum is matched only if it holds all groups, and r(n_groups) = 3. `touse =` is Stata''s `if` (rows outside get missing cem_*). One treatment value: r(3301). Evidence: synth cases match-cem, adv-match-cem-a/b, adv-cem-a/b/c (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,40);
INSERT INTO "ports" VALUES('cnsreg_stata','common.R','library','cnsreg','`cnsreg` (constrained linear regression): projection `b_c = b_u - (X''WX)^-1 R''(R(X''WX)^-1 R'')^-1 (R b_u - r)`, `cnsreg_stata(df, y, xvars, R_mat, r_vec, robust = TRUE, cluster = NULL, weight = NULL, wtype = ''aweight'', subset = NULL)`: iid (`robust = FALSE`), robust or cluster VCE (e(df_r) = G−1). Weights: `''aweight''` (e(ll) is regress''s aweight ll on the constrained residuals, except that the ½·Σ ln(w·M/W) term runs over every row of the WHOLE dataset with w > 0, M and W the count and sum of all non-missing weights, zeros included, whatever the if/in sample and however many of the row''s y, x or cluster values are missing: pass the full data as df and the if/in mask as `subset`; a pre-subset df gives the right b, V, F and rmse but the wrong ll), `''pweight''` (b, V, F and p as aweights with the robust VCE, rmse and ll on the raw weights, Σw e², no Jacobian term; adv-cnsreg-c), `''fweight''` (frequency expansion: N, df_r, rmse, ll, F and V equal the `expand`ed data''s, conventional and robust) and `''iweight''` (N = Σw, non-integer; robust meat Σ w² e² xx′; both small-sample factors on the row count); r(401)/r(402) for bad fweights are not ported; any other `wtype` is refused. Sequential collinearity pass (`o.` columns). Evidence: synth cases ols-cnsreg, adv-ols-cnsreg-a..h, adv-cnsreg-a..e (10/10 R and Python).','OLS & Fixed Effects',NULL,41);
INSERT INTO "ports" VALUES('ebalance_stata','common.R','library','ebalance','`ebalance` v1.5.5 (Hainmueller entropy balancing): `_rmcoll, forcedrop` control-group moment screen, Levenberg-Marquardt Newton search with line-search backtracking, `targets(1|2|3)` moments, `basewt`. With `basewt`, the second/third-moment columns use n = r(N) of `summarize [aweight=basewt]`, which does not count zero base weights. `i.v` covariates are supported (fvrevar builds the indicators over the whole dataset; the base level''s all-zero column is dropped by `_rmcoll, force`). `touse =` is `if`. Not covered: manualtargets(), keep(). Evidence: synth cases match-ebalance, match-ebalance-a1..a6, adv-ebalance-a/b/c (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,42);
INSERT INTO "ports" VALUES('ebalance_iterate_stata','common.R','library','ebalance','Companion solver helper for `ebalance_stata()` (`match-ebalance`).','Shift-Share, Matching & DiD',NULL,43);
INSERT INTO "ports" VALUES('heckman_twostep_stata','common.R','library','heckman','Official Stata `heckman` (Heckman two-step `, twostep` and full MLE, including `doopt` first-step probit tolerance/Hessian lag, `mills()` generation, `lambda`/`rho`/`sigma`). `subset` for `if`; the two-step sample rule of H12; factor/interaction varlists through `stata_ml_design()`; e(p), e(rank), e(fconverged). Evidence: synth cases lim-heckman, adv-lim-heckman-a/b, cov-heckman-1 (10/10 R and Python).','Binary, Count & ML',NULL,44);
INSERT INTO "ports" VALUES('icw_index_stata','common.R','library','icw_index','`icw_index` (inverse-covariance-weighted index from control-group standardised components). R: a missing pattern with fewer than two complete rows is r(2001) (Stata''s `corr`). The Python twin lives in common.py (not lib/) and raises NotImplementedError on a singular pattern covariance (e.g. a duplicated component), where Stata uses syminv; adv-icw-index-a passes in R only (Python 0/10). Evidence: synth cases idx-icw-index, adv-idx-icw-index-a/b (10/10 R and Python).','Resampling, Lasso & Indices',NULL,45);
INSERT INTO "ports" VALUES('ivprobit_stata','common.R','library','ivprobit','Official Stata `ivprobit`: both Newey 1987 `, twostep` minimum-χ² and joint `, mle` (with `/athrho2_1`, `/lnsigma2`, `moptimize` stopping rule, and `vce(robust)`/`vce(cluster)`). `cluster =`; factor/interaction varlists with instruments-first collinearity (A1); e(N_cds)/e(N_cdf) on the structural index at |index| > 18 (L7). No `subset` argument: subset the frame. Evidence: synth cases iv-ivprobit-twostep, iv-ivprobit-mle, adv-iv-ivprobit-mle-a/b (10/10 R and Python).','Binary, Count & ML',NULL,46);
INSERT INTO "ports" VALUES('ivreghdfe_stata','common.R','library','ivreghdfe','`ivreghdfe`: FE-absorbed 2SLS with `ivreg2` diagnostics (`idstat`, `widstat`, `j`, `cdf`, within `r2` on fully FE-partialled `y`), cyclic singleton drop, `iid`/`robust`/`cluster` VCE. Two-way clustering, any number of endogenous regressors: idstat/widstat/rkf follow ranktest (standardised partialled y and z, S₁ + S₂ − S₁₂, sweep invsym of a possibly non-PSD S, SVD branch for two or more endogenous regressors, the absorbed dof as sdofminus in rkf; G11; adv-ivreghdfe-b, adv-ivreghdfe-c). e(j) and e(jp) are missing when the robust/cluster S has rank below the instrument count, exactly identified models included (adv-ivreghdfe-c model 4). `wvar` is an aweight: fweight and pweight ivreghdfe calls are not ported. Evidence: synth cases iv-ivreghdfe, post-test-ivreghdfe, adv-iv-ivreghdfe-a..c, adv-ivreghdfe-a..d (10/10 R and Python; adv-ivreghdfe-c/d also 30/30).','IV & GMM',NULL,47);
INSERT INTO "ports" VALUES('stata_reldif','common.R','library','ml moptimize logit probit','Companion `moptimize` relative-difference / Hessian / NR fitter helper in `stata_maximize` (L6).','Matrix, ML & Semantic Helpers',NULL,48);
INSERT INTO "ports" VALUES('stata_mreldif','common.R','library','ml moptimize logit probit','Companion `moptimize` relative-difference / Hessian / NR fitter helper in `stata_maximize` (L6).','Matrix, ML & Semantic Helpers',NULL,49);
INSERT INTO "ports" VALUES('moptimize_invsym','common.R','library','ml moptimize logit probit','Companion `moptimize` relative-difference / Hessian / NR fitter helper in `stata_maximize` (L6).','Matrix, ML & Semantic Helpers',NULL,50);
INSERT INTO "ports" VALUES('moptimize_conv','common.R','library','ml moptimize','Stata `moptimize` convergence check (`ptol = 1e-6`, `vtol = 1e-7`, `nrtol = 1e-5` and `doopt` option, L6).','Matrix, ML & Semantic Helpers',NULL,51);
INSERT INTO "ports" VALUES('stata_ml_nr','common.R','library','ml moptimize','Stata `moptimize` modified Newton-Raphson maximiser (`d2` evaluator): symmetric sweep direction with `_cons` last, forward step extensions `d/8, d/4, ...`, step halving on non-concave `-H` or non-improvement, `moptimize_conv()` stopping rule (L6). Evidence: synth cases cov-logit-1, cov-probit-1, cov-poisson-1, cov-nbreg-1, cov-glm-1, cov-ml-1, cov-mixed-1 (10/10 R and Python).','Matrix, ML & Semantic Helpers',NULL,52);
INSERT INTO "ports" VALUES('stata_logit_fit','common.R','library','ml moptimize logit probit','Companion `moptimize` relative-difference / Hessian / NR fitter helper in `stata_maximize` (L6).','Matrix, ML & Semantic Helpers',NULL,53);
INSERT INTO "ports" VALUES('stata_probit_fit','common.R','library','ml moptimize logit probit','Companion `moptimize` relative-difference / Hessian / NR fitter helper in `stata_maximize` (L6).','Matrix, ML & Semantic Helpers',NULL,54);
INSERT INTO "ports" VALUES('nnmatch_stata','common.R','library','nnmatch','`nnmatch` (Abadie et al. nearest-neighbour matching ATT/ATE with exact tie inclusion, `tc(att|ate|atc)`, `m(#)`, `metric(maha|mat)` and bias adjustment `biasadj()`). Distances use the ORIGINAL varlist (a collinear matching variable still counts in the distance); `_rmcoll` runs only for the bias-adjustment regressions. `biasadj =` takes TRUE/"bias" or a vector of its own variables (Python: a list) (rows with a missing one leave the sample). `if` = subset the frame before the call. Evidence: synth cases match-nnmatch, adv-match-nnmatch-a..c, adv-nnmatch-a/b (10/10 R and Python)).','Shift-Share, Matching & DiD',NULL,55);
INSERT INTO "ports" VALUES('psmatch2_stata','common.R','library','psmatch2','`psmatch2` v4.0.12 (Leuven & Sianesi propensity-score matching: probit/logit first stage, 1-to-k nearest neighbour / caliper / radius / kernel / local-linear matching, `_weight`, `_treated`, `_support`, `_pscore`, `r(att)`/`r(seatt)`). The pscore sample and design go through the library''s logit/probit pre-fit pipeline (`stata_perfect_pred`): `i.` covariates; a covariate that predicts treatment perfectly is dropped with its rows and psmatch2 then sets touse = e(sample), so those rows get missing `_pscore`; collinear covariates omitted. `touse =` is `if`. `outcome =` may be a vector (`outcome(y1 y2 y3)`): the sample is marked out on all outcomes, r(att)/r(seatt) are the LAST outcome''s and `by_outcome` holds r(att_<y>)/r(seatt_<y>); calling the port once per outcome is wrong whenever the outcomes have different missing rows. Evidence: synth cases match-psmatch2, match-psmatch2-a1..a6, adv-psmatch2-a/b/c/d (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,56);
INSERT INTO "ports" VALUES('psmatch2_walk_stata','common.R','library','psmatch2','Companion matching walker for `psmatch2_stata()` (`match-psmatch2`).','Shift-Share, Matching & DiD',NULL,57);
INSERT INTO "ports" VALUES('qreg_stata','common.R','library','qreg','Official Stata `qreg`: Barrodale-Roberts simplex point estimates, Stata''s `e(q_v) = y_(floor((N+1)*tau))` and `e(sum_rdev)` rule, Hall-Sheather fitted-density VCE (`version >= 13`) or Stata 12 residual-order-statistic sparsity VCE (`version <= 12`, I7). Takes factor terms (a collinear regressor → `o.` by _rmcoll''s in-order rule), `weight =` with fweights (aweights/pweights r(101)), `vce = ''robust''`, `subset =`, and posts rank, convcode, bwidth, sparsity, f_r, sum_w (no sparsity/f_r under vce(robust)). With factor regressors a level whose τ·n is an integer has a non-unique coefficient (Stata''s vertex is arbitrary; K6). Evidence: synth cases q-qreg, adv-q-qreg-a/b/c, adv-qreg-a (10/10 R and Python); Baten, Crayen, and Voth 2014; Banerjee et al. 2019.','Binary, Count & ML',NULL,58);
INSERT INTO "ports" VALUES('reclink_nysiis_stata','common.R','library','reclink nysiis','`reclink` v1.7 + `nysiis`: NYSIIS phonetic blocking and Winkler-adjusted bigram string similarity (`minscore`, `orblock`, `required`). Evidence: synth cases str-reclink-nysiis, adv-str-reclink-nysiis-a/b (10/10 R and Python).','Data & Varlist',NULL,59);
INSERT INTO "ports" VALUES('sgini_stata','common.R','library','sgini','`sgini` (Van Kerm Donaldson-Weymark S-Gini coefficient with parameter `v`, `fracrank` covariance formula). `weight =` with `wtype =` ''aweight'' (default), ''fweight'' or ''pweight'': r(N) is the sum of the weights under fweight; rows with a zero weight are dropped. Evidence: synth cases ineq-sgini, adv-ineq-sgini-a..c, adv-sgini-a (10/10 R and Python).','Resampling, Lasso & Indices',NULL,60);
INSERT INTO "ports" VALUES('spkde_stata','common.R','library','spkde spgrid','`spgrid` + `spkde` (Kondo kernel density estimation on a 2D spatial grid): quartic kernel with a fixed bandwidth only (`kernel(quartic) bandwidth(fbw)`, as in all four sp-spkde cases); `spkde_stata(df, var, xcoord, ycoord, xrange, yrange, xdim, fbw)` has no kernel or bandwidth-type argument, so `kernel(uniform|normal|negexp|triangular|epanechnikov)` and adaptive bandwidths must not be translated to it. Evidence: synth cases sp-spkde, sp-spkde-a1..a3 (10/10 R and Python).','Spatial & Time-Series',NULL,61);
INSERT INTO "ports" VALUES('stata_invsym','common.R','library','invsym syminv','Stata/Mata `invsym(A)` symmetric sweep generalized inverse (pivots in diagonal order, zeroing collinear rows/columns at `1e-13` relative tolerance; `_cons` swept first when placed first). Evidence: synth cases ols-rmcoll, post-test-*, fe-areg-core, ols-regress-core (10/10 R and Python).','Matrix, ML & Semantic Helpers',NULL,62);
INSERT INTO "ports" VALUES('stata_syminv','common.R','library','invsym syminv','Stata `syminv` / `invsym` matrix inversion helper (`stata_invsym`).','Matrix, ML & Semantic Helpers',NULL,63);
INSERT INTO "ports" VALUES('lincom_stata','common.R','library','lincom','Official Stata `lincom <exp> [, level(#) eform]`. Signature `lincom_stata(b, V, df_r, txt, level = 95, eform = FALSE)`: it takes the coefficient vector, V and `df_r`, not a fitted model; parses linear combinations of `_b[x]`/`x` and evaluates estimate, SE, `t`, `p`, `lb`, `ub` on the t(df_r) distribution. With `df_r = NULL` (or NA; logit, probit, poisson, any model without e(df_r)) it returns `z` instead of `t`, normal p/lb/ub and no `df`, as Stata''s r(z). Names: factor levels and interactions in any part order or without `c.` (`3.kk#x1`, `c.x1#3.kk`), omitted levels (`2.kk` → 2o.kk: estimate 0, se 0), base cells; after sureg `[y1]x1`, `[y1]_b[x1]`, and an unqualified name is the first equation''s. Evidence: synth cases post-lincom-regress, post-lincom-reghdfe, adv-post-lincom-a, adv-post-fvtest-a, adv-post-sureg-test-a (10/10 R and Python).','Post-Estimation',NULL,64);
INSERT INTO "ports" VALUES('stata_perfect_pred','common.R','library','logit probit _binperfect perfect_pred','Stata `_binperfect` perfect-prediction screen + `_rmcoll` collinearity pass for binary models (`logit`, `probit`): drops separated observations and omits separated/collinear columns (`o.`) in Stata''s order (H2). Evidence: synth cases bin-perfect-pred, post-predict-logit, post-predict-probit, post-nlcom-probit (10/10 R and Python). Takes continuous interaction terms (`c.v`, `c.a#c.b`, `c.a##c.b`): a product column is tested like any other (r(2000) "outcome = x1#x1 > .98 predicts data perfectly"; `co.x3#co.x3` when it fires the != 0 branch); an interaction with a factor element is refused (use `stata_perfect_pred_fv()`). Evidence: case adv-margins-inter-a.','Binary, Count & ML',NULL,65);
INSERT INTO "ports" VALUES('stata_perfect_pred_post','common.R','library','logit probit perfect_pred','Post-fit layout helper for `stata_perfect_pred()`: places kept estimates and `moptimize_invsym(-H)` into the full `e(b)`/`e(V)` with `b.` and `o.` zero rows.','Binary, Count & ML',NULL,66);
INSERT INTO "ports" VALUES('stata_rmcoll','common.R','library','_rmcoll rmcoll regress areg xtreg','Stata varlist expansion (`i.`, `ib#.`, `ib(last).`, `ibn.`, `c.`, `#`, `##`) and collinearity sweep: `_regress` max-diagonal pivot sweep on plain varlists (A2), `_rmcoll` sequential pass by `(term degree, varlist position, base-carrying cells last)` when any factor term or `absorb =` is present (A1); returns `names` (`b.`/`o.`/`co.` markers), `keep`, `X`, `rows`, `n`, `rank`. Evidence: synth case ols-rmcoll (33 calls, 10/10 R and Python) and 23 downstream cases. Names: factor elements first in a cell; `##` in Stata''s binary-counting order; explicit bases sticky across the varlist (r(198) on conflicting specs); bare variables inside `#` are factors (r(452) on a continuous one); `ib(#k).` supported (B8). `sequential = TRUE` is `_rmcoll`''s own rule (in order, 1e-9 of the uncentred diagonal) for commands that call `_rmcoll` (A3 table); `sequential = NULL` (default) is regress''s choice. Evidence: adv-rmcoll-a, adv-rmcoll-b (10/10 R and Python).','Data & Varlist',NULL,67);
INSERT INTO "ports" VALUES('stata_rng','common.R','library','set_seed runiform bsample bootstrap','Stata''s 64-bit Mersenne Twister (`mt64`) RNG state (`set seed #` -> `init_genrand64`), paired with `stata_runiform()`, `stata_invnorm_uniform()`, `stata_rnormal()`, `bsample_plain()`, `bsample_cluster()` (K6). Evidence: synth cases cov-bootstrap-1/2, cov-simulate-1, cov-ritest-1, cov-rwolf-1, cov-wyoung-1, cov-boottest-1, cov-did_multiplegt-1 (10/10 R and Python).','Resampling, Lasso & Indices',NULL,68);
INSERT INTO "ports" VALUES('stata_runiform','common.R','library','runiform rnormal bsample bootstrap','Stata `mt64` random-number / resampling helper in `stata_rng` (K6).','Resampling, Lasso & Indices',NULL,69);
INSERT INTO "ports" VALUES('stata_invnorm_uniform','common.R','library','runiform rnormal bsample bootstrap','Stata `mt64` random-number / resampling helper in `stata_rng` (K6).','Resampling, Lasso & Indices',NULL,70);
INSERT INTO "ports" VALUES('stata_rnormal','common.R','library','runiform rnormal bsample bootstrap','Stata `mt64` random-number / resampling helper in `stata_rng` (K6).','Resampling, Lasso & Indices',NULL,71);
INSERT INTO "ports" VALUES('bsample_plain','common.R','library','runiform rnormal bsample bootstrap','Stata `mt64` random-number / resampling helper in `stata_rng` (K6).','Resampling, Lasso & Indices',NULL,72);
INSERT INTO "ports" VALUES('bsample_cluster','common.R','library','runiform rnormal bsample bootstrap','Stata `mt64` random-number / resampling helper in `stata_rng` (K6).','Resampling, Lasso & Indices',NULL,73);
INSERT INTO "ports" VALUES('to_float32','common.R','library','replace generate float','IEEE 754 binary32 round-trip (`float` storage precision, D1, D2): the helper for every value Stata stores as `float` (there is no `stata_float`).','Matrix, ML & Semantic Helpers',NULL,74);
INSERT INTO "ports" VALUES('stata_bootstrap_cluster','common.R','library','bootstrap bsample','Clustered `bootstrap, reps(#) cluster(cl)` driver using `bsample_cluster()` on `stata_rng()`. A failed replication (est() returns NA or raises `stata_error`) is dropped: e(V) over the complete replications, `N_reps` their number, `N_misreps` the failures. A missing cluster value inside the estimation sample is r(459). String clusters are ordered by bytes (`method = ''radix''`; R''s locale collation puts "a" < "B" on a Mac, Stata "B" < "a"), which changes every resample. Evidence: synth cases cov-bootstrap-1, cov-bootstrap-2 (10/10 R and Python).','Resampling, Lasso & Indices',NULL,75);
INSERT INTO "ports" VALUES('stata_bootstrap','common.R','library','bootstrap bsample','Official Stata `bootstrap, reps(#)` driver using `bsample_plain()` on `stata_rng()`: posts `e(b)`, `e(b_bs)`, `e(V)` (sample covariance of replicates), `e(se)`, normal/percentile/BC confidence intervals. A failed replication (est() returns NA or raises `stata_error`) is dropped: e(V) over the complete replications, `N_reps` their number, `N_misreps` the failures. A missing cluster value inside the estimation sample is r(459). String clusters are ordered by bytes (`method = ''radix''`; R''s locale collation puts "a" < "B" on a Mac, Stata "B" < "a"), which changes every resample. The resampled rows are est()''s `esample`, so an r-class statistic run with `if` (`bootstrap r(mean): summarize y if c`) resamples only the rows where c holds. Evidence: synth cases cov-bootstrap-1, cov-bootstrap-2, adv-bootstrap-a (10/10 R and Python).','Resampling, Lasso & Indices',NULL,76);
INSERT INTO "ports" VALUES('stata_test','common.R','library','test','Official Stata `test`: Wald F or χ² test on linear constraint matrix `[R, r]` using `stata_invsym()` sequential constraint dropping (`r(drop)`, `r(dropped_i)`). Evidence: synth cases post-test-regress, post-test-areg, post-test-reghdfe, post-test-xtreg, post-test-ivreg2, post-test-ivreghdfe, post-test-constraints (10/10 R and Python).','Post-Estimation',NULL,77);
INSERT INTO "ports" VALUES('stata_test_expr','common.R','library','test','Expression parser for `stata_test()`: resolves `a = b = 0`, `_b[x]`, factor/interaction names in any part order (omitted and base levels) and `iv_constraints` into `[R, r]`. `stata_test_expr(fit, txt, accumulate = <previous result>)` for `test ..., accumulate` (Stata re-evaluates the whole set and may drop an EARLIER restriction). After sureg: `[y1]x1 = [y2]x1`, `test [y1]` (all but _cons), and an unqualified `test x1` means x1 in every equation. Evidence: 7 `post-test-*` synth cases, adv-post-test-acc-a, adv-post-fvtest-a, adv-post-sureg-test-a (10/10 R and Python)','Post-Estimation',NULL,78);
INSERT INTO "ports" VALUES('stata_constraints','common.R','library','test','Constraint parser helper for `stata_test()` (`stata_test_expr`).','Post-Estimation',NULL,79);
INSERT INTO "ports" VALUES('iv_constraints','common.R','library','test','Constraint parser helper for `stata_test()` (`stata_test_expr`).','Post-Estimation',NULL,80);
INSERT INTO "ports" VALUES('swindex_stata','common.R','library','swindex','`swindex` (Schwab et al. 2020; Anderson 2008 GLS inverse-covariance-weighted summary index with `normby()`, `flip()`, `displayw`). A singular component covariance (e.g. a duplicated component) uses `invsym()` after `editmissing(vx, 0)` (`stata_invsym`). r(198) for a component missing everywhere and (unless `nostd`) for a constant component or one perfectly collinear with normby(). With `if`, the ado `gsort`s the data, so compare by an id. Evidence: synth cases idx-swindex, adv-idx-swindex-a..c, adv-swindex-a (10/10 R and Python).','Resampling, Lasso & Indices',NULL,81);
INSERT INTO "ports" VALUES('synth_numlist','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,82);
INSERT INTO "ports" VALUES('synth_predictor','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,83);
INSERT INTO "ports" VALUES('synth_round3','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,84);
INSERT INTO "ports" VALUES('synth_pr_loqo','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,85);
INSERT INTO "ports" VALUES('synth_qp','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,86);
INSERT INTO "ports" VALUES('synth_qp_simplex','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,87);
INSERT INTO "ports" VALUES('synth_nm','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,88);
INSERT INTO "ports" VALUES('synth_ml_check','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,89);
INSERT INTO "ports" VALUES('synth_stata','common.R','library','synth','`synth` (Abadie, Diamond & Hainmueller synthetic control): predictor averaging (`synth_predictor`), interior-point QP (`synth_pr_loqo`) for unit weights W(V), Nelder-Mead (`synth_nm`) + `ml` BFGS (`synth_fit`) outer optimisation for V. synth.ado''s refusals are r(198) (`stata_error(198)`): a unit''s outcome missing in any period of mspeperiod/resultsperiod (resultsperiod defaults to every period, so a donor missing one post-treatment year is an error), an unbalanced panel, a predictor missing for all periods of a unit. A predictor constant across units runs (rc 0) with V, W, Y_synthetic and RMSPE all missing. Evidence: synth cases scm-synth, scm-synth-a1..a4, cov-synth-1, adv-synth-a (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,90);
INSERT INTO "ports" VALUES('synth_fit','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,91);
INSERT INTO "ports" VALUES('synth_runner_stata','common.R','library','synth_runner','`synth_runner` (Galiani & Quistorff placebo-in-space synthetic control wrapper over `synth_stata`: pre/post RMSPE ratios and exact permutation p-values). Evidence: synth case cov-synth-1 (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,92);
INSERT INTO "ports" VALUES('synth_control','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,93);
INSERT INTO "ports" VALUES('synth_keep','common.R','library','synth synth_runner','Companion QP / Nelder-Mead / predictor helper for `synth_stata()` (`scm-synth`, `cov-synth-1`).','Shift-Share, Matching & DiD',NULL,94);
INSERT INTO "ports" VALUES('tobit_stata','common.R','library','tobit','Official Stata `tobit` (left/right censoring `ll`/`ul`: a number, bare limits `''min''`/`''max''`, or NULL): `var(e.y)` variance parameterisation (or `/sigma` under `version < 15`), observed Hessian, `robust`/`vce`/`cluster`, `subset`, `weight` with `wtype` pweight/fweight/aweight (aweights are inverse-variance weights, H9), factor/interaction varlists, e(k)/e(k_autoCns) counting base and omitted columns. Evidence: synth cases lim-tobit, adv-lim-tobit-a/b, cov-tobit-1, adv-tobit-a..d (10/10 R and Python).','Binary, Count & ML',NULL,95);
INSERT INTO "ports" VALUES('x_gmm_stata','common.R','library','x_gmm x_gmm2','`x_gmm` / `x_gmm2` (Conley/Dube 2-step spatial GMM with identity first-step weight matrix). No optimiser: both GMM steps are closed form with Stata''s matrix `inv()`. An exactly singular design (a zero or collinear regressor, a zero or repeated instrument) is r(504) "matrix has missing values": the port checks x_gmm.ado''s pre-loop inverses, each on the rows its `mat accum` keeps, so it is raised before the r(2000) a missing value causes; merely ill-conditioned matrices are inverted, as Stata''s `inv()` refuses only an exact zero pivot (adv-x-gmm-b). Stata''s x_gmm.ado leaves `dis1..disD` and `zubar1..zubarK` in the data, so a second call without `cap drop dis* zubar*` is r(110) in Stata; the port creates no variables. On a level-shifted regressor (year, 100 + x) Stata''s own estimate carries rounding error above 1e-6 (x_gmm.ado inverts B''B): centre such regressors (adv-x-gmm-a is documented non-identified for this reason). Evidence: synth cases sp-x-gmm, sp-x-gmm-a1..a5, adv-x-gmm-b (10/10 R and Python).','Spatial & Time-Series',NULL,96);
INSERT INTO "ports" VALUES('x_ols_stata','common.R','library','x_ols x_ols2','`x_ols` / `x_ols2` (Conley 1999 rectangular product-Bartlett spatial kernel OLS VCE, computed in row blocks over distinct locations above 3,000 obs, I4; a negative variance stays in V; Stata posts no se for it). Solved by QR (ill-conditioned designs fit); with an EXACTLY collinear regressor Stata''s cov_dep is numerically meaningless, so drop the regressor first; `ereturn post` of an ill-conditioned cov_dep posts zeros in Stata, so read cov_dep directly. Evidence: synth cases sp-x-ols, sp-x-ols-a1..a6, adv-x-ols-a/b (10/10 R and Python); Nunn and Qian 2011, Alsan 2015.','Spatial & Time-Series',NULL,97);
INSERT INTO "ports" VALUES('xtabond2_stata','common.R','library','xtabond2','`xtabond2` (Roodman 2009), GPL-3. `xtabond2_stata(df, y, xvars, unit_id, time_id, gmm = list(list(vars, laglim = c(a, b), collapse = FALSE[, eq = ''both''|''diff''])), iv = list(list(vars, passthru = FALSE[, eq = ''both''|''diff''|''level''])), leveleq = FALSE, twostep = FALSE, robust = TRUE, small = FALSE, orth = FALSE, h = 3, artests = 2, subset = NULL)` (`eq` only with `leveleq = TRUE`); `xtabond2_gmm()` is the same interface. `leveleq = TRUE` is system GMM (xtabond2 WITHOUT `noleveleq`). Ported: difference and system GMM, collapse, one-step robust, two-step (Windmeijer-corrected under robust, V2 otherwise), small (F/F_p/df_r), orthogonal deviations (difference and system GMM), h(2)/h(3), AR tests and Sargan/Hansen, `if` via `subset` (the if restricts the equations; instruments use the whole panel: never cut the data first; `subset` needs the gmm=/iv= form). Refused (stop): one-step non-robust, h(1) in system GMM, gmm equation(level), negative lag limits, any gmm/iv suboption not listed above. Not ported: cluster(), weights, split, diff-in-Sargan, the extra-instrument lag search. A full set of period dummies is collinear once differenced and which one Stata drops is a rounding tie (A4: expect b on the dummies to differ; everything else matches); with far more instruments than groups the two-step V is defined only to rounding level. Evidence: synth cases pan-xtabond2, cov-xtabond2-1, adv-pan-xtabond2-a..o (10/10 R and Python; c and one small two-step draw of o documented as nonidentified).','IV & GMM',NULL,98);
INSERT INTO "ports" VALUES('xtabond2_gmm','common.R','library','xtabond2','`xtabond2` full specification interface behind `xtabond2_stata()` (same arguments; see its note): per-block gmm lag limits/collapse/eq, iv passthru/eq, system GMM (`leveleq`), orthogonal deviations, small, `subset`; refuses unported suboptions. Evidence: synth cases cov-xtabond2-1, adv-pan-xtabond2-a..o (10/10 R and Python).','IV & GMM',NULL,99);
INSERT INTO "ports" VALUES('x2_lag','common.R','library','xtabond2','Panel lag helper for `xtabond2_stata()` (`cov-xtabond2-1`).','IV & GMM',NULL,100);
INSERT INTO "ports" VALUES('reghdfe_stata','common.R','library','reghdfe','`reghdfe` 6.14.1 (reghdfe5): symmetric-Kaczmarz + CG partial-out (tol 1e-8) on unweighted-sd standardized variables, cyclic singleton drop (`keepsingletons` option), `estimate_dof()` bookkeeping (mobility groups, nested-in-cluster FEs in `df_a_nested`), iid/robust/multiway-cluster VCE with CGM inclusion-exclusion and PSD eigen-clamp on standardized V, `aweight`/`pweight`/`fweight`, `noconstant`, `if`, absorbed slopes `a#c.x` and `a##c.x`. Accepts character vectors `terms = c(''x1'', ''i.year'')`, `fes = c(''id'', ''year'', ''id#c.trend'')` or legacy spec lists. Evidence: synth cases cov-reghdfe-1/2/3, post-lincom-reghdfe, post-test-reghdfe, post-margins-reghdfe, post-predict-reghdfe (10/10 R and Python).','OLS & Fixed Effects',NULL,101);
INSERT INTO "ports" VALUES('reghdfe_test','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,102);
INSERT INTO "ports" VALUES('rh_vars','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,103);
INSERT INTO "ports" VALUES('rh_parse','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,104);
INSERT INTO "ports" VALUES('rh_omit_name','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,105);
INSERT INTO "ports" VALUES('rh_drop_singletons','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,106);
INSERT INTO "ports" VALUES('rh_demean','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,107);
INSERT INTO "ports" VALUES('rh_ncomp','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,108);
INSERT INTO "ports" VALUES('rh_df_a','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,109);
INSERT INTO "ports" VALUES('rh_margins_fit','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,110);
INSERT INTO "ports" VALUES('rh_fit','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,111);
INSERT INTO "ports" VALUES('rh_predict','common.R','library','predict reghdfe','`predict` after `rh_fit()` / `reghdfe` (`xb`, `xbd`, `d`, `residuals`, `dresiduals`, `stdp`). Evidence: synth case post-predict-reghdfe (10/10 R and Python).','Post-Estimation',NULL,112);
INSERT INTO "ports" VALUES('rh_vcov_cluster','common.R','library','reghdfe','Companion demeaning / singleton / DOF / `test` / `margins` / `predict` helper in the `reghdfe` module (`cov-reghdfe-1..3`, `post-*-reghdfe`).','OLS & Fixed Effects',NULL,113);
INSERT INTO "ports" VALUES('pdslasso_stata','common.R','library','pdslasso rlasso','`pdslasso` / `rlasso` (Ahrens, Hansen & Schaffer post-double-selection Lasso OLS with plug-in/xdep penalty loadings and FE partialling). `robust = TRUE` gives the command''s `robust`: heteroskedastic penalty loadings and ivreg2''s robust VCE (no small-sample factor). Without robust or cluster the loadings are homoskedastic and the VCE is iid with sigma^2 = RSS/N. Evidence: synth cases cov-rlasso-1, adv-pdslasso-b (10/10 R and Python).','Resampling, Lasso & Indices',NULL,114);
INSERT INTO "ports" VALUES('ivlasso_stata','common.R','library','ivlasso rlasso','`ivlasso` (Ahrens, Hansen & Schaffer post-regularization / post-double-selection IV with Lasso instrument/control selection and `weakiv` sup-score test). `robust = TRUE` gives the command''s `robust`: heteroskedastic penalty loadings and ivreg2''s robust VCE (no small-sample factor). Without robust or cluster the loadings are homoskedastic and the VCE is iid with sigma^2 = RSS/N. With fewer selected instruments than endogenous regressors, ivlasso''s `capture ivreg2` fails and it posts zero b and V (PDS column names: the regressors, with the constant''s slot named after the last one, e.g. `d x1 c5 c6 c7 c7`), zero CHS estimates, and missing e(N_clust), e(N_clust1), e(N_clust2); rlasso on an all-zero outcome then selects every penalized regressor (with `sqrt` and homoskedastic loadings Stata''s rlasso is r(3204) there). `ivlasso_stata()` reproduces both. Evidence: synth cases cov-rlasso-1, adv-ivlasso-a, adv-ivlasso-b (10/10 R and Python).','Resampling, Lasso & Indices',NULL,115);
INSERT INTO "ports" VALUES('stata_reg','common.R','library','regress reg','OLS (`regress y <rhs> [w] [if], [vce()] [noconstant] [beta]`): b, V, e(beta) and every e() scalar; plain and factor (`i.`, `c.`, `#`, `##`) varlists via `stata_rmcoll()`; pivoted QR solve; `iid`, `robust`, `cluster`, `hc2`, `hc3`; `aweight`/`pweight`/`fweight`; returns fields for `predict_regress()`. Not covered: `hascons`/`tsscons`, `vce(bootstrap/jackknife)`. Evidence: synth cases ols-regress-core, cov-regress-1/2/3, post-test-regress, fv-xi-regress, post-predict-regress/2 (10/10 R and Python); Alsan 2015 (101/105; 4 `rank`/`df_m` on a structurally singular clustered V, F2/K7). Speed: the collinearity sweep is lazy (seconds at 1,700 columns); the R solve is a pivoted LAPACK QR, which at 13,646 × 1,700 takes about a minute and much longer when BLAS threads are contended, so pin `OPENBLAS_NUM_THREADS`; above 400 columns Python uses an unpivoted Householder QR on the kept columns. rss < 1e-14 of tss is reported as 0 (F2); `e(sum_w)` on every fit; `ib(#k).` works (it crashed from the baseline until 2026-11-09: adv-ols-regress-c failed every draw). Evidence: adv-ols-regress-c, adv-ols-regress-d.','OLS & Fixed Effects',NULL,116);
INSERT INTO "ports" VALUES('stata_areg','common.R','library','areg','One-way absorbed OLS (`areg y <rhs> [w] [if], absorb(a) [vce()]`): within transform without a dummy block, pivoted QR solve; b, V (`_cons` row included) and every e() scalar (incl. `ll`, `ll_0`, `F_absorb`, `r2_c`, clustered `rank`/`df_m`); `aweight`/`pweight`/`fweight`; `version < 11` switches omission rule (A1, A2) and scalar set; returns fields for `areg_predict()`. Not covered: multi-way absorb (use `reghdfe_stata`). e(rank) as Stata counts it under iid/robust (columns invsym keeps in V) and cluster (pivot below 1e-9 of V''s largest diagonal); exact-fit rule (rss < 1e-14 tss reported as 0); `ibn.`, `ib(last).`, `ib(freq).`, `ib(#k).` accepted (F4). Speed: repeated calls on one design and sample (a loop over outcomes) reuse the expansion, the sweep and both QRs; at 35,141 rows × 860 dummies the first call takes ~20 s (two dense pivoted QRs; pin `OPENBLAS_NUM_THREADS`) and each repeat ~3 s in R and ~2 s in Python, bit-identical. A clustered call stays expensive (full invsym of the slope block for F). Evidence: synth cases fe-areg-core, cov-areg-1, post-test-areg, post-predict-areg, adv-areg-b, adv-areg-d, adv-fe-areg-d (10/10 R and Python); Nunn and Qian 2011 (79 of 95 `xi: areg` records exact under `version 10.1`; the rest are exactly tied groups, A4/K1, not port errors).','OLS & Fixed Effects',NULL,117);
INSERT INTO "ports" VALUES('stata_xi','common.R','library','xi','`xi` / `xi:` expansion: returns `list(df, varlist)` with `_I*` dummies built over the whole in-memory dataset (B2) and the expanded varlist in `xi`''s order; `i.a`, `i.a*x`, `i.a|x`, `i.a*i.b`; `omit`/`noomit`; 9-char main stubs, `max(3, 6 - digits)` interaction stubs, `a`/`b`/`c` stub collisions, and rank coding for strings/negative/non-integer values (B3). Evidence: synth cases data-xi-1, fv-xi-regress (10/10 R and Python); Nunn and Qian 2011 (every `_I*` name in 109 records, including stub collisions and a repeated `i.year`).','Data & Varlist',NULL,118);
INSERT INTO "ports" VALUES('stata_unab','common.R','library','unab','Stata varlist expansion over columns in dataset order: `stub*`, `?`, `~`, `a-b` ranges, unique prefix abbreviations (`r(111)` on ambiguity or miss, B6, B7). Evidence: synth cases data-xi-1, fv-xi-regress; Alsan 2015.','Data & Varlist',NULL,119);
INSERT INTO "ports" VALUES('stata_merge','common.R','library','merge','Official Stata `merge` (`1:1`, `m:1`, `1:m`, `m:m`, `1:1 _n`): byte-exact string and `NA` key matching, `keep()`, `assert()`, `keepusing()`, `update`, `replace`, `nolabel`, `nogen`, `_merge` 1..5 codes, and Stata error codes (`merge_capture` returns `_rc` + data). Row order: sorted by the key, rows with a master observation first (missing numeric keys last, `""` first), then using-only rows in key order; within one key Stata''s order is not determined. r(459) leaves the master sorted by the key (`merge_capture` returns it); an existing `_merge` r(110); `key = ''_n''` is `merge 1:1 _n` (`m:1 _n` r(198)). Evidence: synth cases cov-merge-1..8, adv-merge-a (10/10 R and Python).','Data & Varlist',NULL,120);
INSERT INTO "ports" VALUES('merge_capture','common.R','library','merge','`capture merge` wrapper returning `list(df, rc)` on Stata merge errors (`cov-merge-1..8`).','Data & Varlist',NULL,121);
INSERT INTO "ports" VALUES('stata_append','common.R','library','append','Official Stata `append`: stacks datasets with type widening, `keep()`, `generate()`, `nolabel`, `nonotes`. `gen =` is ported (0 for the master, k for the k-th file); an existing name r(110); with `gen` and an EMPTY using file r(198) ("observation numbers out of range"; without gen() an empty file appends nothing); `keep()` naming a variable absent from a using file is r(111) after the earlier files have been appended. Evidence: synth case cov-append-1 (10/10 R and Python).','Data & Varlist',NULL,122);
INSERT INTO "ports" VALUES('stata_joinby','common.R','library','joinby','Official Stata `joinby`: pairwise Cartesian join within key groups, `unmatched(none|both|master|using)`, `update`/`replace`, `_merge` column. Row order: the master''s (each master row with its matches; master-only rows in place under `unmatched(master|both)`), using-only rows last; the order among one master row''s matches and among the using-only rows is not determined in Stata (compare sorted, or waive under K5). A key absent from either file r(111); an existing `_merge` r(110). Evidence: synth cases cov-joinby-1, adv-joinby-a (10/10 R and Python).','Data & Varlist',NULL,123);
INSERT INTO "ports" VALUES('st_gt','common.R','library','if replace generate keep drop','Stata `x > c` comparison treating missing (`NA`) as `+Inf` (`TRUE` when `x` is missing, C1).','Matrix, ML & Semantic Helpers',NULL,124);
INSERT INTO "ports" VALUES('st_ge','common.R','library','if replace generate keep drop','Stata `x >= c` comparison treating missing (`NA`) as `+Inf` (`TRUE` when `x` is missing, C1).','Matrix, ML & Semantic Helpers',NULL,125);
INSERT INTO "ports" VALUES('st_lt','common.R','library','if replace generate keep drop','Stata `x < c` comparison (`FALSE` when `x` is missing, C1).','Matrix, ML & Semantic Helpers',NULL,126);
INSERT INTO "ports" VALUES('st_le','common.R','library','if replace generate keep drop','Stata `x <= c` comparison (`FALSE` when `x` is missing, C1).','Matrix, ML & Semantic Helpers',NULL,127);
INSERT INTO "ports" VALUES('st_eq','common.R','library','if replace generate keep drop','Stata `a == b` comparison where `. == .` is `TRUE` and missing vs non-missing is `FALSE` (C1).','Matrix, ML & Semantic Helpers',NULL,128);
INSERT INTO "ports" VALUES('st_neq','common.R','library','if replace generate keep drop','Stata `a != b` / `a ~= b` comparison (`!st_eq(a, b)`, C1).','Matrix, ML & Semantic Helpers',NULL,129);
INSERT INTO "ports" VALUES('st_inrange','common.R','library','inrange','Stata `inrange(x, a, b)` (`FALSE` when `x` is missing, C1).','Matrix, ML & Semantic Helpers',NULL,130);
INSERT INTO "ports" VALUES('st_cond','common.R','library','cond','Stata `cond(c, a, b)` where a missing condition `c` is `TRUE` and takes branch `a` (C1, C2).','Matrix, ML & Semantic Helpers',NULL,131);
INSERT INTO "ports" VALUES('rbind_fill','common.R','library','replace generate','Stata expression / data helper in `stata_util` (`common.R` and `common.py`).','Data & Varlist',NULL,132);
INSERT INTO "ports" VALUES('stata_if_flag','common.R','library','if keep drop count','Stata `if flag` on a bare numeric variable: `is.na(v) | v != 0` (missing is nonzero/TRUE, C2).','Matrix, ML & Semantic Helpers',NULL,133);
INSERT INTO "ports" VALUES('st_div','common.R','library','generate replace','Stata division `a / b` returning `NA` on division by zero or overflow (C3).','Matrix, ML & Semantic Helpers',NULL,134);
INSERT INTO "ports" VALUES('st_log','common.R','library','generate replace','Stata `ln(x)` / `log(x)` returning `NA` for `x <= 0` (C3).','Matrix, ML & Semantic Helpers',NULL,135);
INSERT INTO "ports" VALUES('st_sqrt','common.R','library','generate replace','Stata `sqrt(x)` returning `NA` for `x < 0` (C3).','Matrix, ML & Semantic Helpers',NULL,136);
INSERT INTO "ports" VALUES('st_mdy','common.R','library','mdy date','Stata `mdy(m, d, y)` date: days since `1960-01-01` (D6).','Matrix, ML & Semantic Helpers',NULL,137);
INSERT INTO "ports" VALUES('st_td','common.R','library','td date','Stata `td(ddmonyyyy)` date literal: days since `1960-01-01` (D6).','Matrix, ML & Semantic Helpers',NULL,138);
INSERT INTO "ports" VALUES('st_trim','common.R','library','trim strtrim','Stata `trim(s)` / `strtrim(s)`: removes leading and trailing SPACES only (a tab stays; R''s `trimws()` and Python''s `strip()` default to all whitespace), keeping `NA` as `NA`. Evidence: cases cov-replace-1, adv-strfun-a (10/10 R and Python).','Matrix, ML & Semantic Helpers',NULL,139);
INSERT INTO "ports" VALUES('st_substr','common.R','library','substr','Stata `substr(s, n1, n2)`: counts BYTES (`usubstr()` counts characters); a negative n1 counts from the end; n2 = `.` (NA) runs to the end; n1 = 0, a start outside the string or n2 ≤ 0 give `""`; `NA` gives `""`. Evidence: cases cov-replace-1, adv-strfun-a (10/10 R and Python).','Matrix, ML & Semantic Helpers',NULL,140);
INSERT INTO "ports" VALUES('st_strlen','common.R','library','strlen length','Stata `strlen(s)` / `length(s)` counting UTF-8 bytes with `NA -> 0` (`cov-replace-1`).','Matrix, ML & Semantic Helpers',NULL,141);
INSERT INTO "ports" VALUES('st_by_fill_first','common.R','library','replace generate','Stata expression / data helper in `stata_util` (`common.R` and `common.py`).','Data & Varlist',NULL,142);
INSERT INTO "ports" VALUES('st_locf','common.R','library','replace','Chained `replace x = x[_n-1] if x >= .` forward fill along current row order (E14).','Matrix, ML & Semantic Helpers',NULL,143);
INSERT INTO "ports" VALUES('stata_sort','common.R','library','sort gsort bysort','Deterministic Stata sort: strings by byte value (`""` first), numerics ascending with missing last (C5, E3).','Data & Varlist',NULL,144);
INSERT INTO "ports" VALUES('xtile_stata','common.R','library','xtile','Official Stata `xtile new = x [if], nq(#)`: integer-arithmetic `N*j/nq` cutpoints and `1 + #{cuts < x}` bin labels (E11). Weights `w =`, `wtype =` (''aw''/''fw''/''pw''; zero/missing weights leave; cumulative-weight cutpoints at W·j/nq), `cutpoints =` (every non-missing value of the variable, duplicates kept, ignoring the if); nq() > N + 1 on the sample r(198); a string x r(109). Evidence: synth cases cov-xtile-1, cov-xtile-2, adv-xtile-a (10/10 R and Python).','Data & Varlist',NULL,145);
INSERT INTO "ports" VALUES('pctile_stata','common.R','library','pctile _pctile','Official Stata `pctile new = x [if], nq(#)`: writes `nq - 1` integer-arithmetic quantile cutpoints into rows `1..nq-1`. Weights `w =`, `wtype =` as `xtile_stata()`; nq() > _N + 1 on the WHOLE dataset r(198); a string x r(109). Evidence: synth case cov-pctile-1 (10/10 R and Python).','Data & Varlist',NULL,146);
INSERT INTO "ports" VALUES('summarize_stata','common.R','library','summarize sum su','Official Stata `summarize` / `summarize, detail` (`r(N)`, `r(sum_w)`, `r(sum)`, `r(mean)`, `r(Var)`, `r(sd)`, `r(min)`, `r(max)`, `r(skewness)`, `r(kurtosis)`, `r(p1)`..`r(p99)`) with `wt = ''aw''`/`''fw''`/`''iw''` (`pweight` r(101)). iweights (`wt = ''iw''`) only without `detail` (r(101) with it): r(N) counts rows with a non-zero weight, r(sum_w) = W with negative weights kept, r(Var) = ss/(W−1) can be negative and then r(sd) is missing. Evidence: synth cases cov-summarize-detail, adv-xtile-a (10/10 R and Python).','Data & Varlist',NULL,147);
INSERT INTO "ports" VALUES('center_stata','common.R','library','center egen','`center, standardize` / `egen std()` on a subsample using `N - 1` SD (E12).','Data & Varlist',NULL,148);
INSERT INTO "ports" VALUES('tssmooth_ma','common.R','library','tssmooth','Stata `tssmooth ma, window(l c f)` within-panel moving average with values looked up by (panel, time value), so a time gap shortens the window; missing values get weight 0 (E13). `tssmooth_ma(x, id, tt, l, current = 0, f = 0)`. Evidence: case adv-util-a (10/10 R and Python).','Spatial & Time-Series',NULL,149);
INSERT INTO "ports" VALUES('pca_score_stata','common.R','library','pca predict','Stata `pca <vars>` + `predict score` on complete cases with correlation scaling (I9).','Resampling, Lasso & Indices',NULL,150);
INSERT INTO "ports" VALUES('bcskew0_stata','common.R','library','bcskew0','Stata `bcskew0 new = x`: Box-Cox zero-skewness transform by finite-difference NR from `L = 1` (`delta = 0.01`, `zero = 0.001`). Store the result as double when scoring against a gate reference (made under `set type double`): stored as float, Alsan''s `bp_N` matches only to 6.3e-7. Evidence: Alsan 2015 (7/7).','Data & Varlist',NULL,151);
INSERT INTO "ports" VALUES('stata_collapse','common.R','library','collapse gcollapse','Official Stata `collapse` and `gcollapse`: `(mean)`, `(sum)`, `(rawsum)`, `(count)`, `(min)`, `(max)`, `(sd)`, `(semean)`, `(sebinomial)`, `(sepoisson)`, `(median)`, `(p1)`..`(p99)`, `(iqr)`, `(first)`, `(last)`, `(firstnm)`, `(lastnm)`, `(percent)`, gcollapse `(skewness)`/`(kurtosis)` with `by()`, `aweight`/`fweight`/`pweight`/`iweight`, `cw`, dataset-order wildcards and C-collation group sort (C5, E8, E9, L3). Weights: iweights keep negative rows (only zero/missing leave); a/f/pweights with a negative weight r(402), non-integer fweights r(401). (sd) under f/iweights is √(ss/(W−1)) (missing at W = 1 or when negative; 0 for a one-row group with W < 1 and no spread); (semean) under fweights sd/√W; (percent) = 100 × the group''s (weighted) non-missing count over the file''s; (sebinomial) √(p(1−p)/n) for 0/1 data, (sepoisson) √(mean/n) (missing if any value is negative), n = W under fweights, both r(135) under a/p/iweights; sd/semean under pweights and semean under iweights r(135); no observations r(2000). Strings: only (first)/(last)/(firstnm)/(lastnm) (r(109) otherwise; gcollapse refuses any string, r(7)); `cw` with a string source empties the sample (r(2000)). A result named twice or equal to a by() variable r(198). gcollapse: one-row groups have missing sd/semean whatever the weight; (skewness)/(kurtosis) are plain-double left-to-right sums, which the port reproduces (R''s long-double `sum()` and numpy''s pairwise `np.sum` do not). Evidence: synth cases cov-collapse-1, cov-gcollapse-1, adv-collapse-a/b/c (10/10 R and Python).','Data & Varlist',NULL,152);
INSERT INTO "ports" VALUES('stata_reshape_long','common.R','library','reshape reshape_long','Official Stata `reshape long`: stubs, `@` position, string `j` (`string`), byte-order `(i, j)` sort with `""` first and numeric missing last (C5). Refusals: non-unique i() r(9) (two missing i() values count); a string/numeric stub mix r(198); a stub or j that already exists r(110). Without `string`, a numeric suffix is read as a number and the canonical name is looked up: with x01 x02 x10, j takes 1, 2, 10 but only x10 is found (x at j = 1, 2 is missing; x01/x02 stay as ordinary variables); with `string = TRUE` the suffixes stay "01", "02", "10". Evidence: synth cases cov-reshape-1, cov-reshape-2 (10/10 R and Python).','Data & Varlist',NULL,153);
INSERT INTO "ports" VALUES('stata_reshape_wide','common.R','library','reshape reshape_wide','Official Stata `reshape wide`: pivots `j` levels in ascending/byte order into `<stub><j>` columns, preserving `i` sort order. Refusals: missing j r(498); a negative or fractional numeric j r(198) (invalid name); (i, j) not unique r(9); a variable not constant within i() r(9); a new wide name that already exists r(110). Evidence: synth cases cov-reshape-1, cov-reshape-2 (10/10 R and Python).','Data & Varlist',NULL,154);
INSERT INTO "ports" VALUES('egen_key','common.R','library','egen bysort','Builds Stata `egen ..., by()` group key where numeric `.` and `""` are distinct groups and strings compare byte-for-byte (`cov-egen-1..4`, E10).','Data & Varlist',NULL,155);
INSERT INTO "ports" VALUES('egen_rank','common.R','library','egen','`egen rank()`: within-group average-tie ranks (`cov-egen-1`).','Data & Varlist',NULL,156);
INSERT INTO "ports" VALUES('egen_total','common.R','library','egen','`egen total()` / `egen sum()`: group sum treating missing as 0 (all-missing group -> 0, E9). `missing = TRUE` (`egen total(), missing`) gives missing for an all-missing group instead of 0. Evidence: synth case cov-egen-1 (10/10 R and Python).','Data & Varlist',NULL,157);
INSERT INTO "ports" VALUES('egen_max','common.R','library','egen','`egen max()`: group max ignoring missing (all-missing group -> missing, E9). Evidence: synth case cov-egen-1 (10/10 R and Python).','Data & Varlist',NULL,158);
INSERT INTO "ports" VALUES('egen_mean','common.R','library','egen','`egen mean()`: group mean ignoring missing (all-missing group -> missing, E9). Evidence: synth case cov-egen-1 (10/10 R and Python).','Data & Varlist',NULL,159);
INSERT INTO "ports" VALUES('egen_min','common.R','library','egen','`egen min()`: group min ignoring missing (all-missing group -> missing, E9).','Data & Varlist',NULL,160);
INSERT INTO "ports" VALUES('egen_count','common.R','library','egen','`egen count()`: group count of non-missing observations (E9).','Data & Varlist',NULL,161);
INSERT INTO "ports" VALUES('egen_if','common.R','library','egen','`egen f = fun(x) if cond, by(key)`: computes `fun` on `cond` rows only and leaves non-`cond` rows missing (E10).','Data & Varlist',NULL,162);
INSERT INTO "ports" VALUES('egen_rowmax','common.R','library','egen rowmax','`egen rowmax()`: row maximum ignoring missing (`NA` only if all inputs are missing, C4).','Data & Varlist',NULL,163);
INSERT INTO "ports" VALUES('egen_rowmean','common.R','library','egen rowmean','`egen rowmean()`: row mean ignoring missing (`NA` only if all inputs are missing, C4).','Data & Varlist',NULL,164);
INSERT INTO "ports" VALUES('egen_pctile','common.R','library','egen pctile','`egen pctile(), p(#) [by()]`: Hyndman-Fan type-2 percentile per group (`cov-egen-1`).','Data & Varlist',NULL,165);
INSERT INTO "ports" VALUES('egen_rowtotal','common.R','library','egen rowtotal','`egen rowtotal() [, missing]`: row sum treating missing as 0 (or `NA` on all-missing row when `missing = TRUE`). Evidence: synth case cov-egen-1 (10/10 R and Python).','Data & Varlist',NULL,166);
INSERT INTO "ports" VALUES('egen_cut','common.R','library','egen','`egen cut(), at(<numlist>) [icodes]`: 14-char decimal numlist rounding and left-closed intervals (`cov-egen-2`).','Data & Varlist',NULL,167);
INSERT INTO "ports" VALUES('egen_pc','common.R','library','egen','`egen pc() [, prop by()]`: group percentage or proportion (`cov-egen-3`).','Data & Varlist',NULL,168);
INSERT INTO "ports" VALUES('egen_group_label','common.R','library','egen','`egen group(), label [missing]`: 1..K group codes in Stata sort order with `%18.0g`/value-label text (`cov-egen-3`). With `missing = TRUE`, `group(), label missing` writes `""`/`.` for the missing keys'' labels.','Data & Varlist',NULL,169);
INSERT INTO "ports" VALUES('egen_cut_group','common.R','library','egen','`egen cut(), group(#)`: quantile-group cutpoints with `icodes` (`cov-egen-3`).','Data & Varlist',NULL,170);
INSERT INTO "ports" VALUES('egen_wtmean','common.R','library','egen egenmore wtmean','`egen wtmean(), weight(w) by()` (`egenmore`): weighted group mean (`cov-egen-4`).','Data & Varlist',NULL,171);
INSERT INTO "ports" VALUES('egen_mode_max','common.R','library','egen','`egen mode(), maxmode by()`: within-group mode picking the largest value on ties (`cov-egen-4`). Only the maxmode form: a plain `mode()` (missing on ties), minmode or nummode() is `egen_mode()`.','Data & Varlist',NULL,172);
INSERT INTO "ports" VALUES('gegen_key','common.R','library','gegen gtools','Companion `gegen` helper (`cov-gegen-1`).','Data & Varlist',NULL,173);
INSERT INTO "ports" VALUES('gegen_group','common.R','library','gegen gtools','`gegen group() [, missing]`: gtools group codes 1..K (without `missing`, any missing key leaves the row missing, `cov-gegen-1`).','Data & Varlist',NULL,174);
INSERT INTO "ports" VALUES('gegen_mean_w','common.R','library','gegen gtools','`gegen mean() [w], by()`: gtools weighted group mean with `r(401)`/`r(402)` weight validation and missing result on zero-weight rows (`cov-gegen-1`).','Data & Varlist',NULL,175);
INSERT INTO "ports" VALUES('st_upper','common.R','library','expand','Companion helper for `stata_expand()` (`cov-expand-1`).','Data & Varlist',NULL,176);
INSERT INTO "ports" VALUES('stata_expand','common.R','library','expand','Official Stata `expand [=]exp [, generate(newvar)]`: truncates `exp` toward zero, leaves `exp <= 1` or missing as 1 copy, appends duplicates with `newvar = 0/1`. An existing `gen` name r(110). Evidence: synth case cov-expand-1 (10/10 R and Python).','Data & Varlist',NULL,177);
INSERT INTO "ports" VALUES('stata_fillin','common.R','library','fillin','Official Stata `fillin <varlist>`: full Cartesian product of observed values in Stata sort order with `_fillin` 0/1 indicator. Evidence: synth case cov-fillin-1 (10/10 R and Python).','Data & Varlist',NULL,178);
INSERT INTO "ports" VALUES('stata_ts_sort','common.R','library','tsfill tsset xtset','Panel/time sort helper for `stata_tsfill()` (`cov-tsfill-1`).','Data & Varlist',NULL,179);
INSERT INTO "ports" VALUES('stata_tsfill','common.R','library','tsfill','Official Stata `tsfill [, full]`: fills gaps in `tsset`/`xtset` time series or panels. tsset/tsfill refusals: a fractional time or a time repeated within a panel r(451); a string panel variable r(109). Evidence: synth case cov-tsfill-1 (10/10 R and Python).','Data & Varlist',NULL,180);
INSERT INTO "ports" VALUES('stata_duplicates_tag','common.R','library','duplicates','Official Stata `duplicates tag [varlist], gen(newvar)`: tags each row with `group_count - 1`. An existing gen() name r(110); a numeric `cond` is a bare `if v` (C2). Evidence: synth case cov-duplicates-1 (10/10 R and Python).','Data & Varlist',NULL,181);
INSERT INTO "ports" VALUES('stata_duplicates_drop','common.R','library','duplicates','Official Stata `duplicates drop [varlist] [, force]`: keeps first occurrence of each key tuple. Evidence: synth case cov-duplicates-1 (10/10 R and Python).','Data & Varlist',NULL,182);
INSERT INTO "ports" VALUES('st_strip_ignore','common.R','library','destring tostring','Companion helper for `st_destring_*()` and `st_tostring()` (`cov-destring-1`).','Data & Varlist',NULL,183);
INSERT INTO "ports" VALUES('st_parse_num','common.R','library','destring tostring','Companion helper for `st_destring_*()` and `st_tostring()` (`cov-destring-1`).','Data & Varlist',NULL,184);
INSERT INTO "ports" VALUES('st_destring_values','common.R','library','destring tostring','Companion helper for `st_destring_*()` and `st_tostring()` (`cov-destring-1`).','Data & Varlist',NULL,185);
INSERT INTO "ports" VALUES('st_destring_replace','common.R','library','destring','Official Stata `destring ..., replace [force ignore() percent float]`. `percent = TRUE` removes every `%` and divides every converted value by 100 (also values without a `%`: "100" → 1); `dpcomma = TRUE` reads `,` as the decimal point, and a `.` is then nonnumeric unless `ignore = ''.''`. Evidence: synth case cov-destring-1 (10/10 R and Python).','Data & Varlist',NULL,186);
INSERT INTO "ports" VALUES('st_destring_gen','common.R','library','destring','Official Stata `destring ..., generate() [force ignore() percent float]`. An existing gen() name r(110). `percent = TRUE` removes every `%` and divides every converted value by 100 (also values without a `%`: "100" → 1); `dpcomma = TRUE` reads `,` as the decimal point, and a `.` is then nonnumeric unless `ignore = ''.''`. Evidence: synth case cov-destring-1 (10/10 R and Python).','Data & Varlist',NULL,187);
INSERT INTO "ports" VALUES('st_destring_all','common.R','library','destring tostring','Companion helper for `st_destring_*()` and `st_tostring()` (`cov-destring-1`).','Data & Varlist',NULL,188);
INSERT INTO "ports" VALUES('st_destring_type','common.R','library','destring tostring','Companion helper for `st_destring_*()` and `st_tostring()` (`cov-destring-1`).','Data & Varlist',NULL,189);
INSERT INTO "ports" VALUES('st_tostring','common.R','library','tostring','Official Stata `tostring ..., replace|gen() [format() force usedisplayformat]`. Stata''s %g, not C''s (D9): default `fmt = ''%12.0g''`; `string(x)` is `st_tostring(x, ''%9.0g'')`. Evidence: synth case cov-destring-1 (10/10 R and Python).','Data & Varlist',NULL,190);
INSERT INTO "ports" VALUES('st_varlist','common.R','library','destring tostring','Companion helper for `st_destring_*()` and `st_tostring()` (`cov-destring-1`).','Data & Varlist',NULL,191);
INSERT INTO "ports" VALUES('st_label_define','common.R','library','encode label','Value-label helper for `st_encode()` (`cov-encode-1`).','Data & Varlist',NULL,192);
INSERT INTO "ports" VALUES('st_encode','common.R','library','encode','Official Stata `encode var, gen(new) [label() noextend]`: assigns 1..K in byte (C collation) order and extends existing value labels (E3). Evidence: synth case cov-encode-1 (10/10 R and Python).','Data & Varlist',NULL,193);
INSERT INTO "ports" VALUES('st_encode_type','common.R','library','encode label','Value-label helper for `st_encode()` (`cov-encode-1`).','Data & Varlist',NULL,194);
INSERT INTO "ports" VALUES('rset','common.R','library','recode','Rule builder helper for `st_recode()` (`cov-recode-1`).','Data & Varlist',NULL,195);
INSERT INTO "ports" VALUES('rrange','common.R','library','recode','Rule builder helper for `st_recode()` (`cov-recode-1`).','Data & Varlist',NULL,196);
INSERT INTO "ports" VALUES('st_sel','common.R','library','recode','Rule builder helper for `st_recode()` (`cov-recode-1`).','Data & Varlist',NULL,197);
INSERT INTO "ports" VALUES('st_recode','common.R','library','recode','Official Stata `recode var (rule) ...`: left-to-right first-match recoding (`min`/`max`, `nonmissing`, `missing`, `else`) in place or via `st_recode_gen()`. A string variable is r(108); a numeric `touse` is a bare `if v` (C2). Evidence: synth case cov-recode-1 (10/10 R and Python).','Data & Varlist',NULL,198);
INSERT INTO "ports" VALUES('st_recode_gen','common.R','library','recode','Rule builder helper for `st_recode()` (`cov-recode-1`).','Data & Varlist',NULL,199);
INSERT INTO "ports" VALUES('boottest_weights','common.R','library','boottest','Companion wild-bootstrap helper in the `boottest` module (`cov-boottest-1`).','Resampling, Lasso & Indices',NULL,200);
INSERT INTO "ports" VALUES('boottest_enumerate','common.R','library','boottest','Companion wild-bootstrap helper in the `boottest` module (`cov-boottest-1`).','Resampling, Lasso & Indices',NULL,201);
INSERT INTO "ports" VALUES('stata_rangen','common.R','library','boottest','Companion wild-bootstrap helper in the `boottest` module (`cov-boottest-1`).','Resampling, Lasso & Indices',NULL,202);
INSERT INTO "ports" VALUES('boottest_search','common.R','library','boottest','Companion wild-bootstrap helper in the `boottest` module (`cov-boottest-1`).','Resampling, Lasso & Indices',NULL,203);
INSERT INTO "ports" VALUES('boottest_ols','common.R','library','boottest','`boottest` (Roodman et al. 2019 fast wild cluster bootstrap after OLS/FE): Rademacher/Webb/Mammen/normal weights (`boottest_weights`, exact enumeration under `boottest_enumerate` or mt64 draws), WRE/WCR t-stat, p-value and inverted CI (`boottest_ci`). Builds regress''s design (factor terms; collinear regressors left out). Pass `vce = ''robust''` when the regression was `regress, robust` and boottest supplies `cluster()`: a missing cluster id then makes boottest post nothing. After `areg`, `reghdfe` (one absorbed set) or `xtreg, fe`: `absorb = ''g'', absorb_cmd = ''areg''|''reghdfe''|''xtreg''`, nested in the bootstrap clusters or not; after reghdfe with two absorbed sets boottest posts nothing. Rademacher weights with ≤ ~13 clusters cannot be matched on the last replication (K10): use ≥ 24 clusters or Webb weights in fixtures. Evidence: synth cases cov-boottest-1, adv-boottest-a/b/c (10/10 R and Python).','Resampling, Lasso & Indices',NULL,204);
INSERT INTO "ports" VALUES('boottest_ci','common.R','library','boottest','Companion wild-bootstrap helper in the `boottest` module (`cov-boottest-1`).','Resampling, Lasso & Indices',NULL,205);
INSERT INTO "ports" VALUES('ritest_permute','common.R','library','ritest','Companion permutation / 2SLS helper for `ritest_stata()` (`cov-ritest-1`).','Resampling, Lasso & Indices',NULL,206);
INSERT INTO "ports" VALUES('ivreg2_2sls','common.R','library','ritest','Companion permutation / 2SLS helper for `ritest_stata()` (`cov-ritest-1`).','Resampling, Lasso & Indices',NULL,207);
INSERT INTO "ports" VALUES('ritest_stata','common.R','library','ritest','`ritest` (Heß 2017 randomization inference): reproduces Stata''s `ritest` permutation draws on the mt64 stream (`ritest_permute`, strata/cluster support) for OLS and 2SLS (`ivreg2_2sls`). `touse =` reproduces the command''s `if`: rows outside become stratum 0 / cluster 0 (they still consume a uniform each) and `est` must apply the same restriction. `side =` ''two''/''left''/''right'' and `strict =`; the default event is |T| ≥ |T(obs)| − eps. Returns r(N_reps), r(N_strata), r(N_clust). The statistics are stored as float (ritest''s postfile): r(b) is float(b_obs) and the event is evaluated on float T*. Evidence: synth cases cov-ritest-1, adv-ritest-a).','Resampling, Lasso & Indices',NULL,208);
INSERT INTO "ports" VALUES('rwolf_stata','common.R','library','rwolf rwolf2','`rwolf` (Clarke, Romano & Wolf stepdown multiple-hypothesis testing p-values on Stata''s mt64 `bsample` stream). The per-hypothesis `regress` omits collinear controls and controls constant in a bootstrap resample (an omitted indepvar has a missing t), solved by QR; `i.` controls accepted. `vce_cluster =` / `cluster =` reproduce `vce(cluster c)` and `cluster(c)`: the resample is `bsample, cluster(c) idcluster(new)` and the replicate is clustered on the new copy ids; rows with a missing cluster id are one more cluster (K6). Evidence: synth cases cov-rwolf-1, adv-rwolf-a/b (10/10 R and Python).','Resampling, Lasso & Indices',NULL,209);
INSERT INTO "ports" VALUES('wyoung_stata','common.R','library','wyoung','`wyoung` (Jones, Molitor & Reif Westfall-Young free step-down resampled p-values on Stata''s mt64 `bsample` stream, familyp and subgroup support). The per-hypothesis `regress` omits collinear controls and controls constant in a bootstrap resample (an omitted indepvar has a missing t), solved by QR; `i.` controls accepted. `vce_cluster =` / `cluster =` reproduce `vce(cluster c)` and `cluster(c)`: the resample is `bsample, cluster(c) idcluster(new)` and the replicate is clustered on the new copy ids; rows with a missing cluster id are one more cluster (K6). Evidence: synth cases cov-wyoung-1, adv-wyoung-a/b (10/10 R and Python).','Resampling, Lasso & Indices',NULL,210);
INSERT INTO "ports" VALUES('simulate_stata','common.R','library','simulate','Official Stata `simulate` Monte Carlo driver over a user step function on `stata_rng()`. A replication whose program raises `stata_error` is posted as missing values and simulate continues; an error in the first call (the run that names the statistics) aborts with that rc. Evidence: synth cases cov-simulate-1, adv-simulate-a) (10/10 R and Python).','Resampling, Lasso & Indices',NULL,211);
INSERT INTO "ports" VALUES('df_scalar_name','common.R','library','dfuller','Scalar naming helper for `stata_dfuller()` (`cov-dfuller-1`).','Spatial & Time-Series',NULL,212);
INSERT INTO "ports" VALUES('stata_dfuller','common.R','library','dfuller','Official Stata `dfuller` (augmented Dickey-Fuller unit-root test with `noconstant`/`trend`/`drift`/`lags()` and MacKinnon approximate p-value). `subset` for `dfuller y if <cond>`: the lags read rows outside the if, and with `trend` the trend starts at the first period with y inside the if (E17). Evidence: synth cases cov-dfuller-1, adv-dfuller-a (10/10 R and Python).','Spatial & Time-Series',NULL,213);
INSERT INTO "ports" VALUES('stata_deriv_fl','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,214);
INSERT INTO "ports" VALUES('stata_deriv_search','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,215);
INSERT INTO "ports" VALUES('stata_deriv_pass','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,216);
INSERT INTO "ports" VALUES('stata_deriv_jacobian','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,217);
INSERT INTO "ports" VALUES('stata_deriv_ml','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,218);
INSERT INTO "ports" VALUES('stata_deriv_scores','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,219);
INSERT INTO "ports" VALUES('stata_deriv_gmm_iter','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,220);
INSERT INTO "ports" VALUES('stata_deriv_gmm_final','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,221);
INSERT INTO "ports" VALUES('stata_deriv_dfp_start','common.R','library','deriv ml gmm nl nlcom margins','Clean-room port of Mata `deriv()` step-size search and numerical gradient/Jacobian/Hessian (`cov-gmm-1`, `cov-ml-1`, `cov-mixed-1`, `cov-nl-1`).','Matrix, ML & Semantic Helpers',NULL,222);
INSERT INTO "ports" VALUES('lasso_shooting_stata','common.R','library','lassoshooting lassoShooting','`lassoShooting` (Belloni et al. coordinate-descent shooting Lasso with heterocedastic/cluster penalty loadings `lasiter` and post-Lasso OLS `b_post`). Evidence: synth cases ml-lasso-shooting, cov-lasso-1 (10/10 R and Python).','Resampling, Lasso & Indices',NULL,223);
INSERT INTO "ports" VALUES('acreg_stata','common.R','library','acreg','`acreg` (Colella et al. spatial/network HAC 2SLS and OLS): tangent-plane distance (`111` km/deg lat, `111*cos(lat_i)` km/deg lon), default uniform kernel (`bartlett = FALSE`), lower-triangle copy symmetrisation, KP `widstat` with `nbclust = 100` default; pass `x_end = character(0)` / `None` for OLS spatial HAC; `pfe1 = ''g''` for `pfe1(g)` (tested in OLS and IV mode, with missing values and singleton FEs); collinear regressors/instruments are dropped as acreg''s invsym() does (b = 0), and a dummy trap''s dropped dummy is a rounding tie in Stata itself (A4). Not ported: weights, `pfe2`, several endogenous regressors (I3). Evidence: synth cases sp-acreg, sp-acreg-a1..a3, sp-acreg-pfe1, adv-acreg-a..d (10/10 R and Python); Matranga and Natkhov 2026.','Spatial & Time-Series',NULL,224);
INSERT INTO "ports" VALUES('ols_spatial_hac_stata','common.R','library','ols_spatial_hac ols_spatial_HAC','`ols_spatial_HAC` (Hsiang 2010 panel spatial + serial Bartlett HAC OLS). Rows with a missing panel id stay in the sample and form ONE panel in the serial part (as the ado''s Mata loop does). Evidence: synth cases sp-ols-hac, sp-ols-hac-a1..a3, adv-ols-hac-a (10/10 R and Python).','Spatial & Time-Series',NULL,225);
INSERT INTO "ports" VALUES('psacalc_stata','common.R','library','psacalc mypsacalc','`psacalc` / `mypsacalc` (Oster 2019 coefficient-stability δ and bias-adjusted β*): cubic roots for β* under `delta` and `rmax`, plus `psacalc delta` at `beta = 0`. `weight =` takes the stored regression''s [aw=]/[pw=]/[fw=] variable (psacalc re-runs its regressions with it but takes unweighted variances; rows with a missing or non-positive weight leave). Collinear controls, `if` and the r(5001) refusals are reproduced. Not supported: the xtreg/areg paths, `i.` controls (pass indicator columns), `model()`. Evidence: synth cases sens-psacalc, adv-sens-psacalc-a/b, cov-psacalc-1, adv-psacalc-c, adv-psacalc-d (10/10 R and Python).','IV & GMM',NULL,226);
INSERT INTO "ports" VALUES('weakiv_stata','common.R','library','weakiv rivtest condivreg','`weakiv` / `rivtest` / `condivreg` (Finlay, Magnusson & Schaffer): Anderson-Rubin `AR`, Kleibergen `K`, `J`, `K-J`, `rk` and Moreira conditional LR `CLR` with Mikusheva-Poi exact p-value. Drops collinear instruments as ivreg2 does, takes factor exog and `subset =`, and posts every e() scalar (e(overid) is the overidentification degree L−1; kjk/kjj_level split the level so that (1−a_K)(1−a_J) = level with a_K/a_J = kwt/(1−kwt)). Evidence: synth cases iv-weakiv, adv-iv-weakiv-a/b, cov-weakiv-1, adv-weakiv-a (10/10 R and Python).','IV & GMM',NULL,227);
INSERT INTO "ports" VALUES('logit_stata','common.R','library','logit','`logit`: b, V and the full e() list (N, N_cds, N_cdf, k, k_eq, k_dv, converged, rc, ll, ll_0, df_m, chi2, p, r2_p, rank, ic, N_clust, k_eq_model); `stata_perfect_pred()` separation + `_rmcoll` collinearity pipeline, through `stata_perfect_pred_fv()` for `#`/`##`/`c.` varlists (`pp = TRUE`, default; `pp = FALSE` skips the rule); `moptimize` NR stepper (`stata_logit_fit`); `vce` conventional/robust (`N/(N-1)`)/cluster (`G/(G-1)`); `weight =` with `wtype` pweight/fweight (aweight r(101), H8); `subset` for `if`; returns fields for `predict_logit()`; after interaction varlists predict with `stata_fv_predict_xb()`. Evidence: synth cases cov-logit-1, post-predict-logit, adv-logit-b..f (10/10 R and Python).','Binary, Count & ML',NULL,228);
INSERT INTO "ports" VALUES('predict_logit','common.R','library','predict logit','`predict` after `logit_stata()` (`pr`/`p`, `xb`, `if_esample`; handles separated vs collinear vs empty factor levels as Stata does). Evidence: synth case post-predict-logit (10/10 R and Python).','Post-Estimation',NULL,229);
INSERT INTO "ports" VALUES('probit_stata','common.R','library','probit','`probit`: b, V and the full e() list (as `logit_stata()`, N_cds/N_cdf at |index| > 6); `stata_perfect_pred()` separation + `_rmcoll` collinearity pipeline, through `stata_perfect_pred_fv()` for `#`/`##`/`c.` varlists (`pp = TRUE`, default; `pp = FALSE` skips the rule); `moptimize` NR stepper (`stata_probit_fit`) with OBSERVED Hessian bread; `vce` conventional/robust (`N/(N-1)`)/cluster (`G/(G-1)`; rank-deficient V gives df_m = rank − 1 and chi2 missing, H1); `weight =` with `wtype` pweight/fweight (aweight r(101)); `subset` for `if`; returns fields for `predict_probit()`. Evidence: synth cases cov-probit-1, post-nlcom-probit, post-predict-probit, adv-probit-b..f (10/10 R and Python).','Binary, Count & ML',NULL,230);
INSERT INTO "ports" VALUES('predict_probit','common.R','library','predict probit','`predict` after `probit_stata()` (`pr`/`p`, `xb`, `if_esample`; handles separated vs collinear vs empty factor levels). Evidence: synth case post-predict-probit (10/10 R and Python).','Post-Estimation',NULL,231);
INSERT INTO "ports" VALUES('lag_panel','common.R','library','tsset xtset lag','Stata `L.x` on a `tsset`/`xtset` panel: value at `t - 1` (missing across time gaps, E13).','Spatial & Time-Series',NULL,232);
INSERT INTO "ports" VALUES('lag_panel_k','common.R','library','tsset xtset lag lead','Stata `L#.x` (`k > 0`) and `F#.x` (`k < 0`) on a `tsset`/`xtset` panel by `(id, t - k)` lookup (E13).','Spatial & Time-Series',NULL,233);
INSERT INTO "ports" VALUES('ologit_stata','common.R','library','ologit','Official Stata `ologit` (ordered logit): cutpoints `/cut1`..`/cutK`, `moptimize` NR stepper, `conventional`/`robust`/`cluster` VCE. `robust`, `vce`, `weight`/`wtype` (pweight/fweight; aweight r(101)), factor/interaction varlists, `subset`; e(p), e(N_cd) (fweighted fits count by weight), e(rc). e(b) names are `x` and `cutK` (prefix `y:` and `/` to compare with Stata''s full names). Evidence: synth cases cov-ologit-1, adv-ologit-a..f (10/10 R and Python).','Binary, Count & ML',NULL,234);
INSERT INTO "ports" VALUES('oprobit_stata','common.R','library','oprobit oglm','Official Stata `oprobit` (and `oglm` probit link): observed-Hessian NR stepper, cutpoints, `conventional`/`robust`/`cluster` VCE, `N_cd` = #(1 − P(observed) < 1e-6) (H7). Posts bare names (`age`, `cut1`); Stata''s are `y:age`, `/cut1`, and the gate matches both. `robust`, `vce`, `weight`/`wtype` (pweight/fweight; aweight r(101)), factor/interaction varlists, `subset`; e(p), e(N_cd) (fweighted fits count by weight), e(rc). e(b) names are `x` and `cutK` (prefix `y:` and `/` to compare with Stata''s full names). Evidence: synth cases cov-oglm-1, adv-oprobit-b/c (10/10 R and Python).','Binary, Count & ML',NULL,235);
INSERT INTO "ports" VALUES('poisson_stata','common.R','library','poisson','Official Stata `poisson`: `.poisson_start()` 3-candidate starting values, `stata_ml_nr()` stepper, `vce(cluster)` vs standalone `cluster()` (`e(ll_0)`/`e(r2_p)` suppression), factor terms `i.var`. `vce` (oim/robust/cluster), `robust`, `weight`/`wtype` (pweight/fweight; aweight r(101); under pweights e(ll_0)/e(r2_p) missing), `exposure` (zero/negative r(459)), `offset`, factor/interaction varlists, the full e() list. Evidence: synth cases cov-poisson-1, adv-poisson-a..e (10/10 R and Python); Dippel 2014.','Binary, Count & ML',NULL,236);
INSERT INTO "ports" VALUES('nbreg_stata','common.R','library','nbreg','Official Stata `nbreg` (negative binomial, `mean` and `constant` dispersion): Poisson comparison fit, `/lnalpha` or `/lndelta`, observed-Hessian NR stepper, `vce(robust)`/`vce(cluster)`. `weight`/`wtype` (pweight/fweight; aweight r(101); fweighted fits start at the constant-only point, H11), `exposure` (zero/negative r(459)), `offset`, factor/interaction varlists, e(rc). Evidence: synth cases cov-nbreg-1, adv-nbreg-e/f (10/10 R and Python).','Binary, Count & ML',NULL,237);
INSERT INTO "ports" VALUES('glm_binomial_stata','common.R','library','glm','Official Stata `glm ..., family(binomial #) link(logit)`: 1-step IRLS starting values with `mu0 = #(y + .5)/(# + 1)`, `stata_ml_nr()` stepper, observed-Hessian V, `scale_x2` for `scale(x2)`, AIC/BIC/deviance/Pearson scalars (L6); factor/interaction varlists through `stata_ml_design()`; e(k) counts omitted/base columns. `glm_binomial_stata(df, y, xvars, denom, scale_x2 = FALSE, subset = NULL)`: no weight or cluster argument. Evidence: synth cases count-glm-binomial, cov-glm-1, adv-glm-a/b (10/10 R and Python).','Binary, Count & ML',NULL,238);
INSERT INTO "ports" VALUES('glm_poisson_robust_stata','common.R','library','glm','Official Stata `glm ..., family(poisson) link(log) vce(robust)`: ML fit from glm''s IRLS start with the `N/(N-1)` robust VCE and deviance/dispersion scalars; factor/interaction varlists through `stata_ml_design()`; e(k) counts omitted/base columns. `glm_poisson_robust_stata(df, y, xvars, subset = NULL)`: no cluster or weight argument. Evidence: synth cases count-glm-poisson, cov-glm-1, adv-glm-a/b (10/10 R and Python).','Binary, Count & ML',NULL,239);
INSERT INTO "ports" VALUES('gmm_stata','common.R','library','gmm','Official Stata `gmm`, interactive and moment-evaluator forms: one-step/two-step, `winitial()`/`wmatrix()`; `vce = ''robust''`, `''unadjusted''` or `''cluster''`, where `vce = ''cluster'', cluster = ''<var>''` uses no small-sample factor, e(N_clust) counts clusters in the final sample, and the default wmatrix follows vce(cluster). Rows whose residual is missing at the initial values leave the sample (Stata''s "N missing values returned … at initial values"). With `hasderivatives = TRUE`: Mata''s Gauss-Newton line search (invsym step, so a zero derivative column takes no step; an undefined criterion counts as worse; the forward search only after an unhalved step). Numerical derivatives meeting an undefined residual give r(430). e(rank) = invsym rank of the posted V. `wvar =`/`wtype =` aweights/pweights normalised over w > 0: a zero weight leaves the sample. Python twin: `from_=`, `type_=`. Evidence: synth cases cov-gmm-1, adv-gmm-a..d (10/10 R and Python); Heblich, Trew, and Zylberberg 2021, Replication_GMM.do.','IV & GMM',NULL,240);
INSERT INTO "ports" VALUES('ivpoisson_gmm','common.R','library','ivpoisson','Official Stata `ivpoisson gmm` (multiplicative/additive exponential IV GMM): two-step GMM with `stata_deriv_gmm_*` derivatives and robust/cluster VCE. Evidence: synth case cov-ivpoisson-1 (10/10 R and Python).','Binary, Count & ML',NULL,241);
INSERT INTO "ports" VALUES('mixed_stata','common.R','library','mixed xtmixed','Official Stata `mixed` / `xtmixed` (linear mixed model, ML): profile log-likelihood over log-SD random-effects parameters, EM starting steps + `stata_ml_nr()` with `stata_deriv_ml()` numerical Hessian; with a pweight at the first level, pseudolikelihood and Stata''s cluster-robust VCE on the top level (no `vce` argument). Zero weights stay in e(N) and contribute nothing (H15); unported shapes (covariance() other than identity) stop with a plain error, not a Stata return code. Evidence: synth cases cov-mixed-1, adv-mixed-a/b (10/10 R and Python).','Binary, Count & ML',NULL,242);
INSERT INTO "ports" VALUES('ml_maximize','common.R','library','ml','Official Stata `ml model lf|d0|d2 ...` + `ml maximize`: maximises a user log-likelihood (`ll_normal`, `ll_probit`, `ll_zip` or custom evaluator) via `stata_deriv_ml()` + `stata_ml_nr()`; `wtype`, `vce` (oim/robust/cluster) with `cluster =`; `method = ''lf''` reproduces lf''s per-equation derivative steps (L6; pass it for lf evaluators, d0/d2 keep the default); posts e(ic), converged, rc, chi2, p, k_eq_model, N_clust. Evidence: synth cases cov-ml-1, adv-ml-a/b (10/10 R; adv-ml-b 9/10 Python, K3).','Binary, Count & ML',NULL,243);
INSERT INTO "ports" VALUES('ml_sample','common.R','library','ml','Likelihood evaluator / sample helper for `ml_maximize()` (`cov-ml-1`).','Binary, Count & ML',NULL,244);
INSERT INTO "ports" VALUES('ll_normal','common.R','library','ml','Likelihood evaluator / sample helper for `ml_maximize()` (`cov-ml-1`).','Binary, Count & ML',NULL,245);
INSERT INTO "ports" VALUES('ll_probit','common.R','library','ml','Likelihood evaluator / sample helper for `ml_maximize()` (`cov-ml-1`).','Binary, Count & ML',NULL,246);
INSERT INTO "ports" VALUES('ll_zip','common.R','library','ml','Likelihood evaluator / sample helper for `ml_maximize()` (`cov-ml-1`).','Binary, Count & ML',NULL,247);
INSERT INTO "ports" VALUES('invsym_stata','common.R','library','nl','Matrix sweep helper for `nl_stata()` (`cov-nl-1`).','Binary, Count & ML',NULL,248);
INSERT INTO "ports" VALUES('nl_stata','common.R','library','nl','Official Stata `nl` (nonlinear least squares): Gauss-Newton with step halving, `stata_deriv` numerical Jacobian, `subset` for `if`, `vce = ''gnr''` (default), `''robust''` or `''cluster''` with `cluster =` (H14); r(1400) when the function is missing at the starting values; no weight argument. `maxiter = NULL` (the default) is Stata''s limit: 300 for the current nl (min(300, c(maxiter))), 16000 (c(maxiter)) under `version = 14`; pass `iterate(#)` as `maxiter`. Reaching the limit is r(430) in both paths (the port raises; Stata also posts e() with e(converged) = 0; adv-nl-h). Evidence: synth cases cov-nl-1, adv-nl-a/b/c, adv-nl-h (10/10 R and Python). `version = 14` (and `program = TRUE` for an evaluator program `nl name @ y, parameters()`) ports the pre-moptimize `nl` that runs under `version` < 15 (H17): e(delta) = 4e-7, e(cj), e(converge)/e(k_aux) for programs, gnr VCE only: a `vce =` other than `''gnr''`, or any `cluster =`, is refused (R `stop()`, Python `NotImplementedError`, "not ported"). Its step is the coefficient vector of `regress r J, noconstant`, solved by pivoted QR on the columns the sweep keeps: not Stata''s arithmetic to the last bit (K12). Inputs a do-file passes through macros: H18. The default (`version = NULL`) is the Stata 19 path. Evidence: adv-nl-d, adv-nl-e, adv-nl-f, adv-nl-g, adv-nl-h (10/10 R and Python).','Binary, Count & ML',NULL,249);
INSERT INTO "ports" VALUES('xtlogit_re_stata','common.R','library','xtlogit xtlogit_re','Official Stata `xtlogit ..., re [vce(robust)]`: 12-point mean-variance adaptive Gauss-Hermite quadrature (`mvaghermite`) with node freeze at `< 1e-6` relative Δll and `melogit`/`gsem` Cholesky-parameterised robust VCE. `vce = ''oim''` for Stata''s default (bare `xtlogit, re`: model-based V, no e(N_clust), H16); the port defaults to ''robust''. Evidence: synth cases cov-xtlogit-1, adv-xtlogit-re-b (10/10 R and Python).','Binary, Count & ML',NULL,250);
INSERT INTO "ports" VALUES('xtlogit_fe_stata','common.R','library','xtlogit xtlogit_fe clogit','Official Stata `xtlogit ..., fe` (conditional fixed-effects logit): drops panels without outcome variation (`N_drop`, `N_group_drop`), exact conditional likelihood via `stata_ml_nr()`. Evidence: synth case cov-xtlogit-1 (10/10 R and Python).','Binary, Count & ML',NULL,251);
INSERT INTO "ports" VALUES('clogit_stata','common.R','library','clogit','Official Stata `clogit y x, group(g) [vce(cluster cl)]`: exact conditional likelihood via forward-backward elementary symmetric polynomials in log space (any group size) and optional `G/(G-1)` clustered sandwich VCE (H6). `vce = ''robust''` (clusters on the group, e(N_clust) missing), factor/interaction varlists, the full e() list; passes in the order of H6. Evidence: synth cases adv-clogit-a/b/c (10/10 R and Python); Banerjee et al. 2019; Paker, Stephenson, and Wallis 2023.','Binary, Count & ML',NULL,252);
INSERT INTO "ports" VALUES('ivregress_2sls_stata','common.R','library','ivregress ivregress_2sls ivreg','`ivregress 2sls` (asymptotic by default; `small = TRUE` for `, small` or old `ivreg`): b, V and e() scalars; `iid`, `robust`, `cluster`; `aweight`, `if`, `noconstant`; data-scale projection `Xhat` in the sandwich meat (G1, G3). Evidence: synth cases cov-ivregress-1, cov-ivregress-2 (10/10 R and Python).','IV & GMM',NULL,253);
INSERT INTO "ports" VALUES('ivregress_gmm_stata','common.R','library','ivregress ivregress_gmm','`ivregress gmm`: two-step efficient GMM; full sandwich V with moment covariance recomputed at the final b, and Hansen `e(J)` using the second-step weight matrix W2. Evidence: synth case cov-ivregress-2 (10/10 R and Python).','IV & GMM',NULL,254);
INSERT INTO "ports" VALUES('ivregress_liml_stata','common.R','library','ivregress ivregress_liml liml','`ivregress liml`: k-class estimator with κ = smallest generalised eigenvalue of `(W'' M_{X1} W)(W'' M_Z W)^-1`, bread `(X'' K_m X)^-1` and `P_Z X` scores (G2). Evidence: Nakamura and Steinsson 2014 (100/100).','IV & GMM',NULL,255);
INSERT INTO "ports" VALUES('ivregress_2sls_hac_stata','common.R','library','ivregress ivregress_2sls','`ivregress 2sls ..., vce(hac nw lag) [small]`: QR-projected 2SLS with Bartlett HAC meat and `N/(N-K)` small-sample factor (G1). Evidence: Palma 2022.','IV & GMM',NULL,256);
INSERT INTO "ports" VALUES('st_syminv','common.R','library','ivreg28','Reverse-order `syminv` sweep helper for `iv28_stata()` (`cov-ivreg28-1`, A8).','IV & GMM',NULL,257);
INSERT INTO "ports" VALUES('iv28_stata','common.R','library','ivreg28','`ivreg28` 2.1.22: 2SLS b, V (`mat accum` + `st_syminv`), Anderson canonical-correlation LR `idstat = -(N-dofminus)*ln(1-cc)`, Cragg-Donald `cdf`, Sargan `j`, `first` matrix, Anderson-Rubin and Stock-Wright S (G6, A8). Evidence: synth case cov-ivreg28-1 (10/10 R and Python); Baten, Crayen, and Voth 2014.','IV & GMM',NULL,258);
INSERT INTO "ports" VALUES('stata_terms_design','common.R','library','sureg','Per-equation term-design builder for `sureg_full()` (`cov-sureg-1`).','OLS & Fixed Effects',NULL,259);
INSERT INTO "ports" VALUES('sureg_full','common.R','library','sureg','`sureg` with per-equation factor/lag term lists (`stata_terms_design()`), `small`, `dfk` and `corr` options, and `r2_m`/`chi2_m`/`p_m` scalars (`cov-sureg-1`). Evidence: synth cases cov-sureg-1, adv-sureg-b (10/10 R and Python).','OLS & Fixed Effects',NULL,260);
INSERT INTO "ports" VALUES('sureg_stata','common.R','library','sureg','`sureg (y1 x1) (y2 x2) ...` (Zellner two-step FGLS): common complete-case sample across equations, `Sigma = (e''e)/N` (`dfk = TRUE` for the dfk divisor), equation-prefixed `depvar:var` names, `rmse_m = sqrt(rss_m/N)`; per equation reg3''s collinearity screen omits the LATER of two collinear regressors (posted o.name, b = 0); e(dfk2_adj) = N. `sureg_stata(fmls, data, eqs, small = FALSE, dfk = FALSE, corr = FALSE)`: `small`, `dfk` and `corr` (Breusch-Pagan `chi2_bp`) are ported. Not ported: dfk2, isure, weights, constraints. Evidence: synth cases cov-sureg-1, adv-sureg-a, adv-sureg-b (10/10 R and Python).','OLS & Fixed Effects',NULL,261);
INSERT INTO "ports" VALUES('felsdvreg_stata','common.R','library','felsdvreg','`felsdvreg` 1.8.4 (Cornelissen & Dustmann): two-way person/firm FE estimation with mover/mobility-group identification, reference firm per connected component, within-person demeaning, normal-equations sweep, and generated variables (`mover`, `mnum`, `pobs`, `group`, `feff`, `peff`, `xb`, `res`). Evidence: synth case cov-felsdvreg-1 (10/10 R and Python).','OLS & Fixed Effects',NULL,262);
INSERT INTO "ports" VALUES('xtpoisson_fe_stata','common.R','library','xtpoisson xtpoisson_fe','Official Stata `xtpoisson ..., fe [vce(robust)]`: conditional fixed-effects Poisson multinomial log-likelihood maximised by `stata_ml_nr()`, with panel-clustered robust VCE (no dof adjustment, H5). `vce = ''oim''` is Stata''s default (bare `xtpoisson, fe`); the port defaults to ''robust'' (H5). Interactions allowed; within-panel-constant regressors left out of e(b). Evidence: synth cases cov-xtpoisson-1, adv-xtpoisson-a/b/c (10/10 R and Python); Juhász 2018; Becker and Pascali 2019.','Binary, Count & ML',NULL,263);
INSERT INTO "ports" VALUES('iteralg_stata','common.R','library','reg2hdfespatial reg2hdfe iteralg','`reg2hdfe`''s `iteralg` two-way FE demeaning with adaptive 3-term geometric extrapolation (`cov-reg2hdfespatial-1`).','Spatial & Time-Series',NULL,264);
INSERT INTO "ports" VALUES('syminv_keep','common.R','library','syminv _regress rmcoll','Max-diagonal symmetric sweep returning kept column indices in pivot order (`sort(syminv_keep(A))` for varlist order), per-column tolerance `1e-9` (A2).','Matrix, ML & Semantic Helpers',NULL,265);
INSERT INTO "ports" VALUES('reg2hdfespatial_stata','common.R','library','reg2hdfespatial reg2hdfe','`reg2hdfespatial` (Fetzer two-way FE `iteralg_stata` alternating-projection demeaning + `syminv_keep` screen + `ols_spatial_hac_stata`, I5). Evidence: synth case cov-reg2hdfespatial-1 (10/10 R and Python); Becker and Pascali 2019.','Spatial & Time-Series',NULL,266);
INSERT INTO "ports" VALUES('teffects_nnmatch_stata','common.R','library','teffects','Official Stata `teffects nnmatch`: Mahalanobis/ivariance nearest-neighbour matching ATE/ATET, Abadie-Imbens `vce(iid)`/`vce(robust)` variance with `k`-nearest bias adjustment. Collinear covariates are omitted ("omitted because of collinearity"); `i.` covariates allowed; `fweight =` reproduces `[fw=]` by row expansion (identical b, V, N, n0, n1, k_nnmin, k_nnmax for ate/atet/iid/biasadj); pweights/aweights are r(101) in Stata and have no argument. An observation with no opposite-treatment row in its `ematch` cell is r(459); under vce(robust) fewer than `nn_robust` same-treatment rows in the cell is r(459) too (vce(iid) runs). Evidence: synth cases cov-teffects-1, adv-teffects-a/b (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,267);
INSERT INTO "ports" VALUES('teffects_ra_atet','common.R','library','teffects','Official Stata `teffects ra ..., atet` (regression adjustment ATET with GMM influence-function VCE, `cov-bootstrap-1`). The cov-bootstrap-1 specification only, not a general port of `teffects ra/ipw/ipwra`.','Shift-Share, Matching & DiD',NULL,268);
INSERT INTO "ports" VALUES('teffects_ipw_atet','common.R','library','teffects','Official Stata `teffects ipw ..., atet` (inverse-probability weighting ATET with probit/logit propensity score and GMM VCE, `cov-bootstrap-1`). The cov-bootstrap-1 specification only, not a general port of `teffects ra/ipw/ipwra`.','Shift-Share, Matching & DiD',NULL,269);
INSERT INTO "ports" VALUES('teffects_ipwra_atet','common.R','library','teffects','Official Stata `teffects ipwra ..., atet` (doubly robust IPW regression adjustment ATET, `cov-bootstrap-1`). The cov-bootstrap-1 specification only, not a general port of `teffects ra/ipw/ipwra`.','Shift-Share, Matching & DiD',NULL,270);
INSERT INTO "ports" VALUES('ineqdeco_port','common.R','library','ineqdeco','`ineqdeco` port to use for translations: `ineqdeco_port(df, inc, weight = NULL, bygroup = NULL, drop_zerow = TRUE, full = TRUE, wtype = ''aweight'')`, df the if/in sample. Returns the full r() set (~90 scalars: GE, Gini, Atkinson, percentile ratios `p90p10`, `p90p50`, `p10p50`, `p75p25`, subgroup shares `v_k`/`theta_k`/`lambda_k`, subgroup indices), or with `full = FALSE` the 20 basic scalars as `list(r_scalars = …)` (what `ineqdeco_stata()` returns). One implementation of the sample and its errors (`.ineqdeco_sample()` / `_ineqdeco_sample()`), wtype aweight/fweight/pweight/iweight: a negative aw/fw/pw anywhere in the if/in sample is r(402), even on a row whose income or group is missing; a non-integer fw is r(401), the first offending row deciding when both faults occur; a negative iw is r(402) only on a used row; missing income, group or weight and zero weights leave the sample (`drop_zerow = FALSE` keeps zero weights, the retired common sample); no observations is r(2000); a non-integer or negative bygroup code is r(459); incomes ≤ 0 are dropped, not an error. The weight enters the arithmetic as an aweight whatever wtype says, as in the ado; wtype decides only the errors. Evidence: verified against Stata; synth cases cov-ineqdeco-1, adv-ineqdeco-a, adv-ineqdeco-c (10/10 R and Python).','Resampling, Lasso & Indices',NULL,271);
INSERT INTO "ports" VALUES('mmoulton_stata','common.R','library','mmoulton','`mmoulton` (Schaner/Angrist-Lavy parametric Moulton cluster correction for OLS and 2SLS): inflates diagonal of classical `V` by `1 + K * rho_e * rho_x_i`; pass `endog =` and `inst =` for the `2sls` branch (G9). Evidence: synth case cov-mmoulton-1 (10/10 R and Python); Angrist and Lavy 1999.','OLS & Fixed Effects',NULL,272);
INSERT INTO "ports" VALUES('dm_code','common.R','library','did_multiplegt','Companion helper for `dm_run()` in the `did_multiplegt` module (`cov-did_multiplegt-1`).','Shift-Share, Matching & DiD',NULL,273);
INSERT INTO "ports" VALUES('dm_stdv','common.R','library','did_multiplegt','Companion helper for `dm_run()` in the `did_multiplegt` module (`cov-did_multiplegt-1`).','Shift-Share, Matching & DiD',NULL,274);
INSERT INTO "ports" VALUES('dm_pmean','common.R','library','did_multiplegt','Companion helper for `dm_run()` in the `did_multiplegt` module (`cov-did_multiplegt-1`).','Shift-Share, Matching & DiD',NULL,275);
INSERT INTO "ports" VALUES('dm_alphas','common.R','library','did_multiplegt','Companion helper for `dm_run()` in the `did_multiplegt` module (`cov-did_multiplegt-1`).','Shift-Share, Matching & DiD',NULL,276);
INSERT INTO "ports" VALUES('dm_reghdfe','common.R','library','did_multiplegt','Companion helper for `dm_run()` in the `did_multiplegt` module (`cov-did_multiplegt-1`).','Shift-Share, Matching & DiD',NULL,277);
INSERT INTO "ports" VALUES('dm_prepare','common.R','library','did_multiplegt','Companion helper for `dm_run()` in the `did_multiplegt` module (`cov-did_multiplegt-1`).','Shift-Share, Matching & DiD',NULL,278);
INSERT INTO "ports" VALUES('dm_run','common.R','library','did_multiplegt did_multiplegt_dyn','`did_multiplegt` (de Chaisemartin and D’Haultfœuille 2020 switchers DiD with `breps()` wild/cluster bootstrap on Stata''s mt64 RNG stream, `dynamic()`, `placebo()`, `trends_nonparam()`, `trends_lin()`, `recat_treatment()`, ` weight()`). Evidence: synth case cov-did_multiplegt-1 (10/10 R and Python).','Shift-Share, Matching & DiD',NULL,279);
INSERT INTO "ports" VALUES('dm_trend_table','common.R','library','did_multiplegt','Companion helper for `dm_run()` in the `did_multiplegt` module (`cov-did_multiplegt-1`).','Shift-Share, Matching & DiD',NULL,280);
INSERT INTO "ports" VALUES('var_stata','common.R','library','var','Official Stata `var` (vector autoregression): equation-by-equation OLS on the common lag sample with lags 1..p (`var_stata(df, vars, timevar, p = 2, subset = NULL)`, `lags(1/p)` only), ML `Sigma` (divisor N), log-likelihood, AIC/BIC/HQIC/FPE. `subset` for `var ... if`: the lags read rows outside the if (never cut the data first; E17). Not ported: dfk, lutstats, exog(), gapped lag lists. Evidence: synth cases cov-var-1, adv-var-a (10/10 R and Python).','Spatial & Time-Series',NULL,281);
INSERT INTO "ports" VALUES('nlcom_stata','common.R','library','nlcom','Official Stata `nlcom`: delta-method nonlinear combinations `(name: exp)` with `stata_deriv_jacobian()` numerical derivatives, `level()`, equation validation, and `post` (`r(b)`, `r(V)`). Factor-variable names in any part order; `[eq]_b[x]` after sureg (`eq =`). Evidence: synth cases post-nlcom-regress, post-nlcom-xtreg, post-nlcom-probit (10/10 R and Python).','Post-Estimation',NULL,282);
INSERT INTO "ports" VALUES('stata_testparm','common.R','library','testparm','Official Stata `testparm <varlist> [, equal equation()]`: `stata_testparm(m, txt, df = NULL, equal = FALSE, level = NULL, equation = NULL)` expands wildcards, `i.a`, `i.a#c.x`, `c.x#i.a`, `a#c.x` (unmarked inside # = factor), `i.a##c.x` and `c.x` against e(b), so it works on `stata_reg()` fits, and calls `stata_test()`; after a model without df_r it returns chi2/df/p/drop. After sureg or any multi-equation e(b): a variable is testable only if the FIRST equation has it, and is then tested in EVERY equation that has it (`testparm x1` after `sureg (y1 x1 x2) (y2 x1 x3)` is df 2; `testparm x3` is r(111); `testparm x1 x3` silently skips x3); `equation = ''y2''` restricts to that equation. Evidence: synth cases post-testparm-regress, adv-post-fvtest-a, adv-post-lincom-a, adv-post-sureg-testparm-a (10/10 R and Python)','Post-Estimation',NULL,283);
INSERT INTO "ports" VALUES('st_design','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,284);
INSERT INTO "ports" VALUES('st_stash','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,285);
INSERT INTO "ports" VALUES('st_stash_scalars','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,286);
INSERT INTO "ports" VALUES('st_stash_r','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,287);
INSERT INTO "ports" VALUES('st_stash_test','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,288);
INSERT INTO "ports" VALUES('st_stash_est','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,289);
INSERT INTO "ports" VALUES('st_if','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,290);
INSERT INTO "ports" VALUES('st_vname','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,291);
INSERT INTO "ports" VALUES('st_blocks','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,292);
INSERT INTO "ports" VALUES('st_fv_expand','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,293);
INSERT INTO "ports" VALUES('st_logit','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`). A `#`/`c.` varlist goes through `stata_perfect_pred()` with continuous interactions and a fit with OIM/robust/cluster VCE that `st_margins()` can differentiate (adv-margins-inter-a/-b); a factor element inside an interaction is refused.','Post-Estimation',NULL,294);
INSERT INTO "ports" VALUES('st_probit','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`). A `#`/`c.` varlist goes through `stata_perfect_pred()` with continuous interactions and a fit with OIM/robust/cluster VCE that `st_margins()` can differentiate (adv-margins-inter-a/-b); a factor element inside an interaction is refused.','Post-Estimation',NULL,295);
INSERT INTO "ports" VALUES('st_regress','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,296);
INSERT INTO "ports" VALUES('st_dydx_rows','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,297);
INSERT INTO "ports" VALUES('st_set_level','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,298);
INSERT INTO "ports" VALUES('st_mean_point','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,299);
INSERT INTO "ports" VALUES('st_margins_r','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,300);
INSERT INTO "ports" VALUES('st_margin_row','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,301);
INSERT INTO "ports" VALUES('st_margins','common.R','library','margins','Official Stata `margins [marginlist] [, dydx() at() atmeans over() vce(unconditional) post]`: analytic/numerical derivatives (`stata_deriv_jacobian`) and delta-method VCE after `regress`, `reghdfe`, `logit`, `probit`. Evidence: synth cases post-margins-regress, post-margins-reghdfe, post-margins-logit, post-margins-probit (10/10 R and Python). After `st_logit()`/`st_probit()` with continuous interactions (`c.x##c.x`, `c.x1#c.x2`): dydx(x) by the product rule over every column containing x; dydx(*) one row per variable (a variable entering only through a product is its own row); at(x = v) sets x in every column; atmeans sets each variable to its mean and rebuilds the products from the means (not the mean of the product). Not ported: vce(unconditional) after such a fit (refused); dydx() together with at() (refused); factor-by-continuous interactions in `st_logit()`/`st_probit()` (refused: fit them with `logit_stata()`/`probit_stata()`). Evidence: adv-margins-inter-a, -b (10/10 R and Python)','Post-Estimation',NULL,302);
INSERT INTO "ports" VALUES('st_margins_reg','common.R','library','margins test testparm','`margins` after `stata_reg()`: `st_margins_reg(fit, vars = NULL, at = NULL, dydx = NULL, atmeans = FALSE, subset = NULL, over = NULL)`. dydx() through `c.x##c.x` (and any power) by the product rule; several dydx() variables and `dydx = "*"` (factors as discrete changes from the base, base row 0); at() over several variables (`at = list(list(var, values), ...)`, last varies fastest, rows `1bn._at`, `2._at`, ...); over() (`over = "g"` or `list(var, values)`, rows `1bn.h`, `2.h`; r(N) is the whole prediction sample). Refused: several dydx() variables with at() or over(), over() with at(), and vars/atmeans with these forms. logit/probit margins through a quadratic or other continuous interaction: `st_margins()` after `st_logit()`/`st_probit()`. Evidence: synth cases post-margins-*, adv-post-margins-a/b/c/d (10/10 R and Python)','Post-Estimation',NULL,303);
INSERT INTO "ports" VALUES('st_margins_rh','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,304);
INSERT INTO "ports" VALUES('st_test_col','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,305);
INSERT INTO "ports" VALUES('st_test','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,306);
INSERT INTO "ports" VALUES('st_testparm','common.R','library','margins test testparm','Companion design / derivative / stash helper in the `stata_margins` module (`post-margins-*`).','Post-Estimation',NULL,307);
INSERT INTO "ports" VALUES('predict_regress','common.R','library','predict regress','`predict` after `stata_reg()`: `predict_regress(fit, stat, if_expr, dfbeta_var)` with `stat` = `xb`, `resid`, `stdp`, `stdf`, `stdr`, `hat`/`leverage`, `cooksd`, `rstandard`, `rstudent`, `dfbeta`, `score` (= resid). Not ported: `pr(a,b)`, `e(a,b)`, `ystar(a,b)`. Stata''s refusals: after robust estimation hat/stdf/stdr/rstudent/cooksd/rstandard/dfbeta are r(198); under aweights hat is allowed (no w_i factor), stdf/stdr/rstudent/cooksd/rstandard r(135), dfbeta r(398). hat/stdf/stdr are filled outside e(sample). A missing value in an OMITTED regressor still makes xb missing (as Stata); a factor level absent from e(sample) gets the base-level treatment. Evidence: synth cases post-predict-regress, post-predict-regress-2, adv-post-predict-a, adv-post-predict-c (10/10 R and Python)','Post-Estimation',NULL,308);
INSERT INTO "ports" VALUES('areg_predict','common.R','library','predict areg','`predict` after `stata_areg()` (`xb`, `xbd`, `d`, `residuals`/`r`, `dresiduals`/`dr`, `stdp`). Evidence: synth case post-predict-areg (10/10 R and Python).','Post-Estimation',NULL,309);
INSERT INTO "ports" VALUES('ivreg2_predict','common.R','library','predict ivreg2','`predict` after `ivreg2_fit()`: `ivreg2_predict(fit, df, type = ''xb'', if_expr = NULL)` with `type` = `xb`, `residuals`, `stdp` (other statistics r(198) after ivreg2). A regressor omitted at estimation (`o.x`) still decides missingness: where it is missing, xb/residuals/stdp are missing, as Stata. The fit takes plain variable names (build dummies and lags as columns). Evidence: synth cases post-predict-ivreg2, adv-post-predict-d (10/10 R and Python)','Post-Estimation',NULL,310);
INSERT INTO "ports" VALUES('regress_test','common.R','library','test regress areg xtreg','Convenience wrapper running estimation + `stata_test()` (`post-test-*`).','Post-Estimation',NULL,311);
INSERT INTO "ports" VALUES('areg_test','common.R','library','test regress areg xtreg','Convenience wrapper running estimation + `stata_test()` (`post-test-*`).','Post-Estimation',NULL,312);
INSERT INTO "ports" VALUES('xtreg_test','common.R','library','test regress areg xtreg','Convenience wrapper running estimation + `stata_test()` (`post-test-*`).','Post-Estimation',NULL,313);
INSERT INTO "ports" VALUES('xtreg_fe_stata','common.R','library','xtreg xtreg_fe','Panel fixed effects (`xtreg y <rhs> [w] [if], fe [vce()]`): b, V (`_cons` delta-method row) and every e() scalar (incl. `ui`, `sigma_e`, `rho`, `r2_w`, `r2_b`, `r2_o`, `corr`, `F_f`, `g_min`/`g_avg`/`g_max`); plain and factor (`i.`, `c.`, `#`, `##`) varlists; `version < 11` pivot vs `>= 11` sequential omission; `conventional`, `robust` (= cluster on panel), `cluster` (panel or coarser group); `aweight`/`pweight`/`fweight`; keeps singletons. Evidence: synth cases fe-xtreg-core, cov-xtreg-1, post-nlcom-xtreg, post-test-xtreg (10/10 R and Python).','OLS & Fixed Effects',NULL,314);
INSERT INTO "ports" VALUES('xtivreg_fe_stata','common.R','library','xtivreg','`xtivreg ..., fe [vce(cluster)]` (official Stata 1.9.9): 2SLS on `x - panel_mean + grand_mean` with `_cons`, singletons kept, cluster factor `(G/(G-1))*((N-1)/(N-K-1))`, Wooldridge `F_f` test (G7). Evidence: synth case cov-xtivreg-1 (10/10 R and Python); Palma 2022.','IV & GMM',NULL,315);
INSERT INTO "ports" VALUES('xtivreg2_fe_ls','common.R','library','xtivreg2','`xtivreg2 ..., fe r cluster(cl)` large-sample (`small = FALSE`) with `first_stage` diagnostics (`cov-xtivreg2-1`). Evidence: synth case cov-xtivreg2-1 (10/10 R and Python).','IV & GMM',NULL,316);
INSERT INTO "ports" VALUES('xtivreg2_fe','common.R','library','xtivreg2','`xtivreg2 ..., fe [r] [cluster(cl)] [partial(v)]`: drops singleton panels, demeans on the estimation sample, runs `ivreg2` with `nocons dofminus(N_g)` (G8). Evidence: synth case cov-xtivreg2-2 (10/10 R and Python).','IV & GMM',NULL,317);
INSERT INTO "ports" VALUES('xtreg_fe_terms_stata','common.R','library','xtreg xtreg_fe','`xtreg, fe` on a parsed term list (`var`/`lag`/`fac`) through `stata_rmcoll()` (`post-nlcom-xtreg`). Evidence: synth case post-nlcom-xtreg (10/10 R and Python).','OLS & Fixed Effects',NULL,318);
INSERT INTO "ports" VALUES('rmcoll_keep','common.R','library','ivreg2 _rmcoll','Greedy varlist-order survivor scan on a numeric matrix with `_cons` first (`cov-ivreg2-2`). No longer used by `ivreg2_stata()`, which applies ivreg2''s own sweep (`ivreg2_collin()`, G5); do not use it for ivreg2.','IV & GMM',NULL,319);
INSERT INTO "ports" VALUES('ivreg2_rmcoll','common.R','library','ivreg2','`ivreg2` collinearity sweep over `[inexog, exexog, x_end]` in varlist order after `_cons` (`post-predict-ivreg2`).','IV & GMM',NULL,320);
INSERT INTO "ports" VALUES('ivreg2_fit','common.R','library','ivreg2','Ado-level `ivreg2` fit with `ivreg2_rmcoll()` collinearity sweep, omitted columns as zero `o.` rows in `e(b)`/`e(V)`, and fields for `ivreg2_predict()`. Evidence: synth case post-predict-ivreg2 (10/10 R and Python).','IV & GMM',NULL,321);
INSERT INTO "ports" VALUES('ivreg2_stata','common.R','library','ivreg2','`ivreg2` 4.1.11 (R wraps `ivreg2r::ivreg2`, Python transcribes it): 2SLS b, V (ordered `endog, exog, _cons`), diagnostics (`idstat`, `idp`, `iddf`, `widstat`/`rkf`, `cdf`, `cd`, `j`, `jp`, `jdf`, Anderson-Rubin, Stock-Wright, `first_stage`), `iid`/`robust`/`cluster` (one- or two-way), `aweight`/`pweight`/`fweight`, `small`, `partial()` (ivreg2''s own collinearity sweep, `ivreg2_collin()`, G5), `noconstant`, `if`. Any legal Stata name (e.g. `_Icity_2` from `xi`) may be passed; the R wrapper renames for ivreg2r internally (adv-ivreg2-h). Two-way clustering, any number of endogenous regressors and any weight type: idstat/widstat/rkf follow ranktest (standardised partialled y and z, S₁ + S₂ − S₁₂, sweep invsym of a possibly non-PSD S; rank-0 branch for one endogenous regressor, SVD branch for two or more; G11; adv-ivreg2-c, adv-ivreg2-i, verified against Stata verified against Stata). With fweights under robust or cluster, idstat/widstat/rkf come from the same port, and cd/cdf where ivreg2r posts none (two or more endogenous regressors; adv-ivreg2-j). e(j) and e(jp) are missing whenever a robust/cluster S has rank below the instrument count (e(rankS) < e(rankzz)), exactly identified models included (j is then missing, not 0); under two-way clustering rank S can exceed the smaller cluster count, so J can be posted when e(N_clust) < L. Evidence: synth cases cov-ivreg2-1/2, adv-ivreg2-c, adv-ivreg2-g, adv-ivreg2-h, post-predict-ivreg2, adv-iv-2sls-cluster-a..d, adv-ivreg2-i, adv-ivreg2-j (10/10 R and Python; -i and -j also 30/30).','IV & GMM',NULL,322);
INSERT INTO "ports" VALUES('mi_set','common.R','library','mi','Official Stata `mi set wide|mlong|flong` + `mi_register()`, `mi_set_M()`, `mi_drop()`, `mi_unset()`, `mi_stack()` multiple-imputation data management. Evidence: synth case cov-mi-1 (10/10 R and Python).','Data & Varlist',NULL,323);
INSERT INTO "ports" VALUES('mi_register','common.R','library','mi','Companion multiple-imputation data helper in the `mi` module (`cov-mi-1`).','Data & Varlist',NULL,324);
INSERT INTO "ports" VALUES('mi_set_M','common.R','library','mi','Companion multiple-imputation data helper in the `mi` module (`cov-mi-1`).','Data & Varlist',NULL,325);
INSERT INTO "ports" VALUES('mi_drop','common.R','library','mi','Companion multiple-imputation data helper in the `mi` module (`cov-mi-1`).','Data & Varlist',NULL,326);
INSERT INTO "ports" VALUES('mi_unset','common.R','library','mi','Companion multiple-imputation data helper in the `mi` module (`cov-mi-1`).','Data & Varlist',NULL,327);
INSERT INTO "ports" VALUES('mi_stack','common.R','library','mi','Companion multiple-imputation data helper in the `mi` module (`cov-mi-1`).','Data & Varlist',NULL,328);
INSERT INTO "ports" VALUES('st_ne','common.R','library','if replace generate keep drop','Alias of `st_neq()` (`!st_eq(a, b)`, convention C1).','Matrix, ML & Semantic Helpers',NULL,329);
INSERT INTO "ports" VALUES('mmoulton_run','common.R','library','mmoulton','Alias of `mmoulton_stata()` (`cov-mmoulton-1`).','OLS & Fixed Effects',NULL,330);
INSERT INTO "ports" VALUES('summarize_port','common.R','library','summarize sum su','Alias of `summarize_stata()` (`cov-summarize-detail`).','Data & Varlist',NULL,331);
INSERT INTO "ports" VALUES('st_round','common.R','library','round generate replace','Stata `round(x [, y])` = `y * floor(x/y + 0.5)`: halves round up (2.5 → 3, −2.5 → −2), `round(-0.2)` is +0; R''s and numpy''s `round()` round half to even (D8). Evidence: case adv-merge-a (10/10 R and Python).','Matrix, ML & Semantic Helpers',NULL,0);
INSERT INTO "ports" VALUES('egen_sd','common.R','library','egen gegen','`egen sd()`, by(): n−1 standard deviation. A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_median','common.R','library','egen gegen','`egen median()`, by() (type-2 percentile, E11). A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_iqr','common.R','library','egen gegen','`egen iqr()`, by(). A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_std','common.R','library','egen gegen','`egen std(x), [by() mean(#) std(#)]`: `egen_std(x, key, mean = 0, sd = 1)` (E12). A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_skew','common.R','library','egen gegen','`egen skew()`, by(). A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_kurt','common.R','library','egen gegen','`egen kurt()`, by(). A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_mad','common.R','library','egen gegen','`egen mad()`, by(): median absolute deviation from the median. A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_mdev','common.R','library','egen gegen','`egen mdev()`, by(): mean absolute deviation from the mean. A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_tag','common.R','library','egen gegen','`egen tag(varlist) [, missing]`: which row of a group is tagged is not determined in Stata; the port tags the first in data order. Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_nvals','common.R','library','egen gegen','`egen nvals(varlist), by() [missing]`: distinct values; `""`/NA are one missing value (C7). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_rowmin','common.R','library','egen gegen','`egen rowmin()`: missing only when every value is missing (C4). A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_rownonmiss','common.R','library','egen gegen','`egen rownonmiss() [, strok]`: a string counts when non-empty. Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_rowmiss','common.R','library','egen gegen','`egen rowmiss()`. Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_rowsd','common.R','library','egen gegen','`egen rowsd()`: n−1 sd, missing below two values. A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_rowmedian','common.R','library','egen gegen','`egen rowmedian()`. A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_rowfirst','common.R','library','egen gegen','`egen rowfirst()`: first non-missing value in varlist order. Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_rowlast','common.R','library','egen gegen','`egen rowlast()`: last non-missing value in varlist order. Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_rowpctile','common.R','library','egen gegen','`egen rowpctile(), p(#)`: `egen_rowpctile(..., p = 50)`. A string input is r(109). Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_anymatch','common.R','library','egen gegen','`egen anymatch(), values()`: `egen_anymatch(..., values)`. Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_anycount','common.R','library','egen gegen','`egen anycount(), values()`: `egen_anycount(..., values)`. Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_anyvalue','common.R','library','egen gegen','`egen anyvalue(x), values()`: `egen_anyvalue(x, values)`. Evidence: synth cases adv-egen-a/b/c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_concat','common.R','library','egen concat','`egen concat(varlist) [, punct() format()]`: numbers written with %9.0g whatever their display format (8-digit ids become "1.23e+07" and can collide, as in Stata), joined text trimmed of leading/trailing blanks (D9). `egen_concat(cols, punct = '''', format = NULL)`. Evidence: case adv-egen-c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('egen_mode','common.R','library','egen gegen','`egen mode(x), by(g) [maxmode minmode nummode(k) missing]`: a plain `mode()` is MISSING for a group with several modes; `tie = ''max''`/`''min''` for maxmode/minmode; `nummode = k` the k-th smallest mode (r(198) when no group has k modes); `missing = TRUE` counts the missing value as a value; `""`/NA skipped (C7). `egen_mode(x, key, tie = ''missing'', nummode = NULL, missing = FALSE, samp = NULL)`. Evidence: case adv-egen-c (10/10 R and Python).','Data & Varlist',NULL,0);
INSERT INTO "ports" VALUES('stata_gen_runiform','common.R','library','runiform generate gen set_seed','`gen u = runiform() if cond`: draws only for the if-sample rows, in the current row order; rows outside consume nothing, and the next `gen … runiform()` continues the stream (drawing N values and masking them shifts every later draw). `stata_gen_runiform(rng, cond)` with one `stata_rng(seed)` per `set seed`; a numeric cond is a bare `if v` (C2). Evidence: case adv-rng-a (10/10 R and Python).','Resampling, Lasso & Indices',NULL,0);
INSERT INTO "ports" VALUES('stata_bsample','common.R','library','bsample bootstrap','`bsample [, cluster(c) idcluster(nc)]` run as a command: plain, one copy of each drawn row in the draw''s block order followed by the extra copies (as `expand` appends them); with cluster(), the clusters in ascending (byte) order, each drawn copy a block of the cluster''s rows in data order, `idcluster` numbering those blocks. Use it when later code depends on row order or the new ids. `stata_bsample(df, rng, cluster = NULL, idcluster = NULL)`. Rows with a missing cluster id are one more cluster, drawn like the others (numeric missing sorted last, string "" first), as the bare command does (K6; adv-bsample-b). Evidence: case adv-bsample-a (10/10 R and Python).','Resampling, Lasso & Indices',NULL,0);
INSERT INTO "ports" VALUES('stata_perfect_pred_fv','common.R','library','logit probit perfect_pred','Perfect-prediction rule for factor/interaction varlists (H2): expands the varlist on the sample first, scans every column in varlist order (plain variables, `i.` levels and each interaction cell; base cells are zero and never tested), then runs collinearity on the surviving rows (`2o.f#co.x`, `2o.f#1o.d`). `stata_perfect_pred_fv(df, y, xvars, subset = NULL)`; used automatically by `logit_stata()`/`probit_stata()`; `ib#.`/`ibn.` main effects are refused (only `i.` and `c.` main effects are ported). Evidence: cases adv-logit-d, adv-probit-d, adv-logit-fvrule-a..d (10/10 R and Python).','Binary, Count & ML',NULL,0);
INSERT INTO "ports" VALUES('stata_ml_design','common.R','library','logit probit ologit poisson nbreg tobit glm heckman ivprobit biprobit xtpoisson clogit','Design builder for the ML ports: `stata_rmcoll()` factor/interaction expansion + the sequential collinearity pass in varlist order (A1) + Stata''s `b.`/`o.`/`co.` names. `stata_ml_design(df, y, xvars, ok)`; used by the glm, poisson, nbreg, tobit, heckman, ivprobit, biprobit, xtpoisson and xtlogit ports. Evidence: cases adv-ologit-f, adv-heckman-b (10/10 R and Python).','Binary, Count & ML',NULL,0);
INSERT INTO "ports" VALUES('stata_fv_predict_xb','common.R','library','predict logit probit','Linear prediction from a posted e(b) with factor/interaction names (`2.f#c.x`, base and omitted columns) on new data: `stata_fv_predict_xb(b, df, vars, separated = character(0))`, for `predict` after interaction varlists. Evidence: cases adv-logit-d, adv-probit-d (10/10 R and Python).','Post-Estimation',NULL,0);
CREATE TABLE proposals (
  id INTEGER PRIMARY KEY AUTOINCREMENT, package TEXT, by TEXT, text TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'proposed',  -- proposed | accepted (became a convention) | rejected
  decided_note TEXT, created TEXT);
PRAGMA writable_schema=ON;
CREATE TABLE sources (
  key TEXT PRIMARY KEY,          -- e.g. "nunn-puga-2012"
  cite TEXT NOT NULL,            -- the in-text form used in convention bodies, e.g. "Nunn and Puga 2012"
  reference TEXT NOT NULL,       -- the full Chicago author-date entry (markdown), with article and package DOIs
  sort TEXT NOT NULL);
INSERT INTO "sources" VALUES('nunn-puga-2012','Nunn and Puga 2012','Nunn, Nathan, and Diego Puga. 2012. “Ruggedness: The Blessing of Bad Geography in Africa”. *Review of Economics and Statistics* 94 (1): 20–36. [doi:10.1162/rest_a_00161](https://doi.org/10.1162/rest_a_00161). Replication package: [doi:10.7910/DVN/VEHPPS](https://doi.org/10.7910/DVN/VEHPPS).','nunn puga 2012');
INSERT INTO "sources" VALUES('acemoglu-autor-2011','Acemoglu and Autor 2011','Acemoglu, Daron, and David Autor. 2011. “Skills, Tasks and Technologies: Implications for Employment and Earnings”. In *Handbook of Labor Economics*, edited by Orley Ashenfelter and David Card, vol. 4B, 1043–1171. Elsevier. [doi:10.1016/s0169-7218(11)02410-5](https://doi.org/10.1016/s0169-7218(11)02410-5).','acemoglu autor 2011');
INSERT INTO "sources" VALUES('autor-dorn-hanson-2013','Autor, Dorn, and Hanson 2013','Autor, David H., David Dorn, and Gordon H. Hanson. 2013. “The China Syndrome: Local Labor Market Effects of Import Competition in the United States”. *American Economic Review* 103 (6): 2121–2168. [doi:10.1257/aer.103.6.2121](https://doi.org/10.1257/aer.103.6.2121). Replication package: [doi:10.3886/E112670V1](https://doi.org/10.3886/E112670V1).','autor dorn hanson 2013');
INSERT INTO "sources" VALUES('lowes-etal-2017','Lowes et al. 2017','Lowes, Sara, Nathan Nunn, James A. Robinson, and Jonathan L. Weigel. 2017. “The Evolution of Culture and Institutions: Evidence From the Kuba Kingdom”. *Econometrica* 85 (4): 1065–1091. [doi:10.3982/ecta14139](https://doi.org/10.3982/ecta14139).','lowes nunn robinson weigel 2017');
INSERT INTO "sources" VALUES('hanlon-2015','Hanlon 2015','Hanlon, W. Walker. 2015. “Necessity Is the Mother of Invention: Input Supplies and Directed Technical Change”. *Econometrica* 83 (1): 67–100. [doi:10.3982/ecta10811](https://doi.org/10.3982/ecta10811).','hanlon 2015');
INSERT INTO "sources" VALUES('chaney-2013','Chaney 2013','Chaney, Eric. 2013. “Revolt on the Nile: Economic Shocks, Religion, and Political Power”. *Econometrica* 81 (5): 2033–2053. [doi:10.3982/ecta10233](https://doi.org/10.3982/ecta10233).','chaney 2013');
INSERT INTO "sources" VALUES('palma-2022','Palma 2022','Palma, Nuno. 2022. “The Real Effects of Monetary Expansions: Evidence from a Large-Scale Historical Experiment”. *Review of Economic Studies* 89 (3): 1593–1627. [doi:10.1093/restud/rdab042](https://doi.org/10.1093/restud/rdab042). Replication package: [doi:10.5281/zenodo.4727681](https://doi.org/10.5281/zenodo.4727681).','palma 2022');
INSERT INTO "sources" VALUES('nunn-qian-2014','Nunn and Qian 2014','Nunn, Nathan, and Nancy Qian. 2014. “US Food Aid and Civil Conflict”. *American Economic Review* 104 (6): 1630–1666. [doi:10.1257/aer.104.6.1630](https://doi.org/10.1257/aer.104.6.1630). Replication package: [doi:10.3886/E112825V1](https://doi.org/10.3886/E112825V1).','nunn qian 2014');
INSERT INTO "sources" VALUES('mokyr-sarid-vanderbeek-2022','Mokyr, Sarid, and van der Beek 2022','Mokyr, Joel, Assaf Sarid, and Karine van der Beek. 2022. “The Wheels of Change: Technology Adoption, Millwrights and the Persistence in Britain’s Industrialisation”. *Economic Journal* 132 (645): 1894–1926. [doi:10.1093/ej/ueab102](https://doi.org/10.1093/ej/ueab102). Replication package: [doi:10.5281/zenodo.5731588](https://doi.org/10.5281/zenodo.5731588).','mokyr sarid van der beek 2022');
INSERT INTO "sources" VALUES('banerjee-etal-2019','Banerjee et al. 2019','Banerjee, Abhijit, Arun G. Chandrasekhar, Esther Duflo, and Matthew O. Jackson. 2019. “Using Gossips to Spread Information: Theory and Evidence from Two Randomized Controlled Trials”. *Review of Economic Studies* 86 (6): 2453–2490. [doi:10.1093/restud/rdz008](https://doi.org/10.1093/restud/rdz008).','banerjee chandrasekhar duflo jackson 2019');
INSERT INTO "sources" VALUES('dippel-2014','Dippel 2014','Dippel, Christian. 2014. “Forced Coexistence and Economic Development: Evidence From Native American Reservations”. *Econometrica* 82 (6): 2131–2165. [doi:10.3982/ecta11423](https://doi.org/10.3982/ecta11423).','dippel 2014');
INSERT INTO "sources" VALUES('squicciarini-voigtlander-2015','Squicciarini and Voigtländer 2015','Squicciarini, Mara P., and Nico Voigtländer. 2015. “Human Capital and Industrialization: Evidence from the Age of Enlightenment”. *Quarterly Journal of Economics* 130 (4): 1825–1883. [doi:10.1093/qje/qjv025](https://doi.org/10.1093/qje/qjv025).','squicciarini voigtlander 2015');
INSERT INTO "sources" VALUES('flandreau-pietrosanti-schuster-2024','Flandreau, Pietrosanti, and Schuster 2024','Flandreau, Marc, Stefano Pietrosanti, and Carlotta E. Schuster. 2024. “Sovereign Collateral”. *Journal of Economic History* 84 (1): 191–231. [doi:10.1017/s0022050724000020](https://doi.org/10.1017/s0022050724000020). Replication package: [doi:10.3886/E197827V1](https://doi.org/10.3886/E197827V1).','flandreau pietrosanti schuster 2024');
INSERT INTO "sources" VALUES('angrist-lavy-1999','Angrist and Lavy 1999','Angrist, Joshua D., and Victor Lavy. 1999. “Using Maimonides’ Rule to Estimate the Effect of Class Size on Scholastic Achievement”. *Quarterly Journal of Economics* 114 (2): 533–575. [doi:10.1162/003355399556061](https://doi.org/10.1162/003355399556061). Replication package: [doi:10.7910/DVN/XRSUJU](https://doi.org/10.7910/DVN/XRSUJU).','angrist lavy 1999');
INSERT INTO "sources" VALUES('ashraf-galor-2013','Ashraf and Galor 2013','Ashraf, Quamrul, and Oded Galor. 2013. “The ‘Out of Africa’ Hypothesis, Human Genetic Diversity, and Comparative Economic Development”. *American Economic Review* 103 (1): 1–46. [doi:10.1257/aer.103.1.1](https://doi.org/10.1257/aer.103.1.1). Replication package: [doi:10.3886/E112588V1](https://doi.org/10.3886/E112588V1).','ashraf galor 2013');
INSERT INTO "sources" VALUES('juhasz-2018','Juhász 2018','Juhász, Réka. 2018. “Temporary Protection and Technology Adoption: Evidence from the Napoleonic Blockade”. *American Economic Review* 108 (11): 3339–3376. [doi:10.1257/aer.20151730](https://doi.org/10.1257/aer.20151730). Replication package: [doi:10.3886/E113114V1](https://doi.org/10.3886/E113114V1).','juhasz 2018');
INSERT INTO "sources" VALUES('paker-stephenson-wallis-2023','Paker, Stephenson, and Wallis 2023','Paker, Meredith M., Judy Z. Stephenson, and Patrick Wallis. 2023. “Job Tenure and Unskilled Workers before the Industrial Revolution: St Paul’s Cathedral 1672–1748”. *Journal of Economic History* 83 (4): 1101–1137. [doi:10.1017/s0022050723000347](https://doi.org/10.1017/s0022050723000347). Replication package: [doi:10.3886/E182784V1](https://doi.org/10.3886/E182784V1).','paker stephenson wallis 2023');
INSERT INTO "sources" VALUES('tabellini-2020','Tabellini 2020','Tabellini, Marco. 2020. “Gifts of the Immigrants, Woes of the Natives: Lessons from the Age of Mass Migration”. *Review of Economic Studies* 87 (1): 454–486. [doi:10.1093/restud/rdz027](https://doi.org/10.1093/restud/rdz027).','tabellini 2020');
INSERT INTO "sources" VALUES('paker-stephenson-wallis-2025','Paker, Stephenson, and Wallis 2025','Paker, Meredith M., Judy Z. Stephenson, and Patrick Wallis. 2025. “Nominal Wage Patterns, Monopsony, and Labour Market Power in Early Modern England”. *Economic History Review* 78 (1): 179–206. [doi:10.1111/ehr.13346](https://doi.org/10.1111/ehr.13346). Replication package: [doi:10.3886/E198145V1](https://doi.org/10.3886/E198145V1).','paker stephenson wallis 2025');
INSERT INTO "sources" VALUES('becker-pascali-2019','Becker and Pascali 2019','Becker, Sascha O., and Luigi Pascali. 2019. “Religion, Division of Labor, and Conflict: Anti-Semitism in Germany over 600 Years”. *American Economic Review* 109 (5): 1764–1804. [doi:10.1257/aer.20170279](https://doi.org/10.1257/aer.20170279). Replication package: [doi:10.3886/E113179V1](https://doi.org/10.3886/E113179V1).','becker pascali 2019');
INSERT INTO "sources" VALUES('banerjee-etal-2015','Banerjee et al. 2015','Banerjee, Abhijit, Esther Duflo, Rachel Glennerster, and Cynthia Kinnan. 2015. “The Miracle of Microfinance? Evidence from a Randomized Evaluation”. *American Economic Journal: Applied Economics* 7 (1): 22–53. [doi:10.1257/app.20130533](https://doi.org/10.1257/app.20130533). Replication package: [doi:10.3886/E113599V1](https://doi.org/10.3886/E113599V1).','banerjee duflo glennerster kinnan 2015');
INSERT INTO "sources" VALUES('baten-crayen-voth-2014','Baten, Crayen, and Voth 2014','Baten, Jörg, Dorothee Crayen, and Hans-Joachim Voth. 2014. “Numeracy and the Impact of High Food Prices in Industrializing Britain, 1780–1850”. *Review of Economics and Statistics* 96 (3): 418–430. [doi:10.1162/rest_a_00403](https://doi.org/10.1162/rest_a_00403). Replication package: [doi:10.7910/DVN/26906](https://doi.org/10.7910/DVN/26906).','baten crayen voth 2014');
INSERT INTO "sources" VALUES('autor-etal-2020','Autor et al. 2020','Autor, David, David Dorn, Gordon Hanson, and Kaveh Majlesi. 2020. “Importing Political Polarization? The Electoral Consequences of Rising Trade Exposure”. *American Economic Review* 110 (10): 3139–3183. [doi:10.1257/aer.20170011](https://doi.org/10.1257/aer.20170011). Replication package: [doi:10.3886/E119547V3](https://doi.org/10.3886/E119547V3).','autor dorn hanson majlesi 2020');
INSERT INTO "sources" VALUES('lennard-paker-2026','Lennard and Paker 2026','Lennard, Jason, and Meredith M. Paker. 2026. “Devaluation, Exports, and Recovery from the Great Depression”. *Journal of Economic History* 86 (1): 258–286. [doi:10.1017/s0022050725101009](https://doi.org/10.1017/s0022050725101009). Replication package: [doi:10.3886/ICPSR301321.V2](https://doi.org/10.3886/ICPSR301321.V2).','lennard paker 2026');
INSERT INTO "sources" VALUES('andersen-etal-2017','Andersen et al. 2017','Andersen, Thomas Barnebeck, Jeanet Bentzen, Carl-Johan Dalgaard, and Paul Sharp. 2017. “Pre-Reformation Roots of the Protestant Ethic”. *Economic Journal* 127 (604): 1756–1793. [doi:10.1111/ecoj.12367](https://doi.org/10.1111/ecoj.12367). Replication package: [doi:10.5255/UKDA-SN-854226](https://doi.org/10.5255/UKDA-SN-854226).','andersen bentzen dalgaard sharp 2017');
INSERT INTO "sources" VALUES('banerjee-iyer-2005','Banerjee and Iyer 2005','Banerjee, Abhijit, and Lakshmi Iyer. 2005. “History, Institutions, and Economic Performance: The Legacy of Colonial Land Tenure Systems in India”. *American Economic Review* 95 (4): 1190–1213. [doi:10.1257/0002828054825574](https://doi.org/10.1257/0002828054825574). Replication package: [doi:10.3886/E116059V1](https://doi.org/10.3886/E116059V1).','banerjee iyer 2005');
INSERT INTO "sources" VALUES('markevich-zhuravskaya-2018','Markevich and Zhuravskaya 2018','Markevich, Andrei, and Ekaterina Zhuravskaya. 2018. “The Economic Effects of the Abolition of Serfdom: Evidence from the Russian Empire”. *American Economic Review* 108 (4–5): 1074–1117. [doi:10.1257/aer.20160144](https://doi.org/10.1257/aer.20160144). Replication package: [doi:10.3886/E113121V1](https://doi.org/10.3886/E113121V1).','markevich zhuravskaya 2018');
INSERT INTO "sources" VALUES('acemoglu-restrepo-2019','Acemoglu and Restrepo 2019','Acemoglu, Daron, and Pascual Restrepo. 2019. “Automation and New Tasks: How Technology Displaces and Reinstates Labor”. *Journal of Economic Perspectives* 33 (2): 3–30. [doi:10.1257/jep.33.2.3](https://doi.org/10.1257/jep.33.2.3). Replication package: [doi:10.3886/E114030V1](https://doi.org/10.3886/E114030V1).','acemoglu restrepo 2019');
INSERT INTO "sources" VALUES('alesina-miano-stantcheva-2023','Alesina, Miano, and Stantcheva 2023','Alesina, Alberto, Armando Miano, and Stefanie Stantcheva. 2023. “Immigration and Redistribution”. *Review of Economic Studies* 90 (1): 1–39. [doi:10.1093/restud/rdac011](https://doi.org/10.1093/restud/rdac011). Replication package: [doi:10.5281/zenodo.5997521](https://doi.org/10.5281/zenodo.5997521).','alesina miano stantcheva 2023');
INSERT INTO "sources" VALUES('pascali-2017','Pascali 2017','Pascali, Luigi. 2017. “The Wind of Change: Maritime Technology, Trade, and Economic Development”. *American Economic Review* 107 (9): 2821–2854. [doi:10.1257/aer.20140832](https://doi.org/10.1257/aer.20140832). Replication package: [doi:10.3886/E112994V1](https://doi.org/10.3886/E112994V1).','pascali 2017');
INSERT INTO "sources" VALUES('nakamura-steinsson-2014','Nakamura and Steinsson 2014','Nakamura, Emi, and Jón Steinsson. 2014. “Fiscal Stimulus in a Monetary Union: Evidence from US Regions”. *American Economic Review* 104 (3): 753–792. [doi:10.1257/aer.104.3.753](https://doi.org/10.1257/aer.104.3.753). Replication package: [doi:10.3886/E112744V1](https://doi.org/10.3886/E112744V1).','nakamura steinsson 2014');
INSERT INTO "sources" VALUES('koudijs-voth-2016','Koudijs and Voth 2016','Koudijs, Peter, and Hans-Joachim Voth. 2016. “Leverage and Beliefs: Personal Experience and Risk-Taking in Margin Lending”. *American Economic Review* 106 (11): 3367–3400. [doi:10.1257/aer.20140259](https://doi.org/10.1257/aer.20140259). Replication package: [doi:10.3886/E112978V1](https://doi.org/10.3886/E112978V1).','koudijs voth 2016');
INSERT INTO "sources" VALUES('enke-2019','Enke 2019','Enke, Benjamin. 2019. “Kinship, Cooperation, and the Evolution of Moral Systems”. *Quarterly Journal of Economics* 134 (2): 953–1019. [doi:10.1093/qje/qjz001](https://doi.org/10.1093/qje/qjz001). Replication package: [doi:10.7910/DVN/JX1OIU](https://doi.org/10.7910/DVN/JX1OIU).','enke 2019');
INSERT INTO "sources" VALUES('michalopoulos-papaioannou-2016','Michalopoulos and Papaioannou 2016','Michalopoulos, Stelios, and Elias Papaioannou. 2016. “The Long-Run Effects of the Scramble for Africa”. *American Economic Review* 106 (7): 1802–1848. [doi:10.1257/aer.20131311](https://doi.org/10.1257/aer.20131311). Replication package: [doi:10.3886/E112954V1](https://doi.org/10.3886/E112954V1).','michalopoulos papaioannou 2016');
INSERT INTO "sources" VALUES('eggers-etal-2015','Eggers et al. 2015','Eggers, Andrew C., Anthony Fowler, Jens Hainmueller, Andrew B. Hall, and James M. Snyder. 2015. “On the Validity of the Regression Discontinuity Design for Estimating Electoral Effects: New Evidence from Over 40,000 Close Races”. *American Journal of Political Science* 59 (1): 259–274. [doi:10.1111/ajps.12127](https://doi.org/10.1111/ajps.12127). Replication package: [doi:10.7910/DVN/24937](https://doi.org/10.7910/DVN/24937).','eggers fowler hainmueller hall snyder 2015');
INSERT INTO "sources" VALUES('matranga-2024','Matranga 2024','Matranga, Andrea. 2024. “The Ant and the Grasshopper: Seasonality and the Invention of Agriculture”. *Quarterly Journal of Economics* 139 (3): 1467–1504. [doi:10.1093/qje/qjae012](https://doi.org/10.1093/qje/qjae012). Replication package: [doi:10.7910/DVN/WWYKMN](https://doi.org/10.7910/DVN/WWYKMN).','matranga 2024');
INSERT INTO "sources" VALUES('bernini-etal-2025','Bernini et al. 2025','Bernini, Andrea, Giovanni Facchini, Marco Tabellini, and Cecilia Testa. 2025. “Black Empowerment and White Mobilization: The Effects of the Voting Rights Act”. *Journal of Political Economy* 133 (10): 3078–3131. [doi:10.1086/736766](https://doi.org/10.1086/736766). Replication package: [doi:10.7910/DVN/HIY143](https://doi.org/10.7910/DVN/HIY143).','bernini facchini tabellini testa 2025');
INSERT INTO "sources" VALUES('chen-kung-ma-2020','Chen, Kung, and Ma 2020','Chen, Ting, James Kai-sing Kung, and Chicheng Ma. 2020. “Long Live Keju! The Persistent Effects of China’s Civil Examination System”. *Economic Journal* 130 (631): 2030–2064. [doi:10.1093/ej/ueaa043](https://doi.org/10.1093/ej/ueaa043).','chen kung ma 2020');
INSERT INTO "sources" VALUES('cantoni-dittmar-yuchtman-2018','Cantoni, Dittmar, and Yuchtman 2018','Cantoni, Davide, Jeremiah Dittmar, and Noam Yuchtman. 2018. “Religious Competition and Reallocation: The Political Economy of Secularization in the Protestant Reformation”. *Quarterly Journal of Economics* 133 (4): 2037–2096. [doi:10.1093/qje/qjy011](https://doi.org/10.1093/qje/qjy011). Replication package: [doi:10.7910/DVN/QULALN](https://doi.org/10.7910/DVN/QULALN).','cantoni dittmar yuchtman 2018');
INSERT INTO "sources" VALUES('matranga-natkhov-2026','Matranga and Natkhov 2026','Matranga, Andrea, and Timur Natkhov. 2026. “All Along the Watchtower: Military Landholders and Serfdom Consolidation in Early Modern Russia”. *Review of Economic Studies* 93 (4): 2784–2818. [doi:10.1093/restud/rdaf095](https://doi.org/10.1093/restud/rdaf095). Replication package: [doi:10.5281/zenodo.15801748](https://doi.org/10.5281/zenodo.15801748).','matranga natkhov 2026');
INSERT INTO "sources" VALUES('jedwab-johnson-koyama-2022','Jedwab, Johnson, and Koyama 2022','Jedwab, Remi, Noel D. Johnson, and Mark Koyama. 2022. “The Economic Impact of the Black Death”. *Journal of Economic Literature* 60 (1): 132–178. [doi:10.1257/jel.20201639](https://doi.org/10.1257/jel.20201639). Replication package: [doi:10.3886/E120682V1](https://doi.org/10.3886/E120682V1).','jedwab johnson koyama 2022');
INSERT INTO "sources" VALUES('kuhn-schularick-steins-2020','Kuhn, Schularick, and Steins 2020','Kuhn, Moritz, Moritz Schularick, and Ulrike I. Steins. 2020. “Income and Wealth Inequality in America, 1949–2016”. *Journal of Political Economy* 128 (9): 3469–3519. [doi:10.1086/708815](https://doi.org/10.1086/708815).','kuhn schularick steins 2020');
INSERT INTO "sources" VALUES('spolaore-wacziarg-2009','Spolaore and Wacziarg 2009','Spolaore, Enrico, and Romain Wacziarg. 2009. “The Diffusion of Development”. *Quarterly Journal of Economics* 124 (2): 469–529. [doi:10.1162/qjec.2009.124.2.469](https://doi.org/10.1162/qjec.2009.124.2.469). Replication package: [doi:10.7910/DVN/TNCU8K](https://doi.org/10.7910/DVN/TNCU8K).','spolaore wacziarg 2009');
INSERT INTO "sources" VALUES('spolaore-wacziarg-2018','Spolaore and Wacziarg 2018','Spolaore, Enrico, and Romain Wacziarg. 2018. “Ancestry and Development: New Evidence”. *Journal of Applied Econometrics* 33 (5): 748–762. [doi:10.1002/jae.2633](https://doi.org/10.1002/jae.2633). Replication package: [doi:10.15456/jae.2022326.0709294328](https://doi.org/10.15456/jae.2022326.0709294328).','spolaore wacziarg 2018');
INSERT INTO "sources" VALUES('schulz-etal-2019','Schulz et al. 2019','Schulz, Jonathan F., Duman Bahrami-Rad, Jonathan P. Beauchamp, and Joseph Henrich. 2019. “The Church, Intensive Kinship, and Global Psychological Variation”. *Science* 366 (6466): eaau5141. [doi:10.1126/science.aau5141](https://doi.org/10.1126/science.aau5141). Replication package: [doi:10.5061/dryad.2rbnzs7hs](https://doi.org/10.5061/dryad.2rbnzs7hs).','schulz bahrami-rad beauchamp henrich 2019');
INSERT INTO "sources" VALUES('hassell-holbein-2025','Hassell and Holbein 2025','Hassell, Hans J. G., and John B. Holbein. 2025. “Navigating Potential Pitfalls in Difference-in-Differences Designs: Reconciling Conflicting Findings on Mass Shootings’ Effect on Electoral Outcomes”. *American Political Science Review* 119 (1): 240–260. [doi:10.1017/s0003055424000108](https://doi.org/10.1017/s0003055424000108). Replication package: [doi:10.7910/DVN/GH69TI](https://doi.org/10.7910/DVN/GH69TI).','hassell holbein 2025');
INSERT INTO "sources" VALUES('galor-ozak-2016','Galor and Özak 2016','Galor, Oded, and Ömer Özak. 2016. “The Agricultural Origins of Time Preference”. *American Economic Review* 106 (10): 3064–3103. [doi:10.1257/aer.20150020](https://doi.org/10.1257/aer.20150020). Replication package: [doi:10.3886/E113035V1](https://doi.org/10.3886/E113035V1).','galor ozak 2016');
INSERT INTO "sources" VALUES('alsan-2015','Alsan 2015','Alsan, Marcella. 2015. “The Effect of the TseTse Fly on African Development”. *American Economic Review* 105 (1): 382–410. [doi:10.1257/aer.20130604](https://doi.org/10.1257/aer.20130604). Replication package: [doi:10.3886/E112921V1](https://doi.org/10.3886/E112921V1).','alsan 2015');
INSERT INTO "sources" VALUES('nunn-qian-2011','Nunn and Qian 2011','Nunn, Nathan, and Nancy Qian. 2011. “The Potato’s Contribution to Population and Urbanization: Evidence from a Historical Experiment”. *Quarterly Journal of Economics* 126 (2): 593–650. [doi:10.1093/qje/qjr009](https://doi.org/10.1093/qje/qjr009). Replication package: [doi:10.7910/DVN/4RUFZ0](https://doi.org/10.7910/DVN/4RUFZ0).','nunn qian 2011');
INSERT INTO "sources" VALUES('dell-jones-olken-2012','Dell, Jones, and Olken 2012','Dell, Melissa, Benjamin F. Jones, and Benjamin A. Olken. 2012. “Temperature Shocks and Economic Growth: Evidence from the Last Half Century”. *American Economic Journal: Macroeconomics* 4 (3): 66–95. [doi:10.1257/mac.4.3.66](https://doi.org/10.1257/mac.4.3.66). Replication package: [doi:10.3886/E114251V1](https://doi.org/10.3886/E114251V1).','dell jones olken 2012');
INSERT INTO "sources" VALUES('heblich-trew-zylberberg-2021','Heblich, Trew, and Zylberberg 2021','Heblich, Stephan, Alex Trew, and Yanos Zylberberg. 2021. “East-Side Story: Historical Pollution and Persistent Neighborhood Sorting”. *Journal of Political Economy* 129 (5): 1508–1552. [doi:10.1086/713101](https://doi.org/10.1086/713101).','heblich trew zylberberg 2021');
INSERT INTO "sources" VALUES('vandolder-etal-2015','van Dolder et al. 2015','van Dolder, Dennie, Martijn J. van den Assem, Colin F. Camerer, and Richard H. Thaler. 2015. “Standing United or Falling Divided? High Stakes Bargaining in a TV Game Show”. *American Economic Review* 105 (5): 402–407. [doi:10.1257/aer.p20151017](https://doi.org/10.1257/aer.p20151017). Replication package: [doi:10.3886/E113363V1](https://doi.org/10.3886/E113363V1).','van dolder van den assem camerer thaler 2015');
INSERT INTO "sources" VALUES('drelichman-vidalrobert-voth-2021','Drelichman, Vidal-Robert, and Voth 2021','Drelichman, Mauricio, Jordi Vidal-Robert, and Hans-Joachim Voth. 2021. “The Long-Run Effects of Religious Persecution: Evidence from the Spanish Inquisition”. *Proceedings of the National Academy of Sciences* 118 (33): e2022881118. [doi:10.1073/pnas.2022881118](https://doi.org/10.1073/pnas.2022881118). Replication package: [doi:10.3886/E143781V1](https://doi.org/10.3886/E143781V1).','drelichman vidal-robert voth 2021');
INSERT INTO "sources" VALUES('adao-kolesar-morales-2019','Adão, Kolesár, and Morales 2019','Adão, Rodrigo, Michal Kolesár, and Eduardo Morales. 2019. “Shift-Share Designs: Theory and Inference”. *Quarterly Journal of Economics* 134 (4): 1949–2010. [doi:10.1093/qje/qjz025](https://doi.org/10.1093/qje/qjz025).','adao kolesar morales 2019');
INSERT INTO "sources" VALUES('conley-hansen-rossi-2012','Conley, Hansen, and Rossi 2012','Conley, Timothy G., Christian B. Hansen, and Peter E. Rossi. 2012. “Plausibly Exogenous”. *Review of Economics and Statistics* 94 (1): 260–272. [doi:10.1162/rest_a_00139](https://doi.org/10.1162/rest_a_00139).','conley hansen rossi 2012');
INSERT INTO "sources" VALUES('hoechle-2007','Hoechle 2007','Hoechle, Daniel. 2007. “Robust Standard Errors for Panel Regressions with Cross-Sectional Dependence”. *Stata Journal* 7 (3): 281–312. [doi:10.1177/1536867x0700700301](https://doi.org/10.1177/1536867x0700700301).','hoechle 2007');
INSERT INTO "sources" VALUES('borusyak-hull-jaravel-2022','Borusyak, Hull, and Jaravel 2022','Borusyak, Kirill, Peter Hull, and Xavier Jaravel. 2022. “Quasi-Experimental Shift-Share Research Designs”. *Review of Economic Studies* 89 (1): 181–213. [doi:10.1093/restud/rdab030](https://doi.org/10.1093/restud/rdab030).','borusyak hull jaravel 2022');
INSERT INTO "sources" VALUES('goldsmithpinkham-sorkin-swift-2020','Goldsmith-Pinkham, Sorkin, and Swift 2020','Goldsmith-Pinkham, Paul, Isaac Sorkin, and Henry Swift. 2020. “Bartik Instruments: What, When, Why, and How”. *American Economic Review* 110 (8): 2586–2624. [doi:10.1257/aer.20181047](https://doi.org/10.1257/aer.20181047).','goldsmith-pinkham sorkin swift 2020');
INSERT INTO "sources" VALUES('borusyak-jaravel-spiess-2024','Borusyak, Jaravel, and Spiess 2024','Borusyak, Kirill, Xavier Jaravel, and Jann Spiess. 2024. “Revisiting Event-Study Designs: Robust and Efficient Estimation”. *Review of Economic Studies* 91 (6): 3253–3285. [doi:10.1093/restud/rdae007](https://doi.org/10.1093/restud/rdae007).','borusyak jaravel spiess 2024');
INSERT INTO "sources" VALUES('sun-abraham-2021','Sun and Abraham 2021','Sun, Liyang, and Sarah Abraham. 2021. “Estimating Dynamic Treatment Effects in Event Studies with Heterogeneous Treatment Effects”. *Journal of Econometrics* 225 (2): 175–199. [doi:10.1016/j.jeconom.2020.09.006](https://doi.org/10.1016/j.jeconom.2020.09.006).','sun abraham 2021');
INSERT INTO "sources" VALUES('callaway-santanna-2021','Callaway and Sant’Anna 2021','Callaway, Brantly, and Pedro H. C. Sant’Anna. 2021. “Difference-in-Differences with Multiple Time Periods”. *Journal of Econometrics* 225 (2): 200–230. [doi:10.1016/j.jeconom.2020.12.001](https://doi.org/10.1016/j.jeconom.2020.12.001).','callaway sant''anna 2021');
INSERT INTO "sources" VALUES('anderson-2008','Anderson 2008','Anderson, Michael L. 2008. “Multiple Inference and Gender Differences in the Effects of Early Intervention: A Reevaluation of the Abecedarian, Perry Preschool, and Early Training Projects”. *Journal of the American Statistical Association* 103 (484): 1481–1495. [doi:10.1198/016214508000000841](https://doi.org/10.1198/016214508000000841).','anderson 2008');
INSERT INTO "sources" VALUES('conley-1999','Conley 1999','Conley, Timothy G. 1999. “GMM Estimation with Cross Sectional Dependence”. *Journal of Econometrics* 92 (1): 1–45. [doi:10.1016/s0304-4076(98)00084-0](https://doi.org/10.1016/s0304-4076(98)00084-0).','conley 1999');
INSERT INTO "sources" VALUES('roodman-2009','Roodman 2009','Roodman, David. 2009. “How to Do xtabond2: An Introduction to Difference and System GMM in Stata”. *Stata Journal* 9 (1): 86–136. [doi:10.1177/1536867x0900900106](https://doi.org/10.1177/1536867x0900900106).','roodman 2009');
INSERT INTO "sources" VALUES('roodman-etal-2019','Roodman et al. 2019','Roodman, David, Morten Ørregaard Nielsen, James G. MacKinnon, and Matthew D. Webb. 2019. “Fast and Wild: Bootstrap Inference in Stata Using boottest”. *Stata Journal* 19 (1): 4–60. [doi:10.1177/1536867x19830877](https://doi.org/10.1177/1536867x19830877).','roodman nielsen mackinnon webb 2019');
INSERT INTO "sources" VALUES('hess-2017','Heß 2017','Heß, Simon. 2017. “Randomization Inference with Stata: A Guide and Software”. *Stata Journal* 17 (3): 630–651. [doi:10.1177/1536867x1701700306](https://doi.org/10.1177/1536867x1701700306).','hess 2017');
INSERT INTO "sources" VALUES('hsiang-2010','Hsiang 2010','Hsiang, Solomon M. 2010. “Temperatures and Cyclones Strongly Associated with Economic Production in the Caribbean and Central America”. *Proceedings of the National Academy of Sciences* 107 (35): 15367–15372. [doi:10.1073/pnas.1009510107](https://doi.org/10.1073/pnas.1009510107).','hsiang 2010');
INSERT INTO "sources" VALUES('oster-2019','Oster 2019','Oster, Emily. 2019. “Unobservable Selection and Coefficient Stability: Theory and Evidence”. *Journal of Business & Economic Statistics* 37 (2): 187–204. [doi:10.1080/07350015.2016.1227711](https://doi.org/10.1080/07350015.2016.1227711).','oster 2019');
INSERT INTO "sources" VALUES('dechaisemartin-dhaultfoeuille-2020','de Chaisemartin and D’Haultfœuille 2020','de Chaisemartin, Clément, and Xavier D’Haultfœuille. 2020. “Two-Way Fixed Effects Estimators with Heterogeneous Treatment Effects”. *American Economic Review* 110 (9): 2964–2996. [doi:10.1257/aer.20181169](https://doi.org/10.1257/aer.20181169).','de chaisemartin d''haultfoeuille 2020');
INSERT INTO "sources" VALUES('newey-1987','Newey 1987','Newey, Whitney K. 1987. “Efficient Estimation of Limited Dependent Variable Models with Endogenous Explanatory Variables”. *Journal of Econometrics* 36 (3): 231–250. [doi:10.1016/0304-4076(87)90001-7](https://doi.org/10.1016/0304-4076(87)90001-7).','newey 1987');
INSERT INTO "sources" VALUES('schwab-etal-2020','Schwab et al. 2020','Schwab, Benjamin, Sarah Janzen, Nicholas P. Magnan, and William M. Thompson. 2020. “Constructing a Summary Index Using the Standardized Inverse-Covariance Weighted Average of Indicators”. *Stata Journal* 20 (4): 952–964. [doi:10.1177/1536867x20976325](https://doi.org/10.1177/1536867x20976325).','schwab janzen magnan thompson 2020');
INSERT INTO "sources" VALUES('huning-wolf-2026','Huning and Wolf 2026','Huning, Thilo R., and Nikolaus Wolf. 2026. “How Britain Unified Germany: Trade Routes and the Formation of the Zollverein”. *Journal of Economic History* 86 (1): 109–145. [doi:10.1017/s0022050725101083](https://doi.org/10.1017/s0022050725101083). Replication package: [doi:10.3886/E230581V1](https://doi.org/10.3886/E230581V1).','huning wolf 2026');
INSERT INTO "sources" VALUES('acemoglu-restrepo-2018','Acemoglu and Restrepo 2018','Acemoglu, Daron, and Pascual Restrepo. 2018. “The Race between Man and Machine: Implications of Technology for Growth, Factor Shares, and Employment”. *American Economic Review* 108 (6): 1488–1542. [doi:10.1257/aer.20160696](https://doi.org/10.1257/aer.20160696). Replication package: [doi:10.3886/E113138V1](https://doi.org/10.3886/E113138V1).','acemoglu restrepo 2018');
INSERT INTO "sources" VALUES('acemoglu-restrepo-2022','Acemoglu and Restrepo 2022','Acemoglu, Daron, and Pascual Restrepo. 2022. “Tasks, Automation, and the Rise in U.S. Wage Inequality”. *Econometrica* 90 (5): 1973–2016. [doi:10.3982/ECTA19815](https://doi.org/10.3982/ECTA19815).','acemoglu restrepo 2022');
INSERT INTO "sources" VALUES('greenberg-wasserman-weber-2026','Greenberg, Wasserman, and Weber 2026','Greenberg, Kyle, Melanie Wasserman, and E. Anna Weber. 2026. “The Effects of Gender Integration on Men: Evidence from the U.S. Military”. *Quarterly Journal of Economics* 141 (3): 2423–2498. [doi:10.1093/qje/qjag016](https://doi.org/10.1093/qje/qjag016). Replication package: [doi:10.7910/DVN/COQ8RM](https://doi.org/10.7910/DVN/COQ8RM).','greenberg wasserman weber 2026');
PRAGMA writable_schema=OFF;
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('proposals',446);
COMMIT;
