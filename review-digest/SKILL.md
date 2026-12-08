---
name: review-digest
description: >-
  Compile a completed `review` run into the evaluator-facing issue ledger (`ISSUES.md`)
  and render it as a self-contained HTML digest — a ranked, categorized issue list for
  human evaluators. Use when asked to "make the reviewer digest", "write the issues
  file", "render the review", or produce an evaluator-facing version of a review.
metadata:
  version: "0.9.9"
---

# Review digest

Turns a `review` run's output into the artifacts evaluators read:

- **`ISSUES.md`** — normalized issue ledger (authored and gated here).
- **`DIGEST.html`** — rendered mechanically from `ISSUES.md`, never hand-written. The
  renderer prints one fixed line under the title — "Produced by AI agents and not
  independently verified." — in HTML and Markdown exports (never authored in
  `ISSUES.md`, never read by gates).
- **`ERRATA.md`** — defect ledger for upstream artifacts (internal).

Core principles:
- **Extraction, not re-adjudication:** whether claims hold, what survives, evidence
  status, and findings come from `SYNTHESIS.md` and stage reports as they stand (no
  silent promote/merge/drop; apparent errors go to `ERRATA.md` as `audit`-class items).
- **Subject is the paper, never review process:** no rendered sentence reports what
  was suspected, checked, corrected, or discarded. Review instruments, reports,
  ledgers, logs, scripts, internal section references, row IDs, AI model or vendor
  names, and operator workflow decisions never render (provenance lives in
  `sources:`; deposited files or paper-named files may render as evidence). The
  renderer's fixed top line ("Produced by AI agents and not independently
  verified.") already covers AI execution globally — never repeat per-issue
  model-checked or no-human-audit disclaimers in rendered prose. Name paper sections
  by substance (`review` skill, Rule 10 — "the wage simulation (Section 3.6, p. 48)",
  never bare "§3.6"). Fairness and prose passes strip adversarial motive attribution
  and machine register before finalising.
- **Severity is a reading aid assigned here:** derived from the truth ledger by the
  default table below; departures require a stated `severity-reason:` line.
- **Failures-only rule (all rendered prose):** never report that a verification or
  reproduction check *succeeded* (silence means it reproduced); state bare facts and
  failed checks. Untested or undeposited claims are failed checks and always stated;
  an unobtainable cited source (`unverified-here`) is a Caveat on the review's reach,
  never an issue against the paper.
- **Digest, never a second `SYNTHESIS.md`:** target **1,500–3,500 rendered words**
  excluding `## References` (hard warning at 4,000). Consolidate tightly coupled
  findings into fewer, sharper issues (typically 5–12), state each fact and number
  once (cross-referencing other issues instead of repeating them), give every issue a
  one-line `summary:` visible on the collapsed card, and leave exhaustive sensitivity
  tables in `SYNTHESIS.md`.

## Steps

Before starting, check for updates and route agents by the `review` skill's
`references/coordinator-protocol.md` (*Before starting* and *Agents and cost*): the
compile and the fact, coverage, and verify passes are *analysis* tasks (name the kind
and set its model on each dispatch; read inputs in one parallel turn).

Run commands from the job root (holding `SYNTHESIS.md`, `ISSUES.md`, `HANDOFF.md`,
`ERRATA.md`, and ruling files). `scripts/` is this skill's directory; `render_digest.py`
requires `mistune`; the prose gate uses the nested `ai-sweep/` engine; the optional
fairness passage scanner is set only via `PASSAGE_SCANNER`. Whenever the scanner or
engine is absent/stalled, the gate's manual whole-ledger pass *is* the gate — never
skipped — writing `FAIRNESS.md` / `ISSUES.keeps.md` with
`gate: manual pass — <date> — sha256:<first-12>` whether keeps exist or not.

0. **Staleness check.** Judge staleness by `HANDOFF.manifest.json` hashes (an accepted
   input whose hash drifted is stale; mtime order is only a hint since audits legitimately
   update files after `SYNTHESIS.md`). File postdating `CHANGELOG.md` entries or
   uncited newer evidence in `ERRATA.md`. `python3 scripts/render_digest.py ISSUES.md
   --stale-check` prints `CURRENT`, `STALE`, or `NO DIGEST`. `sources:` must resolve
   inside the manifest's accepted set. Stale upstream evidence stops the digest short
   of final (report to owner for `audit-review`). An `INTERIM` run renders as preview
   only. Regenerate skill-owned files (`ISSUES.md`, `DIGEST.html`) freely; never edit
   or delete other skills' files.

1. **Compile `ISSUES.md`** (format below) from `SYNTHESIS.md`, stage/module reports,
   and the claim ledger. Numbers and paper claims enter only from stage reports (never
   paraphrased fresh from the paper); Summary counts and Assessment tallies are
   arithmetic over the ledger. Group tightly coupled findings (e.g. a construction
   error and its direct effect on an estimate) into one sharp issue rather than
   splitting every finding block into its own entry, and write a one-line `summary:`
   for every issue.

2. **Fairness gate** — `python3 scripts/check_fairness.py ISSUES.md` (battery
   `fairness-questions.json`; `PASSAGE_SCANNER` unset → recorded manual pass). Resolve
   every hit:
   - **Keep** only with documentary intent-evidence in the corpus (correspondence,
     referee report, explicit statement, documented rejected alternative), logged in
     `FAIRNESS.md` as backticked wording (15+ chars) + `evidence: <file>:<line>[-<line>]`
     or `evidence: <file> §<section>` (existing job-root path/lines, ending line or `;`;
     one line per keep or a `### ` entry covering its phrases). Clears only the named
     sentence.
   - **Otherwise rewrite descriptively** (what was done + measured effect +
     documentation status; chronology and asymmetry are correlation, never motive),
     preserving the finding, numbers, severity, and caveats without over-clearing
     upstream evidence ("not shown to change", never "does not change"; state what
     integrity records cover, never a list of review checks). Re-run to exit 0.

3. **Prose gate** — `python3 scripts/check_style.py ISSUES.md` — machine-register,
   failures-only, and leaked-plumbing sweep over rendered prose. Rewrite to
   fact-delivering prose or log a keep in `ISSUES.keeps.md` (`backticked` phrase +
   reason). Re-run to exit 0.

4. **Fact-check gate** — `python3 scripts/check_facts.py ISSUES.md`: every quoted span
   must resolve in a primary source (packet extracts, deposit, cited works — never
   review prose) and every number in the accepted corpus (inside `HANDOFF.manifest.json`
   when present; job root for preview). Log dispositions in `ISSUES.facts.md` for every
   elided quote (confirming no negation/qualifier dropped) and for claim-level items
   the script cannot see (spec attributions, bounds-as-ratios, mechanism claims). The
   judgement pass confirms per hit: same quantity (level vs growth, % vs pp, stock vs
   flow), verbatim or unquoted, no precision upgrades, stated derivation for derived
   numbers, point-of-use attribution + `## References` entry for external works, and
   material exceptions carried beside every summary conclusion.

5. **Coverage gate** — `python3 scripts/check_ledger_coverage.py ISSUES.md`: every
   *declared* upstream finding (non-holding claim rows — `narrower` / `not
   established` — design-level findings, finding blocks in `SYNTHESIS.md`/reports,
   untested/unverifiable claims) maps to an issue or gets a disposition in
   `ISSUES.coverage.md`, one line each:
   `` `finding phrase` → issue N ("title words") `` (or `→ issues N ("…"), M ("…")`,
   quoting words from the issue title so renumbering/retitling re-opens the ruling) ·
   `→ caveats` · `→ avenues` · `— excluded: <reason>` ·
   `— contested: FOR-AUDIT-REVIEW` (blocking). Only the fresh coverage pass rules
   (compiler may propose). Add dropped findings by extraction; never send a
   non-holding `headline` or `supporting` row to caveats, avenues, or exclusion except
   as `excluded: superseded twin of issue N`. Inert `F…` finding blocks and
   `peripheral` slips with no effect on estimates may be disposed as
   `— excluded: inert — <reason>` rather than padded into a catch-all issue, or
   grouped into one compact final `Low` bullet list (≤ 15 words per item, ≤ 150 words
   total). The gate computes default severities
   from mapped rows and FAILs any departure lacking `severity-reason:`. Undeclared
   upstream findings belong to `audit-review`.

6. **Render preview** — `python3 scripts/render_digest.py ISSUES.md`. Prints `RENDER`
   lines for leaked internal fields (`sources:`, `evidence:`, `severity-reason:`,
   `verdict:`, `status:`) or literal Markdown (`**`, `__`, stray backtick, `](`) and
   `DIGEST WARN` lines for length-budget overruns or missing `summary:` lines; fix
   `RENDER` hits, trim bloat, and re-render. `--finalize` (step 7) refuses over: missing `status: COMPLETE`,
   missing/drifted `HANDOFF.manifest.json`, unaccepted sources, undeclared
   report-class files, open `finding-bearing` errata, unruled gates or verify pass on
   the current ledger hash, or any `RENDER` hit. `INTERIM` renders preview only.
   Report-class = every other `*.md` at the job root and every `*-REPORT.md` below it.
   Apparatus — `ISSUES.md`, `ERRATA.md`, `FAIRNESS.md`, `CHANGELOG.md`, `HANDOFF.md`,
   `HANDOFF.manifest.json`, `ISSUES.keeps.md`, `ISSUES.facts.md`, `ISSUES.coverage.md`,
   `README.md`, `AGENTS.md`, `CLAUDE.md`, `STYLE.md`, `MEMORY.md`, `VALIDATION.md`,
   `00_INTAKE.md`, `PROGRESS.md` — is never report-class and never needs declaring
   (declaring one `not-evidence` is harmless).

7. **Verify, then finalize.** The verify pass reads the preview of the ruled ledger
   revision: confirm `--stale-check` `CURRENT`; inspect `DIGEST.html` (order,
   substance, scannability, clean markup, and any `DIGEST WARN` length or missing-`summary:`
   warnings — trim repetition and secondary detail before finalizing); run the **bottom-line check** (Summary + Assessment
   convey `SYNTHESIS.md`'s bottom line led by the same finding and no softer — a
   different bottom line is `FOR-AUDIT-REVIEW`); and run the **reader gate** (subject
   is the finding, never review activity). Write `work/digest/verify-pass.md`, ending
   with its `gate:` line only if it passes; fix failures in `ISSUES.md` (re-opening
   gates) or file in `ERRATA.md`. Then run
   `python3 scripts/render_digest.py ISSUES.md --finalize`.

**Judgement-pass independence:** fact, coverage, and step-7 verify passes run
`fresh-context` where dispatch exists (in-context where dispatch exists is a process
violation; fallback: `operator`, then `in-context` recorded as a limitation). Each
fresh pass saves its output under `work/digest/` (verify saves directly to
`work/digest/verify-pass.md`). Fairness and prose stay in-context (externally
checkable keeps).

**Fixing after a pass:** apply every required edit and every accepted advisory edit
(never leave a fix undone to preserve a gate hash). Any ledger edit voids gate lines;
re-passes may be scoped to the diff by a fresh agent given the prior saved output and
diff (re-judging changed passages and dependents — renumbered/retitled issues re-open
naming coverage lines; changed counts re-open Summary/Assessment). Prefix the prior
gate line with `superseded:` and append `— scope: since <old-12>` to the new one
(`--finalize` refuses an unruled scope base). Re-run fairness and prose scripts on the
whole ledger (manual passes may scope the same way).

**Gate-line format:**
`gate: <fresh-context|operator|in-context|manual pass> — <date> — sha256:<first-12>`
(followed for `fresh-context` by ` — <saved output path>` relative to the ruling file,
omitted for `verify-pass.md`; then optional ` — scope: since <old-12>`). Each script's
docstring states its exact format; read script code only on an unactionable failure.

## Errata — bounded upstream fixes

`ERRATA.md` beside `ISSUES.md` (cumulative, never delete items):

- **errata** — mechanical corpus-provable slip in prose artifacts only (no finding/
  severity/ranking/status change; never patch `SYNTHESIS.md` or generated artifacts).
  Log minimal `old → new` + dated `CHANGELOG.md` line.
- **audit (`FOR-AUDIT-REVIEW`)** — upstream contradictions, claim-holding/status
  questions, report↔synthesis conflicts (`file · loc · old → new` + conflicting
  evidence; never patch `SYNTHESIS.md`).
- **operator (`FOR-OPERATOR`)** — preference or scope decisions.

Format per item:
```markdown
### E3. Table 2 header mislabels the outcome
status: open          # open | closed
finding-bearing: no   # yes | no
resolution: <CHANGELOG entry>   # on closing, beside status: closed
```

`finding-bearing: yes` only when the item could change a claim row's `holds`/kernel,
design-level finding, or bottom line; an open `finding-bearing: yes` item blocks
`--finalize`. Fix copied errors in `ISSUES.md` and log the upstream defect in
`ERRATA.md`; put material evidential limits in Assessment **Caveats**. Never invoke
`audit-review` from this skill.

## ISSUES.md format

```markdown
---
paper: <Authors> <year>, "<Short title>" (<Journal>)
verdict: Replication: <TRUSTWORTHY|OPEN|UNSOUND> · Headline: <e> error (<e_ne> not established, <e_nar> narrower) · <r> reach (<r_ne> not established, <r_nar> narrower) · <h> hold   # internal — never rendered; copied from SYNTHESIS header (legacy all-row formats accepted); no one-word paper verdict
status: COMPLETE | INTERIM | BLOCKED   # copied from SYNTHESIS.md — internal; --finalize needs COMPLETE here and in HANDOFF.md
date: <yyyy-mm-dd>   # internal, optional
---

## Summary
One tight orientation paragraph (3–4 sentences), then **Headline claims under review** —
one crisp line per distinct `headline` row of the claim ledger (target ≤ 250 words
total for the section).

## Issues                # required even when empty

### 1. <Issue title>
severity: High|Medium|Low    # default from mapped rows ("Severity"), or departure with severity-reason
severity-reason: <one line>  # required iff severity departs from default — internal
category: <Research design|Data & measurement|Statistical inference|Reproducibility|
           Framing & claims|Reporting>
evidence: established|strong|plausible|unresolved   # internal
summary: <one crisp sentence, ≤ 30 words — renders visibly on the collapsed card>
sources: <;-separated paths relative to the job root — internal>

Body: concise technical substance — target 100–220 words for `High` (1–2 paragraphs,
ceiling ~300), 60–150 words for `Medium` (1 paragraph, ceiling ~220), and 40–100 words
for `Low` (or ≤ 150 words total for a compact bullet list of inert slips). Give the
decisive printed-vs-found numbers and the main author defence or exception in one
sentence; cross-reference other issues (`see issue N`) rather than repeating facts;
leave exhaustive sensitivity variants in `SYNTHESIS.md`. Code-span notation containing
`*` or `_`.

## Assessment
Target ≤ 350 words total. One short opening paragraph (3–5 sentences) stating what the
issues add up to as a whole (top-ranked finding opens it; keep verified `error` rows
separate from `reach` rows — no second issue-by-issue walkthrough). Then **Avenues the
evidence leaves open** (3–5 genuinely load-bearing open questions, one line each),
**What we know** (2–4 crisp sentences of what the article's evidence establishes with
main numbers, without repeating `## Summary` or mentioning the review), and **Caveats**
(material bounds on findings only — omit if none).

## References            # whenever external work is relied on
One Harvard entry per external work used; reviewed paper needs none; cite every entry
at point of use.
```

`evidence:` grades upstream support: `established` (read in print or reproduced),
`strong` (several independent checks agree), `plausible` (consistent upstream
inference, untested directly), `unresolved` (could not be tested).

Ranking is file order: top issue = finding leading `SYNTHESIS.md`'s bottom line;
thereafter order by severity tier (`High` > `Medium` > `Low`), using case logic
(foundational design/data issues before dependent claims, then paper order) within
each tier. A `Medium` or `Low` issue may sit above a `High` issue only when that
`High` issue directly depends on it — never merely because they share a topic cluster.
Internal fields (`status:`, `evidence:`, `sources:`, `severity-reason:`, front-matter
`verdict:`) never render; `###` titles, `severity · category` tags, and `summary:`
lines render.

## Severity

A reading aid telling evaluators where to look first — never an argument about truth.

**Default:** most severe default among claim-ledger rows mapped to the issue in
`ISSUES.coverage.md` (for a design-level finding, map the rows it bears on directly):

| Row's `holds` | `headline` | `supporting` | `peripheral` |
|---|---|---|---|
| `not established` | High | High | Medium |
| `narrower` | Medium | Medium | Low |

Unmapped issues default to `Low`; a data-integrity finding at rung (3) undisclosed
discretion or above is rated `High` with that as its `severity-reason:`.

**Departures:** assign the severity a careful editor would give, adding one-line
`severity-reason:` naming the justifying fact ("the narrower kernel is the paper's
whole contribution"). The coverage gate lists every departure; fairness and prose
passes never alter severity.
