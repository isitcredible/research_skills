#!/usr/bin/env python3
"""check_generalizations.py — gate universal and directional generalizations in SYNTHESIS.md.

Audits every sentence and finding heading in SYNTHESIS.md (outside verbatim claim
quotes, code fences, tables, and Status/Counts sections) that generalizes with
universal or directional quantifiers ("every", "all", "none", "only", "always",
"never", "uniformly", "consistently", "exclusively", "entirely", "without
exception", "same way", "same direction", "one-sided").

Two checks:
1. Automatic signed-table check on directional-pattern claims:
   - If a directional-pattern claim ("every ... runs the same way", "one-sided",
     "uniformly downward", etc.) sits in a block whose markdown table has a
     signed numeric column containing both positive and negative individual
     entries, FAIL immediately (prose contradicts its own table).
   - If a directional-pattern claim sits in a block with no markdown table,
     FAIL unless disposed `na: <reason>` (directional patterns must print the
     full signed table beside them).
2. Disposition check (`work/audit/generalizations.csv`):
   - `--write` creates or refreshes `work/audit/generalizations.csv`, preserving
     existing dispositions for unchanged sentences.
   - Default mode checks that every flagged sentence has a valid disposition:
     `verified: <path>[; <path or note>...]` (at least one path, and every
     path-like token, exists under `--root`; an optional `#locator` or `:line`
     suffix is stripped before checking; other text is a note), `na: <reason>`,
     or `contradicted: <path> <what>`, which FAILs until the sentence is fixed.

Usage:
    python3 check_generalizations.py --root <job> [--synthesis SYNTHESIS.md]
        [--dispositions work/audit/generalizations.csv] [--write] [--warn-only]

Exit 0 on PASS, 1 on FAIL.
"""
import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

OUT_HEADER = ["id", "line", "section", "kind", "sentence", "disposition"]

SKIP_SECTIONS = (
    r"^##\s+status\b",
    r"^##\s+claim\s+ledger\b",
    r"^##\s+estimator\s+table\b",
    r"^##\s+counts\b",
)

QUOTED_RE = re.compile(r'"[^"\n]*"|“[^”\n]*”')

IDIOM_EXCLUSIONS = re.compile(
    r"\b(?:"
    r"not\s+only|"
    r"only\s+(?:if|when|where|after|before|for|on|by|through|because|once|wherever|as|when\s+both)|"
    r"at\s+all|not\s+all|above\s+all|after\s+all|all\s+else"
    r")\b",
    re.I,
)

UNIVERSAL_RE = re.compile(
    r"\b(?:every|all|none|only|always|never|uniformly|consistently|exclusively|entirely)\b"
    r"|\bwithout\s+exception\b",
    re.I,
)

DIRECTIONAL_RE = re.compile(
    r"(?:\b(?:runs?|pushes?|moves?|goes?|works?|cuts?|points?|pulls?|shifts?)\s+"
    r"(?:in\s+)?the\s+same\s+(?:way|direction)\b)"
    r"|(?:\b(?:every|all|each|uniformly|consistently|without\s+exception)\b[^.;\n]*"
    r"\b(?:same\s+(?:way|direction)|one-sided|authors?'?\s+favou?r|author's\s+favou?r|"
    r"upward|downward|positive|negative)\b)"
    r"|(?:\bone-sided\b)"
    r"|(?:\b(?:uniformly|consistently|exclusively)\s+"
    r"(?:positive|negative|upward|downward|higher|lower|larger|smaller)\b)",
    re.I,
)

# Explicit signed numbers like +8, -120, −19.5%, +0.04 (not ranges like 1830-50)
SIGNED_NUM_RE = re.compile(
    r"(?<![A-Za-z0-9.,])([+\-−])\s*(\d+(?:,\d{3})*(?:\.\d+)?)(?:\s*(?:%|pp|points?|pts?))?(?![\-–—]\d)"
)

TOTAL_ROW_RE = re.compile(r"^\s*(?:total|net|sum|overall|combined|all\s+combined)\b", re.I)


def _strip_quotes(text):
    return QUOTED_RE.sub(" ", text)


def _norm_ws(text):
    return re.sub(r"\s+", " ", text).strip()


def _item_id(section, sentence):
    h = hashlib.sha1(f"{section}\0{_norm_ws(sentence)}".encode("utf-8")).hexdigest()[:8]
    return f"G-{h}"


def _split_md_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    return [c.replace(r"\|", "|").strip() for c in re.split(r"(?<!\\)\|", s)]


def _is_separator(cells):
    return bool(cells) and all(set(c) <= {"-", ":", " "} for c in cells)


def _extract_tables(block_lines):
    """Return list of parsed tables, each a list of row cell-lists (header first)."""
    tables = []
    cur = []
    for _, line in block_lines:
        if line.lstrip().startswith("|"):
            cells = _split_md_row(line)
            if not _is_separator(cells):
                cur.append(cells)
        else:
            if len(cur) >= 2:
                tables.append(cur)
            cur = []
    if len(cur) >= 2:
        tables.append(cur)
    return tables


def _table_sign_mix(tables):
    """Inspect signed numeric columns across tables.

    Returns (has_any_table, mixed_columns) where mixed_columns is a list of
    (col_name, pos_vals, neg_vals) for columns holding both positive and
    negative explicit signed values on individual (non-Total/Net) rows.
    """
    if not tables:
        return False, []
    mixed = []
    for tbl in tables:
        header = tbl[0]
        data = tbl[1:]
        ncols = max(len(r) for r in tbl)
        for col in range(ncols):
            pos, neg = [], []
            for row in data:
                if col >= len(row):
                    continue
                if row and TOTAL_ROW_RE.match(re.sub(r"[*_`]", "", row[0])):
                    continue
                cell = re.sub(r"[*_`]", "", row[col]).strip()
                matches = list(SIGNED_NUM_RE.finditer(cell))
                if len(matches) != 1:
                    continue
                sign, raw_num = matches[0].group(1), matches[0].group(2)
                val = float(raw_num.replace(",", ""))
                if val == 0.0:
                    continue
                if sign == "+":
                    pos.append(f"+{raw_num}")
                else:
                    neg.append(f"-{raw_num}")
            if pos and neg:
                cname = header[col] if col < len(header) else f"col {col + 1}"
                mixed.append((cname, pos, neg))
    return True, mixed


def _split_sentences(para):
    """Split a markdown paragraph into sentences without breaking common abbreviations."""
    protected = re.sub(r"\b(p|pp|eq|fig|tab|vol|no|vs|cf|ed|eds|al|ca|approx)\.", r"\1<DOT>", para, flags=re.I)
    protected = re.sub(r"(\d)\.(\d)", r"\1<DEC>\2", protected)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"“(\[])", protected)
    return [_norm_ws(p.replace("<DOT>", ".").replace("<DEC>", ".")) for p in parts if p.strip()]


def parse_blocks(text):
    """Yield (section_title, block_lines) for scannable ## / ### blocks."""
    lines = text.splitlines()
    blocks = []
    cur_h2 = ""
    skip_h2 = False
    cur_title = ""
    cur_lines = []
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
            cur_h2 = line[3:].strip()
            skip_h2 = any(re.match(pat, line, re.I) for pat in SKIP_SECTIONS)
            cur_title = cur_h2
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


def scan_synthesis(text):
    """Return list of flagged items: dicts with id, line, section, kind, sentence, table_issue."""
    items = []
    for section, block_lines in parse_blocks(text):
        tables = _extract_tables(block_lines)
        has_table, mixed_cols = _table_sign_mix(tables)

        # Group non-table prose lines into paragraphs (and keep ### headings standalone)
        paras = []
        buf = []
        buf_line = None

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
            # Treat list items as separate paragraphs so each bullet keeps its own line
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
                clean = IDIOM_EXCLUSIONS.sub(" ", _strip_quotes(sent))
                is_dir = bool(DIRECTIONAL_RE.search(clean))
                is_uni = bool(UNIVERSAL_RE.search(clean))
                if not (is_dir or is_uni):
                    continue
                kind = "directional" if is_dir else "universal"
                table_issue = None
                if is_dir:
                    if mixed_cols:
                        cname, pos, neg = mixed_cols[0]
                        table_issue = (
                            f"contradicts signed table column '{cname}' in same block "
                            f"(positive: {', '.join(pos[:4])}; negative: {', '.join(neg[:4])})"
                        )
                    elif not has_table:
                        table_issue = "directional-pattern claim lacks a signed table in its block"
                items.append({
                    "id": _item_id(section, sent),
                    "line": str(lineno),
                    "section": section,
                    "kind": kind,
                    "sentence": sent,
                    "table_issue": table_issue,
                })
    return items


def read_dispositions(path):
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    by_id = {}
    for r in rows:
        rid = (r.get("id") or "").strip()
        if rid:
            by_id[rid] = (r.get("disposition") or "").strip()
    return by_id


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
                "kind": it["kind"],
                "sentence": it["sentence"],
                "disposition": existing.get(it["id"], ""),
            })


_PATH_DIRS = ("work", "analysis", "review", "lit")
_FILE_EXTS = frozenset({
    "md", "txt", "log", "out", "err", "csv", "tsv", "tab", "dat",
    "json", "jsonl", "yml", "yaml", "xml", "html", "htm", "tex", "pdf",
    "py", "r", "rmd", "qmd", "do", "ado", "m", "jl", "sas", "sps",
    "sh", "sql", "ipynb", "dta", "rds", "rdata", "xls", "xlsx",
    "parquet", "feather", "h5", "png", "jpg", "jpeg", "svg", "eps",
    "diff", "patch",
})


_SELECTIVE_TABLE_RE = re.compile(
    r"^\s*verified-selective\s*:"
    r"|\bselective[- ]table\s*:\s*\S",
    re.I,
)


def _is_selective_table_disposition(root, disp):
    """True when a verified disposition explicitly accounts for non-selected rows
    in a full signed table carrying the opposite sign (`verified-selective: <path>; <reason>`
    or `verified: <path>; selective-table: <reason>`)."""
    d = (disp or "").strip()
    if not _SELECTIVE_TABLE_RE.search(d):
        return False
    norm_d = re.sub(r"^\s*verified-selective\s*:", "verified:", d, flags=re.I)
    if check_disposition(root, norm_d) is not None:
        return False
    # Require an explicit rationale beyond just the path
    parts = [p.strip() for p in norm_d[9:].split(";") if p.strip()]
    return len(parts) >= 2 and any(len(p) >= 12 for p in parts[1:])


def check_disposition(root, disp):
    d = (disp or "").strip()
    if not d:
        return "blank disposition — verify against table/log ('verified: <path>') or rule 'na: <reason>'"
    if d.startswith("na:"):
        return None if d[3:].strip() else "na: needs a reason"
    if d.startswith("contradicted:"):
        # A statement the table or log contradicts stays a failure until the
        # sentence is fixed and re-disposed as verified.
        return ("contradicted — fix the sentence in SYNTHESIS.md, then dispose it "
                f"'verified: <path>' ({d[13:].strip()[:60]})")
    if d.startswith(("verified:", "verified-selective:")):
        body = d.split(":", 1)[1]
        raw = [p.strip() for p in body.split(";") if p.strip()]
        if not raw:
            return "verified: needs a table/log path (or SYNTHESIS.md locator)"
        found, missing = 0, []
        for entry in raw:
            # Strip trailing section/line locators like '#F4', ':42', or ' §F4'
            base = re.split(r"[#:§\s]", entry, maxsplit=1)[0].strip()
            ext_m = re.fullmatch(r"[A-Za-z0-9_./-]+\.([A-Za-z0-9]{1,8})", base)
            if base and not Path(base).is_absolute() and (root / base).is_file():
                found += 1
            elif (("/" in base and base.split("/")[0] in _PATH_DIRS)
                  or (ext_m and ext_m.group(1).lower() in _FILE_EXTS)):
                missing.append(base)   # looks like a path but is not there
            # anything else is explanatory text
        if missing:
            return f"verified: path(s) not found under job root: {', '.join(missing)}"
        if not found:
            return "verified: needs at least one existing table/log path"
        return None
    return f"disposition must start 'verified:', 'contradicted:', or 'na:', got '{d[:40]}'"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".", help="job root")
    ap.add_argument("--synthesis", default="SYNTHESIS.md", help="path to SYNTHESIS.md relative to --root")
    ap.add_argument("--dispositions", default="work/audit/generalizations.csv",
                    help="path to dispositions CSV relative to --root")
    ap.add_argument("--write", action="store_true",
                    help="write/refresh the dispositions CSV preserving existing entries")
    ap.add_argument("--warn-only", action="store_true",
                    help="report unchecked items as WARN (signed-table contradictions still FAIL)")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    syn = root / a.synthesis
    if not syn.is_file():
        print(f"FAIL {a.synthesis} missing under {root}")
        return 1

    text = syn.read_text(encoding="utf-8", errors="replace")
    items = scan_synthesis(text)
    disp_path = root / a.dispositions
    existing = read_dispositions(disp_path)

    if a.write:
        write_dispositions(disp_path, items, existing)
        print(f"wrote {a.dispositions}: {len(items)} generalization(s) flagged")

    fails, warns = [], []
    for it in items:
        loc = f"{a.synthesis}:{it['line']} [{it['section']}] ({it['id']}, {it['kind']})"
        disp = existing.get(it["id"], "")
        if it["table_issue"]:
            if "contradicts signed table" in it["table_issue"]:
                if not _is_selective_table_disposition(root, disp):
                    fails.append(f"{loc}: {it['table_issue']} — \"{it['sentence']}\"")
                continue
            # Missing table beside directional claim: allow explicit na: (false-positive wording)
            if not disp.startswith("na:") or not disp[3:].strip():
                fails.append(f"{loc}: {it['table_issue']} — \"{it['sentence']}\"")
                continue
        err = check_disposition(root, disp)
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
