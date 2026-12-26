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

NO_ANSWER_NOTE = "paper's answer: (no `paper's answer:` line under this finding: none was recorded)"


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

    def packet(self, rows=None):
        """The unsplit packet, or the packet a --rows run writes for its group."""
        name = f"evidence-under-test-{rows}.md" if rows else "evidence-under-test.md"
        return (self.root / "work/challenge" / name).read_text()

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
        p = self.packet("CL02")
        self.assertIn("over two lines", p); self.assertNotIn("CL01", p)

    def test_missing_row_fails(self):
        code, out = run(self.root, "--rows", "CL09")
        self.assertEqual(code, 1); self.assertIn("CL09", out)

    def _job_with_a_module_and_an_audit(self):
        files = {"analysis/claims/claim-ledger.csv":
                     LEDGER + 'CL03,"A claim that rests on the audit run A1",3,supporting,narrower\n',
                 "analysis/code-and-data/measurement-diagnostics-REPORT.md":
                     "# Measurement\n\n## Status\nCOMPLETE\n\n## Findings\n\n"
                     "### MS1. Prices in two currencies\nbears on: the price claim (CL01)\n"
                     "evidence: U1; work/logs/ms.log\npaper's answer: none found\n\nBody.\n\n"
                     "### MS2. A second finding\nevidence: work/logs/ms2.log\n",
                 "SYNTHESIS.md": "# Synthesis\n\n## Findings\n\n### F1. The slump\nevidence: b.csv\n\n"
                                 "### F2. Another finding\nevidence: c.csv\n",
                 "analysis/code-and-data/battery-manifest.csv":
                     MANIFEST + "A1,F9,h,audit run,work/audit/a1.csv,NA,done,clean,verdict-bearing,,,\n"}
        for rel, text in files.items():
            (self.root / rel).write_text(text)

    def test_module_packet_holds_that_reports_findings_and_what_they_cite(self):
        self._job_with_a_module_and_an_audit()
        code, out = run(self.root, "--module", "measurement-diagnostics")
        self.assertEqual(code, 0, out)
        self.assertIn("wrote work/challenge/evidence-under-test-measurement-diagnostics.md: "
                      "1 ledger rows, 2 findings, 1 review-built", out)
        p = self.packet("measurement-diagnostics")
        self.assertIn("measurement-diagnostics-REPORT.md:8 — MS1. Prices in two currencies", p)
        self.assertIn("MS2. A second finding", p)
        self.assertIn(NO_ANSWER_NOTE, p)                             # MS2 records no answer
        self.assertIn("A claim, with a comma", p)                    # CL01, which MS1 bears on
        self.assertNotIn("over two lines", p); self.assertNotIn("CL03", p)
        self.assertIn("| U1 |", p)                                   # cited on MS1's evidence line
        for other in ("C1. A finding", "F1. The slump", "| V1 |", "| A1 |"):
            self.assertNotIn(other, p)
        self.assertIn("It is not the whole evidence under test", p)
        for name, needle in (("no-such-module", "no-such-module-REPORT.md missing"),
                             ("rdd-diagnostics", "is a NOT_APPLICABLE stub")):
            code, out = run(self.root, "--module", name)
            self.assertEqual(code, 1); self.assertIn(needle, out)

    def test_findings_packet_takes_finding_ids_and_manifest_rows(self):
        self._job_with_a_module_and_an_audit()
        code, out = run(self.root, "--findings", "F1, A1")
        self.assertEqual(code, 0, out)
        self.assertIn("1 ledger rows, 1 findings, 2 review-built", out)
        p = self.packet("F1_A1")
        self.assertIn("SYNTHESIS.md:5 — F1. The slump", p)
        self.assertIn("| V1 |", p)                                   # its artifact is on F1's evidence line
        self.assertIn("| A1 |", p)                                   # named outright: no finding cites it yet
        self.assertIn("rests on the audit run A1", p)                # the claim row that cites it
        for other in ("F2. Another finding", "MS1.", "C1. A finding", "| U1 |", "CL01", "CL02"):
            self.assertNotIn(other, p)
        code, out = run(self.root, "--findings", "MS2", "--module", "measurement-diagnostics")
        self.assertEqual(code, 0, out)
        self.assertIn("evidence-under-test-measurement-diagnostics_MS2.md", out)
        code, out = run(self.root, "--findings", "F1,ZZ9")
        self.assertEqual(code, 1); self.assertIn("is headed ZZ9", out)
        code, out = run(self.root, "--findings", "F1", "--rows", "CL01")
        self.assertEqual(code, 1); self.assertIn("give one or the other", out)
        # the default packet is built as before: the synthesis is not read for it
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertNotIn("F1. The slump", self.packet())
        self.assertIn("MS1. Prices in two currencies", self.packet())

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
        self.assertIn("CI [-1.64,3.8] covers b0=2.66 — judge movement on paired difference", p)
        self.assertIn("wide CI (2331 =", p)
        self.assertIn("#### Perturbation groups (full denominators)", p)
        self.assertIn("| perturbation_group | total (m) | active member rows |", p)
        self.assertIn("| ess_stack | 3 | ST1 (b=1.08, SE=1.39, p=0.438); ST2 (b=6.65, SE=2.78, p=0.017); "
                      "ST3 (b=2.4, SE=1.15, p=0.037) |", p)
        self.assertIn("| id | family | variant_class | row_role | causal_timing | perturbation_group | result | "
                      "stacked_from parents | notes | flags |", p)
        self.assertIn("| P1 | F1 | single_change | verdict-bearing | pre_treatment | — | "
                      "b=2.25, SE=1.23, p=0.067 | — | — |", p)
        self.assertIn("| INF1 | F1 | inference | verdict-bearing | na | — | b=-294.5, SE=594.6, p=0.62 |", p)

    CASE_HEAD = ("id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
                 "variant_of,patch,moments,variant_class,stacked_from,causal_timing,perturbation_group,notes\n"
                 "B1,F1,base,baseline,b.log,NA,done,clean,verdict-bearing,,,,baseline,,na,,\n")

    def group_packet(self, rows, baseline="B1,b.log,0.09,0.04,0.02,,,\n"):
        """rows: (id, estimate, p, published_estimate, notes) in one group g1."""
        man, res = self.CASE_HEAD, "spec_id,artifact,estimate,std_error,p_value,published_estimate,estimand_id,scale_unit\n" + baseline
        for rid, est, pval, pub, notes in rows:
            man += (f"{rid},F1,h,s,{rid}.log,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,g1,"
                    f'"{notes}"\n')
            res += f"{rid},{rid}.log,{est},0.03,{pval},{pub},,\n"
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        (self.root / "analysis/code-and-data/results.csv").write_text(res)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        return self.packet()

    def test_perturbation_group_surfaces_notes_and_excludes_retired_rows(self):
        self.group_packet([
            ("V1", 0.09, 0.055, "", "paired diff 0.00 [-0.01, 0.01]; stable"),
            ("V2", 0.03, 0.003, "", "paired diff -0.06 [-0.08, -0.04]; moved towards zero"),
            ("V3", 0.03, 0.01, "", "old run"),
            ("V4", 0.02, 0.60, "", ""),
        ])
        man = self.root / "analysis/code-and-data/battery-manifest.csv"
        man.write_text(man.read_text().replace("V2.log,NA,done", "V2.log,NA,superseded")
                       .replace("V3.log,NA,done", "V3.log,NA,withdrawn"))
        self.assertEqual(run(self.root)[0], 0)
        p = self.packet()
        self.assertIn("| g1 | 2 | V1 (b=0.09, SE=0.03, p=0.055; paired diff 0.00 [-0.01, 0.01]; stable); "
                      "V4 (b=0.02, SE=0.03, p=0.6) |", p)
        self.assertIn("Excluded from counts as superseded/withdrawn/not_applicable: "
                      "V2 (g1; superseded), V3 (g1; withdrawn).", p)
        # a group with nothing active left keeps its row at 0
        man.write_text(man.read_text().replace(",NA,done,clean,verdict-bearing,,,,single_change",
                                               ",NA,superseded,clean,verdict-bearing,,,,single_change"))
        self.assertEqual(run(self.root)[0], 0)
        self.assertIn("| g1 | 0 | no active row |", self.packet())

    def test_role_and_notes_are_printed_verbatim_for_every_test_row(self):
        man = self.CASE_HEAD
        res = "spec_id,artifact,estimate,std_error,p_value,published_estimate,estimand_id,scale_unit\nB1,b.log,1.0,0.4,0.01,,,\n"
        rows = (("U1", "rebuttal", "single_change", "paired diff -0.7 [-0.9, -0.5]"),
                ("U2", "verdict-bearing", "external_data", "index moves 0.1 to 0.2"),
                ("U3", "verdict-bearing", "subsample", ""),
                ("U4", "verdict-bearing", "correction", ""))
        for rid, role, vc, notes in rows:
            man += f'{rid},F1,h,s,{rid}.log,NA,done,clean,{role},,,,{vc},,pre_treatment,,"{notes}"\n'
            res += f"{rid},{rid}.log,0.3,0.4,0.45,,,\n"
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        (self.root / "analysis/code-and-data/results.csv").write_text(res)
        self.assertEqual(run(self.root)[0], 0)
        p = self.packet()
        self.assertIn("| U1 | F1 | single_change | rebuttal | pre_treatment | — | b=0.3, SE=0.4, p=0.45 | — | "
                      "paired diff -0.7 [-0.9, -0.5] |", p)
        self.assertIn("| U2 | F1 | external_data | verdict-bearing | pre_treatment | — | b=0.3, SE=0.4, p=0.45 | — | "
                      "index moves 0.1 to 0.2 |", p)
        self.assertIn("| U3 | F1 | subsample | verdict-bearing | pre_treatment | — | b=0.3, SE=0.4, p=0.45 | — | — |", p)
        self.assertNotIn("| U4 |", p.split("### 3b.")[1])
        self.assertNotIn("#### Perturbation groups", p)

    # ---- findings outside a Findings section ----------------------------------
    def test_finding_blocks_outside_a_findings_section_are_included_and_named(self):
        rep = ("# Code-and-data Report\n\n## Findings\n\n### C1. A finding\nbears on: CL01\nevidence: a.log\n\n"
               "## Data audit\n\n### C2. Twelve parishes entered twice\nbears on: CL02\nevidence: b.log\n\n"
               "### Coverage of the sources\nevidence: not a finding\n\n"
               "### CL01. The first claim\nA paragraph about the claim.\n")
        (self.root / "review/code-and-data-REPORT.md").write_text(rep)
        # a report with no Findings section at all, whose block sits under a heading that used to be skipped
        (self.root / "analysis/code-and-data/panel-diagnostics-REPORT.md").write_text(
            "# Panel\n\n## Data\n\n### PAN1. Unbalanced years\nbears on: CL01\nevidence: c.log\n")
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("3 findings", out)
        p = self.packet()
        self.assertIn("review/code-and-data-REPORT.md:11 — C2. Twelve parishes entered twice\n  - bears on: CL02\n"
                      "  - evidence: b.log\n  - paper's answer: (no", p)
        self.assertNotIn("not a finding", p); self.assertNotIn("— CL01. The first claim", p)
        notes = [l for l in p.splitlines() if l.startswith("Note: included above, though outside")]
        self.assertEqual(len(notes), 1)
        self.assertIn("C2 (review/code-and-data-REPORT.md:11, under `## Data audit`)", notes[0])
        self.assertIn("PAN1 (analysis/code-and-data/panel-diagnostics-REPORT.md:5, under `## Data`)", notes[0])
        self.assertNotIn("C1 (", notes[0])
        # split: the block goes to its claim's group, and only that packet names it
        self.assertEqual(run(self.root, "--rows", "CL02")[0], 0)
        q = self.packet("CL02")
        self.assertIn("C2. Twelve parishes", q); self.assertIn("C2 (review/", q); self.assertNotIn("PAN1", q)

    def test_chain_findings_are_picked_up_wherever_they_sit(self):
        cm = ("# Chain Map\n\n## Causal chain\n1. Z -> D -> Y.\n\n## Joint-by-joint alignment\n"
              "### J1. First stage to outcome\nevidence: joint.log\n\n"
              "### CH2. Split margin\nbears on: CL01\nevidence: work/logs/ch2.log\n\n"
              "### CHECKS\nevidence: none.log\n\n"
              "{findings}## Joined-up chain assessment\nThe links part (tested).\n")
        path = self.root / "analysis/claims/chain-map.md"
        man = self.root / "analysis/code-and-data/battery-manifest.csv"
        man.write_text(MANIFEST + "R2,F1,h,s,work/logs/ch2.log,NA,done,clean,rebuttal,,,\n")
        for section, n in (("## Findings\n\n### CH1. Thin margin\nbears on: CL01\n\n", 2), ("", 1)):
            path.write_text(cm.format(findings=section))
            code, out = run(self.root)
            self.assertEqual(code, 0, out)
            self.assertIn(f"({n} chain-map findings)", out)
            p = self.packet().split("## 4. Chain map")[1]
            self.assertIn("chain-map.md:10 — CH2. Split margin\n  - bears on: CL01\n", p)
            self.assertNotIn("J1. First stage", p); self.assertNotIn("CHECKS", p)
            self.assertIn("Note: included above, though outside a Findings section of the chain map: CH2 "
                          "(analysis/claims/chain-map.md:10, under `## Joint-by-joint alignment`).\n", p)
            self.assertIn("| R2 |", self.packet())               # its evidence line counts as a citation

    def test_no_outside_note_when_every_finding_is_in_its_section(self):
        self.assertEqual(run(self.root)[0], 0)
        self.assertNotIn("Note: included above", self.packet())

    # ---- the kind of each claim -----------------------------------------------
    def test_kind_of_each_claim_is_printed_or_its_absence_said(self):
        self.assertEqual(run(self.root)[0], 0)
        self.assertEqual(self.packet().count("The ledger records no kind of claim"), 1)
        led = ('claim_id,claim,page,centrality,kind,holds\nCL01,"A claim, with a comma",1,headline,causal effect,holds\n'
               'CL02,Another,2,supporting,,narrower\n')
        (self.root / "analysis/claims/claim-ledger.csv").write_text(led)
        self.assertEqual(run(self.root)[0], 0)
        p = self.packet()
        self.assertIn("- CL01 — kind: causal effect\n- CL02 — kind: (none recorded)\n", p)
        self.assertNotIn("records no kind", p)
        self.assertEqual(run(self.root, "--rows", "CL02")[0], 0)
        self.assertNotIn("causal effect", self.packet("CL02"))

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
        self.assertIn("| M1 | F1 | single_change | verdict-bearing | pre_treatment | — | b=2.5, SE=0.5, p=0.001 |", p)
        self.assertIn("| M2 | F1 | single_change | verdict-bearing | pre_treatment | — | b=-4, SE=0.8, p=0.001 |", p)
        # M3 shares shared.csv (3 rows) and has no spec_id -> must NOT inherit B1's b=10!
        self.assertIn("| M3 | F1 | single_change | verdict-bearing | pre_treatment | — | (no results row) |", p)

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
        p = self.packet("CL02")
        self.assertIn("C2. Finding for CL02", p)
        self.assertNotIn("C1. Finding for CL01", p)
        self.assertIn("Unassigned findings", p)
        self.assertIn("C3. Cross-cutting design finding", p)
        # V1 is tied only to C1/CL01 so it is excluded; U1 is tied to C2/CL02
        self.assertIn("| U1 |", p)
        self.assertNotIn("| V1 |", p)

    # ---- which rows count as calculations the review built ------------------
    TAGGED = (
        "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
        "variant_of,patch,moments,variant_class,stacked_from,causal_timing,perturbation_group\n"
        "B1,F1,base,baseline,work/logs/b1.log,NA,done,clean,verdict-bearing,,,,baseline,,na,\n"
        "RB1,F1,loo,drop one country,work/logs/rb1.log,NA,done,clean,rebuttal,,,,single_change,,pre_treatment,\n"
        "RB2,F1,inf,cluster by state,work/logs/rb2.log,NA,done,clean,rebuttal,,,,inference,,na,\n"
        "RB3,F1,ext,second dataset,work/logs/rb3.log,NA,BLOCKED,clean,rebuttal,,,,external_data,,na,\n"
        "MOD1,F1,moran,residual Moran I,work/logs/mod1.log,NA,done,clean,rebuttal,,,,,,,\n"
        "ANCH,F2,anchor,Table 2 col 1 untagged,work/logs/anch.log,NA,done,clean,rebuttal,,,,,,,\n"
        "OLD1,F1,old,first attempt,work/logs/old1.log,NA,superseded,clean,rebuttal,,,,single_change,,na,\n"
    )
    TAGGED_RES = ("spec_id,artifact,estimate,std_error,published_estimate\n"
                  "B1,work/logs/b1.log,1.0,0.1,1.0\n"
                  "ANCH,work/logs/anch.log,2.0,0.2,2.0\n"
                  "MOD1,work/logs/mod1.log,0.3,0.1,\n")

    def test_every_active_row_that_is_not_the_baseline_is_review_built(self):
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(self.TAGGED)
        (self.root / "analysis/code-and-data/results.csv").write_text(self.TAGGED_RES)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        built = self.packet().split("## 3. Calculations the review built itself")[1].split("### 3b.")[0]
        for rid in ("RB1", "RB2", "RB3", "MOD1"):            # rebuttal rows nothing cites
            self.assertIn(f"\n| {rid} |", built)
        for rid in ("B1", "ANCH", "OLD1"):                    # baseline, printed-cell anchor, superseded
            self.assertNotIn(f"\n| {rid} |", built)
        self.assertIn("4 review-built calculations", out)

    def test_rows_cited_by_id_or_artefact_path_are_review_built(self):
        legacy = (
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,variant_of,patch,moments,script,log\n"
            "R1,F1,h,cited in the ledger by its log,out/r1.csv,NA,done,clean,rebuttal,,,,work/scripts/r1.R,work/logs/r1.log\n"
            "R2,F1,h,cited in a finding by its artifact,work/logs/a.log,NA,done,clean,rebuttal,,,,,\n"
            "R3,F1,h,cited in a finding by its script,out/r3.csv,NA,done,clean,rebuttal,,,,work/scripts/r3.do,\n"
            "R4,F1,h,not cited,work/logs/a.log.bak,NA,done,clean,rebuttal,,,,,\n"
            "R5,F1,h,not cited either,logs/a.lo,NA,done,clean,rebuttal,,,,,\n"
            "B9,F1,h,baseline cited by id,out/b9.csv,NA,done,clean,rebuttal,,,,,\n"
        )
        ledger = ("claim_id,claim,page,centrality,holds,evidence\n"
                  'CL01,Claim one,1,headline,narrower,"Deciding level: state. `work/logs/r1.log:14`; B9"\n'
                  "CL02,Claim two,2,supporting,holds,none\n")
        rep = ("# Code-and-data Report\n\n## Findings\n\n"
               "### C1. A finding\nbears on: CL02\nevidence: work/logs/a.log, lines 3-9; `work/scripts/r3.do`.\n")
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(legacy)
        (self.root / "analysis/claims/claim-ledger.csv").write_text(ledger)
        (self.root / "review/code-and-data-REPORT.md").write_text(rep)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        p = self.packet()
        for rid in ("R1", "R2", "R3", "B9"):
            self.assertIn(f"\n| {rid} |", p)
        for rid in ("R4", "R5"):
            self.assertNotIn(f"\n| {rid} |", p)
        # split: a row goes to the group whose ledger row or finding cites it
        for rows, mine, theirs in (("CL01", ("R1", "B9"), ("R2", "R3")), ("CL02", ("R2", "R3"), ("R1", "B9"))):
            code, out = run(self.root, "--rows", rows, "--no-unassigned")
            self.assertEqual(code, 0, out)
            p = self.packet(rows)
            for rid in mine:
                self.assertIn(f"\n| {rid} |", p)
            for rid in theirs + ("R4", "R5"):
                self.assertNotIn(f"\n| {rid} |", p)

    # ---- the paper's answer line --------------------------------------------
    def test_papers_answer_is_carried_or_its_absence_is_said(self):
        rep = ("# Code-and-data Report\n\n## Findings\n\n"
               "### C1. Answered\nbears on: CL01\nevidence: work/logs/a.log\n"
               "paper's answer: footnote 12 (p. 9) says the weights are fixed at 1990\n\n"
               "### C2. Curly apostrophe\nbears on: CL01\nevidence: work/logs/b.log\n"
               "paper\u2019s answer: none found (sections 3 and 5 read)\n\n"
               "### C3. Unanswered\nbears on: CL02\nevidence: work/logs/c.log\n\nBody.\n")
        cm = ("# Chain Map\n\n## Causal chain\n1. Z -> D -> Y.\n\n## Joint-by-joint alignment\n"
              "| J1 | 1 -> 2 | split | tested | diverges | log |\n\n## Findings\n\n"
              "### CH1. Split margin\nbears on: CL01\nevidence: work/logs/sa.log\n\n"
              "## Joined-up chain assessment\nThe paper's answer on p. 7 does not close the seam (tested).\n")
        (self.root / "review/code-and-data-REPORT.md").write_text(rep)
        (self.root / "analysis/claims/chain-map.md").write_text(cm)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        p = self.packet()
        self.assertIn("  - paper's answer: footnote 12 (p. 9) says the weights are fixed at 1990", p)
        self.assertIn("  - paper\u2019s answer: none found (sections 3 and 5 read)", p)
        self.assertEqual(p.count("none was recorded"), 2, p)       # C3 and the chain finding
        self.assertIn("none was recorded", p.split("CH1. Split margin")[1].split("###")[0])
        c3 = p.split("C3. Unanswered")[1].split("\n\n")[0]
        self.assertIn("  - paper's answer: (no `paper's answer:` line under this finding: none was recorded)", c3)
        # the same in a split packet, for owned and unassigned findings alike
        code, out = run(self.root, "--rows", "CL02")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.packet("CL02").count("none was recorded"), 2)
        (self.root / "analysis/claims/chain-map.md").write_text(cm.replace(
            "evidence: work/logs/sa.log\n", "evidence: work/logs/sa.log\npaper's answer: p. 7 explains the split\n"))
        self.assertEqual(run(self.root)[0], 0)
        self.assertIn("  - paper's answer: p. 7 explains the split", self.packet())
        self.assertEqual(self.packet().count("none was recorded"), 1)

    # ---- where the packet is written ------------------------------------------
    def test_split_groups_write_separate_packets_and_never_the_unsplit_one(self):
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("wrote work/challenge/evidence-under-test.md:", out)
        whole = self.packet()
        code, out = run(self.root, "--rows", "CL01")
        self.assertEqual(code, 0, out)
        self.assertIn("wrote work/challenge/evidence-under-test-CL01.md:", out)
        code, out = run(self.root, "--rows", "CL02")
        self.assertIn("wrote work/challenge/evidence-under-test-CL02.md:", out)
        self.assertEqual(self.packet(), whole)                       # untouched by the split runs
        self.assertIn("A claim, with a comma", self.packet("CL01"))
        self.assertNotIn("over two lines", self.packet("CL01"))
        self.assertIn("over two lines", self.packet("CL02"))
        # the name follows ledger order, whatever order the ids are given in
        code, out = run(self.root, "--rows", "CL02, CL01")
        self.assertIn("wrote work/challenge/evidence-under-test-CL01_CL02.md:", out)

    def test_out_is_honoured_with_or_without_rows(self):
        code, out = run(self.root, "--rows", "CL02", "--out", "work/challenge/group-b.md")
        self.assertEqual(code, 0, out)
        self.assertIn("wrote work/challenge/group-b.md:", out)
        self.assertTrue((self.root / "work/challenge/group-b.md").is_file())
        self.assertFalse((self.root / "work/challenge/evidence-under-test-CL02.md").exists())
        code, out = run(self.root, "--out", "packets/all.md")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / "packets/all.md").is_file())

    def test_long_or_awkward_row_lists_get_a_short_distinct_name(self):
        ids = [f"CL{i:02d}" for i in range(1, 31)]
        ledger = "claim_id,claim,page,centrality,holds\n" + "".join(f"{c},Claim,1,supporting,holds\n" for c in ids)
        ledger += '"T 1/a",Odd id,1,supporting,holds\n'
        (self.root / "analysis/claims/claim-ledger.csv").write_text(ledger)
        names = []
        for rows in (ids[:20], ids[:19] + [ids[20]], ["T 1/a"]):
            code, out = run(self.root, "--rows", ",".join(rows))
            self.assertEqual(code, 0, out)
            name = out.split("wrote ")[1].split(":")[0]
            self.assertTrue((self.root / name).is_file(), name)
            self.assertRegex(name, r"^work/challenge/evidence-under-test-[A-Za-z0-9._-]+\.md$")
            self.assertLess(len(Path(name).name), 80)
            names.append(name)
        self.assertEqual(len(set(names)), 3, names)
        self.assertIn("CL01_to_CL20_20rows_", names[0])
        self.assertIn("CL01_to_CL21_20rows_", names[1])

    def test_investigate_report_included_and_version_gated(self):
        # Pre-0.10 jobs without investigate-REPORT.md do not print a spurious (missing)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertNotIn("investigate-REPORT.md", self.packet())
        # Suite version >= 0.10 marks a missing investigate-REPORT.md visible
        (self.root / "00_INTAKE.md").write_text("# Intake\nSuite version: 0.10.1\n")
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("review/investigate-REPORT.md\n\n(missing)", self.packet())
        # Present investigate-REPORT.md enters full packets, --rows, and --findings
        inv = ("# Investigate Report\n\n## Status\nCOMPLETE\n\n## Findings\n\n"
               "### INV1. Out-of-domain units in controls\nbears on: CL01\n"
               "evidence: V1; work/logs/inv_domain.log\npaper's answer: none found\n\nBody.\n")
        (self.root / "review/investigate-REPORT.md").write_text(inv)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("review/investigate-REPORT.md:8 — INV1. Out-of-domain units in controls", self.packet())
        code, out = run(self.root, "--findings", "INV1")
        self.assertEqual(code, 0, out)
        p = self.packet("INV1")
        self.assertIn("INV1. Out-of-domain units in controls", p)
        self.assertIn("| V1 |", p)
        self.assertIn("A claim, with a comma", p)


if __name__ == "__main__":
    unittest.main()
