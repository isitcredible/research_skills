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

Works up from surviving estimates to the narrowest story each can carry, tests that story, and writes the initial claim ledger (`analysis/claims/claim-ledger.csv`, the single structured claim record) and `review/claims-REPORT.md`. A coefficient is not a finding: a result can pass every robustness check and still support only a story that cannot be true.

## Step 0: Chain map (bounded subagent first)

Before drafting `claim-ledger.csv`, dispatch a chain-synthesis subagent *(analysis)* in a fresh context (`../references/chain-map-protocol.md`) to write `analysis/claims/chain-map.md` (or `Status: NOT_APPLICABLE — <reason>` where no multi-link chain exists). Log any new alignment run in `battery-manifest.csv` and `results.csv`.

## Build and test the supportable story

Read `chain-map.md`, `results.csv`, and prior stage reports. Screen rows first: rows still marked `invalid` or `unvalidated` are never test outcomes (verified Rule 6 repairs marked `clean` are usable test outcomes and still routed to `challenge` via `variant_of`); `rebuttal` rows answer only the paper's selected estimate (survival never corroborates, failure counts against; check labels, not just the field — a re-run of the selected estimate is a rebuttal however tagged); untested margins become explicit ledger rows; overturned scope assumptions trigger re-checks.

1. **Decompose drivers** (in `claims-REPORT.md`): functional form, sample/scope, between vs within variation, influential units, timing, placebos, construction seams; include `theory-diagnostics` records for theory/hybrid work. Conclusions resting on `WHIMSICAL` premises support only their minimal repair.
2. **State the supportable story** per family: who, exposure, mechanism, when, counterfactual, scope, magnitude in outcome units, design-appropriate significance, and Shapley share of total variance. Never import causal nouns from the abstract; averages do not say who carries them (`../references/methods/gelman_hullman_kennedy_2024_causal_quartets.md`).
3. **Test it (`../references/claim-test-matrix.md`):** printed-exhibit/version leads; mechanism links directly from `chain-map.md` (HTE mechanisms per `../references/methods/fu_slough_2026_hte_mechanisms.md`); design validity; specialist literature (`../references/literature-protocol.md` — independent data/design only); bank-shot/mechanical claims; piranha check (`../references/methods/tosh_etal_2025_piranha.md`); publication-selection filter (`andrews_kasy_2019_publication_bias.md`, `elliott_kudrin_wuthrich_2022_phacking.md`, `simonsohn_simmons_nelson_2020_spec_curve.md`). Label failures verification vs reanalysis.
4. **Self-challenge:** for every headline claim, run one defensible test that could reverse the row (a failing test for a holding row; the authors' strongest spec for a failing row).

## Claim ledger (`analysis/claims/claim-ledger.csv`)

Walk title, abstract, introduction, and conclusion sentence by sentence. Write **one row per distinct load-bearing claim** in `analysis/claims/claim-ledger.csv` (template `../assets/claim-ledger.csv`; do not duplicate the full table inside `claims-REPORT.md`). Restatements share one row with all page locators, strongest wording, and highest centrality. Split a sentence only when it holds at one required inference level and genuinely lacks a valid test at another, or fails on distinct grounds (e.g. error vs reach; two spatial procedures merely disagreeing is not enough to split). No severity here.

**Canonical definitions (bind `claims`, `challenge`, and `verdict`):**
- **`centrality`:** `headline` (title, abstract, stated contribution), `supporting` (result a headline rests on), `peripheral` (untested implication, policy prescription, framing).
- **`holds`:**
  - `holds`: stands as printed; nuances change no conclusion.
  - `narrower`: stands only on a narrower scope, size, precision, population, or sample not stated in the claim, leaving a real supported claim on that margin. Never earn `narrower` merely by adding a contested identifying assumption ("if exclusion holds") to `kernel`.
  - `not established` (never "refuted"): comparison never made; scope unsupported; at-least-as-defensible avoided spec removes it; robustness contradicted by cited cells; magnitude unmeasured or confounded (incl. two-sided unbounded weak-IV or insignificant first stage at deciding level — fails causal sign too, leaving at most reduced form in `kernel`; one-sided bounded excluding zero still supports sign); evidenced confounder removes it; supporting identification case breaks down across independent checks (imbalance, failed discriminating placebos/pre-trends, primary-source institutional contradiction, or `tested` chain-map break — mere untestability in principle with clean checks does not fail a causal claim); or evidence is uninformative.
- **`ground`:** `error` (verified mistake in fact, data, transcription, construction, code, arithmetic, or citation, incl. prose contradicted by exhibits/sources; use `error` when it alone decides the row), `reach` (exceeds design, assumptions, precision, deposit, or interpretive evidence), `none` (iff `holds = holds`).
- **`kernel` / `not_established`:** quotable statements of what survives (or "none") and what the claim asserts beyond it.
- **`status`:** `settled`, `INTERIM` (feasible deposit test unrun), `provisional` (audit-added row awaiting challenge/verdict), `untested` (no valid direct deposit test), `unverifiable` (undeposited), `unverified-here` (unobtainable/waived source — caveat only).
- **Deciding inference level:** name level and diagnostic basis on every empirical/causal row (assignment/shock cluster with CV3/WCR-S or RI; spatial designs: Conley to residual Moran's *I* range when stationary vs Müller–Watson SCPC with data-justified `avc` when persistent — grade on corroborated level noting stricter sensitivity if persistence is ambiguous, `../references/designs/spatial.md`).
- **Strongest defence:** best author case. If testable and unrun → `INTERIM`. Untestable defences shield nothing when resting on undeposited materials, data-contradicted print, or an identifying assumption that is the paper's burden; other print-supported untestable defences only prevent a secondary anomaly alone from forcing `not established`.
- **Sample loss & balance:** attribution lost in some samples is lost there (decide headline on remaining named samples). Reproducibility is not evidence for a claim; never inflate a narrower truth into `not established`.

**Special-case rubrics (`../references/claim-grading-cases.md`):** apply before grading any (1) hedged conjecture, (2) conditional magnitude on disclosed assumption values, (3) argued qualitative historical/policy interpretation, (4) caveat decay between body and abstract/conclusion, or (5) claim of no/negligible effect (equivalence testing).

## Output

Write `analysis/claims/chain-map.md`, `analysis/claims/claim-ledger.csv`, and `review/claims-REPORT.md` (`../assets/report-template.md`, findings `L1, L2, …`, driver decomposition, supportable story, claim-test summary). Run `check_manifest.py --root <job>`. Route new data/stats requests to `code-and-data` and refresh affected rows before synthesis.
