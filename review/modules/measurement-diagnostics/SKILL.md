---
name: measurement-diagnostics
description: >-
  Diagnostics for results that are measurements: an index, a price or quantity
  series, a national-accounts or trade aggregate, a constructed dataset, or a
  correction of an earlier estimate. Checks the construction against the concept,
  coverage, proxies, how far a demonstrated bias carries, alternative
  constructions, splices and endpoints, and independent estimates. Invoke from
  `code-and-data` when a headline or supporting result is itself an estimate of a
  quantity and not a coefficient.
---

# Measurement diagnostics

A measurement claim says how large something was, how it moved, or that an earlier estimate of it is wrong. It is established by sources and construction, not by identifying variation. The questions are whether the sources say what is attributed to them, whether the construction measures the concept the paper names, how much of the whole is measured and how much filled in, and whether the result survives other defensible ways of building it.

A measurement does not owe the tests of a causal design. It has no comparison group to balance and no exclusion restriction to defend, and their absence is not a finding. Where the paper goes on to draw a causal conclusion from its measurement ("the corrected series shows that the tariff caused the fall"), that conclusion is a separate claim, tested by the modules for its design.

**Trigger:** a headline or supporting result is an index, a series, an aggregate, a constructed dataset, or a revision of an existing estimate. It fires even where the paper also runs regressions on the measurement.

**Not this module:** a transform applied to a regressor (`scale-sensitive-diagnostics`); transcription against sources, which is the data audit in `code-and-data` and whose results this module uses.

Results that survive these checks are reported as strong. The checks are tests, and a measurement that holds under every defensible construction has passed them.

## Checks

1. **Concept and construction.** State what the paper says the number measures, and what the construction computes. Record the formula (Laspeyres, Paasche, Fisher, Törnqvist, chained, unit value, simple mean), the weights with their source and date and whether they are fixed, the base period, the deflators, units and currency conversions, the valuation basis (c.i.f. or f.o.b.; market, border, or farm-gate; wholesale or retail), and how gaps are filled (interpolation, extrapolation from a benchmark, values carried forward). Quantify a difference between concept and construction: rebuild with the construction that matches the concept where the data allow, and report how far the result moves. Where the data do not allow it, state the direction of the bias if the construction implies one and say that its size is unknown, because a mismatch does not stop mattering when it cannot be sized.

2. **Coverage.** Build a coverage table. For each component (country, commodity, sector, region) and each sub-period, give its weight in the aggregate and whether it is measured directly from its own source, proxied by another series (name it), imputed or interpolated, or absent. Report the share of the aggregate, by weight, in each class and sub-period. How far a conclusion about the whole can rest on the directly measured part depends on that share and on whether the measured part speaks for the rest: how the measured components were chosen, and whether the paper gives a tested reason to expect the others to behave alike. A small share drawn to represent the whole can carry it, and a large share cannot where the missing part differs in the respect at issue. Say what the evidence covers and what it leaves open. The unmeasured part is untested, which is different from contradicted.

3. **Proxies.** Where one series stands in for another, look for evidence that the two move together. Wherever the paper's own data hold both an own series and its proxy for the same component, compare them: the sign and size of the gap, and whether it is stable over time. A proxy validated for one period or place is validated there, and carries elsewhere only as far as what ties the two series together is shown to hold elsewhere.

4. **A demonstrated bias and how far it carries.** A paper that corrects an earlier estimate usually does three things: it demonstrates how the bias arises in a case with good data, it measures the bias for some components, and it concludes about the whole. Assess the three separately.
   - *The demonstration.* Is it sound where it is made? On what conditions does the mechanism depend (distance, transport costs, market structure, period), and are those conditions present in the cases it is applied to?
   - *The measured components.* Which ones, with what weight, and with what size, sign, and dispersion of bias?
   - *The whole.* What does the aggregate show when only the measured components are replaced? What range do defensible assumptions about the unmeasured components give?

   Different cases may properly serve different steps. A case chosen to demonstrate the mechanism need not be one of the cases corrected, and it is no objection that it is not. What matters is whether the mechanism can be expected to operate in the cases not measured, and how much of the whole has been measured. Keep direction apart from size: the evidence may establish the direction of a bias for the whole while establishing its size only for the measured part.

5. **Alternative constructions.** Rebuild the headline under each defensible alternative: another index formula, weights from another date, another base period, another deflator, another splice point, another source for a contested component, another treatment of gaps. Vary one choice at a time and then jointly, so that the choice that moves the result can be named. Report the full range, which choice produced each end, and where the paper's own choice falls. For each alternative, say whether it measures the paper's concept as well as the paper's own choice, better, or worse, and why: a reversal under a weaker construction widens the range and does not remove the result (`../../references/claim-grading-cases.md` §6). Treat each rebuild as a calculation the review built (`../../SKILL.md`, Rule 6), recording a `moments.json` file (using `exempt: outcome is a single figure` where the rebuild produces one summary figure) and an audit-able diff/script. Log each alternative construction as `variant_class = single_change`, and a joint one as `stacked` with its `stacked_from` parents (`variant_of` is kept for repairs of the paper's own code or data). Record the result in the row's `notes` as `matters: …; change: <from> to <to>; case: claim unaltered | claim narrowed | claim reversed`. Where the paper then runs a regression on the series, the regression on the rebuilt series is a second row, with a `movement:` record and its interval (`../../SKILL.md`, Rule 8; for an instrumented regression, `../iv-diagnostics/SKILL.md`).

6. **Base, splice, and endpoints.** For a claim about a trend or a rate of growth, recompute over alternative endpoints (the start and end moved by a few years, peak to peak, period averages) and after rebasing. Where the paper's dates are fixed by its question (a census year, a policy date), the alternative endpoints show whether those years are untypical; they do not replace the paper's period. At each splice, and at each change of definition, classification, or territory, compare levels and growth on both sides of the overlap and report the jump. Give a fitted trend on a short or volatile series with an interval that allows for serial correlation, since the plain least-squares interval is too narrow on such a series, and say where its sign depends on the endpoints.

7. **The earlier estimate.** Where the paper says an earlier estimate is wrong, reproduce that estimate from its own sources (`../../references/source-protocol.md`) before testing the correction; where they cannot be obtained, say so and record the paper's account of the earlier method as unchecked. Check that the paper's account of the earlier method is accurate, component by component, including which components the earlier author already measured in the way the paper proposes. Then set the two side by side and attribute the difference to its components.

8. **Independent estimates.** Compare the result with other estimates of the same quantity built from independent sources or by independent methods (`../../references/literature-protocol.md`). Agreement reached by independent routes is evidence. Agreement between series that share their sources is not. Before reading a disagreement as evidence against the paper, establish that the two estimates measure the same concept (coverage, valuation, units, territory), and say which of the two the sources favour or that they do not settle it, because the other estimate may be the one in error.

9. **Stated uncertainty.** Set the paper's words ("certain", "clearly", "at least", "far") beside the ranges from checks 2, 5, and 6. A hedged estimate is judged as hedged and a conjecture as a conjecture (`../../references/claim-grading-cases.md` §§1–2, 6).

## Record

Write `analysis/code-and-data/measurement-diagnostics-REPORT.md` (`../../assets/report-template.md`, findings `MS1, MS2, …`). Put the coverage table and the range from the alternative constructions in the first finding block (`### MS1`), because the challenge packet carries only finding blocks. Then state, in this order, what the evidence establishes for the whole, what it establishes for the measured part only, and what it leaves untested. State each check's result as a finding under `## Findings`, the section the challenge packet is built from, with what it costs or confirms for the claim; list under `## Leads for later stages` only the checks a later stage must still run. Say which checks were `NOT_APPLICABLE` and why, and what was blocked (exact file, command, error).

Log every run in `battery-manifest.csv` and `results.csv`. The three-dimension record of `../../references/design-matrix.md` applies to any regression run on the measurement; for the measurement itself the record is its magnitude and range, and the variance share is `NOT_APPLICABLE`.
