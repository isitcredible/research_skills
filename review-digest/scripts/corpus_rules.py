"""Shared corpus rules for the digest scripts.

APPARATUS_FILES: internal instruments of the pipeline (lower-cased
basenames) — not evidence, never report-class, never need declaring; a
`not-evidence` exclusion of one (00_INTAKE.md, PROGRESS.md) is accepted
and changes nothing.
skip_dir(): directories never walked when enumerating report-class
files — scratch/computation trees, the untouched deposit, the
literature folder, and a copy of the skill tree a job carries
(`_skill/`) or its bulk scratch (`_bulk/`) hold no review findings.
is_excluded(): whether a path is one of the handoff's exclusions or lies
beneath an excluded folder.
errata_field(): the value of an ERRATA.md item field (`status:`,
`finding-bearing:`).
"""
import re

APPARATUS_FILES = frozenset({
    "issues.md", "issues.exceptions.md", "errata.md", "changelog.md",
    "handoff.md", "handoff.manifest.json", "readme.md",
    "agents.md", "claude.md", "memory.md", "00_intake.md", "progress.md",
    # legacy sidecar filenames retained so older folders do not falsely warn
    "fairness.md", "issues.keeps.md", "issues.facts.md",
    "issues.coverage.md", "style.md", "validation.md",
})

SKIP_DIRS = frozenset({"_versions", "bin", "tmp", "work", "lit", "_skill", "_bulk"})
SKIP_DIR_PREFIXES = ("04_replication_",)


def is_apparatus(path):
    """True for a top-level review apparatus file (never a file with the
    same basename inside a subdirectory, such as a deposit's README.md)."""
    norm = str(path).replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return "/" not in norm and norm.lower() in APPARATUS_FILES


def skip_dir(name):
    """True for a directory the report-class walk must not enter."""
    return (name.startswith(".") or name in SKIP_DIRS
            or name.startswith(SKIP_DIR_PREFIXES))


def is_excluded(rel, excluded):
    """True when `rel` is an entry of the handoff's `## excluded` list or lies
    beneath one that names a folder (written with or without its final `/`)."""
    rel = rel.rstrip("/")
    return any(rel == e.rstrip("/") or rel.startswith(e.rstrip("/") + "/")
               for e in excluded)


def errata_field(chunk, key):
    """Lower-cased value of `key:` in an ERRATA.md item, or None. The key
    is case-insensitive and may sit in a `- `/`* ` list item and in
    `**bold**` (`**status:** open`, `**status**: open`) — a field the
    gates cannot read must not pass as absent."""
    m = re.search(r"(?im)^\s*(?:[-*+]\s+)?[*_]{0,2}%s[*_]{0,2}\s*:"
                  r"[ \t*_]*([\w-]+)" % re.escape(key), chunk)
    return m.group(1).lower() if m else None
