#!/usr/bin/env python3
"""build_challenge_packet.py — assemble the challenge stage's evidence under test.

The challenge agent must get the evidence under test from a source that never
saw the work: this script, not the coordinator, builds it, mechanically, from
the files on disk. It writes `work/challenge/evidence-under-test.md` (with
`--rows`, a file of its own for that group: see Usage) with:

1. The claim ledger (`analysis/claims/claim-ledger.csv`), verbatim, in a
   fenced CSV block — every row, or only the `--rows` given for one group of
   result families — and under it the kind of each claim, from the ledger's
   `kind` column (or one line saying that the ledger records no kind).
2. Every finding in the stage and module reports: each `### ` heading under a
   report's `## Findings` section, with its line number and its `bears on:`,
   `evidence:` and `paper's answer:` lines. A finding with no `paper's
   answer:` line is printed with a note saying that none was recorded.
   A `### <ID>` block in any other section is included too, and one line at
   the end names those found outside a Findings section. (A heading that
   opens with a claim id of the ledger and carries none of the three lines is
   about the claim, not a finding, and is left out.)
   Reports read: `review/paper-REPORT.md`,
   `review/code-and-data-REPORT.md`, `review/claims-REPORT.md`, then every
   `analysis/code-and-data/*-REPORT.md` that is not a NOT_APPLICABLE stub.
   The full text stays in the reports; the agent opens them.
3. The calculations the review built itself, with spec, artifact, patch,
   moments, state and validity: every battery-manifest row, in a state other
   than `superseded`, `withdrawn` or `NOT_APPLICABLE`, that
     - has a `variant_class` other than `baseline`; or
     - has a `variant_of`, `patch` or `moments` entry, `validity`
       `unvalidated`, or a `chain*` family (chain-alignment checks); or
     - has its ID, or a path from its `artifact`, `script` or `log` column,
       named in the claim ledger's `evidence` field or on the `evidence:`
       line of a finding in the reports above or in the chain map.
   A row with a blank `variant_class` is included unless its results.csv row
   carries a `published_estimate` (a reproduction of a printed cell). Left
   out, then: rows tagged `baseline` and untagged reproductions of printed
   cells that nothing cites; and, in an old manifest with no `variant_class`
   column at all, `rebuttal` rows that nothing cites. The agent is told to
   read battery-manifest.csv for anything a finding cites that is not here.
   Section 3b lists every `single_change`, `stacked`, `subsample` and
   `external_data` row, grouped or not, with its `row_role`, the `matters:`
   and `movement:` (or `change:`) text of the manifest row's `notes`, and the
   case recorded there for its movement (`case: stable | moved towards zero
   | moved across zero | moved away from zero | cannot separate`), or "not
   tested" where none is readable. The role and the figures are printed so
   that the challenge can check the label and the case against them. A case
   that its own figures contradict is shown as not tested, with the reason:
   `stable` where the interval reaches a movement that would matter; `moved`
   where the interval includes zero or the estimated movement would not
   matter; `cannot separate` where the figures give one of the other two,
   unless the row's and the baseline's estimates in results.csv show a lost
   effect (review Rule 8: a baseline further from zero than the half-width
   of its own interval, more than a quarter of it gone, and a remainder
   smaller than that half-width; the half-width is half the distance from
   `ci_low` to `ci_high` on the baseline's results row, or 1.96 standard
   errors where those cells are empty), on which `cannot separate` is the
   case the rule gives.
   The comparison is made only where `matters:` is a plain number (a sign
   on it means that only movements in that direction matter) and
   `movement:` gives `<estimate> [<low>, <high>]`. It flags a variant whose
   interval covers the baseline: the overlap shows nothing in either
   direction, and whether the estimate moved is judged on the paired
   difference. It flags a row recorded `stable` on which the estimates show
   a lost effect (not where `matters:` carries a sign saying that only a
   movement away from zero matters), and a `stacked` row recorded as moved
   whose parents are all recorded `stable`: no component is enough alone,
   and the challenge asks whether each is defensible. Its
   perturbation-group table counts the rows of each group by the same
   recorded case, never by significance; a row
   with no readable `case:` counts as "movement not tested", and so does one
   whose `case:` stands without `matters:` and `movement:` (each with text
   after it), which a line under the table names. A measurement rebuilt
   another way has no interval: its row reads `matters: …; change: <from> to
   <to>; case: claim unaltered | claim narrowed | claim reversed`, and is
   counted in three further columns, printed only when some row uses them. A
   row whose state is `superseded` or `withdrawn` is left out of every count,
   the total included, and named in a line under the table.
4. The chain map (`analysis/claims/chain-map.md`): its `### ` findings under
   `## Findings` and its `### CH<n>` blocks in any other section, with the
   same three lines or notes as in part 2 (a `### J1` heading outside
   `## Findings` is a joint, not a finding), and its verbatim
   `## Joined-up chain assessment` paragraph
   (or a note when marked `NOT_APPLICABLE` or missing).

Usage:
    python3 build_challenge_packet.py [--root <job root>] [--out PATH]
        [--ledger PATH] [--rows CL01,CL02,...] [--no-unassigned]
    python3 build_challenge_packet.py [--root <job root>] [--out PATH]
        [--findings C3,F12,A1,...] [--module <name>]

`--findings` and `--module` build a packet for named findings alone, for a
group that tests one module's report or the evidence an audit added. It
holds the findings named, the claim rows they bear on (those on their
`bears on:` lines, and those whose ledger row cites the finding), and the
calculations cited on their `evidence:` lines, with Section 3b for them.
`--findings` takes the ids that head findings in a stage or module report,
the chain map or `SYNTHESIS.md`, and the ids of battery-manifest rows, for a
calculation that no finding cites yet (the claim rows that cite such a row
are included). `--module` takes every finding of
`analysis/code-and-data/<name>-REPORT.md`. The two may be given together,
and neither with `--rows`. The packet goes to
`work/challenge/evidence-under-test-<name and ids>.md`. Exit 1 when an id
heads no finding and no manifest row, or the module's report is missing, a
NOT_APPLICABLE stub, or without a finding.

`--out PATH` is relative to `--root`. Without it the packet goes to
`work/challenge/evidence-under-test.md`, or, when `--rows` is given, to
`work/challenge/evidence-under-test-<rows>.md`, where `<rows>` is the claim
ids in ledger order joined by `_` (a long list is shortened to
`<first>_to_<last>_<n>rows_<hash>`), so that the groups of a split challenge
never overwrite one another. The path written is printed.

With `--rows`, findings and calculations linked to no claim row are listed in
every group's packet under "Unassigned"; `--no-unassigned` leaves them out.

Exit 1 when the claim ledger is missing or empty, or a requested row is
absent: there is nothing to challenge, and a packet without it would look
complete.
"""
import argparse
import csv
import hashlib
import io
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

STAGE_REPORTS = ("review/paper-REPORT.md", "review/code-and-data-REPORT.md",
                 "review/claims-REPORT.md")
MODULE_DIR = "analysis/code-and-data"
MANIFEST = "analysis/code-and-data/battery-manifest.csv"
RESULTS = "analysis/code-and-data/results.csv"
CHAIN_MAP = "analysis/claims/chain-map.md"
NA_STUB = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE"
                     r"[*_`]*[ \t]*[—–:-]+[ \t]*\w", re.M)
FIELD = re.compile(r"^\s*(bears on|evidence|paper['’]s answer)\s*:", re.I)
ANSWER_FIELD = re.compile(r"^\s*paper['’]s answer\s*:", re.I)
NO_ANSWER = "paper's answer: (no `paper's answer:` line under this finding: none was recorded)"
DEFAULT_OUT = "work/challenge/evidence-under-test.md"
PATH_COLS = ("artifact", "script", "log")
SENS_COLS = ("variant_class", "stacked_from", "causal_timing", "perturbation_group")
SPEC_SPLIT = re.compile(r"[:\s/(\[]")
ALT_FINDINGS_H2 = re.compile(r"^##\s+(?:what\b.*\bfound|checks?\b.*\bfound|results?)\b", re.I)
BOILERPLATE_H2 = re.compile(
    r"^##\s+(?:status|leads|coverage|summary|scope|overview|notes?|methods?|"
    r"not\s+applicable|battery|data|introduction|references?|execution|timings?|"
    r"software|provenance|inventory)\b", re.I
)
FINDING_ID_HEAD = re.compile(r"^([A-Z]{1,4}\d+[A-Za-z0-9._-]*)(?:[\s.:—–-]|$)")
CHAIN_ID_HEAD = re.compile(r"^(CH\d+[A-Za-z0-9._-]*)(?:[\s.:—–-]|$)")
FINDINGS_H2 = re.compile(r"##\s+.*\bfindings?\b", re.I)
RETIRED_STATES = {"superseded", "withdrawn"}
# The classes of row that test a movement (references/construction-validity.md).
TEST_CLASSES = ("single_change", "stacked", "subsample", "external_data")
NON_ACTIVE_STATES = {"superseded", "withdrawn", "not_applicable"}

# The outcome of the movement test, as agents write it in a manifest row's
# `notes` (references/construction-validity.md): `…; case: moved across zero`.
# check_manifest.py reads the same field to silence its reminder.
CASE_FIELD = re.compile(r"(?im)(?:^|[;,.\])])[ \t]*[*_`]*case[*_`]*[ \t]*:[ \t]*([^;\n]*)")
CASE_COLUMNS = (("stable", "stable"),
                ("towards", "moved towards or across zero"),
                ("away", "moved away from zero"),
                ("cannot", "cannot separate"),
                ("untested", "movement not tested"))
# A measurement rebuilt another way: its cases, in columns of their own.
MEASUREMENT_COLUMNS = (("unaltered", "claim unaltered"),
                       ("narrowed", "claim narrowed"),
                       ("reversed", "claim reversed"))
# What a `case:` rests on: `matters:`, and `movement:` or, for a measurement,
# `change:`. A field's text ends at a semicolon, a line break or the next label.
_LABEL = r"[*_`]*{}[*_`]*[ \t]*:"
_ANY_LABEL = _LABEL.format(r"\b(?:matters|movement|change|case)")
RECORD_FIELDS = {
    name: re.compile(r"(?im)(?:^|[;,.\])])[ \t]*" + _LABEL.format(name)
                     + r"((?:(?!" + _ANY_LABEL + r")[^;\n])*)")
    for name in ("matters", "movement", "change")}
_PLACEHOLDER = re.compile(r"<[A-Za-z][^<>]*>(?:\s+to\b)?")
# How read_case() begins its reason when a case's own figures contradict it.
CONTRADICTS = "the record contradicts itself: "


def _field_filled(notes, name):
    """True when `notes` hold `<name>:` with text after it; the template's own
    placeholders (`<estimate> [<low>, <high>]`) are not text."""
    return any(re.search(r"\w", _PLACEHOLDER.sub("", v).replace("_", ""))
               for v in RECORD_FIELDS[name].findall(notes or ""))


def _field_text(notes, name):
    """The text after `<name>:` in `notes`, placeholders removed; "" when none."""
    for v in RECORD_FIELDS[name].findall(notes or ""):
        v = " ".join(_PLACEHOLDER.sub("", v).split()).strip(" ,*_`")
        if re.search(r"\w", v.replace("_", "")):
            return v
    return ""


_NUM = r"[+\-−]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+\-]?\d+)?"
# `matters:` as a plain number, with nothing after it but a note in brackets.
_MATTERS_NUM = re.compile(r"^(±\s*)?(" + _NUM + r")\s*(?:\([^()]*\))?\s*\.?$")
# `movement: <estimate> [<low>, <high>]`; the estimate may be absent, or prefixed (`diff = ...`),
# and `95% CI [...]` / `95 per cent CI [...]` must never parse `95` or `9` as the point estimate.
_INTERVAL_BRACK = re.compile(r"\[\s*(" + _NUM + r")\s*(?:,|\bto\b)\s*(" + _NUM + r")\s*\]")
_INTERVAL_PAREN = re.compile(r"\(\s*(" + _NUM + r")\s*(?:,|\bto\b)\s*(" + _NUM + r")\s*\)")
_EST_PREFIX = re.compile(r"^(?:[A-Za-z_ ]*=\s*)?(" + _NUM + r")(?![\d.])(?!\s*(?:%|(?:per\s*cent|percent)\b))", re.I)


def _num(text):
    return float(text.replace("−", "-"))


def read_figures(notes):
    """(matters, signed, estimate, low, high) as far as `notes` give them as
    numbers; None for each that is not there. `signed` is true where `matters:`
    carries a sign, which says that only movements in that direction matter."""
    matters = signed = est = lo = hi = None
    m = _MATTERS_NUM.match(_field_text(notes, "matters"))
    if m and not m.group(1):
        matters = _num(m.group(2))
        signed = m.group(2)[0] in "+-−"
    elif m:
        matters, signed = abs(_num(m.group(2))), False
    mv_text = _field_text(notes, "movement")
    im = _INTERVAL_BRACK.search(mv_text) or _INTERVAL_PAREN.search(mv_text)
    if im:
        prefix = mv_text[:im.start()].strip()
        em = _EST_PREFIX.match(prefix) if prefix else None
        est = _num(em.group(1)) if em else None
        lo, hi = sorted((_num(im.group(1)), _num(im.group(2))))
    if matters == 0:
        matters = signed = None
    return matters, signed, est, lo, hi


# `change: <from> to <to>`, as far as both ends are numbers.
_CHANGE_NUM = re.compile(r"^(" + _NUM + r")[^;\n]*?\bto\s+(" + _NUM + r")")


def unread_matters(notes):
    """The text of `matters:` where `notes` also give a `movement:` and the
    size is not a plain number, so that no case is compared with it; ""
    otherwise."""
    text = _field_text(notes, "matters")
    if not text or not _field_filled(notes, "movement") or read_figures(notes)[0] is not None:
        return ""
    return text


def change_crosses_zero(notes):
    """The text of a measurement's `change: <from> to <to>` where the two
    figures have opposite signs; "" otherwise."""
    text = _field_text(notes, "change")
    m = _CHANGE_NUM.match(text)
    return text if m and _num(m.group(1)) * _num(m.group(2)) < 0 else ""


# Review Rule 8's lost effect, as a script can see it. The quarter is the
# default the rule states; check_manifest.py applies the same function.
LOST_SHARE = 0.25


def half_width(se, lo=None, hi=None):
    """The half-width of a baseline's interval: half the distance between the
    ends recorded for it where both are given, else 1.96 standard errors; None
    where neither is there."""
    if lo is not None and hi is not None and hi > lo:
        return (hi - lo) / 2
    return 1.96 * se if se is not None and se > 0 else None


def effect_lost(notes, remains, baseline, width, ci_low=None, ci_high=None):
    """True where a variant lost the effect (review Rule 8): the baseline is
    distinguishable from zero at the deciding level (its CI excludes zero when
    `ci_low`/`ci_high` are supplied, else `abs(baseline) > width`), the variant
    removes more than a quarter of it, and what remains is smaller than the
    half-width `width` of the baseline's interval. Never where `matters:`
    carries a sign saying that only a movement away from zero matters: such a
    claim does not need the estimate to differ from zero."""
    if remains is None or not baseline or not width:
        return False
    matters, signed = read_figures(notes)[:2]
    if signed and matters * baseline > 0:
        return False
    if ci_low is not None and ci_high is not None and ci_high > ci_low:
        baseline_sig = ci_low > 0 or ci_high < 0
    else:
        baseline_sig = abs(baseline) > width
    return (baseline_sig and remains / baseline < 1 - LOST_SHARE
            and abs(remains) < width)


def case_contradiction(notes, word, lost=False):
    """Why the case `word` cannot be the one its own figures give, or "".
    Only what the three fields say is compared: nothing is said where
    `matters:` is not a plain number, apart from a `moved` whose interval
    includes zero. For `change: <from> to <to>` rows (measurements and
    leave-one-out checks), `claim unaltered` contradicts a numeric change that
    reaches `matters:`. `lost` says that the row's estimates show a lost effect
    (effect_lost), on which `cannot separate` is the case Rule 8 gives however
    narrow the interval."""
    matters, signed, est, lo, hi = read_figures(notes)
    if word in ("unaltered", "narrowed", "reversed"):
        if matters is None:
            return ""
        cm = _CHANGE_NUM.match(_field_text(notes, "change"))
        if not cm:
            return ""
        v0, v1 = _num(cm.group(1)), _num(cm.group(2))
        delta = v1 - v0
        size = abs(matters)
        reaches = ((delta <= matters + 1e-12 if matters < 0 else delta >= matters - 1e-12)
                   if signed else (abs(delta) >= size - 1e-12))
        if word == "unaltered" and reaches:
            return (f"`claim unaltered` is recorded, and the change {v0:g} to {v1:g} "
                    f"(shift {delta:g}) reaches what would matter ({matters:g})")
        return ""
    if lo is None or word not in ("stable", "towards", "away", "moved", "cannot"):
        return ""
    span = f"[{lo:g}, {hi:g}]"
    if est is not None and not (lo - 1e-12 <= est <= hi + 1e-12):
        return f"the estimated movement {est:g} lies outside its interval {span}"
    covers_zero = lo <= 0 <= hi
    if matters is None:
        if word in ("towards", "away", "moved") and covers_zero:
            return f"a movement is recorded, and its interval {span} includes zero"
        return ""
    size = abs(matters)
    if signed:
        reaches = lo <= matters if matters < 0 else hi >= matters
        est_matters = est is not None and (est <= matters if matters < 0 else est >= matters)
    else:
        reaches = lo <= -size or hi >= size
        est_matters = est is not None and abs(est) >= size
    moved = not covers_zero and est_matters
    if word == "stable":
        return (f"`stable` is recorded, and the interval {span} reaches a movement that would matter "
                f"({matters:g})") if reaches else ""
    if word == "cannot":
        if not reaches and not lost:
            return (f"`cannot separate` is recorded, and the interval {span} excludes every movement "
                    f"that would matter ({matters:g}): the case is stable, since the row's and the "
                    "baseline's estimates in results.csv do not show a lost effect")
        if moved:
            return (f"`cannot separate` is recorded, and the interval {span} excludes zero around a "
                    f"movement that would matter ({matters:g}): the case is moved")
        return ""
    if covers_zero:
        return f"a movement is recorded, and its interval {span} includes zero"
    if est is not None and not est_matters:
        return f"a movement is recorded, and the estimated movement {est:g} would not matter ({matters:g})"
    if not reaches:
        return f"a movement is recorded, and its interval {span} does not reach what would matter ({matters:g})"
    return ""


def _case_word(text):
    """One recorded case as a CASE_COLUMNS key; "moved" when no direction is
    given, "unclear" when it gives two, None when it is not a case."""
    v = re.sub(r"[\s_-]+", " ", re.sub(r"[*`\"“”]", "", text)).strip().lower()
    if re.match(r"stable\b", v):
        return "stable"
    if re.match(r"(?:cannot|can not|can['’]?t) (?:be )?separated?\b", v):
        return "cannot"
    m = re.match(r"claim (unaltered|narrowed|reversed)\b", v)
    if m:
        return m.group(1)
    if re.match(r"moved\b", v):
        said = v.split("(")[0]
        towards, away = re.search(r"\b(?:towards?|across)\b", said), re.search(r"\baway\b", said)
        if towards and away:
            return "unclear"
        return "towards" if towards else "away" if away else "moved"
    return None


def read_case(notes, lost=False):
    """(word, why, missing) for a manifest row's `notes`. `word` is a key of
    CASE_COLUMNS or MEASUREMENT_COLUMNS, or "moved" for a movement with no
    direction. It is "untested" where no `case:` is written, where it cannot be
    read or its own figures contradict it (`why` says why), and where the
    fields it rests on have no text (`missing` names them). `lost` is passed
    to case_contradiction(). check_manifest.py uses this to silence its
    reminder and to fail a record that contradicts itself."""
    values = [v.strip() for v in CASE_FIELD.findall(notes or "") if v.strip()]
    if not values:
        return "untested", "", ()
    quoted = "`case: " + "; case: ".join(values) + "`"
    # The unfilled template lists every case between bars: that is no answer.
    words = {_case_word(seg) for v in values for seg in v.split("|")
             if _case_word(seg) or "|" not in v}
    if None in words or not words:
        return "untested", f"{quoted} is not one of the cases", ()
    if len(words) > 1 or words == {"unclear"}:
        return "untested", f"{quoted} names more than one case", ()
    word = words.pop()
    needed = ("matters", "change" if word in dict(MEASUREMENT_COLUMNS) else "movement")
    if not all(_field_filled(notes, name) for name in needed):
        return "untested", "", needed
    against = case_contradiction(notes, word, lost)
    if against:
        return "untested", CONTRADICTS + against, ()
    return word, "", ()


def recorded_case(notes, estimate=None, baseline=None, lost=False):
    """read_case(), with the direction of a bare `moved` taken from the two
    estimates; "untested" where they show none."""
    word, why, missing = read_case(notes, lost)
    if word != "moved":
        return word, why, missing
    if estimate is None or not baseline or estimate == baseline:
        return "untested", ("`case: moved` gives no direction, and the row's and the baseline's "
                            "estimates do not show one"), ()
    return ("towards" if estimate * baseline < 0 or abs(estimate) < abs(baseline) else "away"), "", ()


def _build_result_index(rrows):
    """Build exact, delimited-prefix, and unique-only artifact indices over results.csv."""
    by_spec = {}
    by_spec_prefix = {}
    art_rows = {}
    for r in rrows:
        sid = (r.get("spec_id") or "").strip()
        if sid:
            if sid not in by_spec:
                by_spec[sid] = r
            pref = SPEC_SPLIT.split(sid, 1)[0].strip()
            if pref and pref != sid and pref not in by_spec_prefix:
                by_spec_prefix[pref] = r
        art = (r.get("artifact") or "").strip()
        if art:
            art_rows.setdefault(art, []).append(r)
    unique_by_art = {art: rows[0] for art, rows in art_rows.items() if len(rows) == 1}
    return by_spec, by_spec_prefix, unique_by_art


def _match_result(m, idx):
    """Match a manifest row to its results.csv row without falling back across multi-cell artifacts."""
    by_spec, by_spec_prefix, unique_by_art = idx
    rid = (m.get("id") or m.get("check_id") or "").strip()
    if rid in by_spec:
        return by_spec[rid]
    if rid in by_spec_prefix:
        return by_spec_prefix[rid]
    for ap in (m.get("artifact") or "").split(";"):
        ap = ap.strip()
        if ap and ap in unique_by_art:
            return unique_by_art[ap]
    return None


def _f(val):
    s = (val or "").strip()
    if not s or s.lower() in ("na", "n/a", "nan", ".", "-", "—", "–"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _fmt_res(rrow):
    if not rrow:
        return "(no results row)"
    b = _f(rrow.get("estimate"))
    se = _f(rrow.get("std_error"))
    p = _f(rrow.get("p_value"))
    parts = []
    if b is not None:
        parts.append(f"b={b:g}")
    if se is not None:
        parts.append(f"SE={se:g}")
    if p is not None:
        parts.append(f"p={p:g}")
    return ", ".join(parts) if parts else "(unparsed)"


def _sensitivity_section(recs, rrows, all_recs=None):
    """Build Section 3b (sensitivity discipline & perturbation-group summary) if metadata exists."""
    pool = all_recs if all_recs is not None else recs
    if not recs or not pool:
        return []
    cols = set(pool[0].keys())
    if not (cols & set(SENS_COLS)):
        return []

    by_id = {(r.get("id") or r.get("check_id") or "").strip(): r for r in pool}
    ridx = _build_result_index(rrows)

    def match_r(m):
        return _match_result(m, ridx)

    def _units_compat(u1, u2):
        a, b = (u1 or "").strip().lower(), (u2 or "").strip().lower()
        return (not a) or (not b) or a == b

    base_by_fam, base_by_est = {}, {}
    for r in pool:
        st = (r.get("state") or r.get("status") or "").strip().lower()
        val = (r.get("validity") or "").strip().lower()
        if st in NON_ACTIVE_STATES or val in {"invalid", "unvalidated", "not_run"}:
            continue
        if (r.get("variant_class") or "").strip().lower() == "baseline":
            fam = (r.get("family") or "").strip()
            rr = match_r(r)
            if rr:
                b0 = _f(rr.get("published_estimate"))
                if b0 is None:
                    b0 = _f(rr.get("estimate"))
                se0 = _f(rr.get("published_se"))
                if se0 is None:
                    se0 = _f(rr.get("std_error"))
                est = (rr.get("estimand_id") or "").strip()
                unit = (rr.get("scale_unit") or "").strip()
                lo0, hi0 = _f(rr.get("ci_low")), _f(rr.get("ci_high"))
                hw0, ci0 = half_width(se0, lo0, hi0), half_width(None, lo0, hi0)
                if fam and fam not in base_by_fam:
                    base_by_fam[fam] = (b0, se0, est, unit, hw0, ci0, lo0, hi0)
                if est and est not in base_by_est:
                    base_by_est[est] = (b0, se0, unit, hw0, ci0, lo0, hi0)

    def baseline_estimate(m, rr):
        """The baseline a row's estimate is set beside: the published estimate
        on its results row, else the one value its family's active baseline
        rows for the same estimand and unit agree on; None when there is none."""
        b0 = _f(rr.get("published_estimate")) if rr else None
        if b0 is not None or not rr:
            return b0
        found = set()
        for r in pool:
            st = (r.get("state") or r.get("status") or "").strip().lower()
            val = (r.get("validity") or "").strip().lower()
            if st in NON_ACTIVE_STATES or val in {"invalid", "unvalidated", "not_run"}:
                continue
            if ((r.get("variant_class") or "").strip().lower() != "baseline"
                    or (r.get("family") or "").strip() != (m.get("family") or "").strip()):
                continue
            br = match_r(r)
            if not br or any((rr.get(c) or "").strip() and (br.get(c) or "").strip()
                             and (rr.get(c) or "").strip().lower() != (br.get(c) or "").strip().lower()
                             for c in ("estimand_id", "scale_unit")):
                continue
            v = _f(br.get("published_estimate"))
            v = _f(br.get("estimate")) if v is None else v
            if v is not None:
                found.add(v)
        return found.pop() if len(found) == 1 else None

    def row_flags(m, rr, vc):
        fl = []
        if not rr:
            return fl
        b1, se1, p1 = _f(rr.get("estimate")), _f(rr.get("std_error")), _f(rr.get("p_value"))
        lo, hi = _f(rr.get("ci_low")), _f(rr.get("ci_high"))
        b0, se0 = _f(rr.get("published_estimate")), _f(rr.get("published_se"))
        fam = (m.get("family") or "").strip()
        row_est = (rr.get("estimand_id") or "").strip()
        row_unit = (rr.get("scale_unit") or "").strip()
        if (b0 is None or se0 is None) and row_est in base_by_est:
            eb0, ese0, eunit = base_by_est[row_est][:3]
            if _units_compat(row_unit, eunit):
                b0 = b0 if b0 is not None else eb0
                se0 = se0 if se0 is not None else ese0
        if (b0 is None or se0 is None) and fam in base_by_fam:
            fb0, fse0, fest, funit = base_by_fam[fam][:4]
            if (not row_est or not fest or row_est == fest) and _units_compat(row_unit, funit):
                b0 = b0 if b0 is not None else fb0
                se0 = se0 if se0 is not None else fse0
        if (lo is None or hi is None) and b1 is not None and se1 is not None and se1 > 0:
            lo, hi = b1 - 1.96 * se1, b1 + 1.96 * se1
        nonsig = (p1 is not None and p1 > 0.05) or (p1 is None and lo is not None and hi is not None and lo <= 0 <= hi)
        if nonsig and vc in TEST_CLASSES:
            if b0 is not None and lo is not None and hi is not None and lo <= b0 <= hi:
                fl.append(f"CI [{lo:g},{hi:g}] covers b0={b0:g} — the overlap shows nothing in "
                          "either direction: judge the movement on the paired difference, with its own interval")
            if b0 and se0 and b1 is not None and se1 is not None and abs(b1 / b0) >= 0.75 and (se1 / se0) > 1.25:
                fl.append(f"SE inflation ({se1/se0:.2f}x; coef {b1/b0:.2f}x)")
        elif nonsig and vc == "inference" and lo is not None and hi is not None and se0 and se0 > 0:
            w = hi - lo
            if w > 12 * se0 and (not b0 or w > 2.5 * abs(b0)):
                fl.append(f"wide CI ({w:g} = {w/se0:.1f}x SE0)")
        parents = [x.strip() for x in (m.get("stacked_from") or "").split(";")
                   if x.strip() and x.strip().lower() != "na"]
        if vc == "subsample" and any(
            pid in by_id and (by_id[pid].get("variant_class") or "").strip().lower() == "subsample"
            for pid in parents
        ):
            fl.append("nested subsample")
        return fl

    def baseline_interval(m, rr):
        """(estimate, half-width, ci_low, ci_high) of the baseline a row's
        estimate is set beside: matched by estimand/unit first, then family."""
        b0, se0 = (_f(rr.get("published_estimate")), _f(rr.get("published_se"))) if rr else (None, None)
        hw0, ci0, lo0, hi0 = half_width(se0), None, None, None
        fam = (m.get("family") or "").strip()
        row_est = (rr.get("estimand_id") or "").strip() if rr else ""
        row_unit = (rr.get("scale_unit") or "").strip() if rr else ""
        if row_est and row_est in base_by_est:
            eb0, ese0, eunit, ehw0, eci0, elo0, ehi0 = base_by_est[row_est]
            if _units_compat(row_unit, eunit):
                ci0, lo0, hi0 = eci0, elo0, ehi0
                if b0 is None or se0 is None:
                    b0 = eb0 if b0 is None else b0
                    se0, hw0 = (ese0, ehw0) if se0 is None else (se0, hw0)
        if fam in base_by_fam:
            fb0, fse0, fest, funit, fhw0, fci0, flo0, fhi0 = base_by_fam[fam]
            if (not row_est or not fest or row_est == fest) and _units_compat(row_unit, funit):
                if ci0 is None:
                    ci0, lo0, hi0 = fci0, flo0, fhi0
                if b0 is None or se0 is None:
                    b0 = fb0 if b0 is None else b0
                    se0, hw0 = (fse0, fhw0) if se0 is None else (se0, hw0)
        return b0, (hw0 if ci0 is None else ci0), lo0, hi0

    def lost(m, rr):
        """Whether the row's and the baseline's estimates show a lost effect."""
        if not rr:
            return False
        b0, hw0, lo0, hi0 = baseline_interval(m, rr)
        return effect_lost(m.get("notes"), _f(rr.get("estimate")), b0, hw0, lo0, hi0)

    def case_of(m):
        rr = match_r(m)
        return recorded_case(m.get("notes"), _f(rr.get("estimate")) if rr else None, baseline_estimate(m, rr),
                             lost(m, rr))

    def case_flags(m, rr, vc, case):
        """Flags read from the recorded case: a `stable` row on which the
        estimates show a lost effect, and a stack recorded as moved whose
        parents are all recorded stable."""
        fl = []
        if case == "stable" and lost(m, rr):
            b0, hw, _, _ = baseline_interval(m, rr)
            fl.append(f"recorded stable, but the effect is lost: more than a quarter of the baseline "
                      f"(b0={b0:g}) is gone, and what remains (b={_f(rr.get('estimate')):g}) is smaller than "
                      f"the half-width of the baseline's interval ({hw:g}). The case is `cannot separate`, "
                      "unless the claim does not need the estimate to differ from zero")
        parents = [x.strip() for x in (m.get("stacked_from") or "").split(";")
                   if x.strip() and x.strip().lower() != "na"]
        if vc == "stacked" and parents and case in ("towards", "away"):
            if all(pid in by_id and case_of(by_id[pid])[0] == "stable" for pid in parents):
                fl.append("only the stack moved (each parent is recorded stable): no component is enough "
                          "alone; is each one defensible?")
        return fl

    labels = dict(CASE_COLUMNS + MEASUREMENT_COLUMNS)
    sens_rows = []
    sens_unread = []            # ungrouped rows whose record could not be read, and why
    pg_map = {}
    pg_seen = set()
    for r in recs:
        rid = (r.get("id") or r.get("check_id") or "").strip()
        vc = (r.get("variant_class") or "").strip().lower()
        role = (r.get("row_role") or "").strip().lower()
        pg = (r.get("perturbation_group") or "").strip()
        if pg.lower() == "na":
            pg = ""
        rr = match_r(r)
        if pg and vc != "baseline":
            pg_seen.add(pg)
        if (r.get("state") or r.get("status") or "").strip().lower() in NON_ACTIVE_STATES:
            continue
        fl = row_flags(r, rr, vc)
        is_sens = (
            vc in TEST_CLASSES
            or bool(fl)
            or bool((r.get("stacked_from") or "").strip() and (r.get("stacked_from") or "").strip().lower() != "na")
        )
        if not is_sens:
            continue
        # The case recorded for the row's movement. A row in no perturbation
        # group is counted nowhere else, so its record is shown here.
        case_cell = matters_cell = movement_cell = "—"
        if vc in TEST_CLASSES:
            case, why, missing = case_of(r)
            case_cell = "not tested" if case == "untested" else labels[case]
            if not pg and (why or missing):
                sens_unread.append(f"{rid}: " + (why or "case recorded without " + " or ".join(
                    f"`{name}:`" for name in missing)))
            fl += case_flags(r, rr, vc, case)
            matters_cell = _field_text(r.get("notes"), "matters") or "—"
            change = _field_text(r.get("notes"), "change")
            movement_cell = (_field_text(r.get("notes"), "movement")
                             or (f"change: {change}" if change else "—"))
        parents = [x.strip() for x in (r.get("stacked_from") or "").split(";")
                   if x.strip() and x.strip().lower() != "na"]

        def parent_cell(pid):
            if pid not in by_id:
                return f"{pid} (MISSING)"
            pcase = case_of(by_id[pid])[0]
            return (f"{pid} ({_fmt_res(match_r(by_id[pid]))}; case: "
                    + ("not tested" if pcase == "untested" else labels[pcase]) + ")")

        parent_str = "; ".join(parent_cell(pid) for pid in parents) if parents else "—"
        sens_rows.append((
            rid,
            (r.get("family") or "").strip(),
            vc or "—",
            role or "—",
            (r.get("causal_timing") or "").strip() or "—",
            pg or "—",
            _fmt_res(rr),
            matters_cell,
            movement_cell,
            case_cell,
            parent_str,
            "; ".join(fl) if fl else "—",
        ))
    # Populate full perturbation-group denominators from pool for every group touched
    for r in pool:
        rid = (r.get("id") or r.get("check_id") or "").strip()
        vc = (r.get("variant_class") or "").strip().lower()
        pg = (r.get("perturbation_group") or "").strip()
        if pg.lower() == "na":
            pg = ""
        if pg and pg in pg_seen and vc != "baseline":
            pg_map.setdefault(pg, []).append((rid, r, match_r(r)))

    if not sens_rows and not pg_map:
        return []
    out = ["### 3b. Sensitivity discipline and perturbation groups", ""]
    if sens_rows:
        hdr = ("id", "family", "variant_class", "row_role", "causal_timing", "perturbation_group",
               "result", "matters", "movement", "case", "stacked_from parents", "flags")
        out += ["| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
        for row_t in sens_rows:
            out.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in row_t) + " |")
        out += ["", "`matters`, `movement` (for a measurement, `change:`) and `case` are the movement test "
                "as the manifest row's `notes` record it; \"not tested\" means that no complete record is "
                "there (`matters:`, `movement:` or `change:`, and `case:`) or that the record contradicts "
                "itself, whatever the row's own significance. Check each case against its figures, and "
                "each `row_role` against what the row tests: a `rebuttal` row bears on no grade, so a "
                "perturbation of the estimate the claim needs must not carry that label."]
        if sens_unread:
            out += ["", "Shown as not tested because the record could not be read: "
                    + "; ".join(sens_unread).replace("\n", " ") + "."]
        out.append("")

    if pg_map:
        members, unread, retired, counts = [], [], [], []
        incomplete = {}             # the fields a case rests on -> rows that lack one
        for pg, items in sorted(pg_map.items()):
            by_case = {k: [] for k in labels}
            for rid, m, rr in items:
                state = (m.get("state") or m.get("status") or "").strip()
                if state.lower() in NON_ACTIVE_STATES:
                    retired.append(f"{rid} ({pg}; {state.lower()})")
                    continue
                case, why, missing = case_of(m)
                by_case[case].append(f"{rid} ({_fmt_res(rr)}"
                                     + (f"; state {state}" if state and state.lower() != "done" else "") + ")")
                if why:
                    unread.append(f"{rid}: {why}")
                if missing:
                    incomplete.setdefault(missing, []).append(rid)
            counts.append((pg, {k: len(v) for k, v in by_case.items()}))
            members.append(f"- {pg}: " + ("; ".join(f"{labels[k]}: {', '.join(v)}"
                                                    for k, v in by_case.items() if v) or "no row counted"))
        measured = {k for k, _ in MEASUREMENT_COLUMNS}
        shown = [k for k in labels if k not in measured or any(c[j] for _, c in counts for j in measured)]
        out += ["#### Perturbation groups, by the recorded case of each row's movement", "",
                "| perturbation_group | total (m) | " + " | ".join(labels[k] for k in shown) + " |",
                "|" + "---|" * (len(shown) + 2)]
        out += ["| " + pg.replace("|", "\\|") + f" | {sum(c.values())} | "
                + " | ".join(str(c[k]) for k in shown) + " |" for pg, c in counts]
        for needed, ids in sorted(incomplete.items(), reverse=True):
            out += ["", "Counted as movement not tested: case recorded without "
                    + " or ".join(f"`{name}:`" for name in needed) + ": " + ", ".join(ids) + "."]
        if retired:
            out += ["", "Left out of these counts because the manifest marks them superseded or withdrawn: "
                    + ", ".join(retired) + "."]
        out += ["", "Rows by case, as the manifest's `notes` record it (`case:`); a row with none counts as "
                "movement not tested:", ""] + members
        if unread:
            out += ["", "Counted as not tested because the recorded case could not be read: "
                    + "; ".join(unread).replace("\n", " ") + "."]
        out.append("")
    return out


def section_body(text, heading_re):
    """Return the trimmed body of the first level-2 section matching heading_re."""
    lines = text.splitlines()
    buf, inside = [], False
    for line in lines:
        if line.startswith("## "):
            if inside:
                break
            if re.match(heading_re, line, re.I):
                inside = True
                continue
        elif inside:
            buf.append(line)
    return "\n".join(buf).strip()


def findings(path, everywhere=False, claim_ids=(), id_head=FINDING_ID_HEAD):
    """(line, heading, [field lines], outside) for each ### block under ## Findings.

    When a report uses a heading other than literal `## Findings` (such as
    `## What the checks found`), fall back to `### ` blocks under alternate
    finding/result headings or ID/field-tagged `### ` blocks outside boilerplate.

    With `everywhere` (stage and module reports), a `### <ID>` block in any
    other section is returned too. `outside` is then the heading of the section
    it sits in, and None for a block that is where it belongs. A heading that
    opens with one of `claim_ids` and has no field line is not a finding.
    `id_head` says which headings count as a finding's ID; with a narrower one
    than the default (the chain map's), nothing else outside a findings section
    is picked up.
    """
    raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    has_findings_h2 = any(FINDINGS_H2.match(line) for line in raw_lines)
    out, cur, h2 = [], None, ""
    at_home, fallback = False, False
    for n, line in enumerate(raw_lines, 1):
        if line.startswith("## "):
            h2, cur = line.strip(), None
            if has_findings_h2:
                at_home, fallback = bool(FINDINGS_H2.match(line)), False
            else:
                at_home = bool(ALT_FINDINGS_H2.match(line)) and not BOILERPLATE_H2.match(line)
                fallback = not at_home and not BOILERPLATE_H2.match(line)
        elif line.startswith("### "):
            head, cur = line[4:].strip(), None
            idm = id_head.match(head)
            if at_home or (fallback and id_head is FINDING_ID_HEAD) or (everywhere and idm):
                outside = (h2 or "no section") if everywhere and not at_home else None
                cur = (n, head, [], outside)
                # keep only once the block shows itself a finding: always in a
                # Findings section, elsewhere by an ID or a field line
                claim = bool(idm) and idm.group(1).rstrip(".-_") in claim_ids
                out.append((cur, at_home or (bool(idm) and not (everywhere and claim))))
        elif cur and FIELD.match(line):
            cur[2].append(line.strip())
    return [block for block, keep in out if keep or block[2]]


def chain_findings(path):
    """The chain map's findings: every `### ` block under its Findings section,
    and elsewhere the `### CH<n>` blocks alone, since the alignment section may
    head its joints `### J1`."""
    return findings(path, everywhere=True, id_head=CHAIN_ID_HEAD)


def outside_note(rel, n, head, h2):
    fid = FINDING_ID_HEAD.match(head)
    return f"{fid.group(1).rstrip('.') if fid else head} ({rel}:{n}, under `{h2}`)"


def outside_line(notes, where):
    """The line that names the findings included from outside a Findings section."""
    return f"Note: included above, though outside a Findings section of the {where}: " + "; ".join(notes) + "."


def _id_regex(token):
    return re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(token) + r"(?![A-Za-z0-9_-])", re.I)


def _extract_tokens(text, candidates):
    return {c for c in candidates if _id_regex(c).search(text)}


def _row_paths(r):
    """The artefact paths a manifest row names (artifact, script, log columns)."""
    out = []
    for c in PATH_COLS:
        for ap in (r.get(c) or "").split(";"):
            ap = ap.strip()
            if ap and ap.lower() not in ("na", "n/a"):
                out.append(ap)
    return out


def _path_regex(path):
    """The path as cited: whole, not as the tail of a longer name or the head
    of a longer path (`a.log` is not `data.log`, `a.log.bak` or `a.log/x`)."""
    return re.compile(r"(?<![\w.-])" + re.escape(path) + r"(?![\w-]|/\w|\.\w)")


def _cited_ids(recs, cited_text):
    """IDs of the manifest rows whose ID or artefact path appears in cited_text
    (the ledger's evidence field and the findings' evidence lines)."""
    out = set()
    for r in recs:
        if (r.get("state") or r.get("status") or "").strip().lower() in NON_ACTIVE_STATES:
            continue
        rid = (r.get("id") or r.get("check_id") or "").strip()
        if not rid:
            continue
        if _id_regex(rid).search(cited_text) or any(
                _path_regex(ap).search(cited_text) for ap in _row_paths(r)):
            out.add(rid)
    return out


def _is_review_built(r, ridx, cited_manifest_ids, has_class_col=False):
    """True for a calculation the review built: any active row that is cited
    (by ID or artefact path) in the ledger's evidence or a finding's evidence,
    is a variant (variant_of, patch, moments), is unvalidated, is a chain
    check, or has a variant_class other than `baseline`. A row with a blank
    variant_class is one too, unless its results row carries a published
    estimate (a reproduction of a printed cell) or, in an old manifest with no
    variant_class column, it is a `rebuttal` row that nothing cites."""
    st = (r.get("state") or r.get("status") or "").strip().lower()
    if st in NON_ACTIVE_STATES:
        return False
    rid = (r.get("id") or r.get("check_id") or "").strip()
    if rid and rid in cited_manifest_ids:
        return True
    if any((r.get(c) or "").strip() and (r.get(c) or "").strip().lower() not in ("na", "none", "-")
           for c in ("variant_of", "patch", "moments")):
        return True
    if (r.get("validity") or "").strip().lower() == "unvalidated":
        return True
    if (r.get("family") or "").strip().lower().startswith("chain"):
        return True
    role = (r.get("row_role") or "").strip().lower()
    vc = (r.get("variant_class") or "").strip().lower()
    if vc:
        return vc != "baseline"
    rr = _match_result(r, ridx)
    if rr and (rr.get("published_estimate") or "").strip():
        return False
    return role == "verdict-bearing" or has_class_col


def _with_answer(fields):
    """A report finding's field lines, with a note where no `paper's answer:`
    line was written, so its absence is seen and not inferred."""
    return fields if any(ANSWER_FIELD.match(f) for f in fields) else fields + [NO_ANSWER]


def default_out(claim_ids):
    """Where the packet goes when --out is not given: the one default file for
    an unsplit run; for --rows, a file named for the rows, so that the packets
    of a split challenge cannot overwrite one another."""
    if not claim_ids:
        return DEFAULT_OUT
    joined = "_".join(claim_ids)
    if len(joined) <= 60 and all(re.fullmatch(r"[A-Za-z0-9.-]+", c) for c in claim_ids):
        slug = joined
    else:
        def safe(c):
            return re.sub(r"[^A-Za-z0-9.-]+", "-", c).strip("-") or "row"
        digest = hashlib.sha1("\n".join(claim_ids).encode("utf-8")).hexdigest()[:8]
        slug = f"{safe(claim_ids[0])}_to_{safe(claim_ids[-1])}_{len(claim_ids)}rows_{digest}"
    stem, ext = DEFAULT_OUT.rsplit(".", 1)
    return f"{stem}-{slug}.{ext}"


def _manifest_table(recs):
    cols = ("id", "family", "spec", "variant_of", "artifact", "patch", "moments", "state", "validity")
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in recs:
        out.append("| " + " | ".join((r.get(c) or "").replace("|", "\\|").replace("\n", " ")
                                     for c in cols) + " |")
    return out


def findings_packet(root, a, rows):
    """--findings / --module: the packet for named findings alone (see the
    module docstring). `rows` is the claim ledger as read, header first."""
    hdr_low = [h.strip().lower() for h in rows[0]]
    claim_rows = [r for r in rows[1:] if r and r[0].strip()]
    all_claim_set = {r[0].strip() for r in claim_rows}
    want = list(dict.fromkeys(x.strip() for x in a.findings.split(",") if x.strip()))
    want_set = set(want)
    module = a.module.strip()
    module_rel = f"{MODULE_DIR}/{module}-REPORT.md" if module else ""
    if module:
        mp = root / module_rel
        if not mp.is_file():
            sys.exit(f"FAIL: {module_rel} missing — `--module` takes the name of a module report")
        if NA_STUB.search(mp.read_text(encoding="utf-8", errors="replace")):
            sys.exit(f"FAIL: {module_rel} is a NOT_APPLICABLE stub — the module did not fire, "
                     "and there is nothing of it to challenge")

    blocks, found = [], set()       # (rel, line, heading, field lines, section it strays in)

    def take(rel, fs):
        for n, head, fields, outside in fs:
            idm = FINDING_ID_HEAD.match(head)
            fid = idm.group(1).rstrip(".-_") if idm else ""
            if rel == module_rel or fid in want_set:
                blocks.append((rel, n, head, fields, outside, fid))
                found.add(fid)

    for p in [root / r for r in STAGE_REPORTS] + sorted((root / MODULE_DIR).glob("*-REPORT.md")):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and (rel == module_rel
                            or not NA_STUB.search(p.read_text(encoding="utf-8", errors="replace"))):
            take(rel, findings(p, everywhere=True, claim_ids=all_claim_set))
    cm = root / CHAIN_MAP
    if cm.is_file() and not NA_STUB.search(cm.read_text(encoding="utf-8", errors="replace")):
        take(CHAIN_MAP, chain_findings(cm))
    syn = root / "SYNTHESIS.md"
    if syn.is_file():
        take("SYNTHESIS.md", findings(syn, everywhere=True, claim_ids=all_claim_set))
    if module and not any(b[0] == module_rel for b in blocks):
        sys.exit(f"FAIL: {module_rel} has no `### ` finding to challenge")

    recs, rrows = [], []
    if (root / MANIFEST).is_file():
        with (root / MANIFEST).open(encoding="utf-8", newline="") as fh:
            recs = list(csv.DictReader(fh))
    if (root / RESULTS).is_file():
        with (root / RESULTS).open(encoding="utf-8", newline="") as fh:
            rrows = list(csv.DictReader(fh))

    def rid_of(r):
        return (r.get("id") or r.get("check_id") or "").strip()

    by_id = {rid_of(r): r for r in recs if rid_of(r)}
    absent = [x for x in want if x not in found and x not in by_id]
    if absent:
        sys.exit("FAIL: no finding in the reports, the chain map or SYNTHESIS.md, and no row of "
                 f"{MANIFEST}, is headed {', '.join(absent)}")
    named = {x for x in want if x in by_id}
    cited = _cited_ids(recs, "\n".join(f for b in blocks for f in b[3] if f.lower().startswith("evidence")))
    keep_ids = named | {rid for rid in cited
                        if (by_id[rid].get("state") or by_id[rid].get("status") or "").strip().lower()
                        not in NON_ACTIVE_STATES}
    for rid in sorted(keep_ids):    # parents, so that Section 3b can show them
        keep_ids |= {pid.strip() for pid in (by_id[rid].get("stacked_from") or "").split(";")
                     if pid.strip() in by_id}
    keep = [r for r in recs if rid_of(r) in keep_ids]

    # The claim rows under test: those a finding bears on or is cited by, and
    # those that cite a calculation named outright.
    bears = _extract_tokens(" ".join(f for b in blocks for f in b[3] if f.lower().startswith("bears on")),
                            all_claim_set)
    fids = {b[5] for b in blocks if b[5]}

    def cites(r):
        text = " ".join(r)
        return (any(_id_regex(x).search(text) for x in fids | named)
                or any(_path_regex(ap).search(text) for x in named for ap in _row_paths(by_id[x])))

    sel_rows = [r for r in claim_rows if r[0].strip() in bears or cites(r)]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(rows[0])
    w.writerows(sel_rows)

    asked = ([f"module {module}"] if module else []) + ([f"ids {', '.join(want)}"] if want else [])
    parts = ["# Evidence under test", "",
             "Built by `build_challenge_packet.py` from the files on disk, for " + " and ".join(asked)
             + " alone: the findings named, the claim rows they bear on, and the calculations they cite. "
             "It is not the whole evidence under test. Full findings are in the files named; open them.",
             "", f"## 1. Claim-ledger rows these findings bear on, verbatim ({a.ledger})", "",
             "```csv", buf.getvalue().rstrip("\n"), "```", ""]
    if not sel_rows:
        parts += ["(no claim row is named on a `bears on:` line of these findings, and none cites them)", ""]
    elif "kind" in hdr_low:
        k_idx = hdr_low.index("kind")
        parts += ["Kind of each claim, as the ledger records it:", ""]
        parts += [f"- {r[0].strip()} — kind: "
                  + ((" ".join(r[k_idx].split()) if k_idx < len(r) else "") or "(none recorded)")
                  for r in sel_rows] + [""]
    else:
        parts += ["The ledger records no kind of claim (it has no `kind` column).", ""]

    parts += ["## 2. The findings", ""]
    strays = []
    for rel in dict.fromkeys(b[0] for b in blocks):
        parts += [f"### {rel}", ""]
        for brel, n, head, fields, outside, _ in blocks:
            if brel != rel:
                continue
            parts.append(f"- {rel}:{n} — {head}")
            parts.extend(f"  - {f}" for f in _with_answer(fields))
            if outside:
                strays.append(outside_note(rel, n, head, outside))
        parts.append("")
    if not blocks:
        parts += ["(none: the ids name calculations only)", ""]
    if strays:
        parts += [outside_line(strays, "files"), ""]

    parts += ["## 3. Calculations the review built itself", ""]
    parts += _manifest_table(keep) if keep else [
        "(none named, and none cited on these findings' `evidence:` lines)"]
    parts.append("")
    parts += _sensitivity_section(keep, rrows, all_recs=recs)

    out_rel = a.out or default_out(([module] if module else []) + want)
    out = root / out_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {out_rel}: {len(sel_rows)} ledger rows, {len(blocks)} findings, "
          f"{len(keep)} review-built calculations")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default=None,
                    help=f"packet path, relative to --root (default {DEFAULT_OUT}; with --rows, "
                         "--findings, or --module, a file of its own named for them)")
    ap.add_argument("--ledger", default="analysis/claims/claim-ledger.csv")
    ap.add_argument("--rows", default="",
                    help="comma-separated claim ids for one challenge group")
    ap.add_argument("--no-unassigned", action="store_true",
                    help="when --rows partitions the packet, omit findings/calculations "
                         "not linked to any claim row")
    ap.add_argument("--findings", default="",
                    help="comma-separated ids for a packet of named findings alone: findings as headed "
                         "in a stage or module report, the chain map or SYNTHESIS.md, and "
                         "battery-manifest rows that no finding cites yet")
    ap.add_argument("--module", default="",
                    help="a packet of one module's findings alone, by the name of its report "
                         "(analysis/code-and-data/<name>-REPORT.md)")
    a = ap.parse_args()
    by_finding = bool(a.findings.strip() or a.module.strip())
    if by_finding and (a.rows.strip() or a.no_unassigned):
        sys.exit("FAIL: --findings and --module select by finding, --rows and --no-unassigned by claim "
                 "row: give one or the other")
    root = Path(a.root)
    ledger = root / a.ledger
    if not ledger.is_file():
        sys.exit(f"FAIL: {a.ledger} missing — the claims stage writes it "
                 "before the challenge")
    text = ledger.read_text(encoding="utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    if len(rows) < 2:
        sys.exit(f"FAIL: {a.ledger} has no rows to challenge")
    if by_finding:
        return findings_packet(root, a, rows)
    hdr_low = [h.strip().lower() for h in rows[0]]
    ev_idx = hdr_low.index("evidence") if "evidence" in hdr_low else None
    all_claim_ids = [r[0].strip() for r in rows[1:] if r and r[0].strip()]
    all_claim_set = set(all_claim_ids)
    want = [r.strip() for r in a.rows.split(",") if r.strip()]
    want_set = set(want)
    if want:
        absent = [r for r in want if r not in all_claim_set]
        if absent:
            sys.exit(f"FAIL: rows not in {a.ledger}: {', '.join(absent)}")
    out_rel = a.out or default_out(list(dict.fromkeys(c for c in all_claim_ids if c in want_set)))
    if want:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(rows[0])
        sel_rows = []
        other_rows = []
        for r in rows[1:]:
            if not r:
                continue
            if r[0].strip() in want_set:
                w.writerow(r)
                sel_rows.append(r)
            else:
                other_rows.append(r)
        ledger_block = buf.getvalue()
    else:
        sel_rows = [r for r in rows[1:] if r]
        other_rows = []
        ledger_block = text if text.endswith("\n") else text + "\n"

    sel_text = "\n".join(" ".join(r) for r in sel_rows)
    other_text = "\n".join(" ".join(r) for r in other_rows)
    all_ev_text = "\n".join(
        (r[ev_idx] if ev_idx is not None and ev_idx < len(r) else " ".join(r))
        for r in sel_rows + other_rows
    )

    parts = ["# Evidence under test",
             "",
             "Built by `build_challenge_packet.py` from the files on disk. "
             "Full findings are in the reports named; open them.",
             "",
             f"## 1. Claim-ledger rows, verbatim ({a.ledger})"
             + (f" — rows {', '.join(want)}" if want else ""),
             "", "```csv", ledger_block.rstrip("\n"), "```", ""]
    if "kind" in hdr_low:
        k_idx = hdr_low.index("kind")
        parts += ["Kind of each claim, as the ledger records it:", ""]
        for r in sel_rows:
            kind = " ".join(r[k_idx].split()) if k_idx < len(r) else ""
            parts.append(f"- {r[0].strip()} — kind: {kind or '(none recorded)'}")
    else:
        parts.append("The ledger records no kind of claim (it has no `kind` column).")
    parts += ["", "## 2. Findings in the stage and module reports", ""]
    reports = [root / p for p in STAGE_REPORTS]
    reports += sorted((root / MODULE_DIR).glob("*-REPORT.md"))
    nfind = 0
    owned_finding_blobs = []
    other_finding_blobs = []
    unassigned_findings = []
    outside_notes = []          # findings of this packet that sit outside a Findings section

    def add_finding(rel, n, head, fields, outside):
        parts.append(f"- {rel}:{n} — {head}")
        parts.extend(f"  - {f}" for f in _with_answer(fields))
        if outside:
            outside_notes.append(outside_note(rel, n, head, outside))

    finding_evidence = []       # every finding's evidence lines, whichever group owns it
    for p in reports:
        rel = p.relative_to(root).as_posix()
        if not p.is_file():
            parts += [f"### {rel}", "", "(missing)", ""]
            continue
        if NA_STUB.search(p.read_text(encoding="utf-8", errors="replace")):
            continue
        fs = findings(p, everywhere=True, claim_ids=all_claim_set)
        finding_evidence += [f for _, _, fields, _ in fs for f in fields
                             if f.lower().startswith("evidence")]
        if not want:
            parts += [f"### {rel}", ""]
            if not fs:
                parts += ["(no `### ` finding in this report)", ""]
                continue
            for block in fs:
                add_finding(rel, *block)
                nfind += 1
            parts.append("")
            continue
        kept_fs = []
        for block in fs:
            n, head, fields, _ = block
            bears_txt = " ".join(f for f in fields if f.lower().startswith("bears on"))
            bears_ids = _extract_tokens(bears_txt, all_claim_set)
            fid_m = FINDING_ID_HEAD.match(head)
            fid = fid_m.group(1).rstrip(".-_") if fid_m else ""
            in_sel = bool(bears_ids & want_set) or (
                bool(fid) and bool(_id_regex(fid).search(sel_text))
            )
            in_other = bool(bears_ids - want_set) or (
                bool(fid) and bool(_id_regex(fid).search(other_text))
            )
            blob = head + "\n" + "\n".join(fields)
            if in_sel:
                kept_fs.append(block)
                owned_finding_blobs.append(blob)
            elif in_other:
                other_finding_blobs.append(blob)
            else:
                unassigned_findings.append((rel, *block))
        if kept_fs:
            parts += [f"### {rel}", ""]
            for block in kept_fs:
                add_finding(rel, *block)
                nfind += 1
            parts.append("")

    if want and unassigned_findings and not a.no_unassigned:
        parts += [
            "### Unassigned findings (not linked to any claim row; assign one group to own)",
            "",
        ]
        for block in unassigned_findings:
            add_finding(*block)
            nfind += 1
        parts.append("")

    if outside_notes:
        parts += [outside_line(outside_notes, "report"), ""]

    parts += ["## 3. Calculations the review built itself", ""]
    man = root / MANIFEST
    res_p = root / RESULTS
    rrows = []
    if res_p.is_file():
        with res_p.open(encoding="utf-8", newline="") as fh:
            rrows = list(csv.DictReader(fh))
    ridx = _build_result_index(rrows)
    nbuilt = 0
    recs = []
    sens_recs = []
    if man.is_file():
        with man.open(encoding="utf-8", newline="") as fh:
            recs = list(csv.DictReader(fh))
        cm_p = root / CHAIN_MAP
        if cm_p.is_file() and not NA_STUB.search(cm_p.read_text(encoding="utf-8", errors="replace")):
            finding_evidence += [f for _, _, fields, _ in chain_findings(cm_p) for f in fields
                                 if f.lower().startswith("evidence")]
        # Cited anywhere in the ledger or the findings, not only in this
        # group's rows: the partition below then gives each row to its group.
        cited_text = "\n".join([all_ev_text] + finding_evidence)
        cited_mids = _cited_ids(recs, cited_text)
        has_class_col = bool(recs) and "variant_class" in recs[0]
        all_keep = [r for r in recs if _is_review_built(r, ridx, cited_mids, has_class_col)]
        if want:
            owned_blob = sel_text + "\n" + "\n".join(owned_finding_blobs)
            other_blob = other_text + "\n" + "\n".join(other_finding_blobs)
            keep, unassigned_calc = [], []
            by_id_all = {(r.get("id") or r.get("check_id") or "").strip(): r for r in recs}

            def _row_matches_blob(r, blob):
                rid = (r.get("id") or r.get("check_id") or "").strip()
                if rid and _id_regex(rid).search(blob):
                    return True
                return any(ap in blob for ap in _row_paths(r))

            owned_fams = set()
            other_fams = set()
            for r in all_keep:
                fam = (r.get("family") or "").strip()
                if _row_matches_blob(r, owned_blob):
                    if fam:
                        owned_fams.add(fam)
                elif _row_matches_blob(r, other_blob):
                    if fam:
                        other_fams.add(fam)
            for r in all_keep:
                fam = (r.get("family") or "").strip()
                direct_own = _row_matches_blob(r, owned_blob)
                direct_oth = _row_matches_blob(r, other_blob)
                if direct_own:
                    keep.append(r)
                elif direct_oth:
                    continue
                elif fam and fam in owned_fams:
                    keep.append(r)
                elif fam and fam in other_fams:
                    continue
                else:
                    unassigned_calc.append(r)
            # Pull in stacked_from parents so Section 3b parent summaries stay complete
            keep_ids = {(r.get("id") or r.get("check_id") or "").strip() for r in keep}
            for r in list(keep):
                for pid in (r.get("stacked_from") or "").split(";"):
                    pid = pid.strip()
                    if pid and pid in by_id_all and pid not in keep_ids:
                        keep.append(by_id_all[pid])
                        keep_ids.add(pid)
            sens_recs = keep + ([] if a.no_unassigned else unassigned_calc)
        else:
            keep = all_keep
            unassigned_calc = []
            sens_recs = recs
        cols = ("id", "family", "spec", "variant_of", "artifact", "patch",
                "moments", "state", "validity")
        if keep:
            parts += ["| " + " | ".join(cols) + " |",
                      "|" + "---|" * len(cols)]
            for r in keep:
                cells = [(r.get(c) or "").replace("|", "\\|").replace("\n", " ")
                         for c in cols]
                parts.append("| " + " | ".join(cells) + " |")
            nbuilt = len(keep)
        elif not unassigned_calc or a.no_unassigned:
            parts.append("(none in the battery manifest)")
        if want and unassigned_calc and not a.no_unassigned:
            parts += ["", "#### Unassigned review-built calculations (not linked to any claim row)", ""]
            parts += ["| " + " | ".join(cols) + " |",
                      "|" + "---|" * len(cols)]
            for r in unassigned_calc:
                cells = [(r.get(c) or "").replace("|", "\\|").replace("\n", " ")
                         for c in cols]
                parts.append("| " + " | ".join(cells) + " |")
            nbuilt += len(unassigned_calc)
    else:
        parts.append(f"({MANIFEST} missing)")
    parts.append("")
    parts += _sensitivity_section(sens_recs, rrows, all_recs=recs)

    parts += [f"## 4. Chain map ({CHAIN_MAP})", ""]
    nchain = 0
    cm = root / CHAIN_MAP
    if not cm.is_file():
        parts += ["(missing)", ""]
    else:
        cm_text = cm.read_text(encoding="utf-8", errors="replace")
        na_m = NA_STUB.search(cm_text)
        if na_m:
            line = cm_text.splitlines()[cm_text[:na_m.start()].count("\n")].strip()
            parts += [f"(not applicable: {line})", ""]
        else:
            cfs = chain_findings(cm)
            if cfs:
                parts += ["### Chain findings", ""]
                for n, head, fields, _ in cfs:
                    parts.append(f"- {CHAIN_MAP}:{n} — {head}")
                    parts += [f"  - {f}" for f in _with_answer(fields)]
                    nfind += 1
                    nchain += 1
                parts.append("")
                strays = [outside_note(CHAIN_MAP, n, head, h2) for n, head, _, h2 in cfs if h2]
                if strays:
                    parts += [outside_line(strays, "chain map"), ""]
            else:
                parts += ["### Chain findings", "",
                          "(no `### ` finding under a Findings section, and no `### CH<n>` block elsewhere)", ""]
            assess = section_body(cm_text, r"##\s+joined-up(?:\s+chain)?\s+assessment\b")
            parts += ["### Joined-up chain assessment (verbatim)", "",
                      assess or "(section missing)", ""]
            parts += [f"Open `{CHAIN_MAP}` for the full causal chain and joint-by-joint table.", ""]

    out = root / out_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    nrows = len(want) if want else sum(1 for r in rows[1:] if r)
    cm_note = f" ({nchain} chain-map findings)" if nchain else ""
    print(f"wrote {out_rel}: {nrows} ledger rows, {nfind} findings, "
          f"{nbuilt} review-built calculations{cm_note}")


if __name__ == "__main__":
    main()
