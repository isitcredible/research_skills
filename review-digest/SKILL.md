---
name: review-digest
description: >-
  Compile a completed `review` run into the evaluator-facing issue ledger (`ISSUES.md`)
  and render it as a self-contained HTML digest — a ranked, categorized issue list for
  human evaluators. Use when asked to "make the reviewer digest", "write the issues
  file", "render the review", or produce an evaluator-facing version of a review.
metadata:
  version: "0.9.18"
---

# Review digest

Distils an audited review (`SYNTHESIS.md`, `analysis/claims/claim-ledger.csv`, stage reports, `HANDOFF.md`) into `ISSUES.md` and standalone `DIGEST.html` via `scripts/render_digest.py` (needs `mistune`). The renderer prints *"Produced by AI agents and not independently verified."* under the title (never write it in `ISSUES.md`). Updates/routing: `../review/references/coordinator-protocol.md` (compiling and reader check = *analysis*); operator messages: `../review/references/reporting-to-the-operator.md`.

## Principles

- **Paper is the subject, never the review.** No rendered sentence narrates checking, re-runs, review files, IDs, status words, model/vendor names, or workflow choices. Provenance stays in hidden `sources:`. Name sections by substance ("the wage simulation (Section 3.6, p. 48)", never "§3.6").
- **Extract, never re-decide.** Grades, kernels, and findings come from handed-off files; upstream errors go to `ERRATA.md`.
- **Failures only; no scorecards.** Omit passing baseline checks; state missing deposits as findings and `unverified-here` limits in Caveats; never count claims by grade ("Of 39 claims, 6 hold…").
- **Concise, not telegraphic — no minimum:** As brief as the evidence allows without compressing prose into shorthand (no minimum words or issue count; target <= 2,500 rendered words for most papers; `--finalize` refuses > 4,000 words excluding References). Write plain, unpacked sentences rather than cramming numbers and qualifiers into parenthetical stacks to save words. Merge coupled findings; cross-reference ("see issue 3").
- **Readable & consistent:** Use a short Markdown table only when comparing several estimates or checks is clearer than prose; always state in plain English what quantity the table compares, use plain column headers and row labels, and state the takeaway rather than dropping an unexplained grid of numbers. In prose, report the baseline and the single decisive test at the deciding inference level — do not stack multiple parallel SE variants and method citations in one sentence (full ladders belong in `SYNTHESIS.md`). Spell out specialist shorthand on first use (e.g. cluster-jackknife, spatial-lag controls). Reserve code backticks for variable/file names and literal `*`/`_` — never wrap ordinary numbers, percentages, or *p*-values in backticks. Keep notation consistent within a digest (never mix `%` and `per cent`).

## Steps

Run from the review root; never edit upstream review files (`SYNTHESIS.md`, stage reports, generated ledgers) or another skill's files, and never run `audit-review` from this skill.

### 0. Check readiness
Read `HANDOFF.md` (or `--stale-check` if a digest exists). Cite only `HANDOFF.manifest.json` accepted inputs. `INTERIM` renders as preview only. Judge staleness by hashes. Contradictory review files or uncited finding-bearing evidence go to `ERRATA.md` — stop and tell the operator to re-audit.

### 1. Write `ISSUES.md`
Compile strictly in the format below from `SYNTHESIS.md`, `claim-ledger.csv`, and stage/module reports (numbers and claims about the paper come from the reports, never paraphrased fresh from the paper). Every non-holding `headline`/`supporting` claim and design-level finding must reach the digest (inert peripheral slips may be omitted or grouped into one compact Low list).

### 2. Run the two mechanical checks
Fix flags in `ISSUES.md` or record justified exceptions in **`ISSUES.exceptions.md`** beside the ledger until `check_facts.py` exits 0 and `check_style.py` reports no unresolved tells (without `PASSAGE_SCANNER` it exits 1 as incomplete; complete the register read manually and in the fresh reader check):
- **Facts (`scripts/check_facts.py ISSUES.md`):** matches quotations verbatim against primary sources (never review prose) and numbers against accepted files, flagging precision upgrades and elided quotes. In `ISSUES.exceptions.md`: (a) elided quotes — first 30 chars confirming no negation/qualifier dropped; (b) derived/outside numbers — backticked 15+-char phrase with inputs and reason; (c) PDF-glyph-broken quotes — `image-confirmed` line naming backticked phrase and existing image/PDF path.
- **Prose (`scripts/check_style.py ISSUES.md`):** runs `ai-sweep` (optional `PASSAGE_SCANNER` if set; patterns only otherwise) plus checks on verification-success phrasing, bare `§`, and model/workflow leaks, and prints plain-language notes on IDs/labels/scorecards. Record false positives in `ISSUES.exceptions.md` as `- \`phrase (15+ chars)\` — reason`.

### 3. Render preview & run fresh reader check
Run `scripts/render_digest.py ISSUES.md` and fix any `RENDER` (leaked internal fields/literal Markdown) or length warnings. Once scripts are clean, one fresh agent that did not compile `ISSUES.md` checks it against `SYNTHESIS.md` and `claim-ledger.csv` (writing `work/digest/reader-check.md`; if unable to spawn fresh, note it):
- **Bottom line & coverage:** matches `SYNTHESIS.md`'s lead and conclusions without softening; every non-holding headline/supporting claim and design-level finding is covered at proportionate severity.
- **Facts & attributions:** quantities match sources (no level/rate or %/pp mix-ups, accurate attributions, material exceptions beside conclusions, external works in References).
- **Fairness & motive:** no motive/intent attribution without documentary evidence (timing/asymmetry ≠ motive); rewrite descriptively.
- **Readability:** plain, unpacked prose about the paper (not telegraphic number-stacks), clear order, scannable summaries, a real evaluative synthesis in Assessment rather than a list of issue numbers, and a bigger-picture **What we know** focused on the substantive takeaway rather than a list of surviving coefficients.

Fix findings or log upstream errors in `ERRATA.md`. Later trims/rewordings do not re-open the reader check unless claims change.

### 4. Finalize and report
Run `scripts/render_digest.py ISSUES.md --finalize` (re-runs `check_facts.py` and `check_style.py`; refuses only on unfinished audit, unaccepted source, open finding-bearing erratum, failing check, leaked markup, or > 4,000 words). Make `--finalize` and `scripts/render_digest.py ISSUES.md --stale-check` (`CURRENT`) your very last commands — any later edit to `ISSUES.md` or a cited source/log makes `DIGEST.html` stale and requires re-running `--finalize` before sending the plain final message naming `DIGEST.html`.

**New evidence on a finished digest:** after `audit-review`'s short path, edit only affected issues/Summary/Assessment, re-run both checks, run reader check on changed issues, and finalize.

## Errata (`ERRATA.md`)

Append-only (`### <Title>`, `status: open|closed`, `finding-bearing: yes|no`, `resolution:` when closed):
- **Mechanical slip** (`finding-bearing: no`, `old → new`): fix in `ISSUES.md` and log; digest stays final and next audit carries it upstream.
- **Finding-bearing contradiction** (`finding-bearing: yes`, `FOR-AUDIT-REVIEW`, `file · loc · old → new`): blocks `--finalize` until re-audited; tell operator plainly.
- **Operator call** (`FOR-OPERATOR`): present plainly without exposing the label.

## Strict `ISSUES.md` format

```markdown
---
paper: <Authors> <year>, "<Short title>" (<Journal>)
status: COMPLETE | INTERIM | BLOCKED   # internal
date: <yyyy-mm-dd>                     # optional
---

## Summary
Orientation + **Headline claims under review** (`**Claim:** short verdict (issue N).`, <= 250 words).

## Issues                              # required even when empty

### 1. <Issue title>
severity: High|Medium|Low
severity-reason: <one line>            # only when departing from default; internal
ground: error|reach                    # optional; renders as Error or Design & reach
category: <Research design|Data & measurement|Statistical inference|Reproducibility|
           Framing & claims|Reporting>
evidence: established|strong|plausible|unresolved   # internal
summary: <one crisp sentence, <= 30 words; renders on collapsed card>
sources: <;-separated paths relative to review root; internal>

First sentence: what the issue means for the paper's claim. Then the decisive numbers (using a brief, clearly introduced table only when it clarifies comparisons) and authors' main defence. Code spans for `*`/`_`; HTML renders plain Markdown without KaTeX (use Unicode/code spans, never `$...$`). Guide: High <= 220w, Med <= 150w, Low <= 90w (shorter is fine when the evidence is simple; never compress plain English into shorthand to hit a count).

## Assessment
Plain-English synthesis (about 200–350 words for a multi-issue paper; shorter if only
1–2 issues): explain what the paper's argument comes down to, separate verified errors
from limits of design and reach, weigh which failures are decisive and which are
secondary, and show how the pieces interact — never reduce this to a one-paragraph
index of issue numbers. Follow with **Avenues the evidence leaves open** (3–5 clear
questions or checks tied to issues), **What we know** (a bigger-picture substantive
paragraph explaining what survives, how it relates to the paper's wider question or
debate, and where that leaves the topic — written in plain prose without distracting
regression coefficients, estimator jargon, or table numbers, leaving exact figures in
the issues and using a number only where a plain real-world scale genuinely helps),
and **Caveats**.

## References                          # Harvard-style for external works relied on
```

**Evidence levels** (internal): `established` (read in print or reproduced), `strong` (several independent checks agree), `plausible` (consistent inference not tested directly), `unresolved` (could not be tested).

**Order:** lead finding of `SYNTHESIS.md` first; then `High` > `Medium` > `Low`, ordered by case logic then paper order (a `Medium`/`Low` precedes a `High` only when that `High` directly depends on it).

**Severity defaults** (most severe mapped claim; depart with `severity-reason:`; data-integrity rung ≥ undisclosed discretion affecting a headline = `High`; most papers have 1–4 `High` issues — merge coupled findings or demote secondary reach limits rather than piling up `High` cards):

| Claim grade | Headline (verified error or core design break) | Headline (secondary reach) or Supporting | Peripheral |
|---|---|---|---|
| `not established` | High | Medium | Low |
| `narrower` | Medium | Low | Low |

**Apparatus** (never report-class): `ISSUES.md`, `ISSUES.exceptions.md`, `ERRATA.md`, `CHANGELOG.md`, `HANDOFF.md`, `HANDOFF.manifest.json`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `MEMORY.md`, `00_INTAKE.md`, `PROGRESS.md`.
