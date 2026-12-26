# research_skills

Agent skills developed by The Catalogue of Errors Ltd
([isitcredible.com](https://isitcredible.com)). Each top-level folder is one skill.
The repository holds four skills: three that together review a research paper, and
one (`code-translator`) that translates Stata and MATLAB replication packages into
licence-free R, Python, and Octave code.

## What they do

Give an agent a published economics paper, its appendix, and its replication package,
and the review skills find out what the paper's evidence actually supports:

- **`review`** reads the paper and its earlier drafts, checks the code against the
  text, re-runs the replication package, audits how the data were built, and tests the
  results for fragility. An unscripted investigative stage then steps back from the
  checklist to trace surprises to their root causes, inspect raw descriptive and
  accounting reality, and test questions outside the paper's framing. After building
  the claim ledger, a fresh agent challenges every finding. Last, one agent decides,
  claim by claim, whether the paper's evidence supports it as printed, only in a
  narrower form, or not at all.
- **`audit-review`** asks whether the finished review is complete, accurate, and
  sound. Fresh agents read the paper before the review and check findings and holding
  claims against seven soundness questions: does the paper say what the finding
  alleges, does the reason support the conclusion, does the test fit the kind of
  claim, and does it survive the paper's strongest answer? The same bar applies for
  and against the paper. The audit records exceptions in `work/audit/soundness.md`,
  fixes authoritative outputs (`SYNTHESIS.md` and ledgers), routes substantive
  changes to the verdict stage, and takes in new evidence added after the fact.
- **`review-digest`** turns the audited review into a short digest for readers: the
  paper's headline claims, the issues that bear on them, most important first, and
  what the evidence leaves standing. Before it is final, one fresh reader checks the
  digest against both the published article (for fairness) and the review (for
  fidelity); any finding-bearing upstream error goes back to the audit.

Standalone companion skill:

- **`code-translator`** translates Stata `.do`/`.ado` replication packages into
  readable, licence-free R or Python code (and runs MATLAB `.m` files under GNU
  Octave with shims), backed by a SQLite knowledge base of Stata commands and
  conventions (`references/ports.sqlite`) and a bundled R/Python port library
  (`lib/common.R` and `lib/common.py`, about 330 public functions across 91 modules).

## What you get

During a review, the agent sends a short note after each stage on what it now knows
about the paper. At the end it tells you, in plain words, what the evidence shows, what
the review could not check, and anything that needs your decision. For example, for an invented
paper:

> The paper's evidence supports a smaller claim than it makes. Canal parishes did see
> faster wage growth, but about half of the printed effect comes from a coding error:
> twelve parishes are entered twice in the wage file. Corrected, the effect falls from
> 9 to 4 per cent and is no longer significant once the standard errors allow for the
> few counties in the sample. The claim that canals *caused* the rise is not
> established: the canal parishes were already growing faster before the canals opened.

The review's full statement is `SYNTHESIS.md`, in the review folder. The digest,
`DIGEST.html`, is a self-contained page of up to 4,000 words that you can read in
a sitting or send to someone else. Each issue in it opens by saying what it means
for the paper's claim, then gives the decisive numbers. For `code-translator`, you
get ordinary R, Python, or Octave scripts (calling `lib/common.{R,py}` where needed)
and a per-file report of command mappings, verified matches, and open gaps.

## How to run it

1. **Make a folder for the paper** containing the published article, its online
   appendix, any working-paper versions, and the unzipped replication package. The
   `review` skill's intake section gives the file names.
2. **Ask your agent to review the paper.** A full review takes several hours.
3. **Ask it to audit the review.** The audit rules on every finding, so it takes an
   hour or more.
4. **Ask it for the digest.**

If you later have new results to add (a new test, a corrected dataset), ask the agent
to add them to the review. The audit takes them in by a short path, and the digest
updates only the issues they change.

A long run can be resumed: each stage records where it has got to in `PROGRESS.md`.

**Without Stata or MATLAB (or standalone translation):** if `code-translator` is
installed beside `review`, the review falls back to it automatically once a native
search confirms Stata or MATLAB is absent, keeping author defects intact in
`work/pkg_fast/`. To use it on its own, point your agent at an unzipped replication
package and ask it to translate the package to R, Python, or Octave.

## Installation

The skills change often, so install them from a clone of this repository and link
them into your agent's skills folder. An update is then one `git pull`. Set
`SKILLS_DIR` to the folder your agent reads skills from:

```
git clone https://github.com/isitcredible/research_skills.git ~/research_skills
ln -s ~/research_skills/review ~/research_skills/audit-review ~/research_skills/review-digest ~/research_skills/code-translator "$SKILLS_DIR"/
```

The three review skills must sit side by side, because `audit-review` and
`review-digest` call the `review` skill's scripts by name (`code-translator` is
standalone and can also be installed on its own; placing it beside `review` lets
`review` fall back to it when Stata or MATLAB is unavailable):

```
skills/
├── review/
├── audit-review/
├── review-digest/
└── code-translator/
```

To use `ai-sweep` (the prose checker inside `review-digest`) on its own, also link
`review-digest/ai-sweep/` into the same folder. If your agent does not follow symbolic
links, copy the folders instead, and copy them again after each update.

### Updating

```
git -C ~/research_skills pull
```

Each skill checks for updates before it starts and pulls them with your go. Update
between runs, not in the middle of one. [`CHANGELOG.md`](CHANGELOG.md) says what each
release changed. To hold a project at one release, check out its tag
(`git -C ~/research_skills checkout v0.9.1`); `git -C ~/research_skills checkout main`
returns to the latest. Each run records the version it was made under.

## Requirements

- **Python 3.10 or later**, with `numpy`, `mistune` (the digest renderer), and
  `pytest` (the tests). `pandas` (for `.dta` and `.parquet` inputs),
  `matplotlib`, and `sympy`/`scipy` (for symbolic and numerical algebra checks)
  are optional. Where the skills write `python3`, they mean an interpreter with these
  packages, which may not be the one your operating system provides; a virtual
  environment is fine.
- **Poppler's `pdftotext` and `pdfinfo`** on your `PATH`.
- **Whatever the replication package needs**: Stata, R, or Python, with the packages
  its code loads. Few-cluster inference uses `boottest` in Stata, or
  `fwildclusterboot` or `wildboottest` in R and Python. Spatial pre-whitening uses R
  with `fixest`.
- **An agent harness that can start fresh subagents.** The challenge and verdict
  stages must run in contexts that never saw the work they test; without that, the
  review is marked unfinished. The digest's final reader check should also run fresh.
- **For `code-translator`:** R 4.4+ (`fixest`, `sandwich`, `survival`, `quantreg`,
  `jsonlite`, `ivreg2r`) and/or Python 3.11+ (`numpy`, `pandas`, `scipy`,
  `statsmodels`, `pyfixest`, `linearmodels`), plus GNU Octave 11+ when running
  MATLAB `.m` files.

Optional: a passage scanner. If the environment variable `PASSAGE_SCANNER` names one,
the digest's prose check uses it for a closer reading. Without it the prose check
runs its pattern checks only, and the digest's fresh reader check covers register and
fairness. A scanner is any executable called as `<scanner> scan FILE --questions BATTERY
--output DIR --chunk-chars N --overlap N`. It splits FILE into passages, answers the
battery's questions for each, and writes `manifest.json` (the passages), `summary.json`
(completion and coverage), and one file per passage under `judgments/`, each holding
`response.answers` keyed by question. The full contract is in the docstring of
`review-digest/ai-sweep/scripts/ai_sweep.py`.

Optional: an external PRNG scanner. If the environment variable `RNG_SCANNER`
names an executable (such as Dan Elton and the Metascience Observatory's
[`rngdetect`](https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector)),
`review/scripts/check_rng_streams.py` invokes
`<scanner> screen INPUT... --out DIR --margin-bits auto` after its built-in
FFT PRNG screen and collects hits from `*.json` files written to `DIR`
(`--no-external` skips it; `--external-timeout` sets the timeout in seconds).
Setting `RNGDETECT_MATLAB_EXPORT` or `RNGDETECT_STATA_EXPORT` also loads
optional pre-exported MATLAB `randn` and Stata `kiss32` `rnormal()` streams
into the built-in screener.

## Limits

- **Everything the skills produce is written by AI agents** and is unverified until a
  person checks it. The checks catch mechanical errors: a number that does not trace
  to a log, a quotation that does not match its source, a finding left out of the
  digest. They do not catch every error of inference or framing, so a review can still
  draw a conclusion its tests do not support. Check a finding against its evidence
  before relying on it. Every digest says so under its title.
- **A full review is long**: many agents, and several hours of compute and model time.
- **One agent decides the verdict.** Two runs on the same evidence can differ at the
  margin, mostly on whether a claim holds in a narrower form or is not established.
- **What the review cannot run is recorded, never guessed.** A review of a paper with
  proprietary data will leave much of it unchecked.
- **Some procedures are named in Stata or R terms**, and some packages fail on edge
  cases. The skills then require the procedure to be coded by hand from its
  definition, with the substitution stated.
- **Translation is not an interpreter (`code-translator`).** Unported Stata commands
  (`GAP` in `references/COMMANDS.md`) and MATLAB gaps are flagged rather than
  guessed, and random-number-dependent routines match only within simulation error
  across engines; always check translated outputs against author logs or printed
  tables.

## What the labels in the files mean

You never need these to use the skills; the agent reports in plain words. They are
here for anyone who opens the review folder.

**For each claim the paper makes:**

| Field | Values and meaning |
|---|---|
| centrality | `headline` (title, abstract, or stated contribution), `supporting` (a result a headline rests on), `peripheral` (an implication the paper does not test) |
| kind | `causal effect`, `measurement`, `association or prediction`, `description`, `argued interpretation`, `model result`: each kind owes a different test |
| holds | `holds` (the evidence supports it as printed), `narrower` (only a narrower version is supported, stated as the kernel), `not established` (the evidence does not deliver it; the review never says "refuted" unless an estimate excludes the claim) |
| ground | `error` (a verified mistake in data, code, construction, arithmetic, or citation), `reach` (the claim goes beyond what the design, data, or precision can show), `none` (the claim holds) |
| kernel, not established | what the evidence does support, and what the claim asserts beyond it |
| status | `settled`; `INTERIM` (a decisive test can still be run); `untested` (the paper offers no test of the kind the claim owes and the review could not supply one); `untested-here` (a test the review left unrun, which is a limit on the review); `unverifiable` (the authors never deposited the materials, which is a finding about the paper); `unverified-here` (a source the review could not obtain, which is a limit on the review) |
| evidence | for a claim that holds, the failable test the claim passed |

**For a run:**
- `COMPLETE`: every applicable check ran and was read.
- `INTERIM`: work the review can still do is unfinished, and it is named.
- `BLOCKED`: nothing could be anchored, with the evidence.

The audit's replication word rates the review's own evidence and reasoning, never
the paper:
- `TRUSTWORTHY`: every result the findings rest on re-ran and matches, and every
  finding and every claim that holds was ruled sound.
- `UNSOUND`: a result a finding rests on fails, or a finding the audit ruled unsound
  still stands and bears on a headline claim.
- `OPEN`: anything else, with the reason stated.

**Severity** (in the digest only) tells a reader where to look first:
- High: a headline claim is not established on a verified error or core design break (or a data-integrity finding at undisclosed discretion or worse affecting a headline).
- Medium: a headline claim holds only in a narrower form, or a secondary reach limit on a headline or supporting claim is not established.
- Low: a supporting claim holds only in a narrower form, a peripheral claim fails or narrows, or an issue maps to no claim.

The digest may depart from this with a stated reason. Within a severity it orders
issues by how much each removes from the paper's main claims. A fault that is a limit
of the review, not of the paper, is rated one step lower and said to be so.

Release changes are recorded in [`CHANGELOG.md`](CHANGELOG.md).

## Tests

Each skill's `scripts/tests/` folder holds its tests. Run them from the repository
root; `-p no:cacheprovider` keeps pytest from leaving a cache folder inside the
skills:

```
python3 -m pytest -q -p no:cacheprovider review/scripts/tests review/assets/tests audit-review/scripts/tests review-digest/scripts/tests review-digest/ai-sweep/scripts/tests code-translator/scripts/tests
```

## Licence

MIT. Copyright (c) 2026 The Catalogue of Errors Ltd ([isitcredible.com](https://isitcredible.com)).

This MIT licence covers `review`, `audit-review`, `review-digest`, and the skill
text, scripts, and knowledge base of `code-translator`. Exceptions and third-party
components:

- **Bundled port library (`code-translator/lib/common.R` and
  `code-translator/lib/common.py`):** distributed under the **GNU General Public
  License, Version 3 (GPL-3)** because several ports adapt GPL-3 packages
  (`ivreg2r`, `xtabond2`, `boottest`, plus R's `nmath` and `survival`); see
  [`code-translator/lib/LICENSE`](code-translator/lib/LICENSE) and
  [`code-translator/lib/NOTICE`](code-translator/lib/NOTICE) for full attributions,
  clean-room notes, and MIT notices for `reghdfe` and `bfmcorr`. The other skills
  in this repository do not link against `code-translator/lib/` and remain under
  the MIT licence.
- **Stata PRNG stream generators (`review/scripts/check_rng_streams.py`):**
  adapted from Dan Elton and the Metascience Observatory's
  [`rngdetect`](https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector)
  (Apache License, Version 2.0); see
  [`review/THIRD_PARTY_NOTICES.md`](review/THIRD_PARTY_NOTICES.md) for
  attribution, modifications, and the full Apache-2.0 licence text.

Stata is a registered trademark of StataCorp LLC; this project is not affiliated
with or endorsed by StataCorp.
