---
name: claims
description: >-
  Third review stage: work up from the surviving estimates to the narrowest story
  each can carry, test that story, and build the claim ledger — one row per
  load-bearing claim recording how central it is, whether it holds, what survives
  and what is not established, and the strongest defence. The ledger records what is
  true; it rates nothing.
---

# Claims

A coefficient is not a finding. Work up from each surviving estimate to the story it
can genuinely carry, then test the story — a result can pass every robustness check
and still support only a story that cannot be true.

## Step 0: Chain map (bounded subagent before building the ledger)

Before drafting `driver-matrix.csv` or `claim-ledger.csv`, dispatch a bounded
chain-synthesis subagent *(analysis)* in its own fresh context following
`../references/chain-map-protocol.md` to write `analysis/claims/chain-map.md`
(or a `Status: NOT_APPLICABLE — <reason>` stub where inapplicable). Keeping
chain synthesis in its own bounded context avoids overloading this stage while
letting every provisional ledger row inherit cross-link findings — or a verified
end-to-end chain — on the first pass. Log any new alignment calculation the chain
map runs in `analysis/code-and-data/battery-manifest.csv` and `results.csv`
(with `patch` and `moments` per Rule 6).

## Start from the artifacts

Read `analysis/claims/chain-map.md`, `analysis/code-and-data/results.csv`, and
`review/code-and-data-REPORT.md` — the files, never a remembered coefficient.
Screen every row:

- `validity` not `clean` → pathology evidence that the procedure is uninformative
  here, never a test outcome (neither counts against the claim nor rescues it).
  `unvalidated` rows cannot carry a verdict yet.
- `row_role = rebuttal` → answers the paper's own selected number, not the test the
  design requires; if it holds it cannot settle the claim, and if it fails it counts
  against. Check the labels, not just the field: a re-run of the selected estimate is
  a rebuttal however it is tagged.
- A margin whose only direct tests are invalid or unrun is a ledger row ("not testable
  under this design"), never a silent pass.
- Scope assumptions in earlier reports carry into every row that relies on them; if
  one was overturned, re-derive or flag what depended on it.

## The work

1. **Decompose what drives the estimate** — functional form, sample and scope, between
   vs within variation, influential observations, timing, placebos, construction
   seams — in `analysis/claims/driver-matrix.csv` (template
   `../assets/driver-matrix.csv`). Pure theory: use the attacker–defender–judge record
   from `theory-diagnostics`; hybrids need both. A conclusion resting on a `WHIMSICAL`
   premise (`assumption-ledger.csv`) supports only the ledger's minimal repair.
2. **State the supportable story** — who, what exposure, what mechanism, when, how big
   (outcome units plus the three dimensions: magnitude, significance, and Shapley/LMG
   share of the outcome's TOTAL variance, never of R² or explained variance), against
   what counterfactual, over what scope. Do not import the abstract's causal nouns
   where the estimate supports only a contrast. An average effect does not say who
   carries it (`../references/methods/gelman_hullman_kennedy_2024_causal_quartets.md`).
   A hypothesis never stated precisely enough to fail was never tested.
3. **Test it** (`../references/claim-test-matrix.md`):
   - printed-exhibit contradictions and version-history leads from `paper`;
   - each mechanism link — existence, direction, timing, magnitude — integrating
     `analysis/claims/chain-map.md` directly (construct correspondence, source-accounting
     alignment, `tested` vs `descriptive` joints, and identifying-margin checks) rather
     than rebuilding a parallel mechanism table, with load-bearing cases checked in the
     data; a mechanism read off effect heterogeneity needs its two exclusion assumptions
     named and an outcome that is not a non-affine transform of the theory's construct,
     and absent heterogeneity rules out no channel
     (`../references/methods/fu_slough_2026_hte_mechanisms.md`);
   - design validity: identifying variation, isolation, measurement, power;
   - **the specialist literature — reading the works is the check**
     (`../references/literature-protocol.md`); another paper drawing on the same
     sources is context, not corroboration;
   - claims reaching the conclusion by a bank shot, or labelling a mechanical
     consequence as a finding;
   - the **piranha check**: a large general claim about a heavily studied outcome
     competes with every other large claim
     (`../references/methods/tosh_etal_2025_piranha.md`);
   - the **selection filter**: published estimates are selected on significance, and
     a headline just above the threshold is where selection operates
     (`andrews_kasy_2019_publication_bias.md`, `elliott_kudrin_wuthrich_2022_phacking.md`,
     `simonsohn_simmons_nelson_2020_spec_curve.md` in `../references/methods/`).
   Label each failure verification or reanalysis.
4. **Try to overturn your own verdict**, in whichever direction it runs: for each
   headline claim, run one defensible challenge that could reverse the row — a test
   the claim could fail where the row says it holds, or the authors' strongest
   specification where the row says it fails — and record the result.

## The claim ledger

Walk the title, abstract, introduction, and conclusion sentence by sentence to ensure
coverage, and write **one row per distinct load-bearing claim** in
`review/claims-REPORT.md` and `analysis/claims/claim-ledger.csv` (template
`../assets/claim-ledger.csv`):

`claim_id | claim (verbatim) | page | centrality | holds | ground | kernel | not_established | strongest_defence | defence_tested | status | evidence`

Restatements of the same claim across title, abstract, introduction, and conclusion
share one row: quote the strongest wording, take the highest centrality, and list
every page locator (`pp. 1, 4, 22`). Split one sentence into several rows only when
its claim holds at one required inference level and genuinely lacks a valid test at
another (not merely because two spatial procedures disagree); each row quotes the
sentence. The ledger carries no severity.

- **`centrality`** — read from the print:
  - `headline` — the title, abstract, or a finding the introduction or conclusion
    states as the paper's contribution;
  - `supporting` — a result a headline rests on (estimate, test, robustness check,
    replication, or mechanism claim in the results);
  - `peripheral` — an implication, policy prescription, interpretation, or framing
    the paper does not test.
- **`holds`** — one of:
  - `holds` — the claim stands as printed; any gap is disclosure or a nuance that
    changes no reader's conclusion;
  - `narrower` — the point stands only in a narrower scope, size, precision,
    population, or sample than printed, where the claim as stated does not carry that
    qualifier. Narrowing must leave a supported substantive claim on that narrower
    margin; a causal or identification claim is never kept at `narrower` merely by
    adding a contested identifying assumption ("if exclusion holds", "conditional on
    parallel trends") into `kernel` (disclosed illustrative parameter assumptions and
    qualitative historical interpretations follow `../references/claim-grading-cases.md`
    §2–§3);
  - `not established` — the point is not established by its evidence: the comparison
    was never made; the claimed scope has no evidence; an avoided specification at
    least as defensible removes it; a stated robustness claim is contradicted by cited
    cells; magnitude cannot be separated from a mechanical or confounded channel, or
    is unmeasured (unbounded weak-IV-robust set, or no significant first stage at the
    deciding inference level — when the robust set is unbounded on both sides or the
    first stage is insignificant at that level, causal sign is `not established` too,
    leaving at most the reduced-form association in `kernel`; a one-sided bounded set
    excluding zero still supports sign); a plausible, evidenced confounder removes a
    causal claim; the paper's supporting case for its identifying assumption breaks
    down across independent checks (e.g. substantive post-control covariate imbalance,
    failed discriminating placebos or pre-trends, primary-source contradiction of the
    stated institutional mechanism, or a `tested` chain-map break across links — mere
    untestability in principle, when design checks are clean, does not make a causal
    claim `not established`); or the evidence is uninformative. Never write "refuted".
- **`ground`** — separates verified errors from limits of reach:
  - `error` — a verified error of fact, data, transcription, construction, code,
    arithmetic, or citation (including prose contradicted by the paper's own tables,
    data, or cited sources);
  - `reach` — the claim reaches beyond what the design, assumptions, precision,
    deposit, or interpretive evidence can establish;
  - `none` — required iff `holds = holds`. Where both an error and a reach limit
    decide a row, record `error` if the error alone would fail or narrow the row, and
    note both in `not_established`.
- **`kernel`** — what the evidence does support (for `not established`, the weaker
  statement that survives, or "none"). **`not_established`** — what the claim asserts
  beyond the kernel. Write both so a reader can quote them.
- **`status`** — `settled`, `INTERIM` (a feasible decisive test is unrun, in either
  direction), `untested` (no valid direct test exists), `unverifiable` (authors never
  deposited materials), or `unverified-here` (cited source unobtainable — caveat on the
  review, never a finding).
- **Deciding inference level** — name the deciding inference level and its diagnostic
  basis on every empirical or causal row (and in the verdict's Estimator table):
  assignment or shock-variation cluster level (with CV3/WCR-S for few clusters, or
  randomization inference for few treated clusters or shocks); for spatially exposed
  designs, Conley out to the correlation range flagged by residual Moran's *I* (or
  county/region clustering) when spatial-persistence diagnostics support stationary
  residuals, and Müller–Watson SCPC at a stated, data-justified `avc` bound only when
  spatial-persistence diagnostics establish non-stationary or spatially persistent
  residuals (`../references/designs/spatial.md`). Where persistence diagnostics are
  underpowered or ambiguous, grade on the corroborated level and record sensitivity at
  the stricter level in `not_established`.
- **Strongest defence** — the best case the authors could make. Testable but unrun →
  row is `INTERIM`, in either direction. An untestable defence shields nothing when it
  rests on undeposited materials, a printed statement the deposited data contradict,
  or an identifying assumption (exclusion, parallel trends, no confounding) that is
  the paper's burden to support. Any other untestable defence supported by print that
  accounts for a secondary anomaly or diagnostic gap is recorded beside the row and
  keeps that anomaly alone from pushing the row to `not established`. A tested defence
  that fails is recorded as failed.
- **An attribution lost in some samples is lost there.** Claims resting on those
  samples are `not established` for that attribution even where other samples carry
  the headline; decide the headline on the remaining samples and name them.
- **Guard both directions.** Reproducibility, transparency, and good faith are not
  evidence for a claim; equally, do not inflate a narrower-but-true claim into
  `not established`.

### Special-case grading rubrics

Whenever a claim matches one of these five patterns, open
`../references/claim-grading-cases.md` and apply its section before grading the row:

| Claim pattern | Open `../references/claim-grading-cases.md` |
|---|---|
| Hedged conjecture or speculation not used elsewhere as a finding | §1 Hedged conjecture |
| Hedged magnitude conditional on disclosed illustrative assumption values | §2 Conditional magnitude on a disclosed assumption |
| Qualitative historical interpretation or policy counterfactual without an identifying design | §3 Argued qualitative interpretation or policy counterfactual |
| Scope limit, sample restriction, or assumption stated in the body but dropped in the abstract or conclusion | §4 Caveat decay across abstract, conclusion, and body |
| Effect claimed absent, negligible, one-sided absent, confined to a subset/period, or unqualified non-rejection in abstract/intro/conclusion | §5 Claims of no effect (equivalence claims) (`../references/methods/fitzgerald_2026_equivalence_testing.md`) |

## Output

`analysis/claims/chain-map.md` (or its `NOT_APPLICABLE` stub),
`analysis/claims/driver-matrix.csv`, `analysis/claims/claim-ledger.csv`, and
`review/claims-REPORT.md` from `../assets/report-template.md`: findings `L1, L2, …`,
then the supportable story per result family, the claim ledger table (with
`Centrality`, `Holds`, and `Ground` columns — later tools read them), and the
claim-test matrix. Run `python3 <review skill>/scripts/check_manifest.py --root <job>`
after writing the claims artifacts to confirm `chain-map.md`, `claim-ledger.csv`, and
any chain-alignment manifest rows pass. New data anomalies or statistical requests go
back to `code-and-data`; once its corrections land, refresh `chain-map.md` and the
affected rows before synthesis.
