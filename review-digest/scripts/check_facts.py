#!/usr/bin/env python3
"""Fact-check sweep for a review issue ledger (ISSUES.md) before rendering.

Not a verdict — a worklist. The sweep prints every quoted span and every
number-bearing sentence in the ledger beside the corpus lines where the
same wording or value appears, so the digest's fidelity read (SKILL.md,
step 3) can confirm each number attaches to the right
quantity — level vs growth rate, % vs percentage points, index vs gap —
and each quote is genuinely verbatim.

Hard fails (exit 1):
  - a "quoted" span found nowhere in the corpus (matching is
    typography- and case-insensitive, verbatim otherwise). A quote
    asserts the source said it; a paraphrase inside quote marks is a
    misquote. Quotes resolve against PRIMARY sources only: the
    review's own prose (review/*-REPORT.md and any other *-REPORT.md /
    *-BRIEF.md, SYNTHESIS.md, ISSUES*.md, FAIRNESS.md, ERRATA.md,
    CHANGELOG.md, HANDOFF.md, analysis/**, and the review-generated work/**) is
    excluded from the
    quote corpus — a quote found only in the review quoting itself is
    unsupported. Numbers still resolve against the whole corpus.
  - an elided quote (… / ... / [...]) with no disposition: every such
    quote is listed under == ELIDED ==, and FAILs until ISSUES.exceptions.md
    carries a line containing the quote's first 30 characters — the
    judgment pass's confirmation that the elision dropped no negation
    or qualifying clause.
  - a number found nowhere in the corpus, even allowing for the corpus
    carrying more precision (15 matches 15.4; 32 matches 32.41). The
    reverse is a precision upgrade and fails the same way: 3.00 does not
    match a corpus that says only 3.
    A number in the digest must resolve to a file on disk — the same
    discipline as the review itself.

Usage:
  python3 check_facts.py ISSUES.md [--review-dir DIR] [--warn-only]
      [--manifest PATH] [--no-manifest]

Corpus: every .txt/.md/.csv/.tsv/.log/.json/.js file, and deposit code
(.do .ado .r .rmd .qmd .m .sas .sps .jl .py .sql .ipynb .sh), under
--review-dir (default: the ledger's own directory), excluding the ledger
itself, DIGEST.html, the digest's own gate outputs (work/digest/), the
audit's before-copies (work/audit/before/), and any path inside a dotfile,
_versions, bin, tmp, _skill or _bulk directory, at any depth (bin/ and
work/bin/ alike). Superseded work is binned or kept as a before-copy, and a
number that survives only there is one the review no longer holds. A
superseded file left anywhere else still lends its numbers unless the
hand-off's `## excluded` list names it.
The ledger's `## References` section is quote-checked but not
number-swept: page ranges and volumes are bibliography, not findings.

Accepted-source binding: when a HANDOFF.manifest.json exists beside the
ledger (or --manifest names one), every resolution is annotated
[accepted] or [outside] against the manifest's declared inputs. A value
or quoted fragment resolving ONLY outside the accepted set — a withdrawn
report, an exploratory file, an internal instrument — is a FAIL: a
match somewhere in the corpus is a search aid, not support. Such a flag
clears only by fixing the ledger, extending the audit's declared inputs,
or recording a ruling in ISSUES.exceptions.md beside the ledger (a
`backticked` phrase from the flagged line plus the reason the outside
match is legitimate — e.g. a derived quantity whose inputs resolve
inside the accepted set).

A declared PDF primary is read through its extract: a file under
review/extracts/ whose stem matches the PDF's (equal, one a prefix of
the other, or the same leading `NN_` packet number) counts as accepted.
When review/extracts/ itself, or any file in it, is a declared input,
everything under review/extracts/ counts as accepted.

Matching ignores zero-width characters and rejoins words hyphenated
at a line break (`enrol-\nment` = `enrolment`), on both sides.

ISSUES.exceptions.md, the unified exceptions record, holds three kinds of fact line:
  - an elision disposition: a line containing the elided quote's first
    30 characters, saying no negation or qualifying clause was dropped;
  - an outside-match ruling: a `backticked` phrase of 15+ characters
    from the flagged line, plus the reason (a backticked phrase of that
    length anywhere in the file acts as a ruling — keep ledger wording
    out of backticks unless it is one);
  - an image-confirmed quotation: a line that carries the marker
    `image-confirmed` (or `page-image`), a `backticked` phrase of 5+
    characters from the quotation, and the path of an existing image or
    PDF under the review folder that shows it. It clears a quotation the
    PDF's text layer breaks (damaged glyphs, a sentence split by a figure
    or a column).

Large data files are left out of the corpus so the sweep fits in memory
on a big deposit: by default any .csv, .tsv or .json over 5 MB and any
file over 25 MB (--max-mb DATA,ANY to change both, e.g. --max-mb 50,200;
--max-mb 0,0 for no limit). Every skipped file is listed in a NOTE. A
digest number should resolve in a log, a results table or a report; one
that resolves only inside a large data file is a sign the issue cites
raw data where it should cite a computed result.
"""
import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corpus_rules import is_excluded  # noqa: E402

# code extensions mirror audit-review/scripts/check_coverage.py CODE_EXTS
# (plus .sql) — deposit code is quotable
CODE_EXT = {".do", ".ado", ".r", ".py", ".m", ".jl", ".sas", ".sps", ".ipynb",
            ".rmd", ".qmd", ".sh", ".sql"}
CORPUS_EXT = {".txt", ".md", ".csv", ".tsv", ".log", ".json", ".js"} | CODE_EXT
EXTRACTS_DIR = "review/extracts"
SKIP_DIRS = {"_versions", "bin", "tmp", "_skill", "_bulk"}
# the digest's own saved gate outputs echo every ledger line and number —
# never evidence for either corpus (the rest of work/ — logs — is)
OWN_OUTPUT_DIRS = {"work/digest"}
# the audit's copies of files as they stood before it corrected them
# (audit-review, "Back up before re-running"): what they say is superseded
BEFORE_COPY_DIRS = {"work/audit/before"}
NUM_RE = re.compile(r"(?<![\w.)])([-−]?\d[\d,]*\.?\d*)(%|pp|x|×)?")
# A unit written out after a number, "7 per cent", counts as "7%" does.
UNIT_WORD = re.compile(r"[\s*_-]*(?:per[\s-]?cent|percentage[\s-]+points?|times)\b", re.I)
REF_WORDS = re.compile(
    r"(Table|Tables|Figure|Fig\.?|Equation|Eq\.?|Section|§|Appendix|"
    r"footnote|p\.|page|pp\.|No\.|#|Step)\s*$", re.I)
FIELD_RE = re.compile(
    r"^(severity-reason|severity|ground|category|evidence|sources|paper|verdict|status|date)\s*:", re.I)
QUOTE_CHARS = '"“”'
# The review's own prose — never a primary source for a quotation.
# fnmatch '*' crosses '/', so 'analysis/*' covers analysis/** and 'work/*' covers
# work/** (review work products and the patched working copy of the deposit).
REVIEW_PROSE = ("*-REPORT.md", "*-REPORT-*.md", "*-BRIEF.md", "SYNTHESIS.md",
                "ISSUES*.md", "FAIRNESS.md", "ERRATA.md", "CHANGELOG.md",
                "HANDOFF.md", "PROGRESS.md", "AGENTS.md", "00_INTAKE.md",
                "review/*.md", "analysis/*", "work/*", "_skill/*", "_bulk/*")
ELISION = re.compile(r"\[\.\.\.\]|\[…\]|…|\.\.\.")


def is_review_prose(rel):
    rel = rel.replace(os.sep, "/")
    return any(fnmatch.fnmatch(rel, pat) for pat in REVIEW_PROSE)

_TRANS = str.maketrans({
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", "−": "-",
    "­": "", "ﬁ": "fi", "ﬂ": "fl",
    " ": " ",
    # zero-width characters: U+200B–U+200D, U+2060–U+2064, U+FEFF
    "\u200b": "", "\u200c": "", "\u200d": "", "\u2060": "", "\u2061": "",
    "\u2062": "", "\u2063": "", "\u2064": "", "\ufeff": "",
})
LINEBREAK_HYPHEN = re.compile(r"-[ \t]*\n[ \t]*(?=[a-z])")


def norm(s):
    s = s.translate(_TRANS)
    s = LINEBREAK_HYPHEN.sub("", s)   # "enrol-\nment" -> "enrolment"
    s = re.sub(r"[*_]", "", s)   # markdown emphasis / subscript conventions
    return re.sub(r"\s+", " ", s).strip()


def norm_keep_hyphen(s):
    """Variant of norm() that preserves compound hyphens across line breaks
    (`second-\\ngeneration` -> `second-generation`)."""
    s = s.translate(_TRANS)
    s = LINEBREAK_HYPHEN.sub("-", s)
    s = re.sub(r"[*_]", "", s)
    return re.sub(r"\s+", " ", s).strip()


_BARE_PAGENUM = re.compile(r"^\s*(?:page\s*)?\d{1,5}\s*$", re.I)


def strip_page_furniture(text):
    """Strip repeated page headers/footers and bare page numbers across `\\f`
    page breaks so quotes spanning a page break still match verbatim."""
    if "\f" not in text:
        return text
    pages = text.split("\f")
    if len(pages) < 2:
        return text

    def _sig(line):
        return re.sub(r"\s+", " ", re.sub(r"\d+", "#", line)).strip().casefold()

    counts = {}
    page_lines = []
    for pg in pages:
        ls = pg.splitlines()
        page_lines.append(ls)
        nonempty = [i for i, l in enumerate(ls) if l.strip()]
        if not nonempty:
            continue
        edge_idx = set(nonempty[:2] + nonempty[-2:])
        seen_pg = set()
        for idx in edge_idx:
            sg = _sig(ls[idx])
            if sg and len(sg) <= 160 and sg not in seen_pg:
                seen_pg.add(sg)
                counts[sg] = counts.get(sg, 0) + 1

    repeated = {sg for sg, n in counts.items() if n >= 2}
    cleaned_pages = []
    for ls in page_lines:
        nonempty = [i for i, l in enumerate(ls) if l.strip()]
        edge_idx = set(nonempty[:2] + nonempty[-2:]) if nonempty else set()
        kept = []
        for idx, l in enumerate(ls):
            if idx in edge_idx:
                if _BARE_PAGENUM.match(l) or _sig(l) in repeated:
                    continue
            kept.append(l)
        cleaned_pages.append("\n".join(kept))
    return "\n".join(cleaned_pages)


def pdf_reading_order_texts(review_dir, accepted):
    """Return [(rel_pdf, reading_order_text)] via `pdftotext -q <pdf> -` for
    primary PDFs in review_dir so two-column layout dumps do not break quotes."""
    pdfs = []
    seen = set()
    if accepted is not None:
        for p in sorted(accepted.get("files", ())):
            if p.lower().endswith(".pdf") and p not in seen:
                full = os.path.join(review_dir, p)
                if os.path.isfile(full):
                    pdfs.append((p, full))
                    seen.add(p)
    else:
        for name in sorted(os.listdir(review_dir)) if os.path.isdir(review_dir) else []:
            if name.lower().endswith(".pdf") and name not in seen:
                full = os.path.join(review_dir, name)
                if os.path.isfile(full):
                    pdfs.append((name, full))
                    seen.add(name)
    out = []
    for rel, full in pdfs:
        try:
            res = subprocess.run(
                ["pdftotext", "-q", full, "-"],
                capture_output=True, text=True, timeout=60,
            )
            if res.returncode == 0 and res.stdout.strip():
                out.append((rel, res.stdout))
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
            break
    return out


_IMG_RULE_RE = re.compile(r"\b(?:image[- ]confirmed|page[- ]image|visual\s+check|confirmed\s+on\s+page\s+image)\b", re.I)
_PATH_TOKEN_RE = re.compile(r"([A-Za-z0-9_./-]+\.(?:png|jpg|jpeg|webp|tif|tiff|pdf|svg))", re.I)


def _exceptions_paths(ledger_path):
    """Unified ISSUES.exceptions.md beside the ledger, plus legacy ISSUES.facts.md."""
    base = os.path.dirname(ledger_path) or "."
    stem = os.path.splitext(os.path.basename(ledger_path))[0]
    cands = [os.path.join(base, f"{stem}.exceptions.md"),
             os.path.join(base, "ISSUES.exceptions.md"),
             os.path.join(base, f"{stem}.facts.md"),
             os.path.join(base, "ISSUES.facts.md")]
    seen, out = set(), []
    for p in cands:
        ap = os.path.abspath(p)
        if ap not in seen and os.path.exists(p):
            seen.add(ap)
            out.append(p)
    return out


def load_image_quote_rulings(ledger_path, review_dir):
    """Parse image-confirmed quotation rulings from ISSUES.exceptions.md
    (or legacy ISSUES.facts.md).

    A ruling must name a backticked quote phrase (>=5 chars), carry an
    image-confirmation marker (`image-confirmed` / `page-image`), and cite
    an existing image or PDF file under review_dir.
    """
    paths = _exceptions_paths(ledger_path)
    if not paths:
        return []
    out = []
    for path in paths:
        for raw in open(path, encoding="utf-8", errors="replace"):
            if not _IMG_RULE_RE.search(raw):
                continue
            phrases = [norm(m.group(1)).casefold()
                       for m in re.finditer(r"`([^`]+)`", raw)
                       if len(norm(m.group(1))) >= 5]
            if not phrases:
                continue
            paths_found = []
            for pm in _PATH_TOKEN_RE.finditer(raw):
                cand = pm.group(1).lstrip("./")
                full = os.path.join(review_dir, cand)
                if os.path.isfile(full):
                    paths_found.append(cand)
            if paths_found:
                for ph in phrases:
                    out.append((ph, paths_found[0]))
    return out


def ledger_lines(path):
    """[(file_lineno, text)] — frontmatter, field lines and leading
    heading/list markers removed; original line numbers kept."""
    raw_lines = open(path, encoding="utf-8").read().splitlines()
    start = 0
    if raw_lines and raw_lines[0].strip() == "---":
        for i in range(1, len(raw_lines)):
            if raw_lines[i].strip() == "---":
                start = i + 1
                break
    out = []
    for n, raw in enumerate(raw_lines, 1):
        if n <= start or FIELD_RE.match(raw):
            continue
        line = raw
        while True:
            stripped = re.sub(r"^\s{0,3}(#{1,6}|[*+-]|\d+\.)\s+", "", line)
            if stripped == line:
                break
            line = stripped
        out.append((n, line))
    return out


def references_linenos(path):
    """Line numbers inside the ledger's `## References` section — quotes and
    numbers skip them (article titles, page ranges, and volumes belong to
    external bibliography entries, not primary sources)."""
    out, inside = set(), False
    for n, raw in enumerate(open(path, encoding="utf-8"), 1):
        if re.match(r"^#{1,2}\s", raw):
            inside = bool(re.match(r"^##\s+References\b", raw, re.I))
        elif inside:
            out.add(n)
    return out


def decimals(s):
    return len(s.split(".")[1]) if "." in s else 0


DATA_EXT = {".csv", ".tsv", ".json"}


def too_big(path, ext, max_data_mb, max_any_mb):
    try:
        mb = os.path.getsize(path) / 1e6
    except OSError:
        return False
    if max_any_mb and mb > max_any_mb:
        return True
    return bool(max_data_mb and ext in DATA_EXT and mb > max_data_mb)


def corpus_lines(review_dir, ledger_path, max_data_mb=5, max_any_mb=25,
                 skipped=None):
    """[(relpath, lineno, raw_line)] for every corpus file, leaving out
    files over the size limits (their paths appended to `skipped`)."""
    out = []
    for root, dirs, names in os.walk(review_dir):
        dirs[:] = [d for d in dirs
                   if not d.startswith(".") and d not in SKIP_DIRS
                   and os.path.relpath(os.path.join(root, d), review_dir)
                   .replace(os.sep, "/") not in OWN_OUTPUT_DIRS | BEFORE_COPY_DIRS]
        for name in sorted(names):
            p = os.path.join(root, name)
            if (os.path.abspath(p) == os.path.abspath(ledger_path)
                    or name == "DIGEST.html" or name.startswith(".")):
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext not in CORPUS_EXT:
                continue
            rel = os.path.relpath(p, review_dir)
            if too_big(p, ext, max_data_mb, max_any_mb):
                if skipped is not None:
                    skipped.append(rel)
                continue
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    for i, raw in enumerate(f, 1):
                        out.append((rel, i, raw.rstrip("\n")))
            except OSError:
                continue
    return out


def load_manifest(ledger_path, manifest_arg, disabled):
    """Accepted-input relative paths from HANDOFF.manifest.json, or None.

    Auto-detect: the manifest sitting beside the ledger is used unless
    --no-manifest. The file is a generated record of the audit's source
    dispositions — this script reads it, never writes it.
    """
    if disabled:
        return None
    path = manifest_arg or os.path.join(
        os.path.dirname(ledger_path) or ".", "HANDOFF.manifest.json")
    if not os.path.isfile(path):
        return None
    try:
        man = json.load(open(path, encoding="utf-8"))
        files, dirs, pdf_stems, excluded = set(), [], set(), set()
        for p, rec in man.get("inputs", {}).items():
            p = p.split("§")[0].split("#")[0].strip()
            if isinstance(rec, dict) and rec.get("dir"):
                dirs.append(p.rstrip("/"))
            else:
                files.add(p)
                if p.lower().endswith(".pdf"):
                    pdf_stems.add(os.path.splitext(os.path.basename(p))[0])
        for p in man.get("excluded", {}):
            excluded.add(p.split("§")[0].split("#")[0].strip())
        ex = EXTRACTS_DIR
        all_extracts = (ex in dirs or any(f.startswith(ex + "/") for f in files)
                        or any(ex.startswith(d + "/") for d in dirs))
        return {"files": files, "dirs": tuple(dirs), "pdf_stems": pdf_stems,
                "all_extracts": all_extracts, "excluded": excluded}
    except (OSError, json.JSONDecodeError, AttributeError):
        sys.exit(f"check_facts: manifest {path} unreadable — rebuild it "
                 "with build_manifest.py")


def stem_matches(extract_stem, pdf_stem):
    """An extract dump belongs to a PDF primary: equal stems, one a prefix
    of the other at a `_` boundary, or the same leading `NN_` number."""
    a, b = extract_stem.lower(), pdf_stem.lower()
    if a == b or a.startswith(b + "_") or b.startswith(a + "_"):
        return True
    na, nb = re.match(r"^(\d+)_", a), re.match(r"^(\d+)_", b)
    return bool(na and nb and na.group(1) == nb.group(1))


def acc_has(acc, rel):
    """rel resolves inside the accepted input set — a member file, a path
    beneath a directory input, or the extract of a declared PDF primary."""
    if acc is None:
        return False
    rel = rel.replace(os.sep, "/")
    if is_excluded(rel, acc.get("excluded", ())):
        return False
    if (rel in acc["files"]
            or any(rel.startswith(d + "/") for d in acc["dirs"])):
        return True
    if rel.startswith(EXTRACTS_DIR + "/"):
        if acc.get("all_extracts"):
            return True
        stem = os.path.splitext(os.path.basename(rel))[0]
        return any(stem_matches(stem, ps) for ps in acc.get("pdf_stems", ()))
    return False


def load_rulings(ledger_path):
    """Rulings recorded in ISSUES.exceptions.md (or legacy ISSUES.facts.md) —
    [(phrase_cf, full_line_cf)] for each line carrying a `backticked` phrase
    (>=15 chars). Pairing the phrase with its own ruling line ensures a style
    false-positive keep or image-confirmed quote on a line cannot silently
    clear an unrelated unverified number on that same line."""
    out = []
    for path in _exceptions_paths(ledger_path):
        for raw_line in open(path, encoding="utf-8", errors="replace"):
            line_cf = norm(raw_line).casefold()
            for m in re.finditer(r"`([^`]+)`", raw_line):
                phrase = norm(m.group(1)).casefold()
                if len(phrase) >= 15:
                    out.append((phrase, line_cf))
    return out


def is_number_ruled(s, v, flagged_line, rulings):
    """True when an entry in ISSUES.exceptions.md matches `flagged_line` via
    its backticked phrase AND explicitly mentions the flagged number `s`/`v`."""
    s_cf = s.casefold()
    for phrase, rline in rulings:
        if phrase not in flagged_line:
            continue
        if s_cf in rline:
            return True
        for m in NUM_RE.finditer(rline):
            try:
                rv = float(m.group(1).replace(",", "").replace("−", "-"))
            except ValueError:
                continue
            if abs(rv - v) <= 1e-9:
                return True
    return False


def load_disposition_lines(ledger_path):
    """Normalized, casefolded lines of ISSUES.exceptions.md (or legacy ISSUES.facts.md)."""
    out = []
    for path in _exceptions_paths(ledger_path):
        out.extend(norm(l).casefold()
                   for l in open(path, encoding="utf-8", errors="replace"))
    return out


def quoted_spans(body_pairs):
    """[(lineno, span)] — alternating quote pairs over the joined body,
    so a multi-line quote pairs correctly and the text *between* two
    quoted spans is never itself misread as quoted."""
    offsets, text = [], []
    pos = 0
    for n, line in body_pairs:
        offsets.append((pos, n))
        text.append(line)
        pos += len(line) + 1
    joined = "\n".join(text)
    scan = joined.translate(_TRANS)
    marks = [m.start() for m in re.finditer('"', scan)]
    spans = []
    i = 0
    while i + 1 < len(marks):
        a, b = marks[i], marks[i + 1]
        span = joined[a + 1:b]
        if len(span) > 300:
            # implausibly long "quote" — the closer is probably an opener;
            # re-pair from it rather than cascading a mis-alignment
            i += 1
            continue
        if len(span) >= 2:
            ln = max(n for off, n in offsets if off <= a)
            spans.append((ln, span))
        i += 2
    return spans


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ledger")
    ap.add_argument("--review-dir", default=None)
    ap.add_argument("--manifest", default=None,
                    help="HANDOFF.manifest.json path (default: the file "
                         "beside the ledger when present)")
    ap.add_argument("--no-manifest", action="store_true",
                    help="ignore any manifest — presence-in-corpus mode")
    ap.add_argument("--warn-only", action="store_true")
    ap.add_argument("--max-mb", default="5,25",
                    help="size limits in MB: DATA,ANY (default 5,25; 0 = none)")
    a = ap.parse_args()
    ledger = a.ledger
    review_dir = a.review_dir or os.path.dirname(ledger) or "."
    warn_only = a.warn_only

    accepted = load_manifest(ledger, a.manifest, a.no_manifest)
    rulings = load_rulings(ledger)

    body = ledger_lines(ledger)
    try:
        max_data_mb, max_any_mb = (float(x) for x in a.max_mb.split(","))
    except ValueError:
        sys.exit("check_facts: --max-mb takes DATA,ANY, e.g. 5,25")
    skipped = []
    corpus = corpus_lines(review_dir, ledger, max_data_mb, max_any_mb,
                          skipped)
    if skipped:
        print(f"NOTE: {len(skipped)} large file(s) left out of the corpus "
              f"(limits {a.max_mb} MB): " + ", ".join(skipped[:20])
              + (" …" if len(skipped) > 20 else ""))

    # quotes resolve against primary sources only — never the review's
    # own prose; numbers (below) use the whole corpus
    qcorpus = [c for c in corpus if not is_review_prose(c[0])]
    # Build per-file raw AND page-furniture-stripped blobs, plus reading-order
    # PDF text (pdftotext without -layout) for multi-column PDFs.
    by_qfile = {}
    for rel, _, raw in qcorpus:
        by_qfile.setdefault(rel, []).append(raw)
    raw_chunks, acc_raw_chunks = [], []
    for rel, flines in by_qfile.items():
        joined = "\n".join(flines)
        cleaned = strip_page_furniture(joined)
        raw_chunks.append(joined)
        if cleaned != joined:
            raw_chunks.append(cleaned)
        if accepted is not None and acc_has(accepted, rel):
            acc_raw_chunks.append(joined)
            if cleaned != joined:
                acc_raw_chunks.append(cleaned)
    for rel_pdf, pdf_txt in pdf_reading_order_texts(review_dir, accepted):
        cleaned = strip_page_furniture(pdf_txt)
        raw_chunks.append(pdf_txt)
        if cleaned != pdf_txt:
            raw_chunks.append(cleaned)
        if accepted is not None and acc_has(accepted, rel_pdf):
            acc_raw_chunks.append(pdf_txt)
            if cleaned != pdf_txt:
                acc_raw_chunks.append(cleaned)
    joined_raw = "\n".join(raw_chunks)
    blob = (norm(joined_raw) + "\n" + norm_keep_hyphen(joined_raw)).casefold()
    if accepted is not None:
        joined_acc = "\n".join(acc_raw_chunks)
        ablob = (norm(joined_acc) + "\n" + norm_keep_hyphen(joined_acc)).casefold()
    else:
        ablob = None
    ncorpus = [(rel, i, norm(raw), raw.strip()) for rel, i, raw in corpus]
    nqcorpus = [c for c in ncorpus if not is_review_prose(c[0])]
    dispositions = load_disposition_lines(ledger)
    image_rulings = load_image_quote_rulings(ledger, review_dir)
    elided = []

    # number index: value -> lines; (precision, rounded value) -> lines
    # whose value carries AT LEAST that precision (a corpus "3" never
    # backs a ledger "3.00"); (exact precision, value) -> lines, to name
    # a precision upgrade
    val_index, prec_index, exact_index = {}, {}, {}
    for rel, i, nrm, raw in ncorpus:
        for m in NUM_RE.finditer(raw):
            s = m.group(1).replace(",", "").replace("−", "-")
            try:
                v = float(s)
            except ValueError:
                continue
            dc = decimals(s)
            idx = val_index.setdefault(v, [])
            if not idx or idx[-1] != (rel, i, raw, dc):
                idx.append((rel, i, raw, dc))
            exact_index.setdefault((dc, v), []).append((rel, i, raw))
            for d in range(min(dc, 6) + 1):
                bucket = prec_index.setdefault((d, round(v, d)), [])
                if not bucket or bucket[-1][:2] != (rel, i):
                    bucket.append((rel, i, raw))
    uniq_vals = list(val_index)
    ref_lines = references_linenos(ledger)

    fails, n_ok = [], 0

    print("== QUOTES ==")
    for ln, span in quoted_spans(body):
        if ln in ref_lines:
            continue
        q = norm(span)
        label = q if len(q) <= 70 else q[:67] + "..."
        # elision support: "…" / "..." joins non-contiguous source text —
        # each fragment must be verbatim
        frags = [f for f in ELISION.split(q) if len(f.strip()) >= 2]
        if ELISION.search(q):
            elided.append((ln, q, label))
        missing = [f.strip() for f in frags if f.strip().casefold() not in blob]
        outside = ([f.strip() for f in frags
                    if f.strip().casefold() not in ablob]
                   if ablob is not None else [])
        if not missing and not outside:
            n_ok += 1
            print(f"  ok    L{ln} \"{label}\"")
            # show the accepted source first, never an excluded file; preserve
            # corpus encounter order within each tier
            hits = [(not acc_has(accepted, rel), idx, f"{rel}:{i}: {raw[:110]}")
                    for idx, (rel, i, nrm, raw) in enumerate(nqcorpus)
                    if frags[0].strip().casefold() in nrm.casefold()]
            hit = min(hits)[2] if hits else ""
            if hit:
                print(f"          → {hit}")
        elif not missing:
            flagged = q.casefold()
            ruled = any(r in flagged for r in rulings)
            if ruled:
                n_ok += 1
                print(f"  ok    L{ln} \"{label}\" — outside accepted "
                      "inputs but ruled in ISSUES.exceptions.md")
            else:
                fails.append(
                    f'L{ln} quote "{label}" resolves only outside the '
                    "accepted input set")
                print(f"  FAIL  L{ln} \"{label}\" — verbatim only "
                      "outside accepted inputs (rule in ISSUES.exceptions.md "
                      "or fix the ledger)")
        else:
            q_cf = q.casefold()
            img_hit = next(
                (p for ph, p in image_rulings if ph in q_cf or q_cf in ph),
                None,
            )
            if img_hit:
                n_ok += 1
                print(f"  ok    L{ln} \"{label}\" — image-confirmed in "
                      f"ISSUES.exceptions.md ({img_hit})")
            else:
                fails.append(f'L{ln} quote "{label}" not found verbatim'
                             + (f" (fragment: \"{missing[0][:50]}\")"
                                if len(frags) > 1 else ""))
                print(f"  FAIL  L{ln} \"{label}\" — no verbatim match"
                      + (f" [missing fragment: \"{missing[0][:50]}\"]"
                         if len(frags) > 1 else ""))
    print(f"  ({n_ok} resolved)")

    # an elision can drop a negation or a qualifying clause while every
    # fragment stays verbatim — each one needs a recorded confirmation
    print("\n== ELIDED ==")
    for ln, q, label in elided:
        key = q[:30].casefold()
        if any(key in d for d in dispositions):
            print(f"  ok    L{ln} \"{label}\" — disposed in ISSUES.exceptions.md")
        else:
            fails.append(f'L{ln} elided quote "{label}" has no disposition '
                         "in ISSUES.exceptions.md")
            print(f"  FAIL  L{ln} \"{label}\" — confirm nothing negating or "
                  "qualifying was elided; record a line in ISSUES.exceptions.md "
                  f"containing \"{q[:30]}\"")
    if not elided:
        print("  (no elided quotes)")

    print("\n== NUMBERS ==")
    n_ok = 0
    for pos, (ln, line) in enumerate(body):
        if ln in ref_lines:
            continue
        # a unit may stand on the next line of a wrapped paragraph
        following = body[pos + 1][1] if pos + 1 < len(body) else ""
        toks = []
        for m in NUM_RE.finditer(line):
            s = m.group(1).replace(",", "").replace("−", "-")
            try:
                v = float(s)
            except ValueError:
                continue
            if REF_WORDS.search(line[:m.start(1)]):
                continue
            # noise: bare years match any corpus; bare small ints likewise
            if re.match(r"^(19|20)\d\d$", s):
                continue
            unit = m.group(2) or UNIT_WORD.match(line[m.end():] + "\n" + following)
            if "." not in s and not unit and abs(v) < 10:
                continue
            toks.append((s, v, decimals(s)))
        if not toks:
            continue
        print(f"  L{ln} {line.strip()[:130]}")
        for s, v, d in toks:
            if d <= 6:
                hits = prec_index.get((d, round(v, d)), [])
            else:  # high-precision claim: scan unique corpus values
                hits = [h[:3] for c in uniq_vals if round(c, d) == v
                        for h in val_index[c] if h[3] >= d]
            if hits:
                in_hits = [h for h in hits
                           if accepted is None or acc_has(accepted, h[0])]
                shown = (in_hits or hits)[:3]
                if in_hits:
                    n_ok += 1
                else:
                    flagged = norm(line).casefold()
                    ruled = is_number_ruled(s, v, flagged, rulings)
                    if ruled:
                        n_ok += 1
                    else:
                        fails.append(
                            f"L{ln} value {s} resolves only outside the "
                            "accepted input set")
                for rel, i, txt in shown:
                    mark = ("" if accepted is None else
                            " [accepted]" if acc_has(accepted, rel)
                            else " [outside]")
                    print(f"    {s} ~ {rel}:{i}: {txt[:110]}{mark}")
                if len(hits) > len(shown):
                    print(f"    {s} ~ (+{len(hits) - len(shown)} more)")
                if not in_hits:
                    if ruled:
                        print(f"    {s} ~ outside accepted inputs — "
                              "ruled in ISSUES.exceptions.md")
                    else:
                        print(f"    {s} ~ resolves ONLY outside "
                              "accepted inputs — fix the ledger, extend "
                              "the declared inputs, or rule it in "
                              "ISSUES.exceptions.md")
            else:
                flagged = norm(line).casefold()
                coarser = [h for d2 in range(d)
                           for h in exact_index.get((d2, v), [])]
                if is_number_ruled(s, v, flagged, rulings):
                    n_ok += 1
                    print(f"    {s} ~ derived / not literal in corpus — "
                          "ruled in ISSUES.exceptions.md")
                elif coarser:
                    rel, i, txt = coarser[0]
                    fails.append(f"L{ln} value {s} upgrades precision — "
                                 "the corpus carries it only with fewer "
                                 "decimals")
                    print(f"    {s} ~ PRECISION UPGRADE — corpus has "
                          f"fewer decimals: {rel}:{i}: {txt[:110]}")
                else:
                    fails.append(f"L{ln} value {s} not found in corpus")
                    print(f"    {s} ~ NO MATCH")
    print(f"  ({n_ok} values resolved)")

    print()
    if fails:
        print("FAIL:")
        for f in fails:
            print("  -", f)
    else:
        print("sweep clean — the reader check still judges the contexts "
              "above: does each number attach to the same quantity in the "
              "ledger and in the corpus line shown? The sweep resolves "
              "values and quotes, not inferences: a clean exit says "
              "nothing about name or specification attributions or "
              "whether a ratio is written as a bound")
    sys.exit(0 if (warn_only or not fails) else 1)


if __name__ == "__main__":
    main()
