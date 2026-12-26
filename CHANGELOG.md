# Changelog

What each release of the repository (`review`, `audit-review`, `review-digest`,
and standalone `code-translator`) changed, newest first. The three review skills
share one suite version; `code-translator` carries its own version. Earlier entries
(through `0.9.12`) cite rows from the retired pre-1.0 `review/spec-changes.csv` log;
from `0.9.13` onward this file is the sole release log.

Below 1.0 any release may change what the skills require of a run.

## 0.10.1 — 2026-12-26

Adds an unscripted investigative stage (`review/investigate/`) between
`code-and-data` and `claims`, and strips seven compliance layers added in
`0.9.21` while keeping all soundness substance (the seven soundness questions,
claim kinds, the equal bar in both directions, and checking the digest against
the published article):

- **New Stage 3 investigative pass (`review/investigate/SKILL.md`,
  `review/paper/SKILL.md`, `review/code-and-data/SKILL.md`,
  `review/references/coordinator-protocol.md`).** Moves `review` from five
  stages to six. After `code-and-data` unpacks the deposit and runs the
  diagnostic modules, a fresh verdict-tier agent reads the published article
  alongside the raw data and first-pass surprises to trace anomalies to root
  causes, check raw descriptive and accounting reality, join files inspected
  separately by modules, and test outside-frame leads passed from `paper`.
  Promoted findings (`INV1, INV2, …`) enter `claims`, `challenge`, and
  `verdict` under the same rebuild and soundness bar; `## Threads checked and
  cleared` records the full denominator of exploratory threads that turned out
  benign or already covered. Pre-`0.10` jobs remain backwards-compatible in
  `build_challenge_packet.py` and `check_manifest.py` (which gates
  `review/investigate-REPORT.md` when `00_INTAKE.md` declares suite version
  `>= 0.10`); `check_suite_version.py` allows new minor/major series to start
  at `.1` as well as `.0`.
- **Exception-based soundness audit and no backwards-propagation into old stage
  reports (`audit-review/SKILL.md`, `review/scripts/check_manifest.py`,
  `review-digest/scripts/render_digest.py`).** Keeps all seven soundness
  questions across all findings, claims, and the review as a whole, while
  replacing the mandatory 10-field-per-item form and its duplicated parser with
  a concise three-section `work/audit/soundness.md` (`## Overall assessment`,
  `## Findings and claims requiring changes` for actual faults or borderline
  items only, and `## Standing findings and claims`). Fixes apply to the
  authoritative outputs (`SYNTHESIS.md` and CSV ledgers) without chasing
  wording tweaks or withdrawn IDs back into historical stage/module reports or
  challenge reports; removed `standing_finding_ids` from both gate scripts and
  removed the re-audit temporary `INTERIM`/`OPEN` status flip.
- **Single fresh digest reader and no stamp or pause deadlocks
  (`review-digest/SKILL.md`, `audit-review/SKILL.md`,
  `review/references/coordinator-protocol.md`,
  `review-digest/scripts/render_digest.py`).** Collapses the separate fairness
  and fidelity digest readers into one fresh verdict-tier reader writing
  `work/digest/reader-check.md` (reading the published article first for
  fairness, then `SYNTHESIS.md` and `claim-ledger.csv` for fidelity). Removes
  `issues-sha256:` stamps (`--issues-hash`), the ban on proposing replacement
  wording, micro-formatting word-count/page-regex gates, `operator: keep`, and
  hard round caps that froze runs over minor slips. Mechanical slips are fixed
  directly against primary files; only genuine finding-bearing upstream faults
  return to `audit-review`.
- **Lighter CSV and challenge-packet gates (`review/scripts/check_manifest.py`,
  `review/scripts/build_challenge_packet.py`, `review/SKILL.md`,
  `review/references/construction-validity.md`, `review/claims/SKILL.md`,
  `review/references/chain-map-protocol.md`,
  `review/modules/measurement-diagnostics/SKILL.md`).** Keeps all substantive
  Rule 8 paired-difference and sensitivity rules while removing the brittle
  free-text mini-DSL regex compiler (`matters:`/`movement:`/`case:`,
  `test: <row>` parsing inside `evidence`, bare single-word `status` failures,
  literal `Transmission (J1):` warnings, and `exempt: outcome is a single
  figure` — `moments.json` files with `N = 1` on both sides now skip SD, min,
  and max automatically). Challenge Packet Section 3b surfaces `row_role`,
  `notes`, and full perturbation-group member rows directly to `challenge`.

## 0.9.25 — 2026-12-26

Fixes for the IV-diagnostics inference gate and the spelled-out cluster-count
exemption:

- **Clause- and table-aware IV-diagnostics check
  (`review/scripts/check_inference.py`).** F7 now evaluates prose lines clause
  by clause (splitting on semicolons and sentence breaks) and Markdown tables
  per cell and column rather than across whole lines, fixes the `"has/have not
  been computed"` typo and bare `"no Anderson-Rubin/AR/VtF"` negation patterns,
  and stops companion disclaimers (such as `"Jackknife AR set [0.1, 0.9]; VtF
  not reported"`) from rejecting valid Anderson–Rubin sets while rejecting
  missing-test lines such as `"WCR-S p=.03; no Anderson-Rubin set is available"`
  and `"The jackknife AR set has not been computed"`.
- **Spelled-out cluster-count boundary (`review/scripts/check_manifest.py`).**
  Added hyphen and tens-word lookbehinds on the 1–3 cluster exemption so
  compound spelled-out counts such as `"twenty-three clusters dropped"` or
  `"thirty two clusters omitted"` no longer suppress the Check 13 interaction
  warning.

## 0.9.24 — 2026-12-26

Closed handoff leaks between review stages and the digest, added raw-data and
mechanism-coherence sanity checks, and fixed an exhibit-parsing bug in
`check_coverage.py`:

- **Robustness-claims handoff (`review/claims`, `review/verdict`, `audit-review`).**
  Every `CONTRADICTED` row in `analysis/paper/robustness-claims.csv` (and every
  `QUALIFIED` row that narrows a headline/supporting claim or exposes an
  undisclosed exhibit contradiction) must now map into `claim-ledger.csv` and
  `SYNTHESIS.md`, even when the sentence sits in the body or appendix.
- **Verified code/data errors and mechanisms retained through synthesis and
  digest (`review/verdict`, `review-digest`).** `SYNTHESIS.md`'s `Data integrity`
  section must record every `differs` and `not-implemented` row from
  `formula-map.csv`, every verified data-construction error, and every
  exhibit-to-text contradiction regardless of whether repairing it flips a
  headline. `review-digest` retains non-headline verified errors in a compact
  grouped issue or table, and its fidelity read checks that compression does not
  silently drop distinct verified mechanisms, sample omissions, or coding/data
  bugs carried in `SYNTHESIS.md`.
- **Raw-data, accounting, merge, and mechanism-coherence checks
  (`review/code-and-data`, `review/claims`, `review/references/anomaly-tests.md`,
  `review/modules/scale-sensitive-diagnostics`).** Added explicit checks for:
  raw aggregate totals and treatment/policy shares across pre-, treatment-, and
  post-policy periods; treated/control domain composition (and testing exclusion
  of out-of-domain units); stock–flow and share-bound identities (e.g. flows
  exceeding stocks, exposure shares above 100 per cent from wrong denominators,
  mixed deflators); stripped leading zeros in integer-stored hierarchical codes
  and largest absent units/countries from panel merges (diagnosing root causes
  rather than logging symptoms alone); subgroup mechanism coherence (whether the
  subgroups driving the main outcome also carry the claimed mechanism);
  branch-by-branch FE/interaction matching in `formula-map.csv`; and flagging
  Poisson/PPML estimated on log- or IHS-transformed outcomes.
- **Coverage gate and Appendix C/I/V/X/L regex fix
  (`audit-review/scripts/check_coverage.py`).** Added deterministic checks
  failing uncovered `CONTRADICTED` robustness rows (`robustness:row<N>`) and
  anchored `differs`/`not-implemented` `formula-map.csv` rows
  (`formula-map:row<N>`) missing from `SYNTHESIS.md` (with `coverage-na.csv`
  support and non-blocking warnings for uncovered `QUALIFIED` rows), and fixed
  the `DISPLAY` regex ordering so Appendix `C`/`I`/`V`/`X`/`L` exhibits
  (`Table C.2`, `Figure C.2`) are no longer truncated to Roman numerals
  (`Table C`, `Figure C`).

## 0.9.23 — 2026-12-25

Follow-up fixes for four gaps caught after `v0.9.22`:

- **Cluster-count exemption (`review/scripts/check_manifest.py`).** Required a
  word boundary and drop/leave/omit/exclude context around 1–3 clusters so
  multi-cluster exclusions such as `"drop 12 clusters"` or `"drop 13 clusters"`
  and incidental mentions of 3 clusters no longer skip the Check 13 interaction
  warning.
- **Negated IV-diagnostics lines (`review/scripts/check_inference.py`).** F7 now
  rejects negated lines reporting a missing test (such as `"The jackknife AR set
  was not computed"`, `"Could not compute WCR-S Anderson-Rubin CI"`, or
  `"Jackknife VtF: omitted"`), while still accepting valid unbounded results and
  explicit `not applicable` waivers.
- **Restored Rule 8 guidance (`review/SKILL.md`).** Restored the rule for choosing
  `matters:` from the claim (a change of sign, or of the size or comparison the
  paper's sentence asserts, with the half-estimate default when no size is given
  and a reason required for any other figure).
- **`code-translator` 0.5.2 (`code-translator/scripts/scan_package.py`).** Added
  single-line `if <expr>` and `else` prefix parsing so inline commands on the same
  line as `if` or `else` are scanned rather than skipped.

## 0.9.22 — 2026-12-25

Post-audit hardening and a compression pass across the core review-suite skills.
Fixes bugs found in the gate scripts, tightens few-cluster and leave-one-out rules,
and cuts the eight core `SKILL.md` files from 31,116 to 14,589 words (−53 per cent)
without dropping any soundness, audit, or verification rule.

- **Compressed core skill files (`review`, `audit-review`, `review-digest`).**
  Removed duplicated essays that already live in `review/references/`
  (`soundness.md`, `construction-validity.md`, `few-clusters.md`,
  `design-matrix.md`) and prose restatements of script internals. Fairness and
  fidelity digest readers now specify what is wrong and what a revision must say
  without drafting replacement copy, so the compiler writes the fix and the same
  reader can verify and stamp it (only verbatim or near-verbatim reader-drafted
  wording requires a fresh reader); downstream propagation of already-verified
  audit fixes into stage and module reports no longer spawns another full-paper
  soundness auditor. Added round caps on audit slip-fix re-reads (2 rounds) and
  digest fairness passes (3 total passes, at most 2 corrections per block).
- **Statistical and workflow rules (`review`, `audit-review`, `review-digest`).**
  - Leave-one-out checks dropping 1–3 clusters (or 1 unclustered unit) are exempt
    from paired-resample movement intervals (where omitted folds force zero
    differences) and use `change:` checked numerically against `matters:`;
    dropping 4 or more clusters requires a paired interaction or Gelman–Stern
    test.
  - Under few or unequal clusters or shocks, the null-imposed jackknife/WCR-S
    Anderson–Rubin set decides for instrumented estimates, with jackknife VtF as a
    companion (`few-clusters.md`, `iv-shift-share.md`, `iv-diagnostics/SKILL.md`).
    Clarified Hansen's adjusted CV3 interval versus Bell–McCaffrey CR2.
  - Fixed the omitted-variable bias sign in `construction-validity.md`, aligned
    the shift-share shock-cluster exposure-sum rule, scoped mandatory Shapley
    variance shares to headline estimates and claims about explanatory share,
    aligned pre-deposit-policy severity wording in `review-digest`, and synced
    re-audit status resets in `audit-review`.
- **Gate scripts.**
  - `build_challenge_packet.py` and `check_manifest.py`: fixed `95% CI` and
    `95 per cent CI` parsing so `95` is never read as a point estimate; fixed
    asymmetric confidence intervals in `effect_lost()`; added numeric checking of
    `change:` shifts against `matters:` (rejecting `claim unaltered` when the
    shift reaches `matters:`); stopped withdrawn tests from counting as passed
    checks and stopped withdrawn findings from hiding claims listed beside them;
    aligned estimand/unit baseline matching and 1–3 cluster leave-one-out
    exemptions.
  - `check_inference.py`: updated F7 to accept `boottest …, ar jk`, jackknife or
    WCR-S Anderson–Rubin sets, randomization inference on Anderson–Rubin, and
    jackknife VtF, while rejecting ordinary CR1 null-imposed AR and `AR(1)` /
    `AR(p)` false positives.
  - `check_facts.py`, `check_style.py`, `render_digest.py`, `build_manifest.py`,
    and `check_coverage.py`: fixed cross-gate exception bypasses in
    `ISSUES.exceptions.md`, `ERRATA.md` gating alignment, `reader-check.md`
    deadlocks, and manifest/coverage edge cases.
  - 754 tests pass from the release repository.
- **`code-translator` 0.5.1.** `scan_package.py` now preserves commands after
  `by`/`bysort`/`svy:` prefixes, leading braces, and leading local or global
  macros (including colons and nested locals), handles nested parentheses,
  macros before commas, `qui: mata:`, `///` continuations, and `://` URLs,
  eliminates the `acreg id(network)` false gap, and stops bare `xtivreg2` from
  poisoning other options.

## 0.9.21 — 2026-12-25

Every stage that writes, passes, or rules on a finding now answers for whether the
finding is right. Since late October `audit-review` had checked a review only for
gaps and mechanical errors and left untouched the question of whether its findings
were sound; this release restores that judgement and applies it to the paper's
advantage and disadvantage alike. A review audited under an earlier version needs
the new audit step before a digest will finalize (`audit-review/SKILL.md`, "Short
paths").

- **Seven questions of soundness (`review/references/soundness.md`).** Does the
  paper say what the finding alleges; does each defect defeat the claim alone, only
  together with others, or not at all, and would curing it change the conclusion;
  does the test fit the kind of claim; would the paper's strongest answer survive;
  is the wording no stronger than the evidence; is any calculation the review built
  checked and named as the review's; and is anything in the paper's favour left
  out. `challenge`, `verdict`, `audit-review`, and `review-digest` all apply them.
- **The audit rules on findings (`audit-review/SKILL.md`).** Fresh auditors read
  the paper before the review and close a block for each finding, each headline or
  supporting claim, the whole review, and its opening section
  (`work/audit/soundness.md`). A finding ruled unsound is reworded, rebuilt, or
  withdrawn, and a change that alters a conclusion goes back to the verdict stage.
  `TRUSTWORTHY` now requires every block closed sound.
- **Kinds of claim (`review/claims/SKILL.md`, `review/references/design-matrix.md`).**
  The claim ledger gains a `kind` column (causal effect, measurement, association
  or prediction, description, argued interpretation, model result). Each kind owes
  a different test, and a claim graded `holds` must name in `test:` a test it
  could have failed. New status `untested-here` marks a test the review left
  unrun.
- **Rules that fixed a grade before the evidence was seen are removed.** A design
  with one or two treated units is graded on the method it can defend; a claim is
  `untested` only where neither the paper nor the review supplied the test; a
  perturbation of the estimate a claim needs counts whichever way it comes out; a
  claim of no effect can hold; an unbounded weak-instrument set that rejects zero
  has a grade; a correction worked out from printed cells can support a finding.
- **Robustness checks are judged on the movement of the estimate (`review/SKILL.md`
  Rule 8, `review/references/construction-validity.md`).** Three cases, decided on
  the paired difference against what would matter to the claim: *stable*, *moved*,
  *cannot separate*. A check that leaves an effect no longer distinguishable from
  zero is not a pass; an undecided check is neither a pass nor a failure; a stack
  of adjustments is judged like any other variant. Each test row records
  `matters:`, `movement:`, and `case:` in the manifest.
- **Inference with few treated clusters (`review/SKILL.md` Rule 9,
  `review/references/designs/few-clusters.md`).** CV3 against t(G−1) rejects a true
  null too often when few clusters are treated, so it is read with Hansen's
  adjusted interval or Bell–McCaffrey degrees of freedom; for an instrumented
  estimate the weak-instrument-robust set decides.
- **The digest gets two fresh reads (`review-digest/SKILL.md`).** A fairness reader
  given only the article and the draft rules on each issue, and may say what the
  digest leaves out; a fidelity reader checks the draft against the review. A fault
  introduced by the digest is fixed there; a fault in the review halts the digest
  and returns to the audit. Severity is set out as a list, and a limit of the
  review is rated one step below a limit of the paper. A preview says on the page
  that it is not final.
- **Gate scripts.** `check_manifest.py` checks the `kind` column, the `test:` entry
  and what it names, recorded cases against their own intervals, the moments files,
  and the soundness record; `build_challenge_packet.py` prints each test row's role,
  what would matter, the movement, and the case, and can build a packet for named
  findings or one module; `render_digest.py --finalize` refuses an unaudited or
  unsound finding and an empty fairness block; `check_facts.py` reads "7 per cent"
  as it reads "7%" and ignores binned files. 741 tests pass.
- **`code-translator` 0.5.0.** The intake scanner lists Mata blocks (it had dropped
  them), reads the options of the panel commands and commands after `eststo:`-style
  prefixes, and treats `xtreg` with no model option as random effects, as Stata
  does. `ports.sql`, `ports.sqlite`, and `COMMANDS.md` were regenerated together.

## 0.9.20 — 2026-12-23

Tightened symbolic and numerical algebra verification in `review` for derived
equations, formal proofs, and reviewer-proposed algebraic corrections.

- **Formula-map algebra checks (`review/code-and-data/SKILL.md`).** Required
  load-bearing derived equations — first-order conditions, comparative statics,
  decompositions, and welfare or variance formulas, including in empirical and
  hybrid papers — to be verified in a saved Python script (`sympy` plus seeded
  randomized and boundary numerical checks) rather than eyeballed in prose,
  routing full proofs and theorems to `theory-diagnostics`.
- **Paired symbolic-and-numeric proof discipline
  (`review/modules/theory-diagnostics/SKILL.md`,
  `review/references/designs/theory-and-models.md`).** Replaced the brief SymPy
  note with explicit rules across attacker, defender, and judge roles: derive
  from primitives in code rather than prose (including any proposed
  correction), declare stated parameter domains explicitly (`real=True`,
  `positive=True`, bounds), check both `derived - printed` and
  `derived / printed`, pair symbolic simplification with seeded asymmetric
  randomized and near-boundary numerical evaluation plus central
  finite-difference gradient checks, search computationally for counterexamples
  while asserting every stated hypothesis numerically, and audit attacker
  scripts for hidden domain or principal-branch slips.
- **Runnable recipe and optional dependencies
  (`review/references/software-examples.md`, `README.md`).** Added a
  `Symbolic and numerical algebra checks (SymPy + NumPy)` recipe and noted
  optional `sympy` and `scipy` packages in `README.md`.

## 0.9.19 — 2026-12-23

Integrated `code-translator` as `review`'s explicit fallback when native Stata
or MATLAB is unavailable, and aligned repository documentation across all four
skills.

- **Missing-Stata/MATLAB fallback (`review`, `code-translator`).** Updated
  `review/SKILL.md`, `review/code-and-data/SKILL.md`,
  `review/references/software-examples.md`, `review/references/fast-execution.md`,
  and `code-translator/SKILL.md` so `review` invokes `code-translator` (when
  installed) after exhausting native search, writing translated code into
  `work/pkg_fast/` with author defects intact and recording missing-engine status
  and any `GAP`s in `EQUIVALENCE.md`.
- **Documentation (`README.md`, `CHANGELOG.md`).** Added `code-translator`
  outputs, standalone and fallback usage, and limits to `README.md`, updated the
  digest ceiling note in `README.md` from 3,000 to 4,000 words, and updated the
  `CHANGELOG.md` header to cover all four released skills.

## 0.9.18 — 2026-12-23

Fixed digest over-compression and coefficient-cluttered summaries in
`review-digest`.

- **Separate Assessment synthesis check and 4,000-word ceiling (`render_digest.py`).**
  Restored `WORD_CEILING` from 3,000 to 4,000 rendered words (excluding
  `## References`), raised the `## Summary` warning threshold to 320 words
  (target `<= 250`), and added `_assessment_synthesis_words()` so the opening
  synthesis of `## Assessment` is measured separately from **Avenues**,
  **What we know**, and **Caveats** (warning above 450 words, target `<= 350`;
  whole Assessment warns above 850 words). Previously, bundling all four
  sub-blocks under a 350-word warning squeezed multi-issue Assessment syntheses
  below 100 words.
- **Unpacked prose, evaluative Assessment, and bigger-picture What we know
  (`review-digest/SKILL.md`).** Updated principles, format guidance, and Step 3
  reader-check criteria to require unpacked plain English rather than
  telegraphic number-stacks, a plain-English evaluative synthesis in Assessment
  rather than an issue-number roll-call, and a bigger-picture **What we know**
  paragraph connecting surviving results to the paper's wider question without
  distracting regression coefficients, estimator jargon, or table numbers.
- **Tests.** Updated `review-digest/scripts/tests/test_render_digest.py` to
  cover the 4,000-word ceiling and the separate Assessment synthesis vs
  full-Assessment warning thresholds.

## 0.9.17 — 2026-12-19

Added the standalone `code-translator` skill (`v0.4.0`) for translating Stata and
MATLAB replication packages into licence-free R, Python, and Octave code.

- **New skill: `code-translator` (`v0.4.0`).** Includes the intake scanner
  (`scripts/scan_package.py`), SQLite command/convention knowledge base
  (`scripts/ports.py`, `references/ports.sqlite`, `references/ports.sql`,
  `references/COMMANDS.md`, `references/CONVENTIONS.md` with 75 verified Chicago
  author–year references), unit tests (`scripts/tests/test_code_translator.py`),
  and the bundled GPL-3 port library (`lib/common.R`, `lib/common.py`,
  `lib/LICENSE`, `lib/NOTICE` — about 330 public functions across 91 modules,
  including a compatibility guard for `pyfixest` ≥ 0.70).
- **`review/references/fast-execution.md`.** Updated the cross-reference to point
  to the `code-translator` skill's mapping table.
- **Documentation and licence notices.** Updated `README.md` and `scrub-allow.txt`
  to cover `code-translator` and document the GPL-3 licence on
  `code-translator/lib/common.{R,py}` alongside the MIT licence on the rest of
  the repository.

## 0.9.16 — 2026-12-19

Updated `review` inference guidance and `check_inference.py` for upstream fixes
in Stata `boottest` (≥ 4.5.4), `csdid` (≥ 2.0), and `rdrobust` (R ≥ 4.1.3 /
Stata ≥ 11.1.2).

- **`boottest` ≥ 4.5.4 (WCR-S non-zero nulls, Anderson–Rubin null imposition,
  and exit-code propagation).** Retired the `boottest` ≤ 4.5.3 workaround rules
  (mandatory `noci`, blocking `boottest ..., ar`, and requiring
  `assert !missing(r(p))` after every call) across `small-n-diagnostics`,
  `iv-diagnostics`, `few-clusters.md`, `iv-shift-share.md`,
  `construction-validity.md`, `fitzgerald_2026_equivalence_testing.md`, and
  `check_inference.py` (F8–F10 retired; `boottest ..., jk` and
  `boottest ..., ar jk` now pass directly). Require `boottest` ≥ 4.5.4 (retaining
  the fallback notes for environments stuck on ≤ 4.5.3 and the note on
  collapsing interacted `reghdfe` absorbed FEs), while tightening F1 to reject
  untagged `nonull` (WCU) calls alongside plain WCR-C calls.
- **`csdid` ≥ 2.0 and `honestdid`.** Updated `did-event-study-diagnostics`,
  `did-panel-sc.md`, `construction-validity.md`, and `check_inference.py` (F11)
  to accept `base_period(universal)` alongside `long2`, document `csdid` ≥ 2.0's
  new defaults (`notyettreated`, `base_period(universal)`, multiplier bootstrap
  with `rseed(#)`), switch the recipe from removed `estore()` to
  `estat event, post`, and warn that `csdid` ≥ 2.0 places the zero reference
  row (`Tm1`) inside `e(b)`, which must be skipped in `honestdid`'s
  `pre()`/`post()` positions.
- **`rdrobust` 4.1.2/4.1.3 and Stata 11.1.2.** Noted in `rdd.md` that these
  releases fix the R row-order dependency (`4.1.2`) and Fuzzy RD `scalepar != 1`
  variance scaling (`4.1.3` / Stata `11.1.2`).

## 0.9.15 — 2026-12-18

Integrated the Stata PRNG detector from Dan Elton and the Metascience
Observatory's `rngdetect` (`rngdetect/generators/stata.py`, commit `9dc566d`,
Apache-2.0) into `review/scripts/check_rng_streams.py`.

- **Native Stata 14+ `mt64` `rnormal()` and bit-exact `runiform()`.** Added
  `stata_mt64:rnormal` (Knuth's Algorithm M with a 64-bucket Walker alias table,
  plus `rnormal_from_raw` for mid-session offsets) and applied the bit-exact
  low-bit fix `((x >> 11) | 1) * 2^-53` to `stata_mt64:runiform`. Vectorized
  Stata stream generation inside `StreamBank` and added a fresh-session alias
  for Stata's launch seed (`123456789`).
- **Stata `.dta` `float32` precision and optional `kiss32` `rnormal()` export.**
  Added `float32`-aware decimal-grain inference so rounded default-`float`
  columns in Stata `.dta` files retain their rounding grain during affine
  verification, and added read-only loading of `RNGDETECT_STATA_EXPORT`
  (`rnormal_kiss32.bin` or `rnormal_kiss32_part*.dta`) for `stata_kiss32:rnormal`.
- **Attribution and tests.** Added `review/THIRD_PARTY_NOTICES.md` (upstream
  `NOTICE`, modification summary, citation, and full Apache License 2.0 text),
  updated `review/references/anomaly-tests.md`, and expanded
  `review/scripts/tests/test_check_rng_streams.py` against StataNow 19.5
  reference outputs.

## 0.9.14 — 2026-12-15

Banned observed (post-hoc) power across `review`, restored methodological and
operational guardrails dropped during the `0.9.13` compression, tightened
`review-digest` length and readability, and added battery proportionality.

- **Banned observed (post-hoc) power and aligned design-power rules.** Replaced
  Rule 8's *"simulate power against the paper's estimate"* wording across
  `review/SKILL.md`, `code-and-data`, `challenge`, `small-n-diagnostics`,
  `synthetic-control-diagnostics`, `construction-validity.md`, `design-matrix.md`,
  `few-clusters.md`, and the Cohen, Fitzgerald, Gelman–Carlin, and
  Cattaneo–Feng–Titiunik cribs. Agents are now explicitly barred from evaluating
  power at an estimator's own observed point estimate and SE (a monotone
  transform of its *p*-value). Reviewer-added tests are checked for
  uninformativeness via 95 per cent CI overlap, SE inflation, or (for non-Wald
  tests) design MDE / simulated power over externally grounded plausible effects.
  Re-linked `gelman_carlin_2014_type_ms.md` from `code-and-data/SKILL.md` and
  `design-matrix.md`, requiring external benchmarks only and clear labelling as
  Gelman–Carlin Type S/M design analysis rather than "retrospective power".
- **Restored guardrails dropped in the `0.9.13` compression.** Restored the
  data-audit evidence-ladder safeguards in `code-and-data` and `verdict` (rung-1
  cap on unexplained anomalies lacking their source, ruling out version
  differences, OCR, and reviewer bugs before rungs 4–5, coding-range
  interpretations, `INTERNAL_ONLY` scope warning, and treating a printed method
  contradicted by deposited data as rung 2); Rule 8's equivalence-threshold
  sources (pre-results, break-even, or external benchmark) and printed-method
  exemption; manifest `validity` rules (including degenerate-inference
  corrections) in `code-and-data` and `audit-review`; the single-factor
  Shapley/LMG $\eta^2$ carve-out in `code-and-data` and `design-matrix.md`;
  equivalence symmetry, baseline-covering CI burden, and weak-IV inverted-bounds
  decoding in `challenge`; `rebuttal` label-checking and spatial sentence-split
  guidance in `claims`; anti-gaming and `HANDOFF.md` `## excluded` dispositions
  in `audit-review`; and upstream-file protection, report-sourced numbers, and
  `evidence:` level definitions in `review-digest`.
- **Tighter, more readable digests and battery proportionality.** Removed the
  1,500-word digest floor in `review-digest` (target `<= 2,000` words;
  `render_digest.py --finalize` ceiling lowered from 4,000 to 3,000 words with
  tighter Summary/Assessment targets), calibrated severity defaults toward 1–4
  `High` issues, added an optional `ground: error|reach` badge (`Error` /
  `Design & reach`) across `render_digest.py`, `check_facts.py`, and
  `check_style.py`, adopted verdict-tagged headline summary bullets, brief
  clearly introduced tables when clearer than prose, and a ban on backticked
  ordinary numbers, and added a proportionality rule to `code-and-data/SKILL.md`
  to avoid redundant permutations once an upstream defect settles an estimand.

## 0.9.13 — 2026-12-13

Major simplification across all three skills: retired brittle compliance-paperwork
scripts and duplicate ledgers, cut the eight core skill instructions by roughly
three-fifths, and fixed script edge cases surfaced on fixture and real-paper runs.

- **Retired compliance-paperwork scripts and pre-1.0 fossils.** Removed
  `review/spec-changes.csv`, `audit-review/references/legacy-migration.md`,
  `audit-review/scripts/{check_spec_drift.py,check_generalizations.py,check_overclaims.py}`,
  and `review-digest/scripts/{check_ledger_coverage.py,check_fairness.py,fairness-questions.json}`
  along with their sidecar disposition files (`spec-drift.csv`,
  `work/audit/{generalizations,overclaims}.csv`, `ISSUES.coverage.md`, `FAIRNESS.md`).
  The substantive rules (matching generalizations to signed tables, avoiding collapse
  language on precision loss, covering every headline and supporting finding, and
  avoiding motive attribution) stay as checks for the fresh `challenge`, `verdict`,
  and digest `reader-check` passes. `render_digest.py --finalize` now runs two
  mechanical checks (`check_facts.py` and `check_style.py`), makes `verdict:`
  optional in `ISSUES.md` frontmatter, and unifies digest exceptions into a single
  `ISSUES.exceptions.md` file.
- **Single source of truth for ledgers.** `analysis/claims/claim-ledger.csv` is now
  the sole structured claim ledger (no duplicate claim tables in `claims-REPORT.md`
  or `SYNTHESIS.md`, and no machine-parsed scorecard header). Folded
  `feasibility-matrix.csv`, `construction-ledger.md`, `data-findings.csv`, and
  `driver-matrix.csv` into their stage reports, dropped `ledger_item` and `consumer`
  from `battery-manifest.csv`, and cut `check_manifest.py` by two-fifths by removing
  legacy migration shims, bidirectional consumer bookkeeping, and three-way claim
  table synchronization.
- **Deduplicated core skill instructions.** Single-sourced repeated rules across the
  eight core `SKILL.md` files (cutting them from 137.6 KB / 20,937 words to 57.4 KB /
  7,316 words) and moved specialized statistical recipes into on-demand references
  and modules while keeping the analytical and statistical machinery intact.
- **Script and citation fixes.** Normalized Unicode minus (`−`) before digits and
  skipped bibliography quotes in `## References` in `check_facts.py`; stripped
  `:lineno` and `:start-end` suffixes in `render_digest.py` `sources:` paths;
  prevented `ai_sweep.py` from merging consecutive Markdown bullets into synthetic
  long sentences and added sentence splits before backticked tokens and bold/italic
  capitals; added CSV overflow-column detection (`csv.DictReader` `None` key),
  estimand-matched baseline lookup (no cross-unit fallback), and z-scored near-zero
  mean guards in `check_manifest.py`; tightened hand-written bootstrap and
  cluster-jackknife warnings and allowed plain-English "wild cluster bootstrap" in
  `ISSUES.md` and `SYNTHESIS.md` Section 2 in `check_inference.py`; recorded the
  full citation for Conley, Kelly, and Kozbur (2026, UCD WP26/11) in `spatial.md`
  and `prewhiten.R`; and clarified finalization ordering (`--finalize` followed by
  `--stale-check`) in `review-digest/SKILL.md`.

## 0.9.12 — 2026-12-12

PRNG stream screening, support beyond economics regression deposits, and
statistical and gate fixes from real-paper test runs.

- **PRNG stream screening and spreadsheet inventory.** Added
  `review/scripts/check_rng_streams.py` to screen every deposited data file
  and spreadsheet (including figure-only and representative sheets) for seeded
  PRNG streams and write per-sheet numeric summaries, with an optional
  external deep-scanner hook (`RNG_SCANNER`, configurable `--external-timeout`,
  preserving partial JSON hits on timeout). `deposit_inventory.py` now
  inspects `.xlsx`/`.xlsm` workbooks and lists their sheets, and `code-and-data`
  reconciles sheet row counts against captions and escalates confirmed PRNG
  matches on purported empirical data to the full data audit. (R608, R612)
- **Broader support beyond economics regression packages.** Added an
  error-budgeted vector-PDF digitization path for plotted-only and
  no-deposit papers, optional rebuild columns in `formula-map.csv`, non-IV
  Estimator table layouts (including association/descriptive rows),
  non-economist digest prose and evidence-gap phrasing in Caveats, saved
  arithmetic scripts on printed numbers in `paper/`, and re-runnable challenge
  scripts with hash-verified raw inputs and output-directory arguments.
  Clarified non-econometric and single-series checks across
  `chain-map-protocol.md` and six diagnostic modules (`small-n-diagnostics`,
  `controls-samples-diagnostics`, `experiment-diagnostics`,
  `time-series-diagnostics`, `quantitative-model-diagnostics`,
  `scale-sensitive-diagnostics`), and exempted pure added-control and
  component-split checks whose sample and outcome are unchanged from writing
  duplicate moments files. (R609, R612)
- **Statistical and grading fixes.** Fixed the few-clusters worst-case rule
  without cluster fixed effects (`min(G*(0), G*(1))` across
  `small-n-diagnostics`, `few-clusters.md`, and the MacKinnon–Nielsen–Webb
  crib), added a Stata `jackknife, cluster(): reghdfe/ivreghdfe/ppmlhdfe`
  `e(N_reps)` check (`check_inference.py` F15), restricted Lee bounds to
  binary treatments, narrowed the shift-share trigger on ordinary country
  averages with $K \gg N$ CV3 calibration, added a matched-noise spatial
  placebo fallback when `spatInfer` is unavailable, unified the
  whimsical-assumptions script prefix to `wa_`, and clarified non-numeric
  theory rows, hedged conclusion headlines, unprinted non-rejection wording,
  deposit-feasible `INTERIM` vs `untested`, operator-waived `unverified-here`
  sources, and `TRUSTWORTHY` separation from undeposited author material. (R610)
- **Script bug fixes across the suite.** Fixed delimited-prefix `spec_id`
  matching and multi-cell fallback in `build_challenge_packet.py` and
  `check_manifest.py`, added alternate finding headings and clean
  review-built and ledger-cited rows in `build_challenge_packet.py`, tightened
  `boottest` F10 and CV3 string-literal parsing in `check_inference.py`,
  supported `superseded`/`withdrawn` states and provisional audit re-entry
  rows (blocked at `COMPLETE`) in `check_manifest.py` and `build_manifest.py`,
  improved PDF reading-order, furniture, and hyphenation handling plus
  path-verified image-confirmed quote rulings in `check_facts.py`, inherited
  design-level severity in `check_ledger_coverage.py`, added folder and
  log-inode exclusions in `build_manifest.py`, added source, page, and snippet
  reporting in `check_coverage.py`, accepted `verified-selective` dispositions
  in `check_generalizations.py`, and added ISO timestamp and optional-git
  support to `check_spec_drift.py` and `check_suite_version.py`. (R611)

## 0.9.11 — 2026-12-12

Fixes from the fixture and real-paper test runs.

- **Deposits with data but no code.** Where a replication package holds the data
  for a result but not its code, `code-and-data` writes the analysis from the printed
  methods and the data, reproduces the printed numbers, and runs every check on it;
  missing code is recorded as a partial deposit rather than blocking the stage. (R602)
- **No stub files for non-applicable modules.** A module that does not apply records
  its reason directly on its `module-walk.md` row instead of writing a separate stub
  file; `check_manifest.py` Check 8 inspects the reason column directly. (R603)
- **Short form for `SYNTHESIS.md`'s claim table.** The synthesis table matches
  `claim-ledger.csv` exactly on centrality, holds, ground, and status, and may give
  the kernel, not-established text, and strongest defence in a short form while the
  CSV keeps them in full. (R604)
- **Wording slips no longer leave a finished digest stale.** A mechanical slip
  found while compiling the digest is fixed in `ISSUES.md` and logged in `ERRATA.md`
  only (`finding-bearing: no`); the digest stays final and current, and the next
  audit carries the fix upstream and closes the erratum. Top-level apparatus files
  changed after the handoff no longer make `--stale-check` report `STALE`, while
  declared primaries and files in subdirectories still do. (R607)
- **Clearer operator reporting.** Dropped the vague "how far to trust" item from
  `review/references/reporting-to-the-operator.md`, `review/SKILL.md`, and the
  README; a clean reproduction is baseline, never a verdict on the paper.
- **Gate and clarification fixes.** Fixed edge cases in `check_inference.py`,
  `check_manifest.py`, `build_challenge_packet.py`, `check_generalizations.py`,
  `check_facts.py`, and `check_ledger_coverage.py`, and folded 20 stage
  clarifications from the fixture test into the skill texts. (R605, R606)

## 0.9.10 — 2026-12-11

Plainer to use. The checks on the paper's evidence and on the digest's facts are
unchanged; the paperwork that checked the paperwork is gone, and the skills now talk
to the person running them in plain words.

- **Plain reporting.** A new guide, `review/references/reporting-to-the-operator.md`,
  governs everything the person sees: a short note after each stage, with no pause, and
  a plain final message from each skill saying what the evidence shows, how far to
  trust it, and anything that needs a decision. No IDs, status words, check names,
  claim counts, or relayed subagent reports. (R597)
- **The digest's checks without the stamping.** `render_digest.py --finalize` now runs
  the four checks itself and refuses only on substance: an unfinished review, evidence
  the audit did not accept, an open error that bears on a finding, a failing check,
  internal fields that would render, or more than 4,000 words. No `gate:` lines, hashes,
  or re-passes after each edit. A changed input or a report the handoff does not
  mention is a note, not a refusal. (R589–R591, R593)
- **One reader check.** A single fresh read at the end replaces the separate fact,
  coverage, and verify passes. Edits after it re-open it only if they change what an
  issue claims. (R592)
- **Shorter, plainer digests.** The 4,000-word ceiling binds; section and issue budgets
  are guidance. No claim counts; each issue opens with what it means for the paper's
  claim. The prose check prints plain-language notes on IDs, record labels, and talk
  about checks. (R593, R595, R596)
- **Adding new evidence to a finished review** has a short path through the audit and
  the digest, touching only what the new results change. (R598)
- **Faster fact check.** Large data files are left out of the fact check's corpus by
  default and listed. (R594)
- **One answer to "is it finished?"** `check_manifest.py` fails when the synthesis and
  the handoff disagree on the run's status. (R599)
- **The synthesis states findings, not history**, with a plain bottom line of about 600
  words. (R600)
- **Plain texts.** The skill files and this README are rewritten in plain language,
  with every requirement kept. (R601)

## 0.9.9 — 2026-12-08

- **Causal-claim grading calibration.**
  - **Strongest-defence clause narrowed:** an untestable defence shields nothing when
    it rests on undeposited materials, a printed statement contradicted by deposited
    data, or an identifying assumption (exclusion, parallel trends, no confounding)
    that is the paper's burden to support; other print-supported untestable defences
    shield only against a secondary anomaly or diagnostic gap.
  - **Weak-IV inference failure covers causal sign as well as magnitude:** a
    two-sided unbounded weak-IV-robust set or an insignificant first stage at the
    deciding inference level makes any causal claim (sign or size) `not established`
    (`ground = reach`), leaving at most the reduced-form association in `kernel` (a
    one-sided bounded robust set excluding zero still supports sign). `SYNTHESIS.md`'s
    Estimator table records `magnitude`, `causal sign only`, `reduced form only`, or
    `none` alongside one-sided vs two-sided boundedness.
  - **Diagnostic-routed spatial deciding level:** every empirical or causal row and
    the Estimator table name the deciding inference level and its diagnostic basis —
    Conley out to the residual Moran's *I* correlation range (or county/region
    clustering) when spatial-persistence diagnostics support stationary residuals, and
    Müller–Watson SCPC at a stated, data-justified `avc` bound only when persistence
    diagnostics establish non-stationary or persistent residuals (grading on the
    corroborated level with sensitivity recorded in `not_established` when persistence
    diagnostics are underpowered or ambiguous). Sentence-splitting is reserved for
    cases where one required level genuinely lacks a valid test.
  - **Conditional-assumption kernels vs identification breakdown:** `narrower`
    requires a supported substantive claim on a narrower scope, size, precision,
    population, or sample and is never earned merely by adding a contested identifying
    assumption (`"if exclusion holds"`, `"conditional on parallel trends"`) into
    `kernel` (disclosed illustrative parameter assumptions and qualitative historical
    interpretations stay under `claim-grading-cases.md` §2–§3). A causal claim is
    `not established` not only when an evidenced confounder removes it, but also when
    the paper's supporting case for its identifying assumption breaks down across
    independent checks (substantive post-control covariate imbalance, failed
    discriminating placebos or pre-trends, primary-source contradiction of the stated
    institutional mechanism, or a `tested` chain-map break — mere untestability in
    principle with clean design checks does not fail a causal claim).
- **Headline-only synthesis header and lead-finding priority.**
  - `SYNTHESIS.md`'s `Replication:` header counts deduplicated `headline` claim-ledger
    rows only (`Replication: <STATUS> · Headline: <e> error (...) · <r> reach (...) · <h> hold`),
    with the full breakdown across `headline`, `supporting`, and `peripheral` rows in
    `## Counts`. `check_manifest.py` Check 11 verifies `centrality` sync and
    `Headline:` header counts while continuing to accept legacy all-row headers with a
    warning.
  - `SYNTHESIS.md`'s bottom line leads with the challenged finding that removes the
    paper's core empirical support — prioritizing a verified upstream `error` in
    outcome, data, or code construction that overturns core estimates or identifying
    tests ahead of a purely inferential `reach` limit rather than ranking mechanically
    by headline-row count, and never treating a bare reduced-form correlation on a
    broken or confounded instrument as rescuing a causal claim.
- **Digest ranking, plumbing gate, and digestibility.**
  - **Severity-tier ranking:** `review-digest` orders issues below the lead finding by
    severity tier (`High` > `Medium` > `Low`), using case logic and paper order within
    each tier; a `Medium` or `Low` issue may sit above a `High` issue only when that
    `High` issue directly depends on it, never merely for sharing a topic cluster.
  - **Leaked-plumbing gate:** `review-digest` bars AI model or vendor names, per-issue
    model-checked or no-human-audit disclaimers (covered globally by the renderer's
    fixed top line), and operator workflow narration from rendered prose;
    `check_style.py` adds mechanical checks for model/vendor brand names and
    operator-workflow phrasing outside `## References`.
  - **Concision budgets, visible card summaries, inert slips, and length telemetry:**
    `review-digest` targets 1,500–3,500 rendered words excluding `## References`
    (`## Summary` ≤ 250; `## Assessment` ≤ 350 with no second issue-by-issue
    walkthrough; `High` issues 100–220 words / ceiling ~300; `Medium` 60–150 / ceiling
    ~220; `Low` 40–100), consolidates tightly coupled findings into fewer sharper
    issues, allows truly inert `F…` finding blocks and `peripheral` slips to be
    excluded (`excluded: inert — <reason>`) or grouped into one compact `Low` list
    (≤ 150 words total), and requires a one-line `summary:` (≤ 30 words) rendered
    visibly on each collapsed HTML card. `render_digest.py` reports rendered word
    counts and prints non-blocking `DIGEST WARN` lines for length overruns or missing
    summaries.
- Spec rows: R578–R588.

## 0.9.8 — 2026-12-04

- **Conley spatial-SE gate (`check_inference.py` F14).** Every R call to `fixest`'s
  uniform-kernel Conley estimator (`vcov_conley()`, `conley()`, `vcov = "conley"` /
  `~conley`) must carry the `conley-uniform-robustness` tag marking it as a
  diagnostic or reproduction rather than a reported result; a tagged call omitting
  `vcov_fix = FALSE` warns, and `vcov_fix` passed to estimation functions (`feols`
  and kin, which ignore it) fails even when tagged. `check_inference.py` also warns
  when `spatial_prewhiten()` omits `fe` in a file fitting fixed effects; `prewhiten.R`
  catches swapped degree coordinates and always flags a boundary basis size; and
  `run_ckk()` guards collinear regressors.
- **Self-audit calibration, `ground` split, and mechanical prose and sync gates.**
  - Conditional magnitudes on disclosed illustrative assumptions with stated values
    are judged across the assumption's empirically warranted range, and
    `whimsical-assumptions-diagnostics` check 4 applies only to formal or worst-case
    bounds.
  - One claim-ledger row per distinct claim across title, abstract, introduction,
    and conclusion (deduplicating restatements with all page locators); uncontradicted
    qualitative interpretations consistent with cited evidence are graded `narrower`
    (`reach`) rather than `holds` or `not established`; single design limits are
    recorded once as design-level findings.
  - **Caveat decay:** a qualifier stated only in the body does not rescue an
    unqualified abstract or conclusion; `claims` and `verdict` credit the body page
    while capping the headline at `narrower` and highlighting caveat decay explicitly.
  - **Verified errors separated from reach limits (`ground`):** `claim-ledger.csv`,
    `SYNTHESIS.md`'s header line and `## Counts`, and `review-digest` carry `ground`
    (`error` | `reach` | `none`) so verified errors of fact, data, code, arithmetic,
    or citation are never mixed into one count with scope, assumption, or design
    limits.
  - **Generalization gate:** `audit-review/scripts/check_generalizations.py` (step 2f)
    checks universal and directional summaries in `SYNTHESIS.md` against signed tables
    beside them and gates verified dispositions in `work/audit/generalizations.csv`.
  - **Primary-source protection:** sources outside `04_replication_*/` stay untouched
    (small standalone sources copied into `lit/` with origins in `lit/ACQUISITION.md`;
    large archives read in place; derived files written under `work/`, never in place).
  - **Verdict write-back and three-way sync:** `verdict` writes final grades back to
    `analysis/claims/claim-ledger.csv`, and `check_manifest.py` Check 11 fails on any
    three-way disagreement among `claim-ledger.csv`, `SYNTHESIS.md`'s `## Claim ledger`,
    and its header counts.
- **Join-the-dots causal-chain synthesis and source accounting.**
  - `code-and-data` records construct composition, coverage/weighting design, and
    identifying margins in `source-coverage.csv` and runs composition sensitivity.
  - New script `review/scripts/source_accounting.py` decomposes pooled OLS, DiD,
    panel, RCT, time-series, IV, and fuzzy-RDD estimates along their natural
    identifying margins with mandatory within-group vs between-group splits and
    opposite-sign cancellation flags (descriptive under Rule 8).
  - Before building the provisional claim ledger, a bounded chain-map subagent
    (`review/references/chain-map-protocol.md`) writes `analysis/claims/chain-map.md`,
    gated by `check_manifest.py` Check 12 and carried into `challenge`, `verdict`,
    and `audit-review`.
- **Sensitivity discipline (reverse *p*-hacking check).**
  - Four optional, backward-compatible manifest columns (`variant_class`,
    `stacked_from`, `causal_timing`, `perturbation_group`) in `battery-manifest.csv`
    leave `variant_of` exclusively for Rule 6 repairs. `check_manifest.py` Check 13
    gates marginal parent decomposition for `stacked` variants, Cinelli–Forney–Pearl
    causal-model notes on reviewer-added post-treatment or contemporaneous controls,
    a ban on verdict-bearing nested `subsample`-in-`subsample` outside paper-stated
    partitions, paired interaction tests on multi-unit exclusions, and attenuation
    vs SE-inflation / CI-cover diagnostics (legacy manifests pass with one warning).
  - `build_challenge_packet.py` Section 3b surfaces sensitivity rows, `stacked_from`
    parent estimates, perturbation-group survival tables, and Check 13 flags;
    `challenge` audits reviewer degrees of freedom symmetrically; `verdict` Rule 8
    requires parent estimates, full perturbation-group denominators, and bars
    overclaiming verbs on flagged non-correction rows while keeping `ground` as the
    sole top-level split.
  - New mechanical post-verdict gate `audit-review/scripts/check_overclaims.py`
    (step 2g) flags overclaiming verbs in `SYNTHESIS.md` whenever `results.csv` holds
    sensitivity hazards and requires verified dispositions in
    `work/audit/overclaims.csv` (exiting 0 immediately when no hazards exist).
- **Lean refactoring and layering (process).** Split coordinator plumbing into
  `review/references/coordinator-protocol.md` (with model-neutral tier examples),
  extracted special-case grading rubrics into `review/references/claim-grading-cases.md`
  and pre-v0.8 rules into `audit-review/references/legacy-migration.md`, split
  `design-matrix.md` and `software-examples.md` into slim cross-design cores plus
  eight co-located family files under `review/references/designs/`, trimmed the
  heaviest modules, and exposed full check lists via `--help` on gate scripts.
- **Reference updates.** Verified published *AER* citations and Table 3A/3B lookup
  rules for Lee, McCrary, Moreira, and Porter (2022) in
  `review/references/methods/mackinnon_nielsen_webb_2023_few_clusters.md`; added
  acronym library searches and `%PDF` magic-byte verification to
  `review/references/source-protocol.md`.
- Spec rows: R563–R577.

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
