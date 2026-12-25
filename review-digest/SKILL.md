---
name: review-digest
description: >-
  Compile a completed `review` run into the evaluator-facing issue ledger (`ISSUES.md`)
  and render it as a self-contained HTML digest — a ranked, categorized issue list for
  human evaluators. Use when asked to "make the reviewer digest", "write the issues
  file", "render the review", or produce an evaluator-facing version of a review.
metadata:
  version: "0.9.21"
---

# Review digest

Distils an audited review (`SYNTHESIS.md`, `analysis/claims/claim-ledger.csv`, stage reports, `HANDOFF.md`) into `ISSUES.md` and standalone `DIGEST.html` via `scripts/render_digest.py` (needs `mistune`). The renderer prints *"Produced by AI agents and not independently verified."* under the title (never write it in `ISSUES.md`). Updates/routing: `../review/references/coordinator-protocol.md` (compiling and the fidelity read = *analysis*; the fairness read = *verdict*); operator messages: `../review/references/reporting-to-the-operator.md`.

## Principles

- **A digest must be fair to the paper.** The reader will take each issue as a true statement about the article. An issue is fair when the article says what the issue says it says, the reason given supports the conclusion, the test fits the kind of claim, and the issue survives the answer the article itself gives (`../review/references/soundness.md`). A digest that faithfully repeats an unsound finding has failed, and so has one that turns a sound finding into an unsound one by compressing it.
- **Paper is the subject, never the review.** No rendered sentence narrates checking, re-runs, review files, IDs, status words, model/vendor names, or workflow choices. A limit of the review that the reader needs (a claim not tested in this review, a recalculation not independently repeated, what Caveats hold) is not narration: state it impersonally, as what is not known. Provenance stays in hidden `sources:`. Name sections by substance ("the wage simulation (Section 3.6, p. 48)", never "§3.6").
- **A number the paper does not report is introduced as one.** Where an issue uses a figure from a calculation made for the review, say that the article does not report it, say what was changed to get it, and say which way it cuts and where it leaves the result (the level as well as the change: "the gap falls from 12 to 1", not only "the gap falls by 11"): "The article does not recompute the index. With the two measured series substituted, its trend over the period rises from zero to 0.4 per cent a year, which favours the article's claim." This states a fact about the paper and is not narration of the review. One such sentence may introduce a table or a run of figures from the same calculation within one issue; another issue, the Summary, or the Assessment that uses the figure labels it again as a recalculation, in a phrase, since each is read by itself. A reader must never take a recalculation for the paper's own result, or be left to guess whether it helps the paper or hurts it.
- **A recalculation nobody repeated says so.** Where `SYNTHESIS.md` says that a figure rests on the review's first pass alone, the issue says that the recalculation has not been independently repeated, and its `evidence:` level is no higher than `plausible`.
- **Qualifiers that limit a finding are part of the finding.** "For the two series measured", "after 1880", "by the measured margin", and "untested" are not hedges to be trimmed. Cutting one turns a scoped finding into a general one that the evidence does not support. Shorten everything else first.
- **A title claims no more than its body.** Each issue title, `summary:` line, and Summary verdict says what the text beneath it says, with the same scope and the same strength of verb, and contradicts no other issue.
- **Extract, never re-decide.** Grades, kernels, and findings come from the handed-off files. The digest neither adds a finding of its own nor quietly drops or rewrites one it thinks is wrong: an error upstream goes to `ERRATA.md` and back to the audit (step 3).
- **Issues are failures; no scorecards.** No issue is opened for a check the paper passed, though evidence in the paper's favour that bears on an issue stays in that issue (step 1); state missing deposits as findings, and put in Caveats the review's own limits (`unverified-here`, `untested-here`, and the `open because:` line where the review's rating is `OPEN`); never count claims by grade ("Of 39 claims, 6 hold…"). A headline claim that holds is still named in the Summary, with its short verdict and no issue number: a reader shown only the failures cannot tell what stands. The Assessment weighs the evidence it holds on, and an assumption it rests on that nobody tested is a `Low` issue (Severity defaults) and not a Caveat, since it is a limit of the paper.
- **Concise, not telegraphic — no minimum:** As brief as the evidence allows without compressing prose into shorthand (no minimum words or issue count; target <= 2,500 rendered words for most papers; `--finalize` refuses > 4,000 words excluding References). Write plain, unpacked sentences rather than cramming numbers and qualifiers into parenthetical stacks to save words. Merge coupled findings; cross-reference ("see issue 3").
- **Readable & consistent:** Use a short Markdown table only when comparing several estimates or checks is clearer than prose; always state in plain English what quantity the table compares, use plain column headers and row labels, and state the takeaway rather than dropping an unexplained grid of numbers. In prose, report the baseline and the single decisive test at the deciding inference level — do not stack multiple parallel SE variants and method citations in one sentence (full ladders belong in `SYNTHESIS.md`). Spell out specialist shorthand on first use (e.g. cluster-jackknife, spatial-lag controls). Reserve code backticks for variable/file names and literal `*`/`_` — never wrap ordinary numbers, percentages, or *p*-values in backticks. Keep notation consistent within a digest (never mix `%` and `per cent`).

## Steps

Run from the review root; never edit upstream review files (`SYNTHESIS.md`, stage reports, generated ledgers) or another skill's files, and never run `audit-review` from this skill.

### 0. Check readiness
Read `HANDOFF.md` (or `--stale-check` if a digest exists). Cite only `HANDOFF.manifest.json` accepted inputs. `INTERIM` renders as preview only, and every preview prints "Preview: not final" at its top. Judge staleness by hashes. Contradictory review files or uncited finding-bearing evidence go to `ERRATA.md` — stop and tell the operator to re-audit. Run `../review/scripts/check_manifest.py --root <job>` before compiling: a hand-off can say `COMPLETE` over a soundness record that still has an open block, and finalization will refuse on it at the very end. If the script fails, stop and send the review back to the audit.

### 1. Write `ISSUES.md`
Compile strictly in the format below from `SYNTHESIS.md`, `claim-ledger.csv`, and the stage and module reports. Findings, grades, and recalculations come from those files: introduce none of your own.

- **Quotations.** The article's own words and numbers, and those of a work it cites, may be quoted with their pages to state the article's answer to an issue; where the synthesis lacks that answer, log it as a wording fault upstream (step 3). Open the article for every quotation you use and read its whole sentence and paragraph, so that the digest says of the paper only what the paper says; where two quotations are set against each other, confirm from the full sentences that they make different claims.
- **What must reach the digest.** Every non-holding `headline`/`supporting` claim and design-level finding. Inert peripheral slips may be omitted or grouped into one compact Low list; evidence in the paper's favour that bears on an issue is never what is left out.
- **Untested claims.** A claim that is not established because it was never tested is written as untested, never as failing or unsupported. A claim tested in part is described by what was tested and what was not.
- **Limits of the review.** A claim limited only by a test the review left unrun (`untested-here`) is covered in Caveats and is not an issue. A `supporting` or `peripheral` claim limited only by a source the review could not get (`unverified-here`) may be covered there too; a `headline` one gets its own issue.
- **An interested operator.** Where the job's files or the operator say that the review's operator or commissioner is an author of the article, or has another stated interest in it, Caveats say so in one plain sentence, because a reader weighs a review differently when it is of the reviewer's own work.

### 2. Run the two mechanical checks
Fix flags in `ISSUES.md` or record justified exceptions in **`ISSUES.exceptions.md`** beside the ledger until `check_facts.py` exits 0 and `check_style.py` reports no unresolved tells (without `PASSAGE_SCANNER` it exits 1 as incomplete, which finalization accepts as long as no tell is unresolved; the register read is then made in the fidelity read):
- **Facts (`scripts/check_facts.py ISSUES.md`):** matches quotations verbatim against primary sources (never review prose) and numbers against accepted files, flagging precision upgrades and elided quotes. A clean result shows that each quotation is in a primary source and each number somewhere in an accepted file, not that the number belongs to the quantity the sentence names (the fidelity reader checks that) or that the file is current: the script reads nothing under `bin/`, `work/bin/`, or `work/audit/before/`, but a superseded report left elsewhere lends its numbers unless the hand-off excludes it. Put no code backticks inside a quotation: the script reads them as part of the quoted text, and the match fails. In `ISSUES.exceptions.md`: (a) elided quotes — first 30 chars confirming no negation/qualifier dropped; (b) derived/outside numbers — backticked 15+-char phrase with inputs and reason; (c) quotes the PDF text layer breaks (damaged glyphs, or a sentence split by a figure or a column) — `image-confirmed` line naming backticked phrase and existing image/PDF path.
- **Prose (`scripts/check_style.py ISSUES.md`):** runs `ai-sweep` (optional `PASSAGE_SCANNER` if set; patterns only otherwise) plus checks on verification-success phrasing, bare `§`, and model/workflow leaks, and prints plain-language notes on IDs/labels/scorecards. Record false positives in `ISSUES.exceptions.md` as `- \`phrase (15+ chars)\` — reason`.

### 3. Render a preview and run the two fresh reads
Run `scripts/render_digest.py ISSUES.md` and fix any `RENDER` (leaked internal fields or literal Markdown) or length warnings. Once the scripts are clean, two fresh agents that did not compile `ISSUES.md` read it, the fairness reader first and the fidelity reader after it, since the second is given the first's file. They are separate agents because they need different things in front of them. Each keeps any scratch file under `work/digest/` and deletes nothing by pattern outside the job folder, where a wildcard can match another job's files (`../review/references/coordinator-protocol.md`). If no fresh agent can be started, say so in the final message and leave the digest a preview.

**(a) The fairness read: the digest against the paper.**

*What the reader is given.* The published article (with its appendix), `ISSUES.md`, `../review/references/soundness.md`, the section "What each kind of claim owes" of `../review/references/design-matrix.md` (copy that section to `work/digest/kinds-of-claim.md` and give the reader the copy), and step 3(a) of this file. It is given nothing else from the review: no `SYNTHESIS.md`, ledger, or stage report. Brief it with each file's exact path, and with the hash that `scripts/render_digest.py ISSUES.md --issues-hash` prints for the text it is to read, so that it has no need to list the job folder or the skill folder. A reader who has the synthesis open will find the digest faithful to it and stop there, and an error already in the synthesis would pass. It may open a work the article cites where the job holds a copy, the author's own earlier work included; where an issue turns on a source it has not seen, it says so in the block. `soundness.md` and the copied section point to other files of the review skill, which it is not given and does not need; where a ruling would turn on one, it says so in the block too.

*How it reads.* It reads the article in full first, and ignores the unrendered lines of `ISSUES.md` (`severity-reason:`, `evidence:`, `sources:`). The `severity:` and `ground:` labels are shown to the reader, `ground:` as "Error" or "Design & reach" (`none` shows no label): under `wording:` it says whether "Error" is used only of a mistake of fact, data, code, arithmetic, or citation, since calling a limit of design an error is among the most unfair things a digest can do.

*What it writes.* For each issue, for the Summary, and for the Assessment, it answers the questions of `../review/references/soundness.md` and writes `work/digest/fairness-read.md` with one block per issue:

```markdown
### <n>. <issue title>
ruling: fair | reword | unsound
reading: does the article say this, in the full sentence and paragraph?
reasoning: does the reason given support the conclusion?
fit: does this kind of claim owe this test?
reply: the article's strongest answer, with page, and whether the issue survives it
wording: title against body; qualifiers; untested against failing; any number the article does not report, and whether it is introduced as such with its direction
```

Every line of a block is filled in, and `reading:` or `reply:` gives a page (`p. 4`); `--finalize` refuses a block without them. An answer may run over several lines. The five lines carry all seven questions: strength and scope, the review's calculations, and consistency are answered under `wording:`.

- `fair`: the issue can stand as written.
- `reword`: the finding stands on a reason the issue already gives, once a sentence, qualifier, label, or missing reply is put right. A title that overstates its own body is `reword` where the central reason stands. Say what to change, and test your own replacement against the article before proposing it: a proposed wording is as able to misstate the paper as the one it replaces. An issue that leaves out the strongest answer the article prints, but survives it, is `reword`; a lesser answer left out is a fault only where knowing it would change how a reader judges the issue. A loose wording is judged the same way: it is `reword` where it has the article say what it does not say or would change how a reader judges the issue, and otherwise a note under `wording:` that leaves the ruling `fair`. A result the article prints, or one in a work it cites for the point, counts as its answer whether or not the authors argue from it, and the issue then says that the article prints it, not that the authors argue it.
- `unsound`: the title or a central reason misstates the article or does not support the conclusion, or the issue does not survive the article's own answer. Say what, if anything, survives and on what ground.

Where an issue has several parts, rule on it by its title and central reason, and name each part at fault. The Summary and the Assessment each get a block of the same kind, headed exactly `### Summary` and `### Assessment`, with a ruling and at least 15 words saying what was checked and any sentences at fault; the five lines are not required there. Each issue's block carries the issue's number as in `ISSUES.md`; the block of an issue since removed is deleted. Where a change of severity reorders the issues, the compiler renumbers the issues, their cross-references, and these block headings together, a mechanical edit that touches no ruling, and the readers stamp as for any change.

Working notes for this reader:
- Cite the article's printed page numbers. Where a number matters, read it from the page image: the text layer of a PDF can drop numerals.
- Test an issue against the article's own printed tables and figures wherever they allow it, and show the arithmetic in the block. It tests the issue and goes no further: no figure worked out in this read enters the digest unless the review holds it, because nobody has checked it, and the fidelity reader takes out of a proposed wording any figure found in neither the review nor the article.
- This reader cannot judge whether a recalculation is right, having neither script nor data. It checks that each is introduced as one (a sentence may cover a table or a run of figures) and that its direction is given, and it lists what it could not check in that issue's `wording:` line. Whether the calculation is valid is the audit's question.
- A comment on the order of the issues is advice to the compiler. An issue that changes is rated again from the severity table. This reader does not rule on severity.

It also says, in the `### Assessment` block, whether the order of the issues matches what matters most for the article's main claims. The same bar applies in both directions: most issues of a careful review are fair, and the read is not a defence of the paper. Where the Summary or the Assessment credits the article with more than its printed evidence supports, that block is ruled `unsound`. A fault visible in the article and absent from the digest is listed under a final heading `### Missing`, which takes no ruling and holds one fault to a list item, or the one word `None`, and nothing else but the stamp: `--finalize` prints every paragraph under it as a fault. The fidelity reader looks for each in the synthesis and, where it is not there, logs it in `ERRATA.md` as finding-bearing, because only the audit can rule on whether the review missed a fault, and says in its own file what became of each.

The file ends with the stamp `issues-sha256: <hash>`, the hash given in the brief for the text read.

*A second read.* After corrections, the reader of the changed issues (with the Summary and the Assessment wherever something they summarize changed) is told which passages changed, and rewrites each such block's five lines for the text as it now stands. Where a block first ruled `reword` or `unsound` is now fair, it changes the ruling to `fair` and adds a last line `corrected: <the first ruling> — <what changed>`; a block that was `fair` and stays `fair` takes no such line. A fault under `### Missing` that the digest now states is removed from the list (`None` where none remains): the fidelity reader's file keeps the record of it. The reader then writes the new stamp, unless the changed wording is its own proposal: nobody stamps wording they wrote, so a fresh reader given the same inputs and `work/digest/fairness-read.md` reads those passages and stamps.

**(b) The fidelity read: the digest against the review.** This agent is given `ISSUES.md`, `SYNTHESIS.md`, `claim-ledger.csv`, `work/digest/fairness-read.md`, the output of `check_facts.py`, and the article with the job's copies of the works it cites, which it opens whenever it must say what a passage means; it proposes no wording about a passage it has not opened. It may search the review's other files to find where a slip is repeated, and at a second read it is also given `ERRATA.md` and told which passages changed. It writes `work/digest/reader-check.md`:
- **Bottom line and coverage:** the digest matches the lead and conclusions of `SYNTHESIS.md` without softening or hardening them, and every non-holding headline or supporting claim and design-level finding is covered at proportionate severity.
- **Carried over intact:** every qualifier that limits a finding in `SYNTHESIS.md` is still in the digest; each title, `summary:` line, and Summary verdict claims no more than its body; no noun has been swapped for a stronger one.
- **Facts and attributions:** quantities match their sources (no level/rate or %/pp mix-ups); each number in the `check_facts.py` output attaches to the quantity the sentence names; every whole number under ten is checked by hand, since the script checks those only where a unit follows; recalculations are introduced as such; material exceptions sit beside conclusions; external works are in References.
- **Motive:** no motive or intent attributed without documentary evidence (timing or asymmetry is not motive); rewrite descriptively.
- **Readability:** plain, unpacked prose about the paper, a clear order, scannable summaries, a real evaluative synthesis in the Assessment and not a list of issue numbers, and a bigger-picture **What we know**. Where `check_style.py` ran without a passage scanner, this reader also reads the prose for machine-sounding register and records that it did.
- **Missing:** for each fault the fairness read lists under `### Missing`, whether the synthesis covers it, and where, or that it was logged in `ERRATA.md` for the audit. Where the synthesis covers it and step 1 requires it in the digest, or a reader who lacked it would judge an issue or a claim differently, the digest introduced the fault by leaving it out: ask for it where the synthesis's finding belongs, an issue where the claim does not hold and the Summary or the Assessment where it does. Write this under a heading or a line that begins `Missing`, and keep the answer once the fault is mended. `--finalize` prints every fault listed, so that none passes unseen, and refuses while the fairness read lists one and this file does not answer.

**Where each fault is fixed.** For every `reword` or `unsound` ruling in the fairness read, the fidelity reader finds the corresponding passage of `SYNTHESIS.md` and says where the fault entered. The compiler makes the fixes in `ISSUES.md`; the fidelity reader, who has compared the passage with the review, writes the `ERRATA.md` entries.
- *Introduced by the digest* (the synthesis has it right: a dropped qualifier, an inflated title, an unlabelled recalculation, a misread quotation): fix it in `ISSUES.md`.
- *A wording fault upstream* (the synthesis has the same slip, and putting it right leaves the finding's conclusion and reason as they are: a qualifier restored, a recalculation labelled, the article's answer added to a finding that survives it, a sentence removed that the finding does not rest on): fix it in `ISSUES.md` and log it in `ERRATA.md` with `finding-bearing: no`, naming every review file that repeats the slip (the synthesis, the ledger, the chain map, the stage and challenge reports, the audit's soundness record), so that the next audit carries the correction into each. Where it is in doubt whether the correction leaves the conclusion and the reason as they were (the reason for the grade, and for the claim's kind, which sets the test it owes), log it as finding-bearing, as in the next case: the audit then rules on it, and a changed reason is not left for nobody to decide.
- *An unsound finding upstream* (the synthesis or ledger gives the same conclusion for the same failed reason, or the finding does not survive the article's answer): do not fix it here and do not ship it. The digest extracts and cannot re-decide a finding.
  - Log it in `ERRATA.md` as finding-bearing (`FOR-AUDIT-REVIEW`).
  - This applies to one part of an issue as it does to a whole one: where a row, item, or sentence is unsound upstream and the rest of the issue is sound, log that part, take it out of the preview (a preview never shows a reader a statement known to be wrong), and say in the erratum what was taken out, so that the audit decides whether it returns. Where what is taken out is a whole issue, the other issues keep their numbers: cross-references and the fairness blocks are matched by number, and the digest is recompiled once the audit has ruled.
  - Make the other fixes that do not turn on what the audit will decide, finish both reads on the rest, and leave the digest a preview; a fix that depends on wording the audit is about to settle is made once, from the corrected review. Then tell the operator plainly that the review goes back to `audit-review`, which sends the finding to the verdict stage. The digest is recompiled from the corrected review.
  - An issue goes back to the audit once. Where the audit has already answered the point (a closed erratum with its `resolution:`), give the fairness reader that resolution with the issue, since it cannot otherwise see why the finding was kept; if the reader still rules the issue unsound, leave the digest a preview and put both positions to the operator.

The fidelity reader's own points are handled the same way: the compiler makes each correction, or writes under it in `work/digest/reader-check.md` why not, and the reader says at its next read whether it accepts the reason. Where the two readers pull against each other (the fidelity reader asks for a sentence that the fairness reader rules unfair), the fairness reader's ruling governs fairness: the wording it accepts is used, and the fidelity reader checks that wording against the synthesis and, where the synthesis says otherwise, logs the fault upstream as above.

After the fixes, the changed issues are read again. The fairness reader, or a fresh agent given the same inputs and that reader's file (always a fresh one where the new wording is that reader's own: **Stamp** below), reads them as step 3(a) says under "A second read". The fidelity reader then reads the changed passages: it leaves its earlier points as the record and writes under each whether the change was made and whether it accepts it. A correction can bring in a new fault, so change as little as the ruling asks, and expect a second round.

- Rounds are counted for each block, not for the digest. A block is corrected at most twice after its first ruling; if it is still not `fair` after the second correction, stop, leave the digest a preview, and tell the operator which blocks are not `fair` and why.
- A re-reading made only to stamp text that did not change is not a round.
- Finalization needs every block at `fair`, or closed by the operator's decision as described below, so a `reword` left standing blocks it.
- The two corrections are for wording. Where the reader rules an issue `unsound` and the compiler disagrees, the ruling is not argued round again: the digest stays a preview, and the operator is told the reader's position and the compiler's in plain words.

**When the operator decides a dispute.** If the operator sides with the reader, the change is made, here or upstream through the audit, and the reader updates its block in the ordinary way. If the operator keeps the issue as it stands, write `operator: keep — <their reason> (<yyyy-mm-dd>)` in the block, beneath the reader's unchanged ruling, and add to the digest's Caveats a sentence that says an independent reader disputed the issue and on what ground. Both readers read that sentence and stamp again, as for any change. `--finalize` accepts a `reword` or `unsound` block with that line beneath its ruling, and refuses where the Caveats then say nothing. Nobody rewrites the ruling itself: the reader did not change it, and the Caveats let the digest's own reader weigh the dispute. Write the line only from a message the operator sent about this dispute, with the reason they gave. An unattended run never writes it: the dispute is undecided, and the digest stays a preview.

**Stamp.** Each read ends its file with `issues-sha256: <hash>`, the hash printed by `scripts/render_digest.py ISSUES.md --issues-hash` for the text it read. A first read that asks for changes is therefore stamped for a text about to be replaced. If `ISSUES.md` changes afterwards, the changed passages are read again, what was checked is recorded, and the new hash is written, under one rule: nobody stamps wording they wrote, because the author of a sentence is not the judge of whether it changed the meaning. The compiler therefore never writes a stamp. A reader writes the new stamp in its own file where the changed wording is someone else's; where the wording is that reader's own proposal, a fresh agent given the same inputs reads the changed passages and writes the stamp in that file.

### 4. Finalize and report
Run `scripts/render_digest.py ISSUES.md --finalize`. It re-runs `check_facts.py` and `check_style.py`, and refuses on any of these:
- *The audit:* an unfinished audit; an audit with no soundness record, with a finding of `SYNTHESIS.md` that has no block in it, with no `### Whole review` or `### Opening section` block, or with a ruling still open (a block the operator closed with `operator: keep` is not open, and may not stand beside `Replication: TRUSTWORTHY`); `Replication: UNSOUND`; `Replication: OPEN` with no `open because:` line; an unaccepted source; an open finding-bearing erratum.
- *The checks:* a failing check; leaked markup; more than 4,000 words.
- *The two reads:* a missing or out-of-date fairness or fidelity read; a fairness read lacking a block for any issue, the Summary, or the Assessment; an issue's block with an empty line or no page; a Summary or Assessment block of under 15 words; any fairness ruling other than `fair` that has no `operator: keep` line beneath it; a fidelity read of under 40 words; a fault listed under the fairness read's `### Missing` that the fidelity read does not answer.

The script confirms that the two reads were made and how they ruled; it cannot tell whether they were right. A preview with an open finding-bearing erratum reports `STALE` however recently it was rendered. Make `--finalize` and `scripts/render_digest.py ISSUES.md --stale-check` (`CURRENT`) your very last commands — any later edit to `ISSUES.md` or a cited source/log makes `DIGEST.html` stale and requires re-running `--finalize` before sending the plain final message naming `DIGEST.html`.

**New evidence on a finished digest:** after `audit-review`'s short path, edit only the affected issues, Summary, and Assessment, re-run both checks, run both fresh reads on the changed issues, and finalize.

## Errata (`ERRATA.md`)

Append-only (`### <Title>`, `status: open|closed`, `finding-bearing: yes|no`, `resolution:` when closed):
- **Mechanical slip or wording fault upstream** (`finding-bearing: no`, `old → new`): fix in `ISSUES.md` and log with `status: open`, which does not block finalization, because the digest as corrected is right and the slip changes no finding's conclusion or reason; the digest stays final, the final message says that the review's own files still carry the slip, and the next audit carries the correction upstream and closes the entry.
- **Finding-bearing contradiction, or a fault the fairness read lists as missing that the synthesis does not cover** (`finding-bearing: yes`, a line `route: FOR-AUDIT-REVIEW`, `file · loc · old → new`, or for a missing fault what the article shows and where): blocks `--finalize` until re-audited; tell operator plainly.
- **Operator call** (`FOR-OPERATOR`): present plainly without exposing the label.

## Strict `ISSUES.md` format

```markdown
---
paper: <Authors> <year>, "<Short title>" (<Journal>)
status: COMPLETE | INTERIM | BLOCKED   # internal
date: <yyyy-mm-dd>                     # optional; the date of the digest
---

## Summary
Orientation + **Headline claims under review** (`**Claim:** short verdict (issue N).`, <= 250 words).

## Issues                              # required even when empty

### 1. <Issue title>
severity: High|Medium|Low
severity-reason: <one line>            # only when departing from default; internal
ground: error|reach|none               # renders as Error or Design & reach; none (no failing claim) shows no label
category: <Research design|Data & measurement|Statistical inference|Reproducibility|
           Framing & claims|Reporting>
evidence: established|strong|plausible|unresolved   # internal
summary: <one crisp sentence, <= 30 words; renders on collapsed card>
sources: <;-separated paths relative to review root; internal>

First sentence: what the issue means for the paper's claim. Then the decisive numbers (using a brief, clearly introduced table only when it clarifies comparisons), saying of any figure the paper does not report that it is a recalculation and which way it cuts; then the authors' strongest answer from the paper, and why the issue survives it. Code spans for `*`/`_`; HTML renders plain Markdown without KaTeX (use Unicode/code spans, never `$...$`). Guide: High <= 220w, Med <= 150w, Low <= 90w (shorter is fine when the evidence is simple, and an issue that merges several findings may run longer; never compress plain English into shorthand to hit a count). These are guides and the 4,000-word ceiling is not: where they pull against each other, keep every limiting qualifier and the article's reply, and find the room by merging coupled issues and grouping inert slips into one Low list.

## Assessment
Plain-English synthesis (about 200–350 words for a multi-issue paper; shorter if only
1–2 issues): explain what the paper's argument comes down to, separate errors from
limits of design and reach (write "error", not "verified error", which `check_style.py`
flags as a report of checking), weigh which failures are decisive and which are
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

**Order:** the finding the opening section of `SYNTHESIS.md` leads with first (nothing else in the synthesis's own ordering or numbering decides); then `High` > `Medium` > `Low`, and within a severity by how much each issue removes from the paper's main claims, then paper order (an issue of lower severity precedes one of higher severity only when the higher one directly depends on it). Leading the synthesis does not make an issue `High`: its severity comes from the table below like any other. Where the lead is not the most severe issue, the Assessment says in a sentence why it comes first (it limits the paper's main conclusion most).

**Severity defaults.** An issue takes the severity the table below gives its most severe mapped claim. Severity follows the evidence and has no quota: a paper may have no `High` issue or several. Merge coupled findings, and demote secondary limits of reach, so that `High` marks what a reader most needs to know.

- **No failing claim** (an unexplained anomaly in the data, a gap in disclosure): `Low`. Its `ground:` is `error` for a verified mistake, `reach` for a statement that goes beyond its evidence, and `none` where it is neither, so that an anomaly nobody has explained is not labelled an error or a limit of design. A verified error in an exhibit that bears on no failing claim is not held to `Low`: rate it by what a reader of the exhibit would be misled about, and say what that is in a `severity-reason:` line.
- **A claim that holds but rests on an assumption nobody tested:** `Low`.
- **Integrity:** undisclosed discretion that changes a headline result materially under the defensible alternative is `High`, and so is misrepresentation or fabrication touching a headline. Discretion that leaves the result where it was is rated by the table.
- **Limits of the review, not of the paper:** a claim limited only by a test the review left unrun (`status` `untested-here`) is not an issue, because the review found nothing against it: it goes in Caveats, which say that the claim was not tested in this review. A claim limited only by a source the review could not get (`unverified-here`) that is given an issue is rated one step lower than the table gives, starting from the column the claim would otherwise take, and its issue says "not tested in this review".
- **Limits of the paper:** a claim for which the paper offers no evidence of the kind it owes, and which the review could not test either (`status` `untested`), keeps the severity in the table, and so does one whose materials the authors did not deposit (`unverifiable`), since a paper should not gain by offering less. The exception is a paper to which no deposit policy applied (the journal and year, or restricted data), where the issue says so and drops one step.
- **Any other departure** is allowed where the table misstates what the issue removes from the paper's main claims, and carries a `severity-reason:` line that says why.

Write "untested", never "fails".

In the table, a *verified error or core design break* is a fault that, taken alone, removes the claim or the evidence for the whole of it: an error in the deciding number, or a design that cannot establish the claim over all or most of the period, sample, or margin it is stated for. *Secondary reach* is a claim stated more widely or more strongly than its evidence, which still supports a narrower version of it. A verified error that changes the sign, or most of the size, of a number the `headline` claim states takes the first column, however much of the claim survives, so it is never `Low` without a `severity-reason:` line. If any other fault fits both, ask how much of the claim as stated survives it. Little or none: the first column. Most of it: the second. Where no narrower version survives, the first column applies: a `headline` claim graded `not established` therefore starts in the first column, and the adjustments above then apply; the `not established` cell of the second is for `supporting` claims.

| Claim grade | Headline (verified error or core design break) | Headline (secondary reach) or Supporting | Peripheral |
|---|---|---|---|
| `not established` | High | Medium | Low |
| `narrower` | Medium | Low | Low |

**Apparatus** (never report-class): `ISSUES.md`, `ISSUES.exceptions.md`, `ERRATA.md`, `CHANGELOG.md`, `HANDOFF.md`, `HANDOFF.manifest.json`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `MEMORY.md`, `00_INTAKE.md`, `PROGRESS.md`.
