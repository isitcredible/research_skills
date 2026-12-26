---
name: review-digest
description: >-
  Compile a completed `review` run into the evaluator-facing issue ledger (`ISSUES.md`)
  and render it as a self-contained HTML digest — a ranked, categorized issue list for
  human evaluators. Use when asked to "make the reviewer digest", "write the issues
  file", "render the review", or produce an evaluator-facing version of a review.
metadata:
  version: "0.9.24"
---

# Review digest

Distils an audited review (`SYNTHESIS.md`, `analysis/claims/claim-ledger.csv`, stage reports, `HANDOFF.md`) into `ISSUES.md` and standalone `DIGEST.html` via `scripts/render_digest.py` (needs `mistune`). The renderer adds *"Produced by AI agents and not independently verified."* under the title (never write it in `ISSUES.md`). Agent tiers: `../review/references/coordinator-protocol.md` (compiling & fidelity read = *analysis*; fairness read = *verdict*). Operator chat: `../review/references/reporting-to-the-operator.md`.

## Principles

- **Fair to the paper (`../review/references/soundness.md`):** every issue must accurately reflect the article, follow logically, apply a fitting test, and survive the article's reply. Never turn a sound finding unsound by compression.
- **Paper is the subject, never the review:** no rendered narration of checking, re-runs, review files, IDs, status words, model/vendor names, or workflow choices. State review limits impersonally as what is not known; keep provenance in hidden `sources:`. Name sections by substance ("the wage simulation (Section 3.6, p. 48)", never "§3.6").
- **Label every recalculation:** where an issue uses a number the paper does not report, state that the article does not report it, what was changed, which way it cuts, and the level as well as change ("the gap falls from 12 to 1"). One sentence may introduce a table/run within one issue; re-label briefly in Summary, Assessment, or any other issue citing it. If `SYNTHESIS.md` marks a recalculation as first-pass only, state it has not been independently repeated and cap `evidence:` at `plausible`.
- **Keep limiting qualifiers & honest titles:** never trim scope qualifiers ("after 1880", "untested") to save words. Compression may trim repeated numbers and secondary SE ladders, never distinct verified mechanisms, data corruptions, or structural identification facts carried in `SYNTHESIS.md` (keep at least a crisp one-line summary in the relevant issue or the grouped verified-errors issue). Titles, `summary:` lines, and Summary verdicts claim no more than their bodies and never contradict one another.
- **Extract, never re-decide:** findings, grades, and kernels come strictly from handed-off files; route upstream errors to `ERRATA.md` (step 3).
- **Failures, not scorecards:** open no issue for passed checks (keep favourable evidence inside relevant issues), but never drop verified coding, data-construction, or exhibit-reporting errors merely because repairing them leaves a headline unchanged—group non-headline verified errors into one compact `Low` (or `Medium` when an exhibit is materially misstated) roll-up issue or table. Never count claims by grade ("Of 39 claims…"), state missing deposits as findings, put review limits (`untested-here`, `unverified-here`, `open because:`) in Caveats, name holding headline claims in Summary with short verdicts and no issue number, and treat untested assumptions behind a holding claim as a `Low` issue.
- **Concise & readable:** no minimum length; target $\le 2{,}500$ rendered words (`--finalize` refuses $> 4{,}000$ excluding References). Write unpacked plain sentences; merge coupled findings; cross-reference ("see issue 3"). Use short tables only when clearer than prose, with plain labels, stated quantity, and takeaway. Report baseline + single decisive test at the deciding level (leave full SE ladders in `SYNTHESIS.md`). Spell out specialist terms on first use; reserve code backticks for variable/file names and literal `*`/`_` (never plain numbers or *p*-values); never mix `%` and `per cent`.

## Steps

Run from the review root; never edit upstream review files (`SYNTHESIS.md`, stage reports, ledgers) or other skills, and never run `audit-review` here.

### 0. Check readiness
Read `HANDOFF.md` (or `--stale-check` if a digest exists). Cite only `HANDOFF.manifest.json` accepted inputs; judge staleness by hashes. `INTERIM` renders preview only ("Preview: not final"). Run `../review/scripts/check_manifest.py --root <job>` first: if it fails, or if review files contradict each other or omit finding-bearing evidence, log in `ERRATA.md` and send back to `audit-review`.

### 1. Write `ISSUES.md`
Compile strictly in the format below from `SYNTHESIS.md`, `claim-ledger.csv`, and stage/module reports without introducing new findings or recalculations.
- **Quotations:** open the article (and cited works) for every quote, reading its full sentence and paragraph; confirm contrasting quotes actually make different claims. Include the paper's reply with page (if absent from synthesis, log upstream wording fault).
- **Coverage:** include every non-holding `headline`/`supporting` claim, every design-level finding, and a compact grouped `Low` issue (or table) recording all remaining verified `formula-map` mismatches, data-construction errors, and exhibit contradictions from `SYNTHESIS.md`'s `Data integrity` and `Findings` (omit only inert typos; never drop verified code/data bugs or favourable evidence bearing on an issue).
- **Untested vs review limits:** write untested claims as "untested", never "fails"/"unsupported". Put `untested-here` (and `supporting`/`peripheral` `unverified-here`) in Caveats; `headline` `unverified-here` gets an issue.
- **Interested operator:** if the operator/commissioner is an author or has a stated interest, state so in one plain sentence in Caveats.

### 2. Run the two mechanical checks
Fix flags or record justified exceptions in `ISSUES.exceptions.md` until `check_facts.py` exits 0 and `check_style.py` reports no unresolved tells (without `PASSAGE_SCANNER`, `check_style.py` exits 1 as incomplete, which `--finalize` accepts if no tell is unresolved and the fidelity read checks register):
- **`scripts/check_facts.py ISSUES.md`:** matches quotes verbatim against primaries (no code backticks inside quotes) and numbers against accepted files (note: verifies presence, not attribution; `HANDOFF.md` must exclude superseded reports outside `bin/`/`work/bin/`/`work/audit/before/`). Exceptions in `ISSUES.exceptions.md`: (a) elided quotes — first 30 chars confirming no negation/qualifier dropped; (b) derived/outside numbers — backticked 15+-char phrase with inputs and reason; (c) broken PDF text layer — `image-confirmed` line with backticked phrase and existing image/PDF path.
- **`scripts/check_style.py ISSUES.md`:** runs `ai-sweep` plus checks on verification-success phrasing, bare `§`, model/workflow leaks, and ID/label/scorecard notes. False positives: `- \`phrase (15+ chars)\` — reason`.

### 3. Render preview and run the two fresh reads
Run `scripts/render_digest.py ISSUES.md` and fix any `RENDER` or length warnings. Then run two separate fresh agents (neither compiled `ISSUES.md`), fairness reader first and fidelity reader second. Keep scratch in `work/digest/`; never delete by wildcard outside the job folder. If no fresh agent can start, leave a preview and say so.

**(a) The fairness read: the digest against the paper.**

*Inputs.* Give ONLY: the published article (and appendix), `ISSUES.md`, `../review/references/soundness.md`, a copy of "What each kind of claim owes" from `../review/references/design-matrix.md` saved to `work/digest/kinds-of-claim.md`, step 3(a) of this file, and the exact hash from `scripts/render_digest.py ISSUES.md --issues-hash`. Give NO `SYNTHESIS.md`, ledger, or stage reports (and brief exact paths so the reader need not list folders). It may open job copies of works the article cites; if a ruling turns on an unseen source or reference file, say so in the block.

*How to read.* Read the article in full first. Ignore unrendered fields (`severity-reason:`, `evidence:`, `sources:`). Check `ground:` (`Error` vs `Design & reach`; blank for `none`) under `wording:`, verifying "Error" is used strictly for mistakes of fact, data, code, arithmetic, or citation. Cite printed page numbers; check load-bearing numbers on page images; test issues against printed tables/figures showing arithmetic in the block (never inject unchecked reader arithmetic into the digest); check that recalculations are introduced as such with direction (a single introducing sentence may cover a table or run of figures within one issue; note what could not be verified without scripts/data); do not rule on severity (ordering comments are advice).

*Output (`work/digest/fairness-read.md`).* Apply `../review/references/soundness.md`, writing one block per issue (matching `ISSUES.md` numbers; delete removed issues' blocks; renumber mechanically with cross-references if severity changes order; where an issue has several parts, rule on it by its title and central reason and name each part at fault):

```markdown
### <n>. <issue title>
ruling: fair | reword | unsound
reading: does the article say this, in the full sentence and paragraph?
reasoning: does the reason given support the conclusion?
fit: does this kind of claim owe this test?
reply: the article's strongest answer, with page, and whether the issue survives it
wording: title against body; qualifiers; untested against failing; ground label; recalculation attribution and direction
```

Every line must be filled, with a printed page (`p. 4`) in `reading:` or `reply:`.
- `fair`: stands as written (minor phrasing notes stay under `wording:` if they would not misstate the paper or alter reader judgement).
- `reword`: core reason stands once a sentence, qualifier, label, overstating title, or missing material reply is fixed (any result printed in the article or a work it cites counts as a reply, stated as printed rather than argued if unargued). **Specify what is wrong and what the revision must say, without drafting replacement copy**, so the compiler writes the prose and you can verify the fix without spawning another full-paper reader.
- `unsound`: title or central reason misstates the article, fails logically, or fails the article's own reply; state what survives, if anything, and on what ground (again without drafting replacement copy).

Also write `### Summary` and `### Assessment` blocks (ruling + $\ge 15$ words checking accuracy, both directions — rule `unsound` if Summary or Assessment credits the paper beyond its printed evidence — and whether issue order matches impact on main claims; the five lines are not required). End with `### Missing` (no ruling: one bullet per fault visible in the article and absent from the digest, or the single word `None` — nothing else before the stamp) and `issues-sha256: <hash>`.

*Second read.* On changed issues (plus Summary/Assessment if affected), rewrite the five lines for the current text; change resolved `reword`/`unsound` blocks to `fair` and add `corrected: <first ruling> — <what changed>`; remove resolved items from `### Missing` (`None` if empty); update `issues-sha256: <hash>`. Only if the compiler adopted a reader-proposed sentence verbatim or near-verbatim must a fresh fairness reader — given the same isolated inputs plus `work/digest/fairness-read.md` — verify and stamp.

**(b) The fidelity read: the digest against the review.**

Given `ISSUES.md`, `SYNTHESIS.md`, `claim-ledger.csv`, `work/digest/fairness-read.md`, `check_facts.py` output, and the article + job copies of cited works (plus `ERRATA.md` on second read; open passages before requesting changes, stating what is wrong without drafting replacement copy; may search review files for repeated slips). Writes `work/digest/reader-check.md` covering:
- **Bottom line & coverage:** matches `SYNTHESIS.md` lead/conclusions without softening/hardening; covers every non-holding headline/supporting claim, every `D`-finding, every verified `Data integrity` / `formula-map` error, and every distinct mechanism, sample omission, or structural fault supporting a kept issue (flagging any verified mechanism or coding/data bug that compression silently dropped from `SYNTHESIS.md`).
- **Carried over intact:** all limiting qualifiers preserved; titles/`summary:`/Summary verdicts match bodies; no strengthened nouns.
- **Facts & attributions:** quantities match sources (no level/rate or %/pp mix-ups); every `check_facts.py` number and every whole number under 10 attached to the right quantity; recalculations labelled; material exceptions beside conclusions; external works in References.
- **Motive & readability:** no unverified motive/intent; plain unpacked prose, real Assessment synthesis, bigger-picture **What we know**, and register check if `check_style.py` ran without a scanner.
- **Missing (`Missing` heading/line):** account for every fairness `### Missing` item — if `SYNTHESIS.md` covers it, state where (and ask the compiler to add it if step 1 requires it or omitting it would alter reader judgement); only if `SYNTHESIS.md` does not cover it, log in `ERRATA.md` as `finding-bearing: yes`. Keep answers after mending.

**Fault routing, re-reads, and stamps.** For each fairness `reword`/`unsound`, the fidelity reader checks `SYNTHESIS.md` to locate its origin and writes any `ERRATA.md` entries; the compiler edits `ISSUES.md`:
- *Digest-introduced:* fix in `ISSUES.md`.
- *Upstream wording fault* (same slip in synthesis; fixing leaves conclusion and reason unchanged): fix in `ISSUES.md` and log in `ERRATA.md` (`finding-bearing: no`, listing every review file repeating the slip; when in doubt whether reason/kind changes, treat as finding-bearing).
- *Upstream unsound finding* (synthesis shares failed conclusion/reason or ignores decisive reply): never fix here or ship. Log in `ERRATA.md` (`finding-bearing: yes`, `route: FOR-AUDIT-REVIEW`). If only part of an issue is unsound, strip that part from the preview and note it in the erratum; if a whole issue is stripped, keep other issue numbers unchanged. Finish unrelated fixes, leave a preview, and send back to `audit-review` (once per issue: if audit already closed the erratum with a `resolution:`, give that resolution to the fairness reader; if still `unsound`, leave a preview for the operator).

Compiler resolves fidelity points or explains under each in `reader-check.md`; where the two readers conflict on fairness, fairness governs and fidelity logs any divergence from synthesis in `ERRATA.md`. After fixes, re-run both reads on changed passages (fidelity reader appends acceptance beneath earlier points).
- **Caps:** at most **2 corrections per block** and **3 total fairness re-read passes** (unchanged-text stamping excluded). If any block remains non-`fair` — or if compiler disputes an `unsound` ruling — stop, leave a preview, and present both positions plainly to the operator.
- **Operator override:** only from an explicit operator message (never unattended), add `operator: keep — <their reason> (<yyyy-mm-dd>)` beneath the unchanged ruling, add a Caveats sentence noting an independent reader disputed the issue and why, and have both readers check and stamp that sentence.
- **Stamp:** both read files end with `issues-sha256: <hash>` (`render_digest.py ISSUES.md --issues-hash`). Nobody stamps wording they wrote (compiler never writes stamps; a reader stamps compiler-written revisions, while a fresh reader given the same inputs stamps any verbatim or near-verbatim reader-drafted sentence).

### 4. Finalize and report
Run `scripts/render_digest.py ISSUES.md --finalize` (re-runs `check_facts.py` and `check_style.py`, enforces audit completeness/soundness/`Replication:`/open errata, <= 4,000 words, and complete, current, passing fairness and fidelity reads) followed immediately by `scripts/render_digest.py ISSUES.md --stale-check` (`CURRENT`) as your very last commands, then send the plain final message naming `DIGEST.html` (and noting any open `finding-bearing: no` upstream slips).

**New evidence on a finished digest:** after `audit-review`'s short path, edit affected issues, Summary, and Assessment, re-run both checks and both reads on changed parts, and finalize.

## Errata (`ERRATA.md`)

Append-only (`### <Title>`, `status: open|closed`, `finding-bearing: yes|no`, `resolution:` when closed):
- **Upstream slip/wording fault** (`finding-bearing: no`, `old → new`): fix in `ISSUES.md`, log `status: open` (does not block finalization; next audit propagates upstream).
- **Finding-bearing fault or uncovered `### Missing` item** (`finding-bearing: yes`, `route: FOR-AUDIT-REVIEW`, `file · loc · old → new` or article evidence): blocks `--finalize` until re-audited; tell operator plainly.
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
ground: error|reach|none               # renders as Error or Design & reach; none shows no label
category: <Research design|Data & measurement|Statistical inference|Reproducibility|
           Framing & claims|Reporting>
evidence: established|strong|plausible|unresolved   # internal
summary: <one crisp sentence, <= 30 words; renders on collapsed card>
sources: <;-separated paths relative to review root; internal>

First sentence: what the issue means for the paper's claim. Then decisive numbers (brief table only when clearer), labelling any review recalculation and its direction; then authors' strongest reply from the paper and why the issue survives. Code spans for `*`/`_`; plain Markdown without KaTeX (Unicode/code spans, never `$...$`). Guide: High <= 220w, Med <= 150w, Low <= 90w (hard ceiling: 4,000w total; keep qualifiers and replies first, creating room by merging coupled issues and grouping inert slips).

## Assessment
Plain-English synthesis (~200–350w for multi-issue papers; shorter for 1–2): explain what the argument comes down to, separate errors from design/reach limits (write "error", not "verified error"), weigh decisive vs secondary failures, and show how pieces interact (never an issue-number index). Follow with **Avenues the evidence leaves open** (3–5 questions/checks tied to issues), **What we know** (bigger-picture substantive paragraph in plain prose without regression coefficients, estimator jargon, or table numbers), and **Caveats**.

## References                          # Harvard-style for external works relied on
```

**Evidence levels (internal):** `established` (read in print or reproduced), `strong` (independent checks agree), `plausible` (consistent inference not directly tested, or cap for first-pass recalculations), `unresolved` (could not be tested).

**Order:** synthesis opening-section lead first, then `High` > `Medium` > `Low`, within severity by impact on main claims, then paper order (lower severity precedes higher only on direct dependence). Leading does not force `High`; if the lead is not highest severity, state in Assessment why it leads.

**Severity defaults:** use the highest mapped claim's cell below (no quotas; merge coupled issues and demote secondary reach so `High` marks what matters most):
- **No failing claim** (unexplained anomaly, disclosure gap): `Low` (`ground: error | reach | none`; a misleading exhibit error bearing on no failing claim may rise above `Low` with `severity-reason:`).
- **Holding claim on untested assumption:** `Low`.
- **Integrity:** undisclosed discretion materially changing a headline under a defensible alternative, or misrepresentation/fabrication touching a headline = `High`; non-material discretion follows the table.
- **Review limits:** `untested-here` goes in Caveats (not an issue); `headline` `unverified-here` steps down one level from its table cell and says "not tested in this review".
- **Paper limits:** `untested` and `unverifiable` keep their table cell (write "untested", never "fails"). Always disclose the applicable deposit policy (journal, year, restricted data); where no deposit policy applied and the claim is untested solely for lack of a deposit (not contradicted or broken in print), you may step down one level with `severity-reason:`.
- **Other departures:** allowed with an explicit `severity-reason:`.

In the table, *verified error or core design break* removes the claim or its whole evidentiary base (or alters the sign or most of the size of a `headline` number — never `Low` without `severity-reason:`); *secondary reach* leaves a narrower version standing. A `headline` `not established` claim starts in column 1; column 2's `not established` cell is for `supporting` claims.

| Claim grade | Headline (verified error or core design break) | Headline (secondary reach) or Supporting | Peripheral |
|---|---|---|---|
| `not established` | High | Medium | Low |
| `narrower` | Medium | Low | Low |

**Apparatus** (never report-class): `ISSUES.md`, `ISSUES.exceptions.md`, `ERRATA.md`, `CHANGELOG.md`, `HANDOFF.md`, `HANDOFF.manifest.json`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `MEMORY.md`, `00_INTAKE.md`, `PROGRESS.md`.
