# Instrumental variables and shift-share designs

Design-specific checklists and tested Stata recipes (`ivreg2`, `weakivtest`, `weakiv`, `ssaggregate`) for instrumental variables and shift-share / exposure-weighted designs. Cross-design core: `../design-matrix.md`; few-cluster / collapse tests: `few-clusters.md`; OVB sensitivity (`iv.sensemakr`): `ovb-controls.md`.

## Instrumental variables — checklist

Core:
- First-stage coefficient and strength with design-consistent inference (Montiel Olea–Pflueger effective F; `check_inference.py` F13).
- Reduced form (probe confounding on instrument → outcome directly).
- Weak-instrument-robust confidence set or test (Anderson–Rubin / CLR; null-imposed jackknife/WCR-S Anderson–Rubin decides under few/unequal clusters with jackknife VtF as companion, `check_inference.py` F1, F6–F7).
- Cluster count at the assignment or instrument-variation level (nominal G and partial-leverage G*).
- Sensitivity to plausible controls and influential groups (leave-group-out first stages; FS vs RF source accounting via `../../scripts/source_accounting.py --mode iv`).

Conditional:
- Overidentification diagnostics when multiple instruments exist (note shared-source correlation).
- Monotonicity and treatment-margin discussion for LATE claims (Kitagawa test where binary treatment + discrete instrument).
- Spatial dependence when the instrument is geographically smooth (`spatial.md`).
- Omitted-variable-bias sensitivity on exclusion and instrument exogeneity (`ovb-controls.md`).

Never treat a large non-robust first-stage statistic as proof of identification; strength and exclusion are separate. Weak-IV critical-value cribs: `../methods/stock_yogo_2002_weak_instruments.md` (i.i.d. bias/size) and `../methods/montiel_olea_pflueger_2013_weak_iv.md` (effective F under robust/clustered/HAC errors).

### Software recipes: weak-instrument statistics (`ivreg2`, `weakivtest`, `weakiv`)

- `ivreg2`'s `e(widstat)` returns **Cragg–Donald** without a `vce` option and **Kleibergen–Paap rk Wald F** under `robust`/`cluster()`/`bw()`. Under a clustered run it prints both — read the printed label, never memory, and state which command produced a quoted F.
- For Montiel Olea–Pflueger effective F (`weakivtest` after `ivreg2`): if `weakivtest` refuses an `ivreghdfe` post-estimation state, partial out absorbed FEs and exogenous controls from `y`, `x`, and `z` via `reghdfe …, absorb(…) resid` and run `ivreg2` + `weakivtest` on the residuals (or compute $F_{\text{eff}}$ directly from the residualised first stage).
- `e()` may hold NO Anderson–Rubin scalars (`di e(arfp)` returns missing silently) — use `weakiv ivreg2 y (x = z), cluster(g) null(0)` (`e(ar_p)`) for an independent AR route. Reduced-form Wald F and `weakiv`'s LM $\chi^2$ are different statistics and need not agree; with few or unequal clusters, the deciding weak-IV-robust set is null-imposed jackknife/WCR-S Anderson–Rubin (`boottest …, ar jk` or delete-one-cluster/shock jackknife AR), with CV3 / jackknife VtF reported beside it as a companion (`few-clusters.md`, `../construction-validity.md`), not an asymptotic label.

## Shift-share and exposure-weighted designs — checklist

Trigger: any regressor or instrument built as an exposure-weighted sum of shocks — including designs the paper does not label as shift-share. Regroup them as latent shift-share designs; unit-level robustness checks do NOT answer shock-level concentration.

Core:
- **Identifying-margin adjudication:** name which margin (exogenous shares vs exogenous shocks) the design's strongest defence claims, defend the choice, and route verdict-bearing tests to it. Run a test on the other margin only where the paper itself makes a claim there, and give it `row_role = rebuttal` (defined in `../construction-validity.md`): it answers that claim and never decides the headline, because a design defended on one margin does not need the other to hold.
- Rotemberg-weight concentration computed on the exact estimation sample.
- Effective number of shocks, as two numbers that are named separately because they differ: the inverse Herfindahl of the shocks' average exposure weights, $1/\sum_k \bar{s}_k^2$ (BHJ 2022; the count behind the many-shocks condition), and G* from the partial leverages of the demeaned shocks in the shock-level regression (the count behind the shock-level jackknife). Report both, each under its own name.
- Verification of the decomposition identity on the estimation file.
- Separation of exposure level from identifying shock variation (keep recomputed exposure-sum control in every shock leave-out; `../construction-validity.md`).
- Placebo-shock rejection rates alongside randomization *p* of the actual statistic, where the design is defended on the shocks: a unit-level test that rejects placebo draws well above its nominal rate understates uncertainty, and the decision then comes from the shock-level methods. Where the design is defended on the shares, inference conditions on the shocks, so the rates are a `rebuttal` row and do not void unit-level inference; where the paper makes no shock-level claim, record `Placebo-shock rejection rates: not applicable — shares margin` (`check_inference.py` F4 accepts the section or that line).

Conditional:
- Shock-level jackknife (delete-one-shock CV3; `check_inference.py` F12) and AKM/AKM0 inference when shocks are few or concentrated.
- Null-imposed shock-level score test.
- **Share-margin rows** (required when share exogeneity is claimed): pre-period negative control or pre-trend loading the instrument on a pre-period outcome; share-level balance or covariate predictability of exposure; constant-shock placebo where shares are incomplete (`NOT_APPLICABLE` where they sum to one, since the instrument is then a constant), read by whether the coefficient holds once the exposure sum is controlled. Share exogeneity fails on evidence about the shares, not on shock-level inference.
- Unit-exclusion robustness (run it, never report it as answering shock concentration).

Source-audited cribs: `../methods/shift_share/gpss_2020_bartik_instrument.md` (Rotemberg weights, decomposition), `../methods/shift_share/bhj_2022_quasi_experimental_ssiv.md` (shock exogeneity, incomplete-shares and period-interaction controls), `../methods/shift_share/akm_2019_shift_share_inference.md` (AKM/AKM0), and `../methods/shift_share/borusyak_hull_2020_nonrandom_exposure.md` (recentering).

### Software recipes: shift-share aggregation (`ssaggregate`)

```stata
* Shares are non-negative exposures summing to ~1
* Wide shares in memory (share101, share102, ... for shock ids 101, 102, ...):
ssaggregate y x [aw=w], n(shock_id) s(share)
* Long shares in a separate file indexed by location_id x shock_id:
ssaggregate y x [aw=w], n(shock_id) s(share) l(location_id) sfilename(shares.dta)
* controls() takes quoted sets, one per transformed copy: controls("c1" "c1 c2")
```

`ssaggregate` requires non-negative shares (signed predicted shares fail or silently misbehave — fall back to hand score aggregation or positive-weight collapse, logged as a documented substitution). Because AKM variance on the shock collapse is asymptotic in the number of shocks and severely over-rejects with few effective shocks or one dominant shock, where the design is defended on the shocks lead with the delete-one-shock jackknife (CV3, plus delete-one-shock-cluster) and randomization over shocks, keeping AKM/AKM0 as the paper's benchmark for comparison. Use `ivreghdfe` (not plain `ivreg2`) when absorbing FEs, and name the command used (auxiliary statistics differ).
