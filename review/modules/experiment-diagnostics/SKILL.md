---
name: experiment-diagnostics
description: >-
  Diagnostics for randomized experiments: assignment integrity, attrition
  and missingness, intent-to-treat estimation, prespecified outcome families
  with multiplicity control, randomization inference, and noncompliance
  handling. Invoke from `code-and-data` whenever a target result rests on
  randomized assignment.
---

# Experiment diagnostics

Randomization buys identification at baseline and nothing after it. Check
everything that happens after: attrition, noncompliance, outcome
multiplicity, and analysis-unit mismatches can each quietly rebuild the
selection problems randomization removed, and each has its own test.

Trigger: randomized assignment behind any target result. `NOT_APPLICABLE`
for observational designs.

Method cribs (source-audited):
`../../references/methods/young_2019_channelling_fisher.md` and
`../../references/methods/morgan_rubin_2012_rerandomization.md` —
restricted-assignment-set RI; a screened/rerandomized design analyzed
with pure-randomization theory gets conservative inference (safe
direction, but still the wrong distribution).

## Core checks

- **Assignment and analysis-unit match.** Randomized at the clinic,
  analyzed at the patient, is a clustering error; inference belongs at the
  level of assignment, with the cluster count reported. The whether-to-
  cluster decision is a *design* question, not a residual-correlation test
  (`../../references/methods/abadie_athey_imbens_wooldridge_2023_clustering.md`):
  cluster-level assignment is what forces the cluster adjustment, and in a
  fully unit-randomized trial clustering the SEs is a costly choice, not a
  default — check which variance component the design actually carries.
- **Collapse to the assignment unit (point estimate).** The unit-match check
  fixes inference; when treatment is assigned at a coarser level than the
  analysis rows, also collapse to one row per assigned unit (average the
  replicate subsamples) and confirm the coefficient itself, not only its
  interval, is read at that resolution. See `../../references/designs/few-clusters.md`,
  "Collapse-test record".
- **Assignment integrity.** Balance on predetermined covariates, and the
  randomization procedure as actually implemented — batch, stratified,
  re-randomized — reflected in the analysis.
- **Post-treatment conditioning.** Check whether the headline spec controls
  for, or subsets on, a post-randomization variable (a mediator, an
  endogenous screen, an adjustment set chosen on results). An experiment
  re-imports bias exactly here; where present, hand to
  `controls-samples-diagnostics` with the model named.
- **Attrition and missingness.** Overall and differential by arm; when the
  differential is non-trivial (say, the arms' attrition rates differ beyond
  a stated tolerance, or attrition correlates with baseline outcomes), run
  Lee bounds or a stated worst-case analysis. A differential that is not
  statistically significant is not clearance: the bounds show whether it
  matters beside the effect. Attrition is the experiment's selection
  problem readmitted through the back door.
- **Intent-to-treat estimate.** The ITT is the design's protected quantity;
  report it before any per-protocol or treatment-on-treated number.
- **Prespecified outcome family and multiplicity adjustment.** Compare the
  outcomes reported against the outcomes collected (registry, pre-analysis
  plan, survey instrument), define the family from the claim structure, and
  adjust. An experiment with twenty outcomes and one star is the
  multiplicity failure in its purest form. Where a pre-analysis plan or
  registry entry exists, cite `../../references/methods/olken_2015_preanalysis.md`
  for the credibility limits of pre-registration; where the multiplicity is
  visible only in the paper's own spec table, report the pile-up of
  p-values just below the threshold descriptively — correlated specifications
  cluster around the baseline by construction, so the pile-up is not by itself
  evidence of search; price it with the specification sweep — and do not run the p-curve
  tests of `../../references/methods/elliott_kudrin_wuthrich_2022_phacking.md`
  on one paper's table: they are across-study tests. (Humps at cutoffs are
  what non-increasingness tests detect; the "no power" case is p-hacking
  that shifts mass left without humps, which the paper's bounds tests
  target.)
- **Randomization inference** where feasible — the design's own exact test,
  using the actual assignment mechanism. Name the permuted statistic: the
  t-statistic permutation under the true mechanism is the standard object
  (Young's randomization-t). Coefficient permutations (the
  randomization-c) test the same sharp null, but prefer the -t: it stays
  exact in joint tests and robust under heterogeneous effects, where the
  -c does not (Young 2019, §III.B).
  The permutation must respect the mechanism — permute within strata for a
  stratified design, condition on the re-randomization criterion where the
  design used one — or the RI p-value is invalid. Permuting arm *labels* while
  leaving arm-*derived* columns (treatment dummies, control flags, cell
  memberships) at their observed values is not a permutation of the
  assignment — it permutes only the margins whose columns are actually
  re-derived, and an "invariance" or degeneracy rate measured under it is a
  harness artifact. Re-derive every assignment-descended column from the
  permuted labels, and validate the generator before trusting it: rebuilding
  from the *observed* labels must reproduce the shipped columns exactly.
  The per-coefficient test
  inherits the omnibus caveat: it is a sharp-null test. Where RI is
  infeasible, record why and what was run instead. A degenerate or invariant
  direct statistic is NOT infeasibility — when the natural statistic is
  mechanically invariant under valid permutations (a pooled or selected cell
  whose membership barely moves), the obligation is to construct the
  instrument that is informative: typically re-running the full
  selection/estimation pipeline on each permutation and taking the selected
  estimate as the test statistic. "Untestable" may be recorded only after a
  feasible alternative instrument has been named and ruled out; an
  identified-but-unrun feasible instrument is an unfinished required check,
  which the status rules do not allow to stand under COMPLETE. Robust and
  cluster-robust
  standard errors were biased *downward* in Young's sample of AEA
  experiments — in other designs small-G cluster-robust SEs can be biased
  upward (the few-cluster record applies). RI is the benchmark for the sharp
  null: report the conventional and the permutation p-value together, and
  the size of the gap between them. A large gap, in a small or
  high-leverage sample, shows that the conventional p-value is unreliable.
  A small one that happens to cross .05 (.04 against .06, say) shows
  nothing. The two tests can also have different nulls (no effect for any
  unit; no average effect), so where they conflict the permutation test
  decides for the sharp null, and does not by that show the conventional
  test wrong about the average effect.
- **Omnibus joint-null test (the experiment-wide test, not the starred
  column).** Before crediting any single significant coefficient, test the
  sharp null that treatment affected *no* outcome at all — jointly, across
  the treatment×outcome coefficients in the family the claim draws on (the
  prespecified family containing the claimed outcome, else every outcome
  collected — registry, survey instrument — so selective reporting cannot
  shrink the family) — by randomization
  inference on a joint statistic. When outcomes are collected on separate
  cohorts or specimens across panels (so no joint unit-level covariance
  exists), run the omnibus test within each shared-unit family and mark the
  cross-cohort omnibus `NOT_APPLICABLE` rather than pooling incompatible
  samples. This is the test individual stars are
  selected to survive and the experiment as a whole often cannot: Young
  (2019, QJE) re-tested 53 AEA-journal experiments with their designs' own
  randomization inference and found joint tests of the treatment effects
  reported together in a table produced 33–49% fewer significant results
  than conventional inference (49% at .01, 33% at .05; individual tests
  13–22%). A paper-wide omnibus result and the 30–40% headline appear only
  in the superseded working paper — do not cite them. If the
  omnibus null is not rejected, report it beside the per-outcome results with
  what it could detect: its simulated power against an effect of the claimed
  size on the claimed outcomes alone. A prespecified primary outcome is judged
  on its own test, and the omnibus result bears on claims drawn from the family
  as a whole; a non-rejection without power subordinates nothing (Rule 8). Pair this with the leverage diagnostic (the battery's leave-one-out/influence check): a
  joint result carried by one or two high-leverage observations has a far
  smaller effective sample than its nominal *n*.
- **Site, stratum, and arm source accounting and construct sensitivity.**
  Decompose pooled ITT, IV/ToT, and mechanism estimates across sites, strata,
  or arms (`../../scripts/source_accounting.py`, separating within-stratum from
  between-stratum when stratum fixed effects are absent and flagging
  opposite-sign cancellation) to check whether the same sites, strata, or
  compliers carry both the claimed channel ($X \to M$) and the headline
  endpoint ($X \to Y$). Follow up stark splits with a direct between-group
  difference test (Rule 8 — subgroup cuts lose power). Where a channel proxy
  or endpoint is a composite index, survey item, surrogate biomarker, or
  administrative billing code, test sensitivity to component weights,
  denominators, or coding/ascertainment rules, and log runs in
  `battery-manifest.csv` and `results.csv`.

## Conditional checks

- **Balance, read by what the design guarantees.** Where assignment was
  random and the procedure is verified from the code or registry, baseline
  differences are chance and the paper's inference already allows for them:
  report the largest standardized difference and, for covariates that predict
  the outcome, how far adjusting for them moves the estimate. Where random
  assignment is itself in doubt (an as-if-random design, a broken or
  unverified randomization, differential attrition), a table reporting "no
  significant differences" tests the wrong null, since non-rejection is weak
  evidence of balance: compute the equivalence interval for each imbalance
  from the deposit (TOST or CI-in-region) and state the largest imbalance the
  data rule out against a substantively stated bound. Crib:
  `../../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`
  (Hartman–Hidalgo equivalence section). The same crib covers placebo-test
  typology for in-time/outcome placebos run inside the experiment.
- **Noncompliance** — when take-up differs from assignment: report take-up
  by arm and estimate treatment-on-treated with assignment as the
  instrument, alongside the ITT, never instead of it.
- **Interference and spillovers** — when treatment can cross units through
  markets, networks, or shared locations: the stable-unit assumption is a
  claim, not a given; test it where the design allows.
- **Design choices after piloting** — when conditions, stimuli,
  instructions, or exclusion rules could have been tuned after piloting.
  Piloting is ordinary practice, and a fresh confirmatory sample is a valid
  test of the design finally chosen: where the main experiment uses new
  subjects and leaves the pilot data out, its test has its stated error
  rate however the design was arrived at. Ask the three things that do
  inflate error rates: (a) whether pilot observations were pooled into the
  analysis; (b) whether earlier full runs were left unreported; (c) whether
  rules (exclusions, outcome definitions, stopping) changed after main data
  were seen. Where none holds, the consequence is one of scope and not of
  inference: the result is for stimuli and wording selected because they
  worked, and a claim about the wider class needs more than that instance.
  Then check (i) condition scripts and instructions for asymmetry — does
  one arm's wording prime the predicted response; (ii) exclusion and
  validation rules added where the result is weak — attention checks can
  remove exactly the participants whose reasoning would shrink the gap;
  (iii) whether the stimuli or sampled cases span the domain the claim
  generalizes over — one instance of a stimulus class cannot carry a claim
  about the class. Sources, both about choices made on the data analysed, so
  bearing on (a)–(c) and on rules set after the data, not on design choices
  made before a fresh sample: `../../references/methods/gelman_loken_2013_forking_paths.md`,
  `../../references/methods/simmons_nelson_simonsohn_2011_false_positive.md`.

## Report back

Lead with what each check found and what it costs the claim, not a row for
every check. Still account for coverage: say what you ran, what was
`NOT_APPLICABLE` and why, and what was blocked (exact file, command, error). State differential attrition, take-up patterns, and outcome-family results as findings under the module report's `## Findings`, the section the challenge packet is built from —
who complied and who left determines which population the story is about. List under `## Leads for later stages` only the checks a later stage must still run.

## Source

The randomization-inference / leverage / omnibus-joint-null bundle above is
Young, Alwyn. 2019. "Channelling Fisher: Randomization Tests and the
Statistical Insignificance of Seemingly Significant Experimental Results."
*Quarterly Journal of Economics* 134 (2): 557–98. Digest and published-version
numbers: `../../references/methods/young_2019_channelling_fisher.md`.
