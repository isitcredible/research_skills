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
   resolving to real files.
8. Module walk (`analysis/code-and-data/module-walk.md`) exists. Every fired
   module has a non-empty report (not a not-applicable stub); every non-fired
   module gives its reason (3+ words) on its walk row.
9. Robustness-claims ledger (`analysis/paper/robustness-claims.csv`) exists,
   and every row carries a valid `classification` and `evidence` (or one
   `NONE_FOUND` row naming the search stems).
10. Assumption ledger (`analysis/code-and-data/assumption-ledger.csv`), when
    `whimsical-assumptions-diagnostics` fires or the file exists, has valid
    enums, existing `artifact` paths, `warrant_source`, and consistent rulings.
11. Claim ledger (`analysis/claims/claim-ledger.csv`). Single source of truth
    for claim grades: unique `claim_id`s, valid `centrality`, `holds`, and
    `ground` (`error`/`reach` for non-holding rows; `none` for `holds`);
    required once `SYNTHESIS.md` exists; no `provisional` rows while
    `HANDOFF.md` status is `COMPLETE`.
12. Chain map (`analysis/claims/chain-map.md`), required once claims runs (or
    `--require-chain-map`): valid `Status: NOT_APPLICABLE — <reason>` stub, or
    non-empty `## Causal chain`, `## Joint-by-joint alignment` (with `tested`
    or `descriptive` basis per row), and `## Joined-up chain assessment`.
13. Sensitivity discipline (`variant_class`, `stacked_from`, `causal_timing`,
    `perturbation_group`): FAILs on dangling/missing `stacked_from` parents,
    nested verdict-bearing `subsample` without a paper-stated design partition,
    or unannotated verdict-bearing `post_treatment`/`contemporaneous` controls;
    WARNs on baseline-covering CIs, SE inflation, extreme CI width, and
    multi-unit subsamples lacking a paired interaction or Gelman–Stern test.
14. Status agreement: `HANDOFF.md` `status:` agrees with `SYNTHESIS.md`
    `## Status`.

Checks (WARN = printed, exit 0):

5. Same-`estimand_id` non-robustness rows in results.csv disagreeing > 3·max(SE).
6. Variant `moments` JSON whose outcome mean shifts >10× or >10 SD from baseline.
7. `unvalidated` rows with no `patch`/`moments` pointer.

Usage:
    python3 check_manifest.py [--root <job root>] [--manifest PATH] [--results PATH]
Exit 0 = clean or warnings only; 1 = FAILs present.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

DONE = {"done", "nonreproduced", "proxy"}
STATES = ("done", "NONREPRODUCED", "PROXY", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE",
          "superseded", "withdrawn")
SPEC_SPLIT = re.compile(r"[:\s/(\[]")
ROBUSTNESS_CLASSES = {"single_change", "stacked", "subsample", "external_data"}
VALIDITY = ("clean", "unvalidated", "invalid")
ROW_ROLES = ("verdict-bearing", "rebuttal")
REQUIRED_COLS = ("id", "family", "hypothesis", "spec", "artifact", "seed",
                 "state", "validity", "row_role")
NONEMPTY_COLS = ("id", "family", "hypothesis", "spec", "state", "validity", "row_role")
NA = "na"

DEFAULTS = {
    "manifest": "analysis/code-and-data/battery-manifest.csv",
    "results": "analysis/code-and-data/results.csv",
}
MODULE_WALK = "analysis/code-and-data/module-walk.md"
ROBUSTNESS = "analysis/paper/robustness-claims.csv"
ASSUMPTIONS = "analysis/code-and-data/assumption-ledger.csv"
WHIMSY = "whimsical-assumptions-diagnostics"
CLAIM_LEDGER = "analysis/claims/claim-ledger.csv"
CHAIN_MAP = "analysis/claims/chain-map.md"
SYNTHESIS = "SYNTHESIS.md"
POST_CD_MARKERS = ("analysis/claims/claim-ledger.csv", "review/claims-REPORT.md", "SYNTHESIS.md")

NA_STUB = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE[*_`]*[ \t]*[—–:-]+[ \t]*\w", re.M)
NA_BARE = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE\b", re.M)
RUN_STATUS = re.compile(r"\b(COMPLETE|INTERIM|BLOCKED)\b")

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
    r"single[- ]unit|leave[- ]one[- ]out|\bloo\b|drop[- ]one|single[- ]country|"
    r"single[- ]observation|measured[- ]only|data[- ]quality|non[- ]imputed|"
    r"source[- ]only|complete[- ]case", re.I,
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


def moments_flag(path):
    try:
        data = json.loads(path.read_text())
        b, v = data["baseline"], data["variant"]
        mb, mv = float(b["outcome_mean"]), float(v["outcome_mean"])
        sd = float(b["outcome_sd"])
        if abs(mb) > 0 and (sd <= 0 or abs(mb) >= 0.05 * sd) and abs(mv / mb) > 10:
            return f"variant outcome mean {mv:g} is {abs(mv/mb):.0f}× baseline {mb:g}"
        if sd > 0 and abs(mv - mb) > 10 * sd:
            return f"variant outcome mean moved {abs(mv-mb)/sd:.0f} SD from baseline"
    except Exception:
        return None
    return None


def module_walk_check(root, fails):
    """Check 8: fired modules have reports; non-fired modules give a reason on their row."""
    walk = root / MODULE_WALK
    if not walk.is_file():
        fails.append(f"{MODULE_WALK} missing — the module-dispatch walk is a required artifact")
        return set()
    seen = 0
    fired_mods = set()
    header = reason_cols = None
    for line in walk.read_text(errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            header = reason_cols = None
            continue
        cells = _split_md_row(line)
        if cells and all(_MD_SEP_CELL.match(c.replace(" ", "")) for c in cells if c):
            continue
        mods = [m.lower() for c in cells for m in re.findall(r"\b([a-z][a-z-]*-diagnostics)\b", c, re.I)]
        flags = [re.sub(r"[*_`]", "", c).strip().lower() for c in cells]
        not_fired_idx = next((i for i, f in enumerate(flags)
                              if f in ("no", "not fired", "not applicable", "na", "n/a")), None)
        fired_idx = next((i for i, f in enumerate(flags)
                          if f in ("yes", "gap") or ("fire" in f and not f.startswith("not"))), None)
        if not_fired_idx is not None:
            flag_idx, fired = not_fired_idx, False
        elif fired_idx is not None:
            flag_idx, fired = fired_idx, True
        else:
            flag_idx = fired = None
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
            if reason_cols:
                check_idxs = [i for i in reason_cols if i < len(cells)]
            else:
                mod_idx = next((i for i, c in enumerate(cells)
                                if re.search(r"\b[a-z][a-z-]*-diagnostics\b", c, re.I)), None)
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


def claim_ledger_check(root, fails, warns):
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
    if ground_key is None:
        fails.append(f"{CLAIM_LEDGER}: missing required 'ground' column (error, reach, none)")
        return

    seen = set()
    provisional_ids = []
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
        if status_key and (r.get(status_key) or "").strip().lower() == "provisional":
            provisional_ids.append(cid)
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
        graw = (r.get(ground_key) or "").strip()
        g = re.sub(r"[*_`]", "", graw).strip().lower()
        if h == "holds":
            if g != "none":
                fails.append(f"{CLAIM_LEDGER} {cid}: holds='holds' must have ground='none', got '{graw}'")
        elif h in ("narrower", "not established"):
            if g not in ("error", "reach"):
                fails.append(f"{CLAIM_LEDGER} {cid}: holds='{h}' requires ground in {{error, reach}}, got '{graw}'")

    hp = root / "HANDOFF.md"
    handoff_complete = False
    if hp.is_file():
        hm = re.search(r"(?mi)^\s*status\s*:\s*`?(COMPLETE|INTERIM|BLOCKED)\b",
                       hp.read_text(encoding="utf-8", errors="replace"))
        handoff_complete = bool(hm and hm.group(1).upper() == "COMPLETE")
    if provisional_ids:
        if handoff_complete:
            fails.append(f"{CLAIM_LEDGER}: provisional row(s) {', '.join(sorted(provisional_ids))} "
                         "cannot remain while HANDOFF.md status is COMPLETE")
        else:
            warns.append(f"{CLAIM_LEDGER}: provisional row(s) {', '.join(sorted(provisional_ids))} "
                         "awaiting verdict re-run")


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
        table_rows = []
        for ln in joints_sec.splitlines():
            s = ln.strip()
            if not s.startswith("|"):
                continue
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not cells or all(set(c) <= {"-", ":"} for c in cells):
                continue
            table_rows.append(cells)
        data_rows = table_rows[1:] if len(table_rows) >= 2 else []
        if data_rows:
            missing_basis = [
                r[0] or f"row {i}" for i, r in enumerate(data_rows, 1)
                if not re.search(r"\b(tested|descriptive)\b", " ".join(r), re.I)
            ]
            if missing_basis:
                fails.append(f"{CHAIN_MAP}: '## Joint-by-joint alignment' row(s) missing evidential basis "
                             f"('tested' or 'descriptive'): {', '.join(missing_basis[:10])}")
        elif not re.search(r"\b(tested|descriptive)\b", joints_sec, re.I):
            fails.append(f"{CHAIN_MAP}: '## Joint-by-joint alignment' must record each joint's "
                         "evidential basis ('tested' or 'descriptive')")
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


def _row_numeric_flags(row, rrow, vc, base_by_fam, base_by_est=None):
    flags = []
    if not rrow:
        return flags
    b1, se1 = _to_float(rrow.get("estimate")), _to_float(rrow.get("std_error"))
    p1 = _to_float(rrow.get("p_value"))
    lo, hi = _to_float(rrow.get("ci_low")), _to_float(rrow.get("ci_high"))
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
    if (lo is None or hi is None) and b1 is not None and se1 is not None and se1 > 0:
        lo, hi = b1 - 1.96 * se1, b1 + 1.96 * se1
    nonsig = ((p1 is not None and p1 > 0.05)
              or (p1 is None and lo is not None and hi is not None and lo <= 0.0 <= hi))
    if not nonsig:
        return flags
    if vc in ("single_change", "stacked", "subsample", "external_data"):
        if b0 is not None and lo is not None and hi is not None and lo <= b0 <= hi:
            flags.append(f"95% CI [{lo:g}, {hi:g}] covers baseline {b0:g} — "
                         "uninformative/inconclusive, never 'collapses' or 'refuted'")
        if (b0 is not None and abs(b0) > 0 and se0 is not None and se0 > 0
                and b1 is not None and se1 is not None
                and abs(b1 / b0) >= 0.75 and (se1 / se0) > 1.25):
            flags.append(f"significance loss driven mainly by SE inflation "
                         f"(SE ratio {se1 / se0:.2f}×, coef ratio {b1 / b0:.2f}×) — "
                         "report as precision loss, not collapse")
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

    base_by_fam, base_by_est = {}, {}
    for r in mrows:
        if field(r, "variant_class").lower() == "baseline":
            fam = field(r, "family")
            rr = _match_result_row(r, by_spec, by_spec_prefix, unique_by_art)
            if rr:
                b0 = _to_float(rr.get("published_estimate"))
                b0 = _to_float(rr.get("estimate")) if b0 is None else b0
                se0 = _to_float(rr.get("published_se"))
                se0 = _to_float(rr.get("std_error")) if se0 is None else se0
                est = field(rr, "estimand_id")
                unit = field(rr, "scale_unit")
                if b0 is not None or se0 is not None:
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
        if vc == "stacked" and (st in DONE or role == "verdict-bearing"):
            if len(sf_ids) < 2:
                fails.append(f"{rid}: variant_class='stacked' requires >= 2 single-component parent IDs "
                             f"in stacked_from (got {len(sf_ids)})")
            for pid in sf_ids:
                if pid in by_id and _match_result_row(by_id[pid], by_spec, by_spec_prefix, unique_by_art) is None:
                    fails.append(f"{rid}: stacked_from parent '{pid}' has no matching row in results.csv")
        if vc == "subsample" and role == "verdict-bearing":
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
                     f"HANDOFF.md says {hm.group(1).upper()} — set both to the same status")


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

    fired_mods = module_walk_check(root, fails)
    robustness_check(root, fails, warns)
    assumption_check(root, fired_mods, fails, warns)
    claim_ledger_check(root, fails, warns)
    chain_map_check(root, a.require_chain_map, fails)
    sensitivity_discipline_check(mcols, mrows, rrows, fails, warns)
    status_agreement_check(root, fails)

    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    print(f"{'FAIL' if fails else 'PASS'} — {len(fails)} fail(s), {len(warns)} warn(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
