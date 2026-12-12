---
name: review-digest
description: >-
  Compile a completed `review` run into the evaluator-facing issue ledger (`ISSUES.md`)
  and render it as a self-contained HTML digest — a ranked, categorized issue list for
  human evaluators. Use when asked to "make the reviewer digest", "write the issues
  file", "render the review", or produce an evaluator-facing version of a review.
metadata:
  version: "0.9.12"
---

# Review digest

**What this does.** It turns a finished, audited review into a short digest a person can read in a sitting: what the paper claims, the issues that bear on those claims, most important first, and what the evidence leaves standing.

**What you give it.** A review folder that `audit-review` has handed off (`SYNTHESIS.md`, the stage reports, the claim ledger, `HANDOFF.md`).

**What you get back.**
- `ISSUES.md`: the issue ledger, written and checked here.
- `DIGEST.html`: rendered from it by `scripts/render_digest.py`, never written by hand. The renderer prints one fixed line under the title, "Produced by AI agents and not independently verified.", in the HTML and the Markdown download. It is never written into `ISSUES.md`.
- `ERRATA.md`, where needed: a list of slips found in the review's own files.

**What you will be told.** A short final message on what the digest says, by `../review/references/reporting-to-the-operator.md`. Nothing about checks, unless one failed in a way that matters.

## What the digest must be

- **The paper is the subject, never the review.** No rendered sentence says what was suspected, checked, re-run, corrected, or discarded, or who or what read the pages. Review files, ledgers, logs, scripts, row or finding IDs, internal section references, AI model or vendor names, and decisions about the workflow never render. Provenance goes in each issue's `sources:` field, which does not render. Deposited files and files the paper names may be cited as evidence. The fixed line under the title already says the digest was produced by AI; do not repeat it in the text. Name a section of the paper by its substance, with any locator in parentheses after it: "the wage simulation (Section 3.6, p. 48)", never "§3.6".
- **It extracts; it does not re-decide.** Whether a claim holds, what survives, and the findings all come from `SYNTHESIS.md` and the stage reports as they stand. Nothing is silently promoted, merged, or dropped. A slip upstream goes to `ERRATA.md` (below).
- **Only failures are news.** A check that succeeded is the baseline and is never reported ("the estimate reproduces exactly"). State the facts, and state checks that failed. A claim that was never tested, or whose materials were never deposited, is a failed check and is always stated. A source the review could not obtain (`unverified-here` in the ledger) is a limit on the review: it goes in Caveats, never in an issue against the paper. Caveats may state what the evidence base lacks without narrating review process ("rests on specialist literature, not on a direct test in these data"). An issue about missing materials may state its bound as a fact ("the column's estimate follows from the deposited data"), without describing the re-run.
- **No scorecards.** Never count claims by grade ("Of the 39 claims assessed, 6 hold …"). Say in words which central claims stand, which stand only in a narrower form, and which the evidence does not deliver.
- **Short.** The target is 1,500 to 3,500 rendered words, excluding References, and typically five to twelve issues. `render_digest.py --finalize` refuses a digest over 4,000 words. Merge tightly coupled findings into one sharper issue (a construction error and its effect on an estimate are one issue). State each fact and number once and point to it from elsewhere ("see issue 3"). Leave the full sensitivity tables in `SYNTHESIS.md`. The word budgets below for each section and issue are guidance, not limits.
- **Severity is a reading aid**, set here from the claim ledger by the default table below, with a stated reason for any departure.

## Steps

Before starting, check for updates and route agents by the `review` skill's `references/coordinator-protocol.md` (*Before starting* and *Agents and cost*). Compiling and the reader check are *analysis* tasks: name the kind and set its model on each dispatch.

Run commands from the review folder, where `SYNTHESIS.md` and `HANDOFF.md` sit. `scripts/` is this skill's folder. `render_digest.py` needs the `mistune` package. The prose check uses the engine of the nested `ai-sweep/` skill. If the environment variable `PASSAGE_SCANNER` names a passage scanner, the fairness and prose checks use it. If not, the prose check runs its pattern checks only, the fairness check cannot run, and the reader check covers both.

### 0. Check the review is ready

- If a digest already exists, `python3 scripts/render_digest.py ISSUES.md --stale-check` prints `CURRENT`, `STALE`, or `NO DIGEST`. Before `ISSUES.md` exists there is nothing to check; read `HANDOFF.md`'s status instead.
- The digest may cite only what the audit accepted: the inputs listed in `HANDOFF.manifest.json`.
- If the review is unfinished (`INTERIM` in `HANDOFF.md`), the digest can be rendered as a preview only.
- Judge staleness by the manifest's hashes, not file dates (audits legitimately update files after `SYNTHESIS.md`). An accepted input that changed since the handoff is stale.
- If the review's files contradict each other, postdate the audit's `CHANGELOG.md` entries, or hold newer evidence no finding cites, in a way that bears on a finding, file it in `ERRATA.md` (below), stop, and tell the operator what is wrong and that the audit should run again. Declaring a file `not-evidence` in the handoff is harmless.
- Regenerate this skill's own files (`ISSUES.md`, `ERRATA.md`, `DIGEST.html`) freely. Never edit or delete another skill's files.

### 1. Write `ISSUES.md`

Compile it in the format below from `SYNTHESIS.md`, the stage and module reports, and the claim ledger. Numbers and claims about the paper come from the reports, never paraphrased fresh from the paper.

- **The Summary** orients a reader in a few sentences, then lists the paper's headline claims one line each, saying in words how each fares.
- **Each issue** has a one-line `summary:`. The first sentence of its body says what the issue means for the paper's claim, in words a reader outside the paper's field can follow. Then come the decisive numbers and the authors' main defence or exception, in a sentence.
- **The Assessment** says what the issues add up to, without walking through them again.

### 2. Run the four checks and work their lists

Each script prints a worklist. Fix what it finds in `ISSUES.md`, or record a justified exception where the script allows one. Run each again until it exits 0.

Without a passage scanner, the fairness check cannot scan and the prose check runs only its pattern layer. Both then exit 1 with a "no passage scanner" message. That is expected: finalize accepts it as long as no `FAIL` line remains, and the reader check (step 4) reads every sentence for motive and machine register instead.

- **Fairness** — `python3 scripts/check_fairness.py ISSUES.md` flags sentences that attribute motive or intent to the authors.
  - Keep such a sentence only with documentary evidence of intent in the review's files (correspondence, a referee report, an explicit statement, a documented rejected alternative). Record the keep in `FAIRNESS.md`: the kept wording in backticks (15 characters or more), then `evidence: <file>:<line>[-<line>]` or `evidence: <file> §<section>`, pointing to an existing file in the review folder. Write one line per keep, or a `### ` entry covering several phrases. A keep clears only the sentence it names.
  - Otherwise rewrite it descriptively: what was done, its measured effect, and whether it was documented. Timing and asymmetry are correlation, never motive. Keep the finding, its numbers, its severity, and its caveats, and do not overstate what the evidence clears ("not shown to change", never "does not change"). Say what the integrity records cover, never list the review's checks.
- **Prose** — `python3 scripts/check_style.py ISSUES.md` flags machine-register filler, reports of checks that succeeded, bare section numbers, and leaked process or model names. Rewrite the sentence, or record a keep in `ISSUES.keeps.md` (the phrase in backticks and a one-line reason).
  - It also prints plain-language NOTES: IDs, record labels, talk about checks or stages, and claim-count scorecards. Notes do not affect the exit code and need no keep. Rewrite them in words about the paper.
- **Facts** — `python3 scripts/check_facts.py ISSUES.md` matches every quotation against the primary sources (the packet extracts, the deposit, and the cited works, never the review's own prose) and every number against the files the audit accepted.
  - For each quotation shortened with an ellipsis, add a line to `ISSUES.facts.md` that contains the quotation's first 30 characters and confirms that nothing dropped was a negation or a qualifying clause.
  - A match found only outside the accepted files, or a derived number that appears nowhere in the corpus, needs fixing or a ruling in `ISSUES.facts.md`: a backticked phrase from the line and the reason it is legitimate (for a derived number, its inputs and the arithmetic, with the inputs resolving inside the accepted files). For a quotation broken by PDF glyphs or multi-column layout even in reading-order extracts, record an `image-confirmed` ruling naming the backticked phrase and an existing page-image or PDF path.
  - The script checks values and quotations, not inferences. Whether a specification is attributed correctly, whether a ratio is written as a bound, and whether a mechanism claim is the paper's are judged in the reader check.
  - Large data files are left out of the corpus by default and listed in a NOTE. A digest number should resolve in a log, a results table, or a report.
- **Coverage** — `python3 scripts/check_ledger_coverage.py ISSUES.md` lists every finding the review declares: every claim that does not hold in full, every design-level finding, every finding block in `SYNTHESIS.md` and the reports, and every untested or unverifiable claim. Each must reach the digest or be set aside with a reason, one line each in `ISSUES.coverage.md`:

  ```
  `finding phrase` → issue N ("words from its title")
  `finding phrase` → issues N ("…"), M ("…")
  `finding phrase` → caveats
  `finding phrase` → avenues
  `finding phrase` — excluded: <reason>
  `finding phrase` — contested: FOR-AUDIT-REVIEW
  ```

  - Quoting words from the issue's title means a renumbered or retitled issue re-opens the line.
  - A dropped finding is added to the digest by extraction.
  - A claim on a headline or supporting result that does not hold is never sent to caveats, avenues, or exclusion, except as `excluded: superseded twin of issue N`.
  - A finding with no effect on any estimate, or a peripheral slip, may be `— excluded: inert — <reason>`, or grouped into one short closing Low list (15 words or fewer per item, 150 in all).
  - `contested: FOR-AUDIT-REVIEW` marks a finding the compiler believes the review got wrong; it needs an open `ERRATA.md` item that quotes it, and it blocks finalizing.
  - The script also computes each issue's default severity and fails any departure that lacks a `severity-reason:`.

### 3. Render a preview

`python3 scripts/render_digest.py ISSUES.md` writes `DIGEST.html`. It prints:
- `RENDER` lines for an internal field that would show (`sources:`, `evidence:`, `severity-reason:`, `verdict:`, `status:`) or Markdown left as literal text;
- `DIGEST WARN` lines for overlong sections, a missing or overlong `summary:`, or a total over the ceiling.

Fix them and render again.

### 4. The reader check

Once the scripts are clean, one fresh agent that did not compile the digest reads it against `SYNTHESIS.md`. Where the harness cannot start a fresh agent, the compiler does it and says so in the notes. It checks what the scripts cannot:

- **The bottom line.** The Summary and Assessment carry `SYNTHESIS.md`'s bottom line, led by the same finding and no softer. A different bottom line is an `ERRATA.md` item for the audit.
- **The facts.** Each number is the same quantity as its source (a level is not a growth rate, a percentage is not percentage points, a stock is not a flow). There is no added precision, and derived numbers show their derivation. Every external work is attributed where it is used and listed in References. Material exceptions sit beside every summary conclusion.
- **Coverage.** The coverage lines map each finding to the issue that really carries it.
- **Fairness and prose**, read as a whole, where the scanner did not run.
- **The reader.** Every sentence is about the paper, plainly worded, and the issues are in the right order and easy to scan.

The reader check writes its findings to `work/digest/reader-check.md`. The compiler fixes them in `ISSUES.md` or files them in `ERRATA.md`. After that, editing `ISSUES.md` does not re-open the reader check unless an edit changes what an issue claims; trims and rewording do not.

### 5. Finalize

`python3 scripts/render_digest.py ISSUES.md --finalize` runs the four checks again on the ledger as it stands, then writes the final digest. It refuses only when:
- the review behind it is not finished, or the audit's handoff is missing, declares conflicts, or has changed since its manifest was built;
- an accepted input is missing, or an issue cites evidence the audit did not accept;
- an open erratum bears on a finding;
- a check fails, or does not finish within an hour;
- something internal would render;
- or the digest is over 4,000 words.

It prints a NOTE, without refusing, for a file that changed since the handoff and for a report the handoff does not mention. Edit and run it again as often as needed: nothing is stamped or recorded by hand. Before sending the digest, confirm `--stale-check` prints `CURRENT`.

### 6. Tell the operator

Send the final message by `../review/references/reporting-to-the-operator.md`: what the digest says, anything that kept it from being finished, and the file.

## Adding new evidence to a finished digest

When the operator adds new results after a digest exists, the review takes them in first (the `audit-review` skill's *Adding new evidence*). Then:

1. Rewrite only the issues, Summary, and Assessment sentences the new results change.
2. Run the four checks.
3. Have the reader check read the changed issues against the updated `SYNTHESIS.md`.
4. Finalize.

The rest of the digest stands.

## Errata

`ERRATA.md` sits beside `ISSUES.md`. It lists problems found in the review's own files, and items are closed rather than deleted. Each item:

```markdown
### Table 2 header mislabels the outcome
status: open          # open | closed
finding-bearing: no   # yes | no
resolution: <the CHANGELOG.md entry that fixed it>   # when closed
```

- **A mechanical slip** in a report's prose that changes no finding, severity, ranking, or status: fix the copied error in `ISSUES.md` and log the slip with `finding-bearing: no` and its `old → new`. That finishes it: the digest is final, and the next audit to run carries the fix upstream. Never patch `SYNTHESIS.md` or a generated file, and do not mention the slip to the operator.
- **A contradiction that could change a finding** (a claim's grade, a design-level finding, or the bottom line): log it with `finding-bearing: yes` and the label `FOR-AUDIT-REVIEW` in its text, with the file, the location, the old and new text (`file · loc · old → new`), and the conflicting evidence. A `contested: FOR-AUDIT-REVIEW` coverage line needs such an item that quotes the contested phrase. It blocks finalizing until `audit-review` resolves it. Tell the operator in plain words what is wrong and that the audit needs to run again.
- **A choice only the operator can make** (scope, or whether to accept a gap): record it as a `FOR-OPERATOR` item, so the choice has a lasting record, and put it to the operator as a plain decision in the final message, by the reporting guide. They never see the erratum label.

Material limits on the evidence go in the Assessment's Caveats. Never run `audit-review` from this skill.

## The `ISSUES.md` format

The renderer parses this format strictly.

```markdown
---
paper: <Authors> <year>, "<Short title>" (<Journal>)
verdict: <copied from the header line of SYNTHESIS.md>   # internal, never rendered
status: COMPLETE | INTERIM | BLOCKED   # copied from HANDOFF.md; internal
date: <yyyy-mm-dd>   # optional
---

## Summary
A few sentences of orientation, then **Headline claims under review**: one line per
headline claim, saying in words how it fares. About 250 words in all.

## Issues                # required even when empty; then state the evidential ceiling

### 1. <Issue title>
severity: High|Medium|Low    # the default from the mapped claims, or a departure
severity-reason: <one line>  # only for a departure; internal
category: <Research design|Data & measurement|Statistical inference|Reproducibility|
           Framing & claims|Reporting>
evidence: established|strong|plausible|unresolved   # internal
summary: <one sentence, 30 words or fewer; shows on the collapsed card>
sources: <;-separated paths relative to the review folder; internal>

Body. First sentence: what the issue means for the paper's claim. Then the decisive
numbers, printed against found, and the authors' main defence in a sentence. Point to
other issues instead of repeating them. Code spans hold anything with `*` or `_`.
As a guide: High issues 100–220 words, Medium 60–150, Low 40–100.

## Assessment
About 350 words. A short paragraph on what the issues add up to, keeping verified
errors apart from claims that go beyond the design. Then **Avenues the evidence leaves
open** (three to five genuinely load-bearing open questions, one line each, each tied
to an issue and never a request to the authors), **What we know** (two to four sentences
on what the paper's evidence does establish, with its main numbers, without repeating
the Summary), and
**Caveats** (material limits on the findings only; omit if none).

## References            # whenever external work is relied on
One Harvard-style entry per external work, cited where it is used. The reviewed paper
needs none.
```

`evidence:` grades the upstream support: `established` (read in print or reproduced), `strong` (several independent checks agree), `plausible` (a consistent inference not tested directly), or `unresolved` (could not be tested).

Order is the file order:
- The top issue is the finding that leads `SYNTHESIS.md`'s bottom line.
- After it, issues go by severity: High, then Medium, then Low.
- Within a tier, follow the logic of the case: a foundational design or data issue comes before the claims that depend on it, then paper order. A Medium or Low issue sits above a High one only when that High issue depends on it directly, never merely because they share a topic.

The fields `status:`, `evidence:`, `sources:`, `severity-reason:`, and the front matter's `verdict:` never render. Titles, the `severity · category` tag, and the `summary:` line do.

Apparatus — `ISSUES.md`, `ERRATA.md`, `FAIRNESS.md`, `CHANGELOG.md`, `HANDOFF.md`, `HANDOFF.manifest.json`, `ISSUES.keeps.md`, `ISSUES.facts.md`, `ISSUES.coverage.md`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `STYLE.md`, `MEMORY.md`, `VALIDATION.md`, `00_INTAKE.md`, `PROGRESS.md` — is never report-class and never treated as evidence. Every other `*.md` at the review root, and every `*-REPORT.md` below it, is a report the coverage check reads.

## Severity

Severity tells a reader where to look first. It is never an argument about truth.

**The default** is the most severe default among the claims mapped to the issue in `ISSUES.coverage.md`. For a design-level finding, use the claims it bears on directly.

| The claim | Headline | Supporting | Peripheral |
|---|---|---|---|
| not established | High | High | Medium |
| holds only in a narrower form | Medium | Medium | Low |

An issue mapped to no claim, or only to claims that hold, defaults to Low. A data-integrity finding at the rung of undisclosed discretion or worse is High, with that as its `severity-reason:`.

**A departure** gives the severity a careful editor would, with a one-line `severity-reason:` naming the fact that justifies it ("the narrower version is the paper's whole contribution"). The coverage check lists every departure. The fairness and prose passes never change severity.
