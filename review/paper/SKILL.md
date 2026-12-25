---
name: paper
description: >-
  First review stage, no code: the paper's version history (what moved between
  drafts and print), the printed-exhibit consistency pass (do the printed cells and figures
  support the prose?), and the research-design critique (identification,
  confounders, controls).
---

# Paper

Reads the paper as an argument before anyone touches deposit code. It asks what moved between drafts and print, whether the printed numbers already contradict the prose, and whether the paper shows what each kind of claim it makes has to show. Saved scripts for arithmetic on printed numbers are allowed, so that reported figures trace to logs (`../SKILL.md` Rule 3). It uses the published article, online appendix, and earlier drafts to write `review/paper-REPORT.md`, `analysis/paper/drift-table.md`, and `analysis/paper/robustness-claims.csv`.

## 1. Version history

Record what moved between drafts and print. A change is a **lead, not a motive**: the same change can follow a referee's demand, a search before submission, or concealment, and the drafts cannot tell these apart. Intent requires documentary evidence (correspondence, referee reports, or an explicit statement).

- **Find versions.**
  - Run `pdfinfo` and check title pages for dates and status.
  - Search SSRN, working-paper series, author sites and CVs, RePEc, Scholar, and Wayback, and log the searches, so that "no earlier version exists" can be told from "none was looked for".
  - Skip the search if the packet or operator establishes that no other version exists, and write one row in the drift table saying that no search was made and why.
  - Do not stop at the newest working paper: it is often the accepted manuscript, and comparing only it with print misses the earlier movement.
- **Compare adjacent dated pairs**, plus earliest vs published. Adjacent pairs show when each change was made; the long comparison shows the total.
  - Pre-analysis plans (PAPs), registries (`../references/methods/olken_2015_preanalysis.md`), and published comments and replies count as dated versions.
  - An undisclosed departure from a PAP is a finding, because the reader takes the reported analysis for the planned one. Lacking a PAP is not.
- **Write `analysis/paper/drift-table.md`.** For each result in an adjacent pair, record before → after (estimate, SE, stars, N, sample, specification, printed pages), where SE is the standard error. Classify the change in a classification column as one of:
  - *coefficient moved* (% change);
  - *significance flipped*;
  - *sample/specification changed*;
  - *exhibit deleted/added/demoted*;
  - *claim reframed* (a point became a range, a causal verb hardened, a hedge was dropped).

  Mark missing transitions `UNOBSERVABLE` in that column, never "minimal": nothing was compared, so nothing is known of the size of the change. If only one version exists, record one row with `UNOBSERVABLE` in that column and `NA` in the before and after cells, plus the search log or, where no search was made, the reason. (`NONE_FOUND` is the word for an empty scan in `robustness-claims.csv`, not for this table; no script reads the drift table's cells.)
- **Check the text layer.** Check whether `pdftotext` preserves minus signs, since a text layer that drops them turns a negative estimate positive, and confirm load-bearing signs on page images.
- **Watch for:**
  - deleted adverse checks;
  - weak or null cells called "in line with";
  - adverse results demoted to the appendix;
  - broken appendix cross-references;
  - checks decaying toward null while headlines stay unqualified.
- **Not drift:**
  - a defect present in every version: nothing moved, so it is a research-design finding;
  - mere rescaling or renaming, which changes the printed number and not the quantity;
  - a change that rests on a draft not on disk, which is recorded `unverified-here`.

  Never cite working-paper figures as the paper's published result (`../SKILL.md` Rule 1).

## 2. Printed-exhibit consistency

Walk every headline, mechanism, balance, placebo, and robustness table and figure in the article and appendix, confirming load-bearing signs on page images. Whether the printed cells support the prose needs no code, so run this section even if later stages block (`../SKILL.md` Rule 5). Always include it in the report even when clean, so that a clean pass can be told from a skipped one. Flag:
- disagreeing columns in one table, or sibling tables telling opposite stories;
- prose asserting significance, ranges, or robustness that printed cells contradict;
- non-zero ranges formed by averaging opposing columns;
- figures over-read in prose: unequal panel scales, counts shown for value claims, or an unquantified "almost no" or "much smaller". Pass each to `code-and-data` with the exact sentence and page, since that stage rebuilds the figure from its data.

**Robustness claims (`analysis/paper/robustness-claims.csv`, template `../assets/robustness-claims.csv`).** A sentence saying results are "robust / similar / unchanged / insensitive to X" is a testable claim about the exhibit it cites.
- Check every such sentence against *every* outcome in the cited exhibit.
- Classify each `SUPPORTED`, `QUALIFIED`, `CONTRADICTED`, or `UNRESOLVED`, with evidence.
- If none exist, write one row with `NONE_FOUND` in `classification`, the search stems in `evidence`, and `NA` in the other cells: a file with only a header cannot be told from a skipped scan.
- Blanket claims backed only by a subset go to `code-and-data` as scope leads.

`../scripts/check_manifest.py --root <job>` fails a file whose rows lack a valid classification or evidence; run at this stage it also fails on the battery manifest, which `code-and-data` has yet to write, so read the lines that name `robustness-claims.csv`. It cannot see whether a classification is right.

## 3. Research design

**First, the kind of argument.** State in two or three sentences what the paper argues and how: what it claims, and what it offers in support. Then record, for each headline and supporting claim (`centrality`, as `../claims/SKILL.md` defines it), its kind (causal effect, measurement, association or prediction, description, argued interpretation, or model result) and what that kind of claim has to show (`../references/design-matrix.md`, "What each kind of claim owes"). Write this as the first finding block of the report, `### P1. Kind of argument`, with its `bears on:`, `evidence:`, and `paper's answer:` lines (the last reads `not applicable — the block classifies the claims and faults none`): the challenge packet collects finding blocks, and so carries it.

- **It guides the later stages.** A claim is tested for what its kind owes, and a finding that faults it for lacking something its kind does not owe is unsound.
- **It is a first reading and not a ruling.** Any later stage may correct it by quoting the sentence that shows what the paper asserts. When a kind is corrected, the tests the new kind owes are run in `code-and-data` before the claim is graded, or its row is `INTERIM`.
- **Read each claim at the strength of its strongest statement.** A regression described as an association in the body and as an effect in the abstract is a causal claim.
- **Classify claim by claim and never by genre,** since many papers mix kinds.

Then report structural issues only. Typos, style, and code mechanics do not bear on what the evidence supports. The first three items below are written for causal claims; apply them to the claims that are causal:
- **Identification:** name the design and its core assumptions (`../references/design-matrix.md`), and note which are defended and which only assumed. Placebos and balance checks count only if able to detect the violation. "No significant imbalance" is a failure to reject, not confirmation (`../references/claim-grading-cases.md` §5, `../references/methods/eggers_tunon_dafoe_2024_placebo_tests.md`).
- **Logic gaps:**
  - check whether the design tests the theoretical claim or a weaker neighbour;
  - identify major confounders and alternative explanations, from the design itself and from the literature whether or not the paper cites any (`../references/literature-protocol.md`);
  - flag regressors built from outcome correlates, which have a built-in association with the outcome;
  - flag asymmetric inclusion rules, which confound the estimate with selection.
- **Controls (Cinelli–Forney–Pearl, `../references/methods/cinelli_forney_pearl_2024_bad_controls.md`):** an added control can bias as badly as an omitted one. Flag suspect:
  - mediators or descendants of treatment (over-control);
  - pre-treatment colliders (M-bias);
  - near-instruments (bias amplification);
  - outcome descendants (selection).

  Pass them to `code-and-data` to drop or run Cinelli–Hazlett sensitivity (`../references/designs/ovb-controls.md`), since this stage runs no deposit code.
- **Measurement claims:** note what is measured directly and what is proxied, imputed, or carried over from a demonstration elsewhere, since coverage is what a measurement owes. Pass the claim to `../modules/measurement-diagnostics/` through `code-and-data`.
- **Argued interpretations:** note the evidence cited for each and any of the paper's own exhibits that bear on it (`../references/claim-grading-cases.md` §3).
- **The paper's own answers:** for each structural issue you report, look for the place where the paper anticipates it (body, footnotes, appendix) and record the answer with its page, or "none found" with the sections read. A finding that never meets a reply the paper prints is incomplete (`../references/soundness.md`). On a finding that favours the paper, the `paper's answer:` line reads `not applicable — the finding favours the paper`.
- **Theory and hybrid papers:** test whether premises hold up and whether theorems support the abstract. Pass proofs and simulations to `../modules/theory-diagnostics/` and load-bearing model premises to `../modules/whimsical-assumptions-diagnostics/`.

## Output

- `review/paper-REPORT.md` (`../assets/report-template.md`), findings `P1, P2, …`.
  - `P1` is **Kind of argument**. Where the block is added to an older review whose `P1` other files already cite, it takes the next unused number, and no existing finding is renumbered to make room.
  - The other findings are marked in bold with their group: **Version history**, **Printed-exhibit consistency**, or **Research design**.
  - Order them most important first across the groups, so that the gravest is read first. The group order applies only among findings of similar weight.
  - An empty group gets one unnumbered line at the top of `## Findings`, before the first block (after the last block it would be read as part of that finding), explaining why, so that it is not read as skipped.
- `analysis/paper/drift-table.md` and `analysis/paper/robustness-claims.csv`.
- Leads for `code-and-data` and `claims`.
