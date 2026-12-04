#!/usr/bin/env python3
"""check_overclaims.py — mechanical post-verdict overclaim-verb gate on SYNTHESIS.md.

Mirrors check_generalizations.py's disposition-CSV architecture. Inspects
`battery-manifest.csv` and `results.csv` for non-correction sensitivity hazards:
  - `ci_covers_baseline`: non-significant sensitivity row whose 95% CI covers
    `published_estimate`;
  - `se_inflation`: non-significant sensitivity row with |b1/b0| >= 0.75 and
    SE1/SE0 > 1.25;
  - `wide_ci_inference`: non-significant `inference` row with extreme CI width
    (> 12·SE0 and > 2.5·|b0|);
  - `stacked_only_null`: non-significant `stacked` row whose `stacked_from`
    single-component parents stay significant (p <= 0.05);
  - `partial_group_survival`: `perturbation_group` mixing non-significant rows
    with surviving or strengthened (p <= 0.05) sibling rows.

When ZERO hazards exist in the run's manifest/results (for example, a run
driven solely by verified bugs/corrections or clean single-control kills),
the script exits 0 immediately with zero flags.

Whenever one or more hazards exist, the script scans scannable prose blocks in
SYNTHESIS.md (outside verbatim claim quotes, code fences, tables, and Status /
Claim ledger / Estimator table / Counts) for overclaiming verbs (`collapses`,
`breaks`, `fails`, `disappears`, `vanishes`, `does not survive`, `refuted`,
`overturned`, `eliminates`, `wipes out`) and requires a verified disposition
in `work/audit/overclaims.csv` (`verified: <path>` confirming the sentence
refers to a verified error or excluded claim, or `na: <reason>`).

Usage:
    python3 check_overclaims.py --root <job> [--synthesis SYNTHESIS.md]
        [--manifest analysis/code-and-data/battery-manifest.csv]
        [--results analysis/code-and-data/results.csv]
        [--dispositions work/audit/overclaims.csv] [--write] [--warn-only]

Exit 0 on PASS, 1 on FAIL.
"""
import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

OUT_HEADER = ["id", "line", "section", "verb", "sentence", "active_hazards", "disposition"]

SKIP_SECTIONS = (
    r"^##\s+status\b",
    r"^##\s+claim\s+ledger\b",
    r"^##\s+estimator\s+table\b",
    r"^##\s+counts\b",
)

QUOTED_RE = re.compile(r'"[^"\n]*"|“[^”\n]*”')

IDIOM_EXCLUSIONS = re.compile(
    r"\b(?:"
    r"fails?\s+to\s+(?:reject|reproduce|match|converge|attach|run|pass|establish|account|separate|support|deliver|explain|show|satisfy|meet)|"
    r"failed\s+to\s+(?:reject|reproduce|match|converge|attach|run|pass|establish|account|separate|support|deliver|explain|show|satisfy|meet)|"
    r"break-?even|break-?down|tie-?breaker|"
    r"(?:market|data|replication|provenance|balance|exclusion|identification|convergence|common[- ]support|assumption)\s+failures?|"
    r"structural\s+breaks?|chain\s+breaks?|regime\s+breaks?|"
    r"never\s+(?:written|called|labelled|described)\s+(?:as\s+)?refuted|"
    r"not\s+(?:a\s+)?refutation|is\s+not\s+refuted|does\s+not\s+refute"
    r")\b",
    re.I,
)

OVERCLAIM_RE = re.compile(
    r"\b("
    r"collaps(?:es?|ed|ing)|"
    r"breaks?(?:\s+down|\s+completely)?|"
    r"broke(?:\s+down)?|"
    r"fails?|"
    r"failed|"
    r"disappears?|disappeared|"
    r"vanish(?:es|ed)?|"
    r"(?:does|do|did)\s+not\s+survive|"
    r"refut(?:es?|ed|ing)|"
    r"overturns?|overturned|"
    r"wipes?\s+out|wiped\s+out|"
    r"knocks?\s+out|knocked\s+out|"
    r"eliminates?|eliminated|"
    r"destroys?|destroyed"
    r")\b",
    re.I,
)

DONE = {"done", "executed", "nonreproduced", "proxy"}
SENS_COLS = ("variant_class", "stacked_from", "causal_timing", "perturbation_group")


def _f(val):
    s = (val or "").strip()
    if not s or s.lower() in ("na", "n/a", "nan", ".", "-", "—", "–"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _norm_ws(text):
    return re.sub(r"\s+", " ", text).strip()


def _item_id(section, sentence):
    h = hashlib.sha1(f"{section}\0{_norm_ws(sentence)}".encode("utf-8")).hexdigest()[:8]
    return f"O-{h}"


def _split_sentences(para):
    protected = re.sub(r"\b(p|pp|eq|fig|tab|vol|no|vs|cf|ed|eds|al|ca|approx)\.", r"\1<DOT>", para, flags=re.I)
    protected = re.sub(r"(\d)\.(\d)", r"\1<DEC>\2", protected)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"“(\[])", protected)
    return [_norm_ws(p.replace("<DOT>", ".").replace("<DEC>", ".")) for p in parts if p.strip()]


def parse_blocks(text):
    lines = text.splitlines()
    blocks, cur_title, cur_lines = [], "", []
    skip_h2 = False
    in_fence = False

    def flush():
        if cur_title and cur_lines and not skip_h2:
            blocks.append((cur_title, cur_lines[:]))

    for idx, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("## "):
            flush()
            cur_lines = []
            skip_h2 = any(re.match(pat, line, re.I) for pat in SKIP_SECTIONS)
            cur_title = line[3:].strip()
            continue
        if line.startswith("### "):
            flush()
            cur_lines = [(idx, line)]
            cur_title = line[4:].strip()
            continue
        if cur_title and not skip_h2:
            cur_lines.append((idx, line))
    flush()
    return blocks


def detect_hazards(manifest_path, results_path):
    """Return sorted list of run-level sensitivity hazard summaries from manifest + results."""
    if not manifest_path.is_file() or not results_path.is_file():
        return []
    with manifest_path.open(newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        mcols = set(c.strip() for c in (rd.fieldnames or []))
        mrows = list(rd)
    if not (mcols & set(SENS_COLS)):
        return []
    with results_path.open(newline="", encoding="utf-8") as fh:
        rrows = list(csv.DictReader(fh))

    by_id = {(r.get("id") or r.get("check_id") or "").strip(): r for r in mrows}
    by_spec, by_art = {}, {}
    for r in rrows:
        sid = (r.get("spec_id") or "").strip()
        if sid and sid not in by_spec:
            by_spec[sid] = r
        art = (r.get("artifact") or "").strip()
        if art and art not in by_art:
            by_art[art] = r

    def match_r(m):
        rid = (m.get("id") or m.get("check_id") or "").strip()
        if rid in by_spec:
            return by_spec[rid]
        for ap in (m.get("artifact") or "").split(";"):
            ap = ap.strip()
            if ap and ap in by_art:
                return by_art[ap]
        return None

    base_by_fam = {}
    for r in mrows:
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

    hazards = []
    pg_outcomes = {}
    for m in mrows:
        st = (m.get("state") or m.get("status") or "").strip().lower()
        if st not in DONE:
            continue
        rid = (m.get("id") or m.get("check_id") or "").strip()
        vc = (m.get("variant_class") or "").strip().lower()
        pg = (m.get("perturbation_group") or "").strip()
        if pg.lower() == "na":
            pg = ""
        rr = match_r(m)
        if not rr:
            continue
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

        if pg and vc != "baseline" and p1 is not None:
            pg_outcomes.setdefault(pg, []).append((rid, p1 <= 0.05))

        if nonsig and vc in ("single_change", "stacked", "subsample", "external_data"):
            if b0 is not None and lo is not None and hi is not None and lo <= b0 <= hi:
                hazards.append(f"ci_covers_baseline:{rid}")
            if b0 and se0 and b1 is not None and se1 is not None and abs(b1 / b0) >= 0.75 and (se1 / se0) > 1.25:
                hazards.append(f"se_inflation:{rid}")
        elif nonsig and vc == "inference" and lo is not None and hi is not None and se0 and se0 > 0:
            w = hi - lo
            if w > 12 * se0 and (not b0 or w > 2.5 * abs(b0)):
                hazards.append(f"wide_ci_inference:{rid}")

        if nonsig and vc == "stacked":
            pids = [x.strip() for x in (m.get("stacked_from") or "").split(";")
                    if x.strip() and x.strip().lower() != "na"]
            parent_ps = []
            for pid in pids:
                if pid in by_id:
                    pr = match_r(by_id[pid])
                    pp = _f(pr.get("p_value")) if pr else None
                    if pp is not None:
                        parent_ps.append(pp)
            if parent_ps and (
                all(pp <= 0.05 for pp in parent_ps)
                or (all(pp <= 0.10 for pp in parent_ps) and (p1 is None or p1 > 0.10))
            ):
                hazards.append(f"stacked_only_null:{rid}")

    for pg, pairs in sorted(pg_outcomes.items()):
        sig_n = sum(1 for _, s in pairs if s)
        ns_n = sum(1 for _, s in pairs if not s)
        if sig_n > 0 and ns_n > 0:
            hazards.append(f"partial_group_survival:{pg}({sig_n}/{len(pairs)} sig)")

    return sorted(set(hazards))


def scan_synthesis(text, hazards):
    items = []
    hz_str = "; ".join(hazards)
    for section, block_lines in parse_blocks(text):
        paras, buf, buf_line = [], [], None

        def flush_para():
            if buf:
                paras.append((buf_line, " ".join(buf)))
                buf.clear()

        for lineno, line in block_lines:
            s = line.strip()
            if not s:
                flush_para()
                continue
            if s.startswith("### "):
                flush_para()
                paras.append((lineno, s[4:].strip()))
                continue
            if s.startswith("|") or re.match(r"^(?:bears\s+on|evidence)\s*:", s, re.I):
                flush_para()
                continue
            if re.match(r"^(?:[-*+]|\d+\.)\s+", s):
                flush_para()
                paras.append((lineno, re.sub(r"^(?:[-*+]|\d+\.)\s+", "", s)))
                continue
            if not buf:
                buf_line = lineno
            buf.append(s)
        flush_para()

        for lineno, para in paras:
            for sent in _split_sentences(para):
                clean = IDIOM_EXCLUSIONS.sub(" ", QUOTED_RE.sub(" ", sent))
                m = OVERCLAIM_RE.search(clean)
                if not m:
                    continue
                items.append({
                    "id": _item_id(section, sent),
                    "line": str(lineno),
                    "section": section,
                    "verb": m.group(1).lower(),
                    "sentence": sent,
                    "active_hazards": hz_str,
                })
    return items


def read_dispositions(path):
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return {(r.get("id") or "").strip(): (r.get("disposition") or "").strip()
            for r in rows if (r.get("id") or "").strip()}


def write_dispositions(path, items, existing):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=OUT_HEADER)
        w.writeheader()
        for it in items:
            w.writerow({
                "id": it["id"],
                "line": it["line"],
                "section": it["section"],
                "verb": it["verb"],
                "sentence": it["sentence"],
                "active_hazards": it["active_hazards"],
                "disposition": existing.get(it["id"], ""),
            })


def check_disposition(root, disp):
    d = (disp or "").strip()
    if not d:
        return ("blank disposition — verify against results.csv ('verified: <path>') "
                "that this verb does not rest on a flagged sensitivity hazard, or rule 'na: <reason>'")
    if d.startswith("na:"):
        return None if d[3:].strip() else "na: needs a reason"
    if d.startswith("verified:"):
        raw = [p.strip() for p in d[9:].split(";") if p.strip()]
        if not raw:
            return "verified: needs a results/log path"
        missing = []
        for entry in raw:
            base = re.split(r"[#:§\s]", entry, maxsplit=1)[0].strip()
            if not base or not (root / base).exists():
                missing.append(base or entry)
        if missing:
            return f"verified: path(s) not found under job root: {', '.join(missing)}"
        return None
    return f"disposition must start 'verified:' or 'na:', got '{d[:40]}'"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="job root")
    ap.add_argument("--synthesis", default="SYNTHESIS.md")
    ap.add_argument("--manifest", default="analysis/code-and-data/battery-manifest.csv")
    ap.add_argument("--results", default="analysis/code-and-data/results.csv")
    ap.add_argument("--dispositions", default="work/audit/overclaims.csv")
    ap.add_argument("--write", action="store_true",
                    help="write/refresh dispositions CSV preserving existing entries")
    ap.add_argument("--warn-only", action="store_true",
                    help="report unchecked items as WARN instead of FAIL")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    syn = root / a.synthesis
    if not syn.is_file():
        print(f"FAIL {a.synthesis} missing under {root}")
        return 1

    hazards = detect_hazards(root / a.manifest, root / a.results)
    if not hazards:
        if a.write:
            write_dispositions(root / a.dispositions, [], {})
        print("PASS — 0 sensitivity hazards in results.csv (0 overclaim checks required)")
        return 0

    print(f"HAZARDS ({len(hazards)}): {'; '.join(hazards)}")
    text = syn.read_text(encoding="utf-8", errors="replace")
    items = scan_synthesis(text, hazards)
    disp_path = root / a.dispositions
    existing = read_dispositions(disp_path)

    if a.write:
        write_dispositions(disp_path, items, existing)
        print(f"wrote {a.dispositions}: {len(items)} overclaim-verb sentence(s) flagged")

    fails, warns = [], []
    for it in items:
        loc = f"{a.synthesis}:{it['line']} [{it['section']}] ({it['id']}, verb='{it['verb']}')"
        err = check_disposition(root, existing.get(it["id"], ""))
        if err:
            msg = f"{loc}: {err} — \"{it['sentence']}\""
            if a.warn_only or a.write:
                warns.append(msg)
            else:
                fails.append(msg)

    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    print(f"{'FAIL' if fails else 'PASS'} — {len(items)} flagged, {len(fails)} fail(s), {len(warns)} warn(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
