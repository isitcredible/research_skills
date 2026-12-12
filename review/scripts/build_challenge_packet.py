#!/usr/bin/env python3
"""build_challenge_packet.py — assemble the challenge stage's evidence under test.

The challenge agent must get the evidence under test from a source that never
saw the work: this script, not the coordinator, builds it, mechanically, from
the files on disk. It writes `work/challenge/evidence-under-test.md` with:

1. The claim ledger (`analysis/claims/claim-ledger.csv`), verbatim, in a
   fenced CSV block — every row, or only the `--rows` given for one group of
   result families.
2. Every finding in the stage and module reports: each `### ` heading under a
   report's `## Findings` section, with its line number and its `bears on:`
   and `evidence:` lines. Reports read: `review/paper-REPORT.md`,
   `review/code-and-data-REPORT.md`, `review/claims-REPORT.md`, then every
   `analysis/code-and-data/*-REPORT.md` that is not a NOT_APPLICABLE stub.
   The full text stays in the reports; the agent opens them.
3. Every calculation the review built itself: each battery-manifest row with
   a `variant_of`, `patch` or `moments` entry, `validity` `unvalidated`, or a
   `chain*` family (chain-alignment checks), with its spec, artifact, patch,
   moments, state and validity.
4. The chain map (`analysis/claims/chain-map.md`): its `### ` findings under
   `## Findings` and its verbatim `## Joined-up chain assessment` paragraph
   (or a note when marked `NOT_APPLICABLE` or missing).

Usage:
    python3 build_challenge_packet.py [--root <job root>] [--out PATH]
        [--ledger PATH] [--rows CL01,CL02,...]

Exit 1 when the claim ledger is missing or empty, or a requested row is
absent: there is nothing to challenge, and a packet without it would look
complete.
"""
import argparse
import csv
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
FIELD = re.compile(r"^\s*(bears on|evidence)\s*:", re.I)
SENS_COLS = ("variant_class", "stacked_from", "causal_timing", "perturbation_group")
SPEC_SPLIT = re.compile(r"[:\s/(\[]")
ALT_FINDINGS_H2 = re.compile(r"^##\s+(?:what\b.*\bfound|checks?\b.*\bfound|results?)\b", re.I)
BOILERPLATE_H2 = re.compile(
    r"^##\s+(?:status|leads|coverage|summary|scope|overview|notes?|methods?|"
    r"not\s+applicable|battery|data|introduction|references?|execution|timings?|"
    r"software|provenance|inventory)\b", re.I
)
FINDING_ID_HEAD = re.compile(r"^([A-Z]{1,4}\d+[A-Za-z0-9._-]*)(?:[\s.:—–-]|$)")
NON_ACTIVE_STATES = {"superseded", "withdrawn", "not_applicable"}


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

    base_by_fam = {}
    for r in pool:
        if (r.get("variant_class") or "").strip().lower() == "baseline":
            fam = (r.get("family") or "").strip()
            rr = match_r(r)
            if fam and rr and fam not in base_by_fam:
                b0 = _f(rr.get("published_estimate"))
                if b0 is None:
                    b0 = _f(rr.get("estimate"))
                se0 = _f(rr.get("published_se"))
                if se0 is None:
                    se0 = _f(rr.get("std_error"))
                base_by_fam[fam] = (b0, se0)

    def row_flags(m, rr, vc):
        fl = []
        if not rr:
            return fl
        b1, se1, p1 = _f(rr.get("estimate")), _f(rr.get("std_error")), _f(rr.get("p_value"))
        lo, hi = _f(rr.get("ci_low")), _f(rr.get("ci_high"))
        b0, se0 = _f(rr.get("published_estimate")), _f(rr.get("published_se"))
        fam = (m.get("family") or "").strip()
        if (b0 is None or se0 is None) and fam in base_by_fam:
            fb0, fse0 = base_by_fam[fam]
            b0 = b0 if b0 is not None else fb0
            se0 = se0 if se0 is not None else fse0
        if (lo is None or hi is None) and b1 is not None and se1 is not None and se1 > 0:
            lo, hi = b1 - 1.96 * se1, b1 + 1.96 * se1
        nonsig = (p1 is not None and p1 > 0.05) or (p1 is None and lo is not None and hi is not None and lo <= 0 <= hi)
        if nonsig and vc in ("single_change", "stacked", "subsample", "external_data"):
            if b0 is not None and lo is not None and hi is not None and lo <= b0 <= hi:
                fl.append(f"CI [{lo:g},{hi:g}] covers b0={b0:g}")
            if b0 and se0 and b1 is not None and se1 is not None and abs(b1 / b0) >= 0.75 and (se1 / se0) > 1.25:
                fl.append(f"SE inflation ({se1/se0:.2f}x; coef {b1/b0:.2f}x)")
        elif nonsig and vc == "inference" and lo is not None and hi is not None and se0 and se0 > 0:
            w = hi - lo
            if w > 12 * se0 and (not b0 or w > 2.5 * abs(b0)):
                fl.append(f"wide CI ({w:g} = {w/se0:.1f}x SE0)")
        parents = [x.strip() for x in (m.get("stacked_from") or "").split(";")
                   if x.strip() and x.strip().lower() != "na"]
        if nonsig and vc == "stacked" and parents:
            pps = []
            for pid in parents:
                if pid in by_id:
                    pr = match_r(by_id[pid])
                    pp = _f(pr.get("p_value")) if pr else None
                    if pp is not None:
                        pps.append(pp)
            if pps and (
                all(pp <= 0.05 for pp in pps)
                or (all(pp <= 0.10 for pp in pps) and (p1 is None or p1 > 0.10))
            ):
                fl.append("stacked-only null (parents stay <=0.05/0.10)")
        if vc == "subsample" and any(
            pid in by_id and (by_id[pid].get("variant_class") or "").strip().lower() == "subsample"
            for pid in parents
        ):
            fl.append("nested subsample")
        return fl

    sens_rows = []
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
        fl = row_flags(r, rr, vc)
        is_sens = (
            (role == "verdict-bearing" and vc in ("single_change", "stacked", "subsample", "external_data"))
            or bool(fl)
            or bool((r.get("stacked_from") or "").strip() and (r.get("stacked_from") or "").strip().lower() != "na")
        )
        if not is_sens:
            continue
        parents = [x.strip() for x in (r.get("stacked_from") or "").split(";")
                   if x.strip() and x.strip().lower() != "na"]
        parent_str = "; ".join(
            f"{pid} ({_fmt_res(match_r(by_id[pid])) if pid in by_id else 'MISSING'})"
            for pid in parents
        ) if parents else "—"
        sens_rows.append((
            rid,
            (r.get("family") or "").strip(),
            vc or "—",
            (r.get("causal_timing") or "").strip() or "—",
            pg or "—",
            _fmt_res(rr),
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
        hdr = ("id", "family", "variant_class", "causal_timing", "perturbation_group",
               "result", "stacked_from parents", "flags")
        out += ["| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
        for row_t in sens_rows:
            out.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in row_t) + " |")
        out.append("")

    if pg_map:
        out += ["#### Perturbation-group survival summary", "",
                "| perturbation_group | total (m) | weakened | surviving (p<=0.05) | strengthened | no p, CI, or SE | member rows |",
                "|---|---|---|---|---|---|---|"]
        for pg, items in sorted(pg_map.items()):
            weak = surv = streng = unknown = 0
            descs = []
            for rid, m, rr in items:
                b1 = _f(rr.get("estimate")) if rr else None
                p1 = _f(rr.get("p_value")) if rr else None
                b0 = _f(rr.get("published_estimate")) if rr else None
                fam = (m.get("family") or "").strip()
                if b0 is None and fam in base_by_fam:
                    b0 = base_by_fam[fam][0]
                lo = _f(rr.get("ci_low")) if rr else None
                hi = _f(rr.get("ci_high")) if rr else None
                is_sig = (p1 <= 0.05) if p1 is not None else (
                    (lo is not None and hi is not None and not (lo <= 0 <= hi))
                    if (lo is not None and hi is not None) else None
                )
                se = _f(rr.get("std_error")) if rr else None
                if is_sig is None and b1 is not None and se:
                    is_sig = abs(b1 / se) > 1.96
                if is_sig is None:
                    unknown += 1
                if is_sig is True:
                    if b0 is not None and b1 is not None and (b1 * b0 > 0) and abs(b1) > abs(b0):
                        streng += 1
                    else:
                        surv += 1
                elif is_sig is False:
                    weak += 1
                descs.append(f"{rid}: {_fmt_res(rr)}")
            out.append(
                f"| {pg} | {len(items)} | {weak} | {surv} | {streng} | {unknown} | "
                + "; ".join(descs).replace("|", "\\|") + " |"
            )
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


def findings(path):
    """(line, heading, [field lines]) for each ### block under ## Findings.

    When a report uses a heading other than literal `## Findings` (such as
    `## What the checks found`), fall back to `### ` blocks under alternate
    finding/result headings or ID/field-tagged `### ` blocks outside boilerplate.
    """
    raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    has_findings_h2 = any(
        line.startswith("## ") and re.match(r"##\s+.*\bfindings?\b", line, re.I)
        for line in raw_lines
    )
    out, inside, cur = [], False, None
    cur_h2 = ""
    for n, line in enumerate(raw_lines, 1):
        if line.startswith("## "):
            cur_h2 = line
            if has_findings_h2:
                inside = bool(re.match(r"##\s+.*\bfindings?\b", line, re.I))
            else:
                inside = not bool(BOILERPLATE_H2.match(line))
            cur = None
            continue
        if not inside:
            continue
        if line.startswith("### "):
            head = line[4:].strip()
            if has_findings_h2 or ALT_FINDINGS_H2.match(cur_h2):
                cur = (n, head, [])
                out.append(cur)
            else:
                # Non-Findings section fallback: keep only ID-prefixed or field-bearing blocks
                cur = (n, head, [], bool(FINDING_ID_HEAD.match(head)))
                out.append(cur)
        elif cur and FIELD.match(line):
            cur[2].append(line.strip())
    if has_findings_h2:
        return out
    cleaned = []
    for item in out:
        if len(item) == 3:
            cleaned.append(item)
        else:
            n, head, fields, has_id = item
            if has_id or fields:
                cleaned.append((n, head, fields))
    return cleaned


def _id_regex(token):
    return re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(token) + r"(?![A-Za-z0-9_-])", re.I)


def _extract_tokens(text, candidates):
    return {c for c in candidates if _id_regex(c).search(text)}


def _is_review_built(r, ridx, cited_manifest_ids):
    """True for every review-built calculation (variants, unvalidated, chain,
    verdict-bearing non-baseline rows, or manifest rows cited in the claim ledger)."""
    st = (r.get("state") or r.get("status") or "").strip().lower()
    if st in NON_ACTIVE_STATES:
        return False
    rid = (r.get("id") or r.get("check_id") or "").strip()
    if rid and rid in cited_manifest_ids:
        return True
    if any((r.get(c) or "").strip() for c in ("variant_of", "patch", "moments")):
        return True
    if (r.get("validity") or "").strip().lower() == "unvalidated":
        return True
    if (r.get("family") or "").strip().lower().startswith("chain"):
        return True
    role = (r.get("row_role") or "").strip().lower()
    vc = (r.get("variant_class") or "").strip().lower()
    if role == "verdict-bearing":
        if vc == "baseline":
            return False
        if not vc:
            rr = _match_result(r, ridx)
            if rr and (rr.get("published_estimate") or "").strip():
                return False
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="work/challenge/evidence-under-test.md")
    ap.add_argument("--ledger", default="analysis/claims/claim-ledger.csv")
    ap.add_argument("--rows", default="",
                    help="comma-separated claim ids for one challenge group")
    ap.add_argument("--no-unassigned", action="store_true",
                    help="when --rows partitions the packet, omit findings/calculations "
                         "not linked to any claim row")
    a = ap.parse_args()
    root = Path(a.root)
    ledger = root / a.ledger
    if not ledger.is_file():
        sys.exit(f"FAIL: {a.ledger} missing — the claims stage writes it "
                 "before the challenge")
    text = ledger.read_text(encoding="utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    if len(rows) < 2:
        sys.exit(f"FAIL: {a.ledger} has no rows to challenge")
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
    sel_ev_text = "\n".join(
        (r[ev_idx] if ev_idx is not None and ev_idx < len(r) else " ".join(r))
        for r in sel_rows
    )

    parts = ["# Evidence under test",
             "",
             "Built by `build_challenge_packet.py` from the files on disk. "
             "Full findings are in the reports named; open them.",
             "",
             f"## 1. Claim-ledger rows, verbatim ({a.ledger})"
             + (f" — rows {', '.join(want)}" if want else ""),
             "", "```csv", ledger_block.rstrip("\n"), "```", "",
             "## 2. Findings in the stage and module reports", ""]
    reports = [root / p for p in STAGE_REPORTS]
    reports += sorted((root / MODULE_DIR).glob("*-REPORT.md"))
    nfind = 0
    owned_finding_blobs = []
    other_finding_blobs = []
    unassigned_findings = []
    for p in reports:
        rel = p.relative_to(root).as_posix()
        if not p.is_file():
            parts += [f"### {rel}", "", "(missing)", ""]
            continue
        if NA_STUB.search(p.read_text(encoding="utf-8", errors="replace")):
            continue
        fs = findings(p)
        if not want:
            parts += [f"### {rel}", ""]
            if not fs:
                parts += ["(no `### ` finding under a Findings section)", ""]
                continue
            for n, head, fields in fs:
                parts.append(f"- {rel}:{n} — {head}")
                parts += [f"  - {f}" for f in fields]
                nfind += 1
            parts.append("")
            continue
        kept_fs = []
        for n, head, fields in fs:
            bears_txt = " ".join(f for f in fields if f.lower().startswith("bears on"))
            bears_ids = _extract_tokens(bears_txt, all_claim_set)
            fid_m = FINDING_ID_HEAD.match(head)
            fid = fid_m.group(1) if fid_m else ""
            in_sel = bool(bears_ids & want_set) or (
                bool(fid) and bool(_id_regex(fid).search(sel_text))
            )
            in_other = bool(bears_ids - want_set) or (
                bool(fid) and bool(_id_regex(fid).search(other_text))
            )
            blob = head + "\n" + "\n".join(fields)
            if in_sel:
                kept_fs.append((n, head, fields))
                owned_finding_blobs.append(blob)
            elif in_other:
                other_finding_blobs.append(blob)
            else:
                unassigned_findings.append((rel, n, head, fields))
        if kept_fs:
            parts += [f"### {rel}", ""]
            for n, head, fields in kept_fs:
                parts.append(f"- {rel}:{n} — {head}")
                parts += [f"  - {f}" for f in fields]
                nfind += 1
            parts.append("")

    if want and unassigned_findings and not a.no_unassigned:
        parts += [
            "### Unassigned findings (not linked to any claim row; assign one group to own)",
            "",
        ]
        for rel, n, head, fields in unassigned_findings:
            parts.append(f"- {rel}:{n} — {head}")
            parts += [f"  - {f}" for f in fields]
            nfind += 1
        parts.append("")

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
        all_mids = {(r.get("id") or r.get("check_id") or "").strip()
                    for r in recs if (r.get("id") or r.get("check_id") or "").strip()}
        cited_sel_mids = _extract_tokens(sel_ev_text, all_mids)
        all_keep = [r for r in recs if _is_review_built(r, ridx, cited_sel_mids)]
        if want:
            owned_blob = sel_text + "\n" + "\n".join(owned_finding_blobs)
            other_blob = other_text + "\n" + "\n".join(other_finding_blobs)
            keep, unassigned_calc = [], []
            by_id_all = {(r.get("id") or r.get("check_id") or "").strip(): r for r in recs}

            def _row_matches_blob(r, blob):
                rid = (r.get("id") or r.get("check_id") or "").strip()
                if rid and _id_regex(rid).search(blob):
                    return True
                for ap in (r.get("artifact") or "").split(";"):
                    ap = ap.strip()
                    if ap and ap.lower() != "na" and ap in blob:
                        return True
                return False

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
            cfs = findings(cm)
            if cfs:
                parts += ["### Chain findings", ""]
                for n, head, fields in cfs:
                    parts.append(f"- {CHAIN_MAP}:{n} — {head}")
                    parts += [f"  - {f}" for f in fields]
                    nfind += 1
                    nchain += 1
                parts.append("")
            else:
                parts += ["### Chain findings", "",
                          "(no `### ` finding under a Findings section)", ""]
            assess = section_body(cm_text, r"##\s+joined-up(?:\s+chain)?\s+assessment\b")
            parts += ["### Joined-up chain assessment (verbatim)", "",
                      assess or "(section missing)", ""]
            parts += [f"Open `{CHAIN_MAP}` for the full causal chain and joint-by-joint table.", ""]

    out = root / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    nrows = len(want) if want else sum(1 for r in rows[1:] if r)
    cm_note = f" ({nchain} chain-map findings)" if nchain else ""
    print(f"wrote {a.out}: {nrows} ledger rows, {nfind} findings, "
          f"{nbuilt} review-built calculations{cm_note}")


if __name__ == "__main__":
    main()
