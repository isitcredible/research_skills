---
name: paper
description: >-
  First review stage, no code: the paper's version history (what moved between
  drafts and print), the printed-exhibit consistency pass (do the printed cells and figures
  support the prose?), and the research-design critique (identification,
  confounders, controls).
---

# Paper

Reads the paper as an argument before anyone touches deposit code (saved scripts for arithmetic on printed numbers are allowed so reported figures trace to logs). Uses the published article, online appendix, and earlier drafts to write `review/paper-REPORT.md`, `analysis/paper/drift-table.md`, and `analysis/paper/robustness-claims.csv`.

## 1. Version history

Record what moved between drafts and print. A change is a **lead, not a motive** — intent requires documentary evidence (correspondence, referee reports, or an explicit statement).

- **Find versions.** Run `pdfinfo` and check title pages for dates and status. Search SSRN, working-paper series, author sites/CVs, RePEc, Scholar, and Wayback, and log searches (skip if the packet or operator establishes no other version exists). Do not stop at the newest working paper — it is often the accepted manuscript.
- **Compare adjacent dated pairs**, plus earliest vs published. Pre-analysis plans, registries (`../references/methods/olken_2015_preanalysis.md`), and published comments/replies count as dated versions; undisclosed departures from a PAP are findings (lacking a PAP is not).
- **Write `analysis/paper/drift-table.md`:** for each result in an adjacent pair, record before → after (estimate, SE, stars, N, sample, specification, printed pages) and classify as *coefficient moved* (% change), *significance flipped*, *sample/specification changed*, *exhibit deleted/added/demoted*, or *claim reframed*. Mark missing transitions `UNOBSERVABLE` (never "minimal"); if only one version exists, record one `UNOBSERVABLE` row plus the search log. Check whether `pdftotext` preserves minus signs and confirm load-bearing signs on page images.
- **Watch for:** deleted adverse checks, weak/null cells called "in line with", adverse results demoted to the appendix, broken appendix cross-references, and checks decaying toward null while headlines stay unqualified.
- **Not drift:** defects present in every version (research design), mere rescaling/renaming, or missing drafts not on disk (`unverified-here`). Never cite working-paper figures as the paper's published result.

## 2. Printed-exhibit consistency

Walk every headline, mechanism, balance, placebo, and robustness table and figure in the article and appendix (confirm load-bearing signs on page images). Always include this section even when clean, and run it even if later stages block. Flag:
- disagreeing columns in one table or sibling tables telling opposite stories;
- prose asserting significance, ranges, or robustness that printed cells contradict (or non-zero ranges formed by averaging opposing columns);
- figures over-read in prose (unequal panel scales, counts shown for value claims, unquantified "almost no" / "much smaller") — pass to `code-and-data` with exact sentence and page.

**Robustness claims (`analysis/paper/robustness-claims.csv`, template `../assets/robustness-claims.csv`).** Check every sentence saying results are "robust / similar / unchanged / insensitive to X" against *every* outcome in the cited exhibit. Classify each `SUPPORTED`, `QUALIFIED`, `CONTRADICTED`, or `UNRESOLVED` with evidence; if none exist, write one `NONE_FOUND` row naming the search stems. Blanket claims backed only by a subset go to `code-and-data` as scope leads.

## 3. Research design

Report structural issues only (no typos, style, or code mechanics):
- **Identification:** name the design and core assumptions (`../references/design-matrix.md`); note which are defended vs assumed. Placebos and balance checks count only if able to detect the violation; "no significant imbalance" is not confirmation (`../references/claim-grading-cases.md` §5, `../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`).
- **Logic gaps:** check whether the design tests the theoretical claim or a weaker neighbour; identify major confounders and alternative explanations (`../references/literature-protocol.md`); flag regressors built from outcome correlates or asymmetric inclusion rules.
- **Controls (Cinelli–Forney–Pearl, `../references/methods/cinelli_forney_pearl_2024_bad_controls.md`):** flag suspect mediators/descendants of treatment (over-control), pre-treatment colliders (M-bias), near-instruments (bias amplification), or outcome descendants (selection), and pass them to `code-and-data` to drop or run Cinelli–Hazlett sensitivity (`../references/designs/ovb-controls.md`).
- **Theory and hybrid papers:** test whether premises hold up and whether theorems support the abstract; pass proofs/simulations to `../modules/theory-diagnostics/` and load-bearing model premises to `../modules/whimsical-assumptions-diagnostics/`.

## Output

- `review/paper-REPORT.md` (`../assets/report-template.md`), findings `P1, P2, …` grouped in bold under **Version history**, **Printed-exhibit consistency**, and **Research design** (most important first; empty groups get one unnumbered line explaining why).
- `analysis/paper/drift-table.md` and `analysis/paper/robustness-claims.csv`.
- Leads for `code-and-data` and `claims`.
