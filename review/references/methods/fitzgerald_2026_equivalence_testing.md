# Equivalence testing for null claims — Fitzgerald (2026)

Working distillation of Jack Fitzgerald, "The Need for Equivalence Testing
in Economics" — **working paper** (audited: the draft dated 29 October 2026,
main text plus appendix, `Fitzgerald_2026_NeedForEquivalenceTesting_wp.pdf`,
not distributed with the skill; an earlier MetaArXiv version,
doi 10.31222/osf.io/d7sqr, is the one the software cites). No published
version exists; cite by section, not page. The test itself is older
(Schuirmann 1987; Berger & Hsu 1996; three-sided testing from Goeman,
Solari & Stijnen 2010); Fitzgerald's contribution is bringing it to
economics with a Top-5 replication and software.

Uses in this battery:

1. **Testing a paper's claim of no or negligible effect** — the `claims`
   ledger rule for null claims and the matching `challenge` check.
2. **Reading a null the review itself produced** — `review` Rule 8: what a
   null rules out is read off the equivalence interval, never off an MDE.
3. **Practical significance of a magnitude claim** — "economically large"
   needs the classic interval outside the threshold, not a point estimate
   beyond it.
4. **Placebo and balance tests** — the same machinery as Hartman & Hidalgo
   (`eggers_tunon_dafoe_2024_placebo_tests.md`).

## 1. The test (§4)

Set a **region of practical equivalence (ROPE)** [δ−, δ+] around zero: the
values that count as practically zero. Flip the null: H0 is "the effect lies
outside the ROPE"; rejecting it is evidence that the effect is negligible.

- **TOST** (§4.1): two one-sided tests, t− = (β̂ − δ−)/s and
  t+ = (β̂ − δ+)/s, each at size α; the smaller in magnitude decides. Size
  is α without any multiplicity adjustment (an intersection–union test).
- **Equivalence confidence interval (ECI)** (§4.2): the (1 − α) ECI is the
  (1 − 2α) classic interval, β̂ ± t(1−α, df)·s. **The 95% ECI is the 90%
  CI.** The estimate is significantly bounded inside the ROPE iff its ECI
  lies inside the ROPE; this matches TOST exactly.
- **ECI outer bound (ECIOB)**: the ECI endpoint farthest from zero. Its
  magnitude is the smallest symmetric ROPE the data can rule in. It
  is the number to report when no ROPE is agreed: "effects larger than
  |ECIOB| are ruled out at 5%". It is always tighter than the 95% CI's
  outer bound (±1.645 s rather than ±1.96 s from the estimate,
  asymptotically).
- Worked example (§4.2, Figure 2), reproduced with both packages:
  β̂ = 0.02, s = 0.1, df = 100 → 95% ECI [−0.146, 0.186]; inside a ROPE of
  ±0.2, not inside ±0.15.
- **Use the design's inference.** s is the standard error at the level the
  design's literature requires, and df the df of that inference (G − 1 for
  cluster-robust t). With no df the packages use normal critical values.
  Where the design's inference is not a t or Wald interval (wild-cluster
  bootstrap with few clusters, robust bias-corrected RD, Anderson–Rubin under
  weak instruments, randomization inference), the ECI is that method's own
  (1 − 2α) interval: `boottest …, jk level(90)` (`boottest` ≥ 4.5.4), `rdrobust …, level(90)`, the 90%
  AR set, the 90% randomization interval. Feeding a conventional SE to the
  equivalence software instead gives an interval the design's literature would
  not accept. An unbounded set bounds nothing: the claim is not established.

## 2. Why an MDE cannot certify a null (§4.3)

The common "power approach" argues: insignificant, and 80% power to detect
δ, so the effect is below δ. With MDE₈₀ ≈ 2.80 s (Bloom 1995) and large df,
TOST bounds β̂ below δ = MDE₈₀ only if |β̂| ≤ (2.80 − 1.645) s = 1.156 s.
Any estimate with 1.156 s < |β̂| < 1.96 s is insignificant, "80% powered",
and **not** bounded below δ. In the other direction, equivalence can bound
an estimate below any δ ≥ |β̂| + 1.645 s whether or not an MDE is small.
Insignificance plus adequate power is therefore neither necessary nor
sufficient for demonstrating that the effect is below δ. Raising the power
target until it is sufficient makes the power approach strictly less powerful
than TOST. One reason is the 4:1 β/α convention: the power approach tolerates four times
the error on null claims that it tolerates on positive ones.

**Review consequence.** An MDE remains a design diagnostic: what a design or
reviewer-added test can hope to detect against externally plausible effects
(never observed/post-hoc power evaluated at an estimate's own point value).
It never decides whether a null is informative. That is decided by the ECI
against a stated ROPE, or reported as the ECIOB.

## 3. Three-sided testing: the verdict has three outcomes (§7.2)

TST runs three tests at once at size α with no adjustment (Goeman, Solari
& Stijnen 2010):

| Result | Condition (α = .05) | Reads as |
|---|---|---|
| Practically positive / negative | classic 95% CI entirely above δ+ / below δ− | a magnitude that matters |
| Practically zero | 95% ECI (the 90% CI) entirely inside [δ−, δ+] | a negligible effect |
| Inconclusive | neither | the data cannot say whether the effect matters |

Two consequences the ordinary significance test hides:

- **A significant estimate can be practically zero** (high precision, tiny
  effect). Significance does not refute a negligibility claim; its interval
  against the ROPE decides.
- **A significant estimate whose point lies beyond the ROPE is not thereby
  "economically significant"**: if its 95% CI reaches into the ROPE, the
  practical-significance result is inconclusive (§7.2, Figure 7).

Conditional equivalence testing — test against zero, then test equivalence
only if insignificant (Campbell & Gustafson 2018) — is what most applied
work does implicitly. It misses the first consequence above. Use TST.

## 4. Setting the thresholds in a review (adapting §7.1)

A null claim is judged against two thresholds, kept apart:

- **δ, the negligibility threshold** (the ROPE, ±δ): effects this small count as
  practically zero. Only δ can make a null claim hold.
- **M, the meaningful effect**: the smallest effect the paper's argument treats as
  real or needs ruled out. M can only make a null claim fail.

Fitzgerald's credible sources for δ are an elicitation survey of judges
independent of the researcher's data and team, and a pre-registered cost–benefit
calculation (§7.1, §7.1.2, Appendix B.3). A reviewer can run neither, and every threshold the
paper prints was written by authors who had seen their estimate. So take δ from the
first of these that exists, and **record the source and the number in the ledger
before computing the ECI**:

1. A threshold fixed before the results: a pre-analysis plan, a pre-registered power
   calculation or margin, or an earlier version of the paper that states it before
   reporting the estimate.
2. A cost–benefit break-even built from the paper's own numbers: with a unit of
   exposure costing V_D and a unit of outcome worth V_Y, the ROPE is ±V_D/V_Y (signs
   per §7.1.2). Record which printed numbers it uses: they were chosen after the
   results, and Fitzgerald wants this calculation pre-registered (§7.1.2).
3. An outside magnitude: a policy or regulatory threshold for the outcome, or what
   the specialist literature on the same outcome treats as negligible.
4. The paper's own statement of what is negligible, only where one of the sources
   above corroborates it. Uncorroborated, it can fail the claim (an interval that
   reaches past even the authors' own threshold) but never pass it.

Take M from what the paper's argument treats as real: its headline effects on
comparable outcomes, the effect its mechanism story needs, the effect its argument
needs ruled out; where these differ, the smallest of them. Where the paper supplies
none, M is the median effect the specialist literature reports for the same outcome
(never its smallest estimate). Cohen's small conventions (|d| or standardized
β = 0.2, |r| = 0.1) serve as M only as a last resort, labelled as such, and never as
δ: Fitzgerald rules literature-wide benchmarks out as ROPEs for
individual questions (§7.1), and `cohen_1988_effect_sizes.md` gives the same caveat.

Independence from the data is not independence from the researcher: a researcher
can pre-register an excessively wide threshold (§7.1). So a δ at or above an M taken
from the paper or its literature is no threshold, whatever its source, and the claim
is judged on M alone. A conventional M never voids a δ from sources 1–3.

Choosing a threshold after seeing the interval is ROPE-hacking (Ofori et al. 2023:
72% of cardiovascular non-inferiority margins exceed the median superiority effect).
Whatever thresholds are used, also print the ECIOB in outcome units so a reader with
a different threshold can decide.

## 5. Mapping onto the claim ledger

For a claim that an effect is absent, negligible, or absent in a direction
("no effect", "no meaningful effect", "does not raise"; Table 2 categories
1, 3, 4, 6, 8; and the implied null for the rest of the sample or period in
categories 9–10, "concentrated in", "dissipates after"):

- **holds** — δ exists from sources 1–4 above and the ECI lies inside ±δ.
- **narrower** — the ECI excludes ±M but not ±δ (or no δ exists): effects as large as
  the argument needs are ruled out, smaller ones are not. Kernel: "effects larger
  than |ECIOB| are ruled out; effects up to it are not".
- **not established** — the ECI reaches M or beyond, or is unbounded. Kernel: the
  ECIOB in outcome units.

With no M, an interval that does not hold is `narrower`, with the ECIOB as the
kernel, unless it is unbounded (not established).

Cases the mapping must handle:

- **One-sided claims** ("does not raise Y") use only the ECI bound on the claimed
  side, and that bound is the kernel: with β̂ = −0.30, s = 0.10 the ECI is
  [−0.465, −0.135], and the claim holds on its upper bound −0.135, not on the
  ECIOB −0.465.
- **A significant but tiny estimate** on a literal "no effect" claim holds as
  negligible, and the kernel says so: "negligible (|β| < δ), not zero: significantly
  different from zero".
- **Which estimate decides.** The estimate the sentence rests on; where the paper
  cites several as jointly defending it, each must pass.
- **Conjunctive claims** ("no effect on any of the K outcomes", "balanced on all
  covariates") need every ECI inside the threshold. This is an intersection–union
  test: no multiplicity adjustment applies, whatever the design matrix's
  multiple-testing row says for claims of effects.
- **No difference** ("Y is similar across groups or arms", category 8; also "no
  heterogeneity") is a claim about the contrast: test the interaction or difference estimate against a threshold on the
  difference scale, never each subgroup separately.

Claims phrased as non-rejection ("no significant effect", "no evidence that";
categories 2, 5, 7) assert only that a test did not reject. Fitzgerald, citing
McShane & Gal (2016, 2017), treats the abstract null claims he samples as likely to
be read as claims of no or negligible effect (§2). The review goes one step
further: in the abstract, introduction or conclusion, a non-rejection claim without a
magnitude or power qualifier is judged as a claim of no effect. Elsewhere it holds
as literally stated if the test did not reject, with the ECIOB recorded on the row;
any sentence that then uses it as an absence (as a premise, in the conclusion, as a
ruled-out mechanism) is its own row, judged as a null claim.

Fitzgerald's Table 2: 70% of abstract null claims in his Top-5 sample are
unqualified, 58% of null claims are headline claims, and robustness and
placebo nulls are the least qualified (83%).

## 6. What not to take from the paper

The method is sound. Two of the paper's numbers are not usable as
authority:

- **The partial-correlation failure rates (60.9–63.3%) and the "86% of the
  literature" figure are largely mechanical.** r = t/√(t² + df) and
  SE(r) = (1 − r²)/√df use the df the software reports, which under
  clustering is set by the number of clusters (§2, footnotes 3–4). At r ≈ 0 the 95% ECI
  half-width is about t(.95, df)/√df: 0.279 at df = 36.5 (sample P10),
  0.123 at df = 180 (median), and still 0.1003 at df = 271; the first integer
  df that passes is 273. **Any estimate with df below about 273 fails the
  |r| < 0.1 test whatever its point estimate and precision on the coefficient
  scale**, so more than half the sample fails the r test by construction. The
  "86%" then compares these cluster-df r's with a meta-analytic distribution
  of partial correlations that were, presumably, computed on observation-based
  df (the paper does not say how they were built). Footnote 3 notes that the
  df imputation deflates the partial-correlation failure rates, but the paper
  does not discuss the cluster-df mechanism.
- **The standardized-coefficient rates (36.1–38.5% fail a ±0.2 SD ROPE) are
  the usable figure**, with three caveats: the failure rate averages over
  every estimate defending a claim, including subsample and robustness
  estimates, so it is not the share of claims that fail; the sample is
  selected on each claim having at least one insignificant estimate; and
  the binary-exposure standardization divides by the total SD of Y, not
  Cohen's within-group SD.

The prediction-survey results (§6.1) are judgments, not evidence about any
paper under review.

## 7. Software

Stata `tsti` (SSC, v1.0.0) and R `eqtesting::tst()` (CRAN, v0.1.1) take an
estimate, its SE, the ROPE and optionally df, and return the classic CI, the
ECI and the three TST results. Syntax and traps:
`../software-examples.md` (Equivalence and three-sided tests).

## Wiring

- **`review` Rule 8** — a null, ours or the paper's, rules out the values
  outside its ECI; MDE is not a substitute.
- **`claims`** — the null-claim ledger rule (§5 above); δ, M and their
  sources are recorded on the row.
- **`challenge`** — "a null claim accepted as a bounded zero" (in the
  authors' favour), and its mirror: a negligibility claim attacked with a
  significant but tiny estimate.
- **`cohen_1988_effect_sizes.md`** — conventions as the last-resort stand-in
  for M, never δ; the MDE machinery kept for design power only.
- **`small-n-diagnostics`, `../design-matrix.md` (minimum detectable effect)**
  — compute the ECI and ECIOB beside the MDE for every load-bearing null.
- **Placebos and balance** — `eggers_tunon_dafoe_2024_placebo_tests.md`.
