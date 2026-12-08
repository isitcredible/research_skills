---
name: review
description: >-
  Review and replication of an academic paper. Reads the paper and its
  version history, audits the code against the text, executes the replication
  package, audits how the data were built, challenges every finding in a fresh
  context, and records what the evidence establishes claim by claim. Use when asked
  to review a paper, audit a draft, or start a replication.
metadata:
  version: "0.9.9"
---

# Review

Establish what the paper's evidence supports. The strongest form the critique takes
is *"the data and analysis do not provide good evidence for the claim"* — assert the
evidential gap, never the opposite claim; asserting the negation is the same
overclaim the review exists to catch. A full investigation that finds no fault is a
valid outcome, reported as survival.

The review records what the evidence supports; it rates nothing. Each claim is recorded as
holding, holding only in narrower form, or not established, with what survives. How
much a finding matters to a reader is decided when the digest is written.

**Coordinator setup and dispatch:** before starting a run — and for update checks,
intake, full stage dispatch, stage reports, `PROGRESS.md`, execution discipline, and
*Agents and cost* — read `references/coordinator-protocol.md`.

## Rules that bind every stage

1. **The printed article is the record.** Check every PDF's title page (journal
   volume/DOI = published; series name + number = working paper; "Online Appendix" =
   OA). Every claim and number resolves to the published article and appendix,
   never to a working paper's values.
2. **Coverage is a list, not an impression.** The formula map, ledgers, manifest, and
   claim ledger are the record of what was checked. "I looked carefully" is not.
3. **Every reported number traces to a saved script and its log** in the job tree,
   and each script is re-run clean before its number is cited.
4. **Every number, quote, and page attributed to the paper is pinned to the printed
   cell or page** (`Table 3 col 2, p. 2246`) and checked against the page image —
   never against the package's output, a draft, or memory.
   A quote keeps its qualifying clause ("In our model", "of final goods"); dropping
   one attacks a claim the paper does not make. Numbers compared as like for like
   share specification, sample, and clustering level; a comparison across them says
   what differs and draws no conclusion that needs them to match.
5. **A blocked stage still reads the print.** A result that cannot be re-estimated
   still has its printed cells checked; a printed null under the paper's preferred
   estimator is a finding that needs no code.
6. **A calculation the review builds itself is unvalidated until checked** — a
   corrected variant, a new control, a split, a recode, a resample. Where code
   ships, build it as a copy of the shipped code with only the defective lines
   changed (re-deriving from raw inputs silently drops the shipped sample rules).
   A defect in shipped data is repaired the same way: copy the shipped tree, change
   only the defective cells, run the shipped code unmodified, and save the data diff
   as the variant's patch.
   Always save a moments file (mean, sd, min, max, N of the corrected object and
   the outcome, before and after) as JSON in the layout of `assets/moments.json`:
   `check_manifest.py` reads `baseline` and `variant` `outcome_mean` and
   `outcome_sd` to flag a variant that moves the outcome implausibly far. List every
   result family that uses it when it is shared (its `consumers:` line; see
   `code-and-data/SKILL.md`).
   A repair made only to get the authors' code to run is held to the same rule: run
   the unmodified code first and diff every output it produces; a repair that moves
   a number beyond the reproduction tolerance, or off the printed cell where the
   unmodified code cannot run, is a variant, never the deposit's result. The fast
   copy `code-and-data` builds (`work/pkg_fast/`, `references/fast-execution.md`) is
   exempt: it replaces the shipped code once it reproduces the printed results or the
   deposit's shipped outputs, and the unmodified package is run only for an exhibit
   the fast copy fails to reproduce.
7. **Status words mean what they say.** `COMPLETE` = every applicable check ran and
   its output was inspected. `INTERIM` = required work the review can still do is
   unfinished (name it) — including a stage the harness cannot spawn and a source
   awaiting the operator's access. Work whose materials the authors never deposited
   is recorded *unverifiable as published*, a finding, not left `INTERIM`. A cited
   source still unobtainable after every acquisition tier, operator access
   included, is recorded `unverified-here` — a limit on the review, not a finding
   against the paper.
   `BLOCKED` = nothing can be anchored (give the exact evidence). Status rolls up:
   one `INTERIM` check makes its stage `INTERIM`, and one `INTERIM` stage report or
   claim-ledger row makes the run `INTERIM`.
8. **A test counted for or against the paper must be able to count.** Evidence for
   the paper meets the same bar as evidence against it: a test that could not fail
   supports nothing, and strength or precision is stated at the inference level the
   design's literature requires, naming that level. A mismatch between print, prose,
   and code needs no power or specification check; check it against the paper's own
   disclosures and errata, and run its effect on the printed cell before counting it
   against a claim (where the code runs). Record three checks beside every test:
   - **Power, equivalence, and uncertainty scope.** Simulate power against the
     paper's own estimate where no formula exists; a low-power or degenerate test
     says nothing by not rejecting. A null, ours or the paper's, rules out only
     values outside its equivalence interval (the 90 per cent CI for a 5 per cent
     test, at the design's inference level and method), never an MDE range, and
     shows negligibility only inside a pre-results, break-even, or external
     threshold (`references/methods/fitzgerald_2026_equivalence_testing.md`,
     `references/claim-grading-cases.md`); otherwise state the outer bound in
     outcome units. An unbounded weak-identification-robust set measures no
     magnitude — and when unbounded on both sides (or with an insignificant first
     stage at the deciding inference level), it establishes no causal sign either,
     leaving at most the reduced-form association: state what the data cannot say
     with its numbers, never a double negative or "not refuted". This governs tests
     of a claim, not corrections of the paper's own estimate (its own estimand under
     required inference, its printed method as written, or a repair of a code or
     transcription bug leaving its stated sample, controls, and estimand unchanged), which keep only the
     support the corrected estimate gives regardless of power. Quantify inference
     charges with the re-estimated SE ratio and whether significance flips (never
     from code alone; without deposited data, state the design error and cluster
     count from print, giving a design effect only at a stated intra-cluster
     correlation, labelled unquantified). A tight SE covers sampling error only:
     where measurement or specification error dominates, name what the interval
     leaves out.
   - **The specification the design's literature requires.** For example, a
     shift-share shock leave-out keeps the recomputed exposure-sum control (with
     complete shares, the dropped shock's share; `modules/shift-share-diagnostics/SKILL.md`).
     A mis-specified test is the review's error, whatever it returns; depart from
     convention only when a construction shows its premise fails here, reporting the
     conventional version beside it.
   - **What the paper already did.** Engage stated and justified choices on their
     terms (rebut the check, or show the alternative at least as defensible); never
     count one as an omission. A printed test is evidence once reproduced; an
     unrunnable one is unverified but still read on its printed terms; one that does
     not reproduce or whose code contradicts the text is itself a finding.
9. **Few clusters or few shocks: jackknife first, WCR-S leads, randomization for
   shift-share.** The wild cluster bootstrap is not the default answer to few
   clusters, and plain `boottest` (WCR-C) is never cited alone. When G* is small,
   lead with CV3 (re-fitting every control and non-cluster FE inside each leave-out,
   never partialled out once on the full sample). Restricted wild bootstrap is
   second, led by WCR-S (`boottest …, jk noci` at zero followed immediately by
   `assert !missing(r(p))`; R/Python `bootstrap_type = "31"`), with WCR-C always run
   and reported beside it; invert non-zero nulls and Anderson–Rubin sets over a grid
   on the transformed outcome, and cite every bootstrap with its variant. Few
   treated clusters or few effective shocks go to randomization inference;
   shift-share designs use delete-one-shock CV3 and report placebo-shock rejection
   rates beside the randomization *p* before any unit-level *p* counts. Full flags,
   packaged-command traps, and recipes live in `modules/small-n-diagnostics/SKILL.md`,
   `modules/shift-share-diagnostics/SKILL.md`, `references/construction-validity.md`,
   and `references/designs/few-clusters.md`. `scripts/check_inference.py` must pass.
10. **Name the substance, never a bare locator or ID.** Every report, `SYNTHESIS.md`,
    and message to the operator is written for a reader who does not hold the paper's
    table of contents, the stage reports, the cribs, or this skill's section numbers in
    memory. Name what you are referring to in words — "the wage simulation (Section 3.6,
    p. 48)", "the microcredit application (Section 7.3, p. 35)" — never a bare section
    number ("§7.3", "the §3.6 results", "matches §3.4"), a review-internal section
    ("Stage 1 §2", "CALIBRATION §4a", "crib §2"), or a bare claim or finding ID
    ("CL08", "C14") as a noun. A section number, page, or ID may follow in parentheses
    as a locator after the thing has been named, never stand in for it.

## Job tree

```
<job>/
├── 00_INTAKE.md · AGENTS.md · PROGRESS.md · packet files · original archives ·
│                  inference-superseded.csv (only where scripts are declared superseded)
├── review/            paper-REPORT.md · code-and-data-REPORT.md · claims-REPORT.md · challenge-REPORT.md ·
│   │                  deposit-inventory.json
│   └── extracts/      pdftotext dumps of the packet and of every quoted source
├── analysis/
│   ├── paper/         drift-table.md · robustness-claims.csv
│   ├── code-and-data/ formula-map.csv · feasibility-matrix.csv · construction-ledger.md ·
│   │                  battery-manifest.csv · results.csv · source-coverage.csv ·
│   │                  data-findings.csv · module-walk.md · <module>-REPORT.md
│   └── claims/        chain-map.md · driver-matrix.csv · claim-ledger.csv
├── work/              pkg/ (working copy of the deposit) · pkg_fast/ (the fast copy the review runs) · scripts/ ·
│                      logs/ · results/ · challenge/
└── SYNTHESIS.md       the verdict stage's deliverable (ISSUES.md + DIGEST.html land here later)
```

`04_replication_*/`, `lit/`, and external primary-source collections stay untouched
(copy small external sources into `lit/` with origins logged in `lit/ACQUISITION.md`;
read large external archives in place). Repairs and re-runs happen in `work/pkg/`
with diffs saved, the fast copy in `work/pkg_fast/`, and every derived output as a
new file under `work/` — never `/tmp`, never passing an output path equal to an input
path, and never running in-place transforms on deposit or source files.
`scripts/check_inference.py` skips `work/pkg/` as the authors' code, so review-added
bootstraps run from `work/scripts/`.

## Stages

Run in order; applicability is per result family (`NOT_APPLICABLE` with a reason).
Full dispatch, handoff, `PROGRESS.md`, and *Agents and cost* rules:
`references/coordinator-protocol.md`.

1. **`paper/`** *(analysis)* — version history, printed-exhibit consistency, and
   research-design critique (`paper/SKILL.md`).
2. **`code-and-data/`** *(analysis, plus fired modules)* — code vs text (formula
   map), fast execution and anchor reproduction, data audit, and fragility battery
   with diagnostic modules (`code-and-data/SKILL.md`).
3. **`claims/`** *(analysis)* — bounded chain-map subagent (`references/chain-map-protocol.md`),
   driver matrix, and provisional claim ledger (`claims/SKILL.md`).
4. **`challenge/`** *(verdict)* — fresh-context two-sided rebuild from pristine
   deposit via `scripts/build_challenge_packet.py`, with mechanical re-run checks
   (`challenge/SKILL.md`).
5. **`verdict/`** *(verdict)* — single fresh agent writes `SYNTHESIS.md` and writes
   final grades back to `analysis/claims/claim-ledger.csv` (`verdict/SKILL.md`).

Stage reports use `assets/report-template.md` (challenge uses its own format).
Worked examples of the procedures: `references/worked-cases.md`. Methods notes:
`references/methods/`.
