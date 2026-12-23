#!/usr/bin/env python3
"""Render a review issue ledger (ISSUES.md) to a standalone evaluator digest (DIGEST.html).

The HTML is deliberately minimal: a "Summary" (orientation paragraph +
the headline-claims list),
a ranked issue list using native <details>/<summary> disclosure, and an
"Assessment" ending in bullet avenues the evidence leaves open. Inline
CSS, one tiny script for
expand-all, print (save-as-PDF), and a Blob download of the digest as
Markdown. No external resources, no tracking, works from file://.

Usage:
  python3 render_digest.py ISSUES.md [-o DIGEST.html] [--review-dir DIR]
                                     [--no-source-check] [--manifest PATH]
                                     [--finalize] [--stale-check]

Modes:

  default (preview) — render as before. The output embeds machine-readable
    build metadata (an HTML comment) recording the ledger, manifest and
    source hashes it was built from, so staleness is detectable after the
    fact. A preview is never a completed digest.

  --stale-check — do not render; read the embedded metadata of the
    existing DIGEST.html and report CURRENT or STALE: the ledger, a cited
    source, the handoff manifest, or an accepted input changed since the
    render or the handoff, or the handoff would no longer pass
    --finalize's refusals. It does not re-run the check scripts or the word
    ceiling. Exit 0 = current, 1 = stale / no metadata / no digest.

  --finalize — the completed digest. It refuses only on matters of
    substance:

      * the ledger's status is not COMPLETE, or there is no finished
        audit behind it: HANDOFF.manifest.json missing, built from an
        older HANDOFF.md (re-run build_manifest.py), not COMPLETE, or
        declaring open conflicts;
      * an issue cites a `sources:` path outside the evidence the audit
        accepted (a declared input, or a file inside a declared
        directory primary);
      * an open ERRATA.md item that bears on a finding (no
        `finding-bearing: no`);
      * either of the two check scripts (facts, prose) fails on the
        ledger as it stands. Finalize runs them itself; if the prose
        check cannot reach its optional passage scanner, that is not a
        failure since the reader check covers that judgement;
      * something internal would render: a `sources:`,
        `severity-reason:`, `ground:`, `evidence:`, `verdict:` or `status:` line in
        a body or section, or Markdown left as literal text outside code
        (`**`, `__`, a backtick, `](`, `<!--`);
      * the digest is over 4,000 rendered words excluding References.

    It prints, without refusing, a NOTE for an accepted file that changed
    since the handoff and for a report file HANDOFF.md does not mention.
    Nothing is hash-stamped or recorded by hand: edit the ledger as often
    as needed and run --finalize again.

ISSUES.md format (strict — the parser errors, it does not guess):

  ---
  paper: <Authors> <year>, "<Short title>" (<Journal>)
  status: COMPLETE            # COMPLETE | INTERIM | BLOCKED
  date: 2026-09-12            # optional
  ---

  ## Summary                  (required — before Issues)
  <markdown — orientation paragraph + headline-claims list>

  ## Issues                (required header — may be empty: a completed
                            review supporting no issue renders as a
                            Summary + Assessment digest)

  ### 1. Short title of the issue
  severity: Medium            # High | Medium | Low
  severity-reason: …          # only when departing from the default — internal
  ground: error               # optional: error | reach (renders Error | Design & reach)
  category: Data & measurement
  evidence: established       # established|strong|plausible|unresolved — internal
  summary: One crisp sentence (<= 30 words) rendered on the collapsed card.
  sources: review/code-and-data-REPORT.md §R2b; work/logs/battery_run.log

  <markdown detail body — paragraphs, lists, tables, code all fine>

  ### 2. Next issue ...

  ## Assessment               (required — after Issues)
  <markdown — what the issues add up to + "Avenues the evidence leaves
  open" bullet list + closing "Caveats" bullet list>

  ## References               (optional — after Assessment; Harvard-style
                               bibliography entries for external works the
                               ledger relies on)

The `sources:`, `evidence:`, and `verdict:` fields are internal ledger
fields — they appear in no output. `sources:` feeds the on-disk evidence
gate; `evidence:` and `verdict:` record the audit trail. Evaluators' agents
can grep the review folder.

Exit status: 0 on success; 1 if any named source file is missing under
--review-dir (default: the ISSUES.md directory). A missing source means the
digest asserts evidence that is not on disk — fix the ledger or pass
--no-source-check only for drafts.
"""
import hashlib
import html as htmllib
from html.parser import HTMLParser
import json
import os
import re
import subprocess
import sys
sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
import time

try:
    import mistune
except ImportError:
    sys.exit("render_digest.py needs the mistune package: "
             "pip3 install mistune")

SEV_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SEV_CLASS = {"critical": "sev-critical", "high": "sev-high",
             "medium": "sev-medium", "low": "sev-low"}
GROUND_LABEL = {"error": ("Error", "gnd-error"),
                "reach": ("Design & reach", "gnd-reach")}
EVIDENCE = {"established", "strong", "plausible", "unresolved"}
CATEGORIES = {"Research design", "Data & measurement", "Statistical inference",
              "Reproducibility", "Framing & claims", "Reporting"}
KNOWN_FIELDS = {"severity", "severity-reason", "ground", "category", "evidence",
                "summary", "sources"}
# Enum-valued keys may carry a trailing `# comment`, as the template shows.
COMMENTABLE = {"status", "date", "severity", "ground", "category", "evidence"}
TRAIL_COMMENT = re.compile(r"\s+#(\s.*)?$")
SECTION_CANON = {"summary": "Summary", "assessment": "Assessment",
                 "references": "References"}

md = mistune.create_markdown(plugins=["table"])


def die(msg):
    sys.exit(f"render_digest: {msg}")


def parse(path):
    text = open(path, encoding="utf-8").read()
    lines = text.split("\n")

    meta, i = {}, 0
    if lines and lines[0].strip() == "---":
        i = 1
        while i < len(lines) and lines[i].strip() != "---":
            m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", lines[i])
            if not m:
                die(f"frontmatter line {i+1}: expected 'key: value', got {lines[i]!r}")
            key = m.group(1).lower()
            val = m.group(2).strip()
            if key in COMMENTABLE:
                val = TRAIL_COMMENT.sub("", val)
            meta[key] = val
            i += 1
        i += 1
    for req in ("paper", "status"):
        if req not in meta:
            die(f"frontmatter missing required key '{req}'")
    if meta["status"] not in ("COMPLETE", "INTERIM", "BLOCKED"):
        die(f"status must be COMPLETE|INTERIM|BLOCKED, got {meta['status']!r}")

    issues, sections, cur = [], {}, None
    in_issues = False
    seen_issues = False
    field_re = re.compile(r"^([a-z][a-z-]*):\s*(.*)$")

    while i < len(lines):
        line = lines[i]
        m2 = re.match(r"^##\s+(.+?)\s*$", line)
        m3 = re.match(r"^###\s+(\d+)\.\s+(.+?)\s*$", line)
        if m2:
            title = m2.group(1)
            tl = title.lower()
            in_issues = tl == "issues"
            if in_issues:
                seen_issues = True
                if "Summary" not in sections:
                    die(f"line {i+1}: '## Issues' must come after '## Summary'")
                cur = ("issues", None)
            elif tl in SECTION_CANON:
                canon = SECTION_CANON[tl]
                if canon == "Summary" and seen_issues:
                    die(f"line {i+1}: '## {title}' must come before '## Issues'")
                if canon == "Assessment" and not seen_issues:
                    die(f"line {i+1}: '## {title}' must come after '## Issues'")
                if canon == "References" and "Assessment" not in sections:
                    die(f"line {i+1}: '## {title}' must come after '## Assessment'")
                if canon in sections:
                    die(f"line {i+1}: duplicate section '## {title}'")
                cur = ("section", canon)
                sections[canon] = []
            else:
                die(f"line {i+1}: unknown section '## {title}' "
                    f"(allowed: Summary, Issues, Assessment, References)")
            i += 1
            continue
        if m3:
            if not in_issues:
                die(f"line {i+1}: issue block outside '## Issues'")
            issues.append({"rank": int(m3.group(1)), "title": m3.group(2),
                           "fields": {}, "body": [], "lineno": i + 1})
            cur = ("issue", issues[-1])
            i += 1
            continue
        if cur and cur[0] == "issue":
            fm = field_re.match(line)
            if fm and fm.group(1) in KNOWN_FIELDS and not cur[1]["body"]:
                val = fm.group(2).strip()
                if fm.group(1) in COMMENTABLE:
                    val = TRAIL_COMMENT.sub("", val)
                cur[1]["fields"][fm.group(1)] = val
            else:
                cur[1]["body"].append(line)
            i += 1
            continue
        if cur and cur[0] == "section":
            sections[cur[1]].append(line)
            i += 1
            continue
        i += 1

    for req_sec in ("Summary", "Assessment"):
        if not any(l.strip() for l in sections.get(req_sec, [])):
            die(f"missing or empty required section '## {req_sec}'")

    for iss in issues:
        f = iss["fields"]
        for req in ("severity", "category", "evidence", "sources"):
            if req not in f:
                die(f"issue #{iss['rank']} '{iss['title']}' (line {iss['lineno']}): "
                    f"missing field '{req}'")
        sev_key = re.split(r"[–\-/]", f["severity"])[0].strip().lower()
        if sev_key not in SEV_CLASS:
            die(f"issue #{iss['rank']}: severity {f['severity']!r} — "
                f"first component must be Critical/High/Medium/Low")
        iss["sev_class"] = SEV_CLASS[sev_key]
        if "ground" in f:
            gk = f["ground"].strip().lower()
            if gk not in GROUND_LABEL:
                die(f"issue #{iss['rank']}: ground {f['ground']!r} not in "
                    f"{sorted(GROUND_LABEL)}")
            iss["ground_label"], iss["ground_class"] = GROUND_LABEL[gk]
        ev = f["evidence"].strip().lower()
        if ev not in EVIDENCE:
            die(f"issue #{iss['rank']}: evidence {f['evidence']!r} not in {sorted(EVIDENCE)}")
        if f["category"].strip() not in CATEGORIES:
            die(f"issue #{iss['rank']}: category {f['category']!r} not in {sorted(CATEGORIES)}")
        if not any(l.strip() for l in iss["body"]):
            die(f"issue #{iss['rank']}: empty detail body — expanded view must carry "
                f"the technical substance")
        iss["body_raw"] = "\n".join(iss["body"]).strip()
        iss["body_html"] = md(iss["body_raw"])

    return meta, issues, {k: "\n".join(v).strip() for k, v in sections.items()}


def check_sources(issues, review_dir):
    """Resolve each `sources:` path against the review folder.

    A cited path must exist as written; a cited directory is written with
    its trailing slash (`deposit/`), as the handoff manifest declares one.
    A bare filename (no directory
    component) may resolve to a file elsewhere in the tree ONLY when it
    names exactly one file — an unambiguous, recorded resolution. A cited
    path with a directory component is never satisfied by a different file
    sharing its basename: absent `old/results.log` fails even if
    `new/results.log` exists. Ambiguous bare names fail too.
    """
    index = {}
    for root, _, files in os.walk(review_dir):
        for fn in files:
            index.setdefault(fn, []).append(
                os.path.relpath(os.path.join(root, fn),
                                review_dir).replace(os.sep, "/"))
    missing = []
    for iss in issues:
        for src in iss["fields"]["sources"].split(";"):
            fname = re.sub(r":\d+(?:-\d+)?$", "",
                           src.split("§")[0].split("#")[0].strip()).strip()
            if not fname:
                continue
            full = os.path.join(review_dir, fname)
            if os.path.isfile(full) or (fname.endswith("/") and os.path.isdir(full)):
                iss.setdefault("resolved", []).append((fname, fname))
                continue
            base = os.path.basename(fname)
            hits = index.get(base, [])
            if base == fname:
                # bare filename — resolve only when unambiguous
                if len(hits) == 1:
                    iss.setdefault("resolved", []).append((fname, hits[0]))
                elif hits:
                    missing.append((iss["rank"], fname,
                                    f"ambiguous basename — {len(hits)} files "
                                    f"named it: {', '.join(hits[:4])}"))
                else:
                    missing.append((iss["rank"], fname, "not found"))
            else:
                note = ("cited path absent"
                        + (f" — refusing to substitute a file that only "
                           f"shares its basename: {', '.join(hits[:4])}"
                           if hits else ""))
                missing.append((iss["rank"], fname, note))
    return missing


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# Internal instruments of the pipeline — not evidence. Every other *.md
# at the review root is report-class and must be declared by the handoff
# (input or excluded-with-disposition): exclusion is a declared act.
from corpus_rules import APPARATUS_FILES, errata_field, is_apparatus, skip_dir  # noqa: E402


def report_class_files(review_dir):
    """Relative paths of report-class files: every *.md at the root, and
    every *-REPORT.md in the tree (shared skips; apparatus never)."""
    out = []
    for root, dirs, names in os.walk(review_dir):
        dirs[:] = sorted(d for d in dirs if not skip_dir(d))
        at_root = os.path.abspath(root) == os.path.abspath(review_dir)
        for name in sorted(names):
            low = name.lower()
            if name.startswith(".") or not low.endswith(".md"):
                continue
            if at_root and is_apparatus(name):
                continue
            if at_root or low.endswith("-report.md"):
                out.append(os.path.relpath(os.path.join(root, name),
                                           review_dir).replace(os.sep, "/"))
    return out

CHECK_SCRIPTS = (("facts", "check_facts.py"),
                 ("style", "check_style.py"))
SCANNER_MISSING = ("no passage scanner (PASSAGE_SCANNER unset",
                   "INCOMPLETE: the register layer never ran")
# The prose check imports its engine from the nested ai-sweep skill; an
# absent engine surfaces as an import error, the same "scanner missing"
# condition as an absent passage scanner — for that check only.
IMPORT_MISSING = ("ModuleNotFoundError", "ImportError")
# A standing failure in a check's output: the "FAIL:" summary block, or a
# worklist line ("  FAIL  L12 …").
FAIL_LINE = re.compile(r"FAIL:|^\s*FAIL\s", re.M)
# The whole digest, excluding References, must fit in this many rendered
# words before --finalize will write it.
WORD_CEILING = 4000


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_listing_sha256(path):
    """(sha256 of the sorted relative file listing, entry count) — a
    directory input is bound by membership, not contents. Byte-level
    drift inside a dir input is not covered; declare the file itself
    when its bytes matter."""
    names = []
    for root, _, files in os.walk(path):
        for fn in files:
            names.append(os.path.relpath(os.path.join(root, fn), path))
    h = hashlib.sha256()
    for n in sorted(names):
        h.update(n.encode("utf-8")); h.update(b"\0")
    return h.hexdigest(), len(names)


def parse_errata(path):
    """Titles of open ERRATA items that block completion: status: open
    without an explicit `finding-bearing: no`. ###-headed blocks where
    headers exist; a headerless file is one block."""
    text = open(path, encoding="utf-8", errors="replace").read()
    chunks = (re.split(r"(?m)^(?=### )", text) if "### " in text
              else [text])
    blocked = []
    for chunk in chunks:
        if errata_field(chunk, "status") != "open":
            continue
        if errata_field(chunk, "finding-bearing") == "no":
            continue
        title = next((l[4:].strip() for l in chunk.splitlines()
                      if l.startswith("### ")), chunk.strip()[:60])
        blocked.append(title)
    return blocked


INTERNAL_FIELD = re.compile(
    r"(?m)^[ \t]*(sources|severity-reason|ground|evidence|verdict|status)[ \t]*:")
SIG_STARS = re.compile(r"(?<=[0-9)%])\*{1,3}")
STRAY_MARKUP = (("**", "unclosed bold marker or bare star notation (put stars in a code span)"),
                ("__", "unclosed underscore marker"),
                ("`", "unclosed code span"), ("](", "broken link"),
                ("<!--", "comment text"))


class _TextOutsideCode(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.text = 0, []

    def handle_starttag(self, tag, attrs):
        if tag in ("code", "pre"):
            self.depth += 1

    def handle_endtag(self, tag):
        if tag in ("code", "pre") and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if not self.depth:
            self.text.append(data)


def render_problems(issues, sections):
    """Mechanical checks on what will render (step 7's deterministic half):
    an internal ledger field that would print in a body or section, and
    Markdown that failed to render (a marker left as literal text outside
    code). Both are read off the rendered text outside code and pre
    blocks, so a fenced example is never flagged. Run on every render; --finalize refuses on any."""
    problems = []
    parts = [(f"issue #{i['rank']}", i["body_raw"]) for i in issues]
    parts += [(f"## {k}", v) for k, v in sections.items() if v]
    for where, raw in parts:
        p = _TextOutsideCode()
        p.feed(md(raw))
        text = "".join(p.text)
        for m in INTERNAL_FIELD.finditer(text):
            problems.append(f"{where}: internal field `{m.group(1)}:` would "
                            "render — move it to the issue's field block or "
                            "cut it")
        # significance stars after a number (−0.215***, 58.46**) are content
        text = SIG_STARS.sub("", text)
        for marker, what in STRAY_MARKUP:
            if marker in text:
                at = text.index(marker)
                ctx = text[max(0, at - 30):at + 30].replace("\n", " ")
                problems.append(f"{where}: {what} renders as literal "
                                f"'{marker}' (…{ctx}…)")
    return problems


def _rendered_words(raw):
    """Word count of Markdown rendered to plain text (strips HTML tags)."""
    if not raw or not raw.strip():
        return 0
    txt = re.sub(r"<[^>]+>", " ", md(raw))
    txt = htmllib.unescape(txt)
    return len(txt.split())


ASSESSMENT_SUBHEAD = re.compile(
    r"^(?:\*\*(?:Avenues\b|What we know\b|Caveats\b)[^*]*\*\*|#{3,}\s+)",
    re.I | re.M,
)


def _assessment_synthesis_words(raw):
    """Word count of the opening synthesis of ## Assessment, before the first
    sub-block (**Avenues…**, **What we know**, **Caveats**, or ### heading)."""
    if not raw or not raw.strip():
        return 0
    m = ASSESSMENT_SUBHEAD.search(raw)
    lead = raw[:m.start()] if m else raw
    return _rendered_words(lead)


def digest_warnings(issues, sections):
    """Return (total_words, warnings): section lengths, missing or
    overlong one-line summaries, and the whole-digest word count
    (excluding References). Advisory here; --finalize separately refuses
    a digest over WORD_CEILING."""
    warnings = []
    sum_w = _rendered_words(sections.get("Summary", ""))
    asmt_raw = sections.get("Assessment", "")
    asmt_w = _rendered_words(asmt_raw)
    asmt_syn_w = _assessment_synthesis_words(asmt_raw)
    if sum_w > 320:
        warnings.append(
            f"## Summary is {sum_w} words (target <= 250)")
    if asmt_syn_w > 450:
        warnings.append(
            f"## Assessment synthesis is {asmt_syn_w} words (target <= 350; "
            "avoid walking through issues again)")
    elif asmt_w > 850:
        warnings.append(
            f"## Assessment is {asmt_w} words (keep synthesis, avenues, "
            "what we know, and caveats concise)")
    total = sum_w + asmt_w
    for iss in issues:
        f = iss["fields"]
        bw = _rendered_words(iss["body_raw"])
        sw = len(f["summary"].split()) if f.get("summary") else 0
        tw = len(iss["title"].split())
        total += tw + sw + bw
        if not f.get("summary"):
            warnings.append(
                f"issue #{iss['rank']} omits one-line 'summary:' field")
        elif sw > 35:
            warnings.append(
                f"issue #{iss['rank']} 'summary:' is {sw} words "
                "(keep to one crisp sentence, <= 30 words)")
    if total > WORD_CEILING:
        warnings.append(
            f"total rendered prose is {total:,} words excluding References; "
            f"--finalize refuses over {WORD_CEILING:,} (target <= 2,500 for "
            "most papers — merge coupled issues and cut repetition without "
            "compressing prose into shorthand)")
    return total, warnings


def run_checks(ledger, manifest_path, refusals, notes):
    """Run the two check scripts (facts, style) on the ledger as it stands. A
    check that fails refuses finalization. If the prose check cannot reach its
    optional passage scanner (or ai-sweep engine), that is not a failure: the
    reader check covers that judgement, and a note says so."""
    results = {}
    for name, script in CHECK_SCRIPTS:
        cmd = [sys.executable, os.path.join(HERE, script), ledger]
        if name == "facts" and manifest_path:
            cmd += ["--manifest", manifest_path]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=3600)
        except subprocess.TimeoutExpired:
            refusals.append(f"the {name} check did not finish within an "
                            "hour")
            continue
        out = r.stdout + r.stderr
        if r.returncode == 0:
            results[name] = "clean"
            continue
        scanner_down = (any(sig in out for sig in SCANNER_MISSING)
                        or (name == "style"
                            and any(sig in out for sig in IMPORT_MISSING)))
        if scanner_down and not FAIL_LINE.search(out):
            results[name] = "clean (no passage scanner)"
            notes.append(f"the {name} check ran without its passage "
                         "scanner; the reader check covers that judgement")
            continue
        tail = [l for l in out.strip().splitlines() if l][-4:]
        refusals.append(f"the {name} check fails ({script} exit "
                        f"{r.returncode}):")
        refusals += [f"    {l}" for l in tail]
    return results


def finalize_checks(src, review_dir, issues, manifest_path,
                    require_complete=True):
    """(manifest, refusals, notes) for --finalize. Refusals are matters of
    substance: no finished audit behind the digest, a citation to
    evidence the audit did not accept, an open upstream error that bears
    on a finding. Drift in an accepted file since the handoff, and report
    files the handoff does not mention, are notes: worth a look, never a
    reason to stop."""
    refusals, notes = [], []
    man = None
    if not manifest_path or not os.path.isfile(manifest_path):
        refusals.append("no audit handoff — HANDOFF.manifest.json is "
                        "missing (the audit declares accepted inputs in "
                        "HANDOFF.md; build_manifest.py records them)")
    else:
        try:
            man = json.load(open(manifest_path, encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            refusals.append(f"manifest unreadable ({exc}) — rebuild it "
                            "with build_manifest.py")
    if man is not None:
        handoff = os.path.join(review_dir, "HANDOFF.md")
        have = sha256_file(handoff) if os.path.isfile(handoff) else None
        if have is None:
            refusals.append("HANDOFF.md is missing — the manifest "
                            "declares a handoff that is not on disk")
        elif man.get("handoff_sha256") != have:
            refusals.append("manifest is stale — HANDOFF.md changed "
                            "since the manifest was built; re-run "
                            "build_manifest.py")
        if require_complete and man.get("status") != "COMPLETE":
            refusals.append(f"handoff status is {man.get('status')!r}, "
                            "not COMPLETE")
        if man.get("conflicts"):
            refusals.append("open finding-bearing conflicts declared: "
                            + "; ".join(man["conflicts"]))
        for rel, rec in sorted(man.get("inputs", {}).items()):
            p = os.path.join(review_dir, rel)
            if isinstance(rec, dict) and rec.get("dir"):
                if not os.path.isdir(p):
                    refusals.append(f"accepted primary missing: {rel}")
                else:
                    lsha, n = dir_listing_sha256(p)
                    if (lsha != rec.get("listing_sha256")
                            or n != rec.get("entries")):
                        notes.append(f"files in {rel} changed since the "
                                     "handoff")
            elif not os.path.isfile(p):
                refusals.append(f"accepted input missing: {rel}")
            elif sha256_file(p) != rec.get("sha256"):
                # Top-level review apparatus (CHANGELOG.md, ERRATA.md, ...) is
                # never evidence, so a line added to it cannot change what the
                # digest says. Declared primaries and files in subdirectories
                # (such as 04_replication_pkg/README.md) are never apparatus.
                is_primary = isinstance(rec, dict) and rec.get("primary")
                if is_primary or not is_apparatus(rel):
                    notes.append(f"{rel} changed since the handoff")
        inputs = set(man.get("inputs", {}))
        excluded = set(man.get("excluded", {}))
        dir_inputs = tuple(rel.rstrip("/") + "/" for rel, rec
                           in man.get("inputs", {}).items()
                           if isinstance(rec, dict) and rec.get("dir"))
        for iss in issues:
            for _, resolved in iss.get("resolved", []):
                if resolved in excluded or not (
                        resolved in inputs
                        or resolved.startswith(dir_inputs)):
                    refusals.append(f"issue #{iss['rank']} cites "
                                    f"{resolved} — outside the accepted "
                                    "input set")
        for name in report_class_files(review_dir):
            if (name in inputs or name in excluded
                    or name.startswith(dir_inputs)):
                continue
            notes.append(f"{name} is not mentioned in HANDOFF.md")
        errata = os.path.join(review_dir, "ERRATA.md")
        if os.path.isfile(errata):
            for title in parse_errata(errata):
                refusals.append("an open upstream error bears on a finding: "
                                f"{title}")
    return man, refusals, notes


def stale_check(src, out, review_dir):
    """Compare the existing digest's embedded build metadata against the
    files on disk now, then re-run finalization's structural checks so a
    drifted accepted input, a changed HANDOFF.md, or a new open
    finding-bearing ERRATA item is stale too. Mechanical detection: a
    changed ledger, source, manifest, or delivery state makes the
    rendered artifact stale whatever its prose says."""
    if not os.path.isfile(out):
        print(f"NO DIGEST — {out} does not exist")
        sys.exit(1)
    html_doc = open(out, encoding="utf-8", errors="replace").read()
    m = re.search(r"<!-- digest-build (\{.*?\}) -->", html_doc, re.S)
    if not m:
        print(f"STALE — {out} carries no build metadata (rendered before "
              "this check existed); rebuild before trusting it")
        sys.exit(1)
    try:
        meta = json.loads(m.group(1))
    except json.JSONDecodeError:
        print(f"STALE — embedded build metadata unreadable")
        sys.exit(1)
    problems = []
    if meta.get("ledger_sha256") != sha256_file(src):
        problems.append("ledger changed since this render")
    for rel, sha in sorted(meta.get("sources", {}).items()):
        p = os.path.join(review_dir, rel)
        if not os.path.isfile(p):
            problems.append(f"source missing: {rel}")
        elif sha256_file(p) != sha:
            problems.append(f"source changed since this render: {rel}")
    msha = meta.get("manifest_sha256")
    mpath = os.path.join(review_dir, "HANDOFF.manifest.json")
    if msha:
        if not os.path.isfile(mpath):
            problems.append("manifest missing")
        elif sha256_file(mpath) != msha:
            problems.append("manifest changed since this render")
    # Structural staleness — reuse finalization's handoff checks: the
    # HANDOFF↔manifest binding, open conflicts, open finding-bearing ERRATA,
    # and (here, though finalize only notes it) any accepted input other
    # than apparatus that changed since the handoff. CURRENT does not re-run the four check
    # scripts or the word ceiling; --finalize does.
    try:
        _, stale_issues, _ = parse(src)
    except SystemExit as exc:
        problems.append(f"ledger no longer parses: {exc.code}")
        stale_issues = None
    if stale_issues is not None:
        for rank, fname, note in check_sources(stale_issues, review_dir):
            problems.append(f"cited source unresolved — issue #{rank}: "
                            f"{fname} ({note})")
        if os.path.isfile(mpath) or meta.get("mode") == "final":
            _, refusals, notes = finalize_checks(
                src, review_dir, stale_issues, mpath,
                require_complete=(meta.get("mode") == "final"))
            problems += refusals
            problems += [n for n in notes if "changed since the handoff" in n]
        else:
            errata = os.path.join(review_dir, "ERRATA.md")
            if os.path.isfile(errata):
                for title in parse_errata(errata):
                    problems.append("open ERRATA item blocks currency: "
                                    f"{title}")
    if problems:
        print(f"STALE — {out} (built {meta.get('built')}, mode "
              f"{meta.get('mode')}):")
        for p in problems:
            print(f"  - {p}")
        sys.exit(1)
    print(f"CURRENT — {out} (built {meta.get('built')}, "
          f"mode {meta.get('mode')})")
    sys.exit(0)


PROVENANCE = "Produced by AI agents and not independently verified."


def esc(s):
    return htmllib.escape(s, quote=True)


def build_comment(mode, ledger_sha, manifest_sha, source_shas):
    """Invisible build metadata — bound to the delivered file itself, so
    staleness detection never depends on a sidecar surviving. Reader-
    invisible. The one visible statement of origin is PROVENANCE, under the
    title."""
    meta = {"mode": mode,
            "built": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "ledger_sha256": ledger_sha,
            "manifest_sha256": manifest_sha,
            "sources": source_shas}
    return ("<!-- digest-build " + json.dumps(meta, sort_keys=True)
            + " -->")


def render(meta, issues, sections, md_filename, build=""):
    chips = []
    for iss in issues:
        f = iss["fields"]
        summary = (f'\n    <span class="isum">{esc(f["summary"])}</span>'
                   if f.get("summary") else "")
        gnd_html = (f'<span class="gnd {iss["ground_class"]}">'
                    f'{esc(iss["ground_label"])}</span> &middot; '
                    if iss.get("ground_label") else "")
        chips.append(f"""
<details class="issue">
<summary>
  <span class="rank">#{iss['rank']}</span>
  <span class="icol">
    <span class="ititle">{esc(iss['title'])}</span>
    <span class="imeta"><span class="sev {iss['sev_class']}">{esc(f['severity'])}</span> &middot; {gnd_html}{esc(f['category'])}</span>{summary}
  </span>
</summary>
<div class="ibody">
{iss['body_html']}
</div>
</details>""")

    sections_html = {k: md(v) for k, v in sections.items()}

    md_parts = [f"# {meta['paper']}", "", f"*{PROVENANCE}*", "",
                "## Summary", "", sections["Summary"], "",
                "## Potential issues", ""]
    if not issues:
        md_parts.append("The review records no supported issues.")
        md_parts.append("")
    for iss in issues:
        f = iss["fields"]
        meta_bits = [f["severity"]]
        if iss.get("ground_label"):
            meta_bits.append(iss["ground_label"])
        meta_bits.append(f["category"])
        md_parts += [f"### {iss['rank']}. {iss['title']}", "",
                     f"*{' · '.join(meta_bits)}*"]
        if f.get("summary"):
            md_parts += ["", f"*{f['summary']}*"]
        md_parts += ["", iss["body_raw"], ""]
    md_parts += ["## Assessment", "", sections["Assessment"], ""]
    if sections.get("References"):
        md_parts += ["## References", "", sections["References"], ""]
    md_json = json.dumps("\n".join(md_parts)).replace("</", "<\\/")

    refs_block = (f"<h2>References</h2>\n{sections_html['References']}"
                  if sections.get("References") else "")
    return TEMPLATE.replace("{{PAPER}}", esc(meta["paper"])) \
        .replace("{{PROVENANCE}}", esc(PROVENANCE)) \
        .replace("{{CLAIMS}}", sections_html["Summary"]) \
        .replace("{{ISSUES}}", "\n".join(chips)) \
        .replace("{{NOISSUES}}", "" if issues else
                 '<p>The review records no supported issues.</p>') \
        .replace("{{CONCLUSION}}", sections_html["Assessment"]) \
        .replace("{{REFERENCES}}", refs_block) \
        .replace("{{MD_JSON}}", md_json) \
        .replace("{{MD_FILE}}", esc(md_filename)) \
        .replace("</body>", build + "\n</body>")


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review digest — {{PAPER}}</title>
<style>
  :root { --ink:#202122; --mut:#54595d; --line:#a2a9b1; --soft:#c8ccd1;
          --bg:#ffffff; --pale:#f1efe8; --accent:#0645ad; }
  * { box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
         Inter, Helvetica, Arial, sans-serif; color: var(--ink);
         background: var(--bg); max-width: 680px; margin: 0 auto;
         padding: 34px 24px 80px; line-height: 1.6; font-size: 15px;
         position: relative; }
  h1, h2 { font-family: "Linux Libertine", Georgia, "Times New Roman", serif;
           font-weight: 400; color: #000; line-height: 1.3; }
  h1 { font-size: 1.7em; margin: 0 0 .4em; padding-bottom: .22em;
       padding-right: 76px; border-bottom: 1px solid var(--line); }
  .topbar { position: absolute; top: 30px; right: 24px; display: flex;
            gap: 4px; }
  .topbar button { background: none; border: none; padding: 5px;
      cursor: pointer; color: var(--mut); border-radius: 4px;
      display: inline-flex; align-items: center; }
  .topbar button:hover { color: var(--ink); background: var(--pale); }
  h2 { font-size: 1.4em; margin: 1.6em 0 .5em; padding-bottom: .14em;
       border-bottom: 1px solid var(--line); }
  p { margin: .55em 0; }
  .prov { font-size: .9em; color: var(--mut); margin: -.1em 0 1em; }

  .controls { font-size: .9em; color: var(--mut); margin: 0 0 .3em; }
  .controls button { background: none; border: none; padding: 0;
      cursor: pointer; color: var(--accent); font: inherit; }
  .controls button:hover { text-decoration: underline; }
  .controls .dot { margin: 0 .4em; color: var(--soft); }

  details.issue summary { display: flex; align-items: baseline; gap: 10px;
      padding: 10px 4px; cursor: pointer; list-style: none; }
  details.issue summary::-webkit-details-marker { display: none; }
  details.issue summary::before { content: "\\25B8"; color: var(--mut);
      font-size: .72em; flex: none; transition: transform .12s; }
  details.issue[open] summary::before { transform: rotate(90deg); }
  details.issue summary:hover { background: var(--pale); }
  .rank { color: var(--mut); font-size: .88em; flex: none; min-width: 1.8em; }
  .icol { flex: 1; }
  .ititle { font-weight: 600; display: block; }
  .imeta { display: block; font-size: .84em; color: var(--mut);
           margin-top: 1px; }
  .sev { font-weight: 600; }
  .sev-critical { color: #b32424; }
  .sev-high     { color: #ac6600; }
  .sev-medium   { color: #7a6a00; }
  .sev-low      { color: var(--mut); }
  .gnd { display: inline-block; padding: 0 5px; border-radius: 3px;
         font-size: .92em; font-weight: 500; }
  .gnd-error { background: #fce8e6; color: #a50e0e; }
  .gnd-reach { background: #eef1f4; color: #3c4043; }

  .isum { display: block; color: var(--mut); font-size: .92em;
          font-style: italic; margin-top: 3px; line-height: 1.45; }
  .ibody { padding: 0 4px 18px 34px; }
  .ibody p { margin: .6em 0; }
  .ibody > :first-child { margin-top: .1em; }
  .ibody ul, .ibody ol { margin: .6em 0; padding-left: 1.6em; }
  .ibody table { border-collapse: collapse; margin: .8em 0; }
  .ibody th, .ibody td { border: 1px solid var(--line); padding: .3em .7em;
                         text-align: left; }
  .ibody th { background: var(--pale); }
  .ibody code { background: var(--pale); padding: .05em .3em;
                font-size: .9em; }
  .ibody pre { background: var(--pale); padding: 10px 12px;
               overflow-x: auto; }
  .ibody pre code { background: none; border: none; padding: 0; }

  @media print {
    .controls, .topbar { display: none; }
    details.issue summary::before { content: "\\25BE"; }
    details.issue summary:hover { background: none; }
  }
</style>
</head>
<body>
<div class="topbar">
  <button type="button" id="pdf" title="Save as PDF" aria-label="Save as PDF">
    <svg viewBox="0 0 16 16" width="17" height="17" fill="none"
         stroke="currentColor" stroke-width="1.3" stroke-linecap="round"
         stroke-linejoin="round" aria-hidden="true">
      <path d="M4 1.5h5.5L13 5v9.5H4z"/>
      <path d="M9.5 1.5V5H13"/>
      <path d="M8 7.2v4.1m0 0l-1.7-1.7M8 11.3l1.7-1.7"/>
    </svg>
  </button>
  <button type="button" id="md" title="Save as Markdown" aria-label="Save as Markdown">
    <svg viewBox="0 0 24 15" width="24" height="15" fill="none"
         stroke="currentColor" stroke-width="1.5" stroke-linecap="round"
         stroke-linejoin="round" aria-hidden="true">
      <rect x="1" y="1" width="22" height="13" rx="1.6"/>
      <path d="M4.5 10.5V4.5l3 4 3-4v6"/>
      <path d="M16 4.5v4.5m0 0l-2-2m2 2l2-2"/>
    </svg>
  </button>
</div>
<h1>{{PAPER}}</h1>
<p class="prov">{{PROVENANCE}}</p>

<h2>Summary</h2>
{{CLAIMS}}

<h2>Potential issues</h2>
<div class="controls">
  <button type="button" id="ex">expand all</button><span class="dot">&middot;</span><button type="button" id="co">collapse all</button>
</div>

{{ISSUES}}{{NOISSUES}}

<h2>Assessment</h2>
{{CONCLUSION}}

{{REFERENCES}}

<script>
const DIGEST_MD = {{MD_JSON}};
document.getElementById('ex').onclick = function () {
  document.querySelectorAll('details').forEach(function (d) { d.open = true; });
};
document.getElementById('co').onclick = function () {
  document.querySelectorAll('details').forEach(function (d) { d.open = false; });
};
document.getElementById('pdf').onclick = function () { window.print(); };
document.getElementById('md').onclick = function () {
  var blob = new Blob([DIGEST_MD], {type: 'text/markdown;charset=utf-8'});
  var a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = "{{MD_FILE}}";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(a.href);
};
window.onbeforeprint = function () {
  document.querySelectorAll('details').forEach(function (d) { d.open = true; });
};
</script>
</body>
</html>
"""


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    src = args[0]
    out, review_dir, check = None, None, True
    finalize_mode = stale = False
    manifest_arg = None
    i = 1
    while i < len(args):
        if args[i] == "-o":
            out = args[i + 1]; i += 2
        elif args[i] == "--review-dir":
            review_dir = args[i + 1]; i += 2
        elif args[i] == "--manifest":
            manifest_arg = args[i + 1]; i += 2
        elif args[i] == "--no-source-check":
            check = False; i += 1
        elif args[i] == "--finalize":
            finalize_mode = True; i += 1
        elif args[i] == "--stale-check":
            stale = True; i += 1
        else:
            die(f"unknown argument {args[i]!r}")
    if not os.path.isfile(src):
        die(f"no such file: {src}")
    review_dir = review_dir or os.path.dirname(os.path.abspath(src))
    out = out or os.path.join(review_dir, "DIGEST.html")

    if stale:
        stale_check(src, out, review_dir)   # exits

    meta, issues, sections = parse(src)

    missing = check_sources(issues, review_dir)
    for rank, fname, note in missing:
        print(f"  MISSING SOURCE — issue #{rank}: {fname} "
              f"({note}; under {review_dir})", file=sys.stderr)
    if check and missing:
        sys.exit(f"render_digest: {len(missing)} named source file(s) missing; "
                 f"the digest asserts evidence that is not on disk. "
                 f"Fix ISSUES.md or pass --no-source-check for drafts.")

    manifest_path = manifest_arg or os.path.join(
        review_dir, "HANDOFF.manifest.json")
    manifest_path = manifest_path if os.path.isfile(manifest_path) \
        or finalize_mode else None
    ledger_sha = sha256_file(src)

    mode, check_results, notes = "preview", {}, []
    total_words, len_warns = digest_warnings(issues, sections)
    if not finalize_mode:
        for prob in render_problems(issues, sections):
            print(f"  RENDER — {prob}", file=sys.stderr)
    for w in len_warns:
        print(f"  DIGEST WARN — {w}", file=sys.stderr)
    if finalize_mode:
        if not check:
            die("--finalize cannot be combined with --no-source-check")
        if meta["status"] != "COMPLETE":
            die(f"finalize refuses: ledger status is {meta['status']!r} "
                "— an unfinished or blocked review renders only as a "
                "preview, never a completed digest")
        man, refusals, notes = finalize_checks(src, review_dir, issues,
                                               manifest_path)
        if man is not None:
            check_results = run_checks(src, manifest_path, refusals, notes)
        refusals += render_problems(issues, sections)
        if total_words > WORD_CEILING:
            refusals.append(f"the digest is {total_words:,} words excluding "
                            f"References; the ceiling is {WORD_CEILING:,}")
        for n in notes:
            print(f"  NOTE — {n}", file=sys.stderr)
        if refusals:
            print("FINALIZE REFUSED:", file=sys.stderr)
            for r in refusals:
                print(f"  - {r}", file=sys.stderr)
            sys.exit(1)
        mode = "final"
        print("rendering final digest")

    source_shas = {}
    for iss in issues:
        for _, resolved in iss.get("resolved", []):
            p = os.path.join(review_dir, resolved)
            if os.path.isfile(p):
                source_shas[resolved] = sha256_file(p)
    manifest_sha = (sha256_file(manifest_path)
                    if manifest_path and os.path.isfile(manifest_path)
                    else None)
    comment = build_comment(mode, ledger_sha, manifest_sha, source_shas)

    md_filename = os.path.splitext(os.path.basename(out))[0] + ".md"
    html_doc = render(meta, issues, sections, md_filename, build=comment)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html_doc)
    print(f"wrote {out} ({len(issues)} issues, {total_words:,} words, "
          f"{len(html_doc)/1024:.0f} KB) [{mode}]")
    if check_results:
        print("checks: " + "; ".join(f"{k} {v}"
                                     for k, v in check_results.items()))


if __name__ == "__main__":
    main()
