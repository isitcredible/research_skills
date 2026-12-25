# Special-case claim-grading rubrics

Canonical grading rubrics for the six special claim classes referenced from `../claims/SKILL.md`, `../challenge/SKILL.md`, and `../verdict/SKILL.md`. Open this file whenever a claim-ledger row matches one of the six triggers. In each class the claim is judged as the paper states it: read the whole sentence and its paragraph before deciding which class a row belongs to (`soundness.md`).

## 1. Hedged conjecture

A sentence the paper itself presents as conjecture, hypothesis, or speculation ("may", "we speculate", "one possible explanation"), and does not elsewhere state or use as a finding, claims only that the proposition is plausible.

- The one test such a claim owes is that nothing contradicts it. Set it beside the paper's own results and the evidence the review has gathered, and record `holds` (`ground = none`) where nothing does, with `test:` in the row's `evidence` naming what it was set beside; the `kernel` states that it is a conjecture the paper does not test.
- No row holds by default. A claim nothing was run against is `INTERIM` where a feasible test was not run (`untested-here` on a `supporting` or `peripheral` row that the stopping rule left unrun, `../SKILL.md` Rule 7), and `untested` where none was possible, or where the paper offers no evidence of the kind the claim owes and the review could not supply it (`soundness.md`). No claim holds without a test: for a conjecture the test is the comparison described above.
- Where the paper elsewhere states the same proposition as established — in the abstract or conclusion, or as the premise of a later result — that stronger statement governs the row, judged as stated.
- A hedge in wording only — a "may" attached to a result the paper then builds on — does not count as a hedged conjecture.
- A hedged conjecture that serves as the conclusion's headline takeaway, or attaches a quantified probability to the paper's own results, is judged on whether those results supply it.

## 2. Conditional magnitude on a disclosed assumption

Where the paper discloses an illustrative assumption with its values and hedges the resulting magnitude ("probably", "at least", "seems likely") rather than claiming a formal worst-case bound, test the arithmetic across the empirically warranted range of that assumption:

- **`holds` (`ground = none`)** only if the condition travels with the claim wherever stated (abstract and conclusion included), the assumption is empirically warranted (not `UNANCHORED` or `CONVENIENCE`), and the arithmetic holds across that warranted range.
- **`narrower` (`ground = reach`)** if the arithmetic holds across the central empirically warranted range of the disclosed assumption, but fails in plausible edge cases or drops the condition where the headline is stated (the `kernel` names the conditional range).
- **`not established`** if the stated assumption is contradicted (`ground = error`), `UNANCHORED` or `CONVENIENCE` and critical (`WHIMSICAL`, `ground = reach`), or the arithmetic fails at the paper's own stated values (`ground = error`).

Map a `not demonstrated (not shown false)` bound check or `FRAGILE` threshold from `whimsical-assumptions-diagnostics` through this rule using its reported supported range rather than collapsing it automatically into `not established`. A hedge in wording only, without disclosed assumption values, does not shield an unmeasured claim.

## 3. Argued qualitative interpretation or policy counterfactual

Where a paper argues a historical interpretation or policy counterfactual from its data and the secondary literature, and does not read it from an identifying design, the claim is that the evidence cited supports this reading. Test that claim: open the evidence the paper cites for it, check whether anything in the paper's own tables or sources runs against it, and note how the paper frames it wherever it is stated.

- Record **`holds` (`ground = none`)** where the paper frames it as interpretation wherever it states it (abstract and conclusion included), the cited evidence says what the paper takes from it, and nothing in the paper's own tables or sources contradicts it. The `kernel` says what kind of claim holds: "an interpretation argued from the evidence and literature cited; the paper's data do not identify it". The synthesis and the digest describe it in those terms, never as a demonstrated effect. An interpretation is not faulted for lacking a comparison unit or policy variation, which this kind of claim does not owe.
- Record **`narrower` (`ground = reach`)** where the cited evidence supports only part of the interpretation, or where the abstract or conclusion states it more firmly than the body argues it (§4).
- Record **`not established`** where evidence contradicts it (`ground = error`), or where the paper says its own data or design establish a causal effect and they do not identify one (`ground = reach`): such a paper has made a causal claim and owes for it. Judge by what the sentence asserts, not by its verb: "the series shows that prices fell" asserts a measurement (§6), and "the analysis shows that the tariff caused the fall" asserts a cause.

Record a single design limit (such as "no comparison unit and no policy variation") once, as a design-level finding, and never multiply it across repeated sentences.

Where a source the interpretation cites could not be opened, grade on what could be read and set `status` to `unverified-here`, naming the source; an unopened source neither supports the reading nor counts against it.

## 4. Caveat decay across abstract, conclusion, and body

A body-text qualifier does not rescue an unqualified abstract or conclusion. Where the body text states a scope limit, sample restriction, assumption, or caveat that the abstract or conclusion drops:

- Judge the strongest statement as printed (normally **`narrower`**, `ground = reach`, unless contradicted or unmeasured).
- Credit the body page where the qualifier appears in `not_established` and note that the abstract or conclusion drops it.
- Highlight the caveat decay explicitly in `SYNTHESIS.md` so the reader sees caveat decay rather than an undisclosed failure.

## 5. Claims of no effect (equivalence claims)

A sentence saying an effect is absent, negligible, absent in a direction, or confined to a subset or period is an equivalence claim. It holds only if the estimate's **equivalence interval** (the 90 per cent CI for a 5 per cent test, at the design's inference level and by its own method where that is not a *t* interval) lies inside a negligibility threshold $\delta$. The rubric is for estimated effects, which have a sampling interval. A claim that a constructed series or aggregate did not change, or changed only in some period, has none: judge it under §6, and never record it as unbounded for want of a confidence interval.

- **Pre-specify two thresholds before computing the interval** and record each with its source at the head of the row's `evidence` field (`claim-test-matrix.md`):
  - **$\delta$ (negligibility threshold)** — take the first that exists: (1) a threshold fixed before the results (pre-analysis plan, pre-registration, earlier version), (2) a cost–benefit break-even from the paper's numbers, (3) an outside magnitude (policy threshold or the specialist literature's negligible effect), or (4) the paper's own stated threshold, where the reason it gives can be checked and does not depend on the estimate. A threshold with no reason but the result, such as one set at the interval's own bound, is not a $\delta$. One that is accepted counts whichever way the comparison comes out; say in the row why it was accepted or not.
  - **$M$ (smallest meaningful effect)** — the smallest effect the paper's argument treats as real (its headline effects, or what its argument needs ruled out); failing those, the literature's median effect for the outcome; Cohen's small conventions only as a labelled last resort (never as $\delta$, and never voiding a $\delta$).
  - **Voiding rule:** a $\delta$ at or above an $M$ from the paper or its literature is void (no threshold).
- **Grading:**
  - **`holds`** (`ground = none`) if the equivalence interval lies inside $\pm\delta$;
  - **`narrower`** (`ground = reach`) if the interval excludes $\pm M$ but not $\pm\delta$;
  - **`not established`** if the interval reaches $\pm M$ or is unbounded.
  - **Where no valid $\delta$ exists**, grade on what the interval excludes, in outcome units, against the effects the paper's own argument needs ruled out, listed with their sizes before the interval is computed. That nobody has published a threshold is a fact about the literature and not about the paper, so it does not cap the grade. The claim `holds` if the interval excludes every one of those effects, and the row says that no outside threshold exists; it is `narrower` if the only $M$ available is the literature's median effect or a convention, since excluding a typical effect does not show that smaller ones are absent.
  - The `kernel` is the interval's outer bound in outcome units (for a one-sided claim, its bound on the claimed side).
- **Edge cases and challenge checks:**
  - Insignificance with an MDE below the threshold does not suffice; adequate power does not substitute for the equivalence interval.
  - A statistically significant but tiny estimate whose equivalence interval lies inside $\pm\delta$ holds as **negligible, not zero** (the `kernel` says so) — statistical significance against zero does not refute a negligibility claim.
  - An effect called *economically meaningful* needs its 95 per cent interval clear of $\pm\delta$, and one called *larger than* or *at least* some stated magnitude needs its 95 per cent interval clear of that magnitude, not merely its point estimate beyond it. One called *as large as* or *comparable to* a magnitude is a comparison of size: judge it on the point estimate with the interval stated, and grade it `narrower` where the interval also admits values the comparison would not describe. A size the paper gives as *approximately* or *about* a figure is its report of an estimate and claims nothing about the interval: judge it on whether the point estimate, as corrected where a verified error moves it, is one those words describe, and state the interval beside it.
  - **Multi-estimate, conjunctive, and heterogeneity claims:** the estimate the sentence rests on decides; where the paper cites several estimates as jointly defending a claim, each must pass. A claim about every outcome or covariate requires every equivalence interval inside $\pm\delta$, with no multiplicity adjustment. A claim of no heterogeneity is tested on the direct difference between groups.
  - **Non-rejection wording:** "no significant effect" or "no evidence that" is a report of a test, wherever it is printed. It holds as stated if the cited test is printed or reproducible and did not reject, with the outer bound recorded on the row (an unprinted and undeposited test does not hold as stated). It is judged as a claim of no effect where the paper goes on to use it as one, by resting an argument, a comparison, or a recommendation on the absence; that use gets its own row, which quotes it.

Full statistical machinery and worked cases: `methods/fitzgerald_2026_equivalence_testing.md`.

## 6. Measurement and coverage claims

A claim that a quantity had some size or followed some path, or that an earlier estimate of it is biased, is judged on its sources, its construction, its coverage, and its survival under alternative constructions (`../modules/measurement-diagnostics/`). It is not judged on identification. A claim that a series did not change is judged the same way, with the range across the defensible constructions set against the negligibility threshold $\delta$ of §5.

- **`holds` (`ground = none`)** where the sources say what is attributed to them, the construction matches the concept, the result survives every alternative construction at least as defensible as the paper's own, and the claim is no wider than the evidence covers, or the paper gives a tested reason why the measured part speaks for the rest.
- **`narrower` (`ground = reach`)** where the claim is established for the measured part and stated for the whole, or established in direction and stated with a size, or stated with more certainty than the range supports. The `kernel` names what is covered: which components, what share of the whole by weight, which years, and the range. `not_established` names what is left open, and calls it untested where it was never measured.
- **`not established`** where an error of source or construction removes the result (`ground = error`), or where the claim rests on components that were not measured at all, or reverses under an alternative construction at least as defensible as the paper's own (`ground = reach`). A reversal under a construction that is defensible but weaker than the paper's widens the range and bears on the certainty the paper may state; it does not remove the result.

Three points of fairness. A paper may demonstrate a bias in one case and correct for it in others; it is no objection that the cases differ, and the questions are whether the mechanism carries over and how much of the whole is corrected. A partial correction that leaves the aggregate unchanged over some period leaves the paper's claim for that period untested for the uncorrected part, not contradicted. And a conjecture about the unmeasured remainder that the paper words as conjecture falls under §1.
