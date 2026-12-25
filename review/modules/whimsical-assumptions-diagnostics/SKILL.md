---
name: whimsical-assumptions-diagnostics
description: >-
  Diagnostics for the premises of a model-based conclusion: the assumptions a
  theorem, a calibrated number, a model-interpreted estimate or a policy
  prescription stands on. Inventories the load-bearing assumptions (stated,
  structural, closure, exclusion, bridge), grades each one's empirical
  warrant from sources, and relaxes each in a realistic direction to see
  whether the conclusion survives. Invoke from `code-and-data` whenever a
  load-bearing conclusion — qualitative, quantitative or prescriptive — is
  derived from a model. A whimsical assumption is CRITICAL and UNWARRANTED
  at once; unrealism alone is never a finding.
---

# Whimsical-assumptions diagnostics

`theory-diagnostics` tests whether conclusions follow from premises;
`quantitative-model-diagnostics` tests parameter-value sensitivity. Neither tests
whether the premises deserve belief. Every model is unrealistic, so "the model is
unrealistic" says nothing. The question is narrower: **which unrealism does the
conclusion rest on, and what evidence supports it?** (Leamer's *whimsy*, Rodrik's
*critical assumption*, Pfleiderer's *chameleon*.)

- **`WHIMSICAL` = `CRITICAL` and `UNWARRANTED`, each shown separately:**
  - *Critical:* a construction shows the conclusion flips sign or moves outside the
    paper's stated range under a realistic relaxation, or is true by construction
    (`BUILT_IN`).
  - *Unwarranted:* warrant grade is `CONTRADICTED`, `UNANCHORED`, or `CONVENIENCE`,
    or `CONTESTED` with evidence spanning the flip region.
- **`FRAGILE` = unwarranted, and critical only beyond a threshold no source reaches:**
  warrant fails, no source sizes the margin, so the construction reports where the
  conclusion breaks (`CONTESTED` qualifies only if no source places the margin safely
  inside). A zero threshold (headline sits at its stated edge) belongs to check 4, not
  `FRAGILE`. Reported beside `WHIMSICAL` rows.
- **`SURVIVAL`:** an unrealistic assumption that is `INERT`, or a `CRITICAL_WARRANTED`
  assumption backed by good evidence — report both plainly as robustness.

Trigger: any load-bearing conclusion derived from a model (proved theorem, calibrated/
simulated number, model-interpreted estimate such as a "share explained by X", or
policy prescription). `NOT_APPLICABLE` when every conclusion is a reduced-form contrast
with no model reading (record the reason naming the estimates on its module-walk row;
no stub file is needed).

**Boundaries — value or premise?** Proof validity belongs to `theory-diagnostics`;
parameter-value sweeps (elasticities, weights, cost savings) belong to
`quantitative-model-diagnostics`; identifying assumptions of estimates belong to
empirical modules. This module owns structural premises: functional forms, closures,
exogeneity, exclusions, and model-to-world bridges. A value fixed by assumption that
sets a conclusion's *sign* enters here only as its flip threshold (`effect = THRESHOLD`,
citing the sweep: `FRAGILE` if unwarranted, else `INERT`/`CRITICAL_WARRANTED`, never
`WHIMSICAL` alone). Always check the paper's robustness tables and appendix first: read
already-run relaxations from print rather than rebuilding (save the page text under
`work/whimsy/` as the artefact).

## The four failures this module prevents

1. **The unrealism catalogue (BANNED).** Listing simplifications ("representative agent,
   CES, no frictions") without both a relaxation construction and a sourced warrant
   grade is not a finding — delete it or do the work. Merge multiple rows backed by the
   same construction into one finding and cross-reference.
2. **The strawman premise.** Ground every row: stated premises by quote and page;
   structural/closure premises by embodying equation; exclusions by showing absence
   from the equations (not mere silence in prose).
3. **The prior as warrant.** Every warrant grade requires a source measuring the **same
   quantity, level, and definition** (a usage share ≠ displacement share; firm count ≠
   adoption rate). Without a source, grade `UNANCHORED`, never `CONTRADICTED`. The
   paper's own text and tables are the strongest source when measuring the same object.
4. **The rigged relaxation (DISCARDED).** Every relaxation must be realistic, minimal,
   in an evidence-supported direction acceptable to a field referee, and satisfy all
   five criteria:
   - **One change, all diffs listed:** list every deviation from the paper's model (no
     smuggled unit/definition changes or second premise).
   - **Sized from a source:** sizes pass the same-quantity test; if unsized, report the
     flip threshold instead of an invented "central case" (another paper's theory
     section is not empirical sizing).
   - **Same units as the conclusion:** report effects in the conclusion's own units.
   - **Model-consistent:** hold the paper's other stated premises on that result, use the
     model's own term for the relaxed channel where one exists (never zero out a term
     whose sign the paper states), and list any newly opened margin with its threshold.
   - **Intermediate before polar:** test the evidence-based middle (partial adjustment,
     rising supply) before jumping to the opposite pole (report the pole only beside
     it).

## Five premise kinds

- **`stated`** — named assumptions ("Assumption 1", "we assume", "for tractability").
- **`structural`** — functional forms and primitives (common elasticity, perfect
  substitution, fixed ordering, representative agent, constant returns, static tech).
- **`closure`** — what is fixed vs adjusting (capital/return, labour supply, prices,
  open/closed, PE/GE, exogenous/endogenous tech; two closures = two models, map each
  to its conclusions).
- **`exclusion`** — mechanisms omitted from equations, each with a sourced or
  constructed **sign** on the headline (never intuition).
- **`bridge`** — extra-model premises carrying results to real-world or policy claims
  (empirical measure = model object; planner observability; instrument moves parameter
  by required size; model economy maps to described economy).

## Six checks (each a construction)

1. **Critical-assumption test.** Rebuild the derivation, simulation, or calibration
   with that one change (patched deposit code or SymPy for analytic results) and report
   in the paper's units. Quote the conclusion sentence moved (moving an unstated
   comparison is `IMMATERIAL`; effects are directional per conclusion — moving in a
   strengthening or already-conceded hedge direction is `IMMATERIAL`). Tolerance for
   "about X": the paper's own range/cited sensitivity table, else last-digit rounding
   (0.2 → 0.15–0.25) or half-step for word fractions ("about two-thirds" → 0.50–0.83);
   no private materiality band. Moves whose sole consequence is crossing a paper's
   "bound" go to check 4 once. Where shipped code diverges from the printed model,
   judge against the printed model, note the shipped-code number, and route the code
   defect to `code-and-data`.
2. **Warrant grading.** Grade on the evidence about the premise, after searching for
   sources that measure the same quantity: `SUPPORTED`, `CONTESTED`, or `CONTRADICTED`
   by what those sources show, citing file and page. With no such source either way,
   grade `UNANCHORED`, or `CONVENIENCE` where the paper itself presents the premise as
   a simplification (cite that page). The paper's wording does not fix the grade,
   because a premise called a simplification can be well evidenced: one the sources
   support is `SUPPORTED` whatever the paper calls it. Contradiction by the paper's own
   tables on the same quantity = `CONTRADICTED`. Save every web source relied on to `work/whimsy/sources/` with URL
   and fetch date (sources the judge cannot re-open do not count); the judge reads
   every quoted sentence in context.
3. **Consistency.** Incompatible premises across two conclusions in the paper — or
   between the paper and an authors' companion paper carried forward together — are
   findings (cite page). For a companion paper's *estimate* used as warrant: consume
   its review verdict if reviewed here, else label "companion estimate, unverified
   here" (can make a premise `CONTESTED`, never `CONTRADICTED`, and cannot size a
   relaxation alone).
4. **Signed exclusions.** Tabulate every exclusion with its sign on the headline.
   Applies **only to formal or worst-case bounds**, not hedged directional or
   order-of-magnitude estimates ("probably at least X") resting on disclosed
   illustrative assumptions (graded via `../../references/claim-grading-cases.md` §2).
   A net bound counting only one-sided forces is *not demonstrated* (not shown false):
   list forces pushing each way and report the supported range over which the figure
   stays on the claimed side so `claims` can test `narrower` vs `not established`
   (crossing one force at a time does not test a net bound). Only write a universal
   directional summary if every row in the signed table agrees.
5. **Built-in check.** Show the identity when a claimed "finding", "evidence", or
   model–data "match" merely restates an input (measure defined through the model,
   category defined by outcome, indexing convention, assumed ratio × assumed base).
   Valid theorems following from stated premises are not `BUILT_IN`; a built-in result
   cannot serve as evidence for its own premise.
6. **Bridge audit.** For every real-world or policy claim, list required bridge
   premises and mark each contained in the model, supported by cited evidence, or
   absent (absent bridge premise = chameleon claim).

**Judge the strongest statement:** a body caveat never rescues an unqualified abstract,
conclusion, or policy section — record where the caveat decays.

## Four separated roles

Run as separate subagents where the harness supports it (else separate clean-read
passes; report which). Never let one role judge its own output.

1. **Inventory:** reads paper and appendix; fills grounding, kind, and conclusion
   columns across every claim-set conclusion (no relaxations, grades, or inherited
   legs from sister reports — cite those as leads).
2. **Attacker:** builds and runs relaxations, proposes warrant grades with saved
   sources, and executes checks 3–6, prioritising abstract and policy claims. Saves
   scripts/logs in `work/scripts/` and `work/logs/` prefixed `wa_`, role records and
   web sources in `work/whimsy/`.
3. **Defender:** tests grounding accuracy, finds best supporting evidence, audits
   relaxations against all five rules of failure 4, checks whether the paper already
   confines the claim, and may build model-consistent/intermediate reconstructions
   (logs enter the record; issues no verdict).
4. **Judge:** rules every row (`WHIMSICAL`, `CRITICAL_WARRANTED`, `INERT`,
   `DISCARDED`, `CONSUMED`, `FRAGILE`, or `UNRESOLVED` naming what would settle a
   missing leg). Never runs new derivations to supply a missing leg; verifies every
   quoted source sentence exists where cited and matches each governing script's stated
   settings against its log. Weighs attacker and defender model builds equally (a
   defender regression checks source meaning — can remove a leg, not supply one;
   unsourced direction arguments carry zero warrant weight). Ruling sub-rules:
   - *Caveats:* a caveat carried everywhere (abstract included) makes the claim
     conditional; `WHIMSICAL` only if used unconditionally elsewhere.
   - *Multiple conclusions per row:* rule each conclusion; row takes the most severe
     outcome, with every per-conclusion outcome logged in `note`.
   - *Out of scope (`DISCARDED`):* value disputes, arithmetic, code defects, and
     table-misreporting are `DISCARDED` with `"routed to: <module/stage>"` in `note`.
   - *Already confirmed elsewhere (`CONSUMED`):* confirmed findings in another module/
     stage (`theory-diagnostics`, `code-and-data`) are `CONSUMED` with `"routed to:
     <module ID>"` in `note` (counted there, not here).
   - *Minimal repair:* for every `WHIMSICAL` row, record the weakest restatement the
     evidence supports.

## Output

In `whimsical-assumptions-diagnostics-REPORT.md`, write each result as a
`### <ID>. <title>` block under `## Findings` (`../../assets/report-template.md`):
the challenge packet is built from those blocks, and a result recorded only in
the ledger below does not reach it.

`analysis/code-and-data/assumption-ledger.csv` (header
`../../assets/assumption-ledger.csv`), one row per premise:

`id | assumption | kind | grounding | conclusions | relaxation | artifact | effect | warrant | warrant_source | ruling | note`

- `kind` ∈ {`stated`, `structural`, `closure`, `exclusion`, `bridge`}
- `effect` ∈ {`SIGN_FLIP`, `MATERIAL`, `IMMATERIAL`, `BUILT_IN`, `NO_COUNTERPART`,
  `THRESHOLD`, `UNTESTED`}; every effect except `UNTESTED` names job-relative log
  paths separated by `;` in `artifact` (settings/scripts/arrows go in `note`)
- `warrant` ∈ {`SUPPORTED`, `CONTESTED`, `CONTRADICTED`, `UNANCHORED`, `CONVENIENCE`};
  every grade except `UNANCHORED` requires `warrant_source`
- `ruling` ∈ {`WHIMSICAL`, `FRAGILE`, `CRITICAL_WARRANTED`, `INERT`, `DISCARDED`,
  `CONSUMED`, `UNRESOLVED`}; `DISCARDED`/`CONSUMED` require `"routed to: …"` in `note`;
  `FRAGILE` requires `effect = THRESHOLD` and an unwarranted grade.

`check_manifest.py` enforces these schema rules.

`analysis/code-and-data/whimsical-assumptions-diagnostics-REPORT.md`: lead with
`WHIMSICAL` rows (premise, conclusion, construction + number, warrant + source,
minimal repair), then `FRAGILE` rows (threshold, guarded conclusion, settling
measurement), then signed-exclusion table and bridge audit, then survivors (`INERT` /
`CRITICAL_WARRANTED`), then coverage (every conclusion and its premises; every
`UNTESTED`/`UNRESOLVED` row with what would settle it). Hand `WHIMSICAL` rows to
`claims` (resting conclusions support only their minimal repair).
