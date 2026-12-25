# Formal theory, quantitative models, and model premises

Design-specific checklists for proved theoretical claims (`theory-diagnostics`), calibrated or simulated quantitative models (`quantitative-model-diagnostics`), and model premises (`whimsical-assumptions-diagnostics`). Cross-design core: `../design-matrix.md`.

Trigger: a target result whose truth rests on a **proof** (theorem, proposition, lemma, derivation, closed-form claim) or whose magnitude comes from a **calibrated or simulated model**. Routes to `../../modules/theory-diagnostics/SKILL.md` and `../../modules/quantitative-model-diagnostics/SKILL.md` respectively; both fire on a hybrid result that is proved *and* calibrated, and either fires alongside empirical checks when an estimate inherits its meaning from a model. Any model-based conclusion also triggers `../../modules/whimsical-assumptions-diagnostics/SKILL.md`. A kill here is always a construction (counterexample, simulation, re-derivation, sensitivity sweep), never an assertion.

## Formal-theory checklist (`theory-diagnostics`)

Core:
- Re-derivation of each load-bearing result and derived equation from the paper's own primitives in a saved script pairing `sympy` (with explicit stated domains and both `derived - printed` and `derived / printed`) with seeded randomized and boundary numerical evaluation plus finite-difference gradient checks — never prose algebra alone, including for any proposed correction (`../software-examples.md`).
- Counterexample construction — an object meeting every stated hypothesis and violating the conclusion, hunted computationally (seeded randomized, boundary, and optimization search over the hypothesis region) with every hypothesis asserted numerically before reporting.
- Weaker-statement check — matching quantifiers, domain, inequality strength, existence vs uniqueness, mode of convergence, and solution concept.
- Assumption stress test — each stated assumption's use and sufficiency, plus hunting for missing/stronger-property-drift assumptions.
- Cited-result misuse — invoked theorems whose hypotheses are unmet or that deliver a weaker/converse conclusion than the proof uses.
- Dependency record — for every result attacked, whether or not a finding follows, the attacker records the lemmas, assumptions, and earlier results its proof invokes; the judge propagates each confirmed error through that record to every result and model-inheriting empirical family that rests on it, since a finding filed against one lemma otherwise leaves its dependents standing.
- Definition grounding to each symbol's explicit defining equation, run as a separated defender step before any verdict (anti-strawman guard); compare against the field-standard object for vacuity by definition.

Conditional:
- Numerical simulation of the paper's model to adjudicate an "invalid method / it collapses" claim, with code checked against definitions and assumptions and conclusions restricted to what quantifiers allow.
- Fabricated-grounding guard when a defence rests on "the paper states X" — the sentence must be locatable in the printed paper.

## Quantitative-model checklist (`quantitative-model-diagnostics`)

Core:
- Free-parameter inventory (externally calibrated / internally matched to targets / assumed without anchor) and headline dependence on each; impeached anchors demote parameters to unanchored.
- Calibration-sensitivity sweep across defensible parameter ranges, reporting the headline quantity's range in the paper's units (stating re-matching convention, propagating target uncertainty, reporting breaking set, solved/attempted counts, and two-way top-*k* interactions).
- Targeted vs non-targeted moments — count free parameters against independent targets: where parameters are at least as many, the targets match by construction and the match is not evidence; where targets are more numerous, their fit is partial evidence (report the misses and, if the model is estimated, the overidentification test). Fit on untargeted moments remains the stronger test.
- Mechanism attribution — shut each channel off in turn, reporting shares, sum, interaction residual, and whether the headline is an accounting identity or model-determined.
- Solve-the-stated-model check — code implements the written model (equations, parameters, targets, closure) and numerical solution is an actual solution at the calibrated point (convergence, Euler/residual errors, grid sensitivity, higher-order perturbation check where feasible, existence/uniqueness where claimed).

Conditional:
- Closure/functional-form sensitivity when theory did not force the form.
- Bootstrap-through-the-model for long-run/NPV/welfare quantities derived by pushing estimates through further machinery.
- External/out-of-sample implication where the model implies a checkable fact outside its calibration sample.
- Bayesian prior-sensitivity check (posterior/prior SD ratio bands and posterior-mean displacement) and adversarial DGP check for paper-supplied simulations.

## Model-premises checklist (`whimsical-assumptions-diagnostics`)

Whenever a load-bearing conclusion or prescription is derived from a model:
- Inventory of stated, structural, closure, exclusion, and bridge premises, each grounded in a quotation or embodying equation.
- Critical-assumption test — one realistic, minimal relaxation per premise, rebuilt and run in the paper's units.
- Warrant grade from a source measuring the same quantity (paper's own evidence first), never from priors.
- Signed exclusions against any formal/worst-case "bound" claim; built-in identity checks; bridge audit from model to policy claim.
- `WHIMSICAL` only when both critical and unwarranted legs are shown separately (`FRAGILE` for unwarranted threshold rows).

Do not force the empirical magnitude/significance/variance triple onto a theorem. A structural model *estimated* on data with standard errors keeps the empirical inference and identification checks; one fitted to trending aggregates over time also triggers `time-series-diagnostics` (minimising fit residuals does not guarantee stationarity or establish a long-run relation).
