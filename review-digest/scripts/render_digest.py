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
    fact. A preview is never a completed digest, and says so to its reader:
    "Preview: not final" is printed at the top of the page and of its
    Markdown export.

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
      * the digest is over 4,000 rendered words excluding References;
      * the audit left no soundness record (work/audit/soundness.md):
        nobody has judged whether the review's findings are right;
      * that record has no block for a `### D…` or `### F…` finding of
        SYNTHESIS.md, or no `### Whole review` or `### Opening section`
        block;
      * that record still has an open ruling, or SYNTHESIS.md says
        `Replication: UNSOUND`. A block is closed when its ruling is
        `sound`; or `withdraw` and its finding is no longer in
        SYNTHESIS.md (nor, for a block headed by the ID of a stage,
        module or chain-map finding, in the chain map or a stage or
        module report); or it is an `### ADD…` block ruled `withdraw`.
        Any other block is open; `### Whole review`, `### Opening
        section`, and a block whose heading names no finding or claim
        are never closed by `withdraw`. A block left open by its ruling,
        those included, is also closed by a line `operator: keep —
        <reason> (<yyyy-mm-dd>)` beneath it: a dispute the operator
        decided, which may not stand beside `Replication: TRUSTWORTHY`;
      * SYNTHESIS.md says `Replication: OPEN` with no line `open because:
        <reason>` under `## Status`;
      * either fresh read of the digest is missing or was made on an
        earlier text of the ledger: work/digest/fairness-read.md (the
        digest against the paper) and work/digest/reader-check.md (the
        digest against the review) each end with `issues-sha256: <hash>`
        for the ledger text they read;
      * the fairness read lacks a block with a `ruling:` line for an
        issue of the ledger (`### <n>. <title>`), for the Summary
        (`### Summary`) or for the Assessment (`### Assessment`), or any
        block's ruling is not `fair`. The last `ruling:` line of a block
        is the one that counts, so a block updated after a fix keeps
        its history: `ruling: fair` and `corrected: <first ruling> — …`.
        A block ruled `reword` or `unsound` passes only with a line
        `operator: keep — <reason> (<yyyy-mm-dd>)` beneath the ruling: the
        operator decided the dispute by keeping the issue as it is;
      * an issue's block in the fairness read has no text after
        `reading:`, `reasoning:`, `fit:`, `reply:` or `wording:`, or no
        page (`p. 4`, `pp. 4-5`, `page 4`) in its `reading:` or `reply:`;
        or the block for the Summary or the Assessment holds fewer than 15
        words apart from its ruling. A `### Missing` block (faults the
        digest leaves out) needs no ruling and is not read for one;
      * the fairness read's `### Missing` block lists a fault and the
        fidelity read has no heading or line beginning `Missing`, under
        which that reader says what became of each. The items are printed
        as NOTEs either way;
      * the fidelity read holds fewer than 40 words apart from its
        stamp, or rules an issue unsound.

  --issues-hash — print the ledger's hash for those stamps and exit.

    It prints, without refusing, a NOTE for an accepted file that changed
    since the handoff and for a report file HANDOFF.md does not mention.
    Edit the ledger as often as needed and run --finalize again; after an
    edit, a fresh reader reads the changed passages and renews the stamps.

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
  ground: error               # optional: error | reach | none (renders Error | Design & reach | no label)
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
import csv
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
# An issue that maps to no failing claim and is neither a verified mistake nor
# a statement beyond its evidence: the line is written and no label renders.
GROUND_NONE = "none"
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
            if gk not in GROUND_LABEL and gk != GROUND_NONE:
                die(f"issue #{iss['rank']}: ground {f['ground']!r} not in "
                    f"{sorted([*GROUND_LABEL, GROUND_NONE])}")
            if gk != GROUND_NONE:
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
            index.setdefault(fn, []).append(os.path.relpath(os.path.join(root, fn),
                                                            review_dir))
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
from corpus_rules import APPARATUS_FILES, errata_field, is_apparatus, is_excluded, skip_dir  # noqa: E402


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
    """Titles of ERRATA items that block completion: every item that is
    neither `status: closed` nor `finding-bearing: no`. A half-written
    item (missing `status:` or using another status value) blocks.
    ###-headed blocks where headers exist; a headerless file is one block,
    skipping a title/intro chunk with no errata fields."""
    text = open(path, encoding="utf-8", errors="replace").read()
    chunks = (re.split(r"(?m)^(?=### )", text) if "### " in text
              else [text])
    blocked = []
    for chunk in chunks:
        if not chunk.startswith("### ") and not any(
            errata_field(chunk, k)
            for k in ("status", "finding-bearing", "route", "FOR-AUDIT-REVIEW")
        ):
            continue  # file heading or introduction, not an item
        if errata_field(chunk, "status") == "closed":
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
    """Mechanical checks on what will render (the deterministic half of finalization, step 4):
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
                if is_excluded(resolved, excluded) or not (
                        resolved in inputs
                        or resolved.startswith(dir_inputs)):
                    refusals.append(f"issue #{iss['rank']} cites "
                                    f"{resolved} — outside the accepted "
                                    "input set")
        for name in report_class_files(review_dir):
            if (name in inputs or is_excluded(name, excluded)
                    or name.startswith(dir_inputs)):
                continue
            notes.append(f"{name} is not mentioned in HANDOFF.md — the audit "
                         "lists a file that is evidence under `## inputs` or "
                         "`## primaries` and any other under `## excluded`; "
                         "this note refuses nothing")
        errata = os.path.join(review_dir, "ERRATA.md")
        if os.path.isfile(errata):
            for title in parse_errata(errata):
                refusals.append("an open upstream error bears on a finding: "
                                f"{title}")
    return man, refusals, notes


SOUNDNESS_RECORD = os.path.join("work", "audit", "soundness.md")
SYNTHESIS = "SYNTHESIS.md"
CLAIM_LEDGER = os.path.join("analysis", "claims", "claim-ledger.csv")
FAIRNESS_READ = os.path.join("work", "digest", "fairness-read.md")
FIDELITY_READ = os.path.join("work", "digest", "reader-check.md")
FRESH_READS = (
    (FAIRNESS_READ, "fairness read (the digest against the paper)"),
    (FIDELITY_READ, "fidelity read (the digest against the review)"),
)
STAMP_RE = re.compile(r"^[ \t>*_`-]*issues-sha256[*_`]*\s*:[*_`\s]*([0-9a-f]{64})[*_`]*\s*$",
                      re.M | re.I)
UNSOUND_RE = re.compile(r"^[ \t*_`-]*ruling[*_`]*\s*:\s*[*_`]*unsound\b", re.M | re.I)
RULING_RE = re.compile(r"^[ \t*_`-]*ruling[*_`]*\s*:[*_`\s]*([a-z]+)", re.M | re.I)
BLOCK_HEAD_RE = re.compile(r"^###[ \t]+(.+?)[ \t]*$", re.M)
_BLOCK_END_RE = re.compile(r"^(?:##[ \t]+|---+[ \t]*$)", re.M)
# A fairness-read block: `### 3. Title` (also `### Issue 3 …`, `### #3 …`),
# `### Summary`, `### Assessment`.
FAIR_ISSUE_RE = re.compile(r"(?:issue\s+)?#?(\d+)(?!\w)", re.I)
FAIR_SECTION_RE = re.compile(r"(summary|assessment)\b", re.I)
FAIR_RULINGS = ("fair", "reword", "unsound")
FIDELITY_MIN_WORDS = 40
# What each issue's block answers, and what the two section blocks hold.
FAIR_FIELDS = ("reading", "reasoning", "fit", "reply", "wording")
FAIR_SECTION_MIN_WORDS = 15
FAIR_LABEL_RE = re.compile(
    r"^[ \t>*_`-]*(ruling|corrected|" + "|".join(FAIR_FIELDS) + r")[*_`]*[ \t]*:", re.M | re.I)
# `p. 4`, `pp. 4-5`, `page 4`; an appendix page may carry its letter (`p. A12`).
PAGE_REF_RE = re.compile(r"(?i:\bpp?\.|\bpages?\b)\s*[A-Z]{0,2}-?\d")
FAIR_MISSING_RE = re.compile(r"[*_`]*missing[*_`]*[.:]?[*_`]*", re.I)
# A `### Missing` block that lists nothing.
FAIR_NO_MISSING_RE = re.compile(r"[\W_]*(?:none|nothing|n/?a|no faults?)(?:\s+(?:found|missing|listed|noted))?[\W_]*", re.I)
# Where the fidelity read answers the fairness read's `### Missing` block.
FIDELITY_MISSING_RE = re.compile(r"(?mi)^[ \t>#*_`-]*missing\b")

# ---- the audit's soundness record -----------------------------------------
# These functions restate rules that review/scripts/check_manifest.py
# (soundness_rulings, soundness_gaps, synthesis_status, open_because) also applies. They are copied, not
# imported: the digest is finalized from this skill's own folder, and a gate
# that reached into a sibling skill's scripts would fail, or be skipped, where
# that skill is absent or at another version. tests/test_render_digest.py
# holds the two copies to the same answers wherever both skills are present.
SOUND_RULINGS = ("sound", "reword", "rebuild", "withdraw", "add")
_SYN_FINDING = re.compile(r"(?m)^###\s+([DF]\d+[a-z]?)\b")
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
# A dispute the operator decided by keeping the text as it is, written under
# the unchanged ruling: `operator: keep — <reason> (2026-12-25)`. Read in the
# audit's soundness record and in the fairness read alike.
OPERATOR_KEEP_RE = re.compile(
    r"(?mi)^[ \t>*_`-]*operator[*_`]*[ \t]*:[ \t*_`]*keep\b[*_`]*[ \t]*[—–-]+[ \t]*"
    r"(?!\()[^\n]*?\w[^\n]*?\(\d{4}-\d{2}-\d{2}\)")
# Where a stage, module or chain-map finding is stated.
FINDING_FILES = (os.path.join("analysis", "claims", "chain-map.md"),
                 os.path.join("review", "paper-REPORT.md"),
                 os.path.join("review", "code-and-data-REPORT.md"),
                 os.path.join("review", "claims-REPORT.md"))
MODULE_REPORT_DIR = os.path.join("analysis", "code-and-data")
_SOUND_RULING = re.compile(r"(?mi)^[ \t>*_`-]*ruling[*_`]*\s*:[*_`\s]*([a-z]+)")
_REPLICATION = re.compile(r"(?i)\bReplication[*_`]*[ \t]*:[ \t*_`]*([A-Za-z]+)")
_OPEN_BECAUSE = re.compile(r"(?mi)^[ \t>*_`-]*open because[*_`]*[ \t]*:[ \t*_`]*\w")


def standing_finding_ids(review_dir):
    """{ID: file} for each ID that heads a `### ` block of the chain map or of
    a stage or module report: the findings those files still state."""
    files = list(FINDING_FILES)
    mod_dir = os.path.join(review_dir, MODULE_REPORT_DIR)
    if os.path.isdir(mod_dir):
        files += sorted(os.path.join(MODULE_REPORT_DIR, n) for n in os.listdir(mod_dir)
                        if n.endswith("-REPORT.md"))
    out = {}
    for rel in files:
        path = os.path.join(review_dir, rel)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            for head in BLOCK_HEAD_RE.findall(fh.read()):
                bid = _match_block_id(head)
                if bid:
                    out.setdefault(bid, rel.replace(os.sep, "/"))
    return out


def soundness_rulings(record_text, synthesis_text="", claim_ids=(), standing_ids=()):
    """[(heading, ruling, state)] for each `### ` block of the soundness
    record; the first `ruling:` line of a block is its ruling. state:
    "closed" (`sound`, unless the block is still titled ADD; `withdraw` on a
    finding no longer a `### D…`/`### F…` heading of SYNTHESIS.md, nor a
    claim_id of the claim ledger, nor one of `standing_ids`, the IDs that
    still head a block of the chain map or of a stage or module report;
    `withdraw` on an `### ADD…` block), "open"
    (any other ruling, `withdraw` on a block that names no finding or claim,
    `### Whole review` and `### Opening section` among them, included),
    "kept" (a block open on a dispute that carries a line `operator: keep —
    <reason> (<yyyy-mm-dd>)`, which closes it),
    "none" (no `ruling:` line), or "invalid" (a word that is not a ruling)."""
    syn_ids = set(_SYN_FINDING.findall(synthesis_text or ""))
    claim_ids = set(claim_ids or ())
    standing_ids = set(standing_ids or ())
    heads = list(BLOCK_HEAD_RE.finditer(record_text))
    out = []
    for i, m in enumerate(heads):
        head = m.group(1)
        body = record_text[m.end(): heads[i + 1].start() if i + 1 < len(heads)
                           else len(record_text)]
        rm = _SOUND_RULING.search(body)
        if not rm:
            out.append((head, None, "none"))
            continue
        ruling = rm.group(1).lower()
        bid = _match_block_id(head)
        ids = {bid} if bid else set(_NAMED_ID.findall(head))
        if any(pat.match(head) for _, pat in SECTION_BLOCKS):
            ids = set()
        if ruling not in SOUND_RULINGS:
            state = "invalid"
        elif _ADD_HEAD.match(head):
            state = "closed" if ruling == "withdraw" else "open"
        elif ruling == "sound":
            state = "closed"
        elif ruling == "withdraw" and ids and not ids & (syn_ids | claim_ids | standing_ids):
            state = "closed"
        else:
            state = "open"
        if (state == "open" and not (_ADD_HEAD.match(head) and ruling == "sound")
                and OPERATOR_KEEP_RE.search(body)):
            state = "kept"
        out.append((head, ruling, state))
    return out


def soundness_gaps(record_text, synthesis_text=""):
    """(findings of SYNTHESIS.md with no block in the record, section blocks
    that are missing from it)."""
    heads = [m.group(1) for m in BLOCK_HEAD_RE.finditer(record_text)]
    return ([fid for fid in dict.fromkeys(_SYN_FINDING.findall(synthesis_text or ""))
             if not any(re.match(rf"{re.escape(fid)}\b", h) for h in heads)],
            [name for name, pat in SECTION_BLOCKS if not any(pat.match(h) for h in heads)])


def open_because(synthesis_text):
    """True when `## Status` of SYNTHESIS.md has an `open because: <reason>` line."""
    sec = re.search(r"(?ms)^##\s+Status\b(.*?)(?=^##\s|\Z)", synthesis_text)
    return bool(sec and _OPEN_BECAUSE.search(sec.group(1)))


def replication_rating(synthesis_text):
    """The word after `Replication:` in SYNTHESIS.md (upper case), read from
    its `## Status` section, or failing that from above its first `## `
    heading; None when neither states one."""
    sec = re.search(r"(?ms)^##\s+Status\b(.*?)(?=^##\s|\Z)", synthesis_text)
    rm = (_REPLICATION.search(sec.group(1)) if sec else None) or _REPLICATION.search(
        re.split(r"(?m)^##\s", synthesis_text, maxsplit=1)[0])
    return rm.group(1).upper() if rm else None


def _claim_ids(review_dir):
    path = os.path.join(review_dir, CLAIM_LEDGER)
    if not os.path.isfile(path):
        return set()
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        rd = csv.DictReader(fh)
        cols = {(c or "").strip().lower(): c for c in (rd.fieldnames or [])}
        col = cols.get("claim_id") or cols.get("id")
        return ({(row.get(col) or "").strip() for row in rd} - {""}) if col else set()


def soundness_refusals(review_dir):
    """Refusals from the audit's side: no soundness record, a finding or a
    required section it never ruled on, a ruling in it still open, a synthesis
    the audit rates UNSOUND, or one rated OPEN with no reason given."""
    out = []
    syn_path = os.path.join(review_dir, SYNTHESIS)
    syn_text = ""
    if os.path.isfile(syn_path):
        with open(syn_path, encoding="utf-8", errors="replace") as fh:
            syn_text = fh.read()
    rec = os.path.join(review_dir, SOUNDNESS_RECORD)
    if not os.path.isfile(rec):
        out.append(f"the audit left no soundness record ({SOUNDNESS_RECORD}) — "
                   "nobody has judged whether the review's findings are right; "
                   "run audit-review's soundness step (its short path covers a "
                   "review audited before that step existed), then rebuild the "
                   "handoff")
    else:
        with open(rec, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        tail = (" — the finding is corrected and read again in audit-review, "
                "which closes the ruling; a digest is finalized only from a "
                "review whose every ruling is closed")
        unruled, no_section = soundness_gaps(text, syn_text)
        for fid in unruled:
            out.append(f"the audit's soundness record has no block for finding {fid} of "
                       f"{SYNTHESIS} ({SOUNDNESS_RECORD}) — nobody has judged whether it is "
                       "right; audit-review rules on it, then the handoff is rebuilt")
        for name in no_section:
            out.append(f"the audit's soundness record has no '### {name}' block "
                       f"({SOUNDNESS_RECORD}) — audit-review writes it, with a `ruling:` "
                       "line, and it cannot be closed by `withdraw`")
        kept = []
        for head, ruling, state in soundness_rulings(text, syn_text,
                                                     _claim_ids(review_dir),
                                                     standing_finding_ids(review_dir)):
            bid = _match_block_id(head)
            label = bid if bid else f"'{head}'"
            if state == "kept":
                kept.append(label)
            elif state == "open" and ruling == "sound" and _ADD_HEAD.match(head):
                out.append(f"the audit's soundness record: `### {head}` {ADD_SOUND} "
                           f"({SOUNDNESS_RECORD}) — a digest is finalized only from a "
                           "review whose every ruling is closed")
            elif state == "open":
                out.append("the audit's soundness record still has an open "
                           f"ruling: `{ruling}` on {label} ({SOUNDNESS_RECORD})"
                           + tail)
            elif state == "none":
                out.append(f"the audit's soundness record has a block with no "
                           f"`ruling:` line: '{head}' ({SOUNDNESS_RECORD})" + tail)
            elif state == "invalid":
                out.append(f"the audit's soundness record rules '{head}' "
                           f"`{ruling}`, which is not one of "
                           f"{', '.join(SOUND_RULINGS)} ({SOUNDNESS_RECORD})" + tail)
        if kept and replication_rating(syn_text) == "TRUSTWORTHY":
            out.append(f"the audit's soundness record closes {', '.join(kept)} by `operator: "
                       f"keep` while {SYNTHESIS} says Replication: TRUSTWORTHY "
                       f"({SOUNDNESS_RECORD}) — the audit did not rule that text sound: the "
                       "rating is OPEN, with an `open because:` line that names the dispute, "
                       "which the digest repeats in its Caveats")
    if replication_rating(syn_text) == "UNSOUND":
        out.append(f"{SYNTHESIS} says Replication: UNSOUND — the audit rates the "
                   "review's own evidence or reasoning unsound; the review goes "
                   "back to audit-review, and the digest is finalized once the "
                   "rating is lifted")
    if replication_rating(syn_text) == "OPEN" and not open_because(syn_text):
        out.append(f"{SYNTHESIS} says Replication: OPEN with no line `open because: "
                   "<what was not re-run or not settled, and why>` under ## Status — "
                   "audit-review adds it, and the digest repeats it in its Caveats")
    return out


# ---- the two fresh reads ---------------------------------------------------
def _block_body(text, heads, i):
    end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
    chunk = text[heads[i].end():end]
    m_end = _BLOCK_END_RE.search(chunk)
    return chunk[:m_end.start()] if m_end else chunk


def fairness_blocks(text):
    """{key: (heading, last ruling or None, text)} for the blocks of a fairness
    read. key is an issue number (int) for `### <n>. …`, "Summary" or
    "Assessment" for those two blocks, and the heading itself for any other
    `### ` block. The last `ruling:` line of a block is the one that counts;
    a later block under the same key (a re-read appended to the file)
    continues the earlier one, and its text is added to it. `### Missing`
    lists faults the digest leaves out: it takes no ruling and is left out."""
    heads = list(BLOCK_HEAD_RE.finditer(text))
    blocks = {}
    for i, m in enumerate(heads):
        head = m.group(1).strip()
        clean_head = re.sub(r"^[*_`]+|[*_`]+$", "", head).strip()
        body = _block_body(text, heads, i)
        if FAIR_MISSING_RE.fullmatch(clean_head):
            continue
        im, sm = FAIR_ISSUE_RE.match(clean_head), FAIR_SECTION_RE.match(clean_head)
        key = int(im.group(1)) if im else (sm.group(1).capitalize() if sm else clean_head)
        rulings = RULING_RE.findall(body)
        _, before, earlier = blocks.get(key, (None, None, ""))
        blocks[key] = (clean_head, rulings[-1].lower() if rulings else before, earlier + "\n" + body)
    return blocks


def fairness_missing_items(text):
    """The faults a fairness read lists under `### Missing` (visible in the
    article, absent from the digest), one string each; a line that says only
    that there is none is not an item."""
    heads = list(BLOCK_HEAD_RE.finditer(text))
    items = []
    for i, m in enumerate(heads):
        clean_head = re.sub(r"^[*_`]+|[*_`]+$", "", m.group(1).strip()).strip()
        if not FAIR_MISSING_RE.fullmatch(clean_head):
            continue
        body = _block_body(text, heads, i)
        body = re.sub(r"(?mi)^[ \t>*_`-]*ruling[*_`]*\s*:.*$", "", STAMP_RE.sub("", body))   # it takes no ruling
        for para in re.split(r"\n\s*\n|\n(?=[ \t]*(?:[-*+]|\d+[.)])[ \t])", body):
            item = " ".join(re.sub(r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+", "", para).split())
            if item and not FAIR_NO_MISSING_RE.fullmatch(item):
                items.append(item)
    return items


def missing_refusals(review_dir):
    """(refusals, notes) for the faults the fairness read lists as missing
    from the digest. Each is a note, so that none passes unseen; and the
    fidelity read must say what became of them, under a heading or a line
    that begins `Missing`. Whether it dealt with each rightly no script can
    tell."""
    texts = []
    for rel in (FAIRNESS_READ, FIDELITY_READ):
        path = os.path.join(review_dir, rel)
        if not os.path.isfile(path):
            return [], []
        with open(path, encoding="utf-8", errors="replace") as fh:
            texts.append(fh.read())
    items = fairness_missing_items(texts[0])
    if not items:
        return [], []
    notes = ["the fairness read lists a fault the digest leaves out: "
             + (it if len(it) <= 200 else it[:197] + "…") for it in items]
    if FIDELITY_MISSING_RE.search(texts[1]):
        return [], notes
    return [f"the fairness read lists {len(items)} fault(s) the digest leaves out under "
            f"`### Missing` ({FAIRNESS_READ}), and the fidelity read says nothing of them "
            f"({FIDELITY_READ}) — that reader looks for each in the synthesis and, under a "
            "heading or line beginning `Missing`, names each as covered there or as logged "
            "in ERRATA.md for the audit (review-digest step 3b)"], notes


def _word_count(text):
    return sum(any(ch.isalnum() for ch in w) for w in text.split())


def fairness_block_gaps(key, body):
    """What a required block's text lacks, as phrases. An issue's block
    answers each of FAIR_FIELDS, with a page of the article; the Summary's and
    the Assessment's say something besides the ruling."""
    body = STAMP_RE.sub("", body)
    if not isinstance(key, int):
        n = _word_count(FAIR_LABEL_RE.sub("", RULING_RE.sub("", body)))
        return [] if n >= FAIR_SECTION_MIN_WORDS else [
            f"holds {n} word(s) apart from its ruling, where at least {FAIR_SECTION_MIN_WORDS} are expected"]
    said = {}
    labels = list(FAIR_LABEL_RE.finditer(body))
    for i, m in enumerate(labels):      # a field's text runs to the next label
        end = labels[i + 1].start() if i + 1 < len(labels) else len(body)
        said[m.group(1).lower()] = said.get(m.group(1).lower(), "") + "\n" + body[m.end():end]
    out = []
    empty = [f"`{f}:`" for f in FAIR_FIELDS if not _word_count(said.get(f, ""))]
    if empty:
        out.append("has nothing after " + ", ".join(empty))
    if not PAGE_REF_RE.search(said.get("reading", "") + "\n" + said.get("reply", "")):
        out.append("names no page of the article in `reading:` or `reply:` (`p. 4`)")
    return out


# The Caveats of the ledger's Assessment: the text beneath `**Caveats**`, up to
# the next sub-heading.
CAVEATS_RE = re.compile(r"(?ims)^[ \t]*(?:\*\*Caveats\b[^*\n]*\*\*|#{3,}[ \t]+Caveats\b[^\n]*)(.*?)"
                        r"(?=^[ \t]*\*\*[^*\n]+\*\*[ \t]*$|^#{2,}[ \t]|\Z)")


def caveats_said(assessment):
    """True where the Assessment's Caveats hold a sentence: anything other
    than nothing or `None`."""
    m = CAVEATS_RE.search(assessment or "")
    return bool(m and re.search(r"\w", re.sub(r"(?i)\b(?:none|nil|n/?a)\b", "", m.group(1))))


def fairness_refusals(text, issue_ranks, rel=FAIRNESS_READ, assessment=None):
    """Refusals from the fairness read's rulings: a block with a ruling for
    every issue of the ledger, for the Summary and for the Assessment, every
    block's last ruling `fair`, and something said in each to rest it on.
    `assessment` is the ledger's Assessment: where it is given and a block is
    closed by the operator's decision, its Caveats must say something."""
    out = []
    blocks = fairness_blocks(text)

    def name(key):
        return f"issue {key}" if isinstance(key, int) else (
            f"the {key}" if key in ("Summary", "Assessment") else f"'{key}'")

    required = list(dict.fromkeys(issue_ranks)) + ["Summary", "Assessment"]
    absent = [name(k) for k in required if k not in blocks]
    if absent:
        out.append(f"the fairness read has no block for {', '.join(absent)} ({rel}) — "
                   "it rules on every issue under `### <n>. <issue title>`, and on "
                   "the Summary and the Assessment under `### Summary` and "
                   "`### Assessment`, each with a `ruling:` line")
    for key in required:
        gaps = fairness_block_gaps(key, blocks[key][2]) if key in blocks else []
        if gaps:
            out.append(f"the fairness read's block for {name(key)} {'; and '.join(gaps)} ({rel}) — "
                       "the reader who made the ruling writes what it rests on (review-digest step 3a)")
    for key, (head, ruling, _) in blocks.items():
        stale = isinstance(key, int) and key not in required
        if ruling is None:
            if key in required:
                out.append(f"the fairness read's block for {name(key)} has no "
                           f"`ruling:` line ({rel})")
            continue
        if ruling == "fair":
            continue
        # A dispute the operator decided by keeping the issue as it is: the
        # line stands beneath the ruling it answers, so a later ruling on a
        # changed issue is not closed by an earlier decision.
        last = list(RULING_RE.finditer(blocks[key][2]))[-1]
        if ruling in FAIR_RULINGS and not stale and OPERATOR_KEEP_RE.search(blocks[key][2], last.end()):
            if assessment is not None and not caveats_said(assessment):
                out.append(f"the fairness read's block for {name(key)} is closed by `operator: keep` "
                           f"({rel}), and the digest's Caveats say nothing — add the sentence that says "
                           "an independent reader disputed the issue and on what ground; both readers "
                           "then read it and stamp again")
            continue
        if ruling not in FAIR_RULINGS:
            out.append(f"the fairness read rules {name(key)} `{ruling}`, which is "
                       f"not one of {', '.join(FAIR_RULINGS)} ({rel})")
        elif stale:
            out.append(f"the fairness read still rules an issue {ruling} ({rel}, "
                       f"{name(key)}, a number no longer in the ledger) — the "
                       "reader removes the block or rules on the issue as it "
                       "now stands")
        elif ruling == "unsound":
            what = "an issue" if isinstance(key, int) else name(key)
            out.append(f"the fairness read still rules {what} unsound ({rel}, "
                       f"{name(key)}) — fix it in the ledger if the digest "
                       "introduced the fault, or log a finding-bearing erratum "
                       "and return the review to the audit if the fault is "
                       "upstream; the reader then updates its ruling. Where the "
                       "operator has sent a decision that the issue stays as it is, "
                       "the line `operator: keep — <reason> (<yyyy-mm-dd>)` goes "
                       "beneath the ruling; an unattended run never writes it, and "
                       "the digest stays a preview")
        else:
            what = "an issue" if isinstance(key, int) else name(key)
            out.append(f"the fairness read still rules {what} {ruling} ({rel}, "
                       f"{name(key)}) — make the change it names; the reader "
                       "then reads the passage again, changes the ruling to "
                       "`fair`, and adds `corrected: <the first ruling> — "
                       "<what changed>`")
    return out


def judgement_refusals(review_dir, ledger_sha, issue_ranks=(), assessment=None):
    """Refusals for the judgements no script can make: the audit's soundness
    record must exist, cover every finding, and leave no ruling open, the
    synthesis must not be rated UNSOUND, nor OPEN without a reason, and both fresh reads of the digest must have been made on
    the ledger text being finalized, the fairness read ruling every issue,
    the Summary, and the Assessment `fair`.
    Kept out of finalize_checks() so --stale-check does not turn digests
    finalized before these reads existed STALE."""
    out = soundness_refusals(review_dir)
    for rel, what in FRESH_READS:
        path = os.path.join(review_dir, rel)
        if not os.path.isfile(path):
            out.append(f"no {what}: {rel} is missing (review-digest step 3)")
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        stamps = STAMP_RE.findall(text)
        if not stamps:
            out.append(f"the {what} carries no `issues-sha256:` stamp ({rel}) — "
                       "the reader ends its file with the hash printed by "
                       "--issues-hash for the ledger text it read")
        elif stamps[-1].lower() != ledger_sha:
            out.append(f"the {what} was made on an earlier text of the ledger "
                       f"({rel}) — a fresh reader reads the changed passages "
                       "and renews the stamp")
        if rel == FAIRNESS_READ:
            out += fairness_refusals(text, issue_ranks, rel, assessment)
            continue
        words = _word_count(STAMP_RE.sub("", text))
        if words < FIDELITY_MIN_WORDS:
            out.append(f"the {what} says too little to be a read: {words} "
                       f"word(s) apart from its stamp, where at least "
                       f"{FIDELITY_MIN_WORDS} are expected ({rel}) — the reader "
                       "records what it checked and found (review-digest step 3b)")
        # Fidelity read: evaluate per-block last ruling (or whole-file last
        # ruling when unblocked) and ignore `>` block quotes, so retaining
        # round-1 history does not deadlock `--finalize` after a later pass.
        f_blocks = fairness_blocks(text)
        unresolved_unsound = False
        if f_blocks:
            for _, (_, f_ruling, f_body) in f_blocks.items():
                if f_ruling == "unsound":
                    last = list(RULING_RE.finditer(f_body))[-1]
                    if not OPERATOR_KEEP_RE.search(f_body, last.end()):
                        unresolved_unsound = True
                        break
        else:
            all_r = list(RULING_RE.finditer(text))
            if all_r and all_r[-1].group(1).lower() == "unsound":
                if not OPERATOR_KEEP_RE.search(text, all_r[-1].end()):
                    unresolved_unsound = True
        if unresolved_unsound:
            out.append(f"the {what} still rules an issue unsound ({rel}) — fix "
                       "it in the ledger if the digest introduced the fault, or "
                       "log a finding-bearing erratum and return the review to "
                       "the audit if the fault is upstream; the reader then "
                       "updates its ruling")
    return out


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
# Printed at the top of every render that is not final: the build comment is
# invisible, and a reader who opens a preview must not take it for the digest.
PREVIEW_BANNER = "Preview: not final"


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


def render(meta, issues, sections, md_filename, build="", preview=False):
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

    md_parts = ([f"**{PREVIEW_BANNER}**", ""] if preview else []) + [
                f"# {meta['paper']}", "", f"*{PROVENANCE}*", "",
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
        .replace("{{PREVIEW}}", f'<p class="preview">{esc(PREVIEW_BANNER)}</p>\n'
                 if preview else "") \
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
  .preview { margin: 0 76px 1em 0; padding: .35em .7em; font-weight: 600;
             color: #7a4a00; background: #fdf3e0; border: 1px solid #ac6600; }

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
{{PREVIEW}}<h1>{{PAPER}}</h1>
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
        elif args[i] == "--issues-hash":
            if not os.path.isfile(src):
                die(f"no such file: {src}")
            print(sha256_file(src)); sys.exit(0)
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
        refusals += judgement_refusals(review_dir, ledger_sha,
                                       [iss["rank"] for iss in issues],
                                       sections.get("Assessment", ""))
        missing_refused, missing_notes = missing_refusals(review_dir)
        refusals += missing_refused
        notes += missing_notes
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
    html_doc = render(meta, issues, sections, md_filename, build=comment,
                      preview=mode != "final")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html_doc)
    print(f"wrote {out} ({len(issues)} issues, {total_words:,} words, "
          f"{len(html_doc)/1024:.0f} KB) [{mode}]")
    if check_results:
        print("checks: " + "; ".join(f"{k} {v}"
                                     for k, v in check_results.items()))


if __name__ == "__main__":
    main()
