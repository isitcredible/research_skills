#!/usr/bin/env python3
"""Tests for audit-review/scripts/check_generalizations.py."""
import csv
import subprocess
import sys
sys.dont_write_bytecode = True
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "check_generalizations.py"


class CheckGeneralizationsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), *args],
            capture_output=True, text=True)

    def test_clean_synthesis_passes(self):
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis — Test (2024)\n"
            "Replication: OPEN · 0 error (0 not established, 0 narrower) · "
            "1 reach (0 not established, 1 narrower) · 2 hold\n\n"
            "## What the paper establishes and what it does not\n"
            "The baseline estimate holds. It holds only if the decade base is kept, "
            "and not only in the southern sample.\n\n"
            "## Claim ledger\n"
            "| Claim (page) | Centrality | Holds | Ground | Kernel | Not established | Strongest defence | Status |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| Every firm gained from the tariff (p. 1; CL01) | headline | holds | none | stands | none | none | settled |\n",
            encoding="utf-8",
        )
        proc = self.run_check()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS — 0 flagged", proc.stdout)

    def test_signed_table_contradiction_fails_even_with_verified_disposition(self):
        # Mirrors the Francis 2017 F4 bug: heading says every slip runs the same way,
        # while the table beside it has +8, +3, +4 and -120.
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis — Francis (2017)\n\n"
            "## Findings\n\n"
            "### F4. Every verified construction and data slip in the deposit runs the same way\n"
            "evidence: work/verdict/arith.log\n\n"
            "| Slip | Effect on headline |\n"
            "|---|---|\n"
            "| Imlah column | -120 |\n"
            "| 1880s dried-hide values | +8 |\n"
            "| Exchange-rate alignment | +3 |\n"
            "| 1840/41 ox-hide link | +4 |\n"
            "| Net total | -186 |\n",
            encoding="utf-8",
        )
        (self.root / "work/verdict").mkdir(parents=True)
        (self.root / "work/verdict/arith.log").write_text("ok\n")
        proc = self.run_check("--write")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("contradicts signed table", proc.stdout)
        self.assertIn("+8", proc.stdout)
        self.assertIn("-120", proc.stdout)

        # Even if someone marks it verified, a table contradiction still FAILs
        disp_csv = self.root / "work/audit/generalizations.csv"
        rows = list(csv.DictReader(disp_csv.open()))
        rows[0]["disposition"] = "verified: work/verdict/arith.log"
        with disp_csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        proc2 = self.run_check()
        self.assertEqual(proc2.returncode, 1, proc2.stdout)
        self.assertIn("contradicts signed table", proc2.stdout)

    def test_directional_claim_with_consistent_table_and_verification_passes(self):
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis — Test\n\n"
            "## Findings\n\n"
            "### F1. Every verified slip pushes the headline downward\n"
            "evidence: work/logs/slips.log\n\n"
            "| Slip | Effect |\n"
            "|---|---|\n"
            "| Repair A | -12 |\n"
            "| Repair B | -5 |\n"
            "| Total | -17 |\n",
            encoding="utf-8",
        )
        (self.root / "work/logs").mkdir(parents=True)
        (self.root / "work/logs/slips.log").write_text("ok\n")
        proc = self.run_check("--write")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        # Unchecked fails in default mode
        self.assertEqual(self.run_check().returncode, 1)

        disp_csv = self.root / "work/audit/generalizations.csv"
        rows = list(csv.DictReader(disp_csv.open()))
        rows[0]["disposition"] = "verified: work/logs/slips.log; SYNTHESIS.md#F1"
        with disp_csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        proc2 = self.run_check()
        self.assertEqual(proc2.returncode, 0, proc2.stdout)
        self.assertIn("PASS", proc2.stdout)

    def test_directional_claim_without_table_fails(self):
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis — Test\n\n"
            "## Design-level findings\n\n"
            "### D1. One-sided slips\n"
            "Every verified slip in the deposit runs the same way.\n",
            encoding="utf-8",
        )
        proc = self.run_check()
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("lacks a signed table", proc.stdout)

    def test_quoted_paper_quantifier_ignored_and_missing_evidence_path_fails(self):
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis — Test\n\n"
            "## Findings\n\n"
            "### F1. Sector shares\n"
            'The article writes that "every firm in all sectors prospered", '
            "but none of the six railway companies grew in 1933.\n",
            encoding="utf-8",
        )
        proc = self.run_check("--write")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        disp_csv = self.root / "work/audit/generalizations.csv"
        rows = list(csv.DictReader(disp_csv.open()))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "universal")
        rows[0]["disposition"] = "verified: work/logs/does_not_exist.log"
        with disp_csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        proc2 = self.run_check()
        self.assertEqual(proc2.returncode, 1, proc2.stdout)
        self.assertIn("path(s) not found", proc2.stdout)

        # Marking na: with reason passes
        rows[0]["disposition"] = "na: confirmed directly in Table A2"
        with disp_csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        proc3 = self.run_check()
        self.assertEqual(proc3.returncode, 0, proc3.stdout)

    def test_total_row_opposite_sign_does_not_trigger_false_contradiction(self):
        # Individual rows all negative; a positive column elsewhere (e.g. N) has no '+' sign
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis — Test\n\n"
            "## Findings\n\n"
            "### F1. All adjustments move the index downward\n\n"
            "| Step | Period | Effect |\n"
            "|---|---|---|\n"
            "| A | 1830-50 | -10 |\n"
            "| B | 1850-70 | -25 |\n",
            encoding="utf-8",
        )
        proc = self.run_check("--write")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertNotIn("contradicts signed table", proc.stdout)


if __name__ == "__main__":
    unittest.main()
