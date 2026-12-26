---
name: paper
description: >-
  First review stage, no code: the paper's version history (what moved between
  drafts and print), the printed-exhibit consistency pass (do the printed cells and figures
  support the prose?), and the research-design critique (identification,
  confounders, controls).
---

# Paper

Reads the paper as an argument before anyone touches deposit code: version history, printed-exhibit consistency, kind of argument, and research-design critique. Saved scripts for arithmetic on printed numbers are allowed so figures trace to logs (`../SKILL.md` Rule 3). Inputs: published article, online appendix, earlier drafts. Outputs: `review/paper-REPORT.md`, `analysis/paper/drift-table.md`, `analysis/paper/robustness-claims.csv`.

## 1. Version history

Record what moved between drafts and print. A change is a **lead, not a motive**: intent requires documentary evidence (correspondence, referee reports, explicit statement).

- **Find versions:** run `pdfinfo` and check title pages for dates/status. Search SSRN, working-paper series, author sites/CVs, RePEc, Scholar, and Wayback, logging every search. Skip only if the packet or operator confirms no other version exists (record one row in the drift table stating why). Do not stop at the newest working paper (often the accepted manuscript).
- **Compare adjacent dated pairs** plus earliest vs published. Pre-analysis plans (PAPs), registries (`../references/methods/olken_2015_preanalysis.md`), and published comments/replies count as dated versions; undisclosed PAP departures are findings (lacking a PAP is not).
- **Write `analysis/paper/drift-table.md`:** per result in each adjacent pair, record before → after (estimate, SE, stars, N, sample, specification, printed pages) and classify as *coefficient moved* (% change), *significance flipped*, *sample/specification changed*, *exhibit deleted/added/demoted*, or *claim reframed* (point → range, harder causal verb, dropped hedge). Mark missing transitions `UNOBSERVABLE` (never "minimal"). With only one version, write one `UNOBSERVABLE` row with `NA` before/after cells plus the search log or skip reason (`NONE_FOUND` belongs to `robustness-claims.csv`, not here).
- **Text layer:** check whether `pdftotext` preserves minus signs; confirm load-bearing signs on page images.
- **Watch for:** deleted adverse checks; weak/null cells called "in line with"; adverse results demoted to the appendix; broken appendix cross-references; decaying checks beside unqualified headlines.
- **Not drift:** defects present in every version (research-design finding); mere rescaling/renaming; changes resting on an unobtained draft (`unverified-here`). Never cite working-paper figures as the published result (Rule 1).

## 2. Printed-exhibit consistency

Walk every headline, mechanism, balance, placebo, and robustness table and figure in the article and appendix, confirming load-bearing signs on page images. Run even if later stages block (Rule 5), and include in the report even when clean. Flag:
- disagreeing columns in one table or opposing sibling tables;
- prose asserting significance, ranges, or robustness that printed cells contradict;
- non-zero ranges formed by averaging opposing columns;
- figures over-read in prose (unequal panel scales, counts used for value claims, unquantified "almost no"/"much smaller") — pass exact sentence and page to `code-and-data`.

**Robustness claims (`analysis/paper/robustness-claims.csv`, template `../assets/robustness-claims.csv`):** test every sentence claiming results are "robust / similar / unchanged / insensitive to X" against *every* outcome in the cited exhibit. Classify each `SUPPORTED`, `QUALIFIED`, `CONTRADICTED`, or `UNRESOLVED` with evidence; if none exist, write one row with `classification = NONE_FOUND`, search stems in `evidence`, and `NA` elsewhere. Pass subset-only blanket claims to `code-and-data` as scope leads. Check the file's lines with `../scripts/check_manifest.py --root <job>` (ignoring battery-manifest failures at this stage).

## 3. Research design

**First, the kind of argument (`### P1. Kind of argument`).** State in 2–3 sentences what the paper claims and offers in support. Classify each headline and supporting claim (`centrality`, `../claims/SKILL.md`) by kind (`causal effect`, `measurement`, `association or prediction`, `description`, `argued interpretation`, `model result`) and what it owes (`../references/design-matrix.md`, "What each kind of claim owes"). Write as `### P1. Kind of argument` with `bears on:`, `evidence:`, and `paper's answer: not applicable — the block classifies the claims and faults none`. Classify claim by claim (never by genre) at the strength of its strongest statement (e.g. "association" in body + "effect" in abstract = causal claim). Later stages may correct a kind by quoting the sentence and running the tests the corrected kind owes (else `INTERIM`).

Then report structural issues only (no typos, style, or code mechanics). Apply the first three bullets to causal claims:
- **Identification:** name the design and core assumptions (`../references/design-matrix.md`), noting which are defended vs assumed. Placebos and balance checks count only if able to detect violations; non-significant imbalance is not confirmation (`../references/claim-grading-cases.md` §5, `../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`).
- **Logic gaps:** check whether the design tests the stated claim or a weaker neighbour; identify major confounders/alternatives from the design and literature (`../references/literature-protocol.md`); flag regressors built from outcome correlates and asymmetric inclusion rules.
- **Outside the author's frame:** step back from the paper's own claims to ask two domain questions: (1) what major external shocks, policy regimes, or secular trends hit the comparison group or background setting during the study period? and (2) does the margin the paper estimates actually answer the broader literature's substantive question, or only a narrower proxy? Record concrete leads for `investigate` (labelling unestimated external shocks as untested alternatives unless documented from primary or literature sources).
- **Controls (Cinelli–Forney–Pearl, `../references/methods/cinelli_forney_pearl_2024_bad_controls.md`):** flag suspect mediators/treatment descendants (over-control), pre-treatment colliders (M-bias), near-instruments (bias amplification), and outcome descendants (selection); pass to `code-and-data` to drop or run Cinelli–Hazlett sensitivity (`../references/designs/ovb-controls.md`).
- **Measurement claims:** note what is directly measured vs proxied, imputed, or carried over; pass to `../modules/measurement-diagnostics/` via `code-and-data`.
- **Argued interpretations:** note cited evidence and any bearing paper exhibits (`../references/claim-grading-cases.md` §3).
- **The paper's own answers:** for every structural issue, search body, footnotes, and appendix for the paper's reply and record it with page (or "none found" with sections read; `not applicable — the finding favours the paper` for favourable findings; `../references/soundness.md`).
- **Theory and hybrid papers:** check whether premises hold and theorems support the abstract; pass proofs/simulations to `../modules/theory-diagnostics/` and load-bearing premises to `../modules/whimsical-assumptions-diagnostics/`.

## Output

- `review/paper-REPORT.md` (`../assets/report-template.md`, findings `P1, P2, …`): `P1` is **Kind of argument** (on older reviews where `P1` is already cited, take the next unused number without renumbering); tag other findings in bold with **Version history**, **Printed-exhibit consistency**, or **Research design**; order most important first across groups (group order breaks ties); note any empty group in one unnumbered line at the top of `## Findings` before the first block.
- `analysis/paper/drift-table.md` and `analysis/paper/robustness-claims.csv`.
- Leads for `code-and-data`, `investigate`, and `claims`.
