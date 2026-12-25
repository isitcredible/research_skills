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

MOVED = "matters: 0.03; movement: -0.06 [-0.08, -0.04]; case: moved"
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
        self.assertIn("P1 (b=2.25, SE=1.23, p=0.067; case: not tested)", p)
        self.assertIn("P2 (b=1.82, SE=1.09, p=0.096; case: not tested)", p)
        self.assertIn("CI [-1.64,3.8] covers b0=2.66 — the overlap shows nothing in either direction: "
                      "judge the movement on the paired difference, with its own interval", p)
        # a stack that lost significance beside significant parents is no flag: the
        # movement of each is what is read, and none is recorded here
        self.assertNotIn("stacked-only null", p)
        self.assertNotIn("only the stack moved", p)
        self.assertIn("wide CI (2331 =", p)
        # no row records a `case:`, so nothing is counted from its p-value
        self.assertIn("| perturbation_group | total (m) | stable | moved towards or across zero | "
                      "moved away from zero | cannot separate | movement not tested |", p)
        self.assertIn("| ess_stack | 3 | 0 | 0 | 0 | 0 | 3 |", p)
        # every test row is listed with its case, grouped or not: P1 and P2 belong to no group
        self.assertIn("| id | family | variant_class | row_role | causal_timing | perturbation_group | result | "
                      "matters | movement | case | stacked_from parents | flags |", p)
        self.assertIn("| P1 | F1 | single_change | verdict-bearing | pre_treatment | — | "
                      "b=2.25, SE=1.23, p=0.067 | — | — | not tested |", p)
        self.assertIn("| INF1 | F1 | inference | verdict-bearing | na | — | b=-294.5, SE=594.6, p=0.62 | — | — | — |", p)
        for word in ("weakened", "surviving", "strengthened"):
            self.assertNotIn(word, p)

    # ---- perturbation groups: counted by the recorded case, never by p ---------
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

    def test_group_rows_are_counted_by_recorded_case_not_by_significance(self):
        p = self.group_packet([
            ("V1", 0.09, 0.055, "", "matters: 0.03; movement: 0.00 [-0.01, 0.01]; case: stable"),   # insignificant, unmoved
            ("V2", 0.03, 0.003, "", "matters: 0.03; movement: -0.06 [-0.08, -0.04]; case: moved towards zero"),
            ("V3", -0.05, 0.01, "", "matters: 0.03; movement: -0.14 [-0.2, -0.1]; Case: Moved Across Zero."),
            ("V4", 0.20, 0.01, "", "matters: 0.03, movement: 0.11 [0.05, 0.17]; CASE : moved away from zero"),
            ("V5", 0.08, 0.40, "", "matters: 0.03; movement: -0.01 [-0.02, 0.00] case: stable (SE doubled)"),
            ("V6", 0.05, 0.40, "", "**matters:** 0.03; movement: -0.04 [-0.2, 0.1]; **case:** cannot separate"),
            ("V7", 0.02, 0.60, "", "matters: 0.03"),
            ("V8", 0.02, 0.60, "", "a special case: stable weights are used"),
        ])
        self.assertIn("| g1 | 8 | 2 | 2 | 1 | 1 | 2 |", p)
        line = next(l for l in p.splitlines() if l.startswith("- g1: "))
        self.assertIn("stable: V1 (b=0.09, SE=0.03, p=0.055), V5 (b=0.08, SE=0.03, p=0.4)", line)
        self.assertIn("moved towards or across zero: V2 (b=0.03, SE=0.03, p=0.003), V3 (", line)
        self.assertIn("movement not tested: V7 (b=0.02, SE=0.03, p=0.6), V8 (", line)
        self.assertNotIn("could not be read", p)
        self.assertNotIn("case recorded without", p)

    def test_a_case_without_its_record_counts_as_not_tested_and_is_named(self):
        p = self.group_packet([
            ("V1", 0.09, 0.05, "", "case: stable"),
            ("V2", 0.09, 0.05, "", "movement: 0.00 [-0.01, 0.01]; case: stable"),
            ("V3", 0.09, 0.05, "", "matters: 0.03; case: moved towards zero"),
            ("V4", 0.09, 0.05, "", "matters: ; movement: 0.00 [-0.01, 0.01]; case: stable"),
            ("V5", 0.09, 0.05, "", "matters: 0.03; movement:; case: stable"),
            ("V6", 0.09, 0.05, "", "matters: <the size of movement that would matter to the claim>; "
                                   "movement: <estimate> [<low>, <high>]; case: stable"),
            ("V7", 0.09, 0.05, "", "matters: 0.03; movement: <0.01 [-0.01, 0.01]; case: stable"),
            ("V8", 0.09, 0.05, "", "matters: 0.03"),                  # no case yet: nothing to name
        ])
        self.assertIn("| g1 | 8 | 1 | 0 | 0 | 0 | 7 |", p)
        self.assertIn("Counted as movement not tested: case recorded without `matters:` or `movement:`: "
                      "V1, V2, V3, V4, V5, V6.\n", p)

    def test_a_larger_standard_error_is_not_a_case(self):
        # A wide interval does not say whether the estimate moved: the case is
        # read from the interval of the movement, and "precision loss" is none.
        p = self.group_packet([
            ("V1", 0.08, 0.40, "", "matters: 0.03; movement: -0.01 [-0.02, 0.00]; case: precision loss"),
            ("V2", 0.08, 0.40, "", "matters: 0.03; movement: -0.01 [-0.02, 0.00]; case: stable"),
        ])
        self.assertNotIn("precision loss |", p)
        self.assertIn("| g1 | 2 | 1 | 0 | 0 | 0 | 1 |", p)
        self.assertIn("V1: `case: precision loss` is not one of the cases", p)

    def test_every_test_row_shows_its_case_grouped_or_not(self):
        # A row in no perturbation group is counted in no table, so the list
        # of rows says whether its movement was tested; a significant p does not.
        man = self.CASE_HEAD
        res = "spec_id,artifact,estimate,std_error,p_value,published_estimate,estimand_id,scale_unit\nB1,b.log,0.09,0.02,0.001,,,\n"
        rows = (("U1", "verdict-bearing", "single_change", 0.045, ""),                    # halved, still significant
                ("U2", "verdict-bearing", "subsample", 0.045,
                 "matters: 0.03; movement: -0.045 [-0.07, -0.02]; case: moved towards zero"),
                ("U3", "rebuttal", "external_data", 0.09, "matters: 0.03; case: stable"),
                ("U4", "verdict-bearing", "single_change", 0.09, "case: weakened"),
                ("U5", "verdict-bearing", "correction", 0.05, ""))
        for rid, role, vc, est, notes in rows:
            man += f'{rid},F1,h,s,{rid}.log,NA,done,clean,{role},,,,{vc},,pre_treatment,,"{notes}"\n'
            res += f"{rid},{rid}.log,{est},0.015,0.003,,,\n"
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        (self.root / "analysis/code-and-data/results.csv").write_text(res)
        self.assertEqual(run(self.root)[0], 0)
        p = self.packet()
        listed = p.split("### 3b. Sensitivity discipline and perturbation groups")[1].splitlines()
        cell = {l.split("|")[1].strip(): l.split("|")[10].strip() for l in listed if l.startswith("| U")}
        self.assertEqual(cell, {"U1": "not tested", "U2": "moved towards or across zero",
                                "U3": "not tested", "U4": "not tested"})          # a correction is not a test row
        note = next(l for l in p.splitlines() if l.startswith("Shown as not tested because"))
        self.assertIn("U3: case recorded without `matters:` or `movement:`", note)
        self.assertIn("U4: `case: weakened` is not one of the cases", note)
        self.assertNotIn("U1", note)                                             # nothing recorded yet
        self.assertNotIn("#### Perturbation groups", p)

    def test_measurements_are_counted_in_columns_of_their_own(self):
        change = "matters: a change of sign; change: 0.1 to {}; case: claim {}"
        rows = [("V1", 0.10, "", "", change.format(0.11, "unaltered")),
                ("V2", 0.05, "", "", change.format(0.05, "narrowed")),
                ("V3", -0.2, "", "", change.format(-0.2, "reversed")),
                ("V4", -0.2, "", "", "matters: a change of sign; case: claim reversed"),
                ("V5", -0.2, "", "", "change: 0.1 to -0.2; case: claim reversed"),
                ("V6", -0.2, "", "", "matters: a change of sign; change: <from> to <to>; case: claim reversed"),
                ("V7", -0.2, "", "", "matters: x; change: 1 to 2; case: claim unaltered | claim narrowed | claim reversed"),
                ("V8", 0.09, 0.05, "", "matters: 0.03; movement: 0.00 [-0.01, 0.01]; case: stable")]
        p = self.group_packet(rows)
        self.assertIn("| cannot separate | movement not tested | claim unaltered | claim narrowed | claim reversed |", p)
        self.assertIn("| g1 | 8 | 1 | 0 | 0 | 0 | 4 | 1 | 1 | 1 |", p)
        self.assertIn("claim reversed: V3 (b=-0.2, SE=0.03)", next(l for l in p.splitlines() if l.startswith("- g1: ")))
        self.assertIn("case recorded without `matters:` or `change:`: V4, V5, V6.\n", p)
        self.assertIn("V7: ", next(l for l in p.splitlines() if "could not be read" in l))
        # no column for them where no row is counted there
        self.assertNotIn("| claim reversed |", self.group_packet(rows[3:]))

    def test_bare_moved_takes_its_direction_from_the_estimates(self):
        p = self.group_packet([
            ("V1", 0.03, 0.2, "", MOVED),              # nearer zero than the family baseline
            ("V2", -0.30, 0.2, "", MOVED),             # opposite sign, though larger
            ("V3", 0.15, 0.2, "", MOVED + " (materially)"),
            ("V4", 0.15, 0.2, "0.40", MOVED),          # its own published estimate comes first
            ("V5", "", "", "", MOVED),
        ])
        self.assertIn("| g1 | 5 | 0 | 3 | 1 | 0 | 1 |", p)
        self.assertIn("Counted as not tested because the recorded case could not be read: V5: `case: moved` "
                      "gives no direction", p)

    def test_bare_moved_without_a_comparable_baseline_is_not_guessed(self):
        p = self.group_packet([("V1", 0.03, 0.2, "", MOVED)],
                              baseline="B1,b.log,0.09,0.04,0.02,,E1,\nB2,b2.log,9,4,0.02,,E2,\n")
        self.assertIn("| g1 | 1 | 0 | 1 | 0 | 0 | 0 |", p)      # V1 names no estimand: B1 is comparable
        res = self.root / "analysis/code-and-data/results.csv"
        res.write_text(res.read_text().replace("V1,V1.log,0.03,0.03,0.2,,,", "V1,V1.log,0.03,0.03,0.2,,E9,"))
        self.assertEqual(run(self.root)[0], 0)
        self.assertIn("| g1 | 1 | 0 | 0 | 0 | 0 | 1 |", self.packet())

    def test_unreadable_cases_count_as_not_tested_and_are_named(self):
        p = self.group_packet([
            ("V1", 0.03, 0.2, "", "case: stable | moved towards zero | moved across zero | cannot separate"),
            ("V2", 0.03, 0.2, "", "case: weakened"),
            ("V3", 0.03, 0.2, "", "case: stable; case: moved away from zero"),
            ("V4", 0.03, 0.2, "", "case:"),
        ])
        self.assertIn("| g1 | 4 | 0 | 0 | 0 | 0 | 4 |", p)
        note = next(l for l in p.splitlines() if l.startswith("Counted as not tested"))
        self.assertIn("V1: ", note); self.assertIn("names more than one case", note)
        self.assertIn("V2: `case: weakened` is not one of the cases", note)
        self.assertIn("V3: ", note)
        self.assertNotIn("V4", note)                                 # nothing recorded yet

    def test_superseded_and_withdrawn_rows_are_named_and_not_counted(self):
        notes = "matters: 0.03; movement: -0.06 [-0.08, -0.04]; case: "
        self.group_packet([("V1", 0.09, 0.05, "", "matters: 0.03; movement: 0.00 [-0.01, 0.01]; case: stable"),
                           ("V2", 0.03, 0.01, "", notes + "moved towards zero"),
                           ("V3", 0.03, 0.01, "", notes + "weakened"), ("V4", 0.03, 0.01, "", "")])
        man = self.root / "analysis/code-and-data/battery-manifest.csv"
        man.write_text(man.read_text().replace("V2.log,NA,done", "V2.log,NA,superseded")
                       .replace("V3.log,NA,done", "V3.log,NA,withdrawn"))
        self.assertEqual(run(self.root)[0], 0)
        p = self.packet()
        self.assertIn("| g1 | 2 | 1 | 0 | 0 | 0 | 1 |\n\nLeft out of these counts because the manifest marks "
                      "them superseded or withdrawn: V2 (g1; superseded), V3 (g1; withdrawn).\n", p)
        line = next(l for l in p.splitlines() if l.startswith("- g1: "))
        self.assertNotIn("V2", line); self.assertNotIn("V3", line)
        self.assertNotIn("could not be read", p)
        # a group with nothing left keeps its row, at zero
        man.write_text(man.read_text().replace(",NA,done,clean,verdict-bearing,,,,single_change",
                                               ",NA,superseded,clean,verdict-bearing,,,,single_change"))
        self.assertEqual(run(self.root)[0], 0)
        self.assertIn("| g1 | 0 | 0 | 0 | 0 | 0 | 0 |", self.packet())
        self.assertIn("- g1: no row counted", self.packet())

    def test_the_role_and_the_figures_behind_each_case_are_printed(self):
        # The challenge cannot check a `rebuttal` label or a recorded case it cannot see.
        man = self.CASE_HEAD
        res = "spec_id,artifact,estimate,std_error,p_value,published_estimate,estimand_id,scale_unit\nB1,b.log,1.0,0.4,0.01,,,\n"
        rows = (("U1", "rebuttal", "single_change", "matters: 0.5 (half the estimate); movement: -0.7 [-0.9, -0.5]; "
                                                    "case: moved towards zero"),
                ("U2", "verdict-bearing", "external_data", "matters: a change of sign; change: 0.1 to 0.2; "
                                                           "case: claim unaltered"),
                ("U3", "verdict-bearing", "subsample", ""))
        for rid, role, vc, notes in rows:
            man += f'{rid},F1,h,s,{rid}.log,NA,done,clean,{role},,,,{vc},,pre_treatment,,"{notes}"\n'
            res += f"{rid},{rid}.log,0.3,0.4,0.45,,,\n"
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        (self.root / "analysis/code-and-data/results.csv").write_text(res)
        self.assertEqual(run(self.root)[0], 0)
        p = self.packet()
        self.assertIn("| U1 | F1 | single_change | rebuttal | pre_treatment | — | b=0.3, SE=0.4, p=0.45 | "
                      "0.5 (half the estimate) | -0.7 [-0.9, -0.5] | moved towards or across zero |", p)
        self.assertIn("| U2 | F1 | external_data | verdict-bearing | pre_treatment | — | b=0.3, SE=0.4, p=0.45 | "
                      "a change of sign | change: 0.1 to 0.2 | claim unaltered |", p)
        self.assertIn("| U3 | F1 | subsample | verdict-bearing | pre_treatment | — | b=0.3, SE=0.4, p=0.45 | "
                      "— | — | not tested |", p)
        self.assertIn("a `rebuttal` row bears on no grade", p)

    def test_a_case_its_own_interval_contradicts_counts_as_not_tested_and_is_named(self):
        p = self.group_packet([
            ("V1", 0.09, 0.05, "", "matters: 0.2; movement: -0.7 [-1.4, 0.0]; case: stable"),          # reaches -0.2
            ("V2", 0.09, 0.05, "", "matters: 0.2; movement: -0.7 [-1.4, 0.0]; case: moved towards zero"),  # includes zero
            ("V3", 0.09, 0.05, "", "matters: 0.2; movement: -0.1 [-0.15, -0.05]; case: moved towards zero"),  # immaterial
            ("V4", 0.09, 0.05, "", "matters: 0.2; movement: -0.1 [-0.15, -0.05]; case: cannot separate"),    # is stable
            ("V5", 0.09, 0.05, "", "matters: 0.2; movement: -0.7 [-0.9, -0.5]; case: cannot separate"),      # is moved
            ("V6", 0.09, 0.05, "", "matters: a change of sign; movement: -0.7 [-1.4, 0.2]; case: moved towards zero"),
            # consistent records, and records whose `matters:` is no plain number, stand as written
            ("V7", 0.09, 0.05, "", "matters: 0.2; movement: -0.1 [-0.15, -0.05]; case: stable"),
            ("V8", 0.09, 0.05, "", "matters: 0.2; movement: -0.7 [-0.9, -0.5]; case: moved towards zero"),
            ("V9", 0.09, 0.05, "", "matters: 0.2; movement: -0.15 [-0.4, -0.05]; case: cannot separate"),
            ("V10", 0.09, 0.05, "", "matters: a change of sign; movement: -0.7 [-0.9, -0.5]; case: stable"),
            ("V11", 0.09, 0.05, "", "matters: 50 per cent of the estimate; movement: -0.7 [-0.9, -0.5]; case: stable"),
            # a sign on `matters:` says that only that direction matters
            ("V12", 0.09, 0.05, "", "matters: -0.2; movement: 0.3 [0.1, 0.5]; case: stable"),
            ("V13", 0.09, 0.05, "", "matters: 0.2; movement: 0.3 [0.1, 0.5]; case: stable"),
        ])
        self.assertIn("| g1 | 13 | 4 | 1 | 0 | 1 | 7 |", p)
        note = next(l for l in p.splitlines() if l.startswith("Counted as not tested because"))
        self.assertIn("V1: the record contradicts itself: `stable` is recorded, and the interval [-1.4, 0] "
                      "reaches a movement that would matter (0.2)", note)
        self.assertIn("V2: the record contradicts itself: a movement is recorded, and its interval [-1.4, 0] "
                      "includes zero", note)
        self.assertIn("V3: the record contradicts itself: a movement is recorded, and the estimated movement "
                      "-0.1 would not matter (0.2)", note)
        self.assertIn("V4: the record contradicts itself: `cannot separate` is recorded, and the interval "
                      "[-0.15, -0.05] excludes every movement that would matter (0.2): the case is stable", note)
        self.assertIn("V5: the record contradicts itself: `cannot separate` is recorded, and the interval "
                      "[-0.9, -0.5] excludes zero around a movement that would matter (0.2): the case is moved", note)
        self.assertIn("V6: the record contradicts itself: a movement is recorded, and its interval [-1.4, 0.2] "
                      "includes zero", note)
        self.assertIn("V13: the record contradicts itself: `stable` is recorded", note)
        for rid in ("V7:", "V8:", "V9:", "V10:", "V11:", "V12:"):
            self.assertNotIn(rid, note)

    def test_a_stable_row_that_lost_the_effect_is_flagged(self):
        # Baseline 1.0 (SE 0.4): the half-width of its interval is 0.784. A recorded `stable` is
        # flagged where more than a quarter is gone and less than that half-width remains, and
        # not for a wider interval alone.
        stable = "matters: a change of sign; movement: {} [{}, {}]; case: stable"
        man = self.CASE_HEAD
        res = "spec_id,artifact,estimate,std_error,p_value,published_estimate,estimand_id,scale_unit\nB1,b.log,1.0,0.4,0.01,,,\n"
        rows = (("U1", 0.3, 0.4, stable.format(-0.7, -0.9, -0.5)),          # most of the effect gone
                ("U2", 0.9, 0.6, stable.format(-0.1, -0.15, -0.05)),        # barely moved; only the interval widened
                ("U3", 0.3, 0.4, "matters: 0.5; movement: -0.7 [-0.9, -0.5]; case: moved towards zero"),
                ("U4", 0.77, 0.4, stable.format(-0.23, -0.3, -0.16)),       # under 0.784, but less than a quarter gone
                ("U5", 0.6, 0.4, "matters: +0.5; movement: -0.4 [-0.45, -0.35]; case: stable"))   # only a rise matters
        for rid, est, se, notes in rows:
            man += f'{rid},F1,h,s,{rid}.log,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,,"{notes}"\n'
            res += f"{rid},{rid}.log,{est},{se},0.4,,,\n"
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        (self.root / "analysis/code-and-data/results.csv").write_text(res)
        self.assertEqual(run(self.root)[0], 0)
        flagged = {l.split("|")[1].strip() for l in self.packet().splitlines()
                   if l.startswith("| U") and "the effect is lost" in l}
        self.assertEqual(flagged, {"U1"})
        self.assertIn("recorded stable, but the effect is lost: more than a quarter of the baseline (b0=1) is "
                      "gone, and what remains (b=0.3) is smaller than the half-width of the baseline's interval "
                      "(0.784). The case is `cannot separate`, unless the claim does not need the estimate to "
                      "differ from zero", self.packet())

    def test_cannot_separate_is_the_case_of_a_lost_effect_however_narrow_the_interval(self):
        # Baseline 2.2 (SE 1.0), `matters:` the default half. The interval of each movement
        # excludes 1.1, so the figures alone would give `stable`.
        gone, kept = "matters: 1.1; movement: -0.8 [-1.0, -0.6]; case: {}", "matters: 1.1; movement: -0.5 [-0.8, -0.2]; case: {}"
        p = self.group_packet([("V1", 1.4, 0.16, "", gone.format("cannot separate")),     # 36 per cent gone, 1.4 left
                               ("V2", 1.4, 0.16, "", gone.format("stable")),
                               ("V3", 1.4, 0.16, "", gone.format("moved towards zero")),
                               ("V4", 1.7, 0.09, "", kept.format("cannot separate")),     # 23 per cent gone
                               ("V5", 1.7, 0.09, "", kept.format("stable"))],
                              baseline="B1,b.log,2.2,1.0,0.03,,,\n")
        self.assertIn("| g1 | 5 | 2 | 0 | 0 | 1 | 2 |", p)
        self.assertIn("cannot separate: V1 (", p)
        note = next(l for l in p.splitlines() if l.startswith("Counted as not tested because"))
        self.assertNotIn("V1:", note)
        self.assertIn("V3: the record contradicts itself: a movement is recorded, and the estimated movement "
                      "-0.8 would not matter (1.1)", note)
        self.assertIn("V4: the record contradicts itself: `cannot separate` is recorded, and the interval "
                      "[-0.8, -0.2] excludes every movement that would matter (1.1): the case is stable, since the "
                      "row's and the baseline's estimates in results.csv do not show a lost effect", note)
        # The baseline's own interval, where its results row records one, is read before 1.96
        # standard errors: with [0.4, 5.6] on 3.0 the half-width is 2.6, and a remainder of 2.1 is lost.
        man = self.CASE_HEAD + ('V1,F1,h,s,V1.log,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,,'
                                '"matters: 1.5; movement: -0.9 [-1.0, -0.8]; case: cannot separate"\n')
        (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man)
        for ends, case in ((",", "not tested"), ("0.4,5.6", "cannot separate")):
            (self.root / "analysis/code-and-data/results.csv").write_text(
                "spec_id,artifact,estimate,std_error,p_value,ci_low,ci_high\n"
                f"B1,b.log,3.0,1.0,0.003,{ends}\nV1,V1.log,2.1,1.0,0.04,,\n")
            self.assertEqual(run(self.root)[0], 0)
            self.assertIn(f"| 1.5 | -0.9 [-1.0, -0.8] | {case} |", self.packet(), ends)

    def test_a_stack_is_flagged_by_recorded_cases_never_by_p_values(self):
        man = (self.CASE_HEAD
               + 'P1,F1,h,s,P1.log,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,,'
                 '"matters: 0.5; movement: -0.1 [-0.2, 0.0]; case: stable"\n'
               + 'P2,F1,h,s,P2.log,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,,"{p2}"\n'
               + 'ST,F1,h,s,ST.log,NA,done,clean,verdict-bearing,,,,stacked,P1;P2,pre_treatment,,"{st}"\n')
        res = ("spec_id,artifact,estimate,std_error,p_value,published_estimate,estimand_id,scale_unit\n"
               "B1,b.log,1.0,0.2,0.001,,,\nP1,P1.log,0.9,0.2,0.001,,,\nP2,P2.log,0.9,0.2,0.001,,,\n"
               "ST,ST.log,0.3,0.2,0.13,,,\n")
        stable, moved = ("matters: 0.5; movement: -0.1 [-0.2, 0.0]; case: stable",
                         "matters: 0.5; movement: -0.7 [-0.9, -0.5]; case: moved towards zero")
        for p2, st, flag in ((stable, moved, True), (moved, moved, False), ("", moved, False),
                             (stable, "", False), (stable, stable, False)):
            (self.root / "analysis/code-and-data/battery-manifest.csv").write_text(man.format(p2=p2, st=st))
            (self.root / "analysis/code-and-data/results.csv").write_text(res)
            self.assertEqual(run(self.root)[0], 0)
            p = self.packet()
            self.assertEqual("only the stack moved (each parent is recorded stable): no component is enough "
                             "alone; is each one defensible?" in p, flag, (p2, st))
            self.assertNotIn("joint sensitivity", p)
        self.assertIn("P1 (b=0.9, SE=0.2, p=0.001; case: stable)", p)

    def test_no_left_out_line_when_every_row_counts(self):
        self.assertNotIn("Left out of these counts", self.group_packet([("V1", 0.09, 0.05, "", "case: stable")]))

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

    def test_movement_parser_and_asymmetric_effect_lost_regressions(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import build_challenge_packet as bcp
        # "95% CI" and "95 per cent CI" must parse est=None (never 95 or 9),
        # accepting valid intervals and rejecting intervals that fall short of matters:
        self.assertEqual(bcp.read_figures("matters: 0.05; movement: 95% CI [-0.8, -0.5]")[2], None)
        self.assertEqual(bcp.read_figures("matters: 0.05; movement: 95 per cent CI [-0.8, -0.5]")[2], None)
        self.assertEqual(bcp.read_case("matters: 0.05; movement: 95% CI [-0.8, -0.5]; case: moved towards zero")[0], "towards")
        self.assertEqual(bcp.read_case("matters: 0.05; movement: 95 per cent CI [-0.8, -0.5]; case: moved towards zero")[0], "towards")
        word, why, _ = bcp.read_case("matters: 0.05; movement: 95% CI [-0.02, -0.01]; case: moved towards zero")
        self.assertEqual(word, "untested")
        self.assertIn("does not reach what would matter", why)
        # Estimate outside its own interval contradicts itself
        word2, why2, _ = bcp.read_case("matters: 0.05; movement: 0.10 [-0.02, -0.01]; case: moved towards zero")
        self.assertEqual(word2, "untested")
        self.assertIn("outside its interval", why2)
        # Asymmetric baseline CI: [-0.1, 1.5] includes zero so baseline is not significant (not lost);
        # [0.1, 2.5] excludes zero so dropping from 1.0 to 0.2 IS lost.
        self.assertFalse(bcp.effect_lost("matters: 0.5", 0.2, 1.0, 0.8, ci_low=-0.1, ci_high=1.5))
        self.assertTrue(bcp.effect_lost("matters: 0.5", 0.2, 1.0, 1.2, ci_low=0.1, ci_high=2.5))
        # Leave-one-out / measurement change: checks against matters:
        word3, why3, missing3 = bcp.read_case("matters: 0.5; change: 1.0 to 0.1; case: claim narrowed")
        self.assertEqual((word3, why3, missing3), ("narrowed", "", ()))
        word4, why4, _ = bcp.read_case("matters: 0.5; change: 1.0 to 0.1; case: claim unaltered")
        self.assertEqual(word4, "untested")
        self.assertIn("reaches what would matter", why4)
        # Exact boundary float precision (0.3 - 0.1 = 0.19999999999999998 in IEEE-754)
        word5, why5, _ = bcp.read_case("matters: 0.2; change: 0.3 to 0.1; case: claim unaltered")
        self.assertEqual(word5, "untested")
        self.assertIn("reaches what would matter", why5)
        self.assertEqual(bcp.read_case("matters: 0.5; change: 1.0 to 0.8; case: claim unaltered")[0], "unaltered")


if __name__ == "__main__":
    unittest.main()
