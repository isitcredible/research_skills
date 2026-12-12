# Special-case claim-grading rubrics

Canonical grading rubrics for the five special claim classes referenced from `../claims/SKILL.md`, `../challenge/SKILL.md`, and `../verdict/SKILL.md`. Open this file whenever a claim-ledger row matches one of the five triggers.

## 1. Hedged conjecture

A sentence the paper itself presents as conjecture, hypothesis, or speculation ("may", "we speculate", "one possible explanation"), and does not elsewhere state or use as a finding, claims only that the proposition is plausible.

- Record `holds` (`ground = none`) unless evidence contradicts it, including the paper's own results; the `kernel` states that it is a conjecture the paper does not test.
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

Where a paper argues a historical interpretation or policy counterfactual qualitatively from its data and the secondary literature rather than reading it from an identifying design, test whether the cited evidence supports it, whether any evidence (including the paper's own tables or sources) contradicts it, and how the paper frames it:

- If it is framed as interpretation, consistent with the cited evidence, and not contradicted, record **`narrower` (`ground = reach`)** with `kernel`: "argued qualitatively from literature and context; not identified by the paper's data" — never `holds` (the burden stays the paper's) and never `not established` merely for lacking a comparison unit or policy variation.
- Record **`not established`** where evidence contradicts it (`ground = error`), or where the paper presents it as empirically proved by its own data or design ("shows that", "an analysis of X leads to Y") without identifying variation (`ground = reach`).

Record a single design limit (such as "no comparison unit and no policy variation") once as a design-level finding rather than multiplying it across repeated sentences.

## 4. Caveat decay across abstract, conclusion, and body

A body-text qualifier does not rescue an unqualified abstract or conclusion. Where the body text states a scope limit, sample restriction, assumption, or caveat that the abstract or conclusion drops:

- Judge the strongest statement as printed (normally **`narrower`**, `ground = reach`, unless contradicted or unmeasured).
- Credit the body page where the qualifier appears in `not_established` and note that the abstract or conclusion drops it.
- Highlight the caveat decay explicitly in `SYNTHESIS.md` so the reader sees caveat decay rather than an undisclosed failure.

## 5. Claims of no effect (equivalence claims)

A sentence saying an effect is absent, negligible, absent in a direction, or confined to a subset or period is an equivalence claim. It holds only if the estimate's **equivalence interval** (the 90 per cent CI for a 5 per cent test, at the design's inference level and by its own method where that is not a *t* interval) lies inside a negligibility threshold $\delta$.

- **Pre-specify two thresholds before computing the interval** and record each with its source on the row:
  - **$\delta$ (negligibility threshold)** — take the first that exists: (1) a threshold fixed before the results (pre-analysis plan, pre-registration, earlier version), (2) a cost–benefit break-even from the paper's numbers, (3) an outside magnitude (policy threshold or the specialist literature's negligible effect), or (4) the paper's own statement only where one of (1)–(3) corroborates it. An uncorroborated author threshold can fail the claim, never pass it.
  - **$M$ (smallest meaningful effect)** — the smallest effect the paper's argument treats as real (its headline effects, or what its argument needs ruled out); failing those, the literature's median effect for the outcome; Cohen's small conventions only as a labelled last resort (never as $\delta$, and never voiding a $\delta$).
  - **Voiding rule:** a $\delta$ at or above an $M$ from the paper or its literature is void (no threshold).
- **Grading:**
  - **`holds`** (`ground = none`) if the equivalence interval lies inside $\pm\delta$;
  - **`narrower`** (`ground = reach`) if the interval excludes $\pm M$ but not $\pm\delta$ (or no valid $\delta$ exists);
  - **`not established`** if the interval reaches $\pm M$ or is unbounded.
  - The `kernel` is the interval's outer bound in outcome units (for a one-sided claim, its bound on the claimed side).
- **Edge cases and challenge checks:**
  - Insignificance with an MDE below the threshold does not suffice; adequate power does not substitute for the equivalence interval.
  - A statistically significant but tiny estimate whose equivalence interval lies inside $\pm\delta$ holds as **negligible, not zero** (the `kernel` says so) — statistical significance against zero does not refute a negligibility claim.
  - An effect called *economically meaningful* needs its 95 per cent interval clear of $\pm\delta$, and one called *as large as* some stated magnitude needs its 95 per cent interval clear of that magnitude, not merely its point estimate beyond it.
  - **Multi-estimate, conjunctive, and heterogeneity claims:** the estimate the sentence rests on decides; where the paper cites several estimates as jointly defending a claim, each must pass. A claim about every outcome or covariate requires every equivalence interval inside $\pm\delta$, with no multiplicity adjustment. A claim of no heterogeneity is tested on the direct difference between groups.
  - **Non-rejection wording:** "no significant effect" or "no evidence that" in the abstract, introduction, or conclusion without a magnitude or power qualifier is judged as a claim of no effect; elsewhere it holds as stated if the cited test is printed or reproducible and did not reject, with the outer bound recorded on the row (an unprinted and undeposited test does not hold as stated), and any later use of it as an absence gets its own row.

Full statistical machinery and worked cases: `methods/fitzgerald_2026_equivalence_testing.md`.
