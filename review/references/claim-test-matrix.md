# Claim-test matrix

Create one row for every material proposition in the supportable story, as a table
in `review/claims-REPORT.md`.

| Field | Meaning |
|---|---|
| claim_id | Stable identifier |
| proposition | One falsifiable statement |
| role | exposure, mechanism link, timing, magnitude, counterfactual, design validity, measurement, framing |
| empirical/formal evidence | Exact specification and artifact, or theorem/proof locus and construction |
| case evidence | Named case and verified data value, where applicable |
| independent source | Identified work and page/section, or `none found` with the search logged (`literature-protocol.md`) |
| independence | independent, partly independent, dependent, unknown; `not applicable` where no source was found |
| result | supports, contradicts, qualifies, not addressed, blocked |
| effect on story | Exact clause retained, narrowed, replaced, or removed |
| status / defense | the claim-ledger status (settled · INTERIM · provisional · untested · untested-here · unverifiable · unverified-here); material defense and its evidentiary result |

A `measurement` proposition (a quantity had this size or path; an earlier estimate
of it is biased) is tested on its sources, construction, coverage, and alternative
constructions (`../modules/measurement-diagnostics/`, `claim-grading-cases.md` §6),
not on identification, which it does not owe.

The claim ledger has no separate column for the deciding inference level or for
the thresholds of a no-effect claim. Write them at the head of the row's `evidence`
field, before the artifact paths: the level with its diagnostic basis on every row
that rests on a statistical estimate, and $\delta$ and $M$ with their sources on
every no-effect row (`claim-grading-cases.md` §5), so a later stage finds them in
one place.

## Mechanism chains

Integrate with `analysis/claims/chain-map.md` (`chain-map-protocol.md`) rather
than building a redundant parallel chain table. Split `X → A → B → Y` into at
least:

1. `X → A`
2. `A → B`
3. `B → Y`
4. construct correspondence and identifying-margin alignment across the joints
   (citing each joint's `tested` or `descriptive` basis from `chain-map.md`)
5. timing alignment across the chain
6. capacity sufficient for the reported magnitude: whether the measured change in
   the mechanism, at the estimated effect, can produce the claimed change in the
   outcome, in outcome units. A small share of total outcome variance is not
   evidence against an effect (`methods/cohen_1988_effect_sizes.md`); it bears
   only on a claim that `X` accounts for most of the variation in `Y`.

A reduced-form association between `X` and `Y` does not fill the intermediate
rows. Where the paper's inference needs adjacent links to act on the same units
(the transmission test in `chain-map-protocol.md`), a link that holds only on a
different construct, cohort, period, subpopulation, or region than the adjacent
link does not bridge the joint. Where the first link establishes something general
(a mechanism, a method, a bias) that the second applies elsewhere, the links need
not share units, and the questions are carry-over and coverage.

## Driver statements

Scope every driver statement to:

- data version;
- sample;
- outcome;
- transform;
- specification;
- inference method.

“The result is the transform” requires a crossed comparison sufficient to
separate data-version and transform effects.

## Framing comparison

Extract the paper's claim from each relevant location rather than paraphrasing
the paper as one undifferentiated headline. A paper can be careful in the table
note and expansive in the abstract; that difference is part of the result.
