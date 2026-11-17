#!/usr/bin/env python3
"""Tests for build_challenge_packet.py — the challenge stage's evidence packet.

Run: python3 -m unittest discover -s review/scripts/tests
"""
import sys
sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
import subprocess, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "build_challenge_packet.py"

LEDGER = ('claim_id,claim,page,centrality,holds\n'
          'CL01,"A claim, with a comma",1,headline,holds\n'
          'CL02,"A claim\nover two lines",2,supporting,narrower\n')
REPORT = ("# Code-and-data Report\n\n## Status\nCOMPLETE\n\n## Findings\n\n"
          "### C1. A finding\nbears on: CL02\nevidence: work/logs/a.log\n\nBody.\n\n"
          "## Battery\n\n### Not a finding\n")
STUB = "# rdd\n\nStatus: NOT_APPLICABLE — no cutoff\n\n## Findings\n\n### X1. ignored\n"
MANIFEST = ("id,family,hypothesis,spec,artifact,seed,state,validity,row_role,variant_of,patch,moments\n"
            "R1,F1,h,spec one,a.csv,NA,done,clean,rebuttal,,,\n"
            "V1,F1,h,spec | two,b.csv,NA,done,clean,verdict-bearing,R1,p.diff,m.json\n"
            "U1,F1,h,spec three,c.csv,NA,done,unvalidated,verdict-bearing,,,\n")


def run(root, *args):
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class PacketTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        files = {"analysis/claims/claim-ledger.csv": LEDGER,
                 "review/code-and-data-REPORT.md": REPORT,
                 "analysis/code-and-data/rdd-diagnostics-REPORT.md": STUB,
                 "analysis/code-and-data/battery-manifest.csv": MANIFEST}
        for rel, text in files.items():
            p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)

    def tearDown(self):
        self.tmp.cleanup()

    def packet(self):
        return (self.root / "work/challenge/evidence-under-test.md").read_text()

    def test_full_packet(self):
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("2 ledger rows, 1 findings, 2 review-built", out)
        p = self.packet()
        self.assertIn(LEDGER.rstrip("\n"), p)                       # verbatim
        self.assertIn("review/code-and-data-REPORT.md:8 — C1. A finding", p)
        self.assertIn("  - evidence: work/logs/a.log", p)
        self.assertNotIn("Not a finding", p)                        # outside Findings
        self.assertNotIn("X1. ignored", p)                          # NA stub skipped
        self.assertIn("review/paper-REPORT.md\n\n(missing)", p)     # absence is visible
        self.assertIn("| V1 |", p); self.assertIn("| U1 |", p); self.assertNotIn("\n| R1 |", p)
        self.assertIn("spec \\| two", p)

    def test_rows_subset(self):
        code, out = run(self.root, "--rows", "CL02")
        self.assertEqual(code, 0, out)
        p = self.packet()
        self.assertIn("over two lines", p); self.assertNotIn("CL01", p)

    def test_missing_row_fails(self):
        code, out = run(self.root, "--rows", "CL09")
        self.assertEqual(code, 1); self.assertIn("CL09", out)

    def test_missing_ledger_fails(self):
        (self.root / "analysis/claims/claim-ledger.csv").unlink()
        code, out = run(self.root)
        self.assertEqual(code, 1); self.assertIn("claim-ledger.csv missing", out)


if __name__ == "__main__":
    unittest.main()
