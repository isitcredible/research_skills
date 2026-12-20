# Stata conventions a translation must reproduce

Learned from about 45 real replication packages translated to R and checked against fresh Stata output at tight numerical tolerances (b 1e-6, se 1e-5, scalars 1e-6 relative). Read this before translating; SKILL.md's checklist is the short form.

**How to read an entry.** Each lesson gives the rule, the commands it applies to, where a working R implementation lives, the evidence, and a confidence grade:
- **CONFIRMED**: a package that passes the gate depends on it, or passes only through a waiver whose stated reason is this mechanism.
- **TENTATIVE**: stated in code or notes, but no passing record isolates it.

`lib/common.R` (with its Python twin `lib/common.py`) is the bundled port library: every `- R:` line names the library function to call. Replication packages in `- Evidence:` are cited by the paper they replicate (full references, with package DOIs, at the end), and test cases by case id (`ols-regress-core`, `fe-areg-core`, etc.); `EXPECTED` is a package's list of approved waivers.

**What the gate does and does not prove.**
1. Scalars are compared only when the translation emits them. Emit `e()` scalars wherever you can, or their conventions go unchecked.
2. Columns marked `o.` or `#b.`, or with b = 0 and se = 0, are ignored. A different omitted member still fails, because the reference's surviving member then shows as missing on the R side.
3. `_cons` is skipped for areg, xtreg, reghdfe and ivreghdfe.
4. The reference run is not the authors' environment. It runs under `set type double` and harvests only estimation commands (J2, J5).

**Policy on chasing Stata's arbitrary choices.** When Stata's result depends on an arbitrary internal choice (which member of a tied collinear group it omits, how it orders tied sort keys), translate deterministically and waive the affected records with evidence. Do not pick a rule, or hard-code a column list, because it happens to reproduce the reference: that is fitting to the answer, and it fails on the next dataset.

> Generated from `ports.sqlite` by `scripts/ports.py render`; edit the database, not this file. Query it with `scripts/ports.py cmd <command>` or `scripts/ports.py search <words>`.

## A. Collinearity and omitted (`o.`) columns

**A1. When collinearity comes from factor-variable terms or from ado-level screens, run a sequential sweep with `_cons` kept first, ordered by term degree, then varlist position, with base-carrying cells last.**
- Rule: order the columns as below, then omit a column iff it lies in the span of `_cons` plus the columns already kept. The LATER-tried member of a dependency is the one omitted. For areg the order is `[_cons, absorb dummies, X]`.
- Order of the pass for fv varlists (`regress`, `_rmcoll`):
 - Terms by degree (number of elements in the term) first, then by varlist position: `regress y i.g#i.h i.g` posts what `regress y i.g i.g#i.h` posts, and `ibn.g#i.h dup` keeps `dup` (degree 1) and omits the collinear cell `2o.g#3o.h`.
 - Within one degree, varlist position decides: `i.hn i.g` with hn nested in g omits `4o.g`.
 - Inside a pure-factor term one of whose factors has a main effect in the model, and in every factor×continuous term (B4), the cells that carry a base level are tried LAST and so are the ones omitted: `i.g i.h i.g#i.h` (and `i.g##i.h`) omits `1b.g#2o.h 1b.g#3o.h 2o.g#1b.h 3o.g#1b.h 4o.g#1b.h`. With no main effect in the model the expansion order stands, and only the base cell and empty cells are out. A `bn` level (from `ibn.`) does not join the base-last group.
 - Plain (non-fv) variables are all degree 1, so for them this reduces to varlist order.
- ML commands use the sequential pass on PLAIN varlists too: with x3 = x1 + x2 on one scale, `ologit`, `oprobit`, `logit`, `poisson`, `tobit`, `nbreg`, `clogit` post `x1 x2 o.x3`, while `regress` (pivot sweep, A2) posts `o.x1 x2 x3` on the same data (cases adv-ologit-f, adv-heckman-b). `ivprobit` decides the omission instruments-first on the joint list (exogenous + instruments) and omits the column in BOTH equations: x3 = x1 + z1 omits x3 (an exogenous-first pass would omit z1, cases adv-ivprobit-c/d). R: `stata_ml_design()` (module stata_perfect_pred) = `stata_rmcoll()` expansion + the sequential pass + Stata's names.
- Version control: under `version` 10.x or earlier, `areg` does NOT use this order. Its omissions are order-independent, as in A2: sweep the demeaned cross-product, with each column's tolerance relative to its raw centred sum of squares (relative to the demeaned one, time-invariant columns survive as noise). From `version 11` on, `areg` follows the in-order rule above. Exact duplicates (the same variable twice) lose the later copy under both versions; when diagonals tie to rounding, the pick can flip (A4).
- Not reproduced: a plain variable that duplicates a cell with no main effect (`i.g#i.h z43`). Stata omits the cell `4.g#3.h` and keeps `z43`.
- Applies to: `regress` with `i.`/`c.#i.` terms; `areg`; `ivregress` (`_rmcoll` on the regressor list, then Z); `logit`/`probit` (`_rmcoll`); `xtreg` explicit regressors; `ivreg28`'s `_rmcollright` on `[_cons, exexog, inexog]`. Not `_rmcoll, forcedrop` on plain variables (A3). The order is shared; the tolerance is not: `regress` with a factor term, `areg` and `xtreg, fe` drop at 1e-8 of the centred (within) diagonal, `_rmcoll` and the commands that call it (`logit`, `probit`, `poisson`, `qreg`, `ivregress`, `newey`) at 1e-9 of the uncentred diagonal (A3).
- R: `stata_rmcoll()` in the library (Python twin `stata_rmcoll`) expands factor terms and runs the sequential pass in `(degree, varlist position, base-carrying cells last)` order, with `absorb =` for absorbed indicators; `stata_areg(..., version = )` and `xtreg_fe_stata(..., version = )` apply the `version >= 11` vs `< 11` switch automatically.
- Evidence (CONFIRMED):
 - Nunn and Qian 2011, Alsan 2015: Nunn and Qian 2011 sets `version 10.1`; across 95 `xi: areg` records the in-order sweep gave 22 wrong picks in one record, and the A2 sweep reproduced every record without tied diagonals. That still leaves 19–23 of the paper's 109 records with exactly tied or tolerance-edge groups, each needing an A4 waiver (re-run 2026-11-08: the 12 Table 3 cut-off windows, whose balanced panels give identical diagonals; Table 7's `i.year*cont_*`; Europe's `i.year*i.isocode`; France's `i.BIRTHDEC*i.REGION`).
 - Fixture case ols-rmcoll (R and Python 10/10).
 - Verified in Bernini et al. 2025 ("_cons-first varlist-order flag-on-collapse, NOT magnitude-pivot"); Nakamura and Steinsson 2014; Markevich and Zhuravskaya 2018.
 - Green packages that use it: Nakamura and Steinsson 2014 (100/100); Michalopoulos and Papaioannou 2016 (62/62); Bernini et al. 2025 (273/273); Markevich and Zhuravskaya 2018 (11/11); Enke 2019 (181/181); Dippel 2014; Becker and Pascali 2019.
 - Chaney 2013: `logit … y1-y5 greaterthan5` drops `greaterthan5`.
 - Screen findings on Nunn and Qian 2014: "`_rmcoll` itself drops later-positioned members — verified".

**A2. When plain (non-fv) variables are collinear inside compiled `_regress`, the omission is order-independent. Reproduce it with a max-diagonal symmetric sweep.**
- Rule: sweep the cross-product pivoting on the largest remaining diagonal. Flag a column when its residual diagonal is ≤ 1e-9 × its OWN original diagonal; use a per-column tolerance, not a global-max one.
- For `regress`, sweep the CENTRED (deviation) cross-product, so `_cons` is never a candidate, and rebuild `_cons` and its V row afterwards by partitioned inverse.
- For old `ivreg`, sweep the RAW X'X with `_cons` as an ordinary but force-kept column.
- Applies to: `areg` under `version` 10.x or earlier (A1); `regress` and `xi: regress` with `_I*`/user dummies, old `ivreg`, `xtreg`'s internal syminv (applied to the demeaned X), and the screen inside `reg2hdfespatial`.
- Counter-example: commands that run `_rmcoll` in varlist order (ivreg2, ivregress, qreg, weakiv, ivreg28, and reghdfe's ordered invsym after partialling) omit the LATER member (A1): of `x1 x2 x3` with x3 = x1 − 2·x2 they omit x3, where `regress` omits x2.
- R: `stata_rmcoll()` in the library (on plain varlists without factor terms or `absorb =`), `syminv_keep()` (max-diagonal symmetric sweep on a cross-product matrix, per-column tolerance `1e-9`), and `stata_invsym()`. Called automatically by `stata_reg()`, `stata_areg(..., version = 10)` and `xtreg_fe_stata(..., version = 10)`.
- Evidence (CONFIRMED):
 - Screen findings on Nunn and Qian 2014: "Varlist order does NOT affect picks … max-diag-style screen".
 - Green packages: Squicciarini and Voigtländer 2015 (204/204); Matranga 2024 (23/23); Spolaore and Wacziarg 2009, 2018 (74/74, `screen_X` uses `syminv_keep`); Banerjee and Iyer 2005; Nunn and Qian 2014; Andersen et al. 2017; Markevich and Zhuravskaya 2018 (`xtreg`).
 - The per-column tolerance fix came from Banerjee and Iyer 2005.

**A3. Which collinearity rule applies: fv terms take the sequential sweep (A1); plain `_rmcoll` is in order at 1e-9 of the uncentred diagonal; compiled `_regress`/`invsym` and `_rmcoll, forcedrop` on plain variables take a magnitude pivot.**
- Rule:
 - fv-notation terms: the sequential sweep in A1's order (degree, position, base-carrying cells last).
 - `_rmcoll …, forcedrop` (abbreviated `force`, as ebalance calls it) on plain variables: a PIVOTED sweep on the RAW scale. At each step keep the variable with the largest remaining residual sum of squares after the constant and the variables already kept. Drop a variable whose residual falls below 1e-9 of its own variance (1−R² ≤ 7.5e-10 dropped, ≥ 1.06e-9 kept). Exact duplicates: the EARLIER variable wins the tie. Form the pivot matrix as `cross(X,X) − s s'/n` in double, not by centring first, because the sign of a 1e-13 difference decides some picks.
 - Plain-variable dependencies resolved inside compiled `_regress` or `invsym`: the magnitude rule (A2).
 - Plain-variable `_rmcoll` WITHOUT `forcedrop`: IN ORDER. `_cons` first, then the columns in varlist order; a column goes when its pivot is below 1e-9 of its UNCENTRED (weighted) diagonal Σw·x², which is invsym's test without the pivoting. `_rmcoll x1 x2 x3` with x3 = x1 + x2 omits x3, and `x3 x1 x2` omits x2 (`regress` omits x2 in the first). A column with 1 − R² = 1.2e-9 on the column before it is kept, one at 1e-9 dropped. Not shift-invariant: with x1 = 1000 + N(0,1) the cut moves to 1 − R² ≈ 1e-3 (kept at 1.1e-3, dropped at 9e-4). `r(k_omitted)` counts base levels as well as omitted columns.
- The three tolerances, by command (verified on StataNow 19.5):

 | rule | tolerance | commands |
 |---|---|---|
 | pivot sweep (A2) | 1e-9 of the centred diagonal (uncentred under `noconstant`), largest pivot first | `regress` on a plain varlist |
 | in order (A1), regress's | 1e-8 of the centred (within) diagonal, shift-invariant | `regress` with a factor term, `areg`, `xtreg, fe` |
 | in order (A1), `_rmcoll`'s | 1e-9 of the uncentred diagonal | `_rmcoll` itself, `newey`, `logit`, `probit`, `poisson`, `qreg`, `ivregress` |

 At 1 − R² = 5e-9 every command in the last row, and `ivreg2`, keeps the column; regress-with-a-factor, `areg` and `xtreg, fe` drop it. `ivreg2` runs its own in-order invsym sweep on the DEMEANED cross-product (G5), so its tolerance is relative to the centred diagonal; the shifted-x probe was read for `_rmcoll` and `newey` only.
- ebalance.ado v1.5.5 runs `_rmcoll fvarlist if touse & D==0, force` (which decides what is balanced) and then `_rmcoll varlist …, expand` (labels only), so its printed labels can name the wrong variables (match-ebalance-a6: the row labelled x1 carries x2).
- Working procedure for a translator:
 1. fv terms → A1; `forcedrop` on plain variables → the pivot above; plain `_rmcoll` (called directly, or inside `newey`) → in order at 1e-9 of the uncentred diagonal.
 2. If the reference's `o.` set differs, try A2: centred for `regress`, raw for old `ivreg`.
 3. If only the identity of a member inside a tied group still differs, waive it (A4).
- R: `stata_rmcoll()` in the library selects A1 when any factor term or `absorb =` is present and A2 on plain varlists; `ebalance_stata()` implements `_rmcoll, forcedrop` on control-group moments. `stata_rmcoll(..., sequential = TRUE)` applies `_rmcoll`'s own rule (the table's last row; `newey_stata()` uses it); `sequential = NULL` (the default) is regress's choice and `FALSE` the pivot sweep whatever the varlist. Ports that sweep an uncentred cross-product with `_cons` forced first themselves (ivregress, qreg, weakiv, the xtreg IV paths, the ML `.ppred_dependent`) already apply the last row.
- Not reproduced: `newey` at the 1e-9 margin. With 1 − R² = 3e-9 it posts `o.xm` with b = 0 but a filled V row, so it applies a second check after `_rmcoll`; keep fixtures away from that margin (cases/adv-rmcoll-b/NOTES.md).
- Evidence: Bernini et al. 2025 (fv) needs A1 and A2 fails there; Squicciarini and Voigtländer 2015; Banerjee and Iyer 2005; Spolaore and Wacziarg 2009, 2018 (plain) use A2. Ashraf and Galor 2013; Koudijs and Voth 2016 both show in-order failing on plain variables. Fixture cases: library notes (probes on match-ebalance-a6 control rows: `x1 x2 x4 x3` drops x1 in all six orders tried; `x11 x1 x2` with x11 = x1 + 3·x2 drops x2; `x10 = .001·x1` keeps x1 in either order; a duplicate `x6 = x1` loses to the earlier variable; 30 random designs, port = Stata in all 30); cases match-ebalance, match-ebalance-a1–a4, a6, a3w. Plain `_rmcoll`: synth case adv-rmcoll-b (direct `_rmcoll` calls and `newey`; 10/10 R and Python, 32 diffs under the old centred 1e-8 rule).
- Confidence: CONFIRMED for each named rule, plain `_rmcoll` without `forcedrop` included (verified on Stata 19.5).

**A4. Do not chase the omitted member inside an exactly tied collinear group. Match the group and the count, and waive the member identity.**
- Rule: the member Stata picks depends on the floating-point path. Its choice varies with y on an identical X, and between Stata machines on identical data.
- Applies to: `xi:` dummy blocks whose sum equals `_cons` (base level absent from the sample), year/pair dummy traps, and duplicate columns.
- The omitted COUNT can differ as well, at the tolerance edge: Stata can keep an exactly collinear column. Nunn and Qian’s (2011) France `xi: reg … i.BIRTHDEC*i.REGION i.BIRTHYR i.TOWNBIRT` (version 10.1, about 1,700 columns) has 19 exact null directions (pivoted-QR |r_ii|/max ≈ 1e-19, the next 3.3e-6); the A2 sweep omits 19 and Stata 18, posting `e(rank)` 1643 below `df_m + 1` = 1718. rss, r2 and ll still match; `df_r` is one smaller, so every se is off by exactly sqrt((N−K_stata)/(N−K_port)) and F likewise. Waive with that evidence; never tune the tolerance to reproduce the count.
- Equal-weight dependencies under an invsym/sweep pivot (x3 = x1 + x2, a dummy trap, a full set of period dummies once differenced, `test x1 = x2` accumulated onto `test x1 x2`): the last two candidates' pivots tie exactly in exact arithmetic, and Stata's rounding decides which is dropped; no rule reproduces it (Mata `invsym()` on demeaned x1, z1, x3 = x1 + z1 dropped z1 in 39 of 60 draws and x1 in 21, unrelated to their variances). Synthetic cases must use distinct-magnitude weights (x3 = x1 + 2·x2) to be identifiable; on real data the mismatch is a reparametrisation of the collinear block only. `_rmcoll`'s sequential pass (A1) has no such tie.
- R: waiver lines in `EXPECTED`.
- Evidence (CONFIRMED, gate green via waiver):
 - Nunn and Qian 2011 France lines 37, 39, 64 and 66, in both the R and the Python translation (the count case).
 - `EXPECTED` of Andersen et al. 2017 (18); Banerjee and Iyer 2005 (8; "this machine's own Stata … also omits _Iyear_1979"); Nunn and Qian 2014 (A); Pascali 2017 (4); Koudijs and Voth 2016 (2); Tabellini 2020 (A).
 - Andersen et al. 2017, note `COLLINEARITY_MEMBER_SWAP.md` (the pick changes with y on the same X).

**A5. Never omit `_cons` in OLS-type commands.**
- Rule: if a screen flags `_cons`, re-sweep with `_cons` protected so that a regressor takes the flag.
- Applies to: `regress`, `xi: regress`, `areg`, old `ivreg`.
- R: `stata_rmcoll()` in the library (with `constant = TRUE`, the default) sweeps `_cons` first so it is never omitted.
- Evidence: Andersen et al. 2017; Nunn and Qian 2014 headers, green via waivers. CONFIRMED.

**A6. Stata's old `ivreg` and `regress` post omitted columns as zeros in `e(b)`/`e(V)`. Emit them as b = 0 (or drop them) rather than NA.**
- Applies to: `ivreg`, `regress`.
- R: `stata_reg()`, `stata_areg()`, `xtreg_fe_stata()`, `ivreg2_fit()`, `logit_stata()` and `probit_stata()` in the library post omitted and base columns as zero `o.`/`b.` rows in `b` and `V`; `dump_est()` drops `NA`, and `check.py` ignores 0/0 entries.
- Evidence: Nunn and Qian 2014 (green via waivers). CONFIRMED.

**A7. Under version ≤10 (`xi:`-prefixed `ivreg28` and `regress` in old-version context), all-zero columns are flagged first; each remaining exact dependency then drops the member with the smallest X'X diagonal (ties go to the last index). `_cons` is never the victim.**
- Applies to: `xi: reg`, `xi: ivreg28`.
- R: `stata_areg(..., version = 10)`, `xtreg_fe_stata(..., version = 10)` and `iv28_stata()` in the library.
- Evidence: Baten, Crayen, and Voth 2014 (36/36). CONFIRMED.

**A8. `ivreg28` coefficients come from a `mat accum` plus `syminv` path. On ill-conditioned dummy designs, replicate that path (syminv sweeping in reverse column order) rather than QR.**
- Applies to: `ivreg28`.
- R: `iv28_stata()`, `st_syminv()` and `stata_invsym()` in the library.
- Evidence: Baten, Crayen, and Voth 2014 (36/36). CONFIRMED.

**A9. A regressor that duplicates the dependent variable stays in the Stata model (b ≈ 1, all other coefficients ≈ 0). R's formula machinery silently removes it.**
- Rule: alias the right-hand-side copy and rename it back afterwards.
- Applies to: `regress`.
- R: `stata_reg()` in the library builds the design matrix directly (not through R's `formula`), so a regressor duplicating `y` stays in the model.
- Evidence: Eggers et al. 2015 (134/134). CONFIRMED.

**A10. Old `ivreg` screens only the EXCLUDED instruments with `_rmcoll`. All other collinearity is resolved inside compiled `_regress`, which sweeps Z'Z and then X'PzX.**
- Applies to: `ivreg`.
- R: `ivregress_2sls_stata(..., small = TRUE)` and `stata_rmcoll()` / `syminv_keep()` in the library.
- Evidence: Nunn and Qian 2014; Banerjee and Iyer 2005. CONFIRMED.

## B. Factor variables, `xi:`, names, abbreviations

**B1. Build `i.x` levels on the ESTIMATION SAMPLE.**
- Rule: the base is the lowest level present in the estimation sample (unless `ib#.`/`fvset` says otherwise). Name columns `<lev>.<var>` and the base `<lev>b.<var>`.
- Applies to: all commands that accept fv.
- R: `stata_rmcoll()` in the library (Python twin `stata_rmcoll`) builds `i.` levels and chooses the base on the estimation sample (`rows`).
- Evidence: Enke 2019; Schulz et al. 2019; Paker, Stephenson, and Wallis 2025 (all green). CONFIRMED.

**B2. Build `xi: i.x` dummies over the whole IN-MEMORY dataset, not the estimation sample.**
- Rule: the base is the smallest value (or `char <var>[omit]`). Nonnegative integers are coded by their values; a string, or a variable with any negative or non-integer value, is coded by rank 1..k in sort order (byte order for strings). Name dummies `_I` + first 9 characters of the variable + `_` + code. `""` and missing are not levels; a dummy is missing where its variable is.
- A level that is empty in the estimation sample still appears in `e(b)` as an omitted column, and community ados count it in K.
- After the dataset shrinks (`keep if`), `xi` renumbers.
- Applies to: the `xi:` prefix, `xi i.x`.
- R: `stata_xi()` in the library (Python twin `stata_xi`); pass it the in-memory data frame, not the estimation sample.
- Evidence: Baten, Crayen, and Voth 2014; Banerjee and Iyer 2005; Andersen et al. 2017; Matranga 2024 (`xi i.geogroup` "on the FULL collapsed data"); Schulz et al. 2019; probes and cases data-xi-1, fv-xi-regress in fixture suite (10/10 R and Python). CONFIRMED.

**B3. `xi:` expands only the `i.` terms of the varlist; everything else passes through verbatim.**
- Rule: `xi` interaction names are truncated as `_I` + first 3 characters of the categorical + `X` + first max(3, 6 − d) characters of the continuous variable + `_` + level, where d is the number of digits of the categorical's LARGEST level (1 digit: 5 characters, `_IlonXabcde_2`; 2 digits: 4; 3 or more: 3, `_IyeaXlnp_2000`). Main effects are `_I` + first 9 characters + `_` + level (`_Icountryco_2`).
- `xi: i.a*i.b` and `i.a*x` emit the main effects once, then the interactions with a outer.
- Stub collisions: when a later term truncates to a stub already in use, `xi` replaces the `_` after the stub with `a`, `b`, `c`, … for the second, third, … term: `_IyeaXln__1200` then `_IyeaXln_a1200`; `_IyeaXleg_1100` then `_IyeaXlega1100`, `_IyeaXlegb1100`. Main-effect stubs collide the same way (`_Icountryco_2`, then `_Icountrycoa2`).
- `i.year` repeated across terms (`i.year*x1 i.year*x2 i.year`) puts the same `_Iyear_*` variable in the varlist several times; only one copy is estimable (A1).
- Applies to: `xi:`.
- R: `stata_xi()` in the library (Python twin `stata_xi`): returns the data with the dummies and the expanded varlist in the order `xi` hands it to the command; `stata_unab()` for the non-`i.` tokens (wildcards, ranges, abbreviations).
- Evidence: Nakamura and Steinsson 2014 (100/100); Bernini et al. 2025; Nunn and Qian 2014. CONFIRMED; collisions and repeats from Nunn and Qian 2011, Alsan 2015. Stub lengths probed 2026-10-30 for 1- to 6-digit levels (fixture suite/verified against Stata x3.do); the earlier min(4, 7 − digits) rule was wrong for 1- and 3-digit levels.

**B4. `c.x#i.y` without an `i.y` main effect gets a column for EVERY level, including the base; when plain x is also in the model the base cell is omitted and posted `<lev>b.y#co.x`.**
- Rule: when this is redundant with a plain `x`, Stata omits the base-level cell. To get that, order the columns non-base first and base last before the sequential sweep (A1's base-last rule for factor×continuous terms).
- Names: the omitted base cell is `<lev>b.y#co.x`, with `b` on the factor and `co.` on the continuous element. `c.x1 i.g#c.x1` and `i.g##c.x1` post `1b.g#co.x1 2.g#c.x1 …`, and `ib(last).g##c.x1` posts `… 4b.g#co.x1`. The name is `<lev>b.y#c.x` only when the base slope is ESTIMATED, i.e. with no x main effect: `i.g#c.x1` → `1b.g#c.x1 2.g#c.x1 …`. A further duplicate of x is `o.`: `i.g##c.x1 x1b` → `1b.g#co.x1 … o.x1b`.
- The factor element is named first whatever the typed order: `c.x2#i.occ` posts `1b.occ#c.x2` (B8).
- Standard coefficient-comparison gates that skip zero `<n>b.` and `o.` columns will miss name discrepancies there; check coefficient names explicitly.
- Applies to: fv interactions.
- R: `stata_rmcoll()` in the library (Python twin `stata_rmcoll`) orders non-base cells before base cells in `c.x#i.y` terms and names omitted base cells `<lev>b.y#co.x`.
- Evidence: Bernini et al. 2025 (273/273, order). Fixture case ols-rmcoll (R and Python 10/10).

**B5. `i.a#i.b` without main effects includes every cell except the joint base cell (both levels at base).**
- Applies to: fv interactions.
- R: `stata_rmcoll()` in the library (Python twin `stata_rmcoll`).
- Evidence: Bernini et al. 2025. CONFIRMED.

**B6. Resolve variable-name abbreviations the way Stata does: an exact match first, else a UNIQUE prefix (error if ambiguous).**
- Rule: this applies inside `i.`, `cl()`, `absorb()` and generated-variable references too (e.g. `i.prov` resolves to `provid`).
- Applies to: every command.
- R: `stata_unab(df, tokens)` in the library (Python twin `stata_unab`).
- Evidence: Schulz et al. 2019 (1166/1166); Chen, Kung, and Ma 2020; Squicciarini and Voigtländer 2015; Paker, Stephenson, and Wallis 2023; Banerjee et al. 2015; Lennard and Paker 2026; Andersen et al. 2017; Acemoglu and Restrepo 2019; Alesina, Miano, and Stantcheva 2023; Eggers et al. 2015; Matranga 2024; Jedwab, Johnson, and Koyama 2022 — all green. CONFIRMED.

**B7. Varlist wildcards (`reg*`, `min_dist*`, `year_Iid*`) expand in DATASET column order, not alphabetical order.**
- Applies to: every command.
- R: `stata_unab(df, pattern)` and `stata_collapse()` in the library expand `*`, `?`, `~` and `a-b` ranges in dataset column order.
- Evidence: Autor et al. 2020; Banerjee and Iyer 2005; Markevich and Zhuravskaya 2018; Nunn and Puga 2012. CONFIRMED.

**B8. Dump coefficient names exactly as Stata writes them, factor-variable names included (factor elements first, `##` in binary-counting order, sticky bases).**
- Rule: `L.x`, `L2.x`, `F.x`; `(Intercept)` becomes `_cons`; strip fixest/ivreg2r backticks and the ivreg2r `fit_` prefix.
- The gate accepts `1.x` ≡ `x` and strips a single equation prefix.
- Factor-variable names follow Stata's expansion:
 - A cell lists its FACTOR elements first, then its continuous ones, each group in varlist order: `c.x2#i.occ` posts `1b.occ#c.x2 2.occ#c.x2 …`; `c.x##i.f` posts `1b.f#co.x 2.f#c.x`; `c.x#i.f#c.z` posts `1b.f#c.x#c.z`; `i.g#c.x#i.f` posts `1b.g#1b.f#c.x`. The cells are still enumerated with the first factor varying slowest.
 - `##` expands in binary-counting order: a, b, a#b, c, a#c, b#c, a#b#c, d, a#d, …; `c.x1##i.f##i.h##c.z` posts x1, f, x1#f, h, x1#h, f#h, x1#f#h, z, x1#z, f#z, x1#f#z, h#z, …. This is not "all main effects first". Only the posted order changes: the collinearity pass still takes terms by degree (A1).
 - A base is sticky: an explicit `ib#.`, `ib(first|last|freq|#k).` or `ibn.` on a variable is its base in every term, typed before or after it. `x1 ib(last).occ i.occ#c.x2` and `i.occ#c.x2 x1 ib(last).occ` both post `4b.occ#c.x2`; `i.occ#i.h ib2.h` posts `1b.occ#2b.h`; `i.occ ib2.occ` collapse into one term.
 - Two different explicit specs on one variable are r(198) "factor variable base category conflict", even when they name the same level (`ib1.` with `ib(first).`, `ib4.` with `ib(last).` on four levels, `ib(#2).` with `ib2.`); `ib(none).` and `ibn.` are one spec.
 - Inside an interaction a variable with no operator is a factor: `g#h` is `i.g#i.h`, `g##h` posts the main effects `1b.g 2.g …` too, `g#c.x` is `i.g#c.x`, and `x#g` with a continuous x is r(452). Alone, a bare variable stays continuous.
- Gate remark: a suite that compares names only for the last e(b) of a case, and keys the other fits by position, misses all of the above. To compare names across several fits, post one e(b) whose names are spelled `m<k>_<name>` (`.` → `_`, `#` → `__`), as adv-rmcoll-a does; one Stata matrix cannot carry two bases for one variable.
- Applies to: all commands.
- R: `.clean_stata_coef_names()` in `dump_est.R` and `.stata_names()` in the library. `stata_rmcoll()` (Python twin `stata_rmcoll`) applies every factor-variable rule above, `ib(#k).` included; the older workarounds (reghdfe's `.rh_sticky_base`, the ML modules' `.ppred_fv_first`/`.ppred_fv_expand`, the name reordering in `stata_areg`, `stata_xtreg` and `ivreg2`) are now redundant but harmless.
- Evidence: all packages; synth case adv-rmcoll-a, which compares every fit's names (10/10 R and Python; the old module had 38 wrong names per engine). CONFIRMED.

**B9. A `version 12` statement in a do-file changes defaults (e.g. qreg's VCE; see I7). Read and honour `version` lines.**
- Applies to: any command.
- R: pass `version =` to `stata_areg()`, `xtreg_fe_stata()` and `qreg_stata()` in the library.
- Evidence: Banerjee et al. 2019 (`version 12` at analysis_cell_RCT.do:9; 112/112). CONFIRMED.

## C. Missing values and expression semantics

**C1. Treat missing as +∞ in EVERY comparison, not only in `if` subsets.** That covers `gen … if`, `replace … if`, `keep`/`drop if`, and conditions inside `cond()`.
- Truth table: `x > c` and `x >= c` are TRUE for missing; `<`, `<=` and `==` are FALSE; `~=` is TRUE; `. == .` is TRUE.
- Examples: `gen type=1 if s>=.25` sets type = 1 on rows where s is missing; `drop if pence>18` drops rows where pence is missing.
- Estimation samples too: a translated `if year >= 2002` must keep rows with a missing year (adv-xtreg-a model 6 failed until it did).
- R: `st_gt()`, `st_ge()`, `st_lt()`, `st_le()`, `st_eq()`, `st_neq()`, `st_inrange()` and `st_cond()` in the library (Python twins in `common.py`).
- Evidence: Spolaore and Wacziarg 2009, 2018; Bernini et al. 2025; Enke 2019; Baten, Crayen, and Voth 2014; Alesina, Miano, and Stantcheva 2023; Paker, Stephenson, and Wallis 2025; Paker, Stephenson, and Wallis 2023 (translation, `data_prep.R:230`). CONFIRMED.

**C2. A Stata condition is never missing: a comparison built with C1 is TRUE or FALSE, and a bare variable or expression used as a condition is TRUE when missing (missing ≠ 0).**
- Rule: build comparisons with C1 and do not let R's NA propagate. An NA from a C1-style comparison maps to FALSE (`keep if`) or to not-dropped (`drop if`).
- Exception: a bare numeric variable or expression used as a truth value (`if insample`, `if flag`, `& nobaltics`) means `v != 0`, and missing ≠ 0, so a MISSING value is TRUE. The row is kept by `keep if v`, counted by `count if v`, enters estimation under `cmd … if v`, gets the value under `gen y = 99 if v`, and is dropped by `drop if v`. R: `is.na(v) | v != 0`; never `!is.na(v) & v` or `as.logical(v)` with NA → FALSE. Only an explicit comparison (`if flag == 1`) excludes missing.
- Library ports: the condition argument of `egen_if()`, `xtile_stata()`/`pctile_stata()`, `stata_duplicates_tag()`/`stata_duplicates_drop()`, `st_recode(touse =)`, `st_encode(subset =)`, `stata_expand(if_subset =)` and `stata_gen_runiform()` reads a NUMERIC vector as a bare `if v` (`stata_if_flag()`) and a LOGICAL one as given (NA = out). Pass the raw 0/1 variable for `if flag` (never `df$flag == 1`, which drops the missing rows) and build every other condition with C1's `st_gt()`/`st_eq()`. `summarize_stata()` takes no condition: subset its input with `stata_if_flag()`. Cases adv-egen-a (`egen m = mean(x) if flag, by(g)`: 173 cells differed before the fix), adv-egen-b, adv-xtile-a, adv-dataops-a, adv-recode-a, adv-util-a (10/10 R and Python)
- R: `stata_if_flag(v)` (`is.na(v) | v != 0`) and `st_if(df, expr)` in the library (Python twins `stata_if_flag`, `st_if`), plus `st_gt()`..`st_neq()` for C1 comparisons.
- Evidence: Baten, Crayen, and Voth 2014; Andersen et al. 2017; Markevich and Zhuravskaya 2018. Fixture cases: post-test-ivreghdfe. 3 missing; 251 rows pass the model's nonmissing filter with `insample` vs 248 with `insample == 1`; a port written `!is.na(x) & x` failed F 66.49 vs 71.21; NOTES item 9); post-margins-probit/fixture probe (`count if flag` 297 vs `count if flag == 1` 293; 260 vs 256 within the model sample); cases/cov-xtile-1/NOTES.md 49-55 (`smp = 1,1,1,1,0,.` → `count if smp` = 5; moving 3 rows into the sample relabelled xtile bins). FUZZ r 10/10 (ivreghdfe), GATE r 20/20 (all three). CONFIRMED.

**C3. Arithmetic producing ±Inf or NaN in R is missing in Stata.**
- Rule: x/0 → `.`; `ln(x≤0)` → `.`; `sqrt(x<0)` → `.`.
- R: `st_div()`, `st_log()` and `st_sqrt()` in the library (Python twins in `common.py`).
- Evidence: Squicciarini and Voigtländer 2015; Lennard and Paker 2026; Pascali 2017; Koudijs and Voth 2016; Spolaore and Wacziarg 2009, 2018. CONFIRMED.

**C4. Stata's `max()`/`min()` functions and `egen rowmax`/`rowmean` ignore missings; the result is missing only if ALL inputs are missing.**
- Applies to: `max()`, `egen rowmax/rowmean`.
- R: `egen_rowmax()` and `egen_rowmean()` in the library (Python twins in `common.py`).
- Evidence: Cantoni, Dittmar, and Yuchtman 2018; Acemoglu and Restrepo 2019. CONFIRMED.

**C5. Under Stata's sort rule, numeric missing sorts LAST but the empty string (string missing) sorts FIRST.** So `bysort g (x): replace x = x[1]` picks the smallest non-missing value when x is numeric.
- Numeric keys: `.` sorts after every number. R: `order(..., na.last = TRUE)`.
- String keys: Stata's string missing is `""`, an ordinary value that sorts FIRST, and strings sort by bytes (`" alpha" < "Alpha" < "alpha" < "Beta"`). R reads `""` as `NA_character_`, so map it back to `""` (or a `"\001"` sentinel) before ordering, and use `method = "radix"` for byte order. One `na.last` setting cannot serve both key types.
- Applies to: `sort`, `by`/`bysort`, and every command that orders groups: `collapse`/`gcollapse` output order, `reshape` i() order, `fillin`, `egen`/`gegen group()` codes (with `missing`, `""` gets the first code and `.` the last), and `tsset`/`xtset` (a missing panel id or time sorts last).
- R: `stata_sort(df, vars)`, `stata_collapse()`, `stata_reshape_long()`/`stata_reshape_wide()`, `stata_fillin()`, `egen_key()` and `gegen_group()` in the library (Python twins in `common.py`).
- Evidence: Cantoni, Dittmar, and Yuchtman 2018 (16/28 + 12 waived; the waivers concern SEs, not this rule). Fixture cases: cov-reshape-2, cov-collapse-1, cov-gcollapse-1, cov-fillin-1, cov-gegen-1 and cov-tsfill-1 (each FUZZ r 10/10, GATE r 20/20, python 10-20/20); cases/cov-fillin-1/NOTES.md 52-56; cases/cov-gegen-1/NOTES.md 33-38. The mutation "missing string key sorted last" is caught by cov-reshape-2. CONFIRMED.

**C6. `capture { … }` abandons the whole block at its first error: the later statements in the block do not run, and the earlier ones keep their effects.**
- Example: Dell, Jones, and Olken 2012, Table 4 column 8 drops `wtem* wpre*`, regenerates `wtem`/`wpre` from area-weighted data, then re-runs its lag block inside `capture { for var wtem* wpre*: g fdX = …; g L1X = … }`. `drop wtem*` does not drop `fdwtem`, `L1wtem`, …, so the first `g fdwtem` fails (variable already defined) and the lags keep their population-weighted values. A translation that regenerates the lags gets four wrong records.
- Rule: translate a `capture {}` block by asking which statement fails first in Stata's state at that point; run the statements before it, skip the rest, and carry on after the block.
- Applies to: `capture { … }`, `capture noisily { … }`.
- Evidence: Dell, Jones, and Olken 2012 (both translations found it; all four records match when translated this way). CONFIRMED.

**C7. Stata has one string missing value, `""`. R and pandas carry it as NA or as `""`, often both in one column: treat the two as one value in every key, missing test and sort.**
- Sources: NA from the suite's `read_data`, a merge, an append or `rbind`; `""` from `haven::read_dta` and `pandas.read_stata`.
- Rule: one by-group; no `encode` code; skipped by `(firstnm)` and `mode()`; missing for `egen group()`/`tag()`/`nvals()` without `missing`; filled by `merge, update`; sorts first (C5).
- Hand-written code: `x[is.na(x)] <- ""` before keying, and test `is.na(x) | x == ""` for missing.
- Applies to: `egen`, `gegen`, `collapse`, `reshape`, `duplicates`, `encode`, `merge`, `joinby`.
- R: the library ports normalise both (`egen_key()`, `egen_mode()`, `gegen_group()`, `stata_collapse()`, `stata_duplicates_tag()`, `st_encode()`, `stata_merge()`, `stata_joinby()`, `stata_reshape_wide()`; Python twins).
- Evidence: synth case adv-strmiss-a (before the fixes: two groups where Stata has one; `merge, update` gave conflict code 5 where Stata fills, code 4), 10/10 R and Python. CONFIRMED.

**C8. Two missing-value limits: extended missing values `.a`–`.z` become plain missing in R and Python; and `import delimited` reads only an empty field as missing, so the strings "NA", "n/a", "NULL" stay data.**
- Extended missings: R's NA and numpy's NaN cannot hold `.a`–`.z` (`destring` of ".a", survey codes), so `if x == .a`, comparisons among the missing codes and by-groups that split `.` from `.a` cannot be reproduced with plain columns. haven keeps them as `tagged_na()` values (`haven::na_tag()` reads the letter); `pandas.read_stata(..., convert_missing=True)` keeps them as `StataMissingValue` objects. Flag such packages at intake.
- `import delimited` keeps the strings "NA" (Namibia's ISO code), "n/a", "NULL", "None" and "nan" as data: only an empty field is missing, and a column of digits that holds "NA" imports as a string column. R's default `na.strings = "NA"` and pandas' default missing list turn some of these into missing. Read CSVs with `na.strings = ""` (R) / `na_values=[''], keep_default_na=False` (pandas); numeric columns with empty fields still read as numeric with NA/NaN. The library's `read_data()` does this from 2026-11-09 (before, it read "NA" as missing).
- Evidence: adv-recode-a's first draft (extended missings); `read_data` in synth adapters/r/common.R and adapters/python/common.py; case adv-readdata-a (10/10 R and Python; before the fix both engines differed on `egen group()` of the codes). CONFIRMED.

## D. Storage type, floats, and display rounding

**D1. A new variable takes the session type `c(type)`. `replace` keeps the variable's existing storage type unless the new values do not fit; then the type WIDENS, and it never narrows or truncates.**
- Rule: under the gate's `set type double`, `gen`, `egen` and `collapse` results are doubles. A `replace` on a float column read from a `.dta` stays float and is re-rounded to float32, so round replaced values through a 4-byte float.
- Widening: a longer string widens the str# (`replace s = "a much longer string value"` on a str12 prints "variable s was str12 now str26"). `append`/`merge` widen to hold the using data ("variable s was str8, now str13 to accommodate using data's values"; "variable uid was byte, now int"). A port that truncates strings to the imported width is wrong; R/pandas strings need no fix.
- Integer types receiving non-integers (TENTATIVE; recorded in cov-spatgsa-1/NOTES.md 49-58 without a saved log): byte/int are promoted to FLOAT, not double (`gen byte b = 1 … replace b = b - 0.7` gives b[1] = .30000001192092896), and long to double, even under `set type double`. Consequence: an all-integer CSV column, which `import delimited` types byte/int/long even with `asdouble`, carries float32 deviations when an ado demeans it in place (spatgsa's Moran I was 3.3e-6 relative off a double computation). Probe to confirm: `clear` / `set type double` / `set obs 3` / `gen byte b = 1` / `gen int i = 1` / `gen long l = 1` / `replace b = b - 0.7` / `replace i = i - 0.7` / `replace l = l - 0.7` / `describe b i l` / `di %21x b[1] _n %21x i[1] _n %21x l[1]`.
- Applies to: `gen`, `egen`, `replace`, `collapse`, `append`, `merge`.
- R: `to_float32()` in the library (Python twin `to_float32`).
- Evidence: Spolaore and Wacziarg 2009, 2018; Koudijs and Voth 2016 ("reference run computes gen/egen/collapse results in double (verified)… replace … keeps float"), Ashraf and Galor 2013. Fixture cases: cases/cov-replace-1/run_stata.log 342-343, cases/cov-append-1/run_stata.log 301, cases/cov-merge-3/run_stata.log 582 (each FUZZ r 10/10, GATE r 20/20); cases/cov-spatgsa-1/NOTES.md 49-75 (integer promotion, not logged). CONFIRMED (float stays float; types widen). TENTATIVE (byte/int → float).

**D2. Under the default `set type float` (an author's own environment, outside the harness), every `gen`/`egen` result is float, even from a double source; `collapse` has its own rule.**
- Rule: `egen m = mean(x)` with x double is float unless the do-file writes `gen double`/`egen double`. `collapse` does not follow c(type) alone: (mean)/(sd)/(median)/(p#) take the wider of c(type) and the source's type (float source → float; double source → double; under `set type double` → double); (first)/(last)/(min)/(max) keep the source's type (a byte stays byte); (sum) is always double; (count) is long.
- Round with `to_float32()` accordingly when matching an author's log or any run without `set type double` (an `egen std()` gave a 3e-8 gap until float rounding was applied). Gate references run with `set type double` (D1), so no gate tests this.
- R: `to_float32()` in the library (Python twin `to_float32`).
- Evidence: verified with `describe` after each step; an independent audit of a pilot package (Huning and Wolf 2026). CONFIRMED.

**D3. Accumulating `replace s = s + L`i'.x` in a loop stores to float on every iteration. Round after each step, not once at the end.**
- Applies to: loops over `replace`.
- R: call `to_float32()` in the library after each `replace` step inside the loop.
- Evidence: Koudijs and Voth 2016 (green with 3 unrelated waivers). CONFIRMED.

**D4. A `forvalues i = a(step)b` loop with a non-integer step accumulates in floating point, so the endpoint can be skipped.** Example: `.05(.02).97` runs 46 iterations, not 47.
- Rule: generate the sequence the way Stata does and count the records.
- Applies to: `forvalues`.
- R: `stata_rangen()` in the library, or `i <- a; while (i <= b + 1e-15) { ...; i <- i + step }` matching IEEE double addition.
- Evidence: Banerjee et al. 2015 (479/480; the waived record is unrelated). CONFIRMED.

**D5. Values that pass through a macro are rounded to text before reuse: `display %fmt` (e.g. `local x : di %5.3f …`) to that format, and an unformatted `local m = exp` / `global m = exp` to `%18.0g`.**
- Applies to: `display`, extended macro functions, `local`/`global m = exp`.
- `%18.0g` as Stata renders it (what `local m = exp` stores, identical to `string(exp, "%18.0g")`): fixed notation for 1e-4 ≤ |v| < 1e16, with 16 significant digits from 0.1 up and one fewer for each zero after the decimal point below 0.1 (13 at 1e-4); e-notation with 12 significant digits outside that range.
- Stata forms the digits by writing the number to 20 significant digits and rounding that decimal half away from zero, not by C's round-half-even on the binary value, so `sprintf("%.16g")` misses some values: `1859285716852862.5` → `1859285716852863`, `-0.45127269806463155` → `-.4512726980646316`.
- The re-parsed value can differ from the original by an ulp (about 0.3% of values). A written constant is re-rendered too: `global beta = .9303303` stores the text `.9303303000000001` (which here parses back to the same double).
- It matters where a do-file compares data against a macro, or passes values into an `nl`/`ml` evaluator through macros (H18).
- R: `as.numeric(sprintf("%5.3f", x))` for a display format; `.stata_macro_num()` in `common.R` (Python `_stata_macro_num()` in `common.py`) for an unformatted `local`/`global m = exp`. It implements the 20-digit rule: 0 mismatches over 4,511 probed values from 1e-28 to 1e24, where the earlier sprintf version missed 15.
- Evidence: Alesina, Miano, and Stantcheva 2023 (89/89); verified across 4,511 values; case adv-nl-g (10/10 R and Python). CONFIRMED.

**D6. Stata dates count days from 1960-01-01; haven returns R Dates counting from 1970.**
- Rule: add 3653 when a date enters arithmetic or a regression. `tm()`/`ym()` = (y − 1960)·12 + m − 1.
- Applies to: date variables, `mdy()`, `td()`.
- R: `st_mdy(m, d, y)` and `st_td(txt)` in the library (Python twins `st_mdy`, `st_td`).
- Evidence: Banerjee et al. 2015; Koudijs and Voth 2016; Lennard and Paker 2026. CONFIRMED.

**D7. Stata computes group means (`egen mean()`, `summarize`, an ado's internal demeaning) in double, even over `float` columns. pandas `groupby().transform('mean')` on a float32 column returns float32: cast to double first.**
- Symptom: a demeaned float32 variable keeps a mean of ~1e-7; acreg's `_cons` comes out at 6.6e-8 against Stata's 1e-16, which fails the gate's 1e-10 absolute floor.
- R: `as.numeric()` is already double.
- Evidence: Drelichman, Vidal-Robert, and Voth 2021, Python translation (`log_gdppc`, `adj_impact` are float in the .dta). CONFIRMED.

**D8. Stata's `round(x [, y])` is `y * floor(x/y + 0.5)`: halves round UP. Never translate it with R's `round()` or numpy's, which round half to even.**
- Examples: 2.5 → 3, −2.5 → −2, 0.125 at .01 → .13, −0.125 at .01 → −.12; `round(-0.2)` is +0 (E15).
- Applies to: `round()` in `gen`, `replace` and any expression.
- R: `st_round(x, y = 1)` in the library (Python twin `st_round`).
- Evidence: verified against Stata (bit-exact against Stata's `%21x`, including 2.675 at .01 → 2.68 and 0.35 at .1 → .30000000000000004); found when R's `round(2.5)` broke a merge key in adv-merge-a's first draft. CONFIRMED.

**D9. Stata's number-to-text formats are not C's. Translate `tostring`, `string()` and `egen concat()` with `st_tostring()`/`egen_concat()`, never with `sprintf()`/`format()`.**
- `%12.0g` keeps up to 10 significant digits and turns exponential only when the value does not fit; C's `%.0g` keeps ONE digit (R `sprintf("%12.0g", 1234.5678)` is "1e+03").
- Ties: Stata's `%g` rounds exact ties away from zero, but its `%w.df` is C's printf, ties to even (6.5 at %05.0f → "00006", 0.125 at %9.2f → "0.12"; −0.125 at %05.0f → "-0000").
- A `%w.df` text wider than w AND longer than 8 characters turns exponential with 2 significant digits (w ≤ 8) or 3 (w ≥ 9): 1e8 at %9.2f → "1.00e+08", 123456.7 at %8.2f → "1.2e+05", but 12345683 at %5.0f stays.
- Defaults: `tostring` writes %12.0g (12345678 → "12345678", 1234567.891 → "1234567.891"); the `string(x)` function %9.0g ("1.23e+07", "1234568"); `egen concat()` writes numbers with %9.0g whatever the variable's display format, so 8-digit ids become "1.23e+07" and can collide (reproduce it, do not repair it), and trims the joined text of leading and trailing blanks.
- R: `st_tostring(x, fmt = '%12.0g')` (`gen s = string(x)` is `st_tostring(x, '%9.0g')`) and `egen_concat(cols, punct, format)` in the library (Python twins).
- Evidence: cases adv-egen-c, adv-recode-a, 10/10 R and Python. CONFIRMED.

**D10. Stata compares a float key with a double key at double precision, so a float 0.1 does not match a double 0.1.**
- Rule: 0.1 stored as float is 0.100000001490116…; only values exact in float (0.5) match. Real packages hit this when one file was saved without `double`.
- haven and pandas read the float exactly, so a translation from the .dta files reproduces the non-match as long as it does not round keys. A translation from CSV exports (or one that rounds) must apply `to_float32()` to the float file's key and not to the double file's.
- Applies to: `merge`, `joinby` keys of mixed storage type.
- Evidence: verified with master double `k = .1 .5 1.7` vs using float `k = .1 .5 1.7` (only `.5` matches). CONFIRMED.

## E. Sorting, ties, strings, merge, encode, collapse/egen

**E1. Stata's `sort`/`bysort` randomises the order of tied keys.** Anything positional after it (`_n==1` dedup, `_n-k` backfills, `by g: gen _n`) can differ between Stata runs.
- Rule: translate deterministically and WAIVE the affected records with evidence. Do not tune a stand-in to the reference (see the policy above).
- Applies to: `sort`, `by … sort`, `bysort`.
- R: `EXPECTED` waivers.
- Evidence (CONFIRMED via waiver): `EXPECTED` of Pascali 2017 (dedup `by vojage year, sort: keep if _n==1`, "two identical Stata runs keep different rows"); `EXPECTED` of Hassell and Holbein 2025 (A) (`bysort anyshooting: sum` scrambles the panel before `_n-k` backfills).

**E2. When the data are already sorted on the by-key, `bysort` does not reorder them, so a prior within-key order survives into `_n`.**
- Applies to: `bysort`.
- R: preserve current row order within keys (`ave(..., FUN = seq_along)` without re-sorting when already sorted on the key).
- Evidence: Paker, Stephenson, and Wallis 2023 data prep (the gate is green, but this specific mechanism is not isolated). TENTATIVE.

**E3. `encode`, `xi`'s string ranks, and `reshape i()` order strings by BYTE value (C/ASCII collation), not by locale.**
- Applies to: `encode`, `xi`, `reshape`, `sort` on strings.
- R: `st_encode()`, `stata_xi()`, `stata_sort()` and `stata_reshape_long()`/`stata_reshape_wide()` in the library (Python twins in `common.py`).
- Evidence: Koudijs and Voth 2016; Lennard and Paker 2026 (87/87). CONFIRMED.

**E4. Stata compares strings byte-for-byte.** A `.dta` with UTF-8 bytes under a legacy encoding declaration is surfaced by haven as latin-1 mojibake.
- Rule: group, compare and `regexm` on the raw bytes, or re-decode, so that `egen group()`, `==` and `inlist` agree with Stata.
- Applies to: string operations.
- R: `egen_key()` and `stata_sort()` in the library compare raw UTF-8 bytes (`enc2utf8` + `method = "radix"`); when `haven::read_dta()` mis-decodes a legacy `.dta` string column, re-encode with `iconv(x, from = "latin1", to = "UTF-8")` or read the variable's raw bytes from the `<data>` block of the v118 `.dta` file.
- Evidence: Pascali 2017 (86/95 + 9 waived); Cantoni, Dittmar, and Yuchtman 2018; Andersen et al. 2017. CONFIRMED.

**E5. Raw `.dta` strings can carry trailing spaces that Stata keeps.** Check whether the do-file's literals match before relying on `trimws`.
- Applies to: string merge keys and comparisons.
- R: `st_trim()` in the library only when the do-file calls `trim()`/`strtrim()`; otherwise keep raw strings untouched.
- Evidence: Koudijs and Voth 2016. CONFIRMED.

**E6. An empty string `""` is a missing value for `absorb()` and `xi`; `areg` drops those rows. fixest keeps `""` as a level, so set it to NA first.**
- Applies to: `areg absorb()`, `xi`.
- R: `stata_areg()`, `stata_reg()`, `xtreg_fe_stata()` and `stata_xi()` in the library treat `""` as missing automatically.
- Evidence: Cantoni, Dittmar, and Yuchtman 2018; Andersen et al. 2017. CONFIRMED.

**E7. `merge` semantics.**
- Rules:
 - non-key variables from the using file never overwrite the master's;
 - `keep(3)` is an inner join, `keep(1 3)` a left join;
 - `assert(2 3)` keeps unmatched using rows (`_merge==2`);
 - old-style `merge <keys> using` is a sorted match-merge producing `_merge` 1/2/3.
- Applies to: `merge`.
- R: `stata_merge()` and `merge_capture()` in the library (Python twins in `common.py`).
- Evidence: Banerjee and Iyer 2005; Acemoglu and Restrepo 2019; Nakamura and Steinsson 2014; Koudijs and Voth 2016. CONFIRMED.

**E8. `collapse [aw=w]` and weighted estimation exclude rows where w == 0. Weighted regressions also drop w ≤ 0.**
- Applies to: `collapse`, `regress`/`cgmreg` with `[aw=]`.
- `gmm` aweights/pweights too: a zero weight takes the observation out of e(N), and the weights are normalised over w > 0 only (`gmm_stata(wvar =, wtype =)`; case adv-gmm-a).
- R: `stata_collapse()`, `stata_reg()`, `stata_areg()`, `xtreg_fe_stata()` and `cgmreg_stata()` in the library drop rows with `w <= 0` or missing `w` automatically.
- Evidence: Acemoglu and Autor 2011; Bernini et al. 2025; Squicciarini and Voigtländer 2015; Spolaore and Wacziarg 2009, 2018. CONFIRMED.

**E9. `collapse (sum)` and `egen sum()`/`total()` treat missing as 0, so an all-missing group gives 0.** `collapse (mean|max|min|first)` and `egen mean/max/min` give missing for an all-missing group.
- Rule: R's `mean`/`max` return NaN or -Inf there, so map them to NA.
- Applies to: `collapse`, `egen`.
- R: `egen_total()`, `egen_mean()`, `egen_max()`, `egen_min()`, `egen_count()` and `stata_collapse()` in the library (Python twins in `common.py`).
- Evidence: Paker, Stephenson, and Wallis 2023; Lennard and Paker 2026; Paker, Stephenson, and Wallis 2025; Squicciarini and Voigtländer 2015; Koudijs and Voth 2016. CONFIRMED.

**E10. `egen … , by(g)` and `egen … if cond, by(g)`: compute only on the `cond` rows and assign only there; a missing g forms its own group.**
- Applies to: `egen`.
- R: `egen_if(x, egen_key(...), cond, fun)` and `egen_key()` in the library (Python twins `egen_if`, `egen_key`).
- Evidence: Nakamura and Steinsson 2014; Koudijs and Voth 2016; Squicciarini and Voigtländer 2015. CONFIRMED.

**E11. Percentiles: `_pctile`, `xtile`, `collapse (p#)` and `sum, d` use Hyndman–Fan type 2.** Official `xtile, nq(n)` returns 1 + #{type-2 cutpoints < x}. The egenmore `egen xtile(), n(100)` is a DIFFERENT rule: floor(100·#{obs strictly below x}/N) + 1.
- Applies to: `xtile`, `egen xtile`, `_pctile`.
- Weights and limits: `xtile`/`pctile` accept `[aw|fw|pw]`; zero and missing weights leave the sample, and cutpoint j follows the weighted rule in the next bullet. `xtile, cutpoints(v)` uses every non-missing value of v, duplicates included, not restricted by the if. `xtile` refuses nq() > N + 1 on the sample, `pctile` nq() > _N + 1 on the whole dataset (it writes rows 1..nq−1): r(198). `xtile_stata(x, nq, cond, w =, wtype =, cutpoints =)`, `pctile_stata(x, nq, cond, w =, wtype =)`. Probes verified against Stata p35.do, p43.do; case adv-xtile-a (integer fweights land on W·j/nq) 10/10 R and Python.
- Weighted (`[aw]`/`[fw]`) percentiles in `_pctile`, `pctile`, `xtile` and `collapse (p#)`/`(median)`: zero weights leave first; on the cumulative weights W(i) of the sorted values the two neighbours are averaged when W(i)/W is within 1e-7 of p (an ABSOLUTE tolerance on the proportion, the same for W = 6, 60 and 6000, for aweights of 0.1 and uneven weights), otherwise the value at the first W(i)/W > p. Unweighted percentiles use the exact type-2 rule, with no tolerance. So p = 1/3, 1/6, 1/7 tie exactly where the cumulative weight is W·j/nq. `stata_quantile()` implements this (and through it `summarize_stata()` and `stata_collapse()`; `summarize, detail` itself was not probed). `xtile_stata()`/`pctile_stata()` apply it too; case adv-xtile-b 10/10 R and Python). Probes verified against Stata; case adv-quantile-a (10/10 R and Python; the old rule gave 17 for Stata's 16.5 at p = 6/7).
- R: `xtile_stata()`, `pctile_stata()`, `egen_pctile()` and `stata_quantile()` in the library (Python twins in `common.py`). For egenmore `egen xtile(), n(100)`: `floor(100 * (rank(x, ties.method = "min") - 1) / sum(!is.na(x))) + 1`.
- Evidence: Pascali 2017; Koudijs and Voth 2016; Paker, Stephenson, and Wallis 2023. CONFIRMED.

**E12. Standardising with `sum`/`egen std`/`center, standardize` uses N−1 sd computed on the stated subsample, e.g. `if e(sample)`. Values outside that subsample are missing.**
- Applies to: `center`, `egen std`, `sum`-based z-scores.
- R: `center_stata(x, cond)` in the library (Python twin `center_stata`).
- Evidence: Juhász 2018 (745/745); Alesina, Miano, and Stantcheva 2023. CONFIRMED.

**E13. Lag and lead operators work on the `tsset` time VALUE within the panel; a gap gives missing.**
- Rule: `tssmooth ma, window(l 0 0)` averages the non-missing lagged values (missing values get weight 0) and uses short windows at panel starts.
- Applies to: `L.`, `F.`, `tssmooth`.
- `tssmooth ma` windows are in TIME, not rows: with t = 1, 2, 4, `window(2 0 0)` at t = 4 is x(2) alone. `tssmooth_ma(x, id, t, l, current = 0, f = 0)` looks values up by (panel, time) and takes `window(l c f)` (`current = 1`, `f = #`); the earlier port averaged the previous ROWS.
- R: `lag_panel(x, id, t)`, `lag_panel_k(x, id, t, k)` (`k < 0` for leads) and `tssmooth_ma(x, id, t, l, current, f)` in the library (Python twins in `common.py`).
- Evidence: Nakamura and Steinsson 2014; Palma 2022; Michalopoulos and Papaioannou 2016. CONFIRMED.

**E14. A chained `replace x = x[_n-1] if x >= .` fills forward along the CURRENT row order and ignores groups unless the do-file uses `by`.**
- Applies to: `replace` with `_n` subscripts.
- R: `st_locf(x)` in the library (Python twin `st_locf`).
- Evidence: Paker, Stephenson, and Wallis 2023. CONFIRMED.

**E15. Numeric keys compare by value, so -0 equals 0. A key encoded as text must map -0 to 0 first.**
- Sources of -0: R's `ceiling(-0.2)`, `round(-0.3)`, `-1 * 0` and numpy's equivalents. Stata's own `round(-0.2)` is +0 (D8).
- Rule: add `+ 0` (R) / `+ 0.0` (Python) before `sprintf("%.17g")`, `sprintf("%a")` or `float.hex()`.
- Applies to: `merge`, `joinby`, `duplicates`, `fillin`, `egen`, `gegen`.
- R: `stata_merge()`, `stata_joinby()`, `stata_duplicates_tag()`/`stata_duplicates_drop()`, `stata_fillin()`, `egen_key()` and `gegen_group()` normalise the key (Python twins).
- Evidence: synth cases adv-merge-a (m:1 on `ceil(z)`), adv-dataops-a (`duplicates drop` on `ceil(z)`, `fillin`), adv-joinby-a, 10/10 R and Python; the old encodings kept -0 apart. CONFIRMED.

**E16. Read Stata files so that labelled numerics keep their codes: every group, sort and merge on a label text follows the labels' alphabetical order, not Stata's codes.**
- R: `haven::read_dta()`; a `haven_labelled` column is numeric, so do not `as_factor()` it (L9: apply `as.numeric()` before `match()`/`duplicated()`).
- Python: `pandas.read_stata(..., convert_categoricals=False)`. With pandas' default a labelled variable becomes a Categorical of label texts (`egen group(region)` is 1,2,3,1 in Stata and 3,1,2,3 on the default read).
- The library's key encoders stop on a factor/categorical key.
- Both readers give `""` for an empty string (C7). Extended missings `.a`–`.z`: haven keeps them as `tagged_na()`; pandas only with `convert_missing=True` (C8).
- Applies to: `use`, and every key built on a labelled variable (`egen group()`, `sort`, `merge`, `collapse … , by()`).
- Evidence: verified on Stata `.dta` reads in pandas. CONFIRMED.

**E17. With time-series operators, `if` restricts the estimation sample, never the rows the lags are read from. Pass the `if` to the port as `subset`; never filter the data frame before calling it.**
- Example: `var y1 y2 if t > 5` still reads L.y1 at t = 5; `dfuller y if c, trend` starts the trend at the first period with y inside the if.
- Applies to: `var`, `dfuller`, `xtabond2`, and every port whose command uses `L.`/`D.`/`F.`.
- R: `var_stata(..., subset =)`, `stata_dfuller(..., subset =)`, `xtabond2_stata(..., subset =)` (Python twins).
- Evidence: verified on gapped panels (var: N 348 vs 345; xtabond2: N 108 vs 65); case adv-dfuller-a. CONFIRMED.

## F. OLS-family VCE, dof and scalars

**F1. `regress` small-sample factors.**
- Rule: iid uses s² = RSS/(N−k); `robust` is HC1, i.e. N/(N−k); `cluster` uses (N−1)/(N−k)·G/(G−1).
- `rmse` and `r2_a` keep N−k even when clustered; `df_r` = G−1 under clustering; `noconstant` has df_r = N−k.
- Applies to: `regress`.
- R: `stata_reg()` in the library (Python twin `stata_reg`); `fixest::feols(vcov=~g)`.
- Evidence: synth cases ols-regress-core, cov-regress-1/2/3; Bernini et al. 2025; Spolaore and Wacziarg 2009, 2018; Matranga and Natkhov 2026; Chen, Kung, and Ma 2020. CONFIRMED.

**F2. `regress` scalars.**
- Rule: ll = −N/2·(ln(2π·RSS/N) + 1); ll_0 uses TSS (and + ½·Σ ln w' under `[aw]` only, L1).
- Under any non-iid VCE (`robust`, `cluster`, `hc2`, `hc3`), `e(rank)` = numerical rank of the posted V (counted with `stata_invsym()`, capped at G−1 when clustered), `df_m` = rank − 1 (`rank` under `noconstant`), and F is MISSING when rank < k. Otherwise F is the Wald b'V⁻¹b/df_m on the slopes.
- Not reproducible when the clustered V has a structural null space (more slopes than clusters with support: Alsan's placebo regressions put the African rows in 5–9 of 35–36 language clusters, leaving 4–5 eigenvalues of the correlation-scaled V at 1e-11 to 1e-14 and the next at ≥ 1e-6). Stata's invsym pivot count is then decided by rounding: its own records break `df_m = rank − 1` (`rank − df_m` is 0, 1 and 2 within one do-file), and the port's count changes with the BLAS thread count. Match b, V and every other scalar, and waive `rank`/`df_m` with the eigen-spectrum as evidence (waiver class K7).
- Exact fit to rounding: when rss < 1e-14 of tss (centred; uncentred under `noconstant`) Stata REPORTS rss = 0. Then rmse = 0, `e(ll)` is not posted, F is missing, and the iid V (s² = 0) is 0, so `e(rank)` = 0 while `df_m` stays k − 1 under iid. Robust and clustered V still come from the actual residuals (a clustered fit posts rank G − 1 beside rss = 0). The cut lies between 9.5e-15 and 1.08e-14 of tss, is shift-invariant and the same at n = 200 and n = 2000. It catches outcomes the regressors explain to within rounding, not only constant outcomes.
- `e(sum_w)` is posted on EVERY `regress` fit: N when unweighted (also robust, cluster, noconstant, beta), Σw under weights.
- Applies to: `regress`; clustered or robust `areg` (F4).
- R: `stata_reg()` in the library (Python twin `stata_reg`).
- Evidence: synth cases ols-regress-core, post-test-regress; Alsan 2015 (101/105 fully; the other 4 differ only in `rank`/`df_m`, the structural-null-space case above); Jedwab, Johnson, and Koyama 2022 (6/6); Spolaore and Wacziarg 2009, 2018 (74/74). Exact-fit rule and e(sum_w): verified against Stata p13.do–p17.do; cases adv-ols-regress-d (10/10 R and Python; the old port posted rmse ~1e-7 and F ~6e20), adv-post-predict-a/-c (sum_w now extracted). CONFIRMED.

**F3. `[aw]` weights are normalised to sum to N.**
- Rule: `[aw]` and `[pw]` weights are normalised to w' = w·N/Σw; V and b are built on X'WX with w', and `rmse` uses Σ w'·e². `[pw]` implies `vce(robust)`. `[fw]` weights are replication counts: N = Σw, w' = w, and the `vce(robust)`/`hc2`/`hc3` meat uses w_i·e_i² (not (w_i·e_i)²).
- Applies to: `regress`, `areg`, `cgmreg`, `xtreg`.
- R: `stata_reg()` and `stata_areg()` in the library (R and Python).
- Evidence: synth cases ols-regress-core, fe-areg-core (10/10 R and Python); Bernini et al. 2025; Spolaore and Wacziarg 2009, 2018; Becker and Pascali 2019; Autor, Dorn, and Hanson 2013 (174/174). CONFIRMED.

**F4. `areg`: within-transform on the absorbed variable and drop collinear columns in the order `[_cons, absorb dummies, X]`.**
- Rule: clustered V = (M/(M−1))·((N−1)/(N−Kx−G)), where G counts the absorbed levels; iid uses s² = RSS/(N−Kx−G).
- Collinear columns: in `[_cons, absorb dummies, X]` order from `version 11` on; order-independent under `version` 10.x or earlier (A1, A2).
- Clustered `areg`: `e(rank)` is the numerical rank of the posted V, `e(df_m)` the rank `test` keeps on the slopes, and F is missing when the slope V is rank-deficient (as F2 for `regress`). The rank counts a column unless its sweep pivot falls below 1e-9 × the LARGEST diagonal of V, not 1e-9 of its own diagonal. Many singleton clusters make V singular with smoothly decaying eigenvalues; then Stata's counts depend on its tolerance and can disagree with each other (rank 44 with df_m 45). Match b, se and the fit; waive rank/df_m with that evidence (E1).
- iid and robust `areg`: `e(rank)` is the number of columns `invsym()` keeps in the posted V. A regressor with a huge mean and tiny within variation (1e4·g + 0.01·z) leaves V's `_cons` block singular to that tolerance: rank 3 with 4 estimated columns. Under iid `df_m` stays p and F is posted; under robust `df_m` = rank − 1 and F is missing when that falls short of p.
- Exact fit to rounding, iid and robust: rss < 1e-14 of tss is reported as 0 (as F2). Then rmse = 0, there is no `e(ll)`, and F, F_absorb and p_absorb are missing. The iid V is 0, so rank 0. The robust V comes from the residuals: rank 0 and df_m 0 when its entries are below invsym's 1e-19 floor, full rank with F posted otherwise. A clustered `areg` reports the actual rss and ll. Seen in Heblich, Trew, and Zylberberg 2021, GMM do-file l.108 (time-invariant pollution bins absorbed by LSOA effects). Case adv-areg-d.
- Waive `e(ll_0)` of an outcome the absorbed effects explain EXACTLY: it is the log of the within sum of squares of y, which is rounding noise (Stata 11083.05 against the port's 10452.60 on one draw).
- `e(ll_0)` is the model with the absorbed effects only, from the within sum of squares of y, not an intercept-only refit. `F_absorb` tests the absorbed effects against pooled OLS on the kept regressors.
- Applies to: `areg`.
- R: `stata_areg()` in the library (Python twin `stata_areg`): within transform without a dummy block, `version` switch for the omission rule, aweights/pweights/fweights, `if`, iid/robust/cluster, and every scalar Stata posts. Pass `version` when the do-file sets one.
- Evidence: Nakamura and Steinsson 2014; Michalopoulos and Papaioannou 2016; Cantoni, Dittmar, and Yuchtman 2018; Squicciarini and Voigtländer 2015; Nunn and Qian 2011, Alsan 2015 (rank/df_m, ll_0, F_absorb); case fe-areg-core in fixture suite (13 calls, 10/10 R and Python); synth cases adv-areg-b, adv-areg-d and adv-fe-areg-d (rank and exact fit; 10/10 R and Python). CONFIRMED.

**F5. `xtreg, fe` VCE.**
- Rule: clustered V = G_c/(G_c−1)·(N−1)/(N−K−1), where K counts kept slopes and the 1 is the reported `_cons`. This equals `fixest::ssc(adj=TRUE, fixef.K="nested", cluster.adj=TRUE)`. Default VCE: σ² = RSS/(N−K−G).
- `_cons` = ȳ − x̄'b (weighted). Its V row is `Cov(b, _cons) = −V_x x̄`, and `Var(_cons) = x̄'V_x x̄ + σ²/N` under the conventional VCE and `x̄'V_x x̄` under `robust`/`cluster` (even when `cluster ≠ panel`, because panels are nested in clusters and within residuals sum to zero in every panel; verified to 15 digits on `MSA_dataset.dta` (Tabellini 2020) and in `fe-xtreg-core`).
- Collinearity: under `version >= 11`, `xtreg, fe` sweeps `[_cons, panel indicators, rhs]` in sequential order (A1); under `version < 11`, it sweeps the demeaned cross-product by max-diagonal pivot (A2).
- Applies to: `xtreg, fe`.
- R: `xtreg_fe_stata()` in the library (Python twin `xtreg_fe_stata`).
- Evidence: synth cases fe-xtreg-core, cov-xtreg-1, post-nlcom-xtreg (10/10 R and Python); Juhász 2018 (745/745); Markevich and Zhuravskaya 2018; Becker and Pascali 2019; Paker, Stephenson, and Wallis 2023; Tabellini 2020. CONFIRMED.

**F6. `reghdfe` with plain `absorb(a b)` and one-way clustering matches `fixest::feols` exactly. Two other cases need ports.**
- Multiway clustering needs the reghdfe5 VCE: CGM inclusion–exclusion meat built on [(x̃ + x̄)e, e] with a `_cons` score; a single dof factor (N−1)/(N−1{nested}−df_m−df_a)·G_min/(G_min−1); and the PSD eigen-clamp applied to V of the STANDARDISED regressors, then rescaled.
- `absorb(c.x#i.g)` (varying slopes) needs the reghdfe5 conjugate-gradient symmetric-Kaczmarz partial-out with tolerance 1e-8. Absvar ORDER matters; standardise the slope covariates inside their factor after dropping singletons; df_a = (levels of the non-nested FE − 1) + Σ slope-factor levels.
- FEs nested in a cluster variable are not counted in `df_a` (they move to `df_a_nested`).
- Singletons are dropped iteratively until none remain (`keepsingletons` skips this).
- Not reproduced: reghdfe's multiway CGM fix is applied to the full V and, separately, to the slope block; Stata may then refuse the resulting full V at post time ("nonsymmetric or highly singular") and post zeros (open case adv-reghdfe-d).
- Applies to: `reghdfe`.
- R: `reghdfe_stata()` in the library (Python twin `reghdfe_stata`): `reghdfe_stata(df, "y", c("x1", "i.year"), c("id", "year", "id#c.trend"), cluster = c("id", "year"), weight = "w", wtype = "aweight")`.
- Evidence: synth cases cov-reghdfe-1/2/3, post-lincom-reghdfe, post-test-reghdfe, post-margins-reghdfe, post-predict-reghdfe (10/10 R and Python); Flandreau, Pietrosanti, and Schuster 2024 (135/135); Hassell and Holbein 2025. CONFIRMED.

**F7. `cgmreg` (Gelbach v3.0.0, the version vendored in ~25 corpus deposits).**
- b: OLS after a syminv collinearity screen.
- V = Σ over cluster combinations of ±(G_s/(G_s−1))·((N−1)/(N−K))·bread·meat·bread, then the eigenvalue clamp. K is colsof(e(b)): every column `regress` posts, omitted (`o.`) and base (`1b.`) columns included, not the kept count (Dell, Jones, and Olken 2012: K = 499 with 421 kept, an se ratio of exactly sqrt(4503/4425)).
- Collinearity: `cgmreg` hands its varlist to `regress`, so with factor-variable terms the omission follows A1 (varlist order), not the A2 screen; plain varlists follow A2.
- The eigenvalue clamp acts on V in the variables' own scale: rescaling columns before the call and unscaling after is not an exact reparametrisation, and SEs move by up to 50%.
- `r2_a` = 1 − (1 − r2)(N−1)/N, from `regress, mse1`. It exceeds r2, and the translation must reproduce it.
- `N_clus*` is counted on `marksample` touse: the `if` condition plus non-missing cluster variables, NOT y, x or weights.
- `[aw]` is normalised.
- Under `xi:`, dataset-level dummy levels that are empty in the sample still count in K.
- Applies to: `cgmreg`.
- R: `cgmreg_stata(df, y, xvars, clusters, weight = , subset = , k_extra = , keep = )` in the library (Python twin `cgmreg_stata`). It takes no factor-variable terms: expand them with `stata_rmcoll(df, terms)`, pass every expanded column (base and omitted ones included) as `xvars` and `keep = rc$keep`; K is then counted right. Without `keep` it applies the `syminv_keep()` screen (A2). It solves by QR (`.reg_qr_ls`), not by inverting X'X (cond(X'X) reached 3e13 with year × country trends). `k_extra` is only for `e(b)` columns not passed in `xvars` (empty `xi:` levels): do not also pass the omitted count.
- `cgmreg` posts each count twice, as `N_clus<i>` and `N_clus_<varname>`; `cgmreg_stata()` returns both.
- Evidence: Dell, Jones, and Olken 2012 (R and Python, 84/88 + 4 K8 waivers each; synth case ols-cgmreg-fv, `cgmreg y x1 x2 i.fe2 x3` with x3 collinear, 10/10 R and Python). Alsan 2015 re-run 2026-11-08: Alsan 2015 posts 44 clusters where `e(sample)` has 43/41 (outcomes with missing values); both cold translations found the library counting on the estimation sample, fixed the same day (synth case adv-ols-cgmreg-c, where 40 clusters are posted and 37 are in the sample, 10/10 R and Python). Spolaore and Wacziarg 2009, 2018 (r2_a 0.028290 > r2 0.028186 at bilateral_cluster.do:249, matched); Pascali 2017; Schulz et al. 2019 (1166/1166); Michalopoulos and Papaioannou 2016. CONFIRMED.

**F8. `regress, vce(hc2)` and `vce(hc3)`.**
- Rule: V = (X'WX)⁻¹ [Σ m_i x_i x_i'] (X'WX)⁻¹ with m_i = (w'_i e_i)²/(1 − h_i)^p (p = 1 for HC2, 2 for HC3) and leverage h_i = w'_i x_i'(X'WX)⁻¹x_i for unweighted/`[aw]`/`[pw]` fits; under `[fw]`, m_i = w_i e_i²/(1 − h_i)^p with unweighted h_i = x_i'(X'WX)⁻¹x_i. `[pw]` with `vce(hc3)` is refused with r(198).
- Applies to: `regress`.
- R: `stata_reg(..., vce = "hc2" | "hc3")` in the library (Python twin `stata_reg`).
- Evidence: synth case ols-regress-core (10/10 R and Python); Hanlon 2015 (17/17). CONFIRMED.

**F9. On huge-scale or near-collinear designs, fixest's VCE path loses digits.**
- Rule: compute b by QR and V from `lm` + `sandwich`, or rescale columns by their norms before inverting. Example: Ashraf and Galor 2013 "b via QR (matches Stata to ~1e-10 where solve(X'X) drifts at 1e-6)".
- Applies to: `regress`, `newey`, `xtreg`.
- R: `stata_reg()`, `stata_areg()`, `xtreg_fe_stata()` and `newey_stata(..., scaled = TRUE)` in the library solve by pivoted QR / column-scaled QR rather than unscaled normal equations.
- Evidence: Andersen et al. 2017; Palma 2022; Ashraf and Galor 2013. CONFIRMED.

## G. IV family

**G1. `ivregress 2sls` without `small` is asymptotic.**
- Rule: iid uses σ² = RSS/N; `vce(cluster)` is the UNADJUSTED sandwich (no G/(G−1), no (N−1)/(N−K)); robust has no N/(N−K).
- With `small` (e.g. `vce(hac nw L) small` or `, small`) the factor is N/(N−K) for robust and (G/(G−1))·(N−1)/(N−K) for cluster.
- R: `ivregress_2sls_stata()` in the library (Python twin `ivregress_2sls_stata`, with `small = FALSE` default and `small = TRUE` option), or `ivreg2_stata()`. Never use `AER::ivreg` + `sandwich::vcovCL` defaults, which add the CR1 factors.
- Applies to: `ivregress 2sls`.
- Evidence: synth cases cov-ivregress-1, cov-ivregress-2 (10/10 R and Python); Markevich and Zhuravskaya 2018; Nakamura and Steinsson 2014; Autor, Dorn, and Hanson 2013 (174/174); Palma 2022. CONFIRMED.

**G2. The `ivregress liml` VCE bread is (X'K_mX)⁻¹, with K_m built from the LIML κ (the smallest generalised eigenvalue), and the scores are the same Pz X-based scores as 2SLS.**
- Applies to: `ivregress liml`.
- R: `ivregress_liml_stata()` in the library (Python twin `ivregress_liml_stata`).
- Evidence: Nakamura and Steinsson 2014 (100/100). CONFIRMED.

**G3. Old `ivreg` (pre-ivregress) is small-sample.**
- Rule: iid uses s² = RSS/(N−K) with V = s²(X'PzX)⁻¹; `robust` is the sandwich × N/(N−K); `cluster` is the sandwich × (G/(G−1))·(N−1)/(N−K).
- Residuals use the raw endogenous regressors.
- Applies to: `ivreg`.
- R: `ivregress_2sls_stata(..., small = TRUE)` in the library (Python twin `ivregress_2sls_stata(..., small=True)`).
- Evidence: Spolaore and Wacziarg 2009, 2018; Banerjee and Iyer 2005 ("verified bit-exact"); Angrist and Lavy 1999. CONFIRMED.

**G4. `ivreg2` without `small` is large-sample: use `ivreg2r::ivreg2(small=FALSE)`. Only `, small` means `small=TRUE`.**
- `ivreg2` with no `(endog=iv)` block is OLS under ivreg2's VCE conventions.
- `ivreg2r` reproduces two-way `cluster(a b)` with `[aw]`, and `bw()`/`kernel()` HAC.
- Applies to: `ivreg2`.
- R: `ivreg2_stata()` in the library (Python twin `ivreg2_stata`), or `ivreg2r::ivreg2(..., small = FALSE)`. Do not use `small = TRUE` unless the do-file says `, small`.
- Evidence: synth cases cov-ivreg2-1, cov-ivreg2-2, post-predict-ivreg2 (10/10 R and Python); Autor et al. 2020 (458/458); Chaney 2013 (139/139); Chen, Kung, and Ma 2020; Ashraf and Galor 2013; Mokyr, Sarid, and van der Beek 2022. CONFIRMED.

**G5. `ivreg2` decides collinearity by its own sweep, not by a QR rank test: the weighted, demeaned cross-product of [inexog, exexog, endog] swept by invsym in varlist order. `partial(vars)` gives the same coefficients as including the variables, but they disappear from `e(b)`.**
- Passes: with endogenous regressors, the endogenous alone first, then all together. An endogenous regressor dropped against the instruments is reclassified as exogenous and posted first among the exogenous, and the sweep is rerun; `inexog_ct`/`endog_ct` count after the reclassification.
- Posting: under `partial()` a collinear regressor is not posted at all; without it, it is `o.<name>` in its varlist place (an intra-endogenous duplicate too). Collinear instruments are never posted.
- Float shares that sum to one up to float noise are collinear by this rule; a QR test at 1e-7 keeps them and gives share coefficients of order 1e5.
- The weights are ivreg2's normalised ones (aw/pw rescaled to sum to N); the sweep's tolerance is relative to the centred diagonal (the cross-product is demeaned unless `nocon`; compare A3's table).
- Applies to: `ivreg2`.
- R: `ivreg2_stata(..., partial = vars)` applies the rule itself through `ivreg2_collin()` (Python twins `ivreg2_stata`, `ivreg2_collin`). Do not pre-screen by hand, and do not use `rmcoll_keep()` for ivreg2.
- Evidence: Chaney 2013; Dippel 2014; synth case adv-ivreg2-g (float shares as controls with `partial(i.city)`, partialled under aweights, as instruments, with `small`; 10/10 R and Python); Heblich, Trew, and Zylberberg 2021, reduced.do (share_manager_1817). CONFIRMED.

**G6. `ivreg28` (2.1.22) `e(idstat)` is the Anderson canonical-correlation LR statistic, −(N−dofminus)·ln(1−cc_min), NOT the LM statistic N·cc. `ivreg28` posts `e(cd)`/`e(cdf)` but NO `e(widstat)`.**
- `ivreg2` 4.1.12 posts the LM form (`r(chi2)/r(N)*(N-dofminus)`) and `e(widstat)`.
- Applies to: `ivreg28` (likely also `ivreg29`/`ivreg210`; I did not check those).
- R: `iv28_stata()` in the library (Python twin `iv28_stata`).
- Evidence: `ivreg28.ado` lines 1736, 2110-2114, 2383 ("Anderson canon. corr. LR statistic"); `ivreg2.ado` lines 1671, 2053-2057. An audit re-run of a pilot package matched 130/130 after converting LM to LR. CONFIRMED (ado source plus audit re-run).

**G7. Official `xtivreg, fe vce(cluster)` uses the factor G/(G−1)·(N−1)/(N−K−1). `_cons` = ȳ − x̄'b, and its SE comes from the augmented meat.**
- Applies to: `xtivreg, fe`.
- R: `xtivreg_fe_stata()` in the library (Python twin `xtivreg_fe_stata`).
- Evidence: Palma 2022 (338/350; the waivers concern xtreg). CONFIRMED.

**G8. `xtivreg2, fe`.**
- Rule: drop singleton panels (one observation in the estimation sample) first; the cluster sandwich gets NO dof factor without `small`.
- Collinearity (`rmcollright2`) is checked in the order inexog (variables, then dummies), exexog, endo.
- Applies to: `xtivreg2`.
- R: `xtivreg2_fe()`, `xtivreg2_fe_ls()` and `xtivreg2_fe_stata()` in the library (Python twins in `common.py`).
- Evidence: Becker and Pascali 2019; Tabellini 2020 (green via waivers that concern other records). CONFIRMED.

**G9. `mmoulton` 2SLS path.**
- V = s²(X'PzX)⁻¹ with s² = RSS/(N−kr), residuals from the raw endogenous variables.
- The intraclass-correlation tokens are depvar, then the fitted endogenous variables, then `e(insts)` (included exogenous, then excluded); the excluded instruments fall off the tail.
- `_cons` gets the factor 1 + K·ρ_e.
- Applies to: `mmoulton`.
- R: `mmoulton_stata()` in the library (Python twin `mmoulton_stata`; `endog =` and `inst =` select the 2SLS branch).
- Evidence: Angrist and Lavy 1999 (62/62). CONFIRMED.

**G10. `ivreg2` posts `e(df_r)` only under `small`, and its weak-identification scalars depend on the VCE.**
- `e(cd)` is the smallest Cragg-Donald eigenvalue (with several endogenous regressors it was posted as a vector by the old port).
- Under the conventional (iid) VCE, `idstat` is Anderson's LM and `widstat` the Cragg-Donald F; `e(rkf)` is not posted.
- Applies to: `ivreg2`.
- R: `ivreg2_stata()` in the library (Python twin `ivreg2_stata`).
- Evidence: synth cases adv-ivreg2-b, adv-ivreg2-d (10/10 R and Python). CONFIRMED.

**G11. `ivreg2` (and `ivreghdfe`) compute the robust and cluster KP statistics with the community `ranktest`, including its sweep inverse of a possibly indefinite matrix; and e(j) is missing whenever the robust/cluster S is rank-deficient.**
- ivreg2 4.x calls ranktest 2.0 for idstat, widstat and rkf. ranktest partials the included exogenous out of Y (the endogenous regressors) and Z (the excluded instruments) on the weighted sample, divides each column by its UNWEIGHTED sd (N − 1 divisor), and inverts with invsym, the sweep that skips non-positive pivots.
- One endogenous regressor: ranktest's rank-0 branch. Two or more (K1): its SVD branch for the test of rank K1 − 1 (T = chol(Qzz)′π chol(Qyy)′⁻¹ and its full SVD; A and B from the trailing blocks; λ = (B⊗A′)vec T; Var = (B⊗A′)Ω(B⊗A′)′ with Ω the score covariance rotated by the Cholesky inverses; J = N λ′ invsym(Var) λ).
- Two-way clustering: S = S₁ + S₂ − S₁₂ need not be PSD, so the sweep's pivot choices decide the statistic. A port using `solve`/`inv`/`pinv` matches only where S is PSD: on adv-ivreg2-i a pseudo-inverse in place of invsym is off on rkf by 0.22 relative (draw 1) and by a relative error of 30 (draw 6, Var indefinite), while the sweep port is within 4e-14.
- fweights under robust or cluster: N = Σfw; the robust meat is Σ w s s′, the cluster meat sums w s within each cluster; without clusters rkf = J/N·(N − L − sdofminus)/L1; Cragg-Donald cd = r²/(1 − r²) from the smallest canonical correlation, cdf = cd·(N − L − sdofminus)/L1.
- e(j): after J is computed (and set to 0 for an exactly identified model), ivreg2 posts e(j) and e(jp) missing whenever a robust or cluster S has rank below the instrument count, e(rankS) < e(rankzz), so an exactly identified model can post j = . instead of 0. The bound is rank S, not the cluster count: under two-way clustering rank S can exceed the smaller cluster count (adv-ivreg2-i draw 8: 5 × 69 clusters, rank S = 6 = L, J posted).
- Applies to: `ivreg2`, `ivreghdfe` (on the partialled data, no constant, the absorbed dof as sdofminus in rkf).
- R: `ivreg2_stata()`, `ivreghdfe_stata()` in the library (internals `.ivreg2_kp_2way()`, `.ivreg2_jmissing()`; Python twins).
- Evidence: ranktest.ado 2.0.04 (community package); cases adv-ivreg2-c, adv-ivreg2-i, adv-ivreg2-j, adv-ivreghdfe-b, adv-ivreghdfe-c, adv-ivreghdfe-d (10/10 R and Python; the four round-3 cases also 30/30). CONFIRMED.

## H. Maximum-likelihood and nonlinear

**H1. For logit/probit/poisson cluster VCE: V = G/(G−1)·H⁻¹(ΣS_gS_g')H⁻¹ with no (N−1)/(N−k).** probit uses the OBSERVED Hessian. For logit and poisson the canonical link makes the observed Hessian equal the expected one.
- Rank-deficient cluster V: e(rank) is the rank of e(V) (at most G−1). When that is short of the parameter count, Stata posts df_m = rank − (number of constants/cut points) and chi2 = "." for `logit`, `probit`, `ologit`, `oprobit` and `poisson` (cases adv-probit-e, adv-logit-e: 4 clusters, rank 3, df_m 2, chi2 .; one exception waived under K7).
- A missing cluster id drops the row from e(sample), but under `vce(cluster)` the constant-only fit behind e(ll_0) uses the rows WITH a missing id for `poisson` and `tobit`.
- Applies to: `logit`, `probit`, `poisson`.
- R: `logit_stata()`, `probit_stata()`, `vcov_probit_stata()` and `poisson_stata()` in the library (Python twins in `common.py`).
- Evidence: synth cases cov-logit-1, post-predict-logit, cov-probit-1, post-nlcom-probit, post-predict-probit, cov-poisson-1 (10/10 R and Python); Chaney 2013; Banerjee et al. 2019; Dippel 2014; Paker, Stephenson, and Wallis 2023; Banerjee et al. 2015; Matranga 2024. CONFIRMED.

**H2. Perfect prediction (`_binperfect`): compare each column's range over failures with its range over successes, drop the rows the rule names, omit the column, and repeat until stable.**
- Rule, with m0/M0 the min/max of x over failures and m1/M1 over successes (restarting from the first column after every drop):
 1. Failures constant at m0, and m0 equal to m1 or M1: "x != m0 predicts success perfectly". Drop the rows with x ≠ m0 and omit x. Symmetrically, successes constant at m1 and m1 equal to m0 or M0: "x != m1 predicts failure perfectly".
 2. Otherwise, if M0 == m1 (or M1 == m0), keep only the rows with x == M0 (resp. M1) and omit x.
 3. Otherwise, if the ranges are disjoint (M0 < m1 or M1 < m0): "predicts data perfectly", no row survives, r(2000).
- For a 0/1 indicator (a factor level or dummy), rule 1 is the familiar case: when every observation with x ≠ 0 has the same outcome, omit x and drop those observations. A continuous x is covered too: `c` equal to 2.5 for every failure, with successes ≥ 2.5, gives "c != 2.5 predicts success perfectly; c omitted and 51 obs not used".
- A constant outcome is "outcome does not vary", r(2000).
- `e(N)` and `e(sample)` shrink accordingly.
- Factor levels that predict perfectly are dropped observation-wise first; the collinearity drop (A1) follows.
- Interaction varlists: the rule walks every column of the expanded varlist in order: plain variables, the levels of `i.` factors, and every interaction cell (`c.x1#c.x1`, `2.f#c.x`, `2.f#1.d`). Base cells are zero columns and never fire. A separating cell is r(2000) ("outcome = f#x1 > .29 predicts data perfectly"); a cell constant on one outcome drops its rows and is posted omitted (`2o.f#co.x`, `2o.f#1o.d`, `co.x3#co.x3`). The varlist is expanded on the sample BEFORE the rule (levels, base levels, order) and collinearity runs on the sample AFTER it: with `i.f i.f#c.x` (or `c.x##i.f`) and 2.f separated, the rule drops 2.f's rows and the all-zero `2.f#c.x` is then omitted for collinearity, posted `2o.f#co.x`. Not established: whether Stata tests a base-marked cell that is not a zero column (none arises from the expansion). R: `stata_perfect_pred()` takes `c.v`, `c.a#c.b` and `c.a##c.b` terms; `stata_perfect_pred_fv()` passes every cell to the scan, and `logit_stata()`/`probit_stata()` use it automatically for `#`/`##`/`c.` varlists (`pp = FALSE` skips the rule). Before 2026-11-09 the port tested degree-one terms only. Verified on cases adv-logit-d, adv-probit-d, adv-logit-fvrule-a..d, adv-margins-inter-a (10/10 R and Python).
- Completely determined outcomes (e(N_cds), e(N_cdf)): a success counts when its fitted index exceeds 18 (logit) or 6 (probit), strictly, and a failure when it is below −18/−6; observations on the wrong side are not counted; under fweights the count is the weight sum. Verified across threshold boundary checks (index at 17.99/17.9999/18/18.0001/18.01: only the last two count); cases adv-logit-f, adv-probit-f.
- Applies to: `logit`, `probit`.
- R: `stata_perfect_pred()` in the library (called automatically by `logit_stata()` and `probit_stata()`; Python twin `stata_perfect_pred`).
- Evidence: synth cases bin-perfect-pred, post-predict-logit, post-predict-probit, post-nlcom-probit (10/10 R and Python); Paker, Stephenson, and Wallis 2025 (14/14); Matranga 2024 (23/23). CONFIRMED.

**H3. Converge harder than glm's default, then polish with Newton steps.**
- Rule: use `glm.control(epsilon=1e-12..1e-15)`. Stata's `ml` stops at nrtol g'H⁻¹g < 1e-5 together with ptol/vtol.
- To hit Stata's stopping point (needed only on flat directions), replicate moptimize's d2 stepper: a full NR step, then forward extensions of size step/8 that double while they improve, halving on failure; initial values from Stata's Poisson starting-value search or a constant-only model.
- Applies to: `poisson`, `probit`, `logit`, `xtpoisson`.
- R: `stata_ml_nr()`, `poisson_stata()`, `logit_stata()`, `probit_stata()` and `xtpoisson_fe_stata()` in the library (Python twins in `common.py`).
- Evidence: Dippel 2014 (91/92); Banerjee et al. 2015 (479/480). CONFIRMED.

**H4. Use the Hessian inverse from Stata's symmetric sweep on the FULL Hessian, with the collinear columns left unswept. This reproduces SEs along near-separated directions.**
- Applies to: `probit`/`logit` with omitted columns.
- R: `moptimize_invsym()` and `stata_invsym()` in the library (used by `stata_ml_nr()`, `logit_stata()` and `probit_stata()`).
- Limits: on an ordered probit with clustered VCE and near-separated categories (van Dolder et al. 2015, Analyses.do lines 60/62) the sweep inverse is still 4.9e-3 from Stata, and other exact inverses land 2.5e-3 to 5.3e-3 away: the sandwich amplifies rounding along the weak direction. Waive those SEs as K9.
- Evidence: Banerjee et al. 2015 (one remaining waiver, condition number 6e16). CONFIRMED.

**H5. `xtpoisson, fe`: the default VCE is OIM; `vce(robust)` clusters on the panel variable with NO dof adjustment.**
- Stata's DEFAULT (no vce option) is OIM: V = the inverse conditional information, and the model chi2 is the Wald statistic (an LR test against b = 0 gives a different number: adv-xtpoisson-a, Wald 34.61, LR 36.99). The port's default is `vce = 'robust'` (the corpus's usual spelling): pass `xtpoisson_fe_stata(..., vce = 'oim')` for a bare `xtpoisson, fe`.
- Singleton and all-zero panels are dropped, and collinear or within-panel-constant regressors are left out of e(b) altogether; base columns stay, including the base cell of `i.f#c.x2` beside `x2` (`1b.f#co.x2`). Probe verified against Stata; cases adv-xtpoisson-a/b/c.
- Applies to: `xtpoisson, fe`.
- R: `xtpoisson_fe_stata()` in the library (Python twin `xtpoisson_fe_stata`).
- Evidence: Juhász 2018 (745/745); Becker and Pascali 2019. CONFIRMED.

**H6. `clogit` maximises the EXACT conditional likelihood.**
- Likelihood: ll_g = Σ_cases η − ln E_k(e^η), using elementary symmetric polynomials. This equals `survival::clogit(method="exact")` or `coxph(ties="exact")`; it is NOT McFadden's likelihood.
- Groups with k = 0 or k = n are dropped. ll_0 = −Σ ln C(n_g, k_g).
- Robust/cluster V = (G/(G−1))·D·ΣS_gS_g'·D, with group or cluster scores from a dynamic-programming recursion.
- With `iterate(n)`, start from the ado's initial `logit y x` and replay n Newton steps with step-halving.
- Order of the passes: collinearity on the full sample (`o.x3`), then the groups without outcome variation are dropped (e(N_drop), e(N_group_drop)), then columns with no within-group variance are omitted (`o.z`, "omitted because of no within-group variance"). `vce(robust)` clusters on the group and leaves e(N_clust) missing. `xtlogit, fe` is the same; factor variables are allowed. R: `clogit_stata(..., vce = 'robust')`. Probe verified against Stata; cases adv-clogit-a/b/c, adv-xtlogit-fe-a.
- Applies to: `clogit`.
- R: `clogit_stata()` and `xtlogit_fe_stata()` in the library (Python twins `clogit_stata`, `xtlogit_fe_stata`).
- Evidence: Paker, Stephenson, and Wallis 2023 (19/24 + 5 waived); Banerjee et al. 2019 (112/112). CONFIRMED.

**H7. `oprobit`/`ologit`: `e(N_cd)`, the completely determined observations, counts those whose observed outcome has 1 − P < 1e-6; `e(b)` names are `<depvar>:<x>` and `/cut1` … `/cut(J−1)`.**
- `N_cd`: verified across 300 near-separated fits: every observation with 1 − P(observed) up to 9.72e-7 counted, none from 1.06e-6 up. The Base Reference Manual says only that such probabilities are "almost 1".
- Names: the gate strips a single equation prefix and reads `/cut1` and `cut1:_cons` as `cut1`, so the port's bare `age`, `cut1` match.
- `ologit` follows the same `N_cd` rule (1 − P(observed) < 1e-6), and fweighted fits of both count by weight (`ologit_stata()`, `oprobit_stata()`).
- R: `oprobit_stata()` (Python twin) posts `N_cd` by this rule.
- Evidence: van Dolder et al. 2015 (6 counted, the next at 0.10); synth case cov-oprobit-1 (0; nearest 0.0078; 10/10 R and Python). CONFIRMED.

**H8. Weights in the ML commands: `aweight` is r(101) for `logit`, `probit`, `ologit`, `oprobit`, `poisson`, `nbreg`; `fweight` gives N = Σw and OIM by default; `pweight` gives robust by default and N = rows; a zero or missing weight takes the row out of e(sample).**
- fweight: robust meat Σ w s s'. Under pweights `poisson` leaves e(ll_0) and e(r2_p) MISSING, but `nbreg` posts them.
- Probed for logit, ologit and poisson (same parser for the others).
- R: `weight =`, `wtype =` in `logit_stata()`, `probit_stata()`, `ologit_stata()`, `oprobit_stata()`, `poisson_stata()`, `nbreg_stata()` (Python twins).
- Evidence: cases adv-logit-b/c, adv-probit-b/c, adv-ologit-b/c, adv-oprobit-b/c, adv-poisson-b/c, adv-nbreg-e/f. CONFIRMED.

**H9. `tobit` aweights are inverse-variance weights: σᵢ² = σ²/wᵢ (w normalised to sum to N) in an UNWEIGHTED likelihood. The weighted-sum likelihood gives the iweight answer instead.**
- Fit it as the unweighted model on √w-scaled y, X and limits.
- R: `tobit_stata(..., weight =, wtype = 'aweight')` (Python twin).
- Evidence: verified against Stata (aw: ll −291.730103, b .512765; the weighted-sum fit −276.420149 / .510587 equals `[iw=]` normalised); case adv-tobit-d. CONFIRMED.

**H10. Exposure in `poisson`/`nbreg`: a missing exposure drops the row; a zero or negative exposure on the sample stops with r(459) "exposure() must be greater than zero".**
- R: `poisson_stata(..., exposure =)`, `nbreg_stata(..., exposure =)` (Python twins).
- Evidence: cases adv-poisson-a/e. CONFIRMED.

**H11. `nbreg` under fweights starts the full model at the constant-only point (iteration 0's log likelihood equals the constant-only one), even when the shifted Poisson start would be better; pweighted and unweighted fits use the shifted start.**
- R: `nbreg_stata()` (Python twin).
- Evidence: case adv-nbreg-f (e(ic) matches on every draw only with this rule). CONFIRMED.

**H12. `heckman, twostep` sample: the selection indicator and its regressors are required on every row; the outcome and its regressors only on SELECTED rows.**
- A non-selected row with a missing outcome regressor stays; a selected row with a missing outcome is dropped altogether.
- R: `heckman_twostep_stata(..., subset =)` (Python twin).
- Evidence: case adv-heckman-a. CONFIRMED.

**H13. `ologit`/`oprobit` categories are the outcome's distinct values in order (0, 2, 3, 7 is four categories), and there is no perfect-prediction rule.**
- A level all in one category is estimated: its coefficient runs off until the optimiser stops (K9 territory), and its rows count in N_cd (H7).
- R: `ologit_stata()`, `oprobit_stata()` (Python twins).
- Evidence: case adv-ologit-a. CONFIRMED.

**H14. `nl`: a fitted function missing on sample rows at the starting values is r(1400) "initial values not feasible" (not r(480)); `vce(robust)` and `vce(cluster)` scale as regress does.**
- `vce(robust)` = invsym(J'J)(Σ r²JJ')invsym(J'J)·n/(n−k). `vce(cluster)` uses G/(G−1)·(n−1)/(n−k), posts e(df_r) = G−1 and e(df_t) = G (used in r2_a); msr/rmse keep the unclustered df.
- Iteration limit: the current nl stops at min(300, c(maxiter)), i.e. 300 under the default c(maxiter) = 16000 (200 under `set maxiter 200`); `iterate(#)` overrides it. Reaching the limit is r(430) "convergence not achieved"; Stata also posts e() with e(converged) = 0, while the port raises. `nl_stata(maxiter = NULL)` applies this default (the port used 100 and posted the unconverged fit until round 3).
- Not matched: from a start far from the optimum (y = a·exp(−b x) started at a = 1e4, b = 60) the port's moptimize emulation and Stata part ways draw by draw, one converging where the other reaches the limit.
- R: `nl_stata(..., subset =, vce = 'robust'|'cluster', cluster =, maxiter =)` (Python twin).
- Evidence: cases adv-nl-a/b/c; iteration limit: case adv-nl-h (10/10 R and Python). CONFIRMED.

**H15. `mixed` with zero weights keeps the row in e(N) but it contributes nothing (the fit equals the one without the row). A port gap must stop with a plain error, never a `stata_error` with an r() code Stata does not raise.**
- Agents read a port's `stata_error` as Stata's own failure: the mixed port once raised r(430) for an unported random-intercept shape. Unported covariance() structures now stop with a plain error.
- R: `mixed_stata()` (Python twin).
- Evidence: case adv-mixed-b. CONFIRMED.

**H16. `xtlogit, re` default (no vce option) is OIM: e(V) is the model-based inverse Hessian, the Wald chi2 is taken on it, and there is no e(N_clust).**
- The port's default is `vce = 'robust'`: pass `xtlogit_re_stata(..., vce = 'oim')` for a bare `xtlogit, re`.
- R: `xtlogit_re_stata()` (Python twin).
- Evidence: case adv-xtlogit-re-b. CONFIRMED.

**H17. `nl` under `version` < 15 is a different algorithm (the pre-moptimize Gauss-Newton loop) and posts e(delta) and e(cj): port it with `nl_stata(..., version = 14)`.**
- Iterations: forward differences h_j = 4e-7(|b_j| + 4e-7) (e(delta) = 4e-7); the step is the coefficient vector of `regress r J_1 … J_k, noconstant` (r the residual, J the derivative columns), so a zero or collinear derivative column takes no step; halving while rss rises or cannot be evaluated; convergence when every |Δb_j| ≤ 1e-5(|b_j| + 1e-3) and |Δrss| ≤ 1e-5(rss + 1e-3); e(ic) counts Gauss-Newton iterations, not halvings.
- The step: reproduces Stata's first trial point bit for bit with `regress`, and not with `mat accum` + `invsym`, Mata `invsym`, `cholsolve`, `qrsolve` or `lusolve`. The port solves it by pivoted QR on the columns the sweep keeps, as the library's regress does; that is not Stata's arithmetic to the last bit. Whether a step is accepted after k halvings can turn on two rss values equal to ~1e-12 relative (Heblich 202#1375: Stata accepts at factor 2^-13 and converges at iteration 14; the QR step matches, the former invsym step needed 15; ic1.R), and next to a log singularity the 1–4-ulp step difference reaches rss (K12).
- Iteration limit: `maxiter = NULL` is c(maxiter) = 16000 under `version` < 15 (no lower cap found); reaching the limit is r(430).
- Posted: e(cj) = the LAST parameter whose derivative column has sd < 1e-5(|mean| + 1e-3), so an all-zero (capped) column counts; tss is centred when cj > 0; df_m = estimable − (cj > 0), which can be −1; df_r = N − estimable; V = msr·invsym(J'J) on the last iteration's J and e(rank) = rank of V; r2 = mss/tss can be negative; msr, rmse and r2_a only when df_r > 0; e(converge) and e(k_aux) for evaluator programs only.
- Sample: the expression's variables are NOT marked out; a missing regressor is r(480).
- Use `nl_stata(..., version = 14)` (with `program = TRUE` for an evaluator program `nl name @ y, parameters()`) whenever the do-file sets `version` < 15 before `nl`; the default is the Stata 19 path (H14). The version-14 path computes only the default (gnr) VCE: a `vce =` other than `'gnr'`, or any `cluster =`, is refused (R `stop()`, Python `NotImplementedError`, "not ported"; J8).
- Values fed to the evaluator through `global`/`local` macros: H18.
- Not established by a probe: the tiny-step rule (below a factor of 1e-10 the step is taken) and the r(430) exits when the derivatives or the rss cannot be computed; both come from the Heblich, Trew, and Zylberberg 2021 translation's 5,026-call evidence. The r(430) at the iteration limit is probed (it1.do, it2.do, it4.do).
- Seen in: Heblich, Trew, and Zylberberg 2021, about 26,000 `nl` calls under `version 14`.
- Evidence: verified on Stata 19 under `version 14`; cases adv-nl-d, adv-nl-e (degenerate fits: cj 1/2/3, df_m −1, rank 0), adv-nl-f (r(480)), adv-nl-g, adv-nl-h, 10/10 R and Python. CONFIRMED.

**H18. Values a do-file passes to an `nl`/`ml` evaluator through macros (`global x = var[i]`, `global c = .93`) reach it as `%18.0g` text, not as the variable's double: translate each with `.stata_macro_num()`.**
- Rule: apply `.stata_macro_num()` (Python `_stata_macro_num()`, D5) to every value the do-file stores with `global`/`local m = exp` before the evaluator reads it, constants included. With the macro texts, every derivative evaluation of a Heblich, Trew, and Zylberberg 2021 fit matches Stata bit for bit; with the variables it does not.
- Check the session too: the Heblich reference ran under `set type double` (reproduces bit for bit under `set type double`, not under default float).
- Observed, not isolated by a probe: Stata's `egen mean()` differed from the translation's own mean by an ulp on some rows.
- Applies to: `nl` and `ml` evaluator programs, and any program a loop feeds through macros.
- Seen in: Heblich, Trew, and Zylberberg 2021, Replication_experiments.do.
- Evidence: case adv-nl-g (all inputs and start values through `%18.0g` macros, 10/10 R and Python). CONFIRMED.

## I. Time series, spatial, quantile and other community commands

**I1. `newey` with `force` on a `tsset` PANEL sums the autocovariances WITHIN each panel. V carries the factor N/(N−k).**
- Applies to: `newey`.
- R: `newey_stata(df, y, xvars, timevar, lag, panelvar = )` in the library (Python twin `newey_stata`).
- Evidence: Hanlon 2015 (17/17). CONFIRMED.

**I2. For numerical parity on near-collinear lag designs, invert `newey`'s bread through a column-scaled QR.**
- Applies to: `newey`.
- R: `newey_stata(..., scaled = TRUE)` in the library (Python twin `newey_stata`).
- Evidence: Palma 2022. CONFIRMED.

**I3. `acreg` defaults.**
- Kernel: UNIFORM, w = 1(d ≤ dist); Bartlett only with the `bartlett` option. Without `spatial`, V is HC0.
- `widstat` must reproduce acreg's own formula: the KP rk F × (N_clust−1)/N_clust with N_clust = 100 (`nbclust` default), and the dof term N − iv_ct − sdofminus, which double-counts the included exogenous variables and the constant.
- With an empty instrument set, the port's KP block is singular; use the OLS path.
- `pfe1(g)`: y and every regressor are demeaned within g on the estimation sample; the constant stays (≈ 0) and no degrees of freedom are charged for g (`Fdf2 = N − k`). `acreg_stata(..., pfe1 = 'g')`. IV mode with `pfe1` is untested; `pfe2` is not ported.
- Applies to: `acreg`.
- R: `acreg_stata()` in the library (Python twin `acreg_stata`; `bartlett = FALSE` is the default, and `x_end = character(0)` / `None` runs the OLS spatial path).
- Evidence: Drelichman, Vidal-Robert, and Voth 2021 (16/16 `pfe1` records, R and Python; synth case sp-acreg-pfe1 10/10). Matranga and Natkhov 2026 (86/86; 19 reference acreg records carry widstat and match). CONFIRMED.

**I4. A harvested `x_ols` record holds either the ado's internal regression or the Conley V: read its coefficient names.**
- Tempvar names (`__000005…`): the harvest hooked `x_ols` generically and recorded the ado's internal `reg Y X1-Xk, noconstant`, with conventional SEs. Reproduce that regression.
- The regressors' own names: the harvest re-posted the spatially corrected covariance `x_ols` leaves in `cov_dep`, so the SEs are the Conley SEs, equal to the "s.e. corrected for spatial dependence" column of `x_ols`'s printed table. The estimator is not positive semi-definite: a negative variance (seen on a near-zero `constant`) is recorded as a missing se.
- `x_ols` copies only the FIRST `xreg()` regressors, so it truncates an `xi`-expanded varlist.
- Old `x_ols_JP` variants reject `if`.
- Applies to: `x_ols`.
- R: `x_ols_stata()` in `common.R` gives the Conley V (Python twin in `common.py`). Above 3,000 observations it sums the kernel in row blocks over distinct locations (rows sharing coordinates and cutoffs are added first: Nunn and Qian’s (2011) 13,646 people in 1,480 towns take seconds, not minutes). A negative variance is returned as is in V; Stata posts no se for it, and the gate skips an se the reference lacks.
- Evidence: Chen, Kung, and Ma 2020 (70/70, internal-regression records); Markevich and Zhuravskaya 2018 (the reference died at the old variant); Nunn and Qian 2011, Alsan 2015: `x_ols_stata()` matched 7/7 (Alsan 2015) and 6/6 (Nunn and Qian 2011) Conley records. CONFIRMED.

**I5. `reg2hdfespatial`.**
- Rule: demean y and X on the (panel, time) FEs; drop collinear demeaned X with `syminv_keep`; then take the Hsiang `ols_spatial_HAC` VCE (Bartlett spatial kernel within each period plus Bartlett serial kernel within each panel).
- Applies to: `reg2hdfespatial`.
- R: `reg2hdfespatial_stata()` and `iteralg_stata()` in the library (Python twins in `common.py`).
- Evidence: Becker and Pascali 2019 (2 waived at the 1e-5 SE level). CONFIRMED.

**I6. `felsdvreg` (AKM two-way FE residuals) can be ported by alternating projections. The `_cons` of a fully demeaned outcome is floating-point dust; waive it.**
- Applies to: `felsdvreg`.
- R: `felsdvreg_stata()` in the library (Python twin `felsdvreg_stata`).
- Evidence: Pascali 2017. CONFIRMED.

**I7. `qreg`'s default VCE depends on version.**
- StataNow (≥13): `vce(iid)` with `method(fitted)` and the Hall–Sheather bandwidth at the 95% level.
- `version 12`: the old sparsity estimator f = (2√N − k)/(N·(r₍j1₎ − r₍j2₎)), with w = round(√N).
- Point estimates come from `quantreg::rq`.
- Applies to: `qreg`.
- R: `qreg_stata(df, y, xvars, tau = , level = , version = )` in the library (Python twin `qreg_stata`; `version <= 12` selects Stata 12's sparsity VCE, `version >= 13` StataNow's fitted Hall–Sheather VCE).
- Evidence: Baten, Crayen, and Voth 2014 (36/36); Banerjee et al. 2019 (112/112). CONFIRMED.

**I8. `sqreg, reps()`: the LP has alternate optima, and the bootstrap draws come from Stata's mt64 stream with compiled vertex selection. Use `rq(method="br")` and waive both b and SE diffs.**
- Applies to: `sqreg`, `qreg` with ties.
- R: `qreg_stata()` (`quantreg::rq(..., method = "br")` in R, `_rq_br` in Python) with `EXPECTED` waiver lines for LP vertex ties.
- Evidence: `EXPECTED` of Lowes et al. 2017. CONFIRMED (via waiver).

**I9. `pca` + `predict score`.**
- Rule: standardise with the N−1 sd on complete cases and project all rows. The eigenvector sign rule used in the port is "flip if the loadings sum to < 0".
- Applies to: `pca`.
- R: `pca_score_stata(df, vars, comp = 1L)` in the library (Python twin `pca_score_stata`).
- Evidence: Lowes et al. 2017. TENTATIVE for the sign rule.

**I10. `suest` of two regressions: when a later `cap reg` fails, `e()` still holds the suest results, so the harvester records them again (see J3).**
- Applies to: `suest`.
- R: `suest_regress_stata()` in the library (Python twin `suest_regress_stata`); re-emit the previous result when a subsequent `capture` estimation fails (J3).
- Evidence: Schulz et al. 2019. CONFIRMED.

**I11. Community commands often compute on a different list or sample from the one they report. Probe messy data (collinear, missing, zero-weight, `if`) before trusting a port written on complete, positive-weight data.**
- Examples: `nnmatch` measures distance on the raw varlist but runs `_rmcoll` for the bias-adjustment regressions; `ebalance` builds `i.` indicators with fvrevar over the whole dataset, not the if-sample; `ritest` codes the strata/clusters on the if-sample but pools everything else.
- `summarize [aweight=w]`'s r(N) excludes zero weights, which feeds n/(n−1) factors (`ebalance` with `basewt()`, `sgini`'s N).
- R: `nnmatch_stata()`, `ebalance_stata()`, `ritest_stata(touse =)`, `sgini_stata()` in the library reproduce these (Python twins).
- Evidence: synth cases adv-nnmatch-a/b, adv-ebalance-a/b/c, adv-ritest-a, adv-sgini-a (10/10 R and Python). CONFIRMED.

## J. Environment, harvest and gate gotchas

**J1. Records are keyed by (file, START line of the statement, k-th execution).** Emit one dump per execution, in Stata's execution order: loop iterations, repeated program calls and both sides of `if` branches.
- Estimations inside `program define … end` are harvested at the line inside the program. Every call fires them, in call order.
- R: `dump_est()` in `dump_est.R`.
- Evidence: Cantoni, Dittmar, and Yuchtman 2018, all packages. CONFIRMED.

**J2. Only statements whose command is in `harvest.py` `EST` produce records.**
- Prefixes that are stripped: `quietly`, `capture`, `xi:`, `by…:`, `eststo:`, `svy:`.
- Commands that produce NO records: `bs/bootstrap:`-prefixed estimations, `mi estimate`, `simulate` (reps forced to 2), `nnmatch`, `esttab`, `margins`.
- Inline `if <exp> <estimation>` (`if `i' < 3 xi: reg …`): hooked from 2026-11-08, guarded by the same condition. References harvested before that have NO record for them (Drelichman, Vidal-Robert, and Voth 2021: 23 records); a translation that dumps them shows EXTRA. Report such an EXTRA rather than drop the estimation.
- `ols_spatial_HAC` (mixed case) was never matched before 2026-11-08 (harvest.py lower-cased the command but not its list), so older references have no record for it.
- Rule: do not dump those.
- Evidence: Enke 2019; Juhász 2018; Squicciarini and Voigtländer 2015; Banerjee et al. 2015. CONFIRMED.

**J3. A failed `capture <estimation>` leaves `e()` from the previous estimation. References harvested before 2026-11-08 recorded that lingering result at the failed line; from 2026-11-08 the hook is skipped when `_rc != 0`, so there is no record.**
- Old references (the flash-pilot packages): re-emit the earlier result at the failed line, as Schulz et al. 2019 does.
- New references: dump nothing for a failed captured estimation.
- Tell them apart by the record: a record at a captured line whose coefficients equal the previous estimation's is the old behaviour.
- Evidence: Schulz et al. 2019 (translation, `run_all.R:396-397`; old); harvest.py `hook()` (new, 2026-11-08). CONFIRMED.

**J4. The reference stops at the first uncaught error. Translate and dump only what executed; dumping past the stop gives EXTRA.**
- Typical stops: missing data, an unknown command, an old ado variant, a `use` of a file never shipped.
- Evidence: Markevich and Zhuravskaya 2018; Acemoglu and Restrepo 2019; Michalopoulos and Papaioannou 2016; Eggers et al. 2015; Chen, Kung, and Ma 2020; Spolaore and Wacziarg 2009, 2018; Hassell and Holbein 2025. CONFIRMED.

**J5. The harness environment differs from the authors'.**
- `set type double` is prepended (see D1, D2).
- The gate's ado path (the gate's ado path) and a vendored-ado store take precedence; vendored `ado/` folders are added to the adopath.
- Author paths are rewritten line-for-line, and output commands (`outreg2`, `esttab`, `log`) are wrapped in `capture`.
- Consequence: a translation tuned to the reference can disagree with the authors' own logs on float-sensitive values.
- Evidence: the reference harness. CONFIRMED (as a fact about the harness).

**J6. `check.py` does not compare scalars that the translation omits.** Emit `e()` scalars (N_clust, r2_a, F, rank, widstat…) wherever possible, or the scalar conventions go unverified.
- Evidence: the gate (`check.py`). CONFIRMED (as a gate property).

**J7. Never read `reference.jsonl` or `.log` files from R. The gate greps for this.**
- Hard-coding Stata's observed `o.` set or tie order is not caught by the grep, and is against the policy above.
- Evidence: the gate's code-hygiene check. CONFIRMED.

**J8. A port given an option or suboption it does not implement must refuse it (R `stop()`, Python `ValueError`), never compute the default.**
- Use a plain error, not `stata_error()` with a return code Stata would not raise (H15).
- Found in the messy-data sweep: `xtabond2` ignored `collapse` and ran one-step non-robust as robust; both now stop.
- Evidence: synth `xtabond2_gmm()` refusals (adapters/r/lib/xtabond2_stata.R), cases adv-pan-xtabond2-*. CONFIRMED.

**J9. Python: pyfixest 0.60 orders absorbed fixed effects by a Python `set`, so with two or more absorbed effects a pyfixest fit moves in the last bits with `PYTHONHASHSEED`. Loading the port library removes this; a script that calls pyfixest without it does not.**
- Cause: `_encode_fixed_effects` in pyfixest's `estimation/formula/utils.py` builds the effect list from `set(...)`, so the order of the alternating projections follows the interpreter's string-hash seed. `OPENBLAS_NUM_THREADS=1` does not remove it.
- Size: ~2e-15 on post-predict-reghdfe, up to ~1e-8 on the two-FE singleton cases (fe-reghdfe-2fe-sing, adv-fe-reghdfe-2fe-sing-*); the Python ivreghdfe and ppmlhdfe paths move the same way. Inside the gate's tolerances, but reruns and byte comparisons differ.
- Fixed at the source (round 3): loading the Python port library (its `reghdfe` module, `_rh_pin_pyfixest_fe_order()`, run when the module loads) replaces that function, in `formula/utils` and in `formula/model_matrix`, with one that encodes the effects the same way but keeps them in the order the formula writes them. Every `pf.feols`/`pf.fepois` call made after the library is loaded, in the library or in the translated script, is then independent of the hash seed; with one absorbed effect the formula string is unchanged.
- Rule: load the library (or, when copying functions, `_rh_pin_pyfixest_fe_order()` and a call of it) before the first pyfixest call. A script that imports pyfixest without it is still hash-seed dependent: run it with `PYTHONHASHSEED=0` set before the interpreter starts (setting it inside the script has no effect). The synth harness (run.py) still pins `PYTHONHASHSEED=0` for its Python engine, so fuzz and bankcheck runs cannot see a new hash-order dependence.
- Evidence: before the patch, PYTHONHASHSEED 1 and 5 give one byte variant of post-predict-reghdfe, 0, 2, 3 and 4 another (dataout md5 506d588e vs 7da825bf); pyfixest alone (`feols` of `y ~ x1 + x2 | unit + yr`) reproduces it; verified against Stata on fe-reghdfe-2fe-sing draw 2 gives two byte outputs. After it, verified against Stata (each case's Python script run directly under PYTHONHASHSEED 0..5) gives one output for every one of the 87 hdfe-family cases (seedcheck_rest.txt plus the item-1 runs in REPORT_hdfe); against the old seed-0 variant only post-predict-reghdfe's bytes moved (≤ 9e-14 relative). CONFIRMED.

## K. Classes of non-reproducible Stata numerics: waive with evidence, do not chase

Every waiver needs an `EXPECTED` line with a reason. Show the substrate: N matches, the drop group and count match, and every key outside the affected set matches.

| Id | Class | Where it was waived | Confidence |
|---|---|---|---|
| K1 | Member swap inside a tied collinear group (A4) | Nunn and Qian 2014; Tabellini 2020; Andersen et al. 2017; Banerjee and Iyer 2005; Pascali 2017; Koudijs and Voth 2016 | CONFIRMED |
| K2 | SEs on numerically degenerate or zero-variance directions (se ~1e-7 to 1e-10, b ~1e-14), and cluster-score cancellation with few clusters (condition number ~6e6) | Palma 2022; Nunn and Qian 2014 (B); Dippel 2014; Tabellini 2020 (C); Becker and Pascali 2019; Banerjee et al. 2015; Cantoni, Dittmar, and Yuchtman 2018 | CONFIRMED |
| K3 | ML stopping point on flat likelihood ridges, and non-converged `iterate(n)` values (dependent on floating-point order: Stata re-runs differ) | Paker, Stephenson, and Wallis 2023; Becker and Pascali 2019; Koudijs and Voth 2016; synth adv-ml-b seed 7 (`ml model lf` on a flat direction: Python stops one iteration later, e(ic) 6 vs 5, b 1.6e-6 relative, ll equal; per-observation second differences at h ≈ 6e-7 carry rounding noise ~eps·abs(f)/h², so H differs at ~1e-4 between engines) | CONFIRMED |
| K4 | Iterative-solver stopped-iterate divergence (reghdfe CG, alternating projections) at 1e-6 to 5e-5 | Hassell and Holbein 2025 (B); Pascali 2017 | CONFIRMED |
| K5 | Positional operations after a tie-randomising sort (E1) | Pascali 2017; Hassell and Holbein 2025 (A) | CONFIRMED |
| K6 | Linear-programming vertex choices (I8). Bootstrap and permutation draws are NOT in this class: they reproduce. | - Waive: alternate optima of the LP in `qreg`/`sqreg` (vertex selection inside compiled code). A sqreg SE waiver must rest on the vertex, not on the random-number stream. - Also a factor level with an integer τ·n_g in `qreg`: its coefficient has an interval of equal objective, and Stata's LP and Barrodale-Roberts pick different points (adv-qreg-a draw 2 at q(.9), objective identical to 1e-14). - Do not waive resampling. Stata's default RNG (mt64) reproduces bit for bit: `set seed #` is `init_genrand64(#)`, and the i-th `runiform()` is ((x >> 11) / 1)·2^−53 for the i-th 64-bit Mersenne-Twister output x (the `/ 1` changes about half the draws by 2^−53). `invnorm(uniform())` is `qnorm` (AS 241) of the same uniform. - Inspect draws with `di %21x runiform()`, never through a local macro: `local u = runiform()` stores the `%18.0g` text (D5) and can be an ulp off. - Python: implement mt64 directly; numpy's `Generator(MT19937)` is the 32-bit generator with different seeding. - With the mt64 stream and `bsample` (plain and `cluster()`) and the permutation draws ported, `bootstrap`, `simulate`, `ritest`, `rwolf`, `wyoung`, `boottest` and `did_multiplegt` reproduce Stata's resampled statistics to the gate tolerances on every fuzz draw. A do-file that seeds once and runs several resampling commands needs ONE shared stream object, advanced exactly as Stata advances it. - Not yet shown: `sqreg` uses its own weighted bootstrap resampling routine, which is not ported; its SEs need that as well as the vertex. `rnormal()` is not reproduced (stata_rng.md). - `gen u = runiform() if cond` draws only on the if-sample rows, in row order; the rows outside consume no draw: `stata_gen_runiform(rng, cond)` (case adv-rng-a). - `bsample, cluster(c)` inside `rwolf`/`wyoung`: rows with a missing cluster id are ONE more cluster, sorted last, drawn like any other, and its copies get real new ids under idcluster() (`rwolf_stata()`, `wyoung_stata()`). The bare `bsample, cluster()` command does the same (numeric missing last, string "" first): `stata_bsample()` (adv-bsample-b, 10/10 R and Python). The `bootstrap` prefix refuses a missing id inside the sample, r(459). - R: `stata_rng()`, `stata_runiform()`, `stata_invnorm_uniform()`, `bsample_plain()` and `bsample_cluster()` in the library (Python twins in `common.py`); `qreg_stata()` with an `EXPECTED` waiver for the `sqreg` LP vertex. - Evidence: waived in Lowes et al. 2017 (sqreg vertex). Verified against 700 consecutive draws for seeds 12345, 777 and 20160218 (crossing two 312-word twists) and 20 invnorm draws; cases cov-bootstrap-1/2, cov-simulate-1, cov-ritest-1, cov-rwolf-1, cov-wyoung-1, cov-boottest-1, cov-did_multiplegt-1. CONFIRMED. | CONFIRMED |
| K7 | Rank counts of a structurally singular clustered V (`e(rank)`, `e(df_m)` under few clusters with support; F2) | Alsan 2015 placebo regressions (lines 92, 102, 112, 132), Nunn and Qian 2011 France 32/59/71, Europe 45, country 338. Evidence to show: the eigen-spectrum of the correlation-scaled V (a gap between near-zero and the rest), and that b, se and every other scalar match. Pin the BLAS thread count (`OPENBLAS_NUM_THREADS`, read only at start-up) so the port's own count does not change between runs; a waiver on these records can otherwise go stale on another machine. Also `ologit`/`oprobit` e(df_m) under few clusters: usually rank − (J−1), but on one draw Stata posts 1 where that gives 0 while `test [y]` gives df 3 and invsym keeps all three cuts (verified against Stata on pod.csv; cut-point block condition number 1e7); chi2 is "." either way. | CONFIRMED |
| K8 | Precision of Stata's own solves and Wald tests on ill-conditioned designs (about 1,650 dummy columns, cond(X) ~ 3e7; a slope V with cond ~ 1e13) | Nunn and Qian 2011 France lines 27, 52, 54 (`xi: reg` on town and birth-year dummies, no collinearity), R and Python. A handful of coefficients, mostly dummies near zero, differ from Stata by 1e-6 to 4e-4 relative. Evidence to show: three independent accurate solvers (pivoted QR, scaled Cholesky with one refinement step, unpivoted Householder QR) agree with one another to ~1e-9 and all miss Stata by the same amount, and N, rss, r2 and ll match. Do not imitate Stata's sweep arithmetic to close the gap. Also Stata's own Wald F on an ill-conditioned V: its robust F is accurate to only ~6 digits when cond(V_slopes) ~ 1e13. `regress y c.year##i.cat x1, vce(robust)` with year = 2001..2010 (as written in Heblich, Trew, and Zylberberg 2021) gives F = 47.712958546 in exact rational arithmetic (verified against Stata); Stata posts 47.71313, the port 47.712958716. The same for `areg`'s robust and clustered F on a regressor with between spread 1e4 and within spread 0.01: the within-design formula gives 49.6652 (robust) and 44.35517 (cluster), Stata posts 49.6277 and 44.355886, the port 49.7078 and 44.35403; there Stata's robust e(rank) is 4 and the port's 3. Evidence to show for these: the exact or within-formula value, and that b, V and the other scalars match. | CONFIRMED |
| K9 | SEs (and Wald chi2) along near-separated directions of an ML model, especially under a cluster sandwich (H4 limits) | van Dolder et al. 2015 (`oprobit … vce(cluster team)`, lines 60/62; R and Python). Evidence to show: several exact Hessian inverses (sweep, solve, Cholesky, scaled solve) disagree with one another by more than the gap to Stata, and b, ll and the other SEs match. Candidate: synth adv-ivprobit-b seed 18 of 20 (two-step on a steep design: chi2 agrees to 3.2e-7 relative, e(p) to 2.7e-6, just outside the scalar tolerance; 10/10 at the standard seeds). | CONFIRMED |
| K10 | Wild-bootstrap p-values and CIs under Rademacher weights with few clusters (boottest): the all-±1 sign patterns reproduce abs(t) exactly, boottest counts abs(t*) > abs(t) strictly, so the count depends on the last bit (1/B differences) | boottest with ≤ ~13 clusters. Evidence to show: the replications with abs(t*) equal to abs(t) to rounding, and that every other statistic matches. Avoid in fixtures: use ≥ 24 clusters or Webb weights. | CONFIRMED |
| K11 | Stata's `ereturn post` check zeroing a singular V on rounding (`reghdfe`, and any command posting through `ereturn post b V`) | synth adv-reghdfe-d (documented non-identified in its case.json). On full-rank matrices the check is pairwise: V is replaced by zero, with the warning "variance matrix is nonsymmetric or highly singular", when some abs(V_ij) > (1 + 1e-10)·sqrt(V_ii·V_jj) (threshold between 1 + 0.95e-10 and 1 + 1.05e-10). When the posted V has an exactly singular block (reghdfe's `_cons` row is a linear combination of the slopes) the decision flips on 1e-20 perturbations: adv-reghdfe-a seed 8 keeps a V with corr −1.00096, and the same matrix rebuilt from its 17-digit values is zeroed. Evidence to show: Stata printed the warning (e(V) all zero) and the port's V has abs(corr) > 1 in the singular block; b and the other scalars match. Probes verified against Stata (e7.do: re-posting the rebuilt matrix). | TENTATIVE |
| K12 | Gauss-Newton step rounding amplified at a log singularity (`version 14: nl`) | candidate for the Heblich, Trew, and Zylberberg 2021 translation, Replication_experiments.do lines 115/202/288/381 (181 records with the library's current step, 180 with the former one); no synth case passes through it (adv-nl-g does not draw such rows). An `nl` fit of an exactly identified system whose root lies outside the domain stops beside the log singularity; there a 1–4-ulp difference in a Gauss-Newton step (Stata's internal regress arithmetic, H17) moves b by 1e-13..1e-11 relative and rss, mss, mms, ll and dev by up to 1e-6..5e-4. Evidence to show: b matches; rss evaluated at Stata's own b equals Stata's rss to ~1e-15; e(rss) > 1e-10 and the fit stops within reach of the singularity. Waive the rss-derived scalars only. Evidence: synth adapters/r/lib/nl.md (Round 3); scripts verified against Stata heb2.R (their outputs are not in the synth tree). | TENTATIVE |
## L. Additional estimator, weight, and implementation conventions

Additional Stata conventions verified against Stata output.

**L1. Weighted `regress` scalars.** `[aw]` and `[pw]` weights are normalised to w' = w·N/Σw for every reported sum of squares (`rss`, `mss`, `rmse`, `F`, `r2`); `e(sum_w)` is the RAW weight sum. Under `[aw]`, `e(ll)` = −N/2·(ln(2π·rss/N) + 1) + ½·Σ ln w' and `ll_0` takes the same form on the TSS (or within SS for `areg`). Under `[pw]` or `[fw]`, NEITHER `regress` nor `areg` adds the ½·Σ ln w' Jacobian term (`ols-regress-core`, `fe-areg-core`, 10/10 R and Python). Calling `stata_reg()` or `stata_areg()` with `wtype = "aweight" | "pweight" | "fweight"` handles all three; on probe k4.do's data (zero weights, missing y, x and w, and `if`) `stata_reg()` reproduces Stata's `regress [aw]` e(ll) on the estimation sample. `cnsreg [aw]` takes the same form on its constrained residuals, but its ½·Σ ln w' term runs over the WHOLE dataset: every row with w > 0, whatever the if/in sample and whatever else is missing on it, with w' normalised by the count and sum of all non-missing weights, zeros included. The two coincide only when every row is in the sample (no if/in, no missing values, no zero weights): use `cnsreg_stata(..., subset =)` with the full data. CONFIRMED (Acemoglu and Autor 2011; Acemoglu and Restrepo 2019; Galor and Özak 2016, ols-regress-core, fe-areg-core).

**L2. `regress, noconstant`.** TSS is uncentred (Σ w' y²), `df_m = rank`, `r2_a = 1 − (rss/df_r)/(tss/N)` (uses N, not N−1), and `e(ll_0)` is not posted. `stata_reg(..., nocon = TRUE)` in the library implements all four. CONFIRMED (Acemoglu and Autor 2011, cov-regress-1/2/3, ols-regress-core).

**L3. `collapse … [aw=w]` marks its sample once.** Rows with w ≤ 0 or missing w are excluded from EVERY statistic, including `(rawsum)` of other variables. Inside that sample, `(mean)` skips missing x and `(rawsum)` treats missing as 0. Output columns take the RESOLVED variable name, not the typed abbreviation (`(mean) manuf` → `manufacturing`). CONFIRMED (Acemoglu and Autor 2011; Acemoglu and Restrepo 2019).

**L4. `xtreg, fe` scalar block (depends on the VCE).**
- σ_u = `e(ui)` = sd(a_i) over the G panels (denominator G−1), with a_i = ȳ_i − x̄_i'b and UNWEIGHTED panel means even under `[aw]`/`[pw]`/`[fw]`.
- `corr(u_i, Xb)`, `r2_b = cor(ȳ_i, x̄_i'b)²` and `r2_o = cor(y_it, x_it'b)²` are unweighted correlations on the level predictions; `g_min`, `g_avg` = `Tbar` = n_obs/G, and `g_max` use unweighted observation counts.
- mss = within TSS − rss; ll_0 uses the within TSS; `[aw]` adds +½·Σ ln w' to `ll` and `ll_0`, `[pw]` and `[fw]` do not (L1).
- σ_e = √(rss/(N−K−G)) under every VCE.
- Default (conventional) VCE: rmse = σ_e = √(rss/(N−K−G)); r2_a = 1 − (1−r2_w)(N−1)/(N−K−G); df_m = N_g−1+K; df_b = K; rank = K+1; df_r = N−K−G; F = (mss/K)/(rss/(N−K−G)); F_f tests panel effects against pooled OLS.
- `robust` or `cluster()`: rmse = √(rss/(N−K−1)); r2_a = 1 − (1−r2_w)(N−1)/(N−K−1); rank = min(K, G_c−1, invsym_rank(V_x)); df_b = rank; df_m = max(0, rank−1); rank_mb = K+1; df_r = G_c−1; df_r_mb = N−K−G (when cluster = panel) or N−K−1 (when cluster ≠ panel); F = b'V⁻¹b/K over the slopes (missing when rank < K), with p from F(K, G_c−1).
- R: `xtreg_fe_stata()` in the library (Python twin `xtreg_fe_stata`).
- Evidence: synth cases fe-xtreg-core (12 calls, 10/10 R and Python), cov-xtreg-1; Hanlon 2015. CONFIRMED.

**L5. `newey` rank.** `e(rank)` is the numerical rank of the posted V and can be below the number of columns: a dummy that is non-zero in one observation has a zero score, which leaves a null direction in the HAC meat. Find the kept set with a max-diagonal sweep on the slope block of V; F = b'V_kk⁻¹b/df_m. Use `newey_stata(..., scaled = TRUE)` in the library. CONFIRMED (Hanlon 2015).

**L6. Where `ml`/moptimize estimators stop (`glm`, `logit`, `probit`, `ivprobit`, `tobit`, `mixed`, `ml maximize`, …), and the `doopt` exception.**
- Default rule (version ≥ 11 sends every `ml` fit to moptimize; no tolerance options given): at the END of each iteration, evaluated at the NEW point, converged iff (mreldif(b, b_prev) ≤ 1e-6 OR reldif(ll, ll_prev) ≤ 1e-7) AND −H concave AND |g·invsym(−H)·g'| < 1e-5.
 - Note: although `[R] maximize` states `tolerance(1e-4)` and `ltolerance(0)` for ml-programmed estimators, in practice version ≥ 11 moptimize runs with ptol 1e-6, vtol 1e-7, and nrtol 1e-5 unless the caller explicitly passes `tolerance()`/`ltolerance()`.
 - `reldif(a,b) = |a−b|/(|b|+1)` and `mreldif` is its max over elements; the denominator is the PRIOR value + 1 (measured: mreldif((1.0001,2.0002,.0001),(1,2,0)) = .0001). `|a−b|/|b|` or `|a−b|/(|a|+|b|)` stop at a different iteration (iv-ivprobit-mle: chi2 off 1.03e-6).
 - The ll leg is live, and on large samples it usually decides: reldif ≤ 1e-7 on ll ≈ −38,000 is |Δll| ≤ 0.004.
- `doopt` exception: `logit`, `probit`, `ologit`, `mlogit` with the undocumented `doopt` option set ptol 1e-4, vtol 0 and `halfsteponly`. Callers that pass it include heckman's first-step probit unless `robust`, clogit's logit fallback, and ivprobit's passthrough. On this path:
 - pconvtol = max(max_i |Δ_i|/(|b_i|+.001), mreldif(b, b_prev)).
 - Early stop: before the proposed point is evaluated, if max_i |Δ_i|/(|b_i|+.001) ≤ ptol and |g·Δ| ≤ nrtol (gradient and step from the OLD point), b + Δ is accepted without a line search. The posted e(V) = invsym(−H) is then the Hessian at the PREVIOUS iterate, one Newton step behind e(b). If the iteration cap is hit instead, V is at the final point.
- Starting values matter as much as the rule. `glm` (ml path) starts from one IRLS/WLS step with mu0 = (y + ȳ_w)/2 for the binomial family, passed as `init(b0) search(off)`, not from the constant-only fit. Check a port's start and stop by comparing its iteration count with e(ic).
- Reproduce moptimize's `nr` stepper: the direction comes from a symmetric sweep with `_cons` LAST; take the full step if it improves, then forward extensions d/8, d/4, … while improving; halve on failure.
- `glm` aweights enter normalised to mean 1. Standard errors come from the observed Hessian at the reported point, except on the doopt early-stop path above.
- `ml model lf` derivatives: lf differentiates each EQUATION's linear predictor (every observation's θ_ij shifted by one step per equation). The step comes from the d0 search with two differences: narrow goals from iteration 0, and a base step (|x| + 1e-4)·1e-4 (d0: (|x| + 1e-3)·1e-3), where x is the equation's MEAN linear predictor. The Hessian's cross terms come from the (+,+)/(−,−) points, and g, H from the per-observation differences by the chain rule. R: `ml_maximize(..., method = 'lf')` for lf evaluators (d0/d2 keep the default), built on `stata_deriv_pass(..., unit = 1e-4)`. Verified on cases adv-ml-a and adv-ml-b.
- R: `moptimize_conv()`, `moptimize_invsym()` and `stata_ml_nr()` in the library (Python twins in `common.py`).
- Evidence:
 - Kuhn, Schularick, and Steins 2020 (`glm …, family(binomial) link(probit)`): matching the glm IRLS start and ptol 1e-6 / vtol 1e-7 brings 202/218 records into exact agreement (vs 201/218 with ptol 1e-4 / vtol 0 from a constant-only start).
 - Fixture verification: cov-mixed-1 (call 6 stops at iterate 2 on the ll leg, Δll 4.0e-12 relative while b moved 6.9e-6; with `ltolerance(0)` it takes one more iteration), cov-logit-1, iv-ivprobit-mle, adv-iv-ivprobit-mle-a/b, lim-heckman, adv-lim-heckman-a/b, cov-ml-1 (`probit ..., iter(4) doopt` confirms the one-step V lag to 5e-15).
- Open: several per-case ports (logit, probit, poisson, ologit, nbreg, xtpoisson) stop on |Δll|/|ll| < 1e-7 AND nrtol with no ptol leg; that rule and `moptimize_conv` stop at different iterates on many datasets, and the fuzz runs have not told them apart against Stata. Use `moptimize_conv`.

CONFIRMED (verified against Stata's `showtolerance` output and fixture suite).

**L7. `logit`/`glm` posted counts.** `e(k)` counts every `e(b)` column, including `o.` and `b.`. `e(k_autoCns)` counts base levels plus separated and collinear `o.` columns. A level emptied by separation in an `if e(sample)` re-run disappears from `e(b)` altogether, so rebuild factor expansions per call. CONFIRMED (Paker, Stephenson, and Wallis 2025); TENTATIVE for glm (Kuhn, Schularick, and Steins 2020).

- `tobit` posts e(k_autoCns) = the number of base plus omitted columns, and e(k) counts them (`tobit_stata()`; adv-tobit-a).
- `ivprobit` (MLE and two-step) posts e(N_cds)/e(N_cdf) by the STRUCTURAL index (x_end, the exogenous regressors and the constant at the posted b) with the logit threshold |index| > 18, not probit's 6 (`ivprobit_stata()`) and 28/17 (two-step), where the conditional index or the 6 threshold give hundreds; adv-iv-ivprobit-*, iv-ivprobit-* agree on every draw).
- `stcox` posts no e(p) (adv-stcox-a).

**L8. Parsing traps.**
- `reg y x,` with a bare trailing comma is an ordinary regression, not `nocons`.
- `foreach v of varlist …` iterates in the written order, with wildcards expanded in dataset order at their position.
- `capture gen x = …` on an existing variable fails silently and old values persist.

TENTATIVE (Galor and Özak 2016, partial).

**L9. R traps.** `match()`/`duplicated()` misbehave on `haven_labelled` vectors; apply `as.numeric()` before group indexing. Sort rows as Stata has them in memory (e.g. panel id then time after `xtset`): accumulation order moves ill-conditioned dummy designs by ~1e-9. CONFIRMED (Markevich and Zhuravskaya 2018) / TENTATIVE (Matranga 2024).

**L10. `ivreg28` 2.1.22 matrix path.**
- `mat accum` orders Z as [exexog, inexog, _cons].
- XX, ZZ and X'PzX are symmetrised (M+M')/2 and inverted with `syminv`, not `invsym`.
- b = XPZy'·XPZXinv'.

TENTATIVE (Baten, Crayen, and Voth 2014; that attempt was rejected for waiving a record the A7–A8 path reproduces).

**L11. `regress` collinearity on plain variables (refines A2–A3).** One partial attempt found plain `which.max` pivot order reproduces Stata's picks where `syminv_keep`'s tie rule did not, and confirmed that an `i.` term in the varlist switches the screen to in-order `_rmcoll`. TENTATIVE (Galor and Özak 2016).

**L12. `rangestat (mean) x, interval(t -2 2) by(g)`** averages non-missing x over the closed window; a row with missing x still gets its neighbours' mean. CONFIRMED (Acemoglu and Restrepo 2019).


## References

The list covers works credited in the conventions, command map, and port notes (`scripts/ports.py cmd <command>`).

Acemoglu, Daron, and David Autor. 2011. “Skills, Tasks and Technologies: Implications for Employment and Earnings”. In *Handbook of Labor Economics*, edited by Orley Ashenfelter and David Card, vol. 4B, 1043–1171. Elsevier. [doi:10.1016/s0169-7218(11)02410-5](https://doi.org/10.1016/s0169-7218(11)02410-5).

Acemoglu, Daron, and Pascual Restrepo. 2018. “The Race between Man and Machine: Implications of Technology for Growth, Factor Shares, and Employment”. *American Economic Review* 108 (6): 1488–1542. [doi:10.1257/aer.20160696](https://doi.org/10.1257/aer.20160696). Replication package: [doi:10.3886/E113138V1](https://doi.org/10.3886/E113138V1).

Acemoglu, Daron, and Pascual Restrepo. 2019. “Automation and New Tasks: How Technology Displaces and Reinstates Labor”. *Journal of Economic Perspectives* 33 (2): 3–30. [doi:10.1257/jep.33.2.3](https://doi.org/10.1257/jep.33.2.3). Replication package: [doi:10.3886/E114030V1](https://doi.org/10.3886/E114030V1).

Acemoglu, Daron, and Pascual Restrepo. 2022. “Tasks, Automation, and the Rise in U.S. Wage Inequality”. *Econometrica* 90 (5): 1973–2016. [doi:10.3982/ECTA19815](https://doi.org/10.3982/ECTA19815).

Adão, Rodrigo, Michal Kolesár, and Eduardo Morales. 2019. “Shift-Share Designs: Theory and Inference”. *Quarterly Journal of Economics* 134 (4): 1949–2010. [doi:10.1093/qje/qjz025](https://doi.org/10.1093/qje/qjz025).

Alesina, Alberto, Armando Miano, and Stefanie Stantcheva. 2023. “Immigration and Redistribution”. *Review of Economic Studies* 90 (1): 1–39. [doi:10.1093/restud/rdac011](https://doi.org/10.1093/restud/rdac011). Replication package: [doi:10.5281/zenodo.5997521](https://doi.org/10.5281/zenodo.5997521).

Alsan, Marcella. 2015. “The Effect of the TseTse Fly on African Development”. *American Economic Review* 105 (1): 382–410. [doi:10.1257/aer.20130604](https://doi.org/10.1257/aer.20130604). Replication package: [doi:10.3886/E112921V1](https://doi.org/10.3886/E112921V1).

Andersen, Thomas Barnebeck, Jeanet Bentzen, Carl-Johan Dalgaard, and Paul Sharp. 2017. “Pre-Reformation Roots of the Protestant Ethic”. *Economic Journal* 127 (604): 1756–1793. [doi:10.1111/ecoj.12367](https://doi.org/10.1111/ecoj.12367). Replication package: [doi:10.5255/UKDA-SN-854226](https://doi.org/10.5255/UKDA-SN-854226).

Anderson, Michael L. 2008. “Multiple Inference and Gender Differences in the Effects of Early Intervention: A Reevaluation of the Abecedarian, Perry Preschool, and Early Training Projects”. *Journal of the American Statistical Association* 103 (484): 1481–1495. [doi:10.1198/016214508000000841](https://doi.org/10.1198/016214508000000841).

Angrist, Joshua D., and Victor Lavy. 1999. “Using Maimonides’ Rule to Estimate the Effect of Class Size on Scholastic Achievement”. *Quarterly Journal of Economics* 114 (2): 533–575. [doi:10.1162/003355399556061](https://doi.org/10.1162/003355399556061). Replication package: [doi:10.7910/DVN/XRSUJU](https://doi.org/10.7910/DVN/XRSUJU).

Ashraf, Quamrul, and Oded Galor. 2013. “The ‘Out of Africa’ Hypothesis, Human Genetic Diversity, and Comparative Economic Development”. *American Economic Review* 103 (1): 1–46. [doi:10.1257/aer.103.1.1](https://doi.org/10.1257/aer.103.1.1). Replication package: [doi:10.3886/E112588V1](https://doi.org/10.3886/E112588V1).

Autor, David H., David Dorn, and Gordon H. Hanson. 2013. “The China Syndrome: Local Labor Market Effects of Import Competition in the United States”. *American Economic Review* 103 (6): 2121–2168. [doi:10.1257/aer.103.6.2121](https://doi.org/10.1257/aer.103.6.2121). Replication package: [doi:10.3886/E112670V1](https://doi.org/10.3886/E112670V1).

Autor, David, David Dorn, Gordon Hanson, and Kaveh Majlesi. 2020. “Importing Political Polarization? The Electoral Consequences of Rising Trade Exposure”. *American Economic Review* 110 (10): 3139–3183. [doi:10.1257/aer.20170011](https://doi.org/10.1257/aer.20170011). Replication package: [doi:10.3886/E119547V3](https://doi.org/10.3886/E119547V3).

Banerjee, Abhijit, Arun G. Chandrasekhar, Esther Duflo, and Matthew O. Jackson. 2019. “Using Gossips to Spread Information: Theory and Evidence from Two Randomized Controlled Trials”. *Review of Economic Studies* 86 (6): 2453–2490. [doi:10.1093/restud/rdz008](https://doi.org/10.1093/restud/rdz008).

Banerjee, Abhijit, Esther Duflo, Rachel Glennerster, and Cynthia Kinnan. 2015. “The Miracle of Microfinance? Evidence from a Randomized Evaluation”. *American Economic Journal: Applied Economics* 7 (1): 22–53. [doi:10.1257/app.20130533](https://doi.org/10.1257/app.20130533). Replication package: [doi:10.3886/E113599V1](https://doi.org/10.3886/E113599V1).

Banerjee, Abhijit, and Lakshmi Iyer. 2005. “History, Institutions, and Economic Performance: The Legacy of Colonial Land Tenure Systems in India”. *American Economic Review* 95 (4): 1190–1213. [doi:10.1257/0002828054825574](https://doi.org/10.1257/0002828054825574). Replication package: [doi:10.3886/E116059V1](https://doi.org/10.3886/E116059V1).

Baten, Jörg, Dorothee Crayen, and Hans-Joachim Voth. 2014. “Numeracy and the Impact of High Food Prices in Industrializing Britain, 1780–1850”. *Review of Economics and Statistics* 96 (3): 418–430. [doi:10.1162/rest_a_00403](https://doi.org/10.1162/rest_a_00403). Replication package: [doi:10.7910/DVN/26906](https://doi.org/10.7910/DVN/26906).

Becker, Sascha O., and Luigi Pascali. 2019. “Religion, Division of Labor, and Conflict: Anti-Semitism in Germany over 600 Years”. *American Economic Review* 109 (5): 1764–1804. [doi:10.1257/aer.20170279](https://doi.org/10.1257/aer.20170279). Replication package: [doi:10.3886/E113179V1](https://doi.org/10.3886/E113179V1).

Bernini, Andrea, Giovanni Facchini, Marco Tabellini, and Cecilia Testa. 2025. “Black Empowerment and White Mobilization: The Effects of the Voting Rights Act”. *Journal of Political Economy* 133 (10): 3078–3131. [doi:10.1086/736766](https://doi.org/10.1086/736766). Replication package: [doi:10.7910/DVN/HIY143](https://doi.org/10.7910/DVN/HIY143).

Borusyak, Kirill, Peter Hull, and Xavier Jaravel. 2022. “Quasi-Experimental Shift-Share Research Designs”. *Review of Economic Studies* 89 (1): 181–213. [doi:10.1093/restud/rdab030](https://doi.org/10.1093/restud/rdab030).

Borusyak, Kirill, Xavier Jaravel, and Jann Spiess. 2024. “Revisiting Event-Study Designs: Robust and Efficient Estimation”. *Review of Economic Studies* 91 (6): 3253–3285. [doi:10.1093/restud/rdae007](https://doi.org/10.1093/restud/rdae007).

Callaway, Brantly, and Pedro H. C. Sant’Anna. 2021. “Difference-in-Differences with Multiple Time Periods”. *Journal of Econometrics* 225 (2): 200–230. [doi:10.1016/j.jeconom.2020.12.001](https://doi.org/10.1016/j.jeconom.2020.12.001).

Cantoni, Davide, Jeremiah Dittmar, and Noam Yuchtman. 2018. “Religious Competition and Reallocation: The Political Economy of Secularization in the Protestant Reformation”. *Quarterly Journal of Economics* 133 (4): 2037–2096. [doi:10.1093/qje/qjy011](https://doi.org/10.1093/qje/qjy011). Replication package: [doi:10.7910/DVN/QULALN](https://doi.org/10.7910/DVN/QULALN).

Chaney, Eric. 2013. “Revolt on the Nile: Economic Shocks, Religion, and Political Power”. *Econometrica* 81 (5): 2033–2053. [doi:10.3982/ecta10233](https://doi.org/10.3982/ecta10233).

Chen, Ting, James Kai-sing Kung, and Chicheng Ma. 2020. “Long Live Keju! The Persistent Effects of China’s Civil Examination System”. *Economic Journal* 130 (631): 2030–2064. [doi:10.1093/ej/ueaa043](https://doi.org/10.1093/ej/ueaa043).

Conley, Timothy G. 1999. “GMM Estimation with Cross Sectional Dependence”. *Journal of Econometrics* 92 (1): 1–45. [doi:10.1016/s0304-4076(98)00084-0](https://doi.org/10.1016/s0304-4076(98)00084-0).

Conley, Timothy G., Christian B. Hansen, and Peter E. Rossi. 2012. “Plausibly Exogenous”. *Review of Economics and Statistics* 94 (1): 260–272. [doi:10.1162/rest_a_00139](https://doi.org/10.1162/rest_a_00139).

de Chaisemartin, Clément, and Xavier D’Haultfœuille. 2020. “Two-Way Fixed Effects Estimators with Heterogeneous Treatment Effects”. *American Economic Review* 110 (9): 2964–2996. [doi:10.1257/aer.20181169](https://doi.org/10.1257/aer.20181169).

Dell, Melissa, Benjamin F. Jones, and Benjamin A. Olken. 2012. “Temperature Shocks and Economic Growth: Evidence from the Last Half Century”. *American Economic Journal: Macroeconomics* 4 (3): 66–95. [doi:10.1257/mac.4.3.66](https://doi.org/10.1257/mac.4.3.66). Replication package: [doi:10.3886/E114251V1](https://doi.org/10.3886/E114251V1).

Dippel, Christian. 2014. “Forced Coexistence and Economic Development: Evidence From Native American Reservations”. *Econometrica* 82 (6): 2131–2165. [doi:10.3982/ecta11423](https://doi.org/10.3982/ecta11423).

Drelichman, Mauricio, Jordi Vidal-Robert, and Hans-Joachim Voth. 2021. “The Long-Run Effects of Religious Persecution: Evidence from the Spanish Inquisition”. *Proceedings of the National Academy of Sciences* 118 (33): e2022881118. [doi:10.1073/pnas.2022881118](https://doi.org/10.1073/pnas.2022881118). Replication package: [doi:10.3886/E143781V1](https://doi.org/10.3886/E143781V1).

Eggers, Andrew C., Anthony Fowler, Jens Hainmueller, Andrew B. Hall, and James M. Snyder. 2015. “On the Validity of the Regression Discontinuity Design for Estimating Electoral Effects: New Evidence from Over 40,000 Close Races”. *American Journal of Political Science* 59 (1): 259–274. [doi:10.1111/ajps.12127](https://doi.org/10.1111/ajps.12127). Replication package: [doi:10.7910/DVN/24937](https://doi.org/10.7910/DVN/24937).

Enke, Benjamin. 2019. “Kinship, Cooperation, and the Evolution of Moral Systems”. *Quarterly Journal of Economics* 134 (2): 953–1019. [doi:10.1093/qje/qjz001](https://doi.org/10.1093/qje/qjz001). Replication package: [doi:10.7910/DVN/JX1OIU](https://doi.org/10.7910/DVN/JX1OIU).

Flandreau, Marc, Stefano Pietrosanti, and Carlotta E. Schuster. 2024. “Sovereign Collateral”. *Journal of Economic History* 84 (1): 191–231. [doi:10.1017/s0022050724000020](https://doi.org/10.1017/s0022050724000020). Replication package: [doi:10.3886/E197827V1](https://doi.org/10.3886/E197827V1).

Galor, Oded, and Ömer Özak. 2016. “The Agricultural Origins of Time Preference”. *American Economic Review* 106 (10): 3064–3103. [doi:10.1257/aer.20150020](https://doi.org/10.1257/aer.20150020). Replication package: [doi:10.3886/E113035V1](https://doi.org/10.3886/E113035V1).

Goldsmith-Pinkham, Paul, Isaac Sorkin, and Henry Swift. 2020. “Bartik Instruments: What, When, Why, and How”. *American Economic Review* 110 (8): 2586–2624. [doi:10.1257/aer.20181047](https://doi.org/10.1257/aer.20181047).

Greenberg, Kyle, Melanie Wasserman, and E. Anna Weber. 2026. “The Effects of Gender Integration on Men: Evidence from the U.S. Military”. *Quarterly Journal of Economics* 141 (3): 2423–2498. [doi:10.1093/qje/qjag016](https://doi.org/10.1093/qje/qjag016). Replication package: [doi:10.7910/DVN/COQ8RM](https://doi.org/10.7910/DVN/COQ8RM).

Hanlon, W. Walker. 2015. “Necessity Is the Mother of Invention: Input Supplies and Directed Technical Change”. *Econometrica* 83 (1): 67–100. [doi:10.3982/ecta10811](https://doi.org/10.3982/ecta10811).

Hassell, Hans J. G., and John B. Holbein. 2025. “Navigating Potential Pitfalls in Difference-in-Differences Designs: Reconciling Conflicting Findings on Mass Shootings’ Effect on Electoral Outcomes”. *American Political Science Review* 119 (1): 240–260. [doi:10.1017/s0003055424000108](https://doi.org/10.1017/s0003055424000108). Replication package: [doi:10.7910/DVN/GH69TI](https://doi.org/10.7910/DVN/GH69TI).

Heblich, Stephan, Alex Trew, and Yanos Zylberberg. 2021. “East-Side Story: Historical Pollution and Persistent Neighborhood Sorting”. *Journal of Political Economy* 129 (5): 1508–1552. [doi:10.1086/713101](https://doi.org/10.1086/713101).

Heß, Simon. 2017. “Randomization Inference with Stata: A Guide and Software”. *Stata Journal* 17 (3): 630–651. [doi:10.1177/1536867x1701700306](https://doi.org/10.1177/1536867x1701700306).

Hoechle, Daniel. 2007. “Robust Standard Errors for Panel Regressions with Cross-Sectional Dependence”. *Stata Journal* 7 (3): 281–312. [doi:10.1177/1536867x0700700301](https://doi.org/10.1177/1536867x0700700301).

Hsiang, Solomon M. 2010. “Temperatures and Cyclones Strongly Associated with Economic Production in the Caribbean and Central America”. *Proceedings of the National Academy of Sciences* 107 (35): 15367–15372. [doi:10.1073/pnas.1009510107](https://doi.org/10.1073/pnas.1009510107).

Huning, Thilo R., and Nikolaus Wolf. 2026. “How Britain Unified Germany: Trade Routes and the Formation of the Zollverein”. *Journal of Economic History* 86 (1): 109–145. [doi:10.1017/s0022050725101083](https://doi.org/10.1017/s0022050725101083). Replication package: [doi:10.3886/E230581V1](https://doi.org/10.3886/E230581V1).

Jedwab, Remi, Noel D. Johnson, and Mark Koyama. 2022. “The Economic Impact of the Black Death”. *Journal of Economic Literature* 60 (1): 132–178. [doi:10.1257/jel.20201639](https://doi.org/10.1257/jel.20201639). Replication package: [doi:10.3886/E120682V1](https://doi.org/10.3886/E120682V1).

Juhász, Réka. 2018. “Temporary Protection and Technology Adoption: Evidence from the Napoleonic Blockade”. *American Economic Review* 108 (11): 3339–3376. [doi:10.1257/aer.20151730](https://doi.org/10.1257/aer.20151730). Replication package: [doi:10.3886/E113114V1](https://doi.org/10.3886/E113114V1).

Koudijs, Peter, and Hans-Joachim Voth. 2016. “Leverage and Beliefs: Personal Experience and Risk-Taking in Margin Lending”. *American Economic Review* 106 (11): 3367–3400. [doi:10.1257/aer.20140259](https://doi.org/10.1257/aer.20140259). Replication package: [doi:10.3886/E112978V1](https://doi.org/10.3886/E112978V1).

Kuhn, Moritz, Moritz Schularick, and Ulrike I. Steins. 2020. “Income and Wealth Inequality in America, 1949–2016”. *Journal of Political Economy* 128 (9): 3469–3519. [doi:10.1086/708815](https://doi.org/10.1086/708815).

Lennard, Jason, and Meredith M. Paker. 2026. “Devaluation, Exports, and Recovery from the Great Depression”. *Journal of Economic History* 86 (1): 258–286. [doi:10.1017/s0022050725101009](https://doi.org/10.1017/s0022050725101009). Replication package: [doi:10.3886/ICPSR301321.V2](https://doi.org/10.3886/ICPSR301321.V2).

Lowes, Sara, Nathan Nunn, James A. Robinson, and Jonathan L. Weigel. 2017. “The Evolution of Culture and Institutions: Evidence From the Kuba Kingdom”. *Econometrica* 85 (4): 1065–1091. [doi:10.3982/ecta14139](https://doi.org/10.3982/ecta14139).

Markevich, Andrei, and Ekaterina Zhuravskaya. 2018. “The Economic Effects of the Abolition of Serfdom: Evidence from the Russian Empire”. *American Economic Review* 108 (4–5): 1074–1117. [doi:10.1257/aer.20160144](https://doi.org/10.1257/aer.20160144). Replication package: [doi:10.3886/E113121V1](https://doi.org/10.3886/E113121V1).

Matranga, Andrea. 2024. “The Ant and the Grasshopper: Seasonality and the Invention of Agriculture”. *Quarterly Journal of Economics* 139 (3): 1467–1504. [doi:10.1093/qje/qjae012](https://doi.org/10.1093/qje/qjae012). Replication package: [doi:10.7910/DVN/WWYKMN](https://doi.org/10.7910/DVN/WWYKMN).

Matranga, Andrea, and Timur Natkhov. 2026. “All Along the Watchtower: Military Landholders and Serfdom Consolidation in Early Modern Russia”. *Review of Economic Studies* 93 (4): 2784–2818. [doi:10.1093/restud/rdaf095](https://doi.org/10.1093/restud/rdaf095). Replication package: [doi:10.5281/zenodo.15801748](https://doi.org/10.5281/zenodo.15801748).

Michalopoulos, Stelios, and Elias Papaioannou. 2016. “The Long-Run Effects of the Scramble for Africa”. *American Economic Review* 106 (7): 1802–1848. [doi:10.1257/aer.20131311](https://doi.org/10.1257/aer.20131311). Replication package: [doi:10.3886/E112954V1](https://doi.org/10.3886/E112954V1).

Mokyr, Joel, Assaf Sarid, and Karine van der Beek. 2022. “The Wheels of Change: Technology Adoption, Millwrights and the Persistence in Britain’s Industrialisation”. *Economic Journal* 132 (645): 1894–1926. [doi:10.1093/ej/ueab102](https://doi.org/10.1093/ej/ueab102). Replication package: [doi:10.5281/zenodo.5731588](https://doi.org/10.5281/zenodo.5731588).

Nakamura, Emi, and Jón Steinsson. 2014. “Fiscal Stimulus in a Monetary Union: Evidence from US Regions”. *American Economic Review* 104 (3): 753–792. [doi:10.1257/aer.104.3.753](https://doi.org/10.1257/aer.104.3.753). Replication package: [doi:10.3886/E112744V1](https://doi.org/10.3886/E112744V1).

Newey, Whitney K. 1987. “Efficient Estimation of Limited Dependent Variable Models with Endogenous Explanatory Variables”. *Journal of Econometrics* 36 (3): 231–250. [doi:10.1016/0304-4076(87)90001-7](https://doi.org/10.1016/0304-4076(87)90001-7).

Nunn, Nathan, and Diego Puga. 2012. “Ruggedness: The Blessing of Bad Geography in Africa”. *Review of Economics and Statistics* 94 (1): 20–36. [doi:10.1162/rest_a_00161](https://doi.org/10.1162/rest_a_00161). Replication package: [doi:10.7910/DVN/VEHPPS](https://doi.org/10.7910/DVN/VEHPPS).

Nunn, Nathan, and Nancy Qian. 2011. “The Potato’s Contribution to Population and Urbanization: Evidence from a Historical Experiment”. *Quarterly Journal of Economics* 126 (2): 593–650. [doi:10.1093/qje/qjr009](https://doi.org/10.1093/qje/qjr009). Replication package: [doi:10.7910/DVN/4RUFZ0](https://doi.org/10.7910/DVN/4RUFZ0).

Nunn, Nathan, and Nancy Qian. 2014. “US Food Aid and Civil Conflict”. *American Economic Review* 104 (6): 1630–1666. [doi:10.1257/aer.104.6.1630](https://doi.org/10.1257/aer.104.6.1630). Replication package: [doi:10.3886/E112825V1](https://doi.org/10.3886/E112825V1).

Oster, Emily. 2019. “Unobservable Selection and Coefficient Stability: Theory and Evidence”. *Journal of Business & Economic Statistics* 37 (2): 187–204. [doi:10.1080/07350015.2016.1227711](https://doi.org/10.1080/07350015.2016.1227711).

Paker, Meredith M., Judy Z. Stephenson, and Patrick Wallis. 2023. “Job Tenure and Unskilled Workers before the Industrial Revolution: St Paul’s Cathedral 1672–1748”. *Journal of Economic History* 83 (4): 1101–1137. [doi:10.1017/s0022050723000347](https://doi.org/10.1017/s0022050723000347). Replication package: [doi:10.3886/E182784V1](https://doi.org/10.3886/E182784V1).

Paker, Meredith M., Judy Z. Stephenson, and Patrick Wallis. 2025. “Nominal Wage Patterns, Monopsony, and Labour Market Power in Early Modern England”. *Economic History Review* 78 (1): 179–206. [doi:10.1111/ehr.13346](https://doi.org/10.1111/ehr.13346). Replication package: [doi:10.3886/E198145V1](https://doi.org/10.3886/E198145V1).

Palma, Nuno. 2022. “The Real Effects of Monetary Expansions: Evidence from a Large-Scale Historical Experiment”. *Review of Economic Studies* 89 (3): 1593–1627. [doi:10.1093/restud/rdab042](https://doi.org/10.1093/restud/rdab042). Replication package: [doi:10.5281/zenodo.4727681](https://doi.org/10.5281/zenodo.4727681).

Pascali, Luigi. 2017. “The Wind of Change: Maritime Technology, Trade, and Economic Development”. *American Economic Review* 107 (9): 2821–2854. [doi:10.1257/aer.20140832](https://doi.org/10.1257/aer.20140832). Replication package: [doi:10.3886/E112994V1](https://doi.org/10.3886/E112994V1).

Roodman, David. 2009. “How to Do xtabond2: An Introduction to Difference and System GMM in Stata”. *Stata Journal* 9 (1): 86–136. [doi:10.1177/1536867x0900900106](https://doi.org/10.1177/1536867x0900900106).

Roodman, David, Morten Ørregaard Nielsen, James G. MacKinnon, and Matthew D. Webb. 2019. “Fast and Wild: Bootstrap Inference in Stata Using boottest”. *Stata Journal* 19 (1): 4–60. [doi:10.1177/1536867x19830877](https://doi.org/10.1177/1536867x19830877).

Schulz, Jonathan F., Duman Bahrami-Rad, Jonathan P. Beauchamp, and Joseph Henrich. 2019. “The Church, Intensive Kinship, and Global Psychological Variation”. *Science* 366 (6466): eaau5141. [doi:10.1126/science.aau5141](https://doi.org/10.1126/science.aau5141). Replication package: [doi:10.5061/dryad.2rbnzs7hs](https://doi.org/10.5061/dryad.2rbnzs7hs).

Schwab, Benjamin, Sarah Janzen, Nicholas P. Magnan, and William M. Thompson. 2020. “Constructing a Summary Index Using the Standardized Inverse-Covariance Weighted Average of Indicators”. *Stata Journal* 20 (4): 952–964. [doi:10.1177/1536867x20976325](https://doi.org/10.1177/1536867x20976325).

Spolaore, Enrico, and Romain Wacziarg. 2009. “The Diffusion of Development”. *Quarterly Journal of Economics* 124 (2): 469–529. [doi:10.1162/qjec.2009.124.2.469](https://doi.org/10.1162/qjec.2009.124.2.469). Replication package: [doi:10.7910/DVN/TNCU8K](https://doi.org/10.7910/DVN/TNCU8K).

Spolaore, Enrico, and Romain Wacziarg. 2018. “Ancestry and Development: New Evidence”. *Journal of Applied Econometrics* 33 (5): 748–762. [doi:10.1002/jae.2633](https://doi.org/10.1002/jae.2633). Replication package: [doi:10.15456/jae.2022326.0709294328](https://doi.org/10.15456/jae.2022326.0709294328).

Squicciarini, Mara P., and Nico Voigtländer. 2015. “Human Capital and Industrialization: Evidence from the Age of Enlightenment”. *Quarterly Journal of Economics* 130 (4): 1825–1883. [doi:10.1093/qje/qjv025](https://doi.org/10.1093/qje/qjv025).

Sun, Liyang, and Sarah Abraham. 2021. “Estimating Dynamic Treatment Effects in Event Studies with Heterogeneous Treatment Effects”. *Journal of Econometrics* 225 (2): 175–199. [doi:10.1016/j.jeconom.2020.09.006](https://doi.org/10.1016/j.jeconom.2020.09.006).

Tabellini, Marco. 2020. “Gifts of the Immigrants, Woes of the Natives: Lessons from the Age of Mass Migration”. *Review of Economic Studies* 87 (1): 454–486. [doi:10.1093/restud/rdz027](https://doi.org/10.1093/restud/rdz027).

van Dolder, Dennie, Martijn J. van den Assem, Colin F. Camerer, and Richard H. Thaler. 2015. “Standing United or Falling Divided? High Stakes Bargaining in a TV Game Show”. *American Economic Review* 105 (5): 402–407. [doi:10.1257/aer.p20151017](https://doi.org/10.1257/aer.p20151017). Replication package: [doi:10.3886/E113363V1](https://doi.org/10.3886/E113363V1).
