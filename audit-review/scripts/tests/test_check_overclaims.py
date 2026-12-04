#!/usr/bin/env python3
"""Tests for audit-review/scripts/check_overclaims.py."""
import csv
import subprocess
import sys
sys.dont_write_bytecode = True
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "check_overclaims.py"

MAN_HDR = (
    "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
    "variant_of,patch,moments,ledger_item,consumer,notes,"
    "variant_class,stacked_from,causal_timing,perturbation_group\n"
)
RES_HDR = (
    "spec_id,artifact,estimate,std_error,p_value,ci_low,ci_high,"
    "published_estimate,published_se\n"
)


class CheckOverclaimsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "analysis/code-and-data").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write_files(self, syn, manifest=None, results=None):
        (self.root / "SYNTHESIS.md").write_text(syn, encoding="utf-8")
        if manifest is not None:
            (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(
                manifest, encoding="utf-8"
            )
        if results is not None:
            (self.root / "analysis/code-and-data/results.csv").write_text(
                results, encoding="utf-8"
            )

    def run_check(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), *args],
            capture_output=True, text=True,
        )

    def test_zero_hazards_passes_immediately_even_with_strong_verbs(self):
        man = (
            MAN_HDR
            + "B1,F1,base,baseline,work/b.log,NA,done,clean,verdict-bearing,,,,,,,"
              "baseline,,na,\n"
            + "C1,F1,fix,fix bug,work/c.log,NA,done,clean,verdict-bearing,,,,,,,"
              "correction,,na,\n"
            + "S1,F1,clean kill,single pre-treat control,work/s.log,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
        )
        res = (
            RES_HDR
            + "B1,work/b.log,10.0,2.0,0.001,6.08,13.92,10.0,2.0\n"
            + "C1,work/c.log,0.5,2.0,0.80,-3.42,4.42,10.0,2.0\n"
            + "S1,work/s.log,0.8,2.1,0.70,-3.32,4.92,10.0,2.0\n"
        )
        syn = (
            "# Synthesis — Clean Bug Run\n\n"
            "## Findings\n\n"
            "### F1. Coding repair\n"
            "The headline estimate collapses under the repaired weights and disappears completely.\n"
        )
        self.write_files(syn, man, res)
        proc = self.run_check()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("0 sensitivity hazards", proc.stdout)

    def test_ci_cover_and_se_inflation_flag_overclaims_while_ignoring_idioms_and_quotes(self):
        man = (
            MAN_HDR
            + "B1,F1,base,baseline,work/b.log,NA,done,clean,verdict-bearing,,,,,,,"
              "baseline,,na,\n"
            + "S1,F1,ctrl,add noisy ctrl,work/s.log,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
        )
        res = (
            RES_HDR
            + "B1,work/b.log,10.0,3.0,0.001,4.12,15.88,10.0,3.0\n"
            + "S1,work/s.log,8.5,5.5,0.12,-2.28,19.28,10.0,3.0\n"
        )
        syn = (
            "# Synthesis — SE Inflation\n\n"
            "## What the paper establishes and what it does not\n"
            "The placebo fails to reject zero and shows no structural breaks. "
            'The paper claims rival stories are "refuted". '
            "Once the control is added, the headline estimate collapses.\n\n"
            "## Findings\n\n"
            "### F1. Control sensitivity\n"
            "bears on: CL01\n"
            "evidence: work/s.log\n\n"
            "The coefficient disappears in column 2.\n\n"
            "## Claim ledger\n"
            "| Claim (page) | Centrality | Holds | Ground | Kernel | Not established | Strongest defence | Status |\n"
            "|---|---|---|---|---|---|---|---|\n"
            "| Effect fails everywhere (p. 1; CL01) | headline | narrower | reach | k | ne | d | settled |\n"
        )
        self.write_files(syn, man, res)
        proc = self.run_check("--write")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("ci_covers_baseline:S1", proc.stdout)
        self.assertIn("se_inflation:S1", proc.stdout)

        disp_csv = self.root / "work/audit/overclaims.csv"
        rows = list(csv.DictReader(disp_csv.open()))
        self.assertEqual(len(rows), 2, rows)
        verbs = {r["verb"] for r in rows}
        self.assertEqual(verbs, {"collapses", "disappears"})

        # Default mode fails while dispositions are blank
        proc_fail = self.run_check()
        self.assertEqual(proc_fail.returncode, 1, proc_fail.stdout)

        # Filling valid dispositions passes
        rows[0]["disposition"] = "verified: analysis/code-and-data/results.csv#S1"
        rows[1]["disposition"] = "na: refers to verified coding error in F2"
        with disp_csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        proc_ok = self.run_check()
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout)
        self.assertIn("PASS — 2 flagged, 0 fail(s)", proc_ok.stdout)

    def test_stacked_only_null_partial_group_and_wide_ci_inference(self):
        man = (
            MAN_HDR
            + "B1,F1,base,baseline,work/b.log,NA,done,clean,verdict-bearing,,,,,,,"
              "baseline,,na,\n"
            + "P1,F1,fe,add orig FE,work/p1.log,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "P2,F1,leg,add legor_so,work/p2.log,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,post_treatment,\n"
            + "ST1,F1,stack,orig FE + legor_so,work/st.log,NA,done,clean,verdict-bearing,,,,,,,"
              "stacked,P1;P2,post_treatment,ess_stack\n"
            + "ST2,F1,stack_bs,orig FE + legor_so Both-same,work/st2.log,NA,done,clean,verdict-bearing,,,,,,,"
              "stacked,P1;P2,post_treatment,ess_stack\n"
            + "INF1,F1,im,3-cluster IM test,work/im.log,NA,done,clean,verdict-bearing,,,,,,,"
              "inference,,na,\n"
        )
        res = (
            RES_HDR
            + "B1,work/b.log,2.66,1.10,0.016,0.50,4.82,2.66,1.10\n"
            + "P1,work/p1.log,2.25,1.23,0.067,-0.16,4.66,2.66,1.10\n"
            + "P2,work/p2.log,1.82,1.09,0.096,-0.32,3.96,2.66,1.10\n"
            + "ST1,work/st.log,1.08,1.39,0.438,-1.64,3.80,2.66,1.10\n"
            + "ST2,work/st2.log,6.65,2.78,0.017,1.20,12.10,5.12,2.49\n"
            + "INF1,work/im.log,-294.5,594.6,0.620,-1460.0,871.0,9.46,3.41\n"
        )
        syn = (
            "# Synthesis — Overreach\n\n"
            "## Findings\n\n"
            "### F1. Migrant results\n"
            "The migrant effect does not survive adding origin FEs and legal origin.\n"
        )
        self.write_files(syn, man, res)
        proc = self.run_check("--write")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("stacked_only_null:ST1", proc.stdout)
        self.assertIn("partial_group_survival:ess_stack(1/2 sig)", proc.stdout)
        self.assertIn("wide_ci_inference:INF1", proc.stdout)
        self.assertIn("ci_covers_baseline:ST1", proc.stdout)

    def test_bad_disposition_and_missing_path_fail_and_write_preserves(self):
        man = (
            MAN_HDR
            + "S1,F1,ctrl,ctrl,work/s.log,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
        )
        res = RES_HDR + "S1,work/s.log,8.0,5.0,0.11,-1.8,17.8,10.0,2.5\n"
        syn = (
            "# Synthesis — Test\n\n"
            "## Findings\n\n"
            "### F1. One\n"
            "The headline breaks completely.\n\n"
            "### F2. Two\n"
            "The claim is refuted.\n"
        )
        self.write_files(syn, man, res)
        self.assertEqual(self.run_check("--write").returncode, 0)

        disp_csv = self.root / "work/audit/overclaims.csv"
        rows = list(csv.DictReader(disp_csv.open()))
        rows[0]["disposition"] = "verified: work/no_such_file.log"
        rows[1]["disposition"] = "checked: ok"
        with disp_csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

        proc = self.run_check()
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("path(s) not found", proc.stdout)
        self.assertIn("must start 'verified:' or 'na:'", proc.stdout)

        # Re-running --write preserves existing dispositions
        self.assertEqual(self.run_check("--write").returncode, 0)
        rows2 = list(csv.DictReader(disp_csv.open()))
        self.assertEqual(rows2[0]["disposition"], "verified: work/no_such_file.log")
        self.assertEqual(rows2[1]["disposition"], "checked: ok")

    def test_legacy_manifest_and_single_parent_kill_pass_without_false_hazards(self):
        # 1. Legacy manifest lacking sensitivity columns exits 0
        self.write_files(
            "# Synthesis\n\n## Findings\n\n### F1\nThe effect collapses.\n",
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role\n"
            "c1,F1,h,s,work/a.log,NA,done,clean,verdict-bearing\n",
            RES_HDR + "c1,work/a.log,1.0,2.0,0.62,-2.9,4.9,10.0,2.0\n",
        )
        proc = self.run_check()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("0 sensitivity hazards", proc.stdout)

        # 2. Stacked where parent P1 alone cleanly eliminates effect (p=0.65, CI excludes b0)
        man = (
            MAN_HDR
            + "P1,F1,p1,pre-treat confounder,work/p1.log,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "P2,F1,p2,inert ctrl,work/p2.log,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "ST1,F1,st,both,work/st.log,NA,done,clean,verdict-bearing,,,,,,,"
              "stacked,P1;P2,pre_treatment,\n"
        )
        res = (
            RES_HDR
            + "P1,work/p1.log,0.9,2.0,0.65,-3.02,4.82,10.0,2.0\n"
            + "P2,work/p2.log,9.8,2.0,0.001,5.88,13.72,10.0,2.0\n"
            + "ST1,work/st.log,0.8,2.05,0.70,-3.22,4.82,10.0,2.0\n"
        )
        self.write_files(
            "# Synthesis\n\n## Findings\n\n### F1\nThe effect vanishes.\n",
            man, res,
        )
        proc2 = self.run_check()
        self.assertEqual(proc2.returncode, 0, proc2.stdout)
        self.assertIn("0 sensitivity hazards", proc2.stdout)


if __name__ == "__main__":
    unittest.main()
