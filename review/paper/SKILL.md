---
name: paper
description: >-
  First review stage, no code: the paper's version history (what moved between
  drafts and print), the printed-exhibit consistency pass (do the printed cells and figures
  support the prose?), and the research-design critique (identification,
  confounders, controls).
---

# Paper

**What this does.** This is the review's first stage; no deposit code runs in it (saved scripts for arithmetic on printed numbers only are allowed so every reported figure traces to a script and log). It reads the paper as an argument before anyone touches the code, using the published article, its online appendix, and every earlier draft it can find. It asks three questions: what changed between drafts and print; do the printed numbers already contradict the prose; and does the design measure what the claim needs? It writes `review/paper-REPORT.md`, two working files (`analysis/paper/drift-table.md` and `analysis/paper/robustness-claims.csv`), and leads for the next two stages.

## 1. Version history

Papers change between drafts and print. Coefficients move, samples are redrawn, and robustness checks appear, vanish, or are reframed. Record what moved.

A change is a **lead, not a motive**. Whether it came from a search before submission, a referee's demand, or concealment needs documentary evidence: correspondence, a dated referee report, or an explicit statement.

**Finding the versions.**
- Run `pdfinfo` and read the title page of every draft. Record its date and status.
- Search for earlier versions, and record the searches: SSRN history, series pages, author sites and CVs, RePEc, Scholar, and Wayback. Where the packet or the operator already establishes that no other version exists, record that evidence instead of searching.
- The newest working paper may be the accepted manuscript. Comparing only it with print misses earlier movement.

**Comparing them.**
- Compare **every adjacent pair of dated versions**, then the earliest with the published version.
- A transition with no surviving draft on one side is `UNOBSERVABLE`, never "minimal". When only one version exists and the search finds no earlier draft, record the single version, one `UNOBSERVABLE` transition row, the search log, and any observable data-vintage or print-vs-deposit comparison in `drift-table.md`.
- A pre-analysis plan or registry entry is a dated version. Compare its primary outcome, estimand, sample, and exclusions (`../references/methods/olken_2015_preanalysis.md`). An undisclosed departure is a finding; having no registration is not.
- A published comment and reply are a version pair too.

**The drift table.** Write `analysis/paper/drift-table.md`. For each result found in an adjacent pair, record before → after (coefficient, SE, stars, N, sample, specification), with page locations in both documents. Classify each change as one of:
- **coefficient moved** (with % change);
- **significance flipped**;
- **sample/specification changed**;
- **exhibit deleted/added/demoted**;
- **claim reframed** (point → range, causal verb hardened, hedge dropped, abstract not updated after a number moved).

Check whether `pdftotext` preserves minus signs in each PDF before relying on the text layer, and confirm every load-bearing cell and sign on the page image.

**What to look for in particular:**
- an adverse check deleted before print;
- a weak or null cell that the prose calls "in line with";
- a main-text result moved to the appendix where it points the other way;
- an appendix check that the text cites but that is broken or missing;
- a check decaying toward null by print while the claim it supports stays unqualified.

**What is not drift.**
- A defect present in every version is a research-design finding, not drift.
- A rescaling or renaming is not a moved effect until the underlying quantity is confirmed.
- Never report a working-paper number as the paper's result.
- A drift claim resting on a version that is not on disk is recorded `unverified-here` (the status for a source the review could not obtain), naming the missing draft.

## 2. Printed-exhibit consistency

Walk every headline, mechanism, and robustness table, and every figure, in the published article and appendix. Use the page image for load-bearing signs. These are findings:
- columns in one table that disagree (sign flips, nulls beside "robust" cells, the paper's preferred estimator already null);
- prose asserting significance, a range, or robustness that the printed cells do not support;
- sibling tables telling opposite stories;
- a range that is non-zero only by averaging contradictory columns;
- a figure read in the prose for more than it can show: a contrast between panels drawn on scales that may differ, a count shown where the claim is about value, or "almost no" or "much smaller" with no number behind it. Pass each to `code-and-data` as a lead, naming the sentence and the page.

**Robustness claims.** Every sentence of the form "results are robust / similar / unchanged / not sensitive to X" is a testable claim about a cited exhibit, table, or figure. For each one:
- Open the cited exhibit and check *every outcome the sentence covers*.
- Classify the sentence `SUPPORTED`, `QUALIFIED`, `CONTRADICTED`, or `UNRESOLVED` in `analysis/paper/robustness-claims.csv`. Its columns are `claim, page, cited_exhibit, outcomes_covered, classification, evidence`, and the header is in `../assets/robustness-claims.csv`.
- If the scan finds no such sentence, write one row classified `NONE_FOUND`, with its `evidence` naming the search stems. A file with only a header cannot be told apart from a skipped scan.
- A blanket claim backed by a check run on a subset is a scope claim. Pass it to `code-and-data` as a lead.

Test the version-history leads against the published cells. This section appears in the report even when it is clean. A later stage being blocked does not excuse skipping it.

## 3. Research design

- **Identification.**
  - Name the design (DiD, RDD, IV, experiment, cross-section, structural model) and its core assumptions (`../references/design-matrix.md`). Say whether the paper defends each assumption or merely assumes it.
  - A placebo or balance test counts only if it would detect the violation it is meant to test.
  - "No significant imbalance" is a failure to reject, not confirmation. The tool here is equivalence testing (`../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`, `../references/methods/fitzgerald_2026_equivalence_testing.md`, and `../references/claim-grading-cases.md` §5).
- **Logic gaps.**
  - Does the design test the theoretical claim, or a weaker neighbour of it?
  - Name the most damaging omitted variables and alternative stories. The protocol for the specialist literature is `../references/literature-protocol.md`.
  - A regressor built from the outcome's own correlates or consequences has a built-in association.
  - Inclusion rules that bind differently across the compared units confound the estimate with selection.
- **Controls.** An added control can bias as badly as an omitted one (Cinelli–Forney–Pearl, `../references/methods/cinelli_forney_pearl_2024_bad_controls.md`).
  - Classify each suspect control as one of: a mediator or descendant of treatment (over-control); a pre-treatment collider (M-bias; "pre-treatment" is no safe harbour); a near-instrument (bias amplification); or a descendant of the outcome (selection).
  - Where the causal diagram cannot settle it, Cinelli–Hazlett sensitivity analysis is the honest tool (`../references/methods/cinelli_hazlett_2020_sensitivity.md`, `../references/designs/ovb-controls.md`).
  - Pass each suspect to `code-and-data`: is it in the code, and what happens when the model is re-estimated without it?
- **Theory and hybrid papers.**
  - Ask whether the assumptions hold up, whether the informal story matches what the formal result establishes, and whether the theorem supports the abstract's claim.
  - Re-derivations, counterexamples, and simulations belong to `../modules/theory-diagnostics/` in the next stage. Pass leads there.
  - Pass the premises that the abstract and the policy claims rest on to `../modules/whimsical-assumptions-diagnostics/`.

Report structural problems only. Do not comment on typos, style, or code mechanics.

## Output

- `review/paper-REPORT.md`, built from `../assets/report-template.md`.
  - Number its findings `P1, P2, …` and group them under version history, printed-exhibit consistency, and research design. The group labels are bold; each finding block keeps the template's `###` heading. A group with no finding gets one line under its label saying so and why (for example, no earlier version exists); it takes no number.
  - Put the most important finding first within each group, and name the gravest in Status.
- The two working files above: `analysis/paper/drift-table.md` and `analysis/paper/robustness-claims.csv`.
- Leads for `code-and-data` (checks to run, controls to drop, deleted diagnostics to restore, subsets to verify) and for `claims` (reframed or demoted claims).
