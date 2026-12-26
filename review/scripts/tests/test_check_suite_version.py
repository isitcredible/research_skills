#!/usr/bin/env python3
"""Tests for check_suite_version.py."""
import subprocess
import sys
sys.dont_write_bytecode = True
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "check_suite_version.py"


def skill(name, version):
    meta = f'metadata:\n  version: "{version}"\n' if version else ""
    return f"---\nname: {name}\ndescription: x\n{meta}---\n\n# {name}\n"


class SuiteVersionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.make("1.0.0", "1.0.0", "1.0.0")

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, *versions):
        for name, v in zip(("review", "audit-review", "review-digest"), versions):
            (self.root / name).mkdir(exist_ok=True)
            (self.root / name / "SKILL.md").write_text(skill(name, v))

    def run_check(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), *args],
                              capture_output=True, text=True)

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def test_pass_without_git(self):
        r = self.run_check("--no-git")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_versions_must_agree(self):
        self.make("1.0.0", "1.0.0", "0.9.12")
        r = self.run_check("--no-git")
        self.assertEqual(r.returncode, 1)
        self.assertIn("versions differ", r.stdout)

    def test_missing_version(self):
        self.make("1.0.0", None, "1.0.0")
        r = self.run_check("--no-git")
        self.assertIn("audit-review/SKILL.md: no metadata.version", r.stdout)

    def commit_all(self):
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x")

    def test_change_after_release_needs_bump(self):
        self.git("init", "-q")
        self.commit_all()
        self.git("tag", "v1.0.0")
        r = self.run_check()
        self.assertEqual(r.returncode, 0)
        self.assertIn("current public release", r.stdout)
        (self.root / "review/new.md").write_text("new rule\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("suite changed since the public release v1.0.0", r.stdout)
        self.make("1.0.1", "1.0.1", "1.0.1")
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("1.0.1 is in progress", r.stdout)

    def test_skipped_version_fails(self):
        self.git("init", "-q")
        self.commit_all()
        self.git("tag", "v1.0.0")
        self.make("1.0.2", "1.0.2", "1.0.2")
        self.assertIn("skips a version", self.run_check().stdout)
        self.make("1.1.0", "1.1.0", "1.1.0")
        self.assertEqual(self.run_check().returncode, 0)
        self.make("1.1.1", "1.1.1", "1.1.1")
        self.assertEqual(self.run_check().returncode, 0)
        self.make("1.1.2", "1.1.2", "1.1.2")
        self.assertIn("skips a version", self.run_check().stdout)
        self.make("2.0.0", "2.0.0", "2.0.0")
        self.assertEqual(self.run_check().returncode, 0)

    def test_version_older_than_tag(self):
        self.git("init", "-q")
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                 "--allow-empty", "-m", "x")
        self.git("tag", "v1.5.0")
        r = self.run_check()
        self.assertIn("older than the last public release v1.5.0", r.stdout)


if __name__ == "__main__":
    unittest.main()
