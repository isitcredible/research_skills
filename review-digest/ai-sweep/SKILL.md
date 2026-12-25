---
name: ai-sweep
description: "Sweep finished prose for machine-register language (stock AI filler, rhetorical scaffolding, fact-free sentences) and exposed plumbing (deliberation leak, process narration, pre-empted objections), footnotes and figure and table notes included. Use when asked to \"sweep for AI language\", \"de-AI this\", \"check the register\", or \"check for plumbing\", or for a pre-publication hygiene pass on anything going to a reader, including a structured file's rendered fields. Does not check facts or quotations."
---

# AI-language sweep

**What this does.** It reads finished prose that is going to a reader and finds two kinds of fault: sentences that sound machine-written, and sentences that expose the writer's own working (called *plumbing* below). It runs on its own over any prose, and it is also the prose check inside `review-digest`, where it began because model-drafted text kept its facts but still read as generated, even with a style guide in the brief. It produces a report and a worklist, which a judgement pass then resolves in place.

**How the two faults are handled.**
- The sweep writes no sidecar files except its scan cache and the keep record described below.
- Register items (the machine-sounding ones) the judgement pass may rewrite, with the facts preserved.
- Plumbing items the operator rules on.
- Nothing is ever cut silently. An unattended pass reports and does not cut.
- Look hardest in the footnotes and in the figure and table notes, where plumbing hides.

Register and plumbing are swept together because both need the same cold-eyed pass over a finished draft.

## What it does not do

The sweep judges how the prose reads and whose activity it narrates. It does not check facts, quotations, numbers, or attribution against their sources, and it does not judge the argument or the evidence. A sentence can pass the sweep and be false. Pair it with a fact-check where facts matter.

## Two fault classes, two tests

- **Register**: machine voice. This covers stock filler, evaluative adverbs in mid-sentence (sentence-initial ones are the operator's own usage), rhetorical scaffolding, and sentences about the document itself. The test is how the sentences *sound*.
- **Plumbing**: deliberation leak, meaning internal show-your-working that has leaked into the deliverable. The test is *whose activity is the subject*.
  - A finding, or a fact the reader needs, is a keeper.
  - Us, our analysis, our checking, or our worry is plumbing.
  - A plain declarative sentence can still be plumbing. That is why a phrase net alone does not do this job.

## The seven forms of plumbing

1. **Restatement apparatus**: a footnote or parenthetical that explains a trivial derivation, or reconciles two numbers a competent reader reconciles unaided. Write the number, cite the source, and stop.
2. **Rejected alternatives**: "we considered X but…", "an alternative specification would…", "one could instead…". The reader needs the choice made, not a tour of the ones dropped.
3. **Pre-empted objections**: "it might be objected that…", "this is not to say…", "we are not claiming…". This answers a referee who is not in the room.
4. **Interim hedging**: wording that was live only while a result was uncertain ("preliminary results suggest", "pending further checks", "this may change"). Once the result settled, the hedge is stale plumbing. A qualifier that says how far a statement reaches is a different thing and is never cut: "for the two series measured", "after 1880", "in the sample of exporters", "by the measured margin", "untested". Removing one changes what the sentence claims, usually to something the evidence does not support.
5. **Bug / process autopsy**: "after correcting an error in…", "an earlier version had…". The reader gets the correct number, not its bug history.
6. **Method worry narrated**: "there is a concern that…", "we were careful to…". This is reassurance about our own diligence.
7. **Self-narrating verification**: "we checked / verified / confirmed", "as we show", and citations with several locators that exist only to prove we looked.

## The law

Every sentence delivers a fact. No scaffolding, no self-credentialing, no evaluative filler, no sentences about the document itself, and no sentences whose subject is our deliberation. This is the negative side of a plain-prose discipline.

Voice mechanics, such as sentence length and where connectives sit, surface as notes, not fails. They are calibrated on the operator's byline register, and a swept document may not be in that voice.

## Running it

```sh
python3 <this-skill>/scripts/ai_sweep.py FILE
```

The sweep works in three layers over the prose a reader sees.

1. **Mechanical tells.** A regex net runs over every rendered line.
   - The stock phrases are a FAIL.
   - The plumbing phrase net (`plumb`) is a hypothesis tier, never a hard fail.
   - Unquoted sentences of prose over 30 words get a note, which does not fail.
2. **Register scan.** The passage scanner splits the file into passages. Each passage gets an `ai_register` score (0–3), a `fact_free_sentences` judgement, and a `deliberation_leak` probability, all against `--questions` (default `scripts/prose-questions.json`).
   - A register score ≥ `--threshold` (1.5) is a worklist FAIL.
   - A register score ≥ `--watch` (1.0) is a note.
   - A `deliberation_leak` ≥ `--plumb` (0.5) is a plumbing hypothesis.

   The scanner is optional and configured by the operator. `PASSAGE_SCANNER` names an executable taking `<scanner> scan FILE --questions BATTERY --output DIR --chunk-chars N --overlap N`, and nothing else is looked up. Without it, or with `--mechanical-only`, the sweep runs the mechanical tells only, prints INCOMPLETE, and exits nonzero. A mechanical-only pass is never the full gate, and the judgement pass must still run.
3. **The read.** The flags are hypotheses.
   - READ THE FOOTNOTES AND FIGURE/TABLE NOTES IN FULL, EVERY ONE. That is where plumbing hides: the mechanical pre-pass cannot see a footnote that politely reconciles two numbers.
   - For plumbing especially, the subject test is applied on the read, not by regex.

Scoping flags:

- `--skip-fields 'system_prompt|notes'`: a field-name pattern for lines that never render. A matching `field: |` / `field: >-` block scalar exempts its whole indented block. Sweep only what a reader sees.
- YAML frontmatter and `#` comments in `.yaml/.yml` are exempt without flags. Fenced code and `<style>`/`<script>` blocks are skipped.
- `--no-plumbing` turns off the plumbing axis altogether. `review-digest`'s `check_style.py` passes `--skip-fields` to exempt unrendered ledger metadata (`sources:`, `evidence:`) and `--no-plumbing` only because `check_style.py` and the digest's fidelity reader enforce the digest's own process-narration rules on the rendered text.
- `--mechanical-only`, `--warn-only`, `--rescan`, `--threshold`, `--watch`, `--plumb`, `--chunk-chars`, `--overlap`, `--timeout`, and `--retries`. The last two set the seconds per attempt and the number of extra attempts on the scanner. A stalled or incomplete scan fails the gate; it never hangs it.
- `--scan-dir` is a CACHE dir that the script owns. The default is `<file>/.style-scan/`.
  - An `.ai-sweep-owned` marker file gates every deletion.
  - A non-empty dir without the marker is never cleared. A fresh owned `scan-N` subfolder is used instead, so a content folder passed by mistake survives.
  - A symlinked dir must resolve to one the script created.

## The private-tree boundary

A target under the operator's personal tree never reaches the passage scanner. The engine detects it and runs mechanical-only, deliberately.
- The boundary is `AI_SWEEP_PRIVATE_ROOTS`: a colon-separated list of absolute paths, resolved like `PATH`.
- There is no built-in default. Set it for any tree whose text must stay off the scanner.
- The judgement read of such a file is then done by hand.

For a structured file, sweep only the fields a reader sees and skip the rest:

```sh
python3 <this-skill>/scripts/ai_sweep.py page.yaml \
    --skip-fields 'system_prompt|notes'
```

## The judgment pass — two dispositions

- **Register items the pass disposes of in place.** Either rewrite or keep.
  - **Rewrite** to prose that delivers facts. Register rewrites preserve every fact: numbers, claims, and severities do not move. The fix is usually deletion, since a scaffolding sentence loses nothing when cut.
  - **Keep** where the flag is a false positive. A keep is a ruling, so it is recorded in `<file-stem>.keeps.md` beside the target (for a review's `ISSUES.md`, in `ISSUES.exceptions.md`), one list item per keep, as `- `phrase` — <reason>`: the exact kept wording in `backticks` (a distinctive phrase, not a single word) plus a one-line reason.
  - The sweep reads that file. A flagged line or passage carrying the recorded phrase clears while the wording stands.
  - An entry with no reason clears nothing. The record binds to the text: change the wording and the keep no longer covers it.
- **Plumbing items the operator rules on.** Report each with its location, the verbatim text, which of the seven forms it is, and a proposed action:
  - CUT; or
  - REWRITE, giving the rewrite, with the finding as subject, in `~~strike~~` / `**bold**` markup.

  Never cut silently: it is the operator's prose, and a phrase can be legitimate. A KEEP ruling is recorded the same way, as a `backtick` phrase plus reason in `<file-stem>.keeps.md`, and clears while the wording stands.

**Who rules on plumbing items when no operator is present.**
- When `review-digest` calls the engine (its prose gate, through its `scripts/check_style.py`), the digest's own rules decide. The gate runs with `--no-plumbing`, and the digest's ledger rules govern process narration.
- Run on its own with no operator to answer, the sweep reports every plumbing item (location, verbatim text, form, and proposed action) and leaves the text as it stands. An unattended pass never cuts or rewrites a plumbing item and never records a KEEP for one. The report is the deliverable; the operator rules when they read it.
- Register items are still disposed of in place.

**A passage flagged on two axes at once**, a register note and a plumb hypothesis, carries two independent signals. Give it an explicit ruling on the read, rewrite or keep; never let it slide through. One such case was a maxim-and-application hinge ("a selection needs a stability argument, and the paper offers one"); the construction is now named in the level-2 criteria of the battery.

**The keepers line: do not over-cut.** What was done to the data stays; why we explored, worried, or checked goes.
- "Water cells were masked before estimation" is a keeper: the reader needs it to know what the number is.
- "The article does not report this figure: it is the index recomputed with the two measured series substituted, and it moves the trend in the article's favour" is a keeper. Where the text discusses someone else's work and uses a number that work does not contain, the reader must be told whose number it is, how it was made, and which way it cuts. That is a fact about the number, not narration of our checking; keep it short and keep it.
- A qualifier of scope is a keeper (form 4).
- "We explored a collinearity concern" is plumbing.

Two escape-closers:
- "It's disclosed, so it's fine" is not a defence. Plumbing that is technically disclosed still ships only our workings.
- A true derivation's home is the technical appendix or the project notes, never the deliverable.

**Exit status and the keep record.**
- The sweep exits 1 while any register fail stands or the register layer never ran. Plumbing hypotheses do not move the exit; they move to the report.
- `<file-stem>.keeps.md` is the suppress record (`ISSUES.exceptions.md` for a review's `ISSUES.md`). A keep not recorded there re-flags and fails on the next run. "Clean" means rewritten, consciously flagged, or ruled and recorded.
- The scan is cached while the file and the battery stand. Use `--rescan` after either changes.

## Where it sits

- **The engine is canonical here.** `review-digest`'s step-2 prose check calls it through its `scripts/check_style.py`, a shim that supplies the ledger battery, `--skip-fields` for unrendered ledger metadata, and `--no-plumbing` (process narration in rendered digest prose is enforced by `check_style.py`'s own rules and the fidelity read).
- **Where the folder lives.** This skill lives inside review-digest (`review-digest/ai-sweep/`), which finds the engine at `ai-sweep/scripts`. To use the sweep on its own, link or copy this folder into the skills directory.
- **Cut, but keep it somewhere.** Construction detail that the plumbing axis evicts from a deliverable belongs in a technical appendix or the project notes: "cut here, ensure it lives in the appendix", not delete.
- **Tests.** Tests for the engine's deterministic parts (the mechanical tell pass, the keep record, the scanner-missing path) are in `scripts/tests/`: run `python3 -m pytest -q -p no:cacheprovider scripts/tests` from this folder.
