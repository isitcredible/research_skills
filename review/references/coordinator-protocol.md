# Coordinator protocol

How the review coordinator sets up, dispatches, tracks, and finishes a run (`audit-review` and `review-digest` also use *Before starting* and *Agents and cost*). Stage and module workers do not need this file unless spawning subagents.

## Before starting: check for updates

If installed from a clone of `github.com/isitcredible/research_skills`, run `git fetch` before starting a new run (never mid-run). If `main` has moved on, tell the operator what `CHANGELOG.md` changed and pull with their go (unattended, pull), then re-read `../SKILL.md`. A tagged clone or synced read-only copy stays put.

## Intake

Rename packet files at the job root so they sort first:
- `01_paper_<authors>_<year>_<journal>.pdf`
- `02_online_appendix_<authors>_<year>.pdf`
- `03_working_paper_<authors>_<year>_<series>_v<n>_<yyyy-mm>.pdf`
- `04_replication_<authors>_<year>/` (unzipped, read-only)
- `lit/<Author>_<Year>_<ShortTitle>.pdf` (small cited papers and standalone sources; log origins in `lit/ACQUISITION.md`)

**Protect primary sources:** keep `04_replication_*/`, `lit/`, and external archives read-only; read large external archives in place; write every derived file under `work/`; never overwrite an input or run in-place transforms (`mogrify`, `sed -i`).

**Required inputs:** published article and online appendix (whenever the paper cites one; search for supplemental materials/SI). A missing article or main appendix stops the run (unattended: write `BLOCKED — MISSING: <file>` in `00_INTAKE.md` and stop). Separately published supplementary tables when the main appendix is present do not stop the run. If searches confirm no published version exists, the newest dated working paper is the version of record. A missing or partial replication package never stops the run: record `Deposit: partial` or `Deposit: none`, run bounded acquisition (`source-protocol.md`), and treat undeposited claims as *unverifiable as published*.

**Inventory and intake files:**
1. When a package ships, run `python3 <review skill>/assets/deposit_inventory.py 04_replication_*/ --out review/deposit-inventory.json`.
2. Write `AGENTS.md` (heading, objective, packet list) and `00_INTAKE.md` (inventory, deposit status, version of record, `Suite version:` from `../SKILL.md`, `Run started: YYYY-MM-DD`).
3. Create `review/extracts/` with `pdftotext` dumps of the packet and quoted `lit/` works (prefer reading-order extracts alongside or instead of `-layout` for multi-column PDFs).

## Dispatching stages and `PROGRESS.md`

Run the five stages (`paper`, `code-and-data`, `claims`, `challenge`, `verdict`) in order as one continuous run; each writes `review/<stage>-REPORT.md` (`../assets/report-template.md`, carrying findings, leads, and scope assumptions). Only a missing article/appendix pauses; unattended, settle everything else by rule and log the call.

- **Challenge stage (`challenge/`):** build `work/challenge/evidence-under-test.md` mechanically via `../scripts/build_challenge_packet.py` (never assembled by the coordinator). Before relying on any `WRONG` or `STANDS WITH CHANGES` ruling, a *mechanical* worker re-runs its load-bearing script, opens the cited page, and writes `work/challenge/rerun-check.md`. Missing `challenge` or `verdict` leaves the run `INTERIM`.
- **`PROGRESS.md`:** create at intake and update after every stage, fired module, and before long computations, with five short sections: **Done** (with file paths), **Running** (command, log, start time), **Decisions**, **Tried and failed** (approach, error, why dropped), and **Next**. On resumption, verify Done paths exist and check `ps`/log mtimes before relaunching anything. Never copy `PROGRESS.md` plumbing into `SYNTHESIS.md`.
- **Commands:** run from the job root with a Python 3.10+ interpreter carrying `numpy`, `mistune`, and `pytest` (`pandas` optional for `.dta`/`.parquet`). Send brief plain progress notes after each stage by `reporting-to-the-operator.md`.

## Agents and cost

Cost scales with how long an agent lives (every step re-reads its context), so split work across short-lived specialist agents without rationing checks.

- **Task kinds (fit to whatever models/routing are available; if unset, use the session model):**
  - *Mechanical* (cheaper tier): acquiring sources, print checks, re-running scripts and diffing logs, bookkeeping. Reports matches/mismatches; decides nothing.
  - *Analysis* (strong general tier): stage/module reports, scripts, chain map, provisional claim ledger, coordinator.
  - *Verdict* (strongest reasoning tier): `challenge` and `verdict` (challenge must run on a model at least as strong as the writer — ideally a different model family).
- **Thin coordinator, bounded workers:**
  - Every agent stays under ~80–100 tool calls (hand off via `PROGRESS.md` if work remains; size challenge groups from `evidence-under-test.md`).
  - Coordinator holds only reports, `PROGRESS.md`, and gate summaries — never opens raw logs, scripts, or page images itself, never writes inline programs where it can dispatch, and briefs by pointer (skill path, job root, inputs, outputs, task kind). Confirmation of a worker's mismatch goes to a second worker.
  - Never cap source quotation length in a brief. Read listed inputs in one parallel batch; inspect logs via `tail`/`grep`; locate quotes in `review/extracts/` before cropping a single page image.
  - Size foreground runs under ~4 minutes; background longer runs with start/end log markers so context caches do not lapse while polling.
  - If the harness bars subagent file writes, the subagent returns full report text and the coordinator saves it unchanged.
