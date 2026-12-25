# Chain-map protocol ("join the dots")

## Purpose

A review can test every link of a paper's argument in isolation and still miss whether the links connect. This bounded subagent runs **before** the provisional claim ledger is built, in its own fresh context, and writes `analysis/claims/chain-map.md`. Its job is to place the paper's causal chain beside the evidence already gathered across the stage and module reports, check whether adjacent links operate on the same construct and the same identifying margin, and state one joined-up assessment of where the chain connects and where it diverges.

The map tests one specific thing: an argument in which the effect of one link has to pass through the units of the next. An instrument moves a treatment in some people, and the treatment must then move the outcome in those same people; an exposure works through a mediator in the places exposed. For such an argument, links estimated on different units do not join, however well each is estimated. Many arguments are not of this kind, and the map must not be forced on them: a seam is a fault only where the paper's inference needs the links to share units.

Hold every direction to the same bar. Concluding that a paper's chain holds end to end on matching constructs and a shared identifying margin is a valid, useful outcome; do not manufacture seams out of subgroup noise or modest share fluctuations.

## Applicability and `NOT_APPLICABLE` rules

Decide applicability from the paper's actual claims, never from the length of the paper or the number of steps in its argument.

**The transmission test.** Before mapping anything, write one sentence for each pair of adjacent links saying why the paper's inference needs the second link to hold on the same units, cohorts, or periods as the first. If the sentence can be written from the paper's own argument, the joint is one the map tests. If it cannot, because the first link establishes something general (a mechanism, a method, a bias) that the second applies elsewhere, the joint is not a transmission joint. The questions for it are then whether what was shown carries over to the cases it is applied to, and how much of the whole the application covers; those belong to `measurement-diagnostics` or to the design module concerned, not to the map. Record the sentence, or the reason none can be written, under `## Causal chain`, and give a joint that fails the test a row in the joint table with the verdict `not a transmission joint`.

- **Applicable:** any paper that claims a causal chain across links — an instrumented design (`Z → D → Y`), a mechanism chain (`X → M₁ → … → Y`, whether intermediate links are estimated in separate tables or only invoked in prose), a DiD, panel, synthetic-control/SDID, RCT, cross-sectional, or time-series study whose exposure and endpoint claims rely on construct or identifying-margin bridges, or a calibrated/structural model (`target moments and anchors → parameters → model channels → counterfactuals`).
- **`NOT_APPLICABLE`:**
  1. pure theory papers with no empirical causal chain (`theory-diagnostics` and `whimsical-assumptions-diagnostics` cover the proof and premises);
  2. descriptive, forecasting, accounting, or measurement studies that make no causal or mechanism claim, whether their argument has one step or several. A measurement argument that demonstrates a bias in one case, measures it in others, and concludes about an aggregate has several steps and no transmission joint: its cases may properly differ from step to step, and it is assessed for carry-over and coverage by `../modules/measurement-diagnostics/`. If such a paper also draws a causal conclusion from its measurement, map that conclusion's chain alone;
  3. multi-study papers made up of self-contained studies with no cross-link chain (if an individual study inside the paper has a causal chain, map that study's chain and mark the self-contained studies `NOT_APPLICABLE`);
  4. a causal paper with a single link and no step argued between treatment and outcome (a paper that names a mediator argues steps, and is mapped as the entry on overall effects below says), or one in which no joint passes the transmission test. Record the transmission-test sentence for each joint in the stub, and name the module that takes the carry-over question.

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
- **A paper that mixes chains with single-link claims:** decide claim by claim. The map covers the claims that are chains and names the others as outside it. Where one part of a joint is tested and another is not, give it two rows (`J2a`, `J2b`).
- **A paper that estimates only the overall effect** and argues the steps in words: list the argued steps as links with basis `untested` or `descriptive`, and keep the overall estimate as a row of its own. A check that is not a joint between links (balance on a rival cause, an exclusion failure, a variable that coincides with treatment) goes in a list headed `## Rival routes` under the table, with its basis and what it shows. Where treatment and a rival cause are the same variable in the data, write `not separable (tested: exact identity)` there: the coincidence is a tested fact, and the causal joint it bears on is `untested`, since nothing in the data can test it. In the joint table the overall estimate is a row labelled `Overall`. It needs no transmission line. Its basis and verdict words are chosen as for any joint (step 4), `untested` under both where the basis is `untested`, and the basis is for the causal reading the chain needs, not for the arithmetic: where the difference is estimated and nothing in the data can test its causal reading, the basis is `untested`, and the cell gives the estimated difference with its interval, so that a tested difference is not lost under it.
- **Calibrated or structural models:** adapt the links as `Link 1: data / target moments and external anchors → identified or calibrated parameters`, `Link 2: parameters → model channels`, `Link 3: model channels → counterfactual or headline quantity`. Pull anchor provenance, target-vs-untargeted fit, and moment loadings ($\Lambda$ or shut-off shares) from `quantitative-model-diagnostics-REPORT.md`.

### 2. Audit construct correspondence and coverage at each link

From the data-audit section of `review/code-and-data-REPORT.md` and `analysis/code-and-data/source-coverage.csv`, record for each load-bearing variable:

- **Construct composition:** who or what is actually counted (subgroups, numerator vs denominator, intensive vs extensive margin, coding or ascertainment rules, composite-index weights);
- **Coverage and weighting design:** how observations were sampled, linked, aggregated, or weighted (sampling strata or frames, record-linkage rates, geographic or temporal coverage);
- **Identifying margin:** which units or places, periods or cohorts, subpopulations or compliers, or sites carry its variation;
- **Bridge check:** whether the construct actually measured by one link is what the next link requires (for example, whether an instrument-moved subgroup matches the treated population claimed to drive the outcome, whether a channel proxy reflects coding intensity or denominator movement rather than the claimed economic or clinical channel, or whether an external micro elasticity matches the macro parameter it anchors).
- **Direct / bypass confounding (balance and exclusion):** check whether the stage or module reports already show the exposure or instrument predicting predetermined confounders, baseline outcomes, or alternative channels *after the paper's controls* — supplying a path that bypasses the claimed intermediate link. Record a formally established balance or exclusion failure on the chain as `tested`, while keeping any unverified causal role of that confounder labelled as an *untested alternative*.

Note any composition or construction sensitivity run in `code-and-data` or the modules (sampling-strata reweighting, component-weight swaps, linkage-margin checks).

### 3. Inspect within-estimator and across-link source accounting

Gather the module reports' source-accounting decompositions (`../scripts/source_accounting.py`, Rotemberg weights in `shift-share-diagnostics`, Bacon/dCDH/event-time weights in `did-event-study-diagnostics`, donor/time weights and specification-dimension decompositions in `synthetic-control-diagnostics`, site/arm/stratum splits in `experiment-diagnostics`, episode/regime shares in `time-series-diagnostics`, or $\Lambda$/shut-off loadings in `quantitative-model-diagnostics`).

Check two alignment questions:

1. **Within an estimator:** in IV or fuzzy RDD, do the first-stage numerator ($\sum w_i \tilde{z}_i \tilde{d}_i$) and the reduced-form numerator ($\sum w_i \tilde{z}_i \tilde{y}_i$) come from the same natural groups? In OLS, DiD, panel, RCT, or time series, where do the residual identifying variance ($\sum w_i \tilde{x}_i^2$) and covariance contribution ($\sum w_i \tilde{x}_i \tilde{y}_i$) live, and — when group fixed effects are absent — what share is **within-group** versus **between-group**? In synthetic control or SDID, which donor units, pre-period weights, and specification dimensions carry the counterfactual and the gap across specifications (using `../scripts/source_accounting.py` on any companion DiD/TWFE regression)? Flag any opposite-sign cancellation (group shares below 0 per cent or above 100 per cent), noting that when a pooled point estimate is near zero (such as a null effect or placebo outcome), dividing group covariance numerators by a near-zero denominator blows up percentage shares and triggers cancellation flags mechanically — read each group's contribution to the coefficient instead (its raw `total` in the numerator component divided by the pooled `identifying_var` total; the script prints the totals and leaves the division to you), never the `share` columns.
2. **Across links:** where the chain spans separate regressions (for example, $X \to M$ in one table and $X \to Y$ in another), compare their source-accounting profiles side by side. Do the same units, cohorts, periods, subpopulations, or sites carry both links? Where links are measured on separate cohorts or specimens under a shared arm, compare arms that toggle a single mediator against a common outcome and explicitly record any missing single-mediator arm needed to close the step. Where only one link is estimated (the others are argued in prose), say so: the across-link comparison is not possible, and the unestimated links are recorded as untested.

Where the modules did not yet compute a needed source-accounting decomposition or cross-link comparison, run `<review skill>/scripts/source_accounting.py` (saving any wrapper script under `work/scripts/` and logs under `work/logs/`) and log the run in `analysis/code-and-data/battery-manifest.csv` and `results.csv` (see step 4).

### 4. Identifying-margin alignment (enforce Rule 8)

For the joints that passed the transmission test, name the exact units, cohorts, periods, subpopulations or compliers, or sites where the paper's full causal chain should be visible end to end, and inspect each link on that margin. Do not look for a common margin across a joint that failed the test: links that need not share units are not broken by not sharing them.

**Rule 8 binds every alignment claim:**

- Subgroup cuts shrink $N$ and power. An insignificant subgroup estimate, a wide subgroup interval, or a modest fluctuation in descriptive shares is **not** a broken chain.
- Tag a joint's evidential basis **`tested`** only when it is settled by evidence that could have come out the other way. Normally that is a formal test at the design's inference level:
  - a direct between-group difference test (Gelman–Stern, `methods/gelman_stern_2006_difference_test.md`);
  - a formal cross-group / common-ratio test (for example, a weak-IV-robust Anderson–Rubin test of a common ratio across groups);
  - an equivalence interval (90 per cent confidence interval at the design's inference level, `methods/fitzgerald_2026_equivalence_testing.md`) on the target margin that excludes the pooled effect or the magnitude the chain requires; or
  - in a single-series calibrated or structural model without cross-group strata, a formal nested-model F or likelihood-ratio test, a profile-likelihood interval on the parameter carrying the step, or a Monte Carlo size/power calibration against the competing model.
- Without one of those tests, an exact identity, or a verified documentary fact (next point) — for instance, raw source-accounting shares alone, an unpowered subgroup null whose interval still covers the pooled effect, or a qualitative construct gap whose quantitative effect has not been re-estimated — tag the joint **`descriptive`** and state plainly what the data can and cannot separate.
- A link the paper asserts and never estimates has the basis **`untested`**: nothing in the data bears on it either way, which is a different thing from a `descriptive` comparison that was made and could not decide.
- Two things settle a joint without a statistical test, and both are `tested`, since later stages read the tag and each is stronger than a test: an exact arithmetic identity in the data (two variables that coincide, so one has no variance within the other), written `tested (exact identity)` with the numbers; and a documentary fact verified on the primary source (the rule did not cover the group the link needs; the event postdates the outcome it is said to cause), written `tested (primary source)` with the document and page.
- Any new calculation run to check identifying-margin alignment (a between-group difference test, a subgroup equivalence check, a source-accounting run, or a composition reweight) is saved under `work/scripts/` and `work/logs/` and logged in `analysis/code-and-data/battery-manifest.csv` (with `family = chain-alignment`; `variant_class = subsample` and `moments` for a split, and `variant_of` with `patch` for a repair, per Rule 6) and `analysis/code-and-data/results.csv`, so `../scripts/check_manifest.py` validates it and `../scripts/build_challenge_packet.py` hands it to `challenge/`.

### 5. Write the joined-up chain assessment

Close with one short paragraph setting the surviving evidence beside the paper's causal chain:

- **Test every seam in three ways** (`soundness.md`, question 2). *Alone:* with every other objection met, would the paper's claim still fail or be narrowed because these links do not share their units (for a link the paper never estimated, because nothing measures it)? *Together:* if not alone, would it do so combined with another verified defect (a weak first stage, a thin margin, an error in the data), computed jointly where that can be done? A seam that counts only in combination is kept as part of that joint finding, which names each part and says that no part is enough alone; a seam that passes neither test is not a finding. *Cured:* suppose the links did share their units; would the claim then be established? If not, something else also limits it: say what (coverage, precision, an untested link) and state that as a finding on its own ground, in a block that cites the earlier stage's finding where one already states it. A seam that passes the first test is kept whatever the third shows.
- **Meet the paper's answer.** Where the paper explains why it uses different cases or samples for different steps, quote the explanation with its page and say whether the seam survives it.
- State plainly where the links connect end to end and where they diverge, naming the kind of seam (`construct mismatch`, `split identifying margin`, `timing or cohort gap`, `thin identifying margin` (the units that carry one link hold a negligible share of the next link's identifying variation; a small share of total outcome variance is not a seam), or `untested link`), the key numbers with artifact paths, and each joint's evidential basis (`tested`, `descriptive`, or `untested`).
- **Assert the gap, never the negation (the Stance in `../SKILL.md`):** say where the chain holds or fails to connect; **never** assert an untested alternative causal story as established, because showing that the paper's chain does not join is not evidence for any other. Any competing explanation inferred from confounders, balance patterns, or geography that has not itself been causally identified stays explicitly labelled an **untested alternative** and never leads the assessment.

## Required structure of `analysis/claims/chain-map.md`

`../scripts/check_manifest.py` and `../scripts/build_challenge_packet.py` read these exact section headings. In the joint table the first column holds the joint ids (`J1`, `J2a`), and every row, the overall estimate's included, has a basis word. An optional list headed `## Rival routes` may follow the table. The packet also picks up a `### CH<n>` finding block in any other section and says where it sat.

```markdown
# Chain Map — [Paper Title]

## Status
`COMPLETE` or `INTERIM` (or, alone in a stub: `Status: NOT_APPLICABLE — <reason>`).

## Causal chain
Numbered links in the paper's own words with printed pages, plus each link's
estimator, load-bearing construct and coverage summary, and identifying margin.
For each joint, the transmission-test sentence on a line of its own,
`Transmission (J1): …`: why the paper's inference needs the two links to share
units, or why it does not. (`check_manifest.py` warns where a joint has none; one line for `J2` covers `J2a` and `J2b`.)

## Joint-by-joint alignment
| Joint | Links bridged | Alignment check and numbers | Evidential basis | Verdict | Evidence |
|---|---|---|---|---|---|
| J1 | Link 1 → Link 2 | ... | tested / descriptive / untested | connects / diverges / untested / not a transmission joint | path / row |

## Rival routes
(Optional. Checks that are not joints between links, each with its basis and what it shows.)

## Identifying-margin check
Name the units, cohorts, periods, subpopulations/compliers, or sites where the
full chain should be visible end to end; inspect each link there; enforce Rule 8.
Where the paper estimates no link, one sentence saying so is the whole section.

## Findings
(List `### CH1. <title>` blocks with `bears on:`, `evidence:`, and `paper's answer:` lines; where a chain finding repeats one from an earlier stage, cite that finding's ID and add `counts once with <ID>`. One block for each
chain-level finding, or write `(none — chain connects end to end)` if no seam is found.)

## Joined-up chain assessment
One short paragraph setting the surviving evidence beside the paper's chain,
giving each joint's evidential basis (`tested`, `descriptive`, or `untested`) and keeping any
inferred competing account strictly labelled as an untested alternative.
```
