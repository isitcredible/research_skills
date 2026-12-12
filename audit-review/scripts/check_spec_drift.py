#!/usr/bin/env python3
"""Spec drift: what the current review suite requires that a run was never asked to do.

Reads the run's suite version from `Suite version: <x>` and its start date from
`Run started: <YYYY-MM-DD>` in <job>/00_INTAKE.md (or --run-date for a run that
recorded no date), and the review skill's spec-changes.csv. Every `added`,
`changed` or `layout` row still in force (blank `removed`) that the run was never
given is pending: a row at a later version, or a row at the run's own version
dated on or after the run started. The version names the next public release and
does not move while it is in progress, so the date is what separates the rows of
an unreleased version a run had from those added after it. A run that records a
version but no date (older runs, made when every change bumped the version) is
taken to have had every row of its own version. A run older than the `baseline` row predates the requirement
history: it gets one full re-walk item per stage and per diagnostic module
instead.

  --write   create or refresh <job>/spec-drift.csv (existing dispositions kept)
  (default) check it: every pending item present, each disposition either
            `done: <path>[; <path>...]` (paths exist under the job root) or
            `na: <reason>`

Exit 0 on PASS, 1 on FAIL.
"""
import argparse
import csv
import datetime as dt
import io
import re
import subprocess
import sys
from pathlib import Path

ACTIVE = {"added", "changed", "layout"}  # `process` rows change how a run executes, not what it must produce
DOWNSTREAM_SCOPES = {"review-digest", "audit-review"}  # downstream skills have their own gates
STAGES = ("paper", "code-and-data", "claims", "challenge", "verdict")
OUT_HEADER = ["id", "version", "date", "kind", "scope", "requirement", "disposition"]


def vtuple(v):
    parts = [int(x) for x in v.split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def run_version(root):
    intake = root / "00_INTAKE.md"
    if not intake.exists():
        return None
    m = re.search(r"Suite version\**:\**\s*v?(\d+\.\d+(?:\.\d+)?)",
                  intake.read_text(encoding="utf-8", errors="replace"), re.I)
    return m.group(1) if m else None


def parse_stamp(raw):
    """Parse `YYYY-MM-DD` or an ISO timestamp (`YYYY-MM-DDTHH:MM[:SS][Z|±HH:MM]`
    or `YYYY-MM-DD HH:MM`) into (date, datetime_or_None_utc)."""
    s = (raw or "").strip()
    if not s:
        return None, None
    m = re.match(
        r"^(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}(?::\d{2})?)(Z|[+-]\d{2}:?\d{2})?)?$",
        s,
    )
    if not m:
        d = dt.date.fromisoformat(s[:10])
        return d, None
    d = dt.date.fromisoformat(m.group(1))
    if not m.group(2):
        return d, None
    tz_raw = m.group(3) or "Z"
    iso = f"{m.group(1)}T{m.group(2)}" + ("+00:00" if tz_raw == "Z" else tz_raw)
    stamp = dt.datetime.fromisoformat(iso)
    if stamp.tzinfo is not None:
        stamp = stamp.astimezone(dt.timezone.utc)
    else:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return d, stamp


def run_started(root):
    """Return (date, datetime_or_None) from `Run started:` in 00_INTAKE.md."""
    intake = root / "00_INTAKE.md"
    if not intake.exists():
        return None, None
    m = re.search(
        r"Run started\**:\**\s*(\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?)",
        intake.read_text(encoding="utf-8", errors="replace"), re.I,
    )
    return parse_stamp(m.group(1)) if m else (None, None)


def run_commit(root):
    """Optional `Suite commit:` hash recorded in 00_INTAKE.md."""
    intake = root / "00_INTAKE.md"
    if not intake.exists():
        return None
    m = re.search(
        r"Suite commit\**:\**\s*`?([0-9a-f]{7,40})`?",
        intake.read_text(encoding="utf-8", errors="replace"), re.I,
    )
    return m.group(1) if m else None


def ids_at_commit(review_dir, commit):
    """Return set of spec-change IDs present in spec-changes.csv at `commit`, or None
    when review_dir is not a readable git checkout containing that commit."""
    if not commit:
        return None
    try:
        top = subprocess.run(
            ["git", "-C", str(review_dir), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=10,
        )
        if top.returncode != 0:
            return None
        repo_root = Path(top.stdout.strip()).resolve()
        rel_csv = (review_dir.resolve() / "spec-changes.csv").relative_to(repo_root).as_posix()
        show = subprocess.run(
            ["git", "-C", str(repo_root), "show", f"{commit}:{rel_csv}"],
            capture_output=True, text=True, timeout=10,
        )
        if show.returncode != 0:
            return None
        return {r["id"] for r in csv.DictReader(io.StringIO(show.stdout)) if r.get("id")}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def load_changes(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _row_is_after_start(row, run_date, run_dt, known_at_commit):
    if known_at_commit is not None and row["id"] in known_at_commit:
        return False
    row_date, row_dt = parse_stamp(row["date"])
    if run_dt is not None and row_dt is not None:
        return row_dt >= run_dt
    return row_date >= run_date


def pending_items(changes, review_dir, version, run_date, run_dt=None, commit=None):
    baseline = [r for r in changes if r["kind"] == "baseline"]
    b_date, _ = parse_stamp(baseline[0]["date"]) if baseline else (None, None)
    if version is None and baseline and run_date < b_date:
        b = baseline[0]
        scopes = [f"review:{s}" for s in STAGES]
        mods = review_dir / "modules"
        if mods.is_dir():
            scopes += [f"module:{p.name}" for p in sorted(mods.iterdir())
                       if (p / "SKILL.md").exists()]
        return [{"id": f"W-{s}", "version": b["version"], "date": b["date"],
                 "kind": "rewalk", "scope": s,
                 "requirement": f"Run predates the requirement history ({b['date']}): "
                                f"walk the current {s} instructions in full against the run."}
                for s in scopes]
    known_at_commit = ids_at_commit(review_dir, commit) if commit else None
    if version is not None and run_date is not None:
        keep = lambda r: (vtuple(r["version"]) > vtuple(version)
                          or (vtuple(r["version"]) == vtuple(version)
                              and _row_is_after_start(r, run_date, run_dt, known_at_commit)))
    elif version is not None:
        if known_at_commit is not None:
            keep = lambda r: (vtuple(r["version"]) > vtuple(version)
                              or (vtuple(r["version"]) == vtuple(version)
                                  and r["id"] not in known_at_commit))
        else:
            keep = lambda r: vtuple(r["version"]) > vtuple(version)
    else:
        keep = lambda r: _row_is_after_start(r, run_date, run_dt, known_at_commit)
    return [{k: r[k] for k in OUT_HEADER[:-1]}
            for r in changes
            if r["kind"] in ACTIVE and not r.get("removed")
            and r.get("scope", "").strip() not in DOWNSTREAM_SCOPES and keep(r)]


def read_worklist(path):
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def check_disposition(root, d):
    d = (d or "").strip()
    if d.startswith("na:"):
        return None if d[3:].strip() else "na: needs a reason"
    if d.startswith("done:"):
        paths = [p.strip() for p in d[5:].split(";") if p.strip()]
        if not paths:
            return "done: needs at least one artifact path"
        missing = [p for p in paths if not (root / p).exists()]
        return f"done: path(s) not found: {', '.join(missing)}" if missing else None
    return "blank" if not d else f"disposition must start 'done:' or 'na:', got '{d[:40]}'"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", required=True, help="job root")
    ap.add_argument("--review-skill",
                    default=str(Path(__file__).resolve().parents[2] / "review"),
                    help="path to the review skill (holds spec-changes.csv)")
    ap.add_argument("--run-date", help="YYYY-MM-DD or ISO timestamp the run started "
                    "(only when 00_INTAKE.md records no 'Run started:')")
    ap.add_argument("--run-commit", help="optional git commit hash of the skill tree when the run started")
    ap.add_argument("--write", action="store_true", help="create/refresh spec-drift.csv")
    a = ap.parse_args()
    root, review_dir = Path(a.root), Path(a.review_skill)
    changes = load_changes(review_dir / "spec-changes.csv")

    version = run_version(root)
    run_date, run_dt = run_started(root)
    if run_date is None and a.run_date:
        run_date, run_dt = parse_stamp(a.run_date)
    commit = run_commit(root) or a.run_commit
    if version is None and run_date is None:
        print("FAIL: 00_INTAKE.md records no 'Suite version:'; pass --run-date "
              "(the date the run's stages were executed, from its logs or CHANGELOG)")
        return 1
    started_label = (run_dt.strftime("%Y-%m-%dT%H:%MZ") if run_dt else str(run_date)) if run_date else ""
    basis = " started ".join(x for x in (f"suite version {version}" if version else "",
                                         started_label) if x) \
        or "?"
    if commit:
        basis += f" (commit {commit[:10]})"
    if version and run_date is None and not commit:
        print(f"NOTE: no 'Run started:' date; every {version} row is taken as given "
              f"(pass --run-date if the run started while {version} was unreleased)")
    items = pending_items(changes, review_dir, version, run_date, run_dt=run_dt, commit=commit)

    out = root / "spec-drift.csv"
    existing = read_worklist(out)
    if a.write:
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=OUT_HEADER)
            w.writeheader()
            for it in items:
                w.writerow({**it, "disposition": existing.get(it["id"], {}).get("disposition", "")})
        print(f"wrote {out.name}: {len(items)} pending item(s) against {basis}")
        return 0

    if not out.exists():
        print(f"FAIL: no spec-drift.csv ({len(items)} pending item(s) against {basis}); "
              f"run with --write, then dispose of every row")
        return 1
    fails = []
    for it in items:
        row = existing.get(it["id"])
        if row is None:
            fails.append(f"{it['id']} ({it['scope']}): missing from spec-drift.csv; re-run --write")
            continue
        err = check_disposition(root, row.get("disposition"))
        if err:
            fails.append(f"{it['id']} ({it['scope']}): {err} — {it['requirement'][:90]}")
    for f in fails:
        print(f"FAIL: {f}")
    print(f"{'FAIL' if fails else 'PASS'}: {len(items)} pending item(s) against {basis}, "
          f"{len(items) - len(fails)} disposed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
