# Chain-map protocol ("join the dots")

## Purpose

A review can test every link of a paper's argument in isolation and still miss whether the links connect. This bounded subagent runs **before** the provisional claim ledger is built, in its own fresh context, and writes `analysis/claims/chain-map.md`. Its job is to place the paper's causal chain beside the evidence already gathered across the stage and module reports, check whether adjacent links operate on the same construct and the same identifying margin, and state one joined-up assessment of where the chain connects and where it diverges.

Hold every direction to the same bar. Concluding that a paper's chain holds end to end on matching constructs and a shared identifying margin is a valid, useful outcome; do not manufacture seams out of subgroup noise or modest share fluctuations.

## Applicability and `NOT_APPLICABLE` rules

Decide applicability from the paper's actual claims, never from the length of the paper:

- **Applicable:** any paper that claims a causal chain across links — an instrumented design (`Z → D → Y`), a mechanism chain (`X → M₁ → … → Y`, whether intermediate links are estimated in separate tables or only invoked in prose), a DiD, panel, synthetic-control/SDID, RCT, cross-sectional, or time-series study whose exposure and endpoint claims rely on construct or identifying-margin bridges, or a calibrated/structural model (`target moments and anchors → parameters → model channels → counterfactuals`).
- **`NOT_APPLICABLE`:**
  1. pure theory papers with no empirical causal chain (`theory-diagnostics` and `whimsical-assumptions-diagnostics` cover the proof and premises);
  2. single-link descriptive, forecasting, accounting, or measurement studies that make no causal or mechanism claim;
  3. multi-study papers made up of self-contained studies with no cross-link chain (if an individual study inside the paper has a causal chain, map that study's chain and mark the self-contained studies `NOT_APPLICABLE`).

When the paper is `NOT_APPLICABLE`, write a stub at `analysis/claims/chain-map.md` whose marker line is `Status: NOT_APPLICABLE — <reason>` naming which rule above applies, and stop.

## Inputs (read in one turn)

Open the pre-verdict record — never post-verdict summaries, which do not exist yet:

- The paper's title, abstract, introduction, conclusion, and mechanism/identification sections (`review/extracts/` and the printed article for verbatim quotes and printed page numbers).
- `review/paper-REPORT.md` and `review/code-and-data-REPORT.md`.
- Every fired module report (`analysis/code-and-data/*-REPORT.md`, skipping `NOT_APPLICABLE` stubs).
- `analysis/code-and-data/source-coverage.csv`, `results.csv`, `module-walk.md`, and the data-audit/discretionary-choices sections of `review/code-and-data-REPORT.md` (read the needed rows and columns rather than dumping bulky logs).

## Procedure

### 1. Map the paper's causal chain as links

State each link in the paper's own words with its printed page(s), from exposure (or instrument, assignment, or shock) through intermediate mechanisms to the headline outcome.

- **Empirical papers:** list each link (`Link 1: Z → D`, `Link 2: D → M`, `Link 3: M → Y`, or `Link 1: X → M`, `Link 2: X → Y`), its table/figure and estimator, its load-bearing variables, and its empirical support from `results.csv`.
- **Calibrated or structural models:** adapt the links as `Link 1: data / target moments and external anchors → identified or calibrated parameters`, `Link 2: parameters → model channels`, `Link 3: model channels → counterfactual or headline quantity`. Pull anchor provenance, target-vs-untargeted fit, and moment loadings ($\Lambda$ or shut-off shares) from `quantitative-model-diagnostics-REPORT.md`.

### 2. Audit construct correspondence and coverage at each link

From the data-audit section of `review/code-and-data-REPORT.md` and `analysis/code-and-data/source-coverage.csv`, record for each load-bearing variable:

- **Construct composition:** who or what is actually counted (subgroups, numerator vs denominator, intensive vs extensive margin, coding or ascertainment rules, composite-index weights);
- **Coverage and weighting design:** how observations were sampled, linked, aggregated, or weighted (sampling strata or frames, record-linkage rates, geographic or temporal coverage);
- **Identifying margin:** which units or places, periods or cohorts, subpopulations or compliers, or sites carry its variation;
- **Bridge check:** whether the construct actually measured by one link is what the next link requires (for example, whether an instrument-moved subgroup matches the treated population claimed to drive the outcome, whether a channel proxy reflects coding intensity or denominator movement rather than the claimed economic or clinical channel, or whether an external micro elasticity matches the macro parameter it anchors).
- **Direct / bypass confounding (balance and exclusion):** check whether the stage or module reports already show the exposure or instrument predicting predetermined confounders, baseline outcomes, or alternative channels *after the paper's controls* — supplying a path that bypasses the claimed intermediate link. Record a formally established balance or exclusion failure on the chain as `tested`, while keeping any unverified causal role of that confounder labelled as an *untested alternative* (evidential-gap ceiling).

Note any composition or construction sensitivity run in `code-and-data` or the modules (sampling-strata reweighting, component-weight swaps, linkage-margin checks).

### 3. Inspect within-estimator and across-link source accounting

Gather the module reports' source-accounting decompositions (`../scripts/source_accounting.py`, Rotemberg weights in `shift-share-diagnostics`, Bacon/dCDH/event-time weights in `did-event-study-diagnostics`, donor/time weights and specification-dimension decompositions in `synthetic-control-diagnostics`, site/arm/stratum splits in `experiment-diagnostics`, episode/regime shares in `time-series-diagnostics`, or $\Lambda$/shut-off loadings in `quantitative-model-diagnostics`).

Check two alignment questions:

1. **Within an estimator:** in IV or fuzzy RDD, do the first-stage numerator ($\sum w_i \tilde{z}_i \tilde{d}_i$) and the reduced-form numerator ($\sum w_i \tilde{z}_i \tilde{y}_i$) come from the same natural groups? In OLS, DiD, panel, RCT, or time series, where do the residual identifying variance ($\sum w_i \tilde{x}_i^2$) and covariance contribution ($\sum w_i \tilde{x}_i \tilde{y}_i$) live, and — when group fixed effects are absent — what share is **within-group** versus **between-group**? In synthetic control or SDID, which donor units, pre-period weights, and specification dimensions carry the counterfactual and the gap across specifications (using `../scripts/source_accounting.py` on any companion DiD/TWFE regression)? Flag any opposite-sign cancellation (group shares below 0 per cent or above 100 per cent), noting that when a pooled point estimate is near zero (such as a null effect or placebo outcome), dividing group covariance numerators by a near-zero denominator blows up percentage shares and triggers cancellation flags mechanically — read group contributions in outcome units (`beta_contrib`) rather than percentage shares.
2. **Across links:** where the chain spans separate regressions (for example, $X \to M$ in one table and $X \to Y$ in another), compare their source-accounting profiles side by side. Do the same units, cohorts, periods, subpopulations, or sites carry both links? Where links are measured on separate cohorts or specimens under a shared arm, compare arms that toggle a single mediator against a common outcome and explicitly record any missing single-mediator arm needed to close the step. Where only one link is estimated (the others are argued in prose), say so: the across-link comparison is not possible, and the unestimated links are recorded as untested.

Where the modules did not yet compute a needed source-accounting decomposition or cross-link comparison, run `<review skill>/scripts/source_accounting.py` (saving any wrapper script under `work/scripts/` and logs under `work/logs/`) and log the run in `analysis/code-and-data/battery-manifest.csv` and `results.csv` (see step 4).

### 4. Identifying-margin alignment (enforce Rule 8)

Name the exact units, cohorts, periods, subpopulations or compliers, or sites where the paper's full causal chain should be visible end to end, and inspect each link on that margin.

**Rule 8 binds every alignment claim:**

- Subgroup cuts shrink $N$ and power. An insignificant subgroup estimate, a wide subgroup interval, or a modest fluctuation in descriptive shares is **not** a broken chain.
- Tag a joint's evidential basis **`tested`** only when backed by a formal test at the design's inference level:
  - a direct between-group difference test (Gelman–Stern, `methods/gelman_stern_2006_difference_test.md`);
  - a formal cross-group / common-ratio test (for example, a weak-IV-robust Anderson–Rubin test of a common ratio across groups);
  - an equivalence interval (90 per cent confidence interval at the design's inference level, `methods/fitzgerald_2026_equivalence_testing.md`) on the target margin that excludes the pooled effect or the magnitude the chain requires; or
  - in a single-series calibrated or structural model without cross-group strata, a formal nested-model F or likelihood-ratio test, a profile-likelihood interval on the parameter carrying the step, or a Monte Carlo size/power calibration against the competing model.
- Without one of those tests — for instance, raw source-accounting shares alone, an unpowered subgroup null whose interval still covers the pooled effect, or a qualitative construct gap whose quantitative effect has not been re-estimated — tag the joint **`descriptive`** and state plainly what the data can and cannot separate.
- An exact arithmetic identity in the data (two variables that coincide, so one has no variance within the other) needs no test. Tag it `descriptive` and describe it as exact, with the numbers.
- Any new calculation run to check identifying-margin alignment (a between-group difference test, a subgroup equivalence check, a source-accounting run, or a composition reweight) is saved under `work/scripts/` and `work/logs/` and logged in `analysis/code-and-data/battery-manifest.csv` (with `family = chain-alignment`, and `variant_of`, `patch`, and `moments` per Rule 6 for any review-built variant or split) and `analysis/code-and-data/results.csv`, so `../scripts/check_manifest.py` validates it and `../scripts/build_challenge_packet.py` hands it to `challenge/`.

### 5. Write the joined-up chain assessment (evidential-gap ceiling)

Close with one short paragraph setting the surviving evidence beside the paper's causal chain:

- State plainly where the links connect end to end and where they diverge, naming the kind of seam (`construct mismatch`, `split identifying margin`, `timing or cohort gap`, `negligible variance share`, or `untested link`), the key numbers with artifact paths, and each joint's evidential basis (`tested` or `descriptive`).
- **Stay strictly inside the evidential-gap ceiling (`review/SKILL.md`):** assert where the chain holds or fails to connect; **never** assert an untested alternative causal story as established. Any competing explanation inferred from confounders, balance patterns, or geography that has not itself been causally identified stays explicitly labelled an **untested alternative** and never leads the assessment.

## Required structure of `analysis/claims/chain-map.md`

`../scripts/check_manifest.py` and `../scripts/build_challenge_packet.py` read these exact section headings:

```markdown
# Chain Map — [Paper Title]

## Status
`COMPLETE` or `INTERIM` (or, alone in a stub: `Status: NOT_APPLICABLE — <reason>`).

## Causal chain
Numbered links in the paper's own words with printed pages, plus each link's
estimator, load-bearing construct and coverage summary, and identifying margin.

## Joint-by-joint alignment
| Joint | Links bridged | Alignment check and numbers | Evidential basis | Verdict | Evidence |
|---|---|---|---|---|---|
| J1 | Link 1 → Link 2 | ... | tested / descriptive | connects / diverges / untested | path / row |

## Identifying-margin check
Name the units, cohorts, periods, subpopulations/compliers, or sites where the
full chain should be visible end to end; inspect each link there; enforce Rule 8.

## Findings
(List `### CH1. <title>` blocks with `bears on:` and `evidence:` lines for each
chain-level finding, or write `(none — chain connects end to end)` if no seam is found.)

## Joined-up chain assessment
One short paragraph setting the surviving evidence beside the paper's chain,
giving each joint's evidential basis (`tested` or `descriptive`) and keeping any
inferred competing account strictly labelled as an untested alternative.
```
