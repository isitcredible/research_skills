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
   a `variant_of`, `patch` or `moments` entry, or `validity` `unvalidated`,
   with its spec, artifact, patch, moments, state and validity.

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
NA_STUB = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE"
                     r"[*_`]*[ \t]*[—–:-]+[ \t]*\w", re.M)
FIELD = re.compile(r"^\s*(bears on|evidence)\s*:", re.I)


def findings(path):
    """(line, heading, [field lines]) for each ### block under ## Findings."""
    out, inside, cur = [], False, None
    for n, line in enumerate(path.read_text(encoding="utf-8",
                                            errors="replace").splitlines(), 1):
        if line.startswith("## "):
            inside = bool(re.match(r"##\s+.*\bfindings?\b", line, re.I))
            cur = None
            continue
        if not inside:
            continue
        if line.startswith("### "):
            cur = (n, line[4:].strip(), [])
            out.append(cur)
        elif cur and FIELD.match(line):
            cur[2].append(line.strip())
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="work/challenge/evidence-under-test.md")
    ap.add_argument("--ledger", default="analysis/claims/claim-ledger.csv")
    ap.add_argument("--rows", default="",
                    help="comma-separated claim ids for one challenge group")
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
    want = [r.strip() for r in a.rows.split(",") if r.strip()]
    if want:
        have = {r[0] for r in rows[1:] if r}
        absent = [r for r in want if r not in have]
        if absent:
            sys.exit(f"FAIL: rows not in {a.ledger}: {', '.join(absent)}")
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(rows[0])
        for r in rows[1:]:
            if r and r[0] in want:
                w.writerow(r)
        ledger_block = buf.getvalue()
    else:
        ledger_block = text if text.endswith("\n") else text + "\n"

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
    for p in reports:
        rel = p.relative_to(root).as_posix()
        if not p.is_file():
            parts += [f"### {rel}", "", "(missing)", ""]
            continue
        if NA_STUB.search(p.read_text(encoding="utf-8", errors="replace")):
            continue
        fs = findings(p)
        parts += [f"### {rel}", ""]
        if not fs:
            parts += ["(no `### ` finding under a Findings section)", ""]
            continue
        for n, head, fields in fs:
            parts.append(f"- {rel}:{n} — {head}")
            parts += [f"  - {f}" for f in fields]
            nfind += 1
        parts.append("")

    parts += ["## 3. Calculations the review built itself", ""]
    man = root / MANIFEST
    nbuilt = 0
    if man.is_file():
        with man.open(encoding="utf-8", newline="") as fh:
            recs = list(csv.DictReader(fh))
        keep = [r for r in recs
                if any((r.get(c) or "").strip() for c in
                       ("variant_of", "patch", "moments"))
                or (r.get("validity") or "").strip() == "unvalidated"]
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
        else:
            parts.append("(none in the battery manifest)")
    else:
        parts.append(f"({MANIFEST} missing)")
    parts.append("")

    out = root / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    nrows = len(want) if want else sum(1 for r in rows[1:] if r)
    print(f"wrote {a.out}: {nrows} ledger rows, {nfind} findings, "
          f"{nbuilt} review-built calculations")


if __name__ == "__main__":
    main()
