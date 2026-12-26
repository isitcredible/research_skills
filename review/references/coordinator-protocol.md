# Coordinator protocol

How the review coordinator sets up, dispatches, tracks, and finishes a run (`audit-review` and `review-digest` also use *Before starting* and *Agents and cost*). Stage and module workers do not need this file unless spawning subagents.

## Before starting: check for updates

If installed from a clone of `github.com/isitcredible/research_skills`, run `git fetch` before starting a new run (never mid-run). If `main` has moved on, tell the operator what `CHANGELOG.md` changed and pull with their go (unattended, pull), then re-read `../SKILL.md`. A tagged clone or synced read-only copy stays put, and a skill folder that is not a git clone has nothing to fetch: skip the check. Record the suite version at intake and work from the text read then; do not re-read the skills for changes during a run.

## Intake

Rename packet files at the job root so they sort first:
- `01_paper_<authors>_<year>_<journal>.pdf`
- `02_online_appendix_<authors>_<year>.pdf`
- `03_working_paper_<authors>_<year>_<series>_v<n>_<yyyy-mm>.pdf`
- `04_replication_<authors>_<year>/` (unzipped, read-only)
- `lit/<Author>_<Year>_<ShortTitle>.pdf` (small cited papers and standalone sources; log origins in `lit/ACQUISITION.md`)

**Protect primary sources:** keep `04_replication_*/`, `lit/`, and external archives read-only; read large external archives in place; write every derived file under `work/`; never overwrite an input or run in-place transforms (`mogrify`, `sed -i`).

**Required inputs:** published article and online appendix (whenever the paper cites one; search for supplemental materials/SI). A missing article or main appendix stops the run (unattended: write `BLOCKED — MISSING: <file>` in `00_INTAKE.md` and stop). Separately published supplementary tables when the main appendix is present do not stop the run. If searches confirm no published version exists, the newest dated working paper is the version of record. A missing or partial replication package never stops the run: record `Deposit: partial` or `Deposit: none`, run bounded acquisition (`source-protocol.md`), and record undeposited claims as *unverifiable as published*, stating the deposit policy that applied to the paper (its journal and year, any restricted-data exemption). The label says what a reader cannot check; the absence of a deposit alone changes no claim's grade, because claims are still graded on the print (`../SKILL.md` Rule 5).

**Inventory and intake files:**
1. When a package ships, run `python3 <review skill>/assets/deposit_inventory.py 04_replication_*/ --out review/deposit-inventory.json`.
2. Write `AGENTS.md` (heading, objective, packet list, and nothing else: no finding, grade, or conclusion ever goes in it, at intake or later, because a harness may load it into every subagent, and a reader who has been handed the review's conclusions is not a fresh one; on a job folder inherited from an earlier run, strip such text before the first stage) and `00_INTAKE.md` (inventory, deposit status, version of record, `Suite version:` from `../SKILL.md`, `Run started: YYYY-MM-DD`). Where the suite is a git clone, add its commit hash to the `Suite version:` line: one version number covers many commits, and a later run can then tell what changed.
3. Create `review/extracts/` with `pdftotext` dumps of the packet and quoted `lit/` works (prefer reading-order extracts alongside or instead of `-layout` for multi-column PDFs). A quoted work held as HTML gets a plain-text copy there too: the digest's `check_facts.py` reads text files and not HTML, so a quotation from it could not otherwise be matched.

## Dispatching stages and `PROGRESS.md`

Run the six stages (`paper`, `code-and-data`, `investigate`, `claims`, `challenge`, `verdict`) in order as one continuous run; each of the first five writes `review/<stage>-REPORT.md` (`../assets/report-template.md`, carrying findings, leads, and scope assumptions), and `verdict` writes `SYNTHESIS.md`. Only a missing article/appendix pauses; unattended, settle everything else by rule and log the call.

- **Requests from `claims` (`claims/`):** the claims worker returns its new requests for data or statistics in one batch. Dispatch one `code-and-data` worker *(analysis)* for them: it logs the runs in `battery-manifest.csv` and `results.csv` and adds any finding to `review/code-and-data-REPORT.md`, and the claims worker then refreshes the affected rows. A later request is run only where it could change the grade of a `headline` claim (`../claims/SKILL.md`, Output). The claims worker also returns the claim ids each earlier finding bears on: write them into the `bears on:` lines of the stage and module reports and `chain-map.md`, yourself by a script that changes nothing else or through a *mechanical* worker, before the challenge packet is built, which groups findings by them.
- **Challenge stage (`challenge/`):**
  - *The packet.* Build `work/challenge/evidence-under-test.md` mechanically via `../scripts/build_challenge_packet.py` (never assembled by the coordinator).
  - *Groups.* When the challenge is split into groups, give each its own packet (`--rows …` writes a file named for its rows, or pass `--out`; put `--no-unassigned` on every group but one so that unlinked findings are tested once), and name one group to own the whole argument, which also gets the unsplit packet (`../challenge/SKILL.md`): the kind of argument, the fit of the chain map, contradictions between groups, and which finding matters most.
  - *Rulings that rest on a number.* Before relying on any `WRONG`, `STANDS WITH CHANGES`, or `ADD` ruling that rests on a number, a *mechanical* worker re-runs its load-bearing script, opens the cited page, and writes `work/challenge/rerun-check.md`, which goes to the verdict agent with the challenge reports; if a ruling's script does not reproduce, ignore the ruling and treat the finding as unchecked (`../verdict/SKILL.md` rule 4).
  - *An `ADD` that does not reproduce.* An `ADD` whose script does not reproduce goes to a second worker, who finds out why (a path or a seed is the usual cause); if it still does not reproduce it is not added as a finding, and the verdict names it in the closing limits as a possible fault that could not be confirmed, so that a real fault is not lost to a broken script without a record.
  - *Rulings that rest on reading.* A ruling that rests on reading or reasoning has no script to re-run; it is weighed by the verdict agent against the page.
  - *Findings nobody tested.* Before the verdict starts, read section (d) of each challenge report: where a finding listed there as not tested rests on a calculation the review built and would by itself move a `headline` claim's grade, or a `headline` row graded `holds` is listed there and its grade rests on such a calculation, send that calculation to one more challenge group first. A claim passed on an unchecked calculation is as much a risk as a finding made on one. A calculation the verdict agent returns as unrebuilt, one of its own included, gets one challenge group and one verdict re-run scoped to the rows it bears on, once per run (`../verdict/SKILL.md` rules 4 and 9).
  - *A corrected kind of claim.* Where a challenge report corrects the kind of a `headline` or `supporting` claim, have `code-and-data` run the tests the new kind owes, `claims` redraft the row, and one challenge group test it, once per run, so that the row does not sit `INTERIM` with no route out.
  - *Do not loop on a settled point.* Never re-route the same substantive point to the verdict stage more than once: after one scoped re-run, `verdict`'s evidence-backed ruling stands (or, on a load-bearing headline dispute during an audit, one third *verdict*-tier tiebreaker decides once), with any competing view noted concisely in closing limits if it materially qualifies a headline, and the run continues to completion.
  - Missing `challenge` or `verdict` leaves the run `INTERIM`.
- **`PROGRESS.md`:** create at intake and update after every stage, fired module, and before long computations, with five short sections: **Done** (with file paths), **Running** (command, log, start time), **Decisions**, **Tried and failed** (approach, error, why dropped), and **Next**. On resumption, verify Done paths exist and check `ps`/log mtimes before relaunching anything. Never copy `PROGRESS.md` plumbing into `SYNTHESIS.md`.
- **Commands:** run from the job root with a Python 3.10+ interpreter carrying `numpy` and `mistune` (`pandas` optional for `.dta`/`.parquet`; `pytest` is needed only to run the suite's own tests, never in a review). Send brief plain progress notes after each stage by `reporting-to-the-operator.md`.

## Agents and cost

Cost scales with how long an agent lives (every step re-reads its context), so split work across short-lived specialist agents without rationing checks.

- **Task kinds (fit to whatever models/routing are available; if unset, use the session model):**
  - *Mechanical* (cheaper tier): acquiring sources, print checks, re-running scripts and diffing logs, bookkeeping. Reports matches/mismatches; decides nothing. Whether a quotation means what a finding takes it to mean, and whether a finding follows from its evidence, are never mechanical checks.
  - *Analysis* (strong general tier): stage/module reports, scripts, chain map, provisional claim ledger, coordinator.
  - *Verdict* (strongest reasoning tier): `investigate`, `challenge`, `verdict`, the audit's soundness step, and the digest's fresh reader check (challenge must run on a model at least as strong as the writer — ideally a different model family). Each of these agents reads the published article in full itself, before the review's files: it is ruling on what the paper says, and cannot take that from a summary.
- **Thin coordinator, bounded workers:**
  - Every agent stays under ~80–100 tool calls (hand off via `PROGRESS.md` if work remains; size challenge groups from `evidence-under-test.md`).
  - Coordinator holds only reports, `PROGRESS.md`, and gate summaries (in an audit, also the soundness record, which routing the rulings needs; at intake, the title pages and file listing that naming the packet needs) — never opens raw logs, scripts, or page images itself, never writes inline programs where it can dispatch, and briefs by pointer (skill path, job root, inputs, outputs, task kind). Confirmation of a worker's mismatch goes to a second worker.
  - Every agent, the digest's readers and the auditors included, keeps its scratch files inside the job folder, under `work/`, and never deletes by pattern outside it: a wildcard in a shared folder such as `/tmp` also matches other jobs' files, and nobody can say afterwards what it removed. Say so in every brief.
  - Never cap source quotation length in a brief. Read listed inputs in one parallel batch; inspect logs via `tail`/`grep`; locate quotes in `review/extracts/` before cropping a single page image.
  - Size foreground runs under ~4 minutes; background longer runs with start/end log markers so context caches do not lapse while polling.
  - If the harness bars subagent file writes, the subagent returns the full report text, its scripts, and any ledger changes as text, and the coordinator saves them unchanged, runs the scripts to produce the logs the report cites, and applies the ledger changes by script. Small programs that save or apply a worker's returned text without altering it are the coordinator's to write.
