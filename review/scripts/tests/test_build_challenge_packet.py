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

    def test_chain_map_included_with_findings_and_assessment(self):
        cm = (
            "# Chain Map — Test\n\n"
            "## Status\nCOMPLETE\n\n"
            "## Causal chain\n1. Z -> D -> Y.\n\n"
            "## Joint-by-joint alignment\n| J1 | Link 1 -> 2 | split | tested | diverges | log |\n\n"
            "## Findings\n\n"
            "### CH1. Split identifying margin\n"
            "bears on: CL01\n"
            "evidence: work/logs/sa.log\n\n"
            "Details.\n\n"
            "## Joined-up chain assessment\n"
            "The first stage and reduced form come from different groups (tested).\n"
        )
        (self.root / "analysis/claims/chain-map.md").write_text(cm)
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(
            MANIFEST + "CH1,chain-alignment,h,diff test,d.csv,NA,done,clean,verdict-bearing,,,\n"
        )
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("2 ledger rows, 2 findings, 3 review-built", out)
        p = self.packet()
        self.assertIn("## 4. Chain map (analysis/claims/chain-map.md)", p)
        self.assertIn("analysis/claims/chain-map.md:14 — CH1. Split identifying margin", p)
        self.assertIn("The first stage and reduced form come from different groups (tested).", p)
        self.assertIn("| CH1 | chain-alignment |", p)

    def test_chain_map_na_stub_skipped(self):
        (self.root / "analysis/claims/chain-map.md").write_text(
            "# Chain Map\nStatus: NOT_APPLICABLE — pure theory paper\n\n"
            "## Findings\n\n### CH1. ignored\n"
        )
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        p = self.packet()
        self.assertIn("not applicable: Status: NOT_APPLICABLE", p)
        self.assertNotIn("CH1. ignored", p)

    def test_section_3b_sensitivity_and_perturbation_group_summary(self):
        # Legacy manifest in setUp should NOT render Section 3b
        code0, out0 = run(self.root)
        self.assertEqual(code0, 0, out0)
        self.assertNotIn("### 3b.", self.packet())

        man = (
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
            "variant_of,patch,moments,variant_class,stacked_from,causal_timing,perturbation_group\n"
            "B1,F1,base,baseline,b.log,NA,done,clean,verdict-bearing,,,,baseline,,na,\n"
            "P1,F1,fe,+ orig FE,p1.log,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,\n"
            "P2,F1,leg,+ legor_so,p2.log,NA,done,clean,verdict-bearing,,,,single_change,,post_treatment,\n"
            "ST1,F1,stack,FE + legor_so col2,st1.log,NA,done,clean,verdict-bearing,,,,stacked,P1;P2,post_treatment,ess_stack\n"
            "ST2,F1,stack_bs,FE + legor_so col7,st2.log,NA,done,clean,verdict-bearing,,,,stacked,P1;P2,post_treatment,ess_stack\n"
            "ST3,F1,stack_surv,FE + legor_so col3,st3.log,NA,done,clean,verdict-bearing,,,,stacked,P1;P2,post_treatment,ess_stack\n"
            "INF1,F1,im,3-cluster IM,im.log,NA,done,clean,verdict-bearing,,,,inference,,na,\n"
        )
        res = (
            "spec_id,artifact,estimate,std_error,p_value,ci_low,ci_high,published_estimate,published_se\n"
            "B1,b.log,2.66,1.10,0.016,0.50,4.82,2.66,1.10\n"
            "P1,p1.log,2.25,1.23,0.067,-0.16,4.66,2.66,1.10\n"
            "P2,p2.log,1.82,1.09,0.096,-0.32,3.96,2.66,1.10\n"
            "ST1,st1.log,1.08,1.39,0.438,-1.64,3.80,2.66,1.10\n"
            "ST2,st2.log,6.65,2.78,0.017,1.20,12.10,5.12,2.49\n"
            "ST3,st3.log,2.40,1.15,0.037,0.15,4.65,2.90,1.10\n"
            "INF1,im.log,-294.5,594.6,0.620,-1460.0,871.0,9.46,3.41\n"
        )
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        (self.root / "analysis/code-and-data/results.csv").write_text(res)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        p = self.packet()
        self.assertIn("### 3b. Sensitivity discipline and perturbation groups", p)
        self.assertIn("P1 (b=2.25, SE=1.23, p=0.067)", p)
        self.assertIn("P2 (b=1.82, SE=1.09, p=0.096)", p)
        self.assertIn("CI [-1.64,3.8] covers b0=2.66", p)
        self.assertIn("stacked-only null", p)
        self.assertIn("wide CI (2331 =", p)
        self.assertIn("#### Perturbation-group survival summary", p)
        # ess_stack has 3 rows: ST1 weakened, ST3 surviving, ST2 strengthened (6.65 > 5.12)
        self.assertIn("| ess_stack | 3 | 1 | 1 | 1 | 0 |", p)
        # A member with no p-value or interval is judged from its SE, and one with
        # nothing at all is counted apart, never as weakened or not surviving.
        res2 = res.replace("ST3,st3.log,2.40,1.15,0.037,0.15,4.65", "ST3,st3.log,2.40,1.15,,,") \
                  .replace("ST1,st1.log,1.08,1.39,0.438,-1.64,3.80", "ST1,st1.log,1.08,,,,")
        (self.root / "analysis/code-and-data/results.csv").write_text(res2)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("| ess_stack | 3 | 0 | 1 | 1 | 1 |", self.packet())

    def test_multi_cell_artifact_and_prefixed_spec_id(self):
        man = (
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
            "variant_of,patch,moments,variant_class,stacked_from,causal_timing,perturbation_group\n"
            "B1,F1,base,baseline,shared.csv,NA,done,clean,verdict-bearing,,,,baseline,,na,\n"
            "M1,F1,v1,variant 1,shared.csv,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,\n"
            "M2,F1,v2,variant 2,shared.csv,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,\n"
            "M3,F1,v3,missing row,shared.csv,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,\n"
        )
        res = (
            "spec_id,artifact,estimate,std_error,p_value,published_estimate,published_se\n"
            "B1,shared.csv,10.0,1.0,0.001,10.0,1.0\n"
            "M1:trust,shared.csv,2.5,0.5,0.001,10.0,1.0\n"
            "M2:risk,shared.csv,-4.0,0.8,0.001,10.0,1.0\n"
        )
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        (self.root / "analysis/code-and-data/results.csv").write_text(res)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        p = self.packet()
        self.assertIn("| M1 | F1 | single_change | pre_treatment | — | b=2.5, SE=0.5, p=0.001 |", p)
        self.assertIn("| M2 | F1 | single_change | pre_treatment | — | b=-4, SE=0.8, p=0.001 |", p)
        # M3 shares shared.csv (3 rows) and has no spec_id -> must NOT inherit B1's b=10!
        self.assertIn("| M3 | F1 | single_change | pre_treatment | — | (no results row) |", p)

    def test_alternate_findings_heading_and_clean_verdict_bearing_rows(self):
        mod = (
            "# Scale-sensitive diagnostics\n\n## What the checks found\n\n"
            "### SS1. Per-unit denominator\nbears on: CL01\nevidence: work/logs/ss.log\n\nBody.\n\n"
            "## Leads for later stages\n\n### Not a finding\n"
        )
        (self.root / "analysis/code-and-data/scale-sensitive-diagnostics-REPORT.md").write_text(mod)
        ledger = (
            "claim_id,claim,page,centrality,holds,evidence\n"
            "CL01,Claim one,1,headline,narrower,SS1; REB1\n"
            "CL02,Claim two,2,supporting,holds,C1\n"
        )
        (self.root / "analysis/claims/claim-ledger.csv").write_text(ledger)
        man = (
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,variant_of,patch,moments\n"
            "B0,F1,anchor,printed anchor,b0.csv,NA,done,clean,verdict-bearing,,,\n"
            "CD-B1,F1,stage,stage battery check,b1.csv,NA,done,clean,verdict-bearing,,,\n"
            "REB1,F1,reb,cited rebuttal,r1.csv,NA,done,clean,rebuttal,,,\n"
        )
        res = (
            "spec_id,artifact,estimate,std_error,published_estimate\n"
            "B0,b0.csv,1.0,0.1,1.0\n"
            "CD-B1,b1.csv,0.5,0.2,\n"
            "REB1,r1.csv,0.4,0.2,\n"
        )
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        (self.root / "analysis/code-and-data/results.csv").write_text(res)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        p = self.packet()
        self.assertIn("SS1. Per-unit denominator", p)
        self.assertNotIn("Not a finding", p)
        self.assertIn("| CD-B1 |", p)
        self.assertIn("| REB1 |", p)
        self.assertNotIn("\n| B0 |", p)

    def test_rows_partitions_findings_and_surfaces_unassigned(self):
        rep = (
            "# Code-and-data Report\n\n## Findings\n\n"
            "### C1. Finding for CL01\nbears on: CL01\nevidence: V1\n\n"
            "### C2. Finding for CL02\nbears on: CL02\nevidence: U1\n\n"
            "### C3. Cross-cutting design finding\nevidence: work/logs/design.log\n"
        )
        (self.root / "review/code-and-data-REPORT.md").write_text(rep)
        code, out = run(self.root, "--rows", "CL02")
        self.assertEqual(code, 0, out)
        p = self.packet()
        self.assertIn("C2. Finding for CL02", p)
        self.assertNotIn("C1. Finding for CL01", p)
        self.assertIn("Unassigned findings", p)
        self.assertIn("C3. Cross-cutting design finding", p)
        # V1 is tied only to C1/CL01 so it is excluded; U1 is tied to C2/CL02
        self.assertIn("| U1 |", p)
        self.assertNotIn("| V1 |", p)


if __name__ == "__main__":
    unittest.main()
