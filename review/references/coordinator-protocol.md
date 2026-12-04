# Coordinator protocol

Read by the review coordinator (and by `audit-review` and `review-digest` for update checks and worker routing). Stage and module workers do not need this file unless they spawn subagents of their own.

## Before starting: check for updates

If this skill is installed from a clone of `github.com/isitcredible/research_skills`, run `git fetch` in the clone before starting a new run (never mid-run). If `main` has moved on, tell the operator what the new `CHANGELOG.md` entries change and pull with their go (unattended, pull), then re-read `../SKILL.md`. A clone held at a tag stays put.

## Intake

Rename the packet files at the job root so they sort first:

```
01_paper_<authors>_<year>_<journal>.pdf
02_online_appendix_<authors>_<year>.pdf
03_working_paper_<authors>_<year>_<series>_v<n>_<yyyy-mm>.pdf   # every dated draft the paper stage's search finds
04_replication_<authors>_<year>/                                # unzipped, never edited
lit/<Author>_<Year>_<ShortTitle>.pdf                            # other papers and small standalone sources; record origins in lit/ACQUISITION.md
```

- **Protect primary sources outside the deposit.** Copy small cited papers, appendices, and standalone source files (tables, workbooks, individual documents) used by the run into `lit/` with their origin logged in `lit/ACQUISITION.md`, and never edit them in place. Keep large external primary-source collections (archive photographs, page scans, corpora) at their read-only origin paths and read them in place rather than copying them wholesale. Write every derived file (resized or OCR'd images, extracted tables, cleaned datasets, patches) as a new file under `work/` (for example `work/derived/`). Never write outside the job's `work/` or `lit/` folders, never pass an output path equal to an input path, and never run in-place transforms (such as ImageMagick `mogrify` or `sed -i`) on any deposit or source file.
- **Required: the published article and its online appendix** whenever the paper has or cites one (search for "online appendix", "supplemental materials", and A1/S1 tables missing from the main PDF). A missing article or appendix stops the run: tell the operator what is on disk (unattended — no operator available to answer: write `BLOCKED — MISSING: <file>` in `00_INTAKE.md` and end). An appendix the paper cites but never published (established by search) does not stop the run: record it, and treat results resting on it as unverifiable as published.
- **No published version exists** (established by searching RePEc, SSRN, author sites, and Wayback): the newest dated working paper is the version of record. Say so in `00_INTAKE.md`.
- **A missing or partial replication package does not stop the run.** Record `Deposit: partial` or `Deposit: none` with what the deposit actually contains, run the bounded acquisition pass (`source-protocol.md`), and run everything that needs no code. A claim whose materials were never deposited is *unverifiable as published* — a finding, not a gap.
- **When a package ships**, run
  `python3 <review skill>/assets/deposit_inventory.py 04_replication_*/ --out review/deposit-inventory.json`
  first. Classify each file by the content the script probes, never by its filename.
- Write `AGENTS.md` at the job root (heading, objective, packet list) and `00_INTAKE.md` (inventory, deposit status, version of record, `Suite version: <x>` copied from `../SKILL.md`'s `metadata.version`, and `Run started: <YYYY-MM-DD>`, so a later audit knows which requirements the run was given: the version names the next public release and does not move while it is in progress, so the date separates the rows the run had from rows added later). `review/extracts/` holds the `pdftotext` dumps of the packet and of every `lit/` work the review quotes — later quote checks read only these.

## Stages

Run in order. Each stage is its own job: open its `SKILL.md` and produce its report and artifacts. Applicability is decided per result family (`NOT_APPLICABLE` with a reason), never for the paper as a whole. The tag after each stage is the kind of task it is for model routing (*Agents and cost* below).

1. **`paper/`** *(analysis)* — no code. The version history (what moved between drafts), the printed-exhibit consistency pass (do the printed cells and figures support the prose?), and the research-design critique (identification, confounders, controls).
2. **`code-and-data/`** *(analysis, as is each fired module)* — the code read against the text (with the formula map), the package executed and its anchors reproduced (via the fast copy in `work/pkg_fast/`), the data audit, and the fragility battery with its design-specific modules.
3. **`claims/`** *(analysis)* — first, a bounded chain-synthesis subagent *(analysis)* following `chain-map-protocol.md` writes `analysis/claims/chain-map.md` (or a `Status: NOT_APPLICABLE — <reason>` stub) to check whether the paper's causal chain connects end to end across constructs and identifying margins before any ledger row is drafted; then the claims agent builds the claim ledger: for each load-bearing claim, how central it is, whether it holds, `ground` (`error`/`reach`/`none`), what survives and what is not established, and the strongest defence, inheriting chain-level findings on the first pass. Provisional until the verdict stage.
4. **`challenge/`** *(verdict)* — required before any verdict. A fresh agent on the model the operator's routing assigns to verdicts, never the context that wrote the stage reports (one agent per group of result families where the run is large), gets `../challenge/SKILL.md`, the packet, and the evidence under test: every claim-ledger row verbatim, every finding in the stage and module reports, the chain map (`analysis/claims/chain-map.md`), and every calculation the review built itself that a finding rests on, each with its evidence paths in both directions. `../scripts/build_challenge_packet.py` writes it to `work/challenge/evidence-under-test.md` (`--rows` for one group's rows); the coordinator, which has seen the work under test, does not assemble it. It rebuilds what it tests from the pristine deposit and the printed page, and rules on each element in both directions: `STANDS`, `STANDS WITH CHANGES`, `WRONG`, or `ADD`. It rules on evidence only. Before a `WRONG` or `STANDS WITH CHANGES` ruling is relied on, a worker *(mechanical)* re-runs its load-bearing script and opens the page it cites, and records what it checked in `work/challenge/rerun-check.md`. Without `review/challenge-REPORT*.md` the run is `INTERIM`. A run made before this stage existed gets it when it next feeds a publication or is next audited.
5. **`verdict/`** *(verdict)* — one fresh agent on the verdict model, given `../verdict/SKILL.md` and the inputs it names (including `analysis/claims/chain-map.md` and the challenge reports), writes `SYNTHESIS.md` — starting its bottom line from the challenged chain assessment, plus the final claim ledger, the design-level findings, the estimator table, the data-integrity rung, the findings, and the counts — and writes final grades back to `analysis/claims/claim-ledger.csv`. It never sees the coordinator's reasoning. Nothing re-decides after it. Without it the run is `INTERIM`.

## Stage reports

Each stage writes `review/<stage>-REPORT.md` from `../assets/report-template.md` (challenge uses its own format). The report is also the handoff to later stages: findings, leads for later stages, and **scope assumptions** — limits a stage relied on ("the deposit cannot run the main table", "all inputs are synthetic"). A later stage that overturns a scope assumption re-checks, or flags, every conclusion that rested on it.

## Progress file

Runs die mid-stage — the machine sleeps, a session ends, a spawn fails — and the next session cannot tell finished work from abandoned work by looking at the tree. `PROGRESS.md` at the job root is how it tells. Create it at intake; update it after every stage and every fired module, and before any long computation starts:

- **Done** — each finished stage or module, with the exact paths of what it wrote.
- **Running** — live computations: command, log path, start time.
- **Decisions** — calls made by rule while unattended, each pointing to the artifact that records it.
- **Tried and failed** — every approach abandoned: a package repair that did not build, an estimator that would not converge, a source that could not be obtained. Say what was tried, the exact error or result, and why it was dropped. Do not repeat an approach listed here unless something relevant has changed, and say what.
- **Next** — the one concrete step that resumes the work.

On resumption, read `PROGRESS.md` first, then confirm every path under Done exists and every process under Running is alive or finished (`ps`, log tail). A Done entry whose files are missing is not done. `PROGRESS.md` is plumbing: nothing from it goes into `SYNTHESIS.md`.

## Running it

- Commands run from the job root; `<review skill>` is the `review/` skill's directory. `python3` in every command, in this skill and its stages, means a Python 3.10+ interpreter with the packages the README lists — not necessarily the system `python3`.
- Dispatch each stage, and each fired diagnostic module, to its own subagent where the harness supports it; otherwise run them as serial passes. Check what exists before spawning — a module dropped because a spawn failed is a silent gap. Module agents follow `../code-and-data/SKILL.md` for separate modules (its Modules check). How to size, route, and run those agents: *Agents and cost* below.
- One continuous run. Stage completion is a log milestone, never a turn boundary or request to proceed. The only sanctioned pause is the missing article/appendix stop. Unattended, resolve every other question by rule: record the call and the reason in the artifact it touches, and continue.
- Size long computations to the machine (sampling, capped repetitions), launch them with start/end markers in the job's log directory, and before assigning any status, restarting, or resuming, enumerate OS processes bound to the job tree (`ps`, log mtimes) and classify running/hung/crashed/done; never relaunch while one lives. Synthesis written over live compute is `INTERIM`.

## Agents and cost

What a run costs is set by how long each agent lives, not by how much it writes: every step re-reads the agent's whole context, so one long agent costs several times what the same work costs split across short ones. None of this rations checking — every check the stages require still runs.

"The operator's routing" below is whatever the operator or the harness sets for which model handles which kind of task; where nothing is set, every agent uses the session's model.

- **Route by kind of task, with whatever models are available.** There are no fixed assignments; fit the routing to the models, prices, and harness at hand. Tasks fall into three rough kinds:
  - *Mechanical* — acquiring and filing sources, rendering and reading printed pages for a print check, re-running scripts and diffing their logs, building coverage and bookkeeping artifacts, migrating an old run's records. Its output can be checked by looking, so a cheaper model can do it. A mechanical worker reports what it found (match or mismatch, the number, the file); it does not rate a claim or decide what a finding means.
  - *Analysis* — the stage and module reports, the scripts a review writes, the chain map, the provisional claim ledger, and the coordinator. Most of a run's cost is here, in long-lived agents.
  - *Verdict* — the challenge stage and the verdict stage. A few short agents decide what the review concludes, so this is where the strongest available model, at its highest effort, buys most for least.

  With one model, everything runs on it; with two, analysis and verdict share the stronger. The challenge agent runs on a model at least as strong as the one that wrote what it tests. Typical configurations:
  - One capable model for everything, at high effort — the simplest set-up.
  - Three-tier line-up: a fast, lower-cost tier for mechanical tasks, a strong general tier for analysis, and the strongest reasoning tier at its highest effort for the challenge and verdict stages.
  - A lead-and-worker harness (an orchestrator model directing a cheaper worker): the lead takes the coordinator and the verdict tier, the worker the mechanical tier, and analysis goes to whichever of the two is strong enough for it.
  - A model from a different family for the challenge stage, so that its errors are less likely to repeat those of the reports it tests.

  Where the routing is silent, every kind goes to the session's model.
- **Brief each agent for one bounded job** — a module, a group of result families, an acquisition list — that it can finish in well under a hundred tool calls. An agent past about eighty calls with work left writes its findings to their files and its state to `PROGRESS.md`, and stops; a fresh agent resumes from `PROGRESS.md`. The limit binds every agent: the coordinator, the challenge agents, and the verdict agent as much as a module worker. A coordinator whose harness ends the run when it stops hands the remaining steps to a fresh agent, briefed from `PROGRESS.md` and run in the foreground, instead of stopping. Size challenge groups before dispatch from the counts in `work/challenge/evidence-under-test.md`, so that each agent can finish its rows well inside the limit.
- **Briefs never cap quotation.** Readers quote sources verbatim with the printed page (`literature-protocol.md`, quote and page verification). A limit the coordinating harness has on quotations in its own replies does not pass into a brief.
- **The coordinator stays thin.** The agent that dispatches stages and modules reads their reports and the gate outputs, not their logs, scripts, or page images. A check it needs on a worker's output goes to another worker. It briefs by pointer: the skill file to open, the job root, the inputs, the outputs, the kind of task, and any run-specific facts. It does not read a stage's or module's `SKILL.md` or a gate script to paraphrase them; the agent reads its own instructions. Where the harness can dispatch, it runs no stage or module itself and writes no programs inline (a worker writes and runs them), and it never re-opens what a worker read to confirm it: a confirmation is another worker's job.
- **Every dispatch names its kind** — mechanical, analysis, or verdict, as tagged on each stage and step — and the coordinator sets the model the routing assigns to that kind on the dispatch itself, not by default inheritance.
- **Read the inputs in one turn.** An agent opens the inputs its brief lists in its first turn, as one batch of parallel reads (by section where a file is long), not one `cat` or `sed` per turn: every extra turn re-reads everything before it.
- **Formats are in the skills.** Each artifact's columns are in `../assets/`, the moments file's layout in `../assets/moments.json`, and each gate's checks in its script's docstring (`--help`). Read a gate's code only when it fails with a message you cannot act on.
- **A subagent the harness bars from writing files** returns its report text in full; the coordinator saves it unchanged at the report's path.
- **Never hold a large context across a wait.** The cache that makes re-reading cheap lapses within minutes of idleness, and an agent that blocks on a long computation pays to rebuild its whole context afterwards. Size each computation to finish in under about four minutes. Run anything longer in the background, with start and end markers in its log, and work on something else meanwhile — or record it under Running in `PROGRESS.md` and stop, so a fresh agent picks it up from the log. A coordinator waiting on subagents does not poll their output.
- **Read results, not dumps.** Everything an agent reads stays in its context for the rest of its life. Inspect logs with `tail` and `grep`, tables by the rows and columns needed, long files by section; send bulky output to a file and read its summary line.
- **Text first, then the page.** Locate quotes and numbers in `review/extracts/` first. Where a rule requires the page image, render only the page that carries the cell or passage, cropped to the table or paragraph with its headings and notes.
