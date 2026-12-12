#!/usr/bin/env python3
"""check_manifest.py — assert the battery manifest's claims are checkable facts.

Run from the job root (the review folder) before COMPLETE is reported, and by
audit-review's gate walk. A manifest row's `state` is a claim this script can
check; prose scope is not coverage.

Checks (FAIL = exit 1):

0. Schema. The manifest has at least one data row; carries the columns
   `id, family, hypothesis, spec, artifact, seed, state, validity,
   row_role`; every row fills `id, family, hypothesis, spec, state,
   validity, row_role` (`artifact`/`seed` may read `NA` for unrun or
   deterministic checks, never blank); and `state` ∈ {done, NONREPRODUCED,
   PROXY, BLOCKED, NOT_RUN, NOT_APPLICABLE}, `validity` ∈ {clean,
   unvalidated, invalid}, `row_role` ∈ {verdict-bearing, rebuttal}.
   Legacy aliases (state `executed`/`not_computable`/`queued`, columns
   `check_id`/`status`) are accepted with a WARN. results.csv must exist.
1. Every row in an artifact-bearing state (`done`, `NONREPRODUCED`, `PROXY`)
   names an `artifact` that resolves to an existing, non-empty file under
   the job tree — `NA` is no artifact. A missing `seed` column WARNs (legacy
   manifests); a blank seed in a present column FAILs.
2. Every artifact-bearing row has a `results.csv` row — matched by artifact
   path or by manifest ID → results `spec_id`.
3. Consumer coverage is bidirectional. Forward: every consumer enumerated on
   a shared-object construction-ledger item (a `consumers: F1, F2` line under
   the item's heading, bare or as a `-`/`*`/`+` list item, indented or not) maps to a manifest row carrying `ledger_item: <item>`
   and `consumer: <family>` — or an explicit NOT_RUN/BLOCKED row on
   that consumer. Reverse: every manifest row's `ledger_item` resolves to a
   ledger item whose `consumers:` set contains that row's `consumer` — an
   item with no `consumers:` line FAILs every row referencing it, so a shared
   object cannot opt out of coverage by leaving the field empty.
4. Variant rows (`variant_of` non-empty) carry `patch:` (the diff against the
   shipped builder) and `moments:` (the self-describing sidecar), both
   resolving to real files.
8. Module walk (`analysis/code-and-data/module-walk.md`) exists. Every module
   it marks fired has a non-empty report: a backticked `.md` path on its row
   that resolves, or `analysis/code-and-data/<module>-REPORT.md`. Every
   module ruled not applicable gives its reason on its walk row (three words
   or more in its reason/evidence column), or has a stub. A fired module whose report is
   a not-applicable stub (a line `Status: NOT_APPLICABLE — <reason>`) FAILs.
   A missing report is unfinished work, never an open item.
9. Robustness-claims ledger (`analysis/paper/robustness-claims.csv`) exists,
   and every row carries a `classification` (SUPPORTED / QUALIFIED /
   CONTRADICTED / UNRESOLVED) and its `evidence`. A completed scan that
   found no robustness sentence is one row classified NONE_FOUND, its
   `evidence` naming the search stems; NONE_FOUND beside other rows FAILs.
   A header-only file WARNs: it cannot tell an empty scan from a skipped
   one. Legacy `review_assessment` is accepted with a WARN, but a blank one
   still FAILs. A robustness claim with no assessment is unfinished work,
   never an open item.
10. Assumption ledger (`analysis/code-and-data/assumption-ledger.csv`).
   Required when the module walk fires `whimsical-assumptions-diagnostics`;
   checked whenever it exists. Every row fills `id, assumption, kind,
   grounding, conclusions, effect, warrant, ruling`; `kind`, `effect`,
   `warrant` and `ruling` are in their enums; any effect but UNTESTED names
   one or more `artifact` paths (`;`-separated) that all exist; every warrant but UNANCHORED names a
   `warrant_source`; a WHIMSICAL row has a critical effect (SIGN_FLIP,
   MATERIAL, BUILT_IN, NO_COUNTERPART) and an unwarranted grade (CONTESTED,
   CONTRADICTED, UNANCHORED, CONVENIENCE); a FRAGILE row has effect
   THRESHOLD and an unwarranted grade; a DISCARDED or CONSUMED row says
   "routed to: …" in its note.
11. Claim ledger and synthesis sync (`analysis/claims/claim-ledger.csv` and
   `SYNTHESIS.md`). When `claim-ledger.csv` carries a `holds` column, validates
   unique `claim_id`s, `centrality`, `holds`, and `ground` (`error`/`reach` for
   non-holding rows; `none` for `holds`; warns on legacy ledgers lacking `ground`).
   When `SYNTHESIS.md` exists, asserts three-way equality among `claim-ledger.csv`,
   `SYNTHESIS.md`'s `## Claim ledger` table, and `SYNTHESIS.md`'s `Replication:`
   header counts (supporting the canonical `Headline:` error/reach format, the
   legacy all-row error/reach format with a WARN, and the legacy
   `not established / narrower / hold` format).
12. Chain map (`analysis/claims/chain-map.md`).
   Required once the claims stage has run (any of `analysis/claims/claim-ledger.csv`,
   `analysis/claims/driver-matrix.csv`, `review/claims-REPORT.md`, or `SYNTHESIS.md`
   exists, or `--require-chain-map` is passed) and validated whenever it exists.
   Passes on a valid `Status: NOT_APPLICABLE — <reason>` stub; otherwise requires
   non-empty `## Causal chain`, `## Joint-by-joint alignment` (with explicit
   `tested` or `descriptive` evidential-basis tags on every alignment-table row),
   and `## Joined-up chain assessment` sections.
13. Sensitivity discipline and anti-reverse-p-hacking (`battery-manifest.csv`
   and `results.csv`). Validates optional columns `variant_class`
   ∈ {baseline, correction, inference, single_change, stacked, subsample,
   external_data}, `stacked_from`, `causal_timing` ∈ {pre_treatment,
   contemporaneous, post_treatment, na}, and `perturbation_group` (legacy
   manifests omitting all four pass with one WARN). FAILs: `stacked` rows
   missing ≥ 2 parent IDs in `stacked_from` or naming parents absent from the
   manifest or `results.csv`; dangling `stacked_from` IDs; `verdict-bearing`
   nested `subsample` chained onto a `subsample` parent without a paper-stated
   design-partition note; and `verdict-bearing` `post_treatment` or
   `contemporaneous` reviewer-added controls lacking a causal-model /
   Cinelli–Forney–Pearl note (WARN if rebuttal). WARNs (exempting `baseline`,
   `correction`, and `inference` except extreme-width CIs): non-significant
   sensitivity rows whose 95% CI covers `published_estimate` or whose
   significance loss is driven by SE inflation (|b1/b0| >= 0.75 and
   SE1/SE0 > 1.25); non-significant `inference` rows with extreme CI width
   (> 12·SE0 and > 2.5·|b0|); and multi-unit `verdict-bearing` `subsample`
   rows (excluding single-unit LOO and measured-only subsets) lacking a paired
   interaction or Gelman–Stern difference test in their group or family.
14. One answer to "is it finished?". Once the audit has written
   `HANDOFF.md`, its `status:` (COMPLETE / INTERIM / BLOCKED) and the first
   of those words under `SYNTHESIS.md`'s `## Status` heading must agree.

Checks (WARN = printed, no exit change — judgment, not mechanism):

5. Same-`estimand_id` rows in results.csv whose estimates disagree beyond
   3·max(SE) — an in-run consensus flag: two artifacts claiming one estimand
   cannot both be the corrected quantity.
6. Variant moments divergence — where a moments file is JSON carrying
   outcome_mean/outcome_sd under "baseline" and "variant" keys, a variant
   outcome mean >10× baseline (or |Δmean| > 10·SD_baseline) flags the row:
   a large move can be the finding, but it must be explained, never passed
   through silently.
7. `unvalidated` rows with no `patch`/`moments` pointer — nothing for a
   validator to check.

Usage (from anywhere — paths resolve under --root):
    python3 check_manifest.py [--root <job root>] [--manifest PATH]
        [--results PATH] [--ledger PATH]
Defaults: --root ., manifest analysis/code-and-data/battery-manifest.csv,
results analysis/code-and-data/results.csv, ledger
analysis/code-and-data/construction-ledger.md. When a default path does not
exist under --root but the same filename does under analysis/fragility/
(the six-stage layout, v0.4 and earlier), the legacy file is used and a NOTE is printed.
Exit 0 = clean or warnings only; 1 = FAILs present.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

DONE = {"done", "executed", "nonreproduced", "proxy"}   # artifact-bearing states
OPEN = {"not_run", "not_computable", "blocked", "queued"}  # resolved-open states

# Canonical enums (code-and-data SKILL.md, Manifest). Matched
# case-insensitively; legacy aliases pass with a WARN.
STATES = ("done", "NONREPRODUCED", "PROXY", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE",
          "superseded", "withdrawn")
STATE_ALIASES = {"executed": "done", "not_computable": "BLOCKED", "queued": "NOT_RUN"}
SPEC_SPLIT = re.compile(r"[:\s/(\[]")
ROBUSTNESS_CLASSES = {"single_change", "stacked", "subsample", "external_data"}
VALIDITY = ("clean", "unvalidated", "invalid")
ROW_ROLES = ("verdict-bearing", "rebuttal")
REQUIRED_COLS = ("id", "family", "hypothesis", "spec", "artifact", "seed",
                 "state", "validity", "row_role")
NONEMPTY_COLS = ("id", "family", "hypothesis", "spec", "state", "validity", "row_role")
COL_ALIASES = {"id": "check_id", "state": "status"}   # legacy column names
NA = "na"   # explicit not-applicable token for artifact/seed


def load_csv(path):
    if not path.exists():
        return None, [], f"missing {path}"
    with path.open(newline="") as fh:
        rd = csv.DictReader(fh)
        rows = list(rd)
        cols = [c.strip() for c in (rd.fieldnames or [])]
    return rows, cols, None


def enum_check(rid, col, val, canon, aliases, fails, warns):
    """FAIL a value outside the canonical enum; WARN on an accepted alias
    or a non-canonical spelling of a canonical value."""
    low = {c.lower(): c for c in canon}
    if val.lower() in low:
        if val != low[val.lower()]:
            warns.append(f"{rid}: {col}='{val}' — canonical spelling is '{low[val.lower()]}'")
        return
    if val.lower() in aliases:
        warns.append(f"{rid}: {col}='{val}' is a legacy alias — write '{aliases[val.lower()]}'")
        return
    fails.append(f"{rid}: {col}='{val}' not in {{{', '.join(canon)}}}")


def schema_check(cols, mrows, fails, warns):
    """Check 0 — required columns, non-empty fields, enums."""
    have = set(cols)
    for c in REQUIRED_COLS:
        if c in have:
            continue
        alias = COL_ALIASES.get(c)
        if alias and alias in have:
            warns.append(f"manifest column '{alias}' is a legacy alias — rename it '{c}'")
        elif c == "seed":
            warns.append("manifest has no 'seed' column — add it (NA for deterministic checks)")
        else:
            fails.append(f"manifest missing required column '{c}'")
    for i, row in enumerate(mrows, 2):
        rid = field(row, "id", "check_id") or f"row {i}"
        for c in NONEMPTY_COLS:
            if not field(row, c, COL_ALIASES.get(c, c)):
                fails.append(f"{rid}: required field '{c}' is empty")
        for c in ("artifact", "seed"):
            if c in have and not field(row, c):
                fails.append(f"{rid}: '{c}' is blank — write NA if none applies")
        st = field(row, "state", "status")
        if st:
            enum_check(rid, "state", st, STATES, STATE_ALIASES, fails, warns)
        for c, canon in (("validity", VALIDITY), ("row_role", ROW_ROLES)):
            v = field(row, c)
            if v:
                enum_check(rid, c, v, canon, {}, fails, warns)


def field(row, *names):
    for n in names:
        v = row.get(n)
        if v:
            return v.strip()
    return ""


def paths(row, *names):
    """A path field may carry several ';'-joined files — check each. An
    explicit `NA` names no file."""
    return [p.strip() for p in field(row, *names).split(";")
            if p.strip() and p.strip().lower() != NA]


def ledger_consumers(path):
    """Parse `consumers:` declarations out of construction-ledger.md.

    An item is a `##`/`- item:`/`L<n>`-headed block; a `consumers:` line under
    it lists the result-family/check ids the shared object feeds. Returns
    [(item_id, consumer_ids)] where consumer_ids is None when the item
    declares no `consumers:` line — an unenumerated dependency.
    """
    out = []
    if not path.exists():
        return out
    item = None
    seen = {}
    order = []
    for line in path.read_text(errors="replace").splitlines():
        m = re.match(r"^(#{1,4}\s+|-\s*item:\s*)(\S+)", line.strip(), re.I)
        if m:
            item = m.group(2).rstrip(":.")
            if item not in seen:
                seen[item] = None
                order.append(item)
            continue
        # bare, indented, or as a `-`/`*`/`+` list item
        m = re.match(r"^(?:[-*+]\s+)?consumers\s*:\s*(.+)$", line.strip(), re.I)
        if m and item:
            cs = [c.strip() for c in re.split(r"[,\s]+", m.group(1)) if c.strip()]
            if cs and cs[0].lower() in ("none", "n/a"):
                cs = []
            seen[item] = (seen[item] or []) + cs
    return [(i, seen[i]) for i in order]


def moments_flag(path):
    try:
        data = json.loads(path.read_text())
        b, v = data["baseline"], data["variant"]
        mb, mv = float(b["outcome_mean"]), float(v["outcome_mean"])
        sd = float(b["outcome_sd"])
        if abs(mb) > 0 and abs(mv / mb) > 10:
            return f"variant outcome mean {mv:g} is {abs(mv/mb):.0f}× baseline {mb:g}"
        if sd > 0 and abs(mv - mb) > 10 * sd:
            return f"variant outcome mean moved {abs(mv-mb)/sd:.0f} SD from baseline"
    except Exception:
        return None
    return None


DEFAULTS = {
    "manifest": "analysis/code-and-data/battery-manifest.csv",
    "results": "analysis/code-and-data/results.csv",
    "ledger": "analysis/code-and-data/construction-ledger.md",
}
LEGACY_DIR = "analysis/fragility"
MODULE_WALK = "analysis/code-and-data/module-walk.md"
ROBUSTNESS = "analysis/paper/robustness-claims.csv"
NA_STUB = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE[*_`]*[ \t]*[—–:-]+[ \t]*\w", re.M)


_REASON_HDR = re.compile(
    r"\b(reason|evidence|rationale|justification|basis|why|notes?|explanation)\b", re.I
)
_NON_REASON_HDR = re.compile(
    r"\b(module|family|result\s*family|status|fired|applicable|condition|trigger|"
    r"feature|design\s*feature|report|artifact|file|path|stub)\b", re.I
)
_MD_SEP_CELL = re.compile(r"^:?-{2,}:?$")


def module_walk_check(root, fails):
    """Check 8: fired modules have reports; a module not fired has its reason
    on its walk row (or a not-applicable stub)."""
    walk = root / MODULE_WALK
    if not walk.is_file():
        fails.append(f"{MODULE_WALK} missing — the module-dispatch walk is a required artifact")
        return set()
    seen = 0
    fired_mods = set()
    header = None
    reason_cols = None
    for line in walk.read_text(errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            header = None
            reason_cols = None
            continue
        cells = _split_md_row(line)
        if cells and all(_MD_SEP_CELL.match(c.replace(" ", "")) for c in cells if c):
            continue
        mods = [m.lower() for c in cells for m in re.findall(r"\b([a-z][a-z-]*-diagnostics)\b", c, re.I)]
        flags = [re.sub(r"[*_`]", "", c).strip().lower() for c in cells]
        not_fired_idx = next(
            (i for i, f in enumerate(flags)
             if f in ("no", "not fired", "not applicable", "na", "n/a")),
            None,
        )
        fired_idx = next(
            (i for i, f in enumerate(flags)
             if f in ("yes", "gap") or ("fire" in f and not f.startswith("not"))),
            None,
        )
        if not_fired_idx is not None:
            flag_idx, fired = not_fired_idx, False
        elif fired_idx is not None:
            flag_idx, fired = fired_idx, True   # "fired", "should fire", "gap": all owe a report
        else:
            flag_idx, fired = None, None
        if not mods or fired is None:
            if header is None and cells:
                header = [re.sub(r"[*_`]", "", c).strip().lower() for c in cells]
                reason_cols = [i for i, h in enumerate(header) if _REASON_HDR.search(h)]
            continue
        mod = mods[0]
        seen += 1
        if fired:
            fired_mods.add(mod)
        listed = [x for c in cells for x in re.findall(r"`([^`]+\.md)`", c)]
        cands = listed + [f"analysis/code-and-data/{mod}-REPORT.md",
                          f"analysis/code-and-data/{mod.replace('-diagnostics', '')}-REPORT.md"]
        found = [root / c for c in cands if (root / c).is_file() and (root / c).stat().st_size > 0]
        ok = bool(found)
        if not fired and not ok:
            # Check the table's reason/evidence column(s) rather than arbitrary
            # cells (so a 3-word Family/Condition column cannot satisfy Check 8,
            # and a valid reason naming the module itself is accepted).
            if reason_cols:
                check_idxs = [i for i in reason_cols if i < len(cells)]
            else:
                mod_idx = next(
                    (i for i, c in enumerate(cells)
                     if re.search(r"\b[a-z][a-z-]*-diagnostics\b", c, re.I)),
                    None,
                )
                after = [i for i in range(flag_idx + 1, len(cells))
                         if i != mod_idx
                         and not (header and i < len(header) and _NON_REASON_HDR.search(header[i]))]
                if after:
                    check_idxs = after
                else:
                    check_idxs = [i for i in range(len(cells))
                                  if i != flag_idx and i != mod_idx
                                  and not (header and i < len(header) and _NON_REASON_HDR.search(header[i]))]
            ok = any(
                len(re.sub(r"[*_`|]", " ", re.sub(r"`[^`]+\.md`", " ", cells[i])).split()) >= 3
                for i in check_idxs
            )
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
    return fired_mods


def robustness_check(root, fails, warns):
    """Check 9: every robustness claim is classified, with evidence (paper SKILL.md)."""
    path = root / ROBUSTNESS
    if not path.is_file():
        fails.append(f"{ROBUSTNESS} missing — the paper stage's robustness-claims ledger is required")
        return
    rows, cols, err = load_csv(path)
    if err:
        fails.append(err); return
    canon = ("SUPPORTED", "QUALIFIED", "CONTRADICTED", "UNRESOLVED")
    if "classification" in cols:
        ccol, ecol = "classification", "evidence"
    elif "review_assessment" in cols:
        warns.append(f"{ROBUSTNESS}: legacy column review_assessment — the spec's columns are "
                     "claim, page, cited_exhibit, outcomes_covered, classification, evidence")
        ccol, ecol = "review_assessment", None
    else:
        fails.append(f"{ROBUSTNESS}: no classification column"); return
    if not rows:
        warns.append(f"{ROBUSTNESS}: header only — a completed scan with no robustness sentence "
                     "is one NONE_FOUND row whose evidence names the search stems")
        return
    blank, bad, noev = [], [], []
    nf = [r for r in rows if ccol == "classification"
          and (r.get(ccol) or "").strip().upper().split()[:1] == ["NONE_FOUND"]]
    if nf and len(rows) > 1:
        fails.append(f"{ROBUSTNESS}: NONE_FOUND beside {len(rows) - 1} other row(s) — an empty scan is the only row")
    for i, r in enumerate(rows, 2):
        rid = field(r, "claim_id") or f"row {i}"
        v = (r.get(ccol) or "").strip()
        if not v:
            blank.append(rid); continue
        if ccol == "classification" and v.split()[0].strip(":;,.").upper() not in canon + ("NONE_FOUND",):
            bad.append(f"{rid}={v[:20]}")
        if ecol and ecol in cols and not (r.get(ecol) or "").strip():
            noev.append(rid)
    def lst(x): return f"{', '.join(x[:12])}{' …' if len(x) > 12 else ''}"
    if blank:
        fails.append(f"{ROBUSTNESS}: {len(blank)} of {len(rows)} robustness claims unassessed ({lst(blank)})")
    if bad:
        fails.append(f"{ROBUSTNESS}: classification outside {'/'.join(canon)} ({lst(bad)})")
    if noev:
        fails.append(f"{ROBUSTNESS}: {len(noev)} classified claims carry no evidence ({lst(noev)})")


ASSUMPTIONS = "analysis/code-and-data/assumption-ledger.csv"
WHIMSY = "whimsical-assumptions-diagnostics"
A_COLS = ("id", "assumption", "kind", "grounding", "conclusions", "relaxation",
          "artifact", "effect", "warrant", "warrant_source", "ruling", "note")
A_NONEMPTY = ("id", "assumption", "kind", "grounding", "conclusions", "effect",
              "warrant", "ruling")
A_KINDS = ("stated", "structural", "closure", "exclusion", "bridge")
A_EFFECTS = ("SIGN_FLIP", "MATERIAL", "IMMATERIAL", "BUILT_IN", "NO_COUNTERPART", "THRESHOLD", "UNTESTED")
A_WARRANTS = ("SUPPORTED", "CONTESTED", "CONTRADICTED", "UNANCHORED", "CONVENIENCE")
A_RULINGS = ("WHIMSICAL", "FRAGILE", "CRITICAL_WARRANTED", "INERT", "DISCARDED", "CONSUMED", "UNRESOLVED")


def assumption_check(root, fired_mods, fails, warns):
    """Check 10: the whimsical-assumptions ledger's rows are checkable facts."""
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
            enum_check(rid, col, field(r, col), canon, {}, fails, warns)
        eff, war, rul = (field(r, c).upper() for c in ("effect", "warrant", "ruling"))
        if eff != "UNTESTED":
            art = field(r, "artifact")
            arts = [x.strip() for x in art.split(";") if x.strip()]
            bad = [x for x in arts if x.lower() == NA or not (root / x).is_file()]
            if not arts or bad:
                fails.append(f"{rid}: effect {eff} needs artifact path(s) that exist, "
                             f"';'-separated (bad: '{'; '.join(bad) or 'blank'}') — "
                             f"a relaxation is a construction")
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


CLAIM_LEDGER = "analysis/claims/claim-ledger.csv"
SYNTHESIS = "SYNTHESIS.md"
CL_CENTRALITY = ("headline", "supporting", "peripheral")
CL_HOLDS = ("holds", "narrower", "not established")
CL_GROUNDS = ("error", "reach", "none")

_HEADLINE_HEADER_RE = re.compile(
    r"Replication\s*:\s*(?:TRUSTWORTHY|OPEN|UNSOUND)\s*[·|—–-]\s*"
    r"Headline\s*:\s*"
    r"(\d+)\s+errors?\s*\(\s*(\d+)\s+not\s+established\s*,\s*(\d+)\s+narrower\s*\)\s*[·|—–-]\s*"
    r"(\d+)\s+reach\s*\(\s*(\d+)\s+not\s+established\s*,\s*(\d+)\s+narrower\s*\)\s*[·|—–-]\s*"
    r"(\d+)\s+holds?\b",
    re.I,
)
_NEW_HEADER_RE = re.compile(
    r"Replication\s*:\s*(?:TRUSTWORTHY|OPEN|UNSOUND)\s*[·|—–-]\s*"
    r"(\d+)\s+errors?\s*\(\s*(\d+)\s+not\s+established\s*,\s*(\d+)\s+narrower\s*\)\s*[·|—–-]\s*"
    r"(\d+)\s+reach\s*\(\s*(\d+)\s+not\s+established\s*,\s*(\d+)\s+narrower\s*\)\s*[·|—–-]\s*"
    r"(\d+)\s+holds?\b",
    re.I,
)
_LEGACY_HEADER_RE = re.compile(
    r"Replication\s*:\s*(?:TRUSTWORTHY|OPEN|UNSOUND)\s*[·|—–-]\s*"
    r"(\d+)\s+not\s+established\s*/\s*(\d+)\s+narrower\s*/\s*(\d+)\s+holds?\b",
    re.I,
)
CHAIN_MAP = "analysis/claims/chain-map.md"
POST_CD_MARKERS = (
    "analysis/claims/claim-ledger.csv",
    "analysis/claims/driver-matrix.csv",
    "review/claims-REPORT.md",
    "SYNTHESIS.md",
)
NA_BARE = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE\b", re.M)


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


def _norm_holds(val):
    v = re.sub(r"[*_`]", "", (val or "")).strip().lower()
    v = re.sub(r"[\s_-]+", " ", v)
    if v == "hold":
        return "holds"
    return v


def _norm_ground(val):
    v = re.sub(r"[*_`]", "", (val or "")).strip().lower()
    if v in ("", "-", "—", "–", "n/a", "na"):
        return ""
    return v


def _norm_centrality(val):
    return re.sub(r"[*_`]", "", (val or "")).strip().lower()


def _split_md_row(line):
    """Split a markdown table row into trimmed cells, preserving escaped pipes."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    return [c.replace(r"\|", "|").strip() for c in re.split(r"(?<!\\)\|", s)]


def _extract_claim_id(claim_cell, known_ids):
    """Extract a claim ID like CL01 or CL04b from the trailing parenthetical,
    which may itself hold parentheses ("(p. 1 (Abstract); CL01)")."""
    cell = claim_cell.strip()
    inside = None
    if cell.endswith(")"):
        depth = 0
        for i in range(len(cell) - 1, -1, -1):
            depth += {")": 1, "(": -1}.get(cell[i], 0)
            if depth == 0:
                inside = re.sub(r"\([^()]*\)", " ", cell[i + 1:-1])
                break
    if inside is not None:
        for cid in sorted(known_ids, key=len, reverse=True):
            if re.search(rf"(?<![A-Za-z0-9_]){re.escape(cid)}(?![A-Za-z0-9_])", inside):
                return cid
        tok = re.search(r"(?:[;,]\s*|^)([A-Za-z]{1,4}\d+[A-Za-z0-9_-]*)\s*$", inside.strip())
        if tok:
            return tok.group(1)
    return ""


def _parse_synthesis_ledger(text, known_ids):
    """Return (rows_dict, has_ground_col, has_cent_col, parse_errors) from SYNTHESIS.md ## Claim ledger."""
    sec = _md_section(text, r"##\s+claim\s+ledger\b")
    if not sec:
        return None, False, False, ["SYNTHESIS.md: missing non-empty '## Claim ledger' section"]
    table_lines = []
    started = False
    for ln in sec.splitlines():
        if ln.lstrip().startswith("|"):
            started = True
            table_lines.append(ln)
        elif started:
            break
    if len(table_lines) < 2:
        return None, False, False, ["SYNTHESIS.md: '## Claim ledger' has no markdown table"]
    header = [re.sub(r"[*_`]", "", c).strip().lower() for c in _split_md_row(table_lines[0])]
    id_col = next((j for j, h in enumerate(header) if h in ("claim_id", "id")), None)
    claim_col = next((j for j, h in enumerate(header) if "claim" in h and j != id_col), 0)
    cent_col = next((j for j, h in enumerate(header) if h == "centrality"), None)
    holds_col = next((j for j, h in enumerate(header) if h in ("holds", "hold")), None)
    ground_col = next((j for j, h in enumerate(header) if h == "ground"), None)
    if holds_col is None:
        return None, False, False, ["SYNTHESIS.md: '## Claim ledger' table has no 'Holds' column"]
    out = {}
    errs = []
    for ln in table_lines[1:]:
        cells = _split_md_row(ln)
        if not cells or all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        if len(cells) <= holds_col:
            continue
        cid = cells[id_col].strip() if (id_col is not None and len(cells) > id_col) else ""
        if not cid and len(cells) > claim_col:
            cid = _extract_claim_id(cells[claim_col], known_ids)
        if not cid:
            errs.append(f"SYNTHESIS.md: claim-ledger table row missing claim ID ({cells[claim_col][:40]!r})")
            continue
        if cid in out:
            errs.append(f"SYNTHESIS.md: duplicate claim ID '{cid}' in '## Claim ledger' table")
            continue
        c = _norm_centrality(cells[cent_col]) if (cent_col is not None and len(cells) > cent_col) else None
        h = _norm_holds(cells[holds_col])
        g = _norm_ground(cells[ground_col]) if (ground_col is not None and len(cells) > ground_col) else None
        out[cid] = (c, h, g)
    return out, (ground_col is not None), (cent_col is not None), errs


def claim_ledger_sync_check(root, fails, warns):
    """Check 11: claim-ledger.csv schema and three-way sync with SYNTHESIS.md."""
    cl_path = root / CLAIM_LEDGER
    syn_path = root / SYNTHESIS
    has_cl = cl_path.is_file()
    has_syn = syn_path.is_file()
    if not has_cl and not has_syn:
        return
    if has_syn and not has_cl:
        fails.append(f"{SYNTHESIS} exists but {CLAIM_LEDGER} is missing")
        return

    rows, cols, err = load_csv(cl_path)
    if err:
        fails.append(err)
        return
    col_map = {c.lower(): c for c in cols}
    if "holds" not in col_map:
        if has_syn:
            fails.append(f"{CLAIM_LEDGER} lacks required 'holds' column while {SYNTHESIS} exists")
        return
    if not rows:
        fails.append(f"{CLAIM_LEDGER}: header but no claim rows")
        return

    id_key = col_map.get("claim_id") or col_map.get("id")
    holds_key = col_map["holds"]
    cent_key = col_map.get("centrality")
    ground_key = col_map.get("ground")
    status_key = col_map.get("status")
    has_ground = ground_key is not None
    if not has_ground:
        warns.append(f"{CLAIM_LEDGER}: legacy schema without 'ground' column — "
                     "add ground in {error, reach, none}")

    csv_rows = {}
    provisional_ids = set()
    for i, r in enumerate(rows, 2):
        cid = (r.get(id_key) or "").strip() if id_key else ""
        if not cid:
            fails.append(f"{CLAIM_LEDGER} line {i}: empty claim_id")
            continue
        if cid in csv_rows:
            fails.append(f"{CLAIM_LEDGER}: duplicate claim_id '{cid}'")
            continue
        if status_key and (r.get(status_key) or "").strip().lower() == "provisional":
            provisional_ids.add(cid)
        cval_norm = None
        if cent_key:
            cval = (r.get(cent_key) or "").strip()
            if cval:
                enum_check(f"{CLAIM_LEDGER} {cid}", "centrality", cval, CL_CENTRALITY, {}, fails, warns)
                cval_norm = cval.lower()
            else:
                fails.append(f"{CLAIM_LEDGER} {cid}: empty centrality")
        hraw = (r.get(holds_key) or "").strip()
        h = _norm_holds(hraw)
        if not hraw:
            fails.append(f"{CLAIM_LEDGER} {cid}: empty holds")
        elif h not in CL_HOLDS:
            fails.append(f"{CLAIM_LEDGER} {cid}: holds='{hraw}' not in {{{', '.join(CL_HOLDS)}}}")
        elif hraw != h:
            warns.append(f"{CLAIM_LEDGER} {cid}: holds='{hraw}' — canonical spelling is '{h}'")

        g = None
        if has_ground:
            graw = (r.get(ground_key) or "").strip()
            g = _norm_ground(graw)
            if h == "holds":
                if g == "":
                    warns.append(f"{CLAIM_LEDGER} {cid}: blank ground on holds row — write 'none'")
                    g = "none"
                elif g != "none":
                    fails.append(f"{CLAIM_LEDGER} {cid}: holds='holds' must have ground='none', got '{graw}'")
            elif h in ("narrower", "not established"):
                if g not in ("error", "reach"):
                    fails.append(f"{CLAIM_LEDGER} {cid}: holds='{h}' requires ground in {{error, reach}}, got '{graw}'")
            elif g and g not in CL_GROUNDS:
                fails.append(f"{CLAIM_LEDGER} {cid}: ground='{graw}' not in {{{', '.join(CL_GROUNDS)}}}")
        csv_rows[cid] = (cval_norm, h, g)

    if not has_syn:
        return

    handoff_complete = False
    hp = root / "HANDOFF.md"
    if hp.is_file():
        hm = re.search(r"(?mi)^\s*status\s*:\s*`?(COMPLETE|INTERIM|BLOCKED)\b",
                       hp.read_text(encoding="utf-8", errors="replace"))
        handoff_complete = bool(hm and hm.group(1).upper() == "COMPLETE")
    if provisional_ids and handoff_complete:
        fails.append(
            f"{CLAIM_LEDGER}: provisional row(s) {', '.join(sorted(provisional_ids))} "
            "cannot remain while HANDOFF.md status is COMPLETE"
        )

    syn_text = syn_path.read_text(encoding="utf-8", errors="replace")
    syn_rows, syn_has_ground, syn_has_cent, parse_errs = _parse_synthesis_ledger(syn_text, set(csv_rows))
    fails.extend(parse_errs)

    pending_provisional = set()
    if syn_rows is not None:
        if has_ground and not syn_has_ground:
            fails.append(f"{SYNTHESIS}: '## Claim ledger' table omits 'Ground' column present in {CLAIM_LEDGER}")
        for cid, (cc, ch, cg) in csv_rows.items():
            if cid not in syn_rows:
                if cid in provisional_ids and not handoff_complete:
                    pending_provisional.add(cid)
                    warns.append(
                        f"{SYNTHESIS} vs {CLAIM_LEDGER}: provisional row '{cid}' "
                        "awaiting verdict re-run"
                    )
                else:
                    fails.append(f"{SYNTHESIS} vs {CLAIM_LEDGER}: row '{cid}' in CSV missing from SYNTHESIS table")
                continue
            sc, sh, sg = syn_rows[cid]
            if cent_key and syn_has_cent and cc and sc != cc:
                fails.append(f"{SYNTHESIS} vs {CLAIM_LEDGER}: row '{cid}' centrality disagrees "
                             f"(CSV='{cc}', SYNTHESIS='{sc}')")
            if sh != ch:
                fails.append(f"{SYNTHESIS} vs {CLAIM_LEDGER}: row '{cid}' holds disagree "
                             f"(CSV='{ch}', SYNTHESIS='{sh}')")
            if has_ground and syn_has_ground:
                sg_norm = "none" if (sh == "holds" and sg == "") else sg
                if sg_norm != cg:
                    fails.append(f"{SYNTHESIS} vs {CLAIM_LEDGER}: row '{cid}' ground disagrees "
                                 f"(CSV='{cg}', SYNTHESIS='{sg}')")
        for cid in syn_rows:
            if cid not in csv_rows:
                fails.append(f"{SYNTHESIS} vs {CLAIM_LEDGER}: row '{cid}' in SYNTHESIS table missing from CSV")

    counted_csv_rows = {cid: v for cid, v in csv_rows.items() if cid not in pending_provisional}

    header_line = ""
    for ln in syn_text.splitlines()[:15]:
        if re.search(r"Replication\s*:", ln, re.I):
            header_line = re.sub(r"[*_`]", "", ln).strip()
            break
    if not header_line:
        fails.append(f"{SYNTHESIS}: missing 'Replication: ...' header line")
        return

    def _bucket_counts(items):
        ne = sum(1 for _, h, _ in items if h == "not established")
        nar = sum(1 for _, h, _ in items if h == "narrower")
        h_cnt = sum(1 for _, h, _ in items if h == "holds")
        err_ne = sum(1 for _, h, g in items if h == "not established" and g == "error")
        err_nar = sum(1 for _, h, g in items if h == "narrower" and g == "error")
        rch_ne = sum(1 for _, h, g in items if h == "not established" and g == "reach")
        rch_nar = sum(1 for _, h, g in items if h == "narrower" and g == "reach")
        return ne, nar, h_cnt, err_ne, err_nar, rch_ne, rch_nar

    m_hl = _HEADLINE_HEADER_RE.search(header_line)
    m_new = None if m_hl else _NEW_HEADER_RE.search(header_line)
    m_old = _LEGACY_HEADER_RE.search(header_line)

    if m_hl:
        if not cent_key:
            fails.append(f"{SYNTHESIS} header uses 'Headline:' counts but {CLAIM_LEDGER} lacks a 'centrality' column")
            return
        e_tot, e_ne, e_nar, r_tot, r_ne, r_nar, h_tot = (int(x) for x in m_hl.groups())
        if e_tot != e_ne + e_nar:
            fails.append(f"{SYNTHESIS} header: error total {e_tot} != {e_ne} + {e_nar}")
        if r_tot != r_ne + r_nar:
            fails.append(f"{SYNTHESIS} header: reach total {r_tot} != {r_ne} + {r_nar}")
        hl_items = [v for v in counted_csv_rows.values() if v[0] == "headline"]
        exp_ne, exp_nar, exp_h, exp_err_ne, exp_err_nar, exp_rch_ne, exp_rch_nar = _bucket_counts(hl_items)
        if has_ground:
            got = (e_ne, e_nar, r_ne, r_nar, h_tot)
            exp = (exp_err_ne, exp_err_nar, exp_rch_ne, exp_rch_nar, exp_h)
            if got != exp:
                fails.append(
                    f"{SYNTHESIS} headline header counts disagree with {CLAIM_LEDGER}: "
                    f"header has {e_tot} error ({e_ne} ne, {e_nar} nar) · {r_tot} reach ({r_ne} ne, {r_nar} nar) · {h_tot} hold; "
                    f"CSV headline rows have {exp_err_ne + exp_err_nar} error ({exp_err_ne} ne, {exp_err_nar} nar) · "
                    f"{exp_rch_ne + exp_rch_nar} reach ({exp_rch_ne} ne, {exp_rch_nar} nar) · {exp_h} hold"
                )
        else:
            if (e_ne + r_ne, e_nar + r_nar, h_tot) != (exp_ne, exp_nar, exp_h):
                fails.append(
                    f"{SYNTHESIS} headline header totals ({e_ne + r_ne}/{e_nar + r_nar}/{h_tot}) "
                    f"disagree with {CLAIM_LEDGER} headline rows ({exp_ne}/{exp_nar}/{exp_h})"
                )
    elif m_new:
        warns.append(f"{SYNTHESIS} header uses legacy all-row format without 'Headline:' prefix")
        e_tot, e_ne, e_nar, r_tot, r_ne, r_nar, h_tot = (int(x) for x in m_new.groups())
        if e_tot != e_ne + e_nar:
            fails.append(f"{SYNTHESIS} header: error total {e_tot} != {e_ne} + {e_nar}")
        if r_tot != r_ne + r_nar:
            fails.append(f"{SYNTHESIS} header: reach total {r_tot} != {r_ne} + {r_nar}")
        exp_ne, exp_nar, exp_h, exp_err_ne, exp_err_nar, exp_rch_ne, exp_rch_nar = _bucket_counts(counted_csv_rows.values())
        if has_ground:
            got = (e_ne, e_nar, r_ne, r_nar, h_tot)
            exp = (exp_err_ne, exp_err_nar, exp_rch_ne, exp_rch_nar, exp_h)
            if got != exp:
                fails.append(
                    f"{SYNTHESIS} header counts disagree with {CLAIM_LEDGER}: "
                    f"header has {e_tot} error ({e_ne} ne, {e_nar} nar) · {r_tot} reach ({r_ne} ne, {r_nar} nar) · {h_tot} hold; "
                    f"CSV has {exp_err_ne + exp_err_nar} error ({exp_err_ne} ne, {exp_err_nar} nar) · "
                    f"{exp_rch_ne + exp_rch_nar} reach ({exp_rch_ne} ne, {exp_rch_nar} nar) · {exp_h} hold"
                )
        else:
            if (e_ne + r_ne, e_nar + r_nar, h_tot) != (exp_ne, exp_nar, exp_h):
                fails.append(
                    f"{SYNTHESIS} header totals ({e_ne + r_ne}/{e_nar + r_nar}/{h_tot}) "
                    f"disagree with {CLAIM_LEDGER} ({exp_ne}/{exp_nar}/{exp_h})"
                )
    elif m_old:
        ne, nar, h_tot = (int(x) for x in m_old.groups())
        exp_ne, exp_nar, exp_h, _, _, _, _ = _bucket_counts(counted_csv_rows.values())
        if has_ground:
            warns.append(f"{SYNTHESIS} header uses legacy format without error/reach split")
        if (ne, nar, h_tot) != (exp_ne, exp_nar, exp_h):
            fails.append(
                f"{SYNTHESIS} header counts ({ne} not established / {nar} narrower / {h_tot} hold) "
                f"disagree with {CLAIM_LEDGER} ({exp_ne} / {exp_nar} / {exp_h})"
            )
    else:
        fails.append(f"{SYNTHESIS}: could not parse counts from header line '{header_line}'")


def chain_map_check(root, require_chain_map, fails):
    """Check 12: chain-map.md exists once claims runs, or is a valid NA stub."""
    path = root / CHAIN_MAP
    triggered = require_chain_map or any((root / p).is_file() for p in POST_CD_MARKERS)
    if not path.is_file():
        if triggered:
            fails.append(f"{CHAIN_MAP} missing — the chain map (or a NOT_APPLICABLE stub) "
                         "is required once the claims stage runs")
        return
    if path.stat().st_size == 0:
        fails.append(f"{CHAIN_MAP} is empty")
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    if NA_STUB.search(text):
        return
    if NA_BARE.search(text):
        fails.append(f"{CHAIN_MAP}: NOT_APPLICABLE stub needs a reason after '—' or ':'")
        return
    chain_sec = _md_section(text, r"##\s+(?:causal\s+)?chain\b")
    joints_sec = _md_section(text, r"##\s+(?:joint-by-joint\s+alignment|alignment|joints)\b")
    assess_sec = _md_section(text, r"##\s+joined-up(?:\s+chain)?\s+assessment\b")
    if not chain_sec:
        fails.append(f"{CHAIN_MAP}: missing non-empty '## Causal chain' section")
    if not joints_sec:
        fails.append(f"{CHAIN_MAP}: missing non-empty '## Joint-by-joint alignment' section")
    else:
        table_rows = []
        for ln in joints_sec.splitlines():
            s = ln.strip()
            if not s.startswith("|"):
                continue
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not cells or all(set(c) <= {"-", ":"} for c in cells):
                continue
            table_rows.append(cells)
        # Skip header row if present
        data_rows = table_rows[1:] if len(table_rows) >= 2 else []
        if data_rows:
            missing_basis = [
                r[0] or f"row {i}"
                for i, r in enumerate(data_rows, 1)
                if not re.search(r"\b(tested|descriptive)\b", " ".join(r), re.I)
            ]
            if missing_basis:
                fails.append(
                    f"{CHAIN_MAP}: '## Joint-by-joint alignment' row(s) missing evidential basis "
                    f"('tested' or 'descriptive'): {', '.join(missing_basis[:10])}"
                )
        elif not re.search(r"\b(tested|descriptive)\b", joints_sec, re.I):
            fails.append(f"{CHAIN_MAP}: '## Joint-by-joint alignment' must record each joint's "
                         "evidential basis ('tested' or 'descriptive')")
    if not assess_sec:
        fails.append(f"{CHAIN_MAP}: missing non-empty '## Joined-up chain assessment' section")


SENS_COLS = ("variant_class", "stacked_from", "causal_timing", "perturbation_group")
VARIANT_CLASSES = ("baseline", "correction", "inference", "single_change",
                   "stacked", "subsample", "external_data")
CAUSAL_TIMINGS = ("pre_treatment", "contemporaneous", "post_treatment", "na")
_CFP_NOTE_RE = re.compile(
    r"\bcfp\b|cinelli|model\s*\d+|mediator|collider|confounder|neutral\s+control|"
    r"orthogonal|back-?door|exogenous\s+shock|geopolitical\s+shock|"
    r"causal\s*(?:graph|model|role|path|diagram)",
    re.I,
)
_DESIGN_PARTITION_RE = re.compile(
    r"design[- ]partition|stated[- ]partition|paper(?:'s)?[- ]partition|"
    r"explicit[- ]partition|design[- ]split",
    re.I,
)
_LOO_OR_DATA_EXEMPT_RE = re.compile(
    r"single[- ]unit|leave[- ]one[- ]out|\bloo\b|drop[- ]one|single[- ]country|"
    r"single[- ]observation|measured[- ]only|data[- ]quality|non[- ]imputed|"
    r"source[- ]only|complete[- ]case",
    re.I,
)
_INTERACTION_TEST_RE = re.compile(
    r"interact|gelman[- ]stern|difference[- ]test|between[- ]group|"
    r"slope[- ]diff|subgroup[- ]diff|common[- ]ratio",
    re.I,
)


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
    """Exact spec_id, delimited-prefix spec_id, and unique-only artifact indices."""
    by_spec = {}
    by_spec_prefix = {}
    art_rows = {}
    for r in rrows:
        sid = field(r, "spec_id")
        if sid:
            if sid not in by_spec:
                by_spec[sid] = r
            pref = SPEC_SPLIT.split(sid, 1)[0].strip()
            if pref and pref != sid and pref not in by_spec_prefix:
                by_spec_prefix[pref] = r
        art = field(r, "artifact")
        if art:
            art_rows.setdefault(art, []).append(r)
    unique_by_art = {art: rows[0] for art, rows in art_rows.items() if len(rows) == 1}
    return by_spec, by_spec_prefix, unique_by_art


def _match_result_row(row, by_spec, by_spec_prefix, unique_by_art):
    rid = field(row, "id", "check_id")
    if rid and rid in by_spec:
        return by_spec[rid]
    if rid and rid in by_spec_prefix:
        return by_spec_prefix[rid]
    for ap in paths(row, "artifact"):
        if ap in unique_by_art:
            return unique_by_art[ap]
    return None


def _row_numeric_flags(row, rrow, vc, base_by_fam):
    """Return list of Check 13 numeric warning strings for a single matched row."""
    flags = []
    if not rrow:
        return flags
    b1 = _to_float(rrow.get("estimate"))
    se1 = _to_float(rrow.get("std_error"))
    p1 = _to_float(rrow.get("p_value"))
    lo = _to_float(rrow.get("ci_low"))
    hi = _to_float(rrow.get("ci_high"))
    b0 = _to_float(rrow.get("published_estimate"))
    se0 = _to_float(rrow.get("published_se"))
    fam = field(row, "family")
    if (b0 is None or se0 is None) and fam in base_by_fam:
        fb0, fse0 = base_by_fam[fam]
        if b0 is None:
            b0 = fb0
        if se0 is None:
            se0 = fse0
    if (lo is None or hi is None) and b1 is not None and se1 is not None and se1 > 0:
        lo = b1 - 1.96 * se1
        hi = b1 + 1.96 * se1
    nonsig = ((p1 is not None and p1 > 0.05)
              or (p1 is None and lo is not None and hi is not None and lo <= 0.0 <= hi))
    if not nonsig:
        return flags
    if vc in ("single_change", "stacked", "subsample", "external_data"):
        if b0 is not None and lo is not None and hi is not None and lo <= b0 <= hi:
            flags.append(
                f"95% CI [{lo:g}, {hi:g}] covers baseline {b0:g} — "
                "uninformative/inconclusive, never 'collapses' or 'refuted'"
            )
        if (b0 is not None and abs(b0) > 0 and se0 is not None and se0 > 0
                and b1 is not None and se1 is not None
                and abs(b1 / b0) >= 0.75 and (se1 / se0) > 1.25):
            flags.append(
                f"significance loss driven mainly by SE inflation "
                f"(SE ratio {se1 / se0:.2f}×, coef ratio {b1 / b0:.2f}×) — "
                "report as precision loss, not collapse"
            )
    elif vc == "inference":
        if lo is not None and hi is not None and se0 is not None and se0 > 0:
            w = hi - lo
            if w > 12 * se0 and (b0 is None or abs(b0) == 0 or w > 2.5 * abs(b0)):
                flags.append(
                    f"extreme CI width {w:g} ({w / se0:.1f}× baseline SE) — "
                    "check df/power collapse; never cite as zero effect"
                )
    return flags


def sensitivity_discipline_check(mcols, mrows, rrows, fails, warns):
    """Check 13: sensitivity-discipline metadata, parent decomposition, CFP notes, and precision flags."""
    have = set(mcols)
    if not (have & set(SENS_COLS)):
        warns.append(
            "manifest uses legacy schema without sensitivity-discipline columns "
            "(variant_class, stacked_from, causal_timing, perturbation_group)"
        )
        return

    by_id = {}
    for i, r in enumerate(mrows, 2):
        rid = field(r, "id", "check_id") or f"row {i}"
        by_id[rid] = r

    by_spec, by_spec_prefix, unique_by_art = _build_result_index(rrows)

    # Family-level baseline fallback for published_estimate / published_se
    base_by_fam = {}
    for r in mrows:
        if field(r, "variant_class").lower() == "baseline":
            fam = field(r, "family")
            rr = _match_result_row(r, by_spec, by_spec_prefix, unique_by_art)
            if fam and rr and fam not in base_by_fam:
                b0 = _to_float(rr.get("published_estimate"))
                if b0 is None:
                    b0 = _to_float(rr.get("estimate"))
                se0 = _to_float(rr.get("published_se"))
                if se0 is None:
                    se0 = _to_float(rr.get("std_error"))
                if b0 is not None or se0 is not None:
                    base_by_fam[fam] = (b0, se0)

    # Pre-index rows carrying an interaction / Gelman-Stern test by perturbation_group and family
    inter_groups = set()
    inter_fams = set()
    for r in mrows:
        st = field(r, "state", "status").lower()
        if st not in DONE:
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
        rid = field(row, "id", "check_id") or f"row {i}"
        st = field(row, "state", "status").lower()
        role = field(row, "row_role").lower()
        vc_raw = field(row, "variant_class")
        vc = vc_raw.lower()
        ct_raw = field(row, "causal_timing")
        ct = ct_raw.lower()
        sf_ids = _split_ids(row.get("stacked_from"))
        pg = field(row, "perturbation_group")
        if pg.lower() == NA:
            pg = ""
        blob = " ".join(field(row, c) for c in ("spec", "hypothesis", "notes"))

        if vc_raw:
            enum_check(rid, "variant_class", vc_raw, VARIANT_CLASSES, {}, fails, warns)
        if ct_raw:
            enum_check(rid, "causal_timing", ct_raw, CAUSAL_TIMINGS, {}, fails, warns)

        # Dangling stacked_from parent IDs
        for pid in sf_ids:
            if pid not in by_id:
                fails.append(f"{rid}: stacked_from parent '{pid}' not found in battery-manifest.csv")

        # Stacked variants require >= 2 parents in manifest and results.csv
        if vc == "stacked" and (st in DONE or role == "verdict-bearing"):
            if len(sf_ids) < 2:
                fails.append(
                    f"{rid}: variant_class='stacked' requires >= 2 single-component parent IDs "
                    f"in stacked_from (got {len(sf_ids)})"
                )
            for pid in sf_ids:
                if pid in by_id:
                    pr = _match_result_row(by_id[pid], by_spec, by_spec_prefix, unique_by_art)
                    if pr is None:
                        fails.append(
                            f"{rid}: stacked_from parent '{pid}' has no matching row in results.csv"
                        )

        # Nested subsample inside subsample barred as verdict-bearing unless paper-stated partition
        if vc == "subsample" and role == "verdict-bearing":
            sub_parents = [pid for pid in sf_ids
                           if pid in by_id and field(by_id[pid], "variant_class").lower() == "subsample"]
            if sub_parents and not _DESIGN_PARTITION_RE.search(blob):
                fails.append(
                    f"{rid}: verdict-bearing subsample nested inside subsample parent(s) "
                    f"{', '.join(sub_parents)} without a paper-stated design partition"
                )

        # Causal timing and Cinelli-Forney-Pearl annotation
        if st in DONE and vc in ("single_change", "stacked") and "causal_timing" in have and not ct_raw:
            warns.append(
                f"{rid}: blank causal_timing on {vc} row — record pre_treatment, "
                "contemporaneous, post_treatment, or na"
            )
        if st in DONE and ct in ("post_treatment", "contemporaneous") and vc not in ("baseline", "correction", "inference"):
            if not _CFP_NOTE_RE.search(blob):
                msg = (f"{rid}: causal_timing='{ct}' reviewer-added control lacks a "
                       "causal-model / Cinelli–Forney–Pearl note")
                if role == "verdict-bearing":
                    fails.append(msg)
                else:
                    warns.append(msg)

        # Numeric precision-loss and CI-cover diagnostics on results.csv
        if st in DONE and vc:
            rrow = _match_result_row(row, by_spec, by_spec_prefix, unique_by_art)
            for fl in _row_numeric_flags(row, rrow, vc, base_by_fam):
                warns.append(f"Check 13 ({rid}): {fl}")

        # Multi-unit subsample without paired interaction / Gelman-Stern test
        if st in DONE and vc == "subsample" and role == "verdict-bearing":
            if not _LOO_OR_DATA_EXEMPT_RE.search(blob):
                fam = field(row, "family")
                has_pair = (pg in inter_groups if pg else False) or (fam in inter_fams if fam else False)
                if not has_pair:
                    warns.append(
                        f"Check 13 ({rid}): multi-unit subsample row has no paired interaction "
                        "or Gelman–Stern difference test in its perturbation_group or family"
                    )


def resolve_layout(root, rel, default):
    """Three-stage path (v0.5 on); fall back to the legacy analysis/fragility/ twin when only
    that exists (and the caller did not pass an explicit path)."""
    if rel != default or (root / rel).exists():
        return rel, False
    legacy = str(Path(LEGACY_DIR) / Path(rel).name)
    if (root / legacy).exists():
        return legacy, True
    return rel, False


RUN_STATUS = re.compile(r"\b(COMPLETE|INTERIM|BLOCKED)\b")


def status_agreement_check(root, fails):
    """Check 14: SYNTHESIS.md's status and HANDOFF.md's status agree."""
    syn, hand = root / SYNTHESIS, root / "HANDOFF.md"
    if not (syn.is_file() and hand.is_file()):
        return
    hm = re.search(r"(?mi)^\s*status\s*:\s*`?(COMPLETE|INTERIM|BLOCKED)\b",
                   hand.read_text(encoding="utf-8", errors="replace"))
    text = syn.read_text(encoding="utf-8", errors="replace")
    sec = re.search(r"(?ms)^##\s+Status\b(.*?)(?=^##\s|\Z)", text)
    sm = RUN_STATUS.search(sec.group(1)) if sec else None
    if hm and sm and hm.group(1).upper() != sm.group(1):
        fails.append(f"{SYNTHESIS} says {sm.group(1)} under ## Status but "
                     f"HANDOFF.md says {hm.group(1).upper()} — set both to "
                     "the same status, so the run has one answer to whether "
                     "it is finished")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--manifest", default=DEFAULTS["manifest"])
    ap.add_argument("--results", default=DEFAULTS["results"])
    ap.add_argument("--ledger", default=DEFAULTS["ledger"])
    ap.add_argument("--require-chain-map", action="store_true",
                    help="fail if analysis/claims/chain-map.md is absent even before claims artifacts exist")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    fails, warns = [], []

    legacy = False
    for opt in ("manifest", "results", "ledger"):
        rel, fell = resolve_layout(root, getattr(a, opt), DEFAULTS[opt])
        setattr(a, opt, rel)
        legacy = legacy or fell
    if legacy:
        print(f"NOTE legacy layout: {LEGACY_DIR}/")

    mrows, mcols, err = load_csv(root / a.manifest)
    if err:
        print(f"FAIL {err}"); return 1
    if not mrows:
        print(f"FAIL {a.manifest}: header but no data rows — an empty battery is not coverage")
        return 1
    rrows, _, err = load_csv(root / a.results)
    if err:
        fails.append(f"{err} — every artifact-bearing row needs a results.csv row")
        rrows = []
    schema_check(mcols, mrows, fails, warns)

    res_artifacts = {field(r, "artifact") for r in rrows if field(r, "artifact")}
    res_specs = {field(r, "spec_id") for r in rrows if field(r, "spec_id")}
    res_spec_prefixes = {
        SPEC_SPLIT.split(s, 1)[0].strip() for s in res_specs
        if SPEC_SPLIT.search(s)
    }

    for i, row in enumerate(mrows, 2):
        rid = field(row, "id", "check_id") or f"row {i}"
        state = field(row, "state", "status").lower()
        art = ";".join(paths(row, "artifact"))   # NA ⇒ no artifact

        # 1 — done-class ⇒ real artifact(s)
        if state in DONE:
            if not art:
                fails.append(f"{rid}: state={state} with no artifact")
            else:
                for ap_ in paths(row, "artifact"):
                    p = (root / ap_).resolve()
                    if not p.is_file() or p.stat().st_size == 0:
                        fails.append(f"{rid}: artifact '{ap_}' missing or empty")
        # 2 — artifact ⇒ results row (any of the joined paths counts; skipped for superseded/withdrawn)
        if (art and state not in ("superseded", "withdrawn")
                and not set(paths(row, "artifact")) & res_artifacts
                and rid not in res_specs and rid not in res_spec_prefixes):
            fails.append(f"{rid}: artifact '{art}' has no results.csv row")
        # 4 — variant rows ⇒ patch + moments (each ';'-joined file real when done)
        if field(row, "variant_of") and state in DONE:
            for col in ("patch", "moments"):
                pvals = paths(row, col)
                if not pvals:
                    fails.append(f"{rid}: variant of {row['variant_of']} has no {col}:")
                for v in pvals:
                    if not (root / v).resolve().is_file():
                        fails.append(f"{rid}: {col} '{v}' missing")
            for mp in paths(row, "moments"):
                mpf = (root / mp).resolve()
                if mpf.is_file():
                    flag = moments_flag(mpf)
                    if flag:
                        warns.append(f"{rid}: {flag} — explain or quarantine the row")
        # 7 — unvalidated with nothing to validate
        if field(row, "validity") == "unvalidated" and not (field(row, "patch") or field(row, "moments")):
            warns.append(f"{rid}: validity=unvalidated with no patch/moments — nothing to validate")

    # 3 — consumer coverage, both directions: declared consumers must have
    # rows, and rows' ledger_items must sit inside the declared consumers.
    declared = dict(ledger_consumers(root / a.ledger))
    for item, consumers in declared.items():
        covered = {field(r, "consumer", "family") for r in mrows
                   if field(r, "ledger_item") == item}
        for c in consumers or []:
            if c not in covered:
                fails.append(f"ledger {item}: consumer '{c}' has no manifest row")
    for i, row in enumerate(mrows, 2):
        li = field(row, "ledger_item")
        if not li:
            continue
        rid = field(row, "id", "check_id") or f"row {i}"
        if li not in declared or declared[li] is None:
            fails.append(f"{rid}: ledger_item '{li}' has no consumers: line — declare the set or 'none'")
        else:
            cons = field(row, "consumer", "family")
            if cons not in declared[li]:
                fails.append(f"{rid}: consumer '{cons or '∅'}' not in ledger {li} consumers: {declared[li]}")

    # 5 — same-estimand disagreement (within-run consensus).
    # Skip intentional robustness variants (single_change/stacked/subsample/external_data)
    # and superseded/withdrawn rows so sensitivity variants sharing an estimand_id do not
    # trigger false "defective variant" warnings.
    manifest_meta_by_id = {
        field(r, "id", "check_id"): (
            field(r, "variant_class").lower(),
            field(r, "state", "status").lower(),
        )
        for r in mrows if field(r, "id", "check_id")
    }
    groups = {}
    for r in rrows:
        eid = field(r, "estimand_id")
        sid = field(r, "spec_id")
        if sid:
            meta = manifest_meta_by_id.get(sid) or manifest_meta_by_id.get(
                SPEC_SPLIT.split(sid, 1)[0].strip()
            )
            if meta:
                vc_, st_ = meta
                if vc_ in ROBUSTNESS_CLASSES or st_ in ("superseded", "withdrawn"):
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

    # 8, 9, 10, 11, 12, 13 — completeness, ledger/synthesis sync, chain map, sensitivity discipline
    fired_mods = module_walk_check(root, fails)
    robustness_check(root, fails, warns)
    assumption_check(root, fired_mods, fails, warns)          # 10
    claim_ledger_sync_check(root, fails, warns)               # 11
    chain_map_check(root, a.require_chain_map, fails)         # 12
    sensitivity_discipline_check(mcols, mrows, rrows, fails, warns)  # 13
    status_agreement_check(root, fails)                       # 14

    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    print(f"{'FAIL' if fails else 'PASS'} — {len(fails)} fail(s), {len(warns)} warn(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
