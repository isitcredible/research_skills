#!/usr/bin/env python3
"""Gate for edits to the review suite (review, audit-review, review-digest).

Checks:
  1. The three SKILL.md frontmatters carry the same `metadata.version`.
  2. Where the skills tree is a git repository, against the tags. A tag
     v<version> marks a public release and nothing else. The suite version
     must be the newest tag (just released, suite unchanged since) or the
     version right after it (in progress): the next patch, minor, or major.
     A change to the suite after its version was tagged fails until the
     version is bumped.

Run: python3 check_suite_version.py [--root <skills tree>] [--no-git]
Exit 0 on PASS, 1 on FAIL.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

SUITE = ("review", "audit-review", "review-digest")
VERSION_RE = re.compile(r"^\d+\.\d+(\.\d+)?$")


def vtuple(v):
    parts = [int(x) for x in v.split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def frontmatter_version(skill_md):
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    meta = re.search(r"^metadata:\s*\n((?:[ \t]+.*\n?)*)", m.group(1) + "\n", re.M)
    if not meta:
        return None
    v = re.search(r"^[ \t]+version:\s*[\"']?([0-9.]+)[\"']?\s*$", meta.group(1), re.M)
    return v.group(1) if v else None


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, text=True)


def next_versions(v):
    a, b, c = vtuple(v)
    return {(a, b, c + 1), (a, b + 1, 0), (a, b + 1, 1), (a + 1, 0, 0), (a + 1, 0, 1)}


def check_git(root, version, fails, notes):
    if git(root, "rev-parse", "--is-inside-work-tree").returncode != 0:
        notes.append("not a git repository: tag checks skipped")
        return
    tags = [t for t in git(root, "tag", "-l", "v*").stdout.split()
            if VERSION_RE.match(t[1:])]
    newest = max(tags, key=lambda t: vtuple(t[1:]), default=None)
    if newest and vtuple(version) < vtuple(newest[1:]):
        fails.append(f"suite version {version} is older than the last public "
                     f"release {newest}")
        return
    tag = f"v{version}"
    if tag not in tags:
        if newest and vtuple(version) not in next_versions(newest[1:]):
            fails.append(f"suite version {version} skips a version: the release "
                         f"after {newest} is the next patch, minor or major")
        else:
            notes.append(f"{version} is in progress (last public release "
                         f"{newest or 'none'}); tag {tag} only when it is published")
        return
    changed = git(root, "diff", "--name-only", tag, "--", *SUITE).stdout.split()
    untracked = git(root, "ls-files", "--others", "--exclude-standard",
                    "--", *SUITE).stdout.split()
    drift = sorted(set(changed + untracked))
    if drift:
        shown = ", ".join(drift[:8]) + (" ..." if len(drift) > 8 else "")
        a, b, c = vtuple(version)
        fails.append(f"suite changed since the public release {tag} ({len(drift)} "
                     f"files: {shown}); bump metadata.version in all three SKILL.md "
                     f"files to the next release (e.g. {a}.{b}.{c + 1})")
    else:
        notes.append(f"{version} is the current public release; bump to the next "
                     f"version before changing the suite")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]),
                    help="skills tree holding review/, audit-review/, review-digest/")
    ap.add_argument("--no-git", action="store_true", help="skip tag checks")
    a = ap.parse_args()
    root = Path(a.root)
    fails, notes = [], []

    versions = {}
    for s in SUITE:
        p = root / s / "SKILL.md"
        v = frontmatter_version(p) if p.exists() else None
        if v is None:
            fails.append(f"{s}/SKILL.md: no metadata.version in frontmatter")
        elif not VERSION_RE.match(v):
            fails.append(f"{s}/SKILL.md: version '{v}' unparseable")
        versions[s] = v
    distinct = {v for v in versions.values() if v}
    if len(distinct) > 1:
        fails.append("versions differ: " +
                     ", ".join(f"{s}={v}" for s, v in versions.items()))
    version = versions.get("review")
    version = version if version and VERSION_RE.match(version) else None

    if version and not a.no_git:
        check_git(root, version, fails, notes)

    for n in notes:
        print(f"NOTE: {n}")
    for f in fails:
        print(f"FAIL: {f}")
    print(f"{'FAIL' if fails else 'PASS'}: review suite version {version or '?'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
