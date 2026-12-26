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
   missing, unreadable, the unfilled template, or lacks one of them. When both
   baseline and variant have `N = 1` (a single-figure outcome such as one
   percentage or index value), SD, min, and max are optional. WARN when the
   outcome mean shifts >10× or >10 SD from baseline, when N changes by more
   than 20 per cent, or when the variant's minimum or maximum lies outside the
   baseline's range by more than one baseline SD.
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
    `status`, where the column exists, starts with one of `settled`, `INTERIM`,
    `provisional`, `untested`, `untested-here`, `unverifiable`,
    `unverified-here`; `untested-here` (a feasible test the review left unrun)
    FAILs on a `headline` row, which is `INTERIM`; `holds` cannot have status
    `untested`, `untested-here`, or `INTERIM`; required once `SYNTHESIS.md`
    exists; no `provisional` and no `INTERIM` rows while `HANDOFF.md` status is
    `COMPLETE` (build_manifest.py refuses the same hand-off). A `headline` or
    `supporting` row graded `holds` must carry non-empty `evidence` (not `none
    owed`), and a non-holding `headline` or `supporting` row must carry
    non-empty `strongest_defence` (WARN before `COMPLETE`, FAIL at `COMPLETE`).
    WARN if the `kind` column is missing or empty/unknown on a `headline` or
    `supporting` row.
12. Chain map (`analysis/claims/chain-map.md`), required once claims runs (or
    `--require-chain-map`): valid `Status: NOT_APPLICABLE — <reason>` stub, or
    non-empty `## Causal chain`, `## Joint-by-joint alignment` (each row
    carrying the word `tested`, `descriptive`, or `untested`, or the phrase
    `not a transmission joint`), and `## Joined-up chain assessment`. Only a
    table whose first column holds joint ids (`J1`, `J2a`) is read as joints;
    a `## Rival routes` list is not.
13. Sensitivity discipline (`variant_class`, `stacked_from`, `causal_timing`,
    `perturbation_group`): FAILs on dangling/missing `stacked_from` parents,
    nested verdict-bearing `subsample` without a paper-stated design partition,
    and unannotated verdict-bearing `post_treatment`/`contemporaneous` controls.
    WARNs on nonsignificant variants whose CI covers the baseline or whose SE
    inflated with coefficient ≥ 0.75× baseline, extreme CI width of an
    `inference` row, multi-unit subsamples lacking a paired interaction or
    Gelman–Stern test (exempting 1–3 cluster LOO and data-quality subsets),
    finished `subsample` rows with no `variant_of` and no `moments`, and
    families with finished `variant_of` rows but no `baseline` row. A blank
    `variant_class` is accepted for rows that are not versions of an estimate.
14. Status agreement: `HANDOFF.md` `status:` agrees with `SYNTHESIS.md`
    `## Status`, and `HANDOFF.md` does not say `COMPLETE` while `SYNTHESIS.md`
    says `Replication: UNSOUND`, or says `Replication: OPEN` with no line
    `open because: <reason>` under `## Status`.
15. Soundness record (`work/audit/soundness.md`), required once `HANDOFF.md`
    status is `COMPLETE`: must exist, be non-empty, not carry an open overall
    status (`NEEDS_REVISION`, `OPEN`, `UNSOUND`), and leave no unresolved
    `reword`/`rebuild`/`add` ruling (or `withdraw` on a finding still headed in
    `SYNTHESIS.md`). Earlier stage reports are historical records and are not
    checked. Before `HANDOFF.md` says `COMPLETE`, open items are WARNs only.
16. Files of a finished review, once `HANDOFF.md` says `COMPLETE`: FAIL when
    `SYNTHESIS.md`, a stage report (`review/paper-REPORT.md`,
    `review/code-and-data-REPORT.md`, `review/investigate-REPORT.md` on
    `v0.10+` runs, `review/claims-REPORT.md`), or every
    `review/challenge-REPORT*.md` is absent or empty; WARN for each absent
    artefact of the audit's list that no other check has already failed.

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
from build_challenge_packet import intake_requires_investigate  # noqa: E402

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
INVESTIGATE_REPORT = "review/investigate-REPORT.md"
ALL_STAGE_REPORTS = ("review/paper-REPORT.md", "review/code-and-data-REPORT.md",
                     INVESTIGATE_REPORT, "review/claims-REPORT.md")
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
# Matches a `none owed` refusal to name a test on a holding row.
_NONE_OWED = re.compile(r"(?i)^(?:test\s*:\s*)?none[\s_-]+owed\b")
# A defined status word at the head of a cell (may be followed by a brief reason).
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


def moments_check(path):
    """(fault, [warnings]) for one moments file (assets/moments.json). The
    fault says why the file is no record of the outcome's moments, or is None.
    When both baseline and variant have N = 1 (a single-figure outcome), SD,
    minimum, and maximum are optional."""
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
    single = (b["n"] == 1 and v["n"] == 1)
    required = ("mean", "n") if single else MOMENTS_REQUIRED
    empty = [f"{side}.outcome_{stat}" for side, vals in (("baseline", b), ("variant", v))
             for stat in required if vals[stat] is None]
    fault = None
    if len(empty) == 2 * len(required) and all(vals[s] is None for vals in (b, v) for s in MOMENTS_REQUIRED):
        fault = "is the unfilled template: no outcome moment is filled in"
    elif empty:
        fault = f"has no value for {', '.join(empty)}"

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


def claim_ledger_check(root, fails, warns, mrows=None, rrows=None):
    """Check 11: claim-ledger.csv is the single structured claim record."""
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
    def_key = col_map.get("strongest_defence")
    if ground_key is None:
        fails.append(f"{CLAIM_LEDGER}: missing required 'ground' column (error, reach, none)")
        return

    if kind_key is None:
        warns.append(f"{CLAIM_LEDGER}: the ledger records no kind of claim; later stages cannot check "
                     "that each claim was tested for what its kind owes")
    handoff_complete = handoff_status(root) == "COMPLETE"
    seen = set()
    provisional_ids, interim_ids = [], []
    canon_status = {c.lower(): c for c in CL_STATUS}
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
            m_lead = _CL_STATUS_LEAD.match(clean)
            lead = canon_status[m_lead.group(1).lower()] if m_lead else ""
            if lead == "provisional":
                provisional_ids.append(cid)
            if lead == "INTERIM":
                interim_ids.append(cid)
            if lead == "untested-here" and cent == "headline":
                fails.append(f"{CLAIM_LEDGER} {cid}: status 'untested-here' on a headline row — "
                             "a headline claim with a feasible test unrun is `INTERIM`")
            if not sraw:
                fails.append(f"{CLAIM_LEDGER} {cid}: empty status — one of {{{', '.join(CL_STATUS)}}}")
            elif not lead:
                fails.append(f"{CLAIM_LEDGER} {cid}: status='{sraw}' not in {{{', '.join(CL_STATUS)}}}")
            elif clean.lower() in canon_status and sraw != canon_status[clean.lower()]:
                warns.append(f"{CLAIM_LEDGER} {cid}: status='{sraw}' — canonical spelling is "
                             f"'{canon_status[clean.lower()]}'")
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
        if kind_key and cent in ("headline", "supporting") and kind not in CL_KINDS:
            warns.append(f"{CLAIM_LEDGER} {cid}: " + (f"kind='{kraw}' not" if kraw else "empty kind — not")
                         + f" one of {{{', '.join(CL_KINDS)}}}")
        graw = (r.get(ground_key) or "").strip()
        g = re.sub(r"[*_`]", "", graw).strip().lower()
        ev = (r.get(ev_key) or "").strip() if ev_key else ""
        if h == "holds":
            if g != "none":
                fails.append(f"{CLAIM_LEDGER} {cid}: holds='holds' must have ground='none', got '{graw}'")
            if lead in CL_NOT_TESTED:
                fails.append(f"{CLAIM_LEDGER} {cid}: graded 'holds' with status '{lead}' — "
                             "a claim that holds has been tested")
            if cent in ("headline", "supporting"):
                target = fails if handoff_complete else warns
                if not ev:
                    target.append(f"{CLAIM_LEDGER} {cid}: graded 'holds' with empty evidence — "
                                  "record the failable test the claim passed")
                elif _NONE_OWED.match(ev):
                    target.append(f"{CLAIM_LEDGER} {cid}: graded 'holds' on 'none owed' — "
                                  "every kind of claim owes a test; name what was checked")
        elif h in ("narrower", "not established"):
            if g not in ("error", "reach"):
                fails.append(f"{CLAIM_LEDGER} {cid}: holds='{h}' requires ground in {{error, reach}}, got '{graw}'")
            if def_key and cent in ("headline", "supporting") and not (r.get(def_key) or "").strip():
                (fails if handoff_complete else warns).append(
                    f"{CLAIM_LEDGER} {cid}: empty strongest_defence on a row that does not hold — "
                    "write the paper's own answer with its page, or 'none found' with the sections read")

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
    """(by family, by estimand) baseline (estimate, standard error, [estimand], unit)."""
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
        if fam and fam not in base_by_fam:
            base_by_fam[fam] = (b0, se0, est, unit)
        if est and est not in base_by_est:
            base_by_est[est] = (b0, se0, unit)
    for rr in rrows:
        est = field(rr, "estimand_id")
        if est and est not in base_by_est:
            b0, se0 = _to_float(rr.get("published_estimate")), _to_float(rr.get("published_se"))
            if b0 is not None or se0 is not None:
                base_by_est[est] = (b0, se0, field(rr, "scale_unit"))
    return base_by_fam, base_by_est


def _baseline_for(row, rrow, base_by_fam, base_by_est=None):
    """(estimate, standard error) of the baseline a row's result is set beside."""
    b0, se0 = _to_float(rrow.get("published_estimate")), _to_float(rrow.get("published_se"))
    fam = field(row, "family")
    row_est = field(rrow, "estimand_id")
    row_unit = field(rrow, "scale_unit")
    if (b0 is None or se0 is None) and base_by_est and row_est in base_by_est:
        eb0, ese0, eunit = base_by_est[row_est]
        if _units_compatible(row_unit, eunit):
            b0 = eb0 if b0 is None else b0
            se0 = ese0 if se0 is None else se0
    if (b0 is None or se0 is None) and fam in base_by_fam:
        fb0, fse0, fest, funit = base_by_fam[fam]
        if (not row_est or not fest or row_est == fest) and _units_compatible(row_unit, funit):
            b0 = fb0 if b0 is None else b0
            se0 = fse0 if se0 is None else se0
    return b0, se0


def _row_numeric_flags(row, rrow, vc, base_by_fam, base_by_est=None):
    flags = []
    if not rrow:
        return flags
    b1, se1 = _to_float(rrow.get("estimate")), _to_float(rrow.get("std_error"))
    p1 = _to_float(rrow.get("p_value"))
    lo, hi = _to_float(rrow.get("ci_low")), _to_float(rrow.get("ci_high"))
    b0, se0 = _baseline_for(row, rrow, base_by_fam, base_by_est)
    if (lo is None or hi is None) and b1 is not None and se1 is not None and se1 > 0:
        lo, hi = b1 - 1.96 * se1, b1 + 1.96 * se1
    nonsig = ((p1 is not None and p1 > 0.05)
              or (p1 is None and lo is not None and hi is not None and lo <= 0.0 <= hi))
    if not nonsig:
        return flags
    if vc in ROBUSTNESS_CLASSES:
        if b0 is not None and lo is not None and hi is not None and lo <= b0 <= hi:
            flags.append(f"95% CI [{lo:g}, {hi:g}] covers baseline {b0:g} — "
                         "test the paired difference before calling it a collapse")
        if (b0 is not None and abs(b0) > 0 and se0 is not None and se0 > 0
                and b1 is not None and se1 is not None
                and abs(b1 / b0) >= 0.75 and (se1 / se0) > 1.25):
            flags.append(f"standard error grew {se1 / se0:.2f}× (coefficient ratio {b1 / b0:.2f}×) "
                         "and significance was lost — test the paired difference before describing the variant")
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
            for fl in _row_numeric_flags(row, rrow, vc, base_by_fam, base_by_est):
                warns.append(f"Check 13 ({rid}): {fl}")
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

    req_stages = ALL_STAGE_REPORTS if intake_requires_investigate(root) else STAGE_REPORTS
    absent = [p for p in (SYNTHESIS, *req_stages) if not there(root / p)]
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
    for rel in ALL_STAGE_REPORTS:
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
_FINDING_HEAD = re.compile(r"(?m)^###\s+([DF]\d+[a-z]?)\b")
_BLOCK_HEAD = re.compile(r"(?m)^###[ \t]+(.+?)[ \t]*$")
_RULING = re.compile(r"(?mi)^[ \t>*_`-]*ruling[*_`]*\s*:[*_`\s]*([a-z]+)")
_RESOLVED = re.compile(r"(?mi)^[ \t>*_`-]*resolved[*_`]*\s*:[ \t*_`]*\w")
_TOP_STATUS = re.compile(r"(?mi)^[ \t>*_`-]*Status[*_`]*\s*:\s*[*_`]*([A-Za-z_-]+)")
_OPEN_TOP_STATUSES = {"needs_revision", "open", "unsound"}
_CLOSED_RULINGS = {"sound", "resolved", "closed"}
_OPEN_RULINGS = {"reword", "rebuild", "add"}


def open_soundness_items(record_text, synthesis_text=""):
    """Unresolved items in `work/audit/soundness.md`, as short messages.

    Supports both the concise exception-based format (`## Overall assessment`
    with `Status: SOUND` plus `### ` blocks only for items needing changes) and
    full per-finding records. A block is closed when it carries a `resolved:`
    line, its last `ruling:` line is `sound`/`resolved`/`closed`, or it is ruled
    `withdraw` and its `D#`/`F#` finding is no longer headed in `SYNTHESIS.md`
    (earlier stage reports are historical and never checked).
    render_digest.py carries a copy, held to this one by a test.
    """
    out = []
    first_h3 = _BLOCK_HEAD.search(record_text)
    preamble = record_text[:first_h3.start()] if first_h3 else record_text
    top_statuses = _TOP_STATUS.findall(preamble)
    if top_statuses and top_statuses[-1].lower() in _OPEN_TOP_STATUSES:
        out.append(f"overall status is `{top_statuses[-1]}`")

    syn_ids = set(_FINDING_HEAD.findall(synthesis_text or ""))
    heads = list(_BLOCK_HEAD.finditer(record_text))
    for i, m in enumerate(heads):
        head = m.group(1)
        body = record_text[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(record_text)]
        if _RESOLVED.search(body):
            continue
        rulings = _RULING.findall(body)
        if not rulings:
            continue
        ruling = rulings[-1].lower()
        if ruling in _CLOSED_RULINGS:
            continue
        if ruling == "withdraw":
            still = sorted(set(re.findall(r"\b([DF]\d+[a-z]?)\b", head)) & syn_ids)
            if still:
                out.append(f"block '{head}' is ruled `withdraw` but {', '.join(still)} is still in {SYNTHESIS}")
            continue
        if ruling in _OPEN_RULINGS:
            out.append(f"block '{head}' still has open ruling `{ruling}`")
        else:
            out.append(f"block '{head}' has unrecognized ruling `{ruling}`")
    return out


def soundness_check(root, fails, warns):
    """Check 15: the audit recorded a soundness judgement and closed open items."""
    syn, rec = root / SYNTHESIS, root / SOUNDNESS
    hstat = handoff_status(root)
    complete = hstat == "COMPLETE"
    if not rec.is_file() or rec.stat().st_size == 0:
        if complete:
            fails.append(f"{SOUNDNESS} missing or empty while HANDOFF.md status is COMPLETE — "
                         "run audit-review's soundness step before finalizing")
        return
    text = rec.read_text(encoding="utf-8", errors="replace")
    stext = syn.read_text(encoding="utf-8", errors="replace") if syn.is_file() else ""
    out = [f"{SOUNDNESS}: {msg}" for msg in open_soundness_items(text, stext)]
    if not out:
        return
    if complete:
        fails.extend(out)
    else:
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
                fault, flags = moments_check(mpf)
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
