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

**What this does.** This is the review's third stage. It works up from each estimate that survived the earlier stages to the narrowest story that estimate can carry, and then tests that story. It reads the chain map, `analysis/code-and-data/results.csv`, and the earlier stage reports. It writes the driver matrix, the claim ledger (one row per load-bearing claim: how central it is, whether it holds, what survives, what is not established, and the authors' strongest defence), and `review/claims-REPORT.md`. The ledger records what is true; it rates nothing.

A coefficient is not a finding. A result can pass every robustness check and still support only a story that cannot be true.

## Step 0: Chain map (bounded subagent before building the ledger)

The chain map sets the paper's causal chain beside the evidence gathered so far, and says where adjacent links connect and where they diverge.

- **Dispatch it first.** Before drafting `driver-matrix.csv` or `claim-ledger.csv`, dispatch a chain-synthesis subagent *(analysis)*. It works in its own fresh context, within the bounds set by `../references/chain-map-protocol.md`, and writes `analysis/claims/chain-map.md`.
- **Where it does not apply,** it writes a stub instead: `Status: NOT_APPLICABLE — <reason>`.
- **Why a separate agent.** Keeping chain synthesis in its own bounded context stops this stage from being overloaded, while every provisional ledger row can still inherit the cross-link findings, or a verified end-to-end chain, on the first pass.
- **Log its calculations.** Log any new alignment calculation the chain map runs in `analysis/code-and-data/battery-manifest.csv` and `results.csv`, with `patch` and `moments` per Rule 6 (`../SKILL.md`).

## Start from the artifacts

Read `analysis/claims/chain-map.md`, `analysis/code-and-data/results.csv`, and `review/code-and-data-REPORT.md`. Work from the files, never from a remembered coefficient. Screen every row:

- **`validity` not `clean`.** The row is evidence of a pathology: the procedure is uninformative here. It is never a test outcome, so it neither counts against the claim nor rescues it. Rows marked `unvalidated` cannot carry a verdict yet.
- **`row_role = rebuttal`.** The row answers the paper's own selected number, not the test the design requires. If it holds, it cannot settle the claim; if it fails, it counts against. Check the labels, not just the field: a re-run of the selected estimate is a rebuttal however it is tagged.
- **Untested margins.** A margin whose only direct tests are invalid or unrun is a ledger row ("not testable under this design"), never a silent pass.
- **Scope assumptions.** Scope assumptions in earlier reports carry into every row that relies on them. If one was overturned, re-derive or flag what depended on it.

## The work

1. **Decompose what drives the estimate** in `analysis/claims/driver-matrix.csv` (template `../assets/driver-matrix.csv`). The drivers to separate are functional form, sample and scope, between versus within variation, influential observations, timing, placebos, and construction seams.
   - For pure theory, use the attacker–defender–judge record from `theory-diagnostics`. Hybrid papers need both.
   - A conclusion resting on a `WHIMSICAL` premise (one flagged in `assumption-ledger.csv`) supports only that ledger's minimal repair.
2. **State the supportable story.** Say:
   - who, what exposure, what mechanism, and when;
   - how big: in outcome units, plus the three dimensions of magnitude, significance, and Shapley/LMG share of the outcome's TOTAL variance (never of R² or explained variance);
   - against what counterfactual, and over what scope.

   Then:
   - Do not import the abstract's causal nouns where the estimate supports only a contrast.
   - An average effect does not say who carries it (`../references/methods/gelman_hullman_kennedy_2024_causal_quartets.md`).
   - A hypothesis never stated precisely enough to fail was never tested.
3. **Test it** (`../references/claim-test-matrix.md`) against:
   - the printed-exhibit contradictions and version-history leads from `paper`;
   - each mechanism link: its existence, direction, timing, and magnitude.
     - Integrate `analysis/claims/chain-map.md` directly rather than rebuilding a parallel mechanism table. Use its construct correspondence, its source-accounting alignment, its `tested` versus `descriptive` joints (a joint backed by a direct test, or one resting on description alone), and its identifying-margin checks. Check the load-bearing cases in the data.
     - A mechanism read off effect heterogeneity needs its two exclusion assumptions named, and an outcome that is not a non-affine transform of the theory's construct. Absent heterogeneity rules out no channel (`../references/methods/fu_slough_2026_hte_mechanisms.md`).
   - design validity: identifying variation, isolation, measurement, and power;
   - **the specialist literature, where reading the works is the check** (`../references/literature-protocol.md`). Another paper drawing on the same sources is context, not corroboration;
   - claims that reach the conclusion by a bank shot, or that label a mechanical consequence as a finding;
   - the **piranha check**: a large general claim about a heavily studied outcome competes with every other large claim (`../references/methods/tosh_etal_2025_piranha.md`);
   - the **selection filter**: published estimates are selected on significance, and a headline just above the threshold is where selection operates (`andrews_kasy_2019_publication_bias.md`, `elliott_kudrin_wuthrich_2022_phacking.md`, `simonsohn_simmons_nelson_2020_spec_curve.md` in `../references/methods/`).

   Label each failure as verification or reanalysis.
4. **Try to overturn your own verdict**, in whichever direction it runs. For each headline claim, run one defensible challenge that could reverse the row, and record the result:
   - where the row says the claim holds, a test the claim could fail;
   - where the row says it fails, the authors' strongest specification.

## The claim ledger

Walk the title, abstract, introduction, and conclusion sentence by sentence, to ensure coverage. Write **one row per distinct load-bearing claim** in `review/claims-REPORT.md` and `analysis/claims/claim-ledger.csv` (template `../assets/claim-ledger.csv`). The columns are:

`claim_id | claim (verbatim) | page | centrality | holds | ground | kernel | not_established | strongest_defence | defence_tested | status | evidence`

**One claim, one row.**
- Restatements of the same claim across the title, abstract, introduction, and conclusion share one row. Quote the strongest wording, take the highest centrality, and list every page locator (`pp. 1, 4, 22`).
- Split one sentence into several rows only when its claim holds at one required inference level and genuinely lacks a valid test at another, or when it makes two claims that fail on different grounds (a magnitude that rests on a verified error, and a causal attribution that goes beyond the design). Two spatial procedures merely disagreeing is not enough. Each row quotes the sentence.
- The ledger carries no severity.

The columns and rules for each row:

- **`centrality`**: how central the claim is, read from the print. One of:
  - `headline`: the title, the abstract, or a finding that the introduction or conclusion states as the paper's contribution;
  - `supporting`: a result a headline rests on (an estimate, test, robustness check, replication, or mechanism claim in the results);
  - `peripheral`: an implication, policy prescription, interpretation, or framing that the paper does not test.
- **`holds`**: whether the claim stands. One of:
  - `holds`: the claim stands as printed. Any gap is a matter of disclosure, or a nuance that changes no reader's conclusion.
  - `narrower`: the point stands only in a narrower scope, size, precision, population, or sample than printed, where the claim as stated does not carry that qualifier.
    - Narrowing must leave a supported substantive claim on that narrower margin.
    - A causal or identification claim is never kept at `narrower` merely by adding a contested identifying assumption ("if exclusion holds", "conditional on parallel trends") into `kernel`.
    - Disclosed illustrative parameter assumptions and qualitative historical interpretations follow `../references/claim-grading-cases.md` §2–§3.
  - `not established`: the point is not established by its evidence. Never write "refuted". A row is `not established` when any of these is true:
    - the comparison was never made;
    - the claimed scope has no evidence;
    - an avoided specification that is at least as defensible removes it;
    - a stated robustness claim is contradicted by the cited cells;
    - magnitude cannot be separated from a mechanical or confounded channel, or is unmeasured (an unbounded weak-IV-robust set, or no significant first stage at the deciding inference level). When the robust set is unbounded on both sides, or the first stage is insignificant at that level, causal sign is `not established` too, leaving at most the reduced-form association in `kernel`. A one-sided bounded set that excludes zero still supports sign;
    - a plausible, evidenced confounder removes a causal claim;
    - the paper's supporting case for its identifying assumption breaks down across independent checks. Examples are substantive covariate imbalance after controls, failed discriminating placebos or pre-trends, a primary source contradicting the stated institutional mechanism, or a `tested` chain-map break across links. Mere untestability in principle, when the design checks are clean, does not make a causal claim `not established`;
    - the evidence is uninformative.
- **`ground`**: separates verified errors from limits of reach. One of:
  - `error`: a verified error of fact, data, transcription, construction, code, arithmetic, or citation. This includes prose contradicted by the paper's own tables, data, or cited sources.
  - `reach`: the claim reaches beyond what the design, assumptions, precision, deposit, or interpretive evidence can establish.
  - `none`: required if and only if `holds = holds`.

  Where both an error and a reach limit decide a row, record `error` if the error alone would fail or narrow the row, and note both in `not_established`.
- **`kernel`** and **`not_established`**. The `kernel` is what the evidence does support; for a `not established` row, it is the weaker statement that survives, or "none". The `not_established` field is what the claim asserts beyond the kernel. Write both so that a reader can quote them.
- **`status`**: one of:
  - `settled`;
  - `INTERIM`: a decisive test feasible *with the deposit* is unrun, in either direction;
  - `provisional`: a newly drafted audit re-entry row awaiting challenge and verdict re-run (never valid in a finalized `COMPLETE` handoff);
  - `untested`: no valid direct test exists with the deposit (including where the design rules the test out or a new experiment would be required). With `holds = not established`, say so in `not_established`;
  - `unverifiable`: the authors never deposited the materials;
  - `unverified-here`: a cited source is unobtainable (or waived by the operator). This is a caveat on the review, never a finding.
- **Deciding inference level.** On every empirical or causal row, and in the verdict's Estimator table, name the deciding inference level and its diagnostic basis. It is:
  - the assignment or shock-variation cluster level, with CV3/WCR-S for few clusters, or randomization inference for few treated clusters or shocks;
  - for spatially exposed designs (`../references/designs/spatial.md`):
    - Conley out to the correlation range flagged by residual Moran's *I* (or county/region clustering), when spatial-persistence diagnostics support stationary residuals;
    - Müller–Watson SCPC at a stated, data-justified `avc` bound, only when spatial-persistence diagnostics establish non-stationary or spatially persistent residuals;
    - where the persistence diagnostics are underpowered or ambiguous, grade on the corroborated level and record the sensitivity at the stricter level in `not_established`.
- **Strongest defence**: the best case the authors could make.
  - If it is testable but unrun, the row is `INTERIM`, in either direction.
  - An untestable defence shields nothing when it rests on undeposited materials, on a printed statement that the deposited data contradict, or on an identifying assumption (exclusion, parallel trends, no confounding) that is the paper's burden to support.
  - Any other untestable defence, supported by the print, that accounts for a secondary anomaly or diagnostic gap is recorded beside the row. It keeps that anomaly alone from pushing the row to `not established`.
  - A tested defence that fails is recorded as failed.
- **An attribution lost in some samples is lost there.** Claims resting on those samples are `not established` for that attribution, even where other samples carry the headline. Decide the headline on the remaining samples, and name them.
- **Guard both directions.** Reproducibility, transparency, and good faith are not evidence for a claim. Equally, do not inflate a narrower-but-true claim into `not established`.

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

The stage writes:
- `analysis/claims/chain-map.md` (or its `NOT_APPLICABLE` stub);
- `analysis/claims/driver-matrix.csv`;
- `analysis/claims/claim-ledger.csv`;
- `review/claims-REPORT.md`, from `../assets/report-template.md`. In order, it holds: findings `L1, L2, …`; the supportable story for each result family; the claim ledger table, with `Centrality`, `Holds`, and `Ground` columns (later tools read them); and the claim-test matrix.

After writing the claims files, run `python3 <review skill>/scripts/check_manifest.py --root <job>`. It confirms that `chain-map.md`, `claim-ledger.csv`, and any chain-alignment rows in the manifest pass.

New data anomalies or statistical requests go back to `code-and-data`. Once its corrections land, refresh `chain-map.md` and the affected rows before synthesis.
