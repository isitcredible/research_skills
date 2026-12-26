#!/usr/bin/env python3
"""Prose-register sweep for a review issue ledger (ISSUES.md).

The engine is canonical in the `ai-sweep` skill nested in this one, resolved
relative to this file so the packaged skills/ layout resolves the same
way. This shim preserves the ledger defaults: the ledger question
battery (style-questions.json, beside this file) and the internal-field
exemption list — severity/category/evidence/sources et al. render
nowhere and are exempt; `summary:` IS rendered and stays scanned.

A ledger-specific mechanical layer runs after the engine:
  1. the failures-only rule for reproduction/verification claims. A check
     that succeeded is the baseline, not a finding — no rendered sentence
     may report one ('the printed cell verifies exactly', 'the estimate is
     verified', 'no executed specification fails to reproduce'). Only a
     FAILED check is stated, as a fact about the deposit ('the funnel's
     intermediate stages could not be reproduced from the shipped code').
  2. no bare section locators or review-internal section references in
     rendered prose ('The §1 model', 'in §7.3', 'and §IV does not',
     '(version-diff §2.1)'). Name the substance in words first; a paper
     section locator may follow in parentheses ('the microcredit
     application (§7.3, p. 35)'), never stand in for the thing itself.
  3. no AI model or vendor brand names, per-issue AI-checked disclaimers,
     or operator-workflow narration in rendered prose (outside
     `## References`). The renderer's fixed top line already covers AI
     execution globally; a legitimate mention of a tool the reviewed
     paper itself studied takes a recorded keep in `ISSUES.exceptions.md`.

A last layer prints plain-language NOTES that never change the exit
code: review-internal IDs (claim and finding numbers such as CL08, F14,
E2), record labels and status words (INTERIM, STANDS, FOR-AUDIT-REVIEW,
unverified-here, untested-here), gate and check talk, and claim-count
scorecards ("Of the 39 claims assessed, 6 hold"). Each is something a
reader cannot use. Rewrite the sentence in words about the paper; no
keep is needed or read for a note.

Each rendered line is split into clauses; a clause carrying a
verification lexeme (verif*, reproduc*, replicat* verb forms, recover*,
regenerat*) fails unless the clause negates it — and a universal
negative ('no specification fails to reproduce', 'no failures surfaced
in the reproduction') asserts success and flags anyway. Negated
failure mentions pass silently; borderline hits are ruled on the
judgment pass like any other flag.

Behaviour, flags, and exit codes are otherwise the generic engine's;
see the ai-sweep SKILL.md.
"""
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
HERE = os.path.dirname(os.path.realpath(__file__))
ENGINE_DIR = os.path.normpath(os.path.join(
    HERE, os.pardir, "ai-sweep", "scripts"))
ENGINE = os.path.join(ENGINE_DIR, "ai_sweep.py")
sys.path.insert(0, ENGINE_DIR)

from ai_sweep import internal_lines, keeps_path, load_keeps, kept_keep  # noqa: E402

SKIP_FIELDS = "severity-reason|severity|ground|category|evidence|sources|paper|verdict|status|date"

# Reproduction/verification lexemes. Verb-only for 'replicat*' so the
# noun 'replication' (the package, the files) does not flag. Broad on
# purpose, same philosophy as the engine's stock tells: a false
# positive costs one keep on the read.
VERIF_LEX = re.compile(
    r"\b(?:verif\w*|reproduc\w*|replicat(?:e|es|ed|ing)|"
    r"recover\w*|regenerat\w*)\b", re.I)

# Clause boundaries for the polarity check — a negation in a different
# clause does not clear the lexeme ('is verified internally BUT not
# against source records' flags on its first clause).
CLAUSE_SPLIT = re.compile(r"[,;:—–()]|\bbut\b|\bhowever\b", re.I)

NEG = re.compile(
    r"\b(?:not|n't|never|cannot|can't|couldn'?t|could not|"
    r"without|fails? to|unable to|nowhere|no)\b", re.I)

# Universal negatives that assert success: 'no executed specification
# fails to reproduce' = every one succeeded; 'no failures surfaced' =
# all clean. A plain 'no X reproduces' is a FAILURE report and stays
# exempt — the fail-family term must follow the quantifier.
UNIV_NEG = re.compile(
    r"\b(?:no|none|nothing|not a single|not one)\b"
    r"[^.]{0,80}?\bfail\w*\b", re.I)

PAREN_SPAN = re.compile(r"\([^)]*\)")
BARE_SEC = re.compile(r"§+\s*[0-9IVXivxA-Za-z]")
INTERNAL_SEC = re.compile(
    r"\b(?:report|version-diff|research-design|spec-accuracy|"
    r"fragility-battery|check-story|data-audit|code-and-data|investigate|"
    r"synthesis|crib|stage\s+[1-6])\b[^.)\n]{0,30}§+\s*[0-9A-Za-z]",
    re.I)

# Leaked review-process plumbing: AI vendor/model names and per-issue
# AI-only / operator-workflow disclaimers. Papers that themselves study
# a named model clear the flag with a recorded keep in <stem>.exceptions.md.
MODEL_BRAND = re.compile(
    r"\b(?:claude|anthropic|openai|gemini|chatgpt|gpt-?\d|codex)\b", re.I)
MODEL_TIER = re.compile(r"\b(?:Opus|Sonnet|Haiku)\b")
MAGNUM_OPUS = re.compile(r"\bmagnum\s+opus\b", re.I)
WORKFLOW_PLUMB = re.compile(
    r"\b(?:"
    r"(?:the\s+)?(?:run\s+)?owner(?:'s)?\s+(?:decided|decision|waived|mandated|chose|opted)|"
    r"(?:no\s+)?human\s+accuracy\s+(?:audit|check|scoring)|"
    r"not\s+human\s+accuracy|"
    r"(?:made\s+and\s+)?checked\s+by\s+(?:AI|models?|agents?|[A-Za-z0-9_-]+\s+models?)\s+only|"
    r"reproducibility\s*,\s*not\s+human"
    r")\b",
    re.I,
)


def verif_flags(path):
    """(lineno, clause, normed line) verification-success candidates on
    rendered lines — frontmatter, internal fields, and fenced code never
    flag. One flag per line; the clause excerpt shows which segment hit,
    the normed line lets a recorded keep bind to the whole line."""
    skip_re = re.compile(r"^\s*(?:" + SKIP_FIELDS + r")\s*:", re.I)
    internal, lines = internal_lines(path, skip_re)
    flags = []
    fence = False
    for i, ln in enumerate(lines, 1):
        stripped = ln.strip()
        if stripped.startswith("```"):
            fence = not fence
            continue
        if fence or i in internal or not stripped:
            continue
        for clause in CLAUSE_SPLIT.split(ln):
            if not VERIF_LEX.search(clause):
                continue
            if UNIV_NEG.search(clause) or not NEG.search(clause):
                flags.append((i, norm_excerpt(clause),
                              norm_line(ln)))
                break
    return flags


def sec_flags(path):
    """(lineno, reason, excerpt, normed line) for unparenthesized §
    locators ('the §3.6 simulation', 'in §7.3') or review-internal §
    references ('version-diff §2.1') on rendered lines."""
    skip_re = re.compile(r"^\s*(?:" + SKIP_FIELDS + r")\s*:", re.I)
    internal, lines = internal_lines(path, skip_re)
    flags = []
    fence = False
    for i, ln in enumerate(lines, 1):
        stripped = ln.strip()
        if stripped.startswith("```"):
            fence = not fence
            continue
        if fence or i in internal or not stripped:
            continue
        m_int = INTERNAL_SEC.search(ln)
        if m_int:
            flags.append((i, "review-internal section reference — name "
                             "the substance; provenance belongs in sources:",
                          norm_excerpt(m_int.group(0)), norm_line(ln)))
            continue
        outside = PAREN_SPAN.sub(" ", ln)
        m_bare = BARE_SEC.search(outside)
        if m_bare:
            flags.append((i, "bare § locator in prose — name what the "
                             "section is in words first (a locator may "
                             "follow in parentheses)",
                          norm_excerpt(ln), norm_line(ln)))
    return flags


def plumbing_flags(path):
    """(lineno, reason, excerpt, normed line) for AI model/vendor names
    and operator-workflow or per-issue AI-only disclaimers on rendered
    lines (skipping ## References)."""
    skip_re = re.compile(r"^\s*(?:" + SKIP_FIELDS + r")\s*:", re.I)
    internal, lines = internal_lines(path, skip_re)
    flags = []
    fence = False
    in_refs = False
    for i, ln in enumerate(lines, 1):
        stripped = ln.strip()
        if stripped.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if stripped.startswith("## "):
            in_refs = bool(re.match(r"^##\s+references\b", stripped, re.I))
        if in_refs or i in internal or not stripped:
            continue
        m_wf = WORKFLOW_PLUMB.search(ln)
        if m_wf:
            flags.append((i, "leaked review-process or operator-decision "
                             "plumbing — top banner already covers AI "
                             "execution; cut internal workflow caveats",
                          norm_excerpt(m_wf.group(0)), norm_line(ln)))
            continue
        m_brand = MODEL_BRAND.search(ln) or MODEL_TIER.search(MAGNUM_OPUS.sub(" ", ln))
        if m_brand:
            flags.append((i, "AI model or vendor name in rendered prose — "
                             "keep review tooling out of reader-facing "
                             "text (record a keep only if the paper "
                             "itself studies that model)",
                          norm_excerpt(m_brand.group(0)), norm_line(ln)))
    return flags


# Plain-language notes: never failures, never kept — rewrite or leave.
INTERNAL_ID = re.compile(
    r"\b(?:CL|CH|CTL|DID|EXP|PAN|QM|RDD|SCL|SSH|SN|SC|TH|TS|WA|XS|IV|MS|"
    r"[PCLDFE])\d{1,3}[a-z]?\b")
RECORD_LABEL = re.compile(
    r"\b(?:COMPLETE|INTERIM|BLOCKED|NOT_APPLICABLE|NOT_RUN|NONREPRODUCED|"
    r"PROXY|TRUSTWORTHY|UNSOUND|STANDS(?: WITH CHANGES)?|WRONG|"
    r"FOR-AUDIT-REVIEW|FOR-OPERATOR|OPEN)\b|"
    r"\b(?:unverified-here|untested-here|finding-bearing|claim[- ]ledger|truth ledger|"
    r"ledger rows?|claim rows?|headline rows?)\b")
CHECK_TALK = re.compile(
    r"\b(?:gates?|gate lines?|passed (?:the|all|every) (?:checks?|gates?)|"
    r"(?:the|this) (?:audit|verdict|challenge|claims) stage|"
    r"(?:the|this) review (?:found|confirmed|checked|ruled|re-ran|reran))\b",
    re.I)
SCORECARD = re.compile(
    r"\b(?:of (?:the )?\d+ (?:headline |supporting |load-bearing )?claims|"
    r"\d+ (?:of \d+ )?(?:headline |supporting )?claims? "
    r"(?:assessed|hold|are|were|do)|"
    r"\d+ (?:hold|narrower|not established)\b)", re.I)
PLAIN_CHECKS = (
    (INTERNAL_ID, "review-internal ID — name the thing in words"),
    (RECORD_LABEL, "record label or status word — say what it means for "
                   "the paper"),
    (CHECK_TALK, "talk about checks or review stages — state the finding "
                 "about the paper"),
    (SCORECARD, "claim-count scorecard — say in words which claims stand "
                "and which do not"),
)


def plain_notes(path):
    """(lineno, reason, excerpt) plain-language notes on rendered lines
    (skipping ## References). Never failures."""
    skip_re = re.compile(r"^\s*(?:" + SKIP_FIELDS + r")\s*:", re.I)
    internal, lines = internal_lines(path, skip_re)
    notes = []
    fence = in_refs = False
    for i, ln in enumerate(lines, 1):
        stripped = ln.strip()
        if stripped.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if stripped.startswith("## "):
            in_refs = bool(re.match(r"^##\s+references\b", stripped, re.I))
        if in_refs or i in internal or not stripped:
            continue
        for rx, reason in PLAIN_CHECKS:
            m = rx.search(ln)
            if m:
                notes.append((i, reason, norm_excerpt(m.group(0))))
    return notes


def norm_line(s):
    s = re.sub(r"[*_]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_excerpt(s):
    return norm_line(s)[:150]


TAKES_VALUE = {"--scan-dir", "--questions", "--skip-fields", "--plumb",
               "--threshold", "--watch", "--chunk-chars", "--overlap",
               "--timeout", "--retries"}


def main():
    argv = sys.argv[1:]
    warn_only = "--warn-only" in argv
    target, i = None, 0
    while i < len(argv) and target is None:
        if argv[i] in TAKES_VALUE:
            i += 2
            continue
        if not argv[i].startswith("-"):
            target = argv[i]
        i += 1
    rc = subprocess.call(
        [sys.executable, ENGINE,
         "--questions", os.path.join(HERE, "style-questions.json"),
         "--skip-fields", SKIP_FIELDS,
         "--no-plumbing", "--ledger"]
        + argv)
    flags = []
    if target:
        for lo, excerpt, full in verif_flags(target):
            flags.append((lo, "verification-success claim — reproduction "
                              "claims are failures-only", excerpt, full))
        flags.extend(sec_flags(target))
        flags.extend(plumbing_flags(target))
    if flags:
        keeps = load_keeps(target)
        standing = []
        for lo, reason, excerpt, full in flags:
            if kept_keep(full, keeps):
                continue
            standing.append((lo, reason, excerpt))
        flags = standing
    if flags:
        record = os.path.basename(keeps_path(target, ledger=True))
        print("\n== LEDGER TELLS ==")
        for lo, reason, excerpt in flags:
            print(f"  FAIL  L{lo} {reason}")
            print(f"          {excerpt}")
        print("\nResolve in place: a check that succeeded is the "
              "baseline, never a finding — cut the claim, or restate "
              "the fact it checks ('236 is the printed first stage', "
              "not '236 verifies'). A clause reporting a FAILED check "
              "('could not be reproduced from the shipped code') "
              "passes; a universal negative ('no specification fails "
              "to reproduce') is a success claim and fails. A section "
              "of the paper must be named by its substance first ('the "
              "wage simulation (§3.6, p. 48)'), never as a bare § "
              "locator in running prose ('the §3.6 simulation', 'in "
              "§7.3'), and review-internal section references belong "
              "only in sources:. AI model or vendor names, per-issue "
              "AI-only disclaimers, and operator workflow decisions never "
              "render (the top banner already covers AI execution). A "
              "keep is a ruling: record the kept "
              "wording in `backticks` with a one-line reason in "
              f"{record} beside the ledger — an unrecorded "
              "keep re-flags and fails.")
    notes = plain_notes(target) if target else []
    if notes:
        print("\n== PLAIN-LANGUAGE NOTES (do not affect the exit code) ==")
        for lo, reason, excerpt in notes:
            print(f"  NOTE  L{lo} {reason}: {excerpt}")
    sys.exit(0 if (warn_only or (rc == 0 and not flags)) else 1)


if __name__ == "__main__":
    main()
