#!/usr/bin/env python3
"""check_manifest.py — assert the review's ledgers are checkable facts.

Run from the job root (the review folder) before COMPLETE is reported, and by
audit-review's completeness check.

Checks (FAIL = exit 1):

0. Schema. battery-manifest.csv has at least one data row with required columns
   `id, family, hypothesis, spec, artifact, seed, state, validity, row_role`,
   non-empty fields (`artifact`/`seed` may read `NA`, never blank), and valid
   enums (`state`, `validity`, `row_role`). results.csv must exist.
1. Every artifact-bearing row (`done`, `NONREPRODUCED`, `PROXY`) names an
   `artifact` resolving to an existing, non-empty file under the job tree.
2. Every artifact-bearing row has a `results.csv` row — matched by artifact
   path or by manifest ID → results `spec_id`.
4. Variant rows (`variant_of` non-empty) carry `patch` and `moments`, both
   resolving to real files; `moments` may instead read exactly
   `exempt: sample and outcome unchanged` (review Rule 6).
6. Moments. Every `moments` file named by a `done`, `NONREPRODUCED` or `PROXY`
   row, a split's included, is a readable JSON file with the outcome's mean,
   SD, min, max and N filled in for baseline and variant: FAIL when it is
   missing, unreadable, the unfilled template, or lacks one of them. An
   outcome that is one figure (one percentage, one index value) has no SD,
   minimum or maximum: where the row's `notes` carry exactly
   `exempt: outcome is a single figure`, alone or between semicolons, the file
   owes the figure as the mean and an N of 1 on both sides, and FAILs with any
   other N. WARN when the outcome mean shifts >10× or >10 SD from baseline,
   when N changes by more than 20 per cent, or when the variant's minimum or
   maximum lies outside the baseline's range by more than one baseline SD.
8. Module walk (`analysis/code-and-data/module-walk.md`) exists. Every fired
   module has a non-empty report (not a not-applicable stub); every non-fired
   module gives its reason (3+ words) on its walk row; and every module of the
   review skill (each folder under `modules/` beside this script's folder that
   holds a `SKILL.md`) has a row of its own, named by its exact folder name
   with a fired/not-fired value (the cell under the header's fired or status
   column, or else the first such value after the module's name: an `NA` in
   another cell of the row is not read as not fired). The modules missing a row are listed in one
   FAIL.
9. Robustness-claims ledger (`analysis/paper/robustness-claims.csv`) exists,
   and every row carries a valid `classification` and `evidence` (or one
   `NONE_FOUND` row naming the search stems).
10. Assumption ledger (`analysis/code-and-data/assumption-ledger.csv`), when
    `whimsical-assumptions-diagnostics` fires or the file exists, has valid
    enums, existing `artifact` paths, `warrant_source`, and consistent rulings.
11. Claim ledger (`analysis/claims/claim-ledger.csv`). Single source of truth
    for claim grades: unique `claim_id`s, valid `centrality`, `holds`, and
    `ground` (`error`/`reach` for non-holding rows; `none` for `holds`);
    `status`, where the column exists, one of `settled`, `INTERIM`,
    `provisional`, `untested`, `untested-here`, `unverifiable`,
    `unverified-here`, alone in the cell (a reason after the word FAILs:
    reasons go in `evidence`); `untested-here` (a feasible test the review
    left unrun) FAILs on a `headline` row, which is `INTERIM`;
    required once `SYNTHESIS.md` exists; no `provisional` and no `INTERIM`
    rows while `HANDOFF.md` status is `COMPLETE` (build_manifest.py refuses
    the same hand-off). A `headline` or `supporting` row
    graded `holds` has a `test:` entry in `evidence`, at the start of the cell
    or after a semicolon or line break (`test: <the test that could have
    failed>`): a WARN, and a FAIL once
    `HANDOFF.md` says `COMPLETE`. So too, for such a row: a `kind` that is
    empty (or has no column) or is not one of `causal effect`, `measurement`,
    `association or prediction`, `description`, `argued interpretation`,
    `model result`; a `test:` entry that reads `none owed`, whatever the kind
    (a conjecture, a description, and an interpretation owe the comparison
    with the paper's own results and sources, and the entry names what was
    opened); a `status` of `untested`, `untested-here`, or `INTERIM`
    (`unverifiable` and `unverified-here` record a missing source, not a
    missing test, and a row may hold with either); and a
    `test:` entry that names rows of battery-manifest.csv, not one of which
    is a test the claim passed. A named row is no such test when its
    `validity` is `invalid`, `unvalidated`, or `not-run`; when its
    `variant_class` is `baseline` (a reproduction of the printed estimate,
    which is the test of a `description` and of no other kind, whatever its
    `row_role`); when its `row_role` is `rebuttal` (it tests something the
    claim does not rest on); when it is a `single_change`, `stacked`,
    `subsample` or `external_data` row with no readable record of its case
    (the packet's "not tested"); when the case recorded in its `notes` is
    `cannot separate`, `claim narrowed`, or `claim reversed`, or is `moved
    towards zero` or `moved across zero` and the baseline's interval in
    results.csv does not include zero (a movement against a claim of an
    effect; the script cannot read what a claim asserts, so where every row
    the claim passed is such a movement from a baseline whose interval
    includes zero, or is `moved away from zero`, which is against a claim of
    no effect or of a stated size, it WARNs for the audit); or, for a `causal effect` or `association
    or prediction` claim, when it is recorded `stable` and its estimates show
    a lost effect (Check 13). One row that is a passed test is enough.
    Significance is not read: an `inference` row, or a placebo or balance row,
    is not failed here whatever its result. An entry that names no row is not
    failed for it. WARN only: the rows whose `test:` names no manifest row,
    listed in one line for the audit, since nothing here checked those tests;
    in a second line, each claim that holds while its `test:` names a row
    that went against it, or a row with no recorded case whose `p_value` is
    above 0.05, with the case or the value;
    no `kind` column; or a `headline`/`supporting` row that does not hold
    whose `kind` is empty or unknown.
12. Chain map (`analysis/claims/chain-map.md`), required once claims runs (or
    `--require-chain-map`): valid `Status: NOT_APPLICABLE — <reason>` stub, or
    non-empty `## Causal chain`, `## Joint-by-joint alignment` (each row
    carrying the word `tested`, `descriptive`, or `untested`, or the phrase
    `not a transmission joint`), and `## Joined-up chain assessment`. Only a
    table whose first column holds joint ids (`J1`, `J2a`) is read as joints;
    a `## Rival routes` list is not. WARN only: a joint with no
    `Transmission (J1): …` line (one for `J2` covers `J2a` and `J2b`), or
    tables of which none holds joint ids.
13. Sensitivity discipline (`variant_class`, `stacked_from`, `causal_timing`,
    `perturbation_group`): FAILs on dangling/missing `stacked_from` parents,
    nested verdict-bearing `subsample` without a paper-stated design partition,
    unannotated verdict-bearing `post_treatment`/`contemporaneous` controls,
    or a finished `single_change`, `stacked`, `subsample` or `external_data`
    row whose recorded `case:` its own figures contradict (`stable` where the
    interval of `movement:` reaches the `matters:` figure; `moved` where the
    interval includes zero or the estimated movement is smaller than that
    figure; `cannot separate` where the figures give one of the other two,
    unless the estimates show a lost effect, below; compared only where
    `matters:` is a plain number and `movement:` gives
    `<estimate> [<low>, <high>]`);
    WARNs on a finished `single_change`, `stacked`, `subsample` or
    `external_data` row whose `notes` hold no complete record of the movement
    test (`matters:`, `movement:` and `case:`, or for a measurement `matters:`,
    `change:` and `case:`): on a `verdict-bearing` row always, and on any such
    row that lost significance while its CI covers the baseline or its SE
    grew by more than a quarter with the coefficient within a quarter of the
    baseline (neither is a case: the movement itself is tested). Silent once
    the record is complete. A lost effect (review Rule 8) is read from the
    row's and its baseline's estimates in results.csv: the baseline is
    further from zero than the half-width of its own interval, the variant
    removes more than a quarter of it, and what remains is smaller than that
    half-width. The half-width is half the distance from `ci_low` to
    `ci_high` on the baseline's results row, or 1.96 standard errors where
    those cells are empty. It is not read where `matters:` carries a sign
    saying that only a movement away from zero matters. On a lost effect
    `cannot separate` is accepted whatever the interval of the movement, and
    a `verdict-bearing` row recorded `stable` WARNs (the script cannot see
    whether the claim needs the estimate to differ from zero).
    WARNs too on extreme CI width of an `inference` row,
    multi-unit subsamples lacking a paired interaction or Gelman–Stern test,
    finished `subsample` rows with no `variant_of` and no `moments` (Rule 6
    requires the moments of a split the review built), and families with
    finished `variant_of` rows but no `baseline` row. A blank `variant_class`
    is accepted: it is for a row that is no version of an estimate (a balance
    or placebo test on another outcome, a data-audit check).
14. Status agreement: `HANDOFF.md` `status:` agrees with `SYNTHESIS.md`
    `## Status`, and `HANDOFF.md` does not say `COMPLETE` while `SYNTHESIS.md`
    says `Replication: UNSOUND`, or says `Replication: OPEN` with no line
    `open because: <reason>` under `## Status`.
15. Soundness record (`work/audit/soundness.md`), required once `HANDOFF.md`
    status is `COMPLETE`: a block with a `ruling:` line for every `### D…` and
    `### F…` finding of `SYNTHESIS.md`, a `### Whole review` block and a
    `### Opening section` block; every `headline` and `supporting` claim id of
    the claim ledger in a block heading (which may carry
    `(rows: CL01, CL02)`); no
    open ruling; and no non-holding `headline` or `supporting` claim row with
    an empty `strongest_defence`. A block is closed when its ruling is
    `sound`; or `withdraw` and its finding is no longer a `### D…`/`### F…`
    heading of `SYNTHESIS.md` (for a block headed by a claim id, no longer a
    row of the claim ledger; for one headed by the ID of a stage, module or
    chain-map finding, no longer a `### <ID>` heading of the chain map or of
    a stage or module report). `### Whole review`, `### Opening section`, and
    any other block whose heading names no finding or claim are never closed
    by `withdraw`; an `### ADD…` block is closed only by
    `withdraw` (an adopted ADD has its block retitled with the new finding ID
    and ruled `sound`). A block left open by its ruling, those two section
    blocks included, is also closed by a line
    `operator: keep — <reason> (<yyyy-mm-dd>)` beneath it, the record of
    a dispute the operator decided by keeping the review's text; the hand-off
    is then not `COMPLETE` over `Replication: TRUSTWORTHY`, since the audit
    did not rule the text sound. The line is written only from a message the
    operator sent, which the script cannot see. Every other block is open. Before the handoff says
    `COMPLETE` each gap, open rulings included, is a WARN, with one more WARN
    saying that they become FAILs once `HANDOFF.md` says `COMPLETE` and that
    the script must be run again after it is written. A script cannot judge
    whether a finding is right; this check confirms only that the audit's
    judgement was made and recorded for every finding.
16. Files of a finished review, once `HANDOFF.md` says `COMPLETE`: FAIL when
    `SYNTHESIS.md`, a stage report (`review/paper-REPORT.md`,
    `review/code-and-data-REPORT.md`, `review/claims-REPORT.md`), or every
    `review/challenge-REPORT*.md` is absent or empty; WARN for each absent
    artefact of the audit's list that no other check has already failed
    (`drift-table.md`, `formula-map.csv`, `source-coverage.csv`, …), since some
    do not apply to some papers.

Checks (WARN = printed, exit 0):

5. Same-`estimand_id` non-robustness rows in results.csv disagreeing > 3·max(SE).
7. `unvalidated` rows with no `patch`/`moments` pointer.
17. `### <ID>` finding blocks of the paper, code-and-data and claims reports
    that sit outside a Findings section.
18. Rows of `source-coverage.csv` whose `coverage_status` is not
    `SOURCE_CHECKED`, `PARTIAL`, `INTERNAL_ONLY`, `BLOCKED` or
    `NOT_APPLICABLE`.

Usage:
    python3 check_manifest.py [--root <job root>] [--manifest PATH] [--results PATH]
Exit 0 = clean or warnings only; 1 = FAILs present.
"""
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_challenge_packet import (CONTRADICTS, change_crosses_zero, effect_lost,  # noqa: E402
                                    half_width, read_case, read_figures, recorded_case,
                                    unread_matters)

DONE = {"done", "nonreproduced", "proxy"}
STATES = ("done", "NONREPRODUCED", "PROXY", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE",
          "superseded", "withdrawn")
SPEC_SPLIT = re.compile(r"[:\s/(\[]")
ROBUSTNESS_CLASSES = {"single_change", "stacked", "subsample", "external_data"}
# `not-run`: a row never computed (BLOCKED, NOT_APPLICABLE, NOT_RUN), or one
# whose log exists but whose inputs this run could not read.
VALIDITY = ("clean", "unvalidated", "invalid", "not-run")
ROW_ROLES = ("verdict-bearing", "rebuttal")
REQUIRED_COLS = ("id", "family", "hypothesis", "spec", "artifact", "seed",
                 "state", "validity", "row_role")
NONEMPTY_COLS = ("id", "family", "hypothesis", "spec", "state", "validity", "row_role")
NA = "na"
MOMENTS_EXEMPT = "exempt: sample and outcome unchanged"
# In a row's `notes`: the outcome is one figure, which has no SD, minimum or maximum.
SINGLE_FIGURE = re.compile(r"(?i)(?:^|[;\n])[ \t]*exempt: outcome is a single figure[ \t]*(?=[;\n]|$)")

DEFAULTS = {
    "manifest": "analysis/code-and-data/battery-manifest.csv",
    "results": "analysis/code-and-data/results.csv",
}
MODULE_WALK = "analysis/code-and-data/module-walk.md"
# The review skill's own modules: <review skill>/modules/<name>/SKILL.md,
# found from this script's location, never from the job.
MODULES_DIR = Path(__file__).resolve().parent.parent / "modules"
ROBUSTNESS = "analysis/paper/robustness-claims.csv"
ASSUMPTIONS = "analysis/code-and-data/assumption-ledger.csv"
WHIMSY = "whimsical-assumptions-diagnostics"
SOURCE_COVERAGE = "analysis/code-and-data/source-coverage.csv"
CLAIM_LEDGER = "analysis/claims/claim-ledger.csv"
CHAIN_MAP = "analysis/claims/chain-map.md"
SYNTHESIS = "SYNTHESIS.md"
STAGE_REPORTS = ("review/paper-REPORT.md", "review/code-and-data-REPORT.md", "review/claims-REPORT.md")
CHALLENGE_REPORTS = "review/challenge-REPORT*.md"
# The rest of the audit's list of artefacts (audit-review, step 1).
ARTEFACTS = ("analysis/paper/drift-table.md", ROBUSTNESS, "analysis/code-and-data/formula-map.csv",
             SOURCE_COVERAGE, MODULE_WALK, CHAIN_MAP, CLAIM_LEDGER)
POST_CD_MARKERS = ("analysis/claims/claim-ledger.csv", "review/claims-REPORT.md", "SYNTHESIS.md")

NA_STUB = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE[*_`]*[ \t]*[—–:-]+[ \t]*\w", re.M)
NA_BARE = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE\b", re.M)
RUN_STATUS = re.compile(r"\b(COMPLETE|INTERIM|BLOCKED)\b")
# `status: COMPLETE`, optionally as a `- ` list item (build_manifest.py reads both).
HANDOFF_STATUS = re.compile(r"(?mi)^[ \t]*(?:[-*][ \t]+)?status\s*:\s*`?(COMPLETE|INTERIM|BLOCKED)\b")
REPLICATION = re.compile(r"(?i)\bReplication[*_`]*[ \t]*:[ \t*_`]*([A-Za-z]+)")
OPEN_BECAUSE = re.compile(r"(?mi)^[ \t>*_`-]*open because[*_`]*[ \t]*:[ \t*_`]*\w")

_FIRED_HDR = re.compile(r"\b(fired?|fires|status|ran|run)\b", re.I)
_REASON_HDR = re.compile(r"\b(reason|evidence|rationale|justification|basis|why|notes?|explanation)\b", re.I)
_NON_REASON_HDR = re.compile(
    r"\b(module|family|result\s*family|status|fired|applicable|condition|trigger|"
    r"feature|design\s*feature|report|artifact|file|path|stub)\b", re.I
)
_MD_SEP_CELL = re.compile(r"^:?-{2,}:?$")

A_COLS = ("id", "assumption", "kind", "grounding", "conclusions", "relaxation",
          "artifact", "effect", "warrant", "warrant_source", "ruling", "note")
A_NONEMPTY = ("id", "assumption", "kind", "grounding", "conclusions", "effect", "warrant", "ruling")
A_KINDS = ("stated", "structural", "closure", "exclusion", "bridge")
A_EFFECTS = ("SIGN_FLIP", "MATERIAL", "IMMATERIAL", "BUILT_IN", "NO_COUNTERPART", "THRESHOLD", "UNTESTED")
A_WARRANTS = ("SUPPORTED", "CONTESTED", "CONTRADICTED", "UNANCHORED", "CONVENIENCE")
A_RULINGS = ("WHIMSICAL", "FRAGILE", "CRITICAL_WARRANTED", "INERT", "DISCARDED", "CONSUMED", "UNRESOLVED")

CL_CENTRALITY = ("headline", "supporting", "peripheral")
CL_HOLDS = ("holds", "narrower", "not established")
CL_GROUNDS = ("error", "reach", "none")
CL_STATUS = ("settled", "INTERIM", "provisional", "untested", "untested-here",
             "unverifiable", "unverified-here")
# `coverage_status` of source-coverage.csv (code-and-data/SKILL.md, "Source status").
SC_STATUS = ("SOURCE_CHECKED", "PARTIAL", "INTERNAL_ONLY", "BLOCKED", "NOT_APPLICABLE")
CL_KINDS = ("causal effect", "measurement", "association or prediction", "description",
            "argued interpretation", "model result")
# Statuses no holding row can have.
# `unverifiable` and `unverified-here` record a missing source, not a missing
# test, so a row may hold on its printed evidence with either.
CL_NOT_TESTED = ("untested", "untested-here", "INTERIM")
BAD_VALIDITY = ("invalid", "unvalidated", "not-run")
# `test: <the test that could have failed>` as an entry of the evidence cell;
# the group is its text, up to the next semicolon or line break.
_TEST_ENTRY = re.compile(r"(?im)(?:^|;)[ \t]*[*_`]*test[*_`]*[ \t]*:[ \t*_`]*([^\s;*_`][^;\n]*)")
# A defined status word at the head of a cell that goes on to say more.
_CL_STATUS_LEAD = re.compile(r"(?i)(" + "|".join(sorted(CL_STATUS, key=len, reverse=True)) + r")(?![\w-])")
# A joint's evidential basis, or the verdict of a joint that fails the transmission test.
JOINT_BASIS = re.compile(r"\b(?:tested|descriptive|untested)\b|\bnot\s+a\s+transmission\s+joint\b", re.I)

SENS_COLS = ("variant_class", "stacked_from", "causal_timing", "perturbation_group")
VARIANT_CLASSES = ("baseline", "correction", "inference", "single_change",
                   "stacked", "subsample", "external_data")
CAUSAL_TIMINGS = ("pre_treatment", "contemporaneous", "post_treatment", "na")
_CFP_NOTE_RE = re.compile(
    r"\bcfp\b|cinelli|model\s*\d+|mediator|collider|confounder|neutral\s+control|"
    r"orthogonal|back-?door|exogenous\s+shock|geopolitical\s+shock|"
    r"causal\s*(?:graph|model|role|path|diagram)", re.I,
)
_DESIGN_PARTITION_RE = re.compile(
    r"design[- ]partition|stated[- ]partition|paper(?:'s)?[- ]partition|"
    r"explicit[- ]partition|design[- ]split", re.I,
)
_LOO_OR_DATA_EXEMPT_RE = re.compile(
    r"single[- ]unit|leave[- ]one(?:[- ][a-z]+)?[- ]out|\bloo\b|drop[- ]one|"
    r"\b(?:leave|drop(?:ping)?|omit(?:ting)?|exclud(?:e|ing))[- ]+(?:one|two|three|1|2|3)[- ]+clusters?(?:[- ]out)?\b|"
    r"(?<![\d.\-–—])(?<!\btwenty )(?<!\bthirty )(?<!\bforty )(?<!\bfifty )(?<!\bsixty )(?<!\bseventy )(?<!\beighty )(?<!\bninety )"
    r"\b(?:1|2|3|one|two|three)[- ]+clusters?[- ]+(?:dropped|omitted|excluded|left[- ]out)\b|"
    r"single[- ]country|single[- ]observation|measured[- ]only|data[- ]quality|"
    r"non[- ]imputed|source[- ]only|complete[- ]case", re.I,
)
_INTERACTION_TEST_RE = re.compile(
    r"interact|gelman[- ]stern|difference[- ]test|between[- ]group|"
    r"slope[- ]diff|subgroup[- ]diff|common[- ]ratio", re.I,
)


def case_recorded(notes, lost=False):
    """True when `notes` hold a complete record of the movement test, or of a
    measurement's change (references/construction-validity.md), as
    build_challenge_packet.py reads it for its table. `lost` says that the
    row's estimates show a lost effect (effect_lost)."""
    return read_case(notes, lost)[0] != "untested"


def load_csv(path):
    if not path.exists():
        return None, [], f"missing {path}"
    with path.open(newline="") as fh:
        rd = csv.DictReader(fh)
        rows = list(rd)
        cols = [c.strip() for c in (rd.fieldnames or [])]
    return rows, cols, None


def field(row, *names):
    for n in names:
        v = row.get(n)
        if v:
            return v.strip()
    return ""


def paths(row, *names):
    return [p.strip() for p in field(row, *names).split(";")
            if p.strip() and p.strip().lower() != NA]


def enum_check(rid, col, val, canon, fails, warns):
    low = {c.lower(): c for c in canon}
    if val.lower() in low:
        if val != low[val.lower()]:
            warns.append(f"{rid}: {col}='{val}' — canonical spelling is '{low[val.lower()]}'")
        return
    fails.append(f"{rid}: {col}='{val}' not in {{{', '.join(canon)}}}")


def _split_md_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    return [c.replace(r"\|", "|").strip() for c in re.split(r"(?<!\\)\|", s)]


def _md_section(text, heading_re):
    buf, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            if re.match(heading_re, line, re.I):
                inside = True
                continue
        elif inside:
            buf.append(line)
    return "\n".join(buf).strip()


def handoff_status(root):
    """HANDOFF.md's `status:` word (COMPLETE, INTERIM, or BLOCKED), or None."""
    hp = Path(root) / "HANDOFF.md"
    if not hp.is_file():
        return None
    hm = HANDOFF_STATUS.search(hp.read_text(encoding="utf-8", errors="replace"))
    return hm.group(1).upper() if hm else None


def synthesis_status(text):
    """(run status, Replication word) as SYNTHESIS.md states them.

    Both are read from the `## Status` section. A synthesis that states
    `Replication:` above its first `## ` heading, and not under `## Status`,
    is read there. A `Replication:` anywhere else (a ruling's history, say) is
    not the review's current rating and is ignored."""
    sec = re.search(r"(?ms)^##\s+Status\b(.*?)(?=^##\s|\Z)", text)
    body = sec.group(1) if sec else ""
    sm = RUN_STATUS.search(body)
    rm = REPLICATION.search(body) or REPLICATION.search(re.split(r"(?m)^##\s", text, maxsplit=1)[0])
    return (sm.group(1) if sm else None, rm.group(1).upper() if rm else None)


def open_because(text):
    """True when `## Status` of SYNTHESIS.md has an `open because: <reason>` line."""
    sec = re.search(r"(?ms)^##\s+Status\b(.*?)(?=^##\s|\Z)", text)
    return bool(sec and OPEN_BECAUSE.search(sec.group(1)))


def known_modules(modules_dir=None):
    """Folder names of the review skill's modules (those holding a SKILL.md),
    or None when the modules folder cannot be found beside the scripts."""
    d = Path(modules_dir) if modules_dir else MODULES_DIR
    if not d.is_dir():
        return None
    return sorted(p.name for p in d.iterdir() if (p / "SKILL.md").is_file())


def schema_check(cols, mrows, fails, warns):
    """Check 0 — required columns, non-empty fields, enums."""
    have = set(cols)
    for c in REQUIRED_COLS:
        if c not in have:
            fails.append(f"manifest missing required column '{c}'")
    for i, row in enumerate(mrows, 2):
        rid = field(row, "id") or f"row {i}"
        if None in row:
            fails.append(f"{rid} (line {i}): extra unquoted comma(s) / {len(row[None])} overflow column(s)")
            continue
        for c in NONEMPTY_COLS:
            if not field(row, c):
                fails.append(f"{rid}: required field '{c}' is empty")
        for c in ("artifact", "seed"):
            if c in have and not field(row, c):
                fails.append(f"{rid}: '{c}' is blank — write NA if none applies")
        st = field(row, "state")
        if st:
            enum_check(rid, "state", st, STATES, fails, warns)
        for c, canon in (("validity", VALIDITY), ("row_role", ROW_ROLES)):
            v = field(row, c)
            if v:
                enum_check(rid, c, v, canon, fails, warns)


MOMENTS_REQUIRED = ("mean", "sd", "min", "max", "n")


def moments_check(path, single=False):
    """(fault, [warnings]) for one moments file (assets/moments.json). The
    fault says why the file is no record of the outcome's moments, or is None.
    With `single` (the row's notes say that the outcome is a single figure),
    the file owes the mean and an N of 1, and no SD, minimum or maximum."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return f"cannot be read as JSON ({type(e).__name__})", []
    if not isinstance(data, dict) or not all(isinstance(data.get(s), dict) for s in ("baseline", "variant")):
        return "has no `baseline` and `variant` blocks (assets/moments.json is the template)", []

    def num(side, stat):
        try:
            v = float(data[side].get(f"outcome_{stat}"))
        except (TypeError, ValueError):
            return None
        return v if math.isfinite(v) else None

    b, v = ({stat: num(side, stat) for stat in MOMENTS_REQUIRED} for side in ("baseline", "variant"))
    required = ("mean", "n") if single else MOMENTS_REQUIRED
    empty = [f"{side}.outcome_{stat}" for side, vals in (("baseline", b), ("variant", v))
             for stat in required if vals[stat] is None]
    fault = None
    if len(empty) == 2 * len(required):
        fault = "is the unfilled template: no outcome moment is filled in"
    elif empty:
        fault = f"has no value for {', '.join(empty)}"
    elif single and (b["n"], v["n"]) != (1, 1):
        fault = (f"gives N of {b['n']:g} and {v['n']:g} for an outcome the row's notes exempt as a single "
                 "figure: one figure has an N of 1, and a sample owes its SD, minimum and maximum")

    warns = []
    mb, mv, sd = b["mean"], v["mean"], b["sd"]
    if None not in (mb, mv):
        if abs(mb) > 0 and (sd is None or sd <= 0 or abs(mb) >= 0.05 * sd) and abs(mv / mb) > 10:
            warns.append(f"variant outcome mean {mv:g} is {abs(mv/mb):.0f}× baseline {mb:g}")
        elif sd is not None and sd > 0 and abs(mv - mb) > 10 * sd:
            warns.append(f"variant outcome mean moved {abs(mv-mb)/sd:.0f} SD from baseline")
    if None not in (b["n"], v["n"]) and 5 * abs(v["n"] - b["n"]) > abs(b["n"]):
        warns.append(f"N goes from {b['n']:g} to {v['n']:g}, a change of more than 20 per cent")
    if None not in (sd, b["min"], b["max"]):
        out = [f"{word} {v[k]:g}" for k, word in (("min", "minimum"), ("max", "maximum"))
               if v[k] is not None and not b["min"] - sd <= v[k] <= b["max"] + sd]
        if out:
            warns.append(f"variant outcome {' and '.join(out)} outside the baseline's range "
                         f"[{b['min']:g}, {b['max']:g}] by more than one baseline SD ({sd:g})")
    return fault, warns


def module_walk_check(root, fails, warns=None, modules_dir=None):
    """Check 8: fired modules have reports; non-fired modules give a reason on
    their row; every module of the review skill has a row of its own."""
    walk = root / MODULE_WALK
    if not walk.is_file():
        fails.append(f"{MODULE_WALK} missing — the module-dispatch walk is a required artifact")
        return set()
    required = known_modules(modules_dir)
    # A module whose folder name lacks the usual suffix is still found by name.
    plain = sorted((m for m in required or () if not m.endswith("-diagnostics")), key=len, reverse=True)
    plain_re = (re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, plain)) + r")(?![\w-])", re.I)
                if plain else None)
    seen = 0
    fired_mods = set()
    walked = set()
    header = reason_cols = None
    for line in walk.read_text(errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            header = reason_cols = None
            continue
        cells = _split_md_row(line)
        if cells and all(_MD_SEP_CELL.match(c.replace(" ", "")) for c in cells if c):
            continue
        mods = [m.lower() for c in cells for m in re.findall(r"\b([a-z][a-z-]*-diagnostics)\b", c, re.I)]
        if not mods and plain_re:
            mods = [m.lower() for c in cells for m in plain_re.findall(c)]
        flags = [re.sub(r"[*_`]", "", c).strip().lower() for c in cells]
        not_fired = [i for i, f in enumerate(flags)
                     if f in ("no", "not fired", "not applicable", "na", "n/a", "unfired")
                     or re.search(r"\b(?:did not|never|not)\s+fire|\bno\s*[—–-]\s*did not fire", f)]
        fired_at = [i for i, f in enumerate(flags)
                    if i not in not_fired and (f in ("yes", "gap") or "fire" in f)]
        # The fired/not-fired value is the cell under the header's fired or
        # status column; failing that, the first such value after the module's
        # name. An `NA` in a later cell (no report, no seed) says nothing about
        # whether the module ran.
        named_at = next((i for i, c in enumerate(cells)
                         if re.search(r"\b[a-z][a-z-]*-diagnostics\b", c, re.I)
                         or (plain_re and plain_re.search(c))), -1)
        col = next((i for i, h in enumerate(header or ()) if _FIRED_HDR.search(h)), None)
        if col in not_fired or col in fired_at:
            flag_idx = col
        else:
            both = sorted(not_fired + fired_at)
            flag_idx = next((i for i in both if i > named_at), both[0] if both else None)
        fired = None if flag_idx is None else flag_idx in fired_at
        if not mods or fired is None:
            if header is None and cells:
                header = [re.sub(r"[*_`]", "", c).strip().lower() for c in cells]
                reason_cols = [i for i, h in enumerate(header) if _REASON_HDR.search(h)]
            continue
        mod = mods[0]
        seen += 1
        walked.add(mod)
        if fired:
            fired_mods.add(mod)
        listed = [x for c in cells for x in re.findall(r"`([^`]+\.md)`", c)]
        cands = listed + [f"analysis/code-and-data/{mod}-REPORT.md",
                          f"analysis/code-and-data/{mod.replace('-diagnostics', '')}-REPORT.md"]
        found = [root / c for c in cands if (root / c).is_file() and (root / c).stat().st_size > 0]
        ok = bool(found)
        if not fired and not ok:
            if reason_cols:
                check_idxs = [i for i in reason_cols if i < len(cells)]
            else:
                mod_idx = next((i for i, c in enumerate(cells)
                                if re.search(r"\b[a-z][a-z-]*-diagnostics\b", c, re.I)
                                or (plain_re and plain_re.search(c))), None)
                after = [i for i in range(flag_idx + 1, len(cells))
                         if i != mod_idx and not (header and i < len(header) and _NON_REASON_HDR.search(header[i]))]
                check_idxs = after or [i for i in range(len(cells))
                                       if i not in (flag_idx, mod_idx)
                                       and not (header and i < len(header) and _NON_REASON_HDR.search(header[i]))]
            ok = any(len(re.sub(r"[*_`|]", " ", re.sub(r"`[^`]+\.md`", " ", cells[i])).split()) >= 3
                     for i in check_idxs)
        if fired and any(NA_STUB.search(f.read_text(errors="replace")) for f in found):
            fails.append(f"module {mod}: fired but its report is a not-applicable stub — run the module")
        if not ok:
            if fired:
                fails.append(f"module {mod}: fired but no report found "
                             f"({', '.join(listed) or 'no path on its walk row'})")
            else:
                fails.append(f"module {mod}: not fired, but its walk row gives no reason")
    if not seen:
        fails.append(f"{MODULE_WALK}: no module rows with a fired/not-fired value")
    elif required is None:
        if warns is not None:
            warns.append(f"{MODULE_WALK}: cannot list the review skill's modules "
                         f"({modules_dir or MODULES_DIR} not found) — that every module has a row was not checked")
    else:
        missing = [m for m in required if m.lower() not in walked]
        if missing:
            fails.append(f"{MODULE_WALK}: no row for {len(missing)} of the review skill's {len(required)} "
                         f"modules: {', '.join(missing)} — every module gets a row of its own, named by "
                         "its folder name, with a fired/not-fired value and, where not fired, the reason")
    return fired_mods


def robustness_check(root, fails, warns):
    """Check 9: every robustness claim is classified, with evidence."""
    path = root / ROBUSTNESS
    if not path.is_file():
        fails.append(f"{ROBUSTNESS} missing — the paper stage's robustness-claims ledger is required")
        return
    rows, cols, err = load_csv(path)
    if err:
        fails.append(err); return
    canon = ("SUPPORTED", "QUALIFIED", "CONTRADICTED", "UNRESOLVED")
    if "classification" not in cols:
        fails.append(f"{ROBUSTNESS}: no classification column"); return
    if not rows:
        warns.append(f"{ROBUSTNESS}: header only — a completed scan with no robustness sentence "
                     "is one NONE_FOUND row whose evidence names the search stems")
        return
    blank, bad, noev = [], [], []
    nf = [r for r in rows if (r.get("classification") or "").strip().upper().split()[:1] == ["NONE_FOUND"]]
    if nf and len(rows) > 1:
        fails.append(f"{ROBUSTNESS}: NONE_FOUND beside {len(rows) - 1} other row(s) — an empty scan is the only row")
    for i, r in enumerate(rows, 2):
        rid = field(r, "claim_id") or f"row {i}"
        v = (r.get("classification") or "").strip()
        if not v:
            blank.append(rid); continue
        if v.split()[0].strip(":;,.").upper() not in canon + ("NONE_FOUND",):
            bad.append(f"{rid}={v[:20]}")
        if "evidence" in cols and not (r.get("evidence") or "").strip():
            noev.append(rid)
    def lst(x): return f"{', '.join(x[:12])}{' …' if len(x) > 12 else ''}"
    if blank:
        fails.append(f"{ROBUSTNESS}: {len(blank)} of {len(rows)} robustness claims unassessed ({lst(blank)})")
    if bad:
        fails.append(f"{ROBUSTNESS}: classification outside {'/'.join(canon)} ({lst(bad)})")
    if noev:
        fails.append(f"{ROBUSTNESS}: {len(noev)} classified claims carry no evidence ({lst(noev)})")


def assumption_check(root, fired_mods, fails, warns):
    """Check 10: assumption-ledger.csv rows are checkable facts."""
    path = root / ASSUMPTIONS
    if not path.is_file():
        if WHIMSY in fired_mods:
            fails.append(f"{ASSUMPTIONS} missing — {WHIMSY} fired, so its ledger is required")
        return
    rows, cols, _ = load_csv(path)
    missing = [c for c in A_COLS if c not in cols]
    if missing:
        fails.append(f"{ASSUMPTIONS}: missing column(s) {', '.join(missing)}")
        return
    if not rows:
        fails.append(f"{ASSUMPTIONS}: header but no rows — an empty inventory is not coverage")
        return
    for i, r in enumerate(rows, 2):
        rid = f"{ASSUMPTIONS} {field(r, 'id') or f'line {i}'}"
        empty = [c for c in A_NONEMPTY if not field(r, c)]
        if empty:
            fails.append(f"{rid}: empty {', '.join(empty)}")
            continue
        for col, canon in (("kind", A_KINDS), ("effect", A_EFFECTS),
                           ("warrant", A_WARRANTS), ("ruling", A_RULINGS)):
            enum_check(rid, col, field(r, col), canon, fails, warns)
        eff, war, rul = (field(r, c).upper() for c in ("effect", "warrant", "ruling"))
        if eff != "UNTESTED":
            arts = [x.strip() for x in field(r, "artifact").split(";") if x.strip()]
            bad = [x for x in arts if x.lower() == NA or not (root / x).is_file()]
            if not arts or bad:
                fails.append(f"{rid}: effect {eff} needs artifact path(s) that exist "
                             f"(bad: '{'; '.join(bad) or 'blank'}')")
        if war != "UNANCHORED" and not field(r, "warrant_source"):
            fails.append(f"{rid}: warrant {war} needs a warrant_source")
        if rul == "WHIMSICAL":
            if eff not in ("SIGN_FLIP", "MATERIAL", "BUILT_IN", "NO_COUNTERPART"):
                fails.append(f"{rid}: WHIMSICAL with effect {eff} — not shown critical")
            if war not in ("CONTESTED", "CONTRADICTED", "UNANCHORED", "CONVENIENCE"):
                fails.append(f"{rid}: WHIMSICAL with warrant {war} — not shown unwarranted")
        if rul == "FRAGILE":
            if eff != "THRESHOLD":
                fails.append(f"{rid}: FRAGILE with effect {eff} — FRAGILE reports a THRESHOLD")
            if war not in ("CONTESTED", "CONTRADICTED", "UNANCHORED", "CONVENIENCE"):
                fails.append(f"{rid}: FRAGILE with warrant {war} — not shown unwarranted")
        if rul in ("DISCARDED", "CONSUMED") and "routed to" not in field(r, "note").lower():
            fails.append(f"{rid}: {rul} without 'routed to: …' in note — name where it went")


# Recorded cases that are not a pass: undecided, or adverse to the claim.
NO_PASS_CASES = {"cannot": "cannot separate", "towards": "moved towards or across zero",
                 "narrowed": "claim narrowed", "reversed": "claim reversed"}


# Of those, the cases that go against the claim.
ADVERSE_CASES = tuple(NO_PASS_CASES[c] for c in ("towards", "narrowed", "reversed"))


# The kinds of claim that need an estimate to differ from zero (Rule 8's lost effect).
EFFECT_KINDS = ("causal effect", "association or prediction")


def no_pass_reason(mrow, kind="", movement=None):
    """Why a manifest row is not a test a claim of this `kind` passed, or "".
    Read from the row's validity, class and role and from the case recorded in
    its notes. `movement` is what movement_reader() gives for the row, (case,
    lost effect); without it the case is read from the notes alone. The result
    of a row that records no case (an `inference` row, a placebo) is not read."""
    st = field(mrow, "state").lower()
    if st in ("withdrawn", "superseded", "not_applicable", "not_run", "blocked"):
        return f"state={st}"
    val = field(mrow, "validity").lower()
    if val in BAD_VALIDITY:
        return val
    vc = field(mrow, "variant_class").lower()
    if vc == "baseline":            # whatever its role: a reproduction tests a description alone
        return "" if kind == "description" else "baseline: a reproduction, not a test"
    if field(mrow, "row_role").lower() == "rebuttal":
        return "rebuttal"
    case, lost, *more = movement or (read_case(field(mrow, "notes"))[0], False)
    if vc in ROBUSTNESS_CLASSES and case == "untested":
        return "no recorded case"
    if case == "stable" and lost and kind in EFFECT_KINDS:
        return "recorded stable, but the effect is lost"
    if case == "towards" and more and more[0]:
        return ""               # not shown to be a claim of an effect: open_direction()
    return NO_PASS_CASES.get(case, "")


def open_direction(mrow, movement=None):
    """A recorded movement whose bearing on the claim this script cannot
    read, or "". A movement away from zero is against a claim of no effect or
    of a stated size and not against a claim of an effect. A movement towards
    or across zero is against a claim of an effect, and is failed as one
    (no_pass_reason) unless the baseline's own interval includes zero, where
    the estimates do not show that the claim asserts an effect. `movement` is
    what movement_reader() gives for the row."""
    case, _, *more = movement or (read_case(field(mrow, "notes"))[0], False)
    if case == "away":
        return "moved away from zero"
    if case == "towards" and more and more[0]:
        return "moved towards or across zero, from a baseline whose interval includes zero"
    return ""


def holding_row_faults(kind, status, evidence, named_rows, movement=None, unnamed=None, open_rows=None,
                       beside=None):
    """What stands against a `headline`/`supporting` row graded `holds`: each
    entry is a reason the record does not show a test the claim passed. `kind`
    and `status` are normalized; `named_rows` maps manifest ids, in lower
    case, to the manifest rows that carry them; `movement` is the function
    movement_reader() returns. A true value is appended to the list `unnamed`
    where the row has a `test:` entry and none names a manifest row, so that
    nothing here checked the test. Where every named row that is not failed
    records a movement whose bearing on the claim cannot be read here
    (open_direction), those rows are appended to the list `open_rows`, as
    `<id> (<the movement>)`. Where the row is not failed for its named rows,
    the list `beside` takes each named row that went against the claim, with
    its case, and each that records no case and whose *p*-value in results.csv
    is above 0.05, with that value: significance is not read here, so
    nothing else names them."""
    out = []
    if kind not in CL_KINDS:
        out.append((f"kind='{kind}' not" if kind else "empty kind — not") + f" one of {{{', '.join(CL_KINDS)}}}")
    if status in CL_NOT_TESTED:
        out.append(f"graded 'holds' with status '{status}' — a claim that holds has been tested")
    entries = [e.strip() for e in _TEST_ENTRY.findall(evidence)]
    if not entries:
        out.append("graded 'holds' with no `test:` entry in evidence — write "
                   "`test: <the test that could have failed>`; a claim "
                   "that holds because nothing was run against it does not hold")
    if any(re.match(r"none[\s_-]+owed\b", e, re.I) for e in entries):
        out.append("graded 'holds' on `test: none owed` — every kind of claim owes a test: for a "
                   "conjecture, a description, or an argued interpretation it is the comparison with "
                   "the paper's own results and sources, so name what was opened and checked")
    named = []
    if named_rows:
        # longest id first, so that `D2:alt` is not read as `D2`
        ids = re.compile(r"(?<![A-Za-z0-9_-])(?:" + "|".join(
            re.escape(i) for i in sorted(named_rows, key=len, reverse=True)) + r")(?![A-Za-z0-9_-])", re.I)
        named = list(dict.fromkeys(m.group(0) for e in entries for m in ids.finditer(e)))
    read = {i: [(m, movement(m) if movement else None) for m in named_rows[i.lower()]] for i in named}
    why = {i: [no_pass_reason(m, kind, mv) for m, mv in read[i]] for i in named}
    passed = [(i, open_direction(m, mv)) for i in named for (m, mv), r in zip(read[i], why[i]) if not r]
    if open_rows is not None and passed and all(o for _, o in passed):
        open_rows.extend(dict.fromkeys(f"{i} ({o})" for i, o in passed))
    if beside is not None and passed:
        for i in named:
            for (m, mv), r in zip(read[i], why[i]):
                p = mv[3] if mv and len(mv) > 3 else None
                if r in ADVERSE_CASES:
                    beside.append(f"{i} ({r})")
                elif (not r and p is not None and p > 0.05
                      and field(m, "variant_class").lower() not in ROBUSTNESS_CLASSES):
                    beside.append(f"{i} (p = {p:g})")
    if unnamed is not None and entries and not named and not any(
            re.match(r"none[\s_-]+owed\b", e, re.I) for e in entries):
        unnamed.append(True)
    if named and all(r for reasons in why.values() for r in reasons):
        out.append("graded 'holds' on `test:` rows none of which is a test the claim passed: " + ", ".join(
            f"{i} ({'/'.join(dict.fromkeys(why[i]))})" for i in named)
            + " — name the test the claim could have failed and did not")
    return out


def claim_ledger_check(root, fails, warns, mrows=None, rrows=None):
    """Check 11: claim-ledger.csv is the single structured claim record.
    `mrows` and `rrows` are the rows of the battery manifest and of
    results.csv (each read from its default place when not given), for the
    validity, class, role and recorded case of the rows a `test:` entry names."""
    cl_path = root / CLAIM_LEDGER
    syn_path = root / SYNTHESIS
    has_cl, has_syn = cl_path.is_file(), syn_path.is_file()
    if not has_cl and not has_syn:
        return
    if has_syn and not has_cl:
        fails.append(f"{SYNTHESIS} exists but {CLAIM_LEDGER} is missing")
        return
    rows, cols, err = load_csv(cl_path)
    if err:
        fails.append(err); return
    col_map = {c.lower(): c for c in cols}
    if "holds" not in col_map:
        fails.append(f"{CLAIM_LEDGER} lacks required 'holds' column"); return
    if not rows:
        fails.append(f"{CLAIM_LEDGER}: header but no claim rows"); return

    id_key = col_map.get("claim_id") or col_map.get("id")
    holds_key = col_map["holds"]
    cent_key = col_map.get("centrality")
    ground_key = col_map.get("ground")
    status_key = col_map.get("status")
    kind_key, ev_key = col_map.get("kind"), col_map.get("evidence")
    if ground_key is None:
        fails.append(f"{CLAIM_LEDGER}: missing required 'ground' column (error, reach, none)")
        return

    if kind_key is None:
        warns.append(f"{CLAIM_LEDGER}: the ledger records no kind of claim; later stages cannot check "
                     "that each claim was tested for what its kind owes")
    handoff_complete = handoff_status(root) == "COMPLETE"
    if mrows is None:
        mrows = load_csv(root / DEFAULTS["manifest"])[0] or []
    if rrows is None:
        rrows = load_csv(root / DEFAULTS["results"])[0] or []
    movement = movement_reader(mrows, rrows)
    unchecked = []                  # holding rows whose `test:` names no manifest row
    unjudged = []                   # holding rows naming an adverse row, or one whose p-value is not read
    named_rows = {}
    for m in mrows:
        if None not in m and field(m, "id"):
            named_rows.setdefault(field(m, "id").lower(), []).append(m)
    seen = set()
    provisional_ids, interim_ids = [], []
    for i, r in enumerate(rows, 2):
        if None in r:
            fails.append(f"{CLAIM_LEDGER} line {i}: extra unquoted comma(s) / {len(r[None])} overflow column(s)")
            continue
        cid = (r.get(id_key) or "").strip() if id_key else ""
        if not cid:
            fails.append(f"{CLAIM_LEDGER} line {i}: empty claim_id"); continue
        if cid in seen:
            fails.append(f"{CLAIM_LEDGER}: duplicate claim_id '{cid}'"); continue
        seen.add(cid)
        cent = (r.get(cent_key) or "").strip().lower() if cent_key else ""
        lead = ""
        if status_key:
            sraw = (r.get(status_key) or "").strip()
            clean = re.sub(r"[*`]", "", sraw).strip()
            canon = {c.lower(): c for c in CL_STATUS}
            lead = _CL_STATUS_LEAD.match(clean)
            lead = canon[lead.group(1).lower()] if lead else ""
            if lead == "provisional":
                provisional_ids.append(cid)
            if lead == "INTERIM":
                interim_ids.append(cid)
            if lead == "untested-here" and cent == "headline":
                fails.append(f"{CLAIM_LEDGER} {cid}: status 'untested-here' on a headline row — "
                             "a headline claim with a feasible test unrun is `INTERIM`")
            if not sraw:
                fails.append(f"{CLAIM_LEDGER} {cid}: empty status — one of {{{', '.join(CL_STATUS)}}}")
            elif clean.lower() in canon:
                if sraw != canon[clean.lower()]:
                    warns.append(f"{CLAIM_LEDGER} {cid}: status='{sraw}' — canonical spelling is "
                                 f"'{canon[clean.lower()]}'")
            elif lead:
                fails.append(f"{CLAIM_LEDGER} {cid}: status='{sraw}' — the cell holds '{lead}' "
                             "alone; move the reason to the row's evidence field")
            else:
                fails.append(f"{CLAIM_LEDGER} {cid}: status='{sraw}' not in {{{', '.join(CL_STATUS)}}}")
        if cent_key:
            cval = (r.get(cent_key) or "").strip()
            if cval:
                enum_check(f"{CLAIM_LEDGER} {cid}", "centrality", cval, CL_CENTRALITY, fails, warns)
            else:
                fails.append(f"{CLAIM_LEDGER} {cid}: empty centrality")
        hraw = (r.get(holds_key) or "").strip()
        h = re.sub(r"[\s_-]+", " ", re.sub(r"[*_`]", "", hraw).strip().lower())
        if h == "hold":
            h = "holds"
        if not hraw:
            fails.append(f"{CLAIM_LEDGER} {cid}: empty holds")
        elif h not in CL_HOLDS:
            fails.append(f"{CLAIM_LEDGER} {cid}: holds='{hraw}' not in {{{', '.join(CL_HOLDS)}}}")
        elif hraw != h:
            warns.append(f"{CLAIM_LEDGER} {cid}: holds='{hraw}' — canonical spelling is '{h}'")
        kraw = (r.get(kind_key) or "").strip() if kind_key else ""
        kind = re.sub(r"\s+", " ", re.sub(r"[*_`]", "", kraw)).strip().lower()
        if kind_key and cent in ("headline", "supporting") and h != "holds" and kind not in CL_KINDS:
            warns.append(f"{CLAIM_LEDGER} {cid}: " + (f"kind='{kraw}' not" if kraw else "empty kind — not")
                         + f" one of {{{', '.join(CL_KINDS)}}}")
        graw = (r.get(ground_key) or "").strip()
        g = re.sub(r"[*_`]", "", graw).strip().lower()
        if h == "holds":
            if g != "none":
                fails.append(f"{CLAIM_LEDGER} {cid}: holds='holds' must have ground='none', got '{graw}'")
            if cent in ("headline", "supporting"):
                unnamed, open_rows, beside = [], [], []
                (fails if handoff_complete else warns).extend(
                    f"{CLAIM_LEDGER} {cid}: {fault}" for fault in holding_row_faults(
                        kind, lead, (r.get(ev_key) or "") if ev_key else "", named_rows, movement, unnamed,
                        open_rows, beside))
                if unnamed:
                    unchecked.append(cid)
                if beside:
                    unjudged.append(f"{cid}: {', '.join(dict.fromkeys(beside))}")
                if open_rows:
                    warns.append(f"{CLAIM_LEDGER} {cid}: graded 'holds' on `test:` row(s) "
                                 f"{', '.join(open_rows)} alone — whether a movement is a test the claim "
                                 "passed depends on what the claim asserts: a movement away from zero is "
                                 "against a claim of no effect or of a stated size, and a movement towards "
                                 "or across zero is against a claim of an effect or of a stated size "
                                 "(claims/SKILL.md, under `holds`). This script cannot read which the "
                                 "claim is: the audit confirms that the movement is not against it")
        elif h in ("narrower", "not established"):
            if g not in ("error", "reach"):
                fails.append(f"{CLAIM_LEDGER} {cid}: holds='{h}' requires ground in {{error, reach}}, got '{graw}'")

    if unjudged:
        warns.append(f"{CLAIM_LEDGER}: a claim graded 'holds' names in `test:` a row that went against it "
                     "beside one it passed, or a row with no recorded case whose p-value is above 0.05, "
                     f"which this script does not read — {'; '.join(unjudged)} — the audit reads each "
                     "one and confirms that the claim passed a test it could have failed")
    if unchecked:
        warns.append(f"{CLAIM_LEDGER}: `test:` names no battery-manifest row on {', '.join(unchecked)} — "
                     "nothing here checked those tests: the audit reads each one and confirms that it is "
                     "a test the claim could have failed and passed")
    if interim_ids and handoff_complete:
        fails.append(f"{CLAIM_LEDGER}: INTERIM row(s) {', '.join(sorted(interim_ids))} cannot remain "
                     "while HANDOFF.md status is COMPLETE — a feasible test is still unrun: run it and "
                     "settle the status, or lower the hand-off (build_manifest.py refuses the same)")
    if provisional_ids:
        if handoff_complete:
            fails.append(f"{CLAIM_LEDGER}: provisional row(s) {', '.join(sorted(provisional_ids))} "
                         "cannot remain while HANDOFF.md status is COMPLETE")
        else:
            warns.append(f"{CLAIM_LEDGER}: provisional row(s) {', '.join(sorted(provisional_ids))} "
                         "awaiting verdict re-run")


_JOINT_ID = re.compile(r"[\s*_`]*(J\d+[a-z]?)(?![A-Za-z0-9])", re.I)


def _joint_rows(section):
    """(data rows of the tables whose first column holds joint ids, number of
    tables that hold none). A table's header is what stands above its separator
    line, or its first row where it has no such line."""
    tables, cur = [], None                  # each table: [header seen, rows]
    for ln in section.splitlines():
        if not ln.strip().startswith("|"):
            cur = None
            continue
        if cur is None:
            cur = [False, []]
            tables.append(cur)
        cells = _split_md_row(ln)
        if not any(cells):
            continue
        if not cur[0] and all(set(c) <= set("-: ") for c in cells):
            cur[0], cur[1] = True, []
        else:
            cur[1].append(cells)
    rows, other = [], 0
    for headed, trows in tables:
        if any(_JOINT_ID.match(r[0]) for r in trows):
            rows += trows if headed else trows[1:]
        else:
            other += 1
    return rows, other


def chain_map_check(root, require_chain_map, fails, warns=None):
    """Check 12: chain-map.md exists once claims runs, or is a valid NA stub."""
    path = root / CHAIN_MAP
    triggered = require_chain_map or any((root / p).is_file() for p in POST_CD_MARKERS)
    if not path.is_file():
        if triggered:
            fails.append(f"{CHAIN_MAP} missing — the chain map (or a NOT_APPLICABLE stub) "
                         "is required once the claims stage runs")
        return
    if path.stat().st_size == 0:
        fails.append(f"{CHAIN_MAP} is empty"); return
    text = path.read_text(encoding="utf-8", errors="replace")
    if NA_STUB.search(text):
        return
    if NA_BARE.search(text):
        fails.append(f"{CHAIN_MAP}: NOT_APPLICABLE stub needs a reason after '—' or ':'"); return
    chain_sec = _md_section(text, r"##\s+(?:causal\s+)?chain\b")
    joints_sec = _md_section(text, r"##\s+(?:joint-by-joint\s+alignment|alignment|joints)\b")
    assess_sec = _md_section(text, r"##\s+joined-up(?:\s+chain)?\s+assessment\b")
    if not chain_sec:
        fails.append(f"{CHAIN_MAP}: missing non-empty '## Causal chain' section")
    if not joints_sec:
        fails.append(f"{CHAIN_MAP}: missing non-empty '## Joint-by-joint alignment' section")
    else:
        data_rows, unread = _joint_rows(joints_sec)
        if unread and not data_rows and warns is not None:
            warns.append(f"{CHAIN_MAP}: no table under '## Joint-by-joint alignment' has joint ids "
                         "(J1, J2a) in its first column, so no row was read as a joint "
                         "(chain-map-protocol.md gives the format)")
        if data_rows:
            missing_basis = [
                r[0] or f"row {i}" for i, r in enumerate(data_rows, 1)
                if not JOINT_BASIS.search(" ".join(r))
            ]
            if missing_basis:
                fails.append(f"{CHAIN_MAP}: '## Joint-by-joint alignment' row(s) missing evidential basis "
                             "('tested' or 'descriptive'), 'untested' for a link never estimated, or the "
                             f"verdict 'not a transmission joint': {', '.join(missing_basis[:10])}")
            # The protocol asks for one transmission-test sentence per joint
            # (why the paper's inference needs the two links to share units, or
            # why it does not). The script can see only whether one was written.
            if warns is not None:
                ids = [m.group(1) for m in (_JOINT_ID.match(r[0]) for r in data_rows) if m]
                # J2a is covered by a line for J2a or by one for the whole of J2.
                unstated = [j for j in ids if not re.search(
                    r"(?im)^.*transmission[^\n]*\b" + re.sub(r"([A-Za-z])$", r"\1?", j) + r"\b", text)]
                if unstated:
                    warns.append(f"{CHAIN_MAP}: no transmission-test sentence for joint(s) "
                                 f"{', '.join(unstated[:10])} — write one line each, "
                                 "'Transmission (J1): …', saying why the paper's inference needs "
                                 "the two links to share units, or why it does not "
                                 "(chain-map-protocol.md); a joint that fails the test is not a break")
        elif not JOINT_BASIS.search(joints_sec):
            fails.append(f"{CHAIN_MAP}: '## Joint-by-joint alignment' must record each joint's "
                         "evidential basis ('tested' or 'descriptive'), 'untested' for a link never "
                         "estimated, or the verdict 'not a transmission joint'")
    if not assess_sec:
        fails.append(f"{CHAIN_MAP}: missing non-empty '## Joined-up chain assessment' section")


def _to_float(val):
    s = (val or "").strip()
    if not s or s.lower() in ("na", "n/a", "nan", ".", "-", "—", "–"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _split_ids(val):
    return [x.strip() for x in (val or "").split(";")
            if x.strip() and x.strip().lower() != NA]


def _build_result_index(rrows):
    by_spec, by_spec_prefix, art_rows = {}, {}, {}
    for r in rrows:
        sid = field(r, "spec_id")
        if sid:
            by_spec.setdefault(sid, r)
            pref = SPEC_SPLIT.split(sid, 1)[0].strip()
            if pref and pref != sid:
                by_spec_prefix.setdefault(pref, r)
        art = field(r, "artifact")
        if art:
            art_rows.setdefault(art, []).append(r)
    unique_by_art = {art: rows[0] for art, rows in art_rows.items() if len(rows) == 1}
    return by_spec, by_spec_prefix, unique_by_art


def _match_result_row(row, by_spec, by_spec_prefix, unique_by_art):
    rid = field(row, "id")
    if rid and rid in by_spec:
        return by_spec[rid]
    if rid and rid in by_spec_prefix:
        return by_spec_prefix[rid]
    for ap in paths(row, "artifact"):
        if ap in unique_by_art:
            return unique_by_art[ap]
    return None


def _units_compatible(u1, u2):
    a, b = (u1 or "").strip().lower(), (u2 or "").strip().lower()
    return (not a) or (not b) or a == b


def _baseline_maps(mrows, rrows, index):
    """(by family, by estimand) the baselines of the manifest: each family's
    first `baseline` row as (estimate, standard error, estimand, unit,
    half-width of its interval), and each estimand's as (estimate, standard
    error, unit, half-width), each followed by the half-width its `ci_low` and
    `ci_high` cells give alone, or None. The published pair is taken before the re-run's;
    the half-width is half_width() of the standard error and of the `ci_low`
    and `ci_high` cells of the baseline's results row. `index` is
    _build_result_index() of the results rows `rrows`."""
    base_by_fam, base_by_est = {}, {}
    for r in mrows:
        st = field(r, "state").lower()
        val = field(r, "validity").lower()
        if st in ("superseded", "withdrawn", "not_applicable") or val in BAD_VALIDITY:
            continue
        if field(r, "variant_class").lower() != "baseline":
            continue
        rr = _match_result_row(r, *index)
        if not rr:
            continue
        b0 = _to_float(rr.get("published_estimate"))
        b0 = _to_float(rr.get("estimate")) if b0 is None else b0
        se0 = _to_float(rr.get("published_se"))
        se0 = _to_float(rr.get("std_error")) if se0 is None else se0
        if b0 is None and se0 is None:
            continue
        fam, est, unit = field(r, "family"), field(rr, "estimand_id"), field(rr, "scale_unit")
        lo0, hi0 = _to_float(rr.get("ci_low")), _to_float(rr.get("ci_high"))
        hw0, ci0 = half_width(se0, lo0, hi0), half_width(None, lo0, hi0)
        if fam and fam not in base_by_fam:
            base_by_fam[fam] = (b0, se0, est, unit, hw0, ci0, lo0, hi0)
        if est and est not in base_by_est:
            base_by_est[est] = (b0, se0, unit, hw0, ci0, lo0, hi0)
    for rr in rrows:
        est = field(rr, "estimand_id")
        if est and est not in base_by_est:
            b0, se0 = _to_float(rr.get("published_estimate")), _to_float(rr.get("published_se"))
            if b0 is not None or se0 is not None:
                base_by_est[est] = (b0, se0, field(rr, "scale_unit"), half_width(se0), None, None, None)
    return base_by_fam, base_by_est


def _baseline_for(row, rrow, base_by_fam, base_by_est=None):
    """(estimate, standard error, half-width, ci_low, ci_high) of the baseline
    a row's result is set beside: the published pair on its results row, else
    its estimand's or family's. The half-width is the one the baseline row's
    `ci_low` and `ci_high` give wherever that row fills them, whatever the
    row's own results row repeats."""
    b0, se0 = _to_float(rrow.get("published_estimate")), _to_float(rrow.get("published_se"))
    hw0, ci0, lo0, hi0 = half_width(se0), None, None, None
    fam = field(row, "family")
    row_est = field(rrow, "estimand_id")
    row_unit = field(rrow, "scale_unit")
    if base_by_est and row_est in base_by_est:
        eb0, ese0, eunit, ehw0, eci0, elo0, ehi0 = base_by_est[row_est]
        if _units_compatible(row_unit, eunit):
            ci0, lo0, hi0 = eci0, elo0, ehi0
            if b0 is None or se0 is None:
                b0 = eb0 if b0 is None else b0
                se0, hw0 = (ese0, ehw0) if se0 is None else (se0, hw0)
    if fam in base_by_fam:
        fb0, fse0, fest, funit, fhw0, fci0, flo0, fhi0 = base_by_fam[fam]
        if (not row_est or not fest or row_est == fest) and _units_compatible(row_unit, funit):
            if ci0 is None:
                ci0, lo0, hi0 = fci0, flo0, fhi0
            if b0 is None or se0 is None:
                b0 = fb0 if b0 is None else b0
                se0, hw0 = (fse0, fhw0) if se0 is None else (se0, hw0)
    return b0, se0, (hw0 if ci0 is None else ci0), lo0, hi0


def movement_reader(mrows, rrows):
    """A function that gives, for a manifest row, (case, lost effect, null
    baseline, p): the case recorded in its `notes`, as recorded_case() reads
    it beside the row's and its baseline's estimates in results.csv; whether
    those estimates show a lost effect (effect_lost(), review Rule 8); whether
    the baseline's own interval includes zero, so that the estimates do not
    show a claim of an effect; and the row's `p_value`, or None."""
    index = _build_result_index(rrows)
    base_by_fam, base_by_est = _baseline_maps(mrows, rrows, index)

    def read(row):
        notes, rrow = field(row, "notes"), _match_result_row(row, *index)
        if not rrow:
            return recorded_case(notes)[0], False, False, None
        b1 = _to_float(rrow.get("estimate"))
        b0, _, hw0, lo0, hi0 = _baseline_for(row, rrow, base_by_fam, base_by_est)
        lost = effect_lost(notes, b1, b0, hw0, lo0, hi0)
        if lo0 is not None and hi0 is not None and hi0 > lo0:
            null_base = lo0 <= 0 <= hi0
        else:
            null_base = bool(b0 is not None and hw0 and abs(b0) <= hw0)
        return (recorded_case(notes, b1, b0, lost)[0], lost, null_base,
                _to_float(rrow.get("p_value")))
    return read


def _row_numeric_flags(row, rrow, vc, base_by_fam, base_by_est=None):
    flags = []
    if not rrow:
        return flags
    b1, se1 = _to_float(rrow.get("estimate")), _to_float(rrow.get("std_error"))
    p1 = _to_float(rrow.get("p_value"))
    lo, hi = _to_float(rrow.get("ci_low")), _to_float(rrow.get("ci_high"))
    b0, se0, hw0, lo0, hi0 = _baseline_for(row, rrow, base_by_fam, base_by_est)
    if (lo is None or hi is None) and b1 is not None and se1 is not None and se1 > 0:
        lo, hi = b1 - 1.96 * se1, b1 + 1.96 * se1
    nonsig = ((p1 is not None and p1 > 0.05)
              or (p1 is None and lo is not None and hi is not None and lo <= 0.0 <= hi))
    if not nonsig:
        return flags
    if vc in ROBUSTNESS_CLASSES:
        # Neither flag is a case: once the movement test is on record, the
        # case is read from it and both are silent.
        if case_recorded(field(row, "notes"), effect_lost(field(row, "notes"), b1, b0, hw0, lo0, hi0)):
            return flags
        if b0 is not None and lo is not None and hi is not None and lo <= b0 <= hi:
            flags.append(f"95% CI [{lo:g}, {hi:g}] covers baseline {b0:g} — "
                         "says nothing either way: test the movement itself (paired difference "
                         "with its own interval) before calling it a collapse or uninformative")
        if (b0 is not None and abs(b0) > 0 and se0 is not None and se0 > 0
                and b1 is not None and se1 is not None
                and abs(b1 / b0) >= 0.75 and (se1 / se0) > 1.25):
            flags.append(f"standard error grew {se1 / se0:.2f}× (coefficient ratio {b1 / b0:.2f}×) "
                         "and significance was lost — a larger standard error is not a case: test "
                         "the movement itself before describing the variant")
    elif vc == "inference":
        if lo is not None and hi is not None and se0 is not None and se0 > 0:
            w = hi - lo
            if w > 12 * se0 and (b0 is None or abs(b0) == 0 or w > 2.5 * abs(b0)):
                flags.append(f"extreme CI width {w:g} ({w / se0:.1f}× baseline SE) — "
                             "check df/power collapse; never cite as zero effect")
    return flags


def sensitivity_discipline_check(mcols, mrows, rrows, fails, warns):
    """Check 13: parent decomposition, nested subsample ban, CFP notes, precision flags."""
    have = set(mcols)
    if not (have & set(SENS_COLS)):
        warns.append("manifest omits sensitivity-discipline columns "
                     "(variant_class, stacked_from, causal_timing, perturbation_group)")
        return
    by_id = {field(r, "id") or f"row {i}": r for i, r in enumerate(mrows, 2)}
    by_spec, by_spec_prefix, unique_by_art = _build_result_index(rrows)
    base_by_fam, base_by_est = _baseline_maps(mrows, rrows, (by_spec, by_spec_prefix, unique_by_art))

    inter_groups, inter_fams = set(), set()
    for r in mrows:
        if field(r, "state").lower() not in DONE:
            continue
        blob = " ".join(field(r, c) for c in ("spec", "hypothesis", "notes"))
        if _INTERACTION_TEST_RE.search(blob):
            pg = field(r, "perturbation_group")
            if pg and pg.lower() != NA:
                inter_groups.add(pg)
            fam = field(r, "family")
            if fam:
                inter_fams.add(fam)

    for i, row in enumerate(mrows, 2):
        rid = field(row, "id") or f"row {i}"
        if None in row:
            continue
        st = field(row, "state").lower()
        role = field(row, "row_role").lower()
        vc_raw, ct_raw = field(row, "variant_class"), field(row, "causal_timing")
        vc, ct = vc_raw.lower(), ct_raw.lower()
        sf_ids = _split_ids(row.get("stacked_from"))
        pg = field(row, "perturbation_group")
        pg = "" if pg.lower() == NA else pg
        blob = " ".join(field(row, c) for c in ("spec", "hypothesis", "notes"))

        if vc_raw:
            enum_check(rid, "variant_class", vc_raw, VARIANT_CLASSES, fails, warns)
        if ct_raw:
            enum_check(rid, "causal_timing", ct_raw, CAUSAL_TIMINGS, fails, warns)
        for pid in sf_ids:
            if pid not in by_id:
                fails.append(f"{rid}: stacked_from parent '{pid}' not found in battery-manifest.csv")
        if vc == "stacked" and st not in ("superseded", "withdrawn", "not_applicable", "blocked") and (st in DONE or role == "verdict-bearing"):
            if len(sf_ids) < 2:
                fails.append(f"{rid}: variant_class='stacked' requires >= 2 single-component parent IDs "
                             f"in stacked_from (got {len(sf_ids)})")
            for pid in sf_ids:
                if pid in by_id and _match_result_row(by_id[pid], by_spec, by_spec_prefix, unique_by_art) is None:
                    fails.append(f"{rid}: stacked_from parent '{pid}' has no matching row in results.csv")
        if vc == "subsample" and role == "verdict-bearing" and st not in ("superseded", "withdrawn", "not_applicable", "blocked"):
            sub_parents = [pid for pid in sf_ids
                           if pid in by_id and field(by_id[pid], "variant_class").lower() == "subsample"]
            if sub_parents and not _DESIGN_PARTITION_RE.search(blob):
                fails.append(f"{rid}: verdict-bearing subsample nested inside subsample parent(s) "
                             f"{', '.join(sub_parents)} without a paper-stated design partition")
        if st in DONE and vc in ("single_change", "stacked") and "causal_timing" in have and not ct_raw:
            warns.append(f"{rid}: blank causal_timing on {vc} row — record pre_treatment, "
                         "contemporaneous, post_treatment, or na")
        if st in DONE and ct in ("post_treatment", "contemporaneous") and vc not in ("baseline", "correction", "inference"):
            if not _CFP_NOTE_RE.search(blob):
                msg = (f"{rid}: causal_timing='{ct}' reviewer-added control lacks a "
                       "causal-model / Cinelli–Forney–Pearl note")
                (fails if role == "verdict-bearing" else warns).append(msg)
        if st in DONE and vc:
            rrow = _match_result_row(row, by_spec, by_spec_prefix, unique_by_art)
            flagged = _row_numeric_flags(row, rrow, vc, base_by_fam, base_by_est)
            for fl in flagged:
                warns.append(f"Check 13 ({rid}): {fl}")
            # The lost effect of review Rule 8, as the two estimates show it.
            b1 = _to_float(rrow.get("estimate")) if rrow else None
            b0, _, hw0, lo0, hi0 = _baseline_for(row, rrow, base_by_fam, base_by_est) if rrow else (None, None, None, None, None)
            lost = vc in ROBUSTNESS_CLASSES and effect_lost(field(row, "notes"), b1, b0, hw0, lo0, hi0)
            case, against, _ = (read_case(field(row, "notes"), lost) if vc in ROBUSTNESS_CLASSES
                                else ("", "", ()))
            contradicted = against.startswith(CONTRADICTS)
            if contradicted:
                fails.append(f"Check 13 ({rid}): {against} — correct the case or the figures in `notes`; "
                             "the challenge packet shows the row as not tested")
            # Nothing above compared the case with a size the script could
            # not read, or a measurement's case with its figures.
            unread = unread_matters(field(row, "notes")) if vc in ROBUSTNESS_CLASSES else ""
            if unread:
                warns.append(f"Check 13 ({rid}): `matters: {unread}` is not a bare number, so the recorded "
                             "case was not compared with it — write the figure alone, in the estimate's "
                             "units and without naming them (`matters: 0.05`; review Rule 8)")
            crossed = change_crosses_zero(field(row, "notes")) if case == "unaltered" else ""
            if crossed:
                warns.append(f"Check 13 ({rid}): `case: claim unaltered` is recorded beside a change that "
                             f"crosses zero (`change: {crossed}`) — confirm that the claim does not turn "
                             "on the sign, or record `claim narrowed` or `claim reversed`")
            # A passed check is one on which the effect is still there. The
            # script cannot see what the claim asserts, so this is a WARN.
            if case == "stable" and role == "verdict-bearing" and lost:
                numeric = read_figures(field(row, "notes"))[0] is not None
                warns.append(f"Check 13 ({rid}): `case: stable` is recorded, but the effect is lost (review "
                             f"Rule 8): more than a quarter of the baseline ({b0:g}) is gone, and what remains "
                             f"({b1:g}) is smaller than the half-width of the baseline's interval ({hw0:g}) — "
                             "record `cannot separate`"
                             + ("" if numeric else " (or `moved towards zero`, where the interval of the "
                                "movement excludes zero and the movement would matter)")
                             + ", unless the claim does not need the estimate to differ from zero")
            # A variant that stays significant can still have moved: an
            # estimate that halves is silent above, so say that nobody
            # tested the movement.
            if (vc in ROBUSTNESS_CLASSES and role == "verdict-bearing" and not flagged and not contradicted
                    and case == "untested"):
                warns.append(f"Check 13 ({rid}): verdict-bearing {vc} row with no complete record of "
                             "the movement test in `notes` (`matters: …; movement: …; case: …`, or for "
                             "a measurement `matters: …; change: …; case: …`) — the challenge packet "
                             "shows it as not tested")
        if st in DONE and vc == "subsample" and role == "verdict-bearing":
            if not _LOO_OR_DATA_EXEMPT_RE.search(blob):
                fam = field(row, "family")
                if not ((pg in inter_groups if pg else False) or (fam in inter_fams if fam else False)):
                    warns.append(f"Check 13 ({rid}): multi-unit subsample row has no paired interaction "
                                 "or Gelman–Stern difference test in its perturbation_group or family")
        # A split the paper prints is also `subsample`, so this cannot be a FAIL
        # (a row with variant_of filled and no moments already FAILs, Check 4).
        if (st in DONE and vc == "subsample"
                and not field(row, "variant_of") and not paths(row, "moments")):
            warns.append(f"Check 13 ({rid}): subsample row with empty moments — if the review built "
                         "this split, Rule 6 requires its moments; a split the paper itself prints "
                         "needs none")

    if "variant_class" in have and "variant_of" in have:
        live = [r for r in mrows if None not in r
                and field(r, "state").lower() not in ("superseded", "withdrawn")]
        base_ids = {field(r, "id") for r in live if field(r, "variant_class").lower() == "baseline"}
        base_fams = {field(r, "family") for r in live if field(r, "variant_class").lower() == "baseline"}
        orphans = {}
        for r in live:
            if field(r, "state").lower() not in DONE or not _split_ids(r.get("variant_of")):
                continue
            fam = field(r, "family")
            # A row in another family (a chain-alignment check, say) may name its baseline directly.
            if fam in base_fams or set(_split_ids(r.get("variant_of"))) & base_ids:
                continue
            orphans.setdefault(fam, []).append(field(r, "id") or "?")
        for fam, ids in orphans.items():
            warns.append(f"Check 13 (family {fam or '?'}): review-built row(s) {', '.join(ids)} "
                         "(variant_of filled) but no `baseline` row in the family — Rule 6 needs the "
                         "baseline reproduced by the same script, logged as a row with variant_class = baseline")


def status_agreement_check(root, fails):
    """Check 14: SYNTHESIS.md's status and HANDOFF.md's status agree, and the
    handoff is not COMPLETE over a review the synthesis rates UNSOUND."""
    syn = root / SYNTHESIS
    hstat = handoff_status(root)
    if not (syn.is_file() and hstat):
        return
    text = syn.read_text(encoding="utf-8", errors="replace")
    sstat, replication = synthesis_status(text)
    if sstat and hstat != sstat:
        fails.append(f"{SYNTHESIS} says {sstat} under ## Status but "
                     f"HANDOFF.md says {hstat} — set both to the same status")
    if hstat == "COMPLETE" and replication == "UNSOUND":
        fails.append(f"{SYNTHESIS} says Replication: UNSOUND while HANDOFF.md says status: COMPLETE — "
                     "an audit cannot be COMPLETE while the review is UNSOUND: correct the finding "
                     "or lower the status")
    if hstat == "COMPLETE" and replication == "OPEN" and not open_because(text):
        fails.append(f"{SYNTHESIS} says Replication: OPEN while HANDOFF.md says status: COMPLETE, with no "
                     "line `open because: <what was not re-run or not settled, and why>` under ## Status — "
                     "add the line or lower the status")


def finished_files_check(root, fails, warns, manifest, results):
    """Check 16: a COMPLETE handoff has every stage's report behind it. Run
    last: an artefact another check has already failed is not named again."""
    if handoff_status(root) != "COMPLETE":
        return

    def there(p):
        return p.is_file() and p.stat().st_size > 0

    absent = [p for p in (SYNTHESIS, *STAGE_REPORTS) if not there(root / p)]
    if not any(there(p) for p in root.glob(CHALLENGE_REPORTS)):
        absent.append(CHALLENGE_REPORTS)
    for p in absent:
        fails.append(f"{p} absent or empty while HANDOFF.md status is COMPLETE — "
                     + ("the review has no synthesis" if p == SYNTHESIS else "that stage left no report")
                     + ": do the missing work or lower the status")
    for p in (manifest, results, *ARTEFACTS):
        if not there(root / p) and not any(p in f for f in fails):
            warns.append(f"{p} absent or empty while HANDOFF.md status is COMPLETE — write it, or be sure "
                         "that it does not apply to this paper")


_FINDINGS_H2 = re.compile(r"##\s+.*\bfindings?\b", re.I)
_REPORT_BLOCK_ID = re.compile(r"([A-Z]{1,4}\d+[a-z]?)(?=[\s.:—–-]|$)")


def source_coverage_check(root, warns):
    """Check 18: each row's `coverage_status` is one of the defined words, alone
    in the cell. WARN only; an absent file is check 16's business."""
    rows, cols, err = load_csv(root / SOURCE_COVERAGE)
    if err or not rows:
        return
    if "coverage_status" not in cols:
        warns.append(f"{SOURCE_COVERAGE}: no `coverage_status` column (review/assets/source-coverage.csv "
                     "is the template), so no row's source status can be read")
        return
    bad = []
    for i, r in enumerate(rows, 2):
        r = {(k or "").strip(): v for k, v in r.items() if isinstance(v, str)}
        if not any(v.strip() for v in r.values()):
            continue
        st = r.get("coverage_status", "").strip()
        if st not in SC_STATUS:
            bad.append(f"{r.get('variable', '').strip() or f'row {i}'} ({f'`{st}`' if st else 'empty'})")
    if bad:
        warns.append(f"{SOURCE_COVERAGE}: coverage_status not one of {', '.join(SC_STATUS)}: "
                     f"{', '.join(bad)}")


def stray_findings_check(root, warns):
    """Check 17: finding blocks belong under `## Findings`. A block headed by a
    claim id is about the claim and is not counted."""
    for rel in STAGE_REPORTS:
        p = root / rel
        if not p.is_file():
            continue
        h2, stray = "", []
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.startswith("## "):
                h2 = line
            elif line.startswith("### ") and not _FINDINGS_H2.match(h2):
                m = _REPORT_BLOCK_ID.match(line[4:].strip())
                if m and not m.group(1).startswith("CL"):
                    stray.append(f"{m.group(1)} (line {n})")
        if stray:
            warns.append(f"{rel}: finding block(s) outside a Findings section: {', '.join(stray)} — "
                         "every result is a `### <ID>` block under `## Findings`")


SOUNDNESS = "work/audit/soundness.md"
SOUND_RULINGS = ("sound", "reword", "rebuild", "withdraw", "add")
_FINDING_HEAD = re.compile(r"(?m)^###\s+([DF]\d+[a-z]?)\b")
_BLOCK_HEAD = re.compile(r"(?m)^###[ \t]+(.+?)[ \t]*$")
_RULING = re.compile(r"(?mi)^[ \t>*_`-]*ruling[*_`]*\s*:[*_`\s]*([a-z]+)")
# The two blocks every record has besides those of its findings and claims.
SECTION_BLOCKS = (("Whole review", re.compile(r"(?i)(?:the\s+)?whole\s+review\b")),
                  ("Opening section", re.compile(r"(?i)(?:the\s+)?opening\s+section\b")))
_ADD_HEAD = re.compile(r"ADD(?![A-Za-z])")
# What to do with an `### ADD…` block ruled `sound`: follows the block's name.
ADD_SOUND = ("is ruled `sound` but still titled ADD: retitle it with the number of the "
             "finding that adopted it, or rule it `withdraw`")
_BLOCK_ID = re.compile(
    r"(?!(?:CO2|NO2|SO2|PM2|O2|H2|N2|R2|M2|B2)\b)"
    r"(?:((?:CL|CH|CTL|DID|EXP|PAN|QM|RDD|SCL|SSH|SN|SC|TH|TS|WA|XS|IV|MS|[DFCLPEJ])\d+[a-z]?)\b"
    r"|([A-Z]{1,4}\d+[a-z]?)(?=[.:—–\-(]|$))")
_NAMED_ID = re.compile(r"\b((?:[DF]|CL)\d+[a-z]?)\b")


def _match_block_id(head):
    m = _BLOCK_ID.match(head)
    return (m.group(1) or m.group(2)) if m else None
# A dispute the operator decided by keeping the review's text, written under
# the unchanged ruling: `operator: keep — <reason> (2026-12-25)`.
_OPERATOR_KEEP = re.compile(
    r"(?mi)^[ \t>*_`-]*operator[*_`]*[ \t]*:[ \t*_`]*keep\b[*_`]*[ \t]*[—–-]+[ \t]*"
    r"(?!\()[^\n]*?\w[^\n]*?\(\d{4}-\d{2}-\d{2}\)")
MODULE_REPORTS = "analysis/code-and-data/*-REPORT.md"


def standing_finding_ids(root):
    """{ID: file} for each ID that heads a `### ` block of the chain map or of a
    stage or module report: the findings those files still state.
    render_digest.py carries a copy, held to this one by a test."""
    root = Path(root)
    out = {}
    for p in [root / CHAIN_MAP, *(root / r for r in STAGE_REPORTS), *sorted(root.glob(MODULE_REPORTS))]:
        if not p.is_file():
            continue
        for head in _BLOCK_HEAD.findall(p.read_text(encoding="utf-8", errors="replace")):
            bid = _match_block_id(head)
            if bid:
                out.setdefault(bid, p.relative_to(root).as_posix())
    return out


def soundness_rulings(record_text, synthesis_text="", claim_ids=(), standing_ids=()):
    """[(heading, ruling, state)] for each `### ` block of a soundness record.
    The first `ruling:` line of a block is its ruling.

    state is "closed", "kept", "open", "none" (no `ruling:` line), or "invalid"
    (a word that is not a ruling). A block is closed when
      - its ruling is `sound`, and it is not an `### ADD…` block (an adopted
        ADD is retitled with its new finding ID before it is ruled `sound`);
      - its ruling is `withdraw` and what it rules on is gone: its ID is no
        longer a `### D…`/`### F…` heading of SYNTHESIS.md, nor a claim_id of
        the claim ledger, nor one of `standing_ids` (the IDs that still head
        a block of the chain map or of a stage or module report); the ID is
        the one at the start of the heading, or failing that any finding or
        claim ID in it;
      - it is an `### ADD…` block ruled `withdraw` (the verdict stage rejected
        the addition and the auditor accepted that).
    Every other ruling is open: `reword`, `rebuild`, `add`, a `withdraw` on a
    finding still in the synthesis, the chain map or a report, or on a block
    that names no finding or claim (`### Whole review` and `### Opening
    section` among them), and `sound` on a block still titled ADD. A block
    open on a dispute (any of these but the last) is "kept", which closes it,
    when it carries a line `operator: keep — <reason> (<yyyy-mm-dd>)`: the
    operator decided the dispute by keeping the review's text.

    render_digest.py (review-digest) carries a copy of this rule, because a
    digest is finalized without importing another skill's scripts; a test in
    review-digest/scripts/tests holds the two copies to the same answers."""
    syn_ids = set(_FINDING_HEAD.findall(synthesis_text or ""))
    claim_ids = set(claim_ids or ())
    standing_ids = set(standing_ids or ())
    heads = list(_BLOCK_HEAD.finditer(record_text))
    out = []
    for i, m in enumerate(heads):
        head = m.group(1)
        body = record_text[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(record_text)]
        rm = _RULING.search(body)
        if not rm:
            out.append((head, None, "none"))
            continue
        ruling = rm.group(1).lower()
        is_add = bool(_ADD_HEAD.match(head))
        bid = _match_block_id(head)
        ids = {bid} if bid else set(_NAMED_ID.findall(head))
        if any(pat.match(head) for _, pat in SECTION_BLOCKS):
            ids = set()
        if ruling not in SOUND_RULINGS:
            state = "invalid"
        elif is_add:
            state = "closed" if ruling == "withdraw" else "open"
        elif ruling == "sound":
            state = "closed"
        elif ruling == "withdraw" and ids and not ids & (syn_ids | claim_ids | standing_ids):
            state = "closed"
        else:
            state = "open"
        if state == "open" and not (is_add and ruling == "sound") and _OPERATOR_KEEP.search(body):
            state = "kept"
        out.append((head, ruling, state))
    return out


def soundness_gaps(record_text, synthesis_text=""):
    """(findings of SYNTHESIS.md with no block, section blocks that are
    missing). render_digest.py carries a copy, held to this one by a test."""
    heads = [m.group(1) for m in _BLOCK_HEAD.finditer(record_text)]
    return ([fid for fid in dict.fromkeys(_FINDING_HEAD.findall(synthesis_text or ""))
             if not any(re.match(rf"{re.escape(fid)}\b", h) for h in heads)],
            [name for name, pat in SECTION_BLOCKS if not any(pat.match(h) for h in heads)])


def soundness_check(root, fails, warns):
    """Check 15: the audit judged every finding and recorded its ruling."""
    syn, rec = root / SYNTHESIS, root / SOUNDNESS
    hstat = handoff_status(root)
    complete = hstat == "COMPLETE"
    if not rec.is_file():
        if complete:
            fails.append(f"{SOUNDNESS} missing while HANDOFF.md status is COMPLETE — the audit has "
                         "not judged whether the review's findings are right (audit-review, "
                         "soundness step; its short path covers a review audited before the step existed)")
        return
    out = []
    text = rec.read_text(encoding="utf-8", errors="replace")
    heads = [m.group(1) for m in _BLOCK_HEAD.finditer(text)]
    stext = syn.read_text(encoding="utf-8", errors="replace") if syn.is_file() else ""
    unruled, no_section = soundness_gaps(text, stext)
    for fid in unruled:
        out.append(f"{SOUNDNESS}: no block for finding {fid} of {SYNTHESIS} — every "
                   "finding gets a soundness ruling (an ADD the synthesis adopted has its "
                   "block retitled with the new finding ID)")
    for name in no_section:
        out.append(f"{SOUNDNESS}: no '### {name}' block — it has a `ruling:` line like any "
                   "other, and cannot be closed by `withdraw`")

    ledger_rows, cm = [], {}
    cl = root / CLAIM_LEDGER
    if cl.is_file():
        rows, cols, err = load_csv(cl)
        if not err and rows:
            ledger_rows, cm = rows, {c.lower(): c for c in cols}
    idk = cm.get("claim_id") or cm.get("id")
    claim_ids = {(r.get(idk) or "").strip() for r in ledger_rows} - {""} if idk else set()
    standing = standing_finding_ids(root)
    syn_ids = set(_FINDING_HEAD.findall(stext))

    kept = []
    rulings_list = soundness_rulings(text, stext, claim_ids, standing)
    active_heads = [h for h, r, _ in rulings_list if r != "withdraw"]
    for head, ruling, state in rulings_list:
        bid = _match_block_id(head)
        label = bid if bid else f"'{head}'"
        if state == "kept":
            kept.append(label)
        elif state == "none":
            out.append(f"{SOUNDNESS}: block '{head}' has no 'ruling:' line")
        elif state == "invalid":
            out.append(f"{SOUNDNESS}: block '{head}' ruling '{ruling}' not in "
                       f"{{{', '.join(SOUND_RULINGS)}}}")
        elif state == "open" and ruling == "sound" and _ADD_HEAD.match(head):
            out.append(f"{SOUNDNESS}: `### {head}` {ADD_SOUND}")
        elif state == "open" and not complete:
            out.append(f"{SOUNDNESS}: ruling `{ruling}` on {label} is still open")
        elif state == "open" and any(pat.match(head) for _, pat in SECTION_BLOCKS):
            out.append(f"{SOUNDNESS}: block '{head}' is still ruled '{ruling}' while HANDOFF.md "
                       "status is COMPLETE — it cannot be withdrawn, so it is closed only by 'sound' or by "
                       "a decision the operator sent (audit-review, step 5): correct what it names, have "
                       "the auditor read the result, and rule it 'sound'; or leave the audit INTERIM")
        elif state == "open" and ruling == "withdraw" and not _NAMED_ID.search(head) and not (
                bid or _ADD_HEAD.match(head)):
            out.append(f"{SOUNDNESS}: block '{head}' is ruled 'withdraw' but its heading names no "
                       "finding or claim, so nothing shows that what it ruled on is gone — begin the "
                       "heading with the ID, or title it '### ADD. …' if it was a proposed addition")
        elif (state == "open" and ruling == "withdraw" and bid and bid in standing
              and bid not in syn_ids | claim_ids):
            out.append(f"{SOUNDNESS}: block '{head}' is ruled 'withdraw' but {bid} still heads "
                       f"a block of {standing[bid]} — a withdrawn finding is also taken out of "
                       "the report or chain map that first stated it (audit-review, step 6), so that "
                       "no later stage picks it up there")
        elif state == "open" and _ADD_HEAD.match(head):
            out.append(f"{SOUNDNESS}: block '{head}' is still ruled '{ruling}' while HANDOFF.md "
                       "status is COMPLETE — an addition the verdict stage adopted has its block "
                       "retitled with the new finding ID and ruled 'sound'; one it rejected, with "
                       "the auditor's agreement, is ruled 'withdraw'; or leave the audit INTERIM")
        elif state == "open":
            out.append(f"{SOUNDNESS}: block '{head}' is still ruled '{ruling}' while HANDOFF.md "
                       "status is COMPLETE — correct the finding (through the verdict stage where "
                       "it changes a conclusion), have the auditor re-read it, and record "
                       "'ruling: sound' with a 'corrected:' line; or leave the audit INTERIM")

    if kept and synthesis_status(stext)[1] == "TRUSTWORTHY":
        out.append(f"{SOUNDNESS}: {', '.join(kept)} closed by `operator: keep` while {SYNTHESIS} says "
                   "Replication: TRUSTWORTHY — the audit did not rule that text sound: the rating is "
                   "OPEN, with an `open because:` line that names the dispute and the operator's decision")

    ck, hk, dk = cm.get("centrality"), cm.get("holds"), cm.get("strongest_defence")
    for r in ledger_rows:
        cid = (r.get(idk) or "").strip() if idk else ""
        cent = (r.get(ck) or "").strip().lower() if ck else ""
        holds = (r.get(hk) or "").strip().lower() if hk else ""
        if (cid and cent in ("headline", "supporting")
                and not any(re.search(rf"(?<!\w){re.escape(cid)}(?!\w)", h) for h in active_heads)):
            out.append(f"{SOUNDNESS}: {cent} claim {cid} is not named in any block heading (excluding withdrawn blocks) — every "
                       "headline and supporting claim is audited, whatever its grade, in a block of "
                       "its own or in that of the finding that decides it (`(rows: CL01, CL02)`)")
        if (cid and dk and cent in ("headline", "supporting")
                and holds in ("narrower", "not established")
                and not (r.get(dk) or "").strip()):
            out.append(f"{CLAIM_LEDGER} {cid}: empty strongest_defence on a row that does "
                       "not hold — write the paper's own answer with its page, or "
                       "'none found' with the sections read")

    if complete:
        fails.extend(out)
        return
    warns.append(f"{SOUNDNESS}: HANDOFF.md {'says ' + hstat if hstat else 'does not say COMPLETE'}, so the "
                 f"soundness checks are WARNs only ({len(out)} now) — they become FAILs once HANDOFF.md "
                 "says `status: COMPLETE`: run check_manifest.py again after HANDOFF.md is written")
    warns.extend(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--manifest", default=DEFAULTS["manifest"])
    ap.add_argument("--results", default=DEFAULTS["results"])
    ap.add_argument("--require-chain-map", action="store_true",
                    help="fail if analysis/claims/chain-map.md is absent even before claims artifacts exist")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    fails, warns = [], []

    mrows, mcols, err = load_csv(root / a.manifest)
    if not err and not mrows:
        err = f"{a.manifest}: header but no data rows — an empty battery is not coverage"
    if err:
        # No battery to check. The paper stage runs this gate before one exists,
        # so its own ledger is still checked and reported beside the failure.
        robustness_check(root, fails, warns)
        for line in [f"WARN {w}" for w in warns] + [f"FAIL {f}" for f in [err] + fails]:
            print(line)
        return 1
    rrows, _, err = load_csv(root / a.results)
    if err:
        fails.append(f"{err} — every artifact-bearing row needs a results.csv row")
        rrows = []
    schema_check(mcols, mrows, fails, warns)

    res_artifacts = {field(r, "artifact") for r in rrows if field(r, "artifact")}
    res_specs = {field(r, "spec_id") for r in rrows if field(r, "spec_id")}
    res_spec_prefixes = {SPEC_SPLIT.split(s, 1)[0].strip() for s in res_specs if SPEC_SPLIT.search(s)}

    for i, row in enumerate(mrows, 2):
        rid = field(row, "id") or f"row {i}"
        if None in row:
            continue
        state = field(row, "state").lower()
        art = ";".join(paths(row, "artifact"))
        if state in DONE:
            if not art:
                fails.append(f"{rid}: state={state} with no artifact")
            else:
                for ap_ in paths(row, "artifact"):
                    p = (root / ap_).resolve()
                    if not p.is_file() or p.stat().st_size == 0:
                        fails.append(f"{rid}: artifact '{ap_}' missing or empty")
        if (art and state not in ("superseded", "withdrawn")
                and not set(paths(row, "artifact")) & res_artifacts
                and rid not in res_specs and rid not in res_spec_prefixes):
            fails.append(f"{rid}: artifact '{art}' has no results.csv row")
        v_of = field(row, "variant_of")
        if v_of and v_of.lower() not in (NA, "none", "-") and state in DONE:
            for col in ("patch", "moments"):
                if col == "moments" and field(row, col).lower() == MOMENTS_EXEMPT:
                    continue
                pvals = paths(row, col)
                if not pvals:
                    fails.append(f"{rid}: variant of {row['variant_of']} has no {col}:")
                for v in pvals:
                    if not (root / v).resolve().is_file():
                        fails.append(f"{rid}: {col} '{v}' missing")
        if state in DONE and field(row, "moments").lower() != MOMENTS_EXEMPT:
            for mp in paths(row, "moments"):
                mpf = (root / mp).resolve()
                if not mpf.is_file():
                    if not field(row, "variant_of"):        # said above for a variant
                        fails.append(f"{rid}: moments '{mp}' missing")
                    continue
                fault, flags = moments_check(mpf, bool(SINGLE_FIGURE.search(field(row, "notes"))))
                if fault:
                    fails.append(f"{rid}: moments '{mp}' {fault}")
                warns += [f"{rid}: {fl} — explain or quarantine the row" for fl in flags]
        if (field(row, "validity") == "not-run" and field(row, "state") == "done"
                and "not re-run" not in field(row, "notes").lower()):
            fails.append(f"{rid}: validity=not-run on a row whose state is done — a computed row is "
                         "clean, unvalidated, or invalid; write 'read from logs, not re-run' in notes "
                         "if this run could not read its inputs")
        if field(row, "validity") == "unvalidated" and not (field(row, "patch") or field(row, "moments")):
            warns.append(f"{rid}: validity=unvalidated with no patch/moments — nothing to validate")

    # Check 5 — same-estimand disagreement (within-run consensus)
    manifest_meta_by_id = {
        field(r, "id"): (field(r, "variant_class").lower(), field(r, "state").lower())
        for r in mrows if field(r, "id")
    }
    groups = {}
    for r in rrows:
        eid, sid = field(r, "estimand_id"), field(r, "spec_id")
        if sid:
            meta = manifest_meta_by_id.get(sid) or manifest_meta_by_id.get(SPEC_SPLIT.split(sid, 1)[0].strip())
            if meta and (meta[0] in ROBUSTNESS_CLASSES or meta[1] in ("superseded", "withdrawn")):
                continue
        if (r.get("state") or r.get("status") or "").strip().lower() in ("superseded", "withdrawn"):
            continue
        try:
            est, se = float(field(r, "estimate")), float(field(r, "std_error"))
        except ValueError:
            continue
        if eid:
            groups.setdefault(eid, []).append((est, se, sid))
    for eid, rows in groups.items():
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                (e1, s1, id1), (e2, s2, id2) = rows[i], rows[j]
                lim = 3 * max(s1, s2)
                if lim > 0 and abs(e1 - e2) > lim:
                    warns.append(f"estimand {eid}: {id1}={e1:g} vs {id2}={e2:g} "
                                 f"differ by {abs(e1-e2):.3g} (>3·max SE) — one may be a defective variant")

    fired_mods = module_walk_check(root, fails, warns)
    robustness_check(root, fails, warns)
    assumption_check(root, fired_mods, fails, warns)
    claim_ledger_check(root, fails, warns, mrows, rrows)
    chain_map_check(root, a.require_chain_map, fails, warns)
    sensitivity_discipline_check(mcols, mrows, rrows, fails, warns)
    status_agreement_check(root, fails)
    soundness_check(root, fails, warns)
    stray_findings_check(root, warns)
    source_coverage_check(root, warns)
    finished_files_check(root, fails, warns, a.manifest, a.results)

    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    print(f"{'FAIL' if fails else 'PASS'} — {len(fails)} fail(s), {len(warns)} warn(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
