# Changelog

What each release of the review skills (`review`, `audit-review`, `review-digest`)
changed, newest first. The three skills share one version. Each entry names its rows
in `review/spec-changes.csv`, which records every requirement change in full.

Below 1.0 any release may change what the skills require of a run.

## 0.9.7 — 2026-11-23

- **Spatial pre-whitening (Conley–Kelly–Kozbur) is fixed in three places.** An audit
  found a pre-whitening run whose basis selection, standard errors, and choice of
  basis size were all wrong, and the skill's own runner would have let two of those errors
  through again.
  - The basis is selected on the model actually estimated, fixed effects included:
    `review/assets/prewhiten.R` takes them through a new `fe` argument. Leaving them
    out had moved one outcome's selected number of components from 22 to 1 or 27.
  - The focal coefficient's Conley standard error now comes from a new asset,
    `review/assets/conley_bartlett.R`: a Bartlett kernel, computed exactly by
    Frisch–Waugh–Lovell and never repaired. `fixest::vcov_conley` uses a uniform kernel
    and by default repairs a matrix that is not positive semi-definite, which rewrites
    the focal variance; in the audit that variance was negative before the repair.
  - When the selected number of components sits at the end of the search, the helper
    now flags it and warns: the rule found no interior minimum, so the basis size, not
    the data, chose it. The runner reports estimates over several basis sizes and a
    fixed-k path, each with the share of the focal regressor's variation it keeps.
  - The helper also warns when the coordinates look like longitude and latitude, and
    returns every candidate component for the fixed-k path.
- **Fast copies of replication packages.** Before running a package, the review reads
  its code for inefficiencies and rewrites them in a fast copy (`work/pkg_fast/`), which
  it runs in place of the deposit as shipped, whatever the package's runtime. The copy
  may be rewritten in any way or language but must compute the same thing and keep the
  authors' defects. It stands in for the deposit only once it reproduces the printed
  results or the deposit's shipped outputs, recorded with seeds and timings; where it
  matches neither, the authors' own code for that exhibit is run before a result is
  recorded as not reproduced. Slowness is not a finding against the paper. New
  reference `review/references/fast-execution.md`.
- **Shorter skill descriptions.** The `audit-review` and `ai-sweep` descriptions now say
  only what each skill does and when to use it; the detail moved into the body of
  `ai-sweep`. Neither skill's requirements changed.
- Spec rows R561 (added) and R562 (changed).

## 0.9.6 — 2026-11-18

- **Coordinators stay thin.** An audit's coordinator now holds only the skill, the
  progress and corrections files, the gates' result lines and its workers' reports.
  Workers do the re-runs, print and row checks, the re-read of the paper's claims, the
  instance hunts and any programs, and another worker confirms each mismatch one of
  them reports. Nothing is checked less: the same checks run, in short-lived contexts
  instead of one long one. In a review, the coordinator runs no stage or module itself
  where it can dispatch one, writes no programs inline and never re-opens what a worker
  has read.
- **Every agent hands over before it grows too long.** The limit of about eighty tool
  calls binds the coordinator and the challenge and verdict agents as well as module
  workers. A coordinator whose harness would end the run if it stopped hands the
  remaining steps to a fresh agent instead. Challenge groups are sized before dispatch
  from the evidence-under-test file.
- **The verdict agent consults the sources.** It no longer reads the article, appendix
  and deposit through. A worker opens the log, script or printed page a row turns on;
  the verdict agent opens it itself only when the worker's report leaves the row
  undecided, or where it sets a challenge ruling aside.
- Spec row R560 (process).

## 0.9.5 — 2026-11-17

- **Figures are reproduced like tables.** Every printed figure is rebuilt from the code
  that draws it and compared with print; "descriptive" is no exemption. The paper
  stage's consistency pass now walks figures as well as tables, and the audit's
  coverage gate fails any printed table or figure logged as not run or not examined.
- **Null claims are tested for equivalence.** A claim of no or negligible effect,
  whether the paper's or the review's own, is judged against a negligibility threshold
  and a smallest meaningful effect fixed in advance, and reads what it rules out off
  its equivalence interval, never off a minimum detectable effect. The challenge
  stage tests every such null. A new method note distils Fitzgerald (2026) on
  equivalence testing.
- **Normal-approximation check and bootstrap audit.** A headline object that is
  nonlinear in the estimates and printed with a normal-type standard error, and any
  object the authors bootstrapped, gets a Bayesian bootstrap to check whether the
  normal approximation describes its uncertainty. Every resampling loop the authors
  run is audited for draws in which a thin cell vanishes and a coefficient is
  silently zeroed or dropped. New method note on Andrews, Moon and Shapiro (2026)
  and Andrews and Shapiro (2026); new script `review/scripts/sk_distance.py`.
- **Shapley and LMG variance shares** are shares of the outcome's total variance only,
  never of R² or of explained variance; for regressions on collapsed cells the
  denominator is the individual-level total. `audit-review` checks it.
- **Source readers quote verbatim** with the printed page, as fully as the evidence
  needs; no brief caps quotation length.
- **Runs record their start date** (`Run started:` in `00_INTAKE.md`), and
  `audit-review`'s spec-drift check uses it to tell which of a version's requirements
  a run was given.
- **Fewer wasted agent turns.** Each stage and step is tagged as mechanical, analysis
  or verdict work, and every dispatch names its kind and model. Each overlapping check
  has one owner and runs once. A new script, `review/scripts/build_challenge_packet.py`,
  builds the challenge stage's evidence packet. Templates ship for the moments file and
  three ledgers, and `HANDOFF.md` inputs may name a directory.
- **Digest.** The verify pass reads the rendered preview before finalizing; every
  render checks for leaked internal field lines and unrendered Markdown; every required
  edit from a fact or coverage pass is applied, with scoped re-passes; the coverage
  check no longer fails correct mappings to very short issues.

Spec rows: R538–R559.

## 0.9.4 — 2026-10-29

- The digest's Assessment carries a short **What we know** paragraph, after the
  avenues and before the Caveats: what the article's evidence establishes, with the
  main numbers, following the review's bottom line.
- Each skill checks its clone for updates before starting (never mid-run), reports
  what the new release changes, and pulls with the operator's go. A clone held at a
  tag stays put.

Spec rows: R536 (added), R537 (process).

## 0.9.3 — 2026-10-28

- The digest prints one fixed line under its title, in the HTML and in its Markdown
  export: "Produced by AI agents and not independently verified." The renderer adds
  it; `ISSUES.md` never carries it.
- The README's *Limits* now say that the output is unverified until a person checks
  it, and that the gates catch mechanical errors, not every error of inference. The
  review is described as recording what the evidence supports, not as establishing
  what is true.

Spec row: R535 (added).

## 0.9.2 — 2026-10-27

- Model routing is guidance, not fixed assignments: fit it to the models, prices and
  harness available. *Agents and cost* in `review/SKILL.md` now names three rough
  kinds of task: mechanical (checkable by looking, so a cheaper model can do it),
  analysis (stage and module reports, the scripts a review writes, the provisional
  claim ledger, the coordinator) and verdict (the challenge and verdict stages, where
  the strongest available model buys most for least). With two models, analysis and
  verdict share the stronger; the challenge agent runs on a model at least as strong
  as the one that wrote what it tests. The section gives examples for a single model,
  Claude, OpenAI and a lead-and-worker harness. What a run produces is unchanged.

Spec row: R534 (process).

## 0.9.1 — 2026-10-26

- The independent-literature check now applies to every paper, not only to historical
  claims. Its sources depend on the kind of proposition: an estimated effect is
  checked against meta-analyses, replications and comments, working papers and
  preprints, registries, and other designs on the same population; a historical claim
  against repositories, archives and monographs. A meta-analysis that pools the target
  paper or its data does not count as independent. Each work consulted records whether
  it has been replicated, corrected or retracted, and independence is judged by data,
  sample, sources and design.
- `review/references/historiography-protocol.md` is renamed
  `review/references/literature-protocol.md`.

Spec row: R533.

## 0.9.0 — 2026-10-26

First public release: `review`, `audit-review` and `review-digest`, with `ai-sweep`
nested in `review-digest/ai-sweep/` as the engine of the digest's prose gate.
Changes from the last pre-release version:

- `python3` in every command means a Python 3.10+ interpreter with the packages the
  README lists; a virtual environment's interpreter is fine.
- A subagent the harness bars from writing files returns its report as text, and the
  coordinator saves it unchanged.
- Diagnostic modules: a module that does not apply writes a one-line
  `NOT_APPLICABLE` report; a module that fires runs as its own agent, writes its own
  report and appends to the shared ledgers under a lock.
- The code-and-data stage runs its gates only once the fired modules have reported.
- Clearer record formats for the robustness-claim scan, the claim ledger (now with a
  template in `review/assets/`), the challenge's two-direction evidence sort, and the
  ordering of findings in the verdict.
- `audit-review` initialises a repository in a job folder that has none, and sorts
  every erratum it routes back by the same test of whether it changes a verdict.
- `review-digest`: a slip that leaves every conclusion unchanged is routed but does
  not block the digest; staleness is judged by the manifest's file hashes (dates are
  only a hint); the fact sweep flags a number stated more precisely than its source.

Spec rows: R522–R532.
