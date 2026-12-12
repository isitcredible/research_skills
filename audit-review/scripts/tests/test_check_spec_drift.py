#!/usr/bin/env python3
"""Tests for check_spec_drift.py.

Run: python3 -m unittest discover -s audit-review/scripts/tests
"""
import csv
import subprocess
import sys
sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "check_spec_drift.py"
CHANGES = (
    "id,version,date,kind,scope,requirement,source,removed,note\n"
    "R001,0.1,2026-09-12,baseline,review,Requirement history begins.,review/SKILL.md,,\n"
    "R002,0.1,2026-09-22,added,module:small-n-diagnostics,Report G*.,x,,\n"
    "R003,0.4,2026-10-04,removed,review,Old rule.,x,2026-10-06,\n"
    "R004,0.5,2026-10-07,layout,review,Three stages.,x,,\n"
    "R005,0.6,2026-10-09,added,review:stress,Run the stress stage.,x,,\n"
    "R006,0.6,2026-10-09,added,review,Dropped rule.,x,2026-10-10,\n"
    "R007,0.6,2026-10-09,added,review-digest,Digest gate rule.,x,,\n"
    "R008,0.6,2026-10-09,added,audit-review,Audit gate rule.,x,,\n"
)


class SpecDriftTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.review = base / "review"
        (self.review / "modules/small-n-diagnostics").mkdir(parents=True)
        (self.review / "modules/small-n-diagnostics/SKILL.md").write_text("x\n")
        (self.review / "spec-changes.csv").write_text(CHANGES)
        self.job = base / "job"
        self.job.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_drift(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.job),
                               "--review-skill", str(self.review), *args],
                              capture_output=True, text=True)

    def ids(self):
        with (self.job / "spec-drift.csv").open() as f:
            return [r["id"] for r in csv.DictReader(f)]

    def dispose(self, values):
        p = self.job / "spec-drift.csv"
        with p.open() as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            r["disposition"] = values.get(r["id"], r["disposition"])
        with p.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    def test_needs_version_or_date(self):
        r = self.run_drift("--write")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--run-date", r.stdout)

    def test_by_version_skips_removed_and_older(self):
        (self.job / "00_INTAKE.md").write_text("- **Suite version**: 0.4\n")
        self.assertEqual(self.run_drift("--write").returncode, 0)
        self.assertEqual(self.ids(), ["R004", "R005"])  # R006 dropped; R007/R008 downstream scopes excluded

    def test_same_version_rows_after_run_start_are_pending(self):
        # 0.6 unreleased: the run started 2026-10-08 had R005-R008's version but
        # not rows added later at that same version.
        extra = "R009,0.6,2026-10-12,added,review,Later rule at the same version.,x,,\n"
        (self.review / "spec-changes.csv").write_text(CHANGES + extra)
        (self.job / "00_INTAKE.md").write_text(
            "- **Suite version**: 0.6\n- **Run started**: 2026-10-10\n")
        self.assertEqual(self.run_drift("--write").returncode, 0)
        self.assertEqual(self.ids(), ["R009"])
        (self.job / "00_INTAKE.md").write_text("- **Suite version**: 0.6\n")
        r = self.run_drift("--write")
        self.assertIn("taken as given", r.stdout)
        self.assertEqual(self.ids(), [])
        r = self.run_drift("--write", "--run-date", "2026-10-09")
        self.assertEqual(self.ids(), ["R005", "R009"])

    def test_by_date(self):
        self.run_drift("--write", "--run-date", "2026-09-20")
        self.assertEqual(self.ids(), ["R002", "R004", "R005"])

    def test_predates_history_rewalks_everything(self):
        self.run_drift("--write", "--run-date", "2026-09-06")
        ids = self.ids()
        self.assertIn("W-module:small-n-diagnostics", ids)
        self.assertIn("W-review:challenge", ids)
        self.assertIn("W-review:verdict", ids)
        self.assertNotIn("R002", ids)

    def test_check_dispositions(self):
        (self.job / "00_INTAKE.md").write_text("Suite version: 0.4\n")
        self.run_drift("--write")
        r = self.run_drift()
        self.assertEqual(r.returncode, 1)
        self.assertIn("blank", r.stdout)
        self.dispose({"R004": "done: missing.md", "R005": "na:"})
        out = self.run_drift().stdout
        self.assertIn("path(s) not found", out)
        self.assertIn("needs a reason", out)
        (self.job / "review").mkdir()
        (self.job / "review/stress-REPORT.md").write_text("x\n")
        self.dispose({"R004": "na: old layout mapped per audit rules",
                      "R005": "done: review/stress-REPORT.md"})
        r = self.run_drift()
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_write_keeps_dispositions(self):
        (self.job / "00_INTAKE.md").write_text("Suite version: 0.4\n")
        self.run_drift("--write")
        self.dispose({"R004": "na: kept"})
        self.run_drift("--write")
        with (self.job / "spec-drift.csv").open() as f:
            rows = {r["id"]: r["disposition"] for r in csv.DictReader(f)}
        self.assertEqual(rows["R004"], "na: kept")

    def test_same_day_timestamps_and_commit_hash_avoid_false_drift(self):
        extra = (
            "R010,0.6,2026-10-12T09:00Z,added,review,Morning rule.,x,,\n"
            "R011,0.6,2026-10-12T15:30Z,added,review,Afternoon rule.,x,,\n"
        )
        (self.review / "spec-changes.csv").write_text(CHANGES + extra)
        (self.job / "00_INTAKE.md").write_text(
            "- **Suite version**: 0.6\n- **Run started**: 2026-10-12T11:46Z\n"
        )
        r = self.run_drift("--write")
        self.assertEqual(r.returncode, 0, r.stdout)
        # R010 (09:00Z) predates run start (11:46Z); only R011 (15:30Z) is pending
        self.assertEqual(self.ids(), ["R011"])

        # Git commit mode: commit containing R010 only -> R011 pending, R010 skipped
        subprocess.run(["git", "init", "-q"], cwd=self.review, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.review, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.review, check=True)
        (self.review / "spec-changes.csv").write_text(
            CHANGES + "R010,0.6,2026-10-12,added,review,Morning rule.,x,,\n"
        )
        subprocess.run(["git", "add", "spec-changes.csv"], cwd=self.review, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "morning"], cwd=self.review, check=True)
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.review, capture_output=True, text=True, check=True
        ).stdout.strip()
        (self.review / "spec-changes.csv").write_text(
            CHANGES
            + "R010,0.6,2026-10-12,added,review,Morning rule.,x,,\n"
            + "R011,0.6,2026-10-12,added,review,Afternoon rule.,x,,\n"
        )
        (self.job / "00_INTAKE.md").write_text(
            f"- **Suite version**: 0.6\n- **Run started**: 2026-10-12\n- **Suite commit**: {sha}\n"
        )
        r2 = self.run_drift("--write")
        self.assertEqual(r2.returncode, 0, r2.stdout)
        self.assertEqual(self.ids(), ["R011"])


if __name__ == "__main__":
    unittest.main()
