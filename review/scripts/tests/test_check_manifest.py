#!/usr/bin/env python3
"""Tests for check_manifest.py — the three-stage default layout and the legacy
analysis/fragility/ fallback.

Run: python3 -m unittest discover -s review/scripts/tests
"""
import subprocess
import sys
sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "check_manifest.py"

HEADER = ("id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
          "ledger_item,consumer\n")
MANIFEST = HEADER + "c1,F1,h1,s1,{artifact},NA,done,clean,verdict-bearing,,\n"
RESULTS_OK = "spec_id,artifact,estimate,std_error\nc1,work/out.txt,1.0,0.1\n"
WALK_OK = ("| module | fired | evidence | report |\n|---|---|---|---|\n"
           "| iv-diagnostics | yes | 2SLS | `analysis/code-and-data/iv-diagnostics-REPORT.md` |\n"
           "| rdd-diagnostics | no | no cutoff | `analysis/code-and-data/rdd-diagnostics-REPORT.md` |\n")
ROBUST_OK = ("claim,page,cited_exhibit,outcomes_covered,classification,evidence\n"
             "robust to X,p.1,Table 1,all,SUPPORTED,work/out.txt\n")


def write_completeness(root, walk=WALK_OK, robust=ROBUST_OK, reports=True):
    """Checks 8-9 artifacts: module walk + reports/stubs, robustness-claims ledger."""
    cd = root / "analysis/code-and-data"; cd.mkdir(parents=True, exist_ok=True)
    (cd / "module-walk.md").write_text(walk)
    if reports:
        (cd / "iv-diagnostics-REPORT.md").write_text("# iv report\n")
        (cd / "rdd-diagnostics-REPORT.md").write_text("# stub: no cutoff\n")
    pp = root / "analysis/paper"; pp.mkdir(parents=True, exist_ok=True)
    (pp / "robustness-claims.csv").write_text(robust)


class ManifestLayoutTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write_completeness(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def run_manifest(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), *args],
            capture_output=True, text=True)

    def test_v5_default_layout(self):
        d = self.root / "analysis/code-and-data"
        d.mkdir(parents=True, exist_ok=True)
        (self.root / "work").mkdir()
        (self.root / "work/out.txt").write_text("ok\n")
        (d / "results.csv").write_text("spec_id,artifact,estimate,std_error\n")
        (d / "construction-ledger.md").write_text("# ledger\n")
        # manifest row claims an artifact that is absent -> proves the file
        # at the three-stage path was the one read
        (d / "battery-manifest.csv").write_text(
            MANIFEST.format(artifact="work/missing.txt"))
        proc = self.run_manifest()
        self.assertNotIn("legacy layout", proc.stdout)
        self.assertIn("FAIL c1: artifact 'work/missing.txt' missing or empty",
                      proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_legacy_fragility_fallback(self):
        d = self.root / "analysis/fragility"
        d.mkdir(parents=True, exist_ok=True)
        (self.root / "work").mkdir()
        (self.root / "work/out.txt").write_text("ok\n")
        (d / "results.csv").write_text("spec_id,artifact,estimate,std_error\n")
        (d / "construction-ledger.md").write_text("# ledger\n")
        (d / "battery-manifest.csv").write_text(
            MANIFEST.format(artifact="work/missing.txt"))
        proc = self.run_manifest()
        self.assertIn("NOTE legacy layout: analysis/fragility/", proc.stdout)
        self.assertIn("FAIL c1: artifact 'work/missing.txt' missing or empty",
                      proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_legacy_passes_clean(self):
        d = self.root / "analysis/fragility"
        d.mkdir(parents=True, exist_ok=True)
        (self.root / "work").mkdir()
        (self.root / "work/out.txt").write_text("ok\n")
        (d / "results.csv").write_text(
            "spec_id,artifact,estimate,std_error\nc1,work/out.txt,1.0,0.1\n")
        (d / "construction-ledger.md").write_text("# ledger\n")
        (d / "battery-manifest.csv").write_text(
            MANIFEST.format(artifact="work/out.txt"))
        proc = self.run_manifest()
        self.assertIn("NOTE legacy layout: analysis/fragility/", proc.stdout)
        self.assertIn("PASS", proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_v5_wins_over_legacy(self):
        for sub in ("analysis/code-and-data", "analysis/fragility", "work"):
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        (self.root / "work/out.txt").write_text("ok\n")
        # three-stage manifest present (clean); legacy manifest would FAIL if read
        v5 = self.root / "analysis/code-and-data"
        (v5 / "battery-manifest.csv").write_text(
            MANIFEST.format(artifact="work/out.txt"))
        (v5 / "results.csv").write_text(
            "spec_id,artifact,estimate,std_error\nc1,work/out.txt,1.0,0.1\n")
        (v5 / "construction-ledger.md").write_text("# ledger\n")
        legacy = self.root / "analysis/fragility"
        (legacy / "battery-manifest.csv").write_text(
            MANIFEST.format(artifact="work/missing.txt"))
        proc = self.run_manifest()
        self.assertNotIn("legacy layout", proc.stdout)
        self.assertIn("PASS", proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_explicit_manifest_no_fallback(self):
        d = self.root / "analysis/fragility"
        d.mkdir(parents=True, exist_ok=True)
        (d / "battery-manifest.csv").write_text(
            MANIFEST.format(artifact="work/missing.txt"))
        proc = self.run_manifest("--manifest", "custom/manifest.csv")
        # an explicit path that does not exist errors as missing, never
        # silently reads the legacy twin
        self.assertIn("missing", proc.stdout)
        self.assertNotIn("legacy layout", proc.stdout)
        self.assertEqual(proc.returncode, 1)


class ManifestSchemaTest(unittest.TestCase):
    """Check 0 — schema, enums, empty manifest, missing results."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.d = self.root / "analysis/code-and-data"
        self.d.mkdir(parents=True)
        (self.root / "work").mkdir()
        (self.root / "work/out.txt").write_text("ok\n")
        (self.d / "results.csv").write_text(RESULTS_OK)
        (self.d / "construction-ledger.md").write_text("# ledger\n")
        write_completeness(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def run_manifest(self, manifest, cwd=None):
        (self.d / "battery-manifest.csv").write_text(manifest)
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root)],
            capture_output=True, text=True, cwd=cwd)

    def test_clean_passes(self):
        proc = self.run_manifest(MANIFEST.format(artifact="work/out.txt"))
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_runs_from_elsewhere_with_root(self):
        proc = self.run_manifest(MANIFEST.format(artifact="work/out.txt"),
                                 cwd=tempfile.gettempdir())
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_header_only_fails(self):
        proc = self.run_manifest(HEADER)
        self.assertIn("header but no data rows", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_missing_results_fails(self):
        (self.d / "results.csv").unlink()
        proc = self.run_manifest(MANIFEST.format(artifact="work/out.txt"))
        self.assertIn("FAIL missing", proc.stdout)
        self.assertNotIn("WARN missing", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_bad_enums_fail(self):
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,work/out.txt,NA,finished,robust,main,,\n")
        for col in ("state='finished'", "validity='robust'", "row_role='main'"):
            self.assertIn(col, proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_alias_state_warns(self):
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,work/out.txt,NA,executed,clean,verdict-bearing,,\n")
        self.assertIn("WARN c1: state='executed' is a legacy alias", proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_canonical_upper_states_pass(self):
        rows = "".join(
            f"c{i},F1,h1,s1,NA,NA,{st},clean,rebuttal,,\n"
            for i, st in enumerate(("BLOCKED", "NOT_RUN", "NOT_APPLICABLE")))
        rows += "".join(
            f"d{i},F1,h1,s1,work/out.txt,NA,{st},clean,rebuttal,,\n"
            for i, st in enumerate(("NONREPRODUCED", "PROXY")))
        (self.d / "results.csv").write_text(
            RESULTS_OK + "d0,work/out.txt,1.0,0.1\n")
        proc = self.run_manifest(HEADER + rows)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_nonreproduced_and_proxy_need_artifact(self):
        for st in ("NONREPRODUCED", "PROXY"):
            proc = self.run_manifest(
                HEADER + f"c1,F1,h1,s1,NA,NA,{st},clean,verdict-bearing,,\n")
            self.assertIn(f"state={st.lower()} with no artifact", proc.stdout)
            self.assertEqual(proc.returncode, 1)
            proc = self.run_manifest(
                HEADER + f"c1,F1,h1,s1,work/gone.txt,NA,{st},clean,verdict-bearing,,\n")
            self.assertIn("artifact 'work/gone.txt' missing or empty", proc.stdout)
            self.assertEqual(proc.returncode, 1)

    def test_missing_seed_column_warns_only(self):
        proc = self.run_manifest(
            "id,family,hypothesis,spec,artifact,state,validity,row_role\n"
            "c1,F1,h1,s1,work/out.txt,done,clean,verdict-bearing\n")
        self.assertIn("WARN manifest has no 'seed' column", proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_missing_required_column_fails(self):
        proc = self.run_manifest(
            "id,state,artifact,validity,row_role\n"
            "c1,done,work/out.txt,clean,verdict-bearing\n")
        for c in ("family", "hypothesis", "spec"):
            self.assertIn(f"missing required column '{c}'", proc.stdout)
        self.assertIn("no 'seed' column", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_empty_required_field_fails(self):
        proc = self.run_manifest(
            HEADER + "c1,,h1,,work/out.txt,NA,done,clean,verdict-bearing,,\n")
        self.assertIn("required field 'family' is empty", proc.stdout)
        self.assertIn("required field 'spec' is empty", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_blank_seed_fails_na_passes(self):
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,work/out.txt,,done,clean,verdict-bearing,,\n")
        self.assertIn("'seed' is blank", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_done_with_na_artifact_fails(self):
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,NA,NA,done,clean,verdict-bearing,,\n")
        self.assertIn("state=done with no artifact", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_consumers_list_item_recognised(self):
        (self.d / "construction-ledger.md").write_text(
            "## L1 shared deflator\n  - consumers: F1, F2\n")
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,L1,F1\n")
        # F2 declared under a list marker — must be enforced
        self.assertIn("ledger L1: consumer 'F2' has no manifest row", proc.stdout)
        self.assertNotIn("has no consumers: line", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_consumers_star_marker_covered_passes(self):
        (self.d / "construction-ledger.md").write_text(
            "## L1 shared deflator\n* consumers: F1\n")
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,L1,F1\n")
        self.assertEqual(proc.returncode, 0, proc.stdout)


class CompletenessGateTest(ManifestSchemaTest):
    """Checks 8-9 — missing module reports and unassessed robustness claims FAIL."""
    CLEAN = HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,\n"

    def test_fired_module_without_report_fails(self):
        (self.d / "iv-diagnostics-REPORT.md").unlink()
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("module iv-diagnostics: fired but no report found", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_should_fire_gap_row_fails(self):
        write_completeness(self.root, walk=WALK_OK +
                           "| theory-diagnostics | **SHOULD FIRE** | none | **GAP** |\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("module theory-diagnostics: fired but no report found", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_not_fired_with_reason_on_walk_row_needs_no_stub(self):
        (self.d / "rdd-diagnostics-REPORT.md").unlink()
        write_completeness(self.root, reports=False, walk=WALK_OK.replace(
            "| no cutoff |", "| no running variable or cutoff |"))
        (self.d / "iv-diagnostics-REPORT.md").write_text("# iv report\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertNotIn("rdd-diagnostics", proc.stdout)

    def test_not_fired_without_reason_or_stub_fails(self):
        (self.d / "rdd-diagnostics-REPORT.md").unlink()
        write_completeness(self.root, reports=False, walk=(
            "| module | fired | evidence |\n|---|---|---|\n"
            "| iv-diagnostics | yes | `analysis/code-and-data/iv-diagnostics-REPORT.md` |\n"
            "| rdd-diagnostics | no | |\n"))
        (self.d / "iv-diagnostics-REPORT.md").write_text("# iv report\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("module rdd-diagnostics: not fired, but its walk row gives no reason", proc.stdout)

    def test_not_fired_reason_naming_module_passes(self):
        (self.d / "iv-diagnostics-REPORT.md").unlink()
        (self.d / "rdd-diagnostics-REPORT.md").unlink()
        write_completeness(self.root, reports=False, walk=(
            "| Module | Status | Reason |\n|---|---|---|\n"
            "| iv-diagnostics | not fired | iv-diagnostics does not apply because there is no instrument |\n"))
        proc = self.run_manifest(self.CLEAN)
        self.assertNotIn("iv-diagnostics", proc.stdout)
        # Same even without a table header row
        write_completeness(self.root, reports=False, walk=(
            "| iv-diagnostics | not fired | iv-diagnostics does not apply because there is no instrument |\n"))
        proc2 = self.run_manifest(self.CLEAN)
        self.assertNotIn("iv-diagnostics", proc2.stdout)

    def test_not_fired_blank_reason_with_other_multiword_column_fails(self):
        (self.d / "iv-diagnostics-REPORT.md").unlink()
        (self.d / "rdd-diagnostics-REPORT.md").unlink()
        write_completeness(self.root, reports=False, walk=(
            "| Family | Module | Status | Reason |\n|---|---|---|---|\n"
            "| Main panel regression | iv-diagnostics | not fired | |\n"))
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("module iv-diagnostics: not fired, but its walk row gives no reason", proc.stdout)
        # Condition column before Fired must not satisfy a blank Evidence column
        write_completeness(self.root, reports=False, walk=(
            "| Module | Condition | Fired | Evidence from F1 | Report |\n|---|---|---|---|---|\n"
            "| iv-diagnostics | instrument or 2SLS in any spec | not fired | | |\n"))
        proc2 = self.run_manifest(self.CLEAN)
        self.assertIn("module iv-diagnostics: not fired, but its walk row gives no reason", proc2.stdout)
        # Missing backticked .md path does not count as words of reason
        write_completeness(self.root, reports=False, walk=(
            "| Module | Fired | Evidence |\n|---|---|\n"
            "| iv-diagnostics | not fired | see `analysis/code-and-data/iv-diagnostics-REPORT.md` |\n"))
        proc3 = self.run_manifest(self.CLEAN)
        self.assertIn("module iv-diagnostics: not fired, but its walk row gives no reason", proc3.stdout)

    def test_unassessed_robustness_claim_fails(self):
        write_completeness(self.root, robust=ROBUST_OK + "similar for Y,p.2,Table 2,all,,\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("1 of 2 robustness claims unassessed", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_bad_classification_fails(self):
        write_completeness(self.root, robust=ROBUST_OK + "similar for Y,p.2,Table 2,all,OPEN,x\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("classification outside", proc.stdout)

    def test_fired_module_with_stub_report_fails(self):
        (self.d / "iv-diagnostics-REPORT.md").write_text("# IV\nStatus: NOT_APPLICABLE — no instrument.\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("module iv-diagnostics: fired but its report is a not-applicable stub", proc.stdout)
        self.assertEqual(proc.returncode, 1)
        (self.d / "rdd-diagnostics-REPORT.md").write_text("# RDD\nStatus: NOT_APPLICABLE — no cutoff.\n")
        (self.d / "iv-diagnostics-REPORT.md").write_text("# iv report\n")
        self.assertEqual(self.run_manifest(self.CLEAN).returncode, 0)

    def test_header_only_robustness_warns(self):
        write_completeness(self.root, robust=ROBUST_OK.splitlines()[0] + "\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("WARN analysis/paper/robustness-claims.csv: header only", proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_none_found_scan(self):
        head = ROBUST_OK.splitlines()[0] + "\n"
        write_completeness(self.root, robust=head + "none,NA,NA,NA,NONE_FOUND,searched robust; similar; unchanged; sensitiv\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertNotIn("header only", proc.stdout)
        write_completeness(self.root, robust=head + "none,NA,NA,NA,NONE_FOUND,\n")
        self.assertIn("carry no evidence", self.run_manifest(self.CLEAN).stdout)
        write_completeness(self.root, robust=ROBUST_OK + "none,NA,NA,NA,NONE_FOUND,searched robust\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("NONE_FOUND beside 1 other row", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_missing_walk_fails(self):
        (self.d / "module-walk.md").unlink()
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("module-walk.md missing", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_blocked_variant_row_does_not_require_patch_or_moments(self):
        hdr = HEADER.rstrip("\n") + ",variant_of,patch,moments\n"
        rows = (
            "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,,,\n"
            "c2,F1,h1,s2,NA,NA,BLOCKED,clean,rebuttal,,,c1,NA,NA\n"
        )
        proc = self.run_manifest(hdr + rows)
        self.assertEqual(proc.returncode, 0, proc.stdout)


A_HDR = ("id,assumption,kind,grounding,conclusions,relaxation,artifact,effect,"
         "warrant,warrant_source,ruling,note\n")
A_OK = (A_HDR +
        "A1,sigma<1,structural,eq 1 p.9,CL16,sigma=1.5,work/out.txt,SIGN_FLIP,"
        "CONTESTED,lit survey p.3,WHIMSICAL,\n"
        "A2,closed economy,closure,eq 4,CL01,open,work/out.txt,IMMATERIAL,"
        "UNANCHORED,,INERT,\n"
        "A3,no learning,exclusion,eqs 1-4,CL02,,NA,UNTESTED,UNANCHORED,,UNRESOLVED,\n")
WHIMSY_ROW = ("| whimsical-assumptions-diagnostics | yes | model | "
              "`analysis/code-and-data/whimsical-assumptions-diagnostics-REPORT.md` |\n")


class AssumptionLedgerTest(ManifestSchemaTest):
    """Check 10 — the whimsical-assumptions ledger."""
    CLEAN = HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,\n"

    def fire(self, ledger=None):
        write_completeness(self.root, walk=WALK_OK + WHIMSY_ROW)
        (self.d / "whimsical-assumptions-diagnostics-REPORT.md").write_text("# report\n")
        if ledger is not None:
            (self.d / "assumption-ledger.csv").write_text(ledger)

    def test_clean_ledger_passes(self):
        self.fire(A_OK)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_fired_without_ledger_fails(self):
        self.fire()
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("assumption-ledger.csv missing", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_not_fired_no_ledger_passes(self):
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_effect_without_artifact_fails(self):
        self.fire(A_OK.replace("work/out.txt,SIGN_FLIP", "NA,SIGN_FLIP"))
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("effect SIGN_FLIP needs artifact path(s)", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_multiple_artifacts_and_prose(self):
        self.fire(A_OK.replace("work/out.txt,SIGN_FLIP", "work/out.txt; work/out.txt,SIGN_FLIP"))
        self.assertEqual(self.run_manifest(self.CLEAN).returncode, 0)
        self.fire(A_OK.replace("work/out.txt,SIGN_FLIP", "run.sh -> work/out.txt,SIGN_FLIP"))
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("needs artifact path(s)", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_whimsical_needs_both_legs(self):
        self.fire(A_OK.replace("SIGN_FLIP,CONTESTED,lit survey p.3,WHIMSICAL",
                               "IMMATERIAL,SUPPORTED,lit survey p.3,WHIMSICAL"))
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("not shown critical", proc.stdout)
        self.assertIn("not shown unwarranted", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_graded_warrant_needs_source(self):
        self.fire(A_OK.replace("CONTESTED,lit survey p.3", "CONTRADICTED,"))
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("warrant CONTRADICTED needs a warrant_source", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_fragile_needs_threshold_and_unwarranted(self):
        rows = (A_HDR +
                "A1,x,bridge,p.1,CL1,,work/out.txt,THRESHOLD,CONTRADICTED,p.2,FRAGILE,flips at 0.79\n"
                "A2,y,bridge,p.1,CL1,,work/out.txt,MATERIAL,SUPPORTED,p.2,FRAGILE,\n")
        self.fire(rows)
        proc = self.run_manifest(self.CLEAN)
        self.assertNotIn("A1:", proc.stdout)
        self.assertIn("A2: FRAGILE with effect MATERIAL", proc.stdout)
        self.assertIn("A2: FRAGILE with warrant SUPPORTED", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_consumed_and_discarded_need_routing(self):
        rows = (A_HDR +
                "A1,x,closure,eq 1,CL1,,work/out.txt,NO_COUNTERPART,CONVENIENCE,p.2,"
                "CONSUMED,routed to: theory-diagnostics TH-1\n"
                "A2,y,stated,p.3,CL2,,NA,UNTESTED,UNANCHORED,,DISCARDED,value dispute\n")
        self.fire(rows)
        proc = self.run_manifest(self.CLEAN)
        self.assertNotIn("A1:", proc.stdout)
        self.assertIn("A2: DISCARDED without 'routed to", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_bad_enum_and_empty_grounding_fail(self):
        self.fire(A_OK.replace("structural", "vibes").replace("eq 4,", ","))
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("kind='vibes' not in", proc.stdout)
        self.assertIn("A2: empty grounding", proc.stdout)
        self.assertEqual(proc.returncode, 1)


CHAIN_OK = (
    "# Chain Map — Test\n\n"
    "## Status\nCOMPLETE\n\n"
    "## Causal chain\n1. X -> M -> Y (pp. 1–3).\n\n"
    "## Joint-by-joint alignment\n"
    "| J1 | X -> M -> Y | same cohorts | tested | connects | work/out.txt |\n\n"
    "## Joined-up chain assessment\n"
    "The links connect on the same cohorts (tested).\n"
)

LEDGER_NEW = (
    "claim_id,claim,page,centrality,holds,ground,kernel,not_established,"
    "strongest_defence,defence_tested,status,evidence\n"
    "CL01,Real estate was hardly affected,p. 12,supporting,not established,error,"
    "none,Table A2 shows -7.5%,none,no,settled,work/out.txt\n"
    "CL02,Terms of trade rose by at least 2000%,pp. 1 18,headline,narrower,reach,"
    "2417-2904% on sourced premia,fails in edge cases,disclosed assumption,yes,settled,work/out.txt\n"
    "CL03,Bank profits led recovery,p. 20,supporting,holds,none,"
    "stands,none,none,no,settled,work/out.txt\n"
)

SYN_NEW = (
    "# Synthesis — Test (2021)\n"
    "Replication: OPEN · Headline: 0 error (0 not established, 0 narrower) · "
    "1 reach (0 not established, 1 narrower) · 0 hold\n\n"
    "## Claim ledger\n"
    "| Claim (page) | Centrality | Holds | Ground | Kernel | Not established | Strongest defence | Status |\n"
    "|---|---|---|---|---|---|---|---|\n"
    "| Real estate was hardly affected (p. 12; CL01) | supporting | not established | error | none | Table A2 | none | settled |\n"
    "| Terms of trade rose by at least 2000% (pp. 1, 18; CL02) | headline | narrower | reach | 2417-2904% | edge cases | disclosed | settled |\n"
    "| Bank profits led recovery (p. 20; CL03) | supporting | holds | none | stands | none | none | settled |\n"
)


class ClaimLedgerSyncTest(ManifestSchemaTest):
    """Check 11 — claim-ledger.csv schema and three-way sync with SYNTHESIS.md."""
    CLEAN = (
        HEADER.rstrip("\n") + ",variant_class,stacked_from,causal_timing,perturbation_group\n"
        "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,,baseline,,na,\n"
    )

    def write_claims(self, csv_text=LEDGER_NEW, syn_text=SYN_NEW):
        cl = self.root / "analysis/claims"
        cl.mkdir(parents=True, exist_ok=True)
        (cl / "chain-map.md").write_text(CHAIN_OK)
        if csv_text is not None:
            (cl / "claim-ledger.csv").write_text(csv_text)
        if syn_text is not None:
            (self.root / "SYNTHESIS.md").write_text(syn_text)

    def test_valid_three_way_sync_passes(self):
        self.write_claims()
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS — 0 fail(s), 0 warn(s)", proc.stdout)

    def test_csv_vs_synthesis_grade_mismatch_fails(self):
        bad_syn = SYN_NEW.replace(
            "| Bank profits led recovery (p. 20; CL03) | supporting | holds | none |",
            "| Bank profits led recovery (p. 20; CL03) | supporting | narrower | reach |",
        )
        self.write_claims(LEDGER_NEW, bad_syn)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("row 'CL03' holds disagree", proc.stdout)
        self.assertIn("row 'CL03' ground disagrees", proc.stdout)

    def test_header_counts_mismatch_fails(self):
        bad_syn = SYN_NEW.replace("0 hold", "1 hold")
        self.write_claims(LEDGER_NEW, bad_syn)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("headline header counts disagree", proc.stdout)

    def test_centrality_mismatch_between_csv_and_synthesis_fails(self):
        bad_syn = SYN_NEW.replace(
            "| Real estate was hardly affected (p. 12; CL01) | supporting |",
            "| Real estate was hardly affected (p. 12; CL01) | headline |",
        )
        self.write_claims(LEDGER_NEW, bad_syn)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("row 'CL01' centrality disagrees", proc.stdout)

    def test_legacy_all_row_error_reach_header_passes_with_warn(self):
        leg_all_syn = SYN_NEW.replace(
            "Replication: OPEN · Headline: 0 error (0 not established, 0 narrower) · "
            "1 reach (0 not established, 1 narrower) · 0 hold",
            "Replication: OPEN · 1 error (1 not established, 0 narrower) · "
            "1 reach (0 not established, 1 narrower) · 1 hold",
        )
        self.write_claims(LEDGER_NEW, leg_all_syn)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("legacy all-row format without 'Headline:' prefix", proc.stdout)

        bad_leg_all = leg_all_syn.replace("1 hold", "2 hold")
        self.write_claims(LEDGER_NEW, bad_leg_all)
        proc2 = self.run_manifest(self.CLEAN)
        self.assertEqual(proc2.returncode, 1, proc2.stdout)
        self.assertIn("header counts disagree", proc2.stdout)

    def test_headline_header_without_centrality_column_fails(self):
        no_cent_csv = (
            "claim_id,claim,page,holds,ground,kernel,not_established,"
            "strongest_defence,defence_tested,status,evidence\n"
            "CL01,Claim one,p. 1,narrower,reach,k,ne,none,no,settled,work/out.txt\n"
        )
        no_cent_syn = (
            "# Synthesis — No Centrality\n"
            "Replication: OPEN · Headline: 0 error (0 not established, 0 narrower) · "
            "1 reach (0 not established, 1 narrower) · 0 hold\n\n"
            "## Claim ledger\n"
            "| Claim (page) | Holds | Ground | Kernel | Not established | Strongest defence | Status |\n"
            "|---|---|---|---|---|---|---|\n"
            "| Claim one (p. 1; CL01) | narrower | reach | k | ne | none | settled |\n"
        )
        self.write_claims(no_cent_csv, no_cent_syn)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("lacks a 'centrality' column", proc.stdout)

    def test_invalid_ground_values_fail(self):
        bad_csv = LEDGER_NEW.replace("not established,error", "not established,none").replace(
            "holds,none", "holds,error"
        )
        self.write_claims(bad_csv, None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("CL01: holds='not established' requires ground in {error, reach}", proc.stdout)
        self.assertIn("CL03: holds='holds' must have ground='none'", proc.stdout)

    def test_legacy_ledger_and_header_pass_with_warn(self):
        leg_csv = (
            "claim_id,claim,page,centrality,holds,kernel,not_established,"
            "strongest_defence,defence_tested,status,evidence\n"
            "CL01,Claim one,p. 1,headline,not established,none,x,none,no,settled,work/out.txt\n"
            "CL02,Claim two,p. 2,supporting,holds,stands,none,none,no,settled,work/out.txt\n"
        )
        leg_syn = (
            "# Synthesis — Legacy\n"
            "Replication: TRUSTWORTHY · 1 not established / 0 narrower / 1 hold\n\n"
            "## Claim ledger\n"
            "| Claim (page) | Centrality | Holds | Kernel | Not established | Strongest defence | Status |\n"
            "|---|---|---|---|---|---|---|\n"
            "| Claim one (p. 1; CL01) | headline | not established | none | x | none | settled |\n"
            "| Claim two (p. 2; CL02) | supporting | holds | stands | none | none | settled |\n"
        )
        self.write_claims(leg_csv, leg_syn)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("WARN", proc.stdout)
        self.assertIn("legacy schema without 'ground'", proc.stdout)

    def test_missing_row_in_synthesis_and_synthesis_without_csv_fail(self):
        self.write_claims(None, SYN_NEW)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("SYNTHESIS.md exists but analysis/claims/claim-ledger.csv is missing", proc.stdout)

        short_syn = "\n".join(ln for ln in SYN_NEW.splitlines() if "CL03" not in ln) + "\n"
        self.write_claims(LEDGER_NEW, short_syn)
        proc2 = self.run_manifest(self.CLEAN)
        self.assertEqual(proc2.returncode, 1, proc2.stdout)
        self.assertIn("row 'CL03' in CSV missing from SYNTHESIS table", proc2.stdout)


class ChainMapTest(ManifestSchemaTest):
    """Check 12 — analysis/claims/chain-map.md gate and NOT_APPLICABLE stub."""
    CLEAN = HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,\n"

    def write_claims_marker(self):
        cl = self.root / "analysis/claims"
        cl.mkdir(parents=True, exist_ok=True)
        (cl / "claim-ledger.csv").write_text("claim_id,claim\nCL01,x\n")

    def run_manifest_args(self, manifest, *extra):
        (self.d / "battery-manifest.csv").write_text(manifest)
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), *extra],
            capture_output=True, text=True)

    def test_not_required_before_claims_runs(self):
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_required_with_flag_or_claims_marker(self):
        proc = self.run_manifest_args(self.CLEAN, "--require-chain-map")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("chain-map.md missing", proc.stdout)
        self.write_claims_marker()
        proc2 = self.run_manifest(self.CLEAN)
        self.assertEqual(proc2.returncode, 1)
        self.assertIn("chain-map.md missing", proc2.stdout)

    def test_valid_chain_map_passes(self):
        self.write_claims_marker()
        (self.root / "analysis/claims/chain-map.md").write_text(CHAIN_OK)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_valid_na_stub_passes_and_bare_na_fails(self):
        self.write_claims_marker()
        cm = self.root / "analysis/claims/chain-map.md"
        cm.write_text("# Chain Map\nStatus: NOT_APPLICABLE — single-link descriptive study.\n")
        self.assertEqual(self.run_manifest(self.CLEAN).returncode, 0)
        cm.write_text("# Chain Map\nStatus: NOT_APPLICABLE\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("NOT_APPLICABLE stub needs a reason", proc.stdout)

    def test_missing_sections_or_basis_fail(self):
        self.write_claims_marker()
        cm = self.root / "analysis/claims/chain-map.md"
        cm.write_text("# Chain Map\n## Causal chain\nX -> Y\n## Joint-by-joint alignment\nLooks fine.\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("evidential basis ('tested' or 'descriptive')", proc.stdout)
        self.assertIn("missing non-empty '## Joined-up chain assessment'", proc.stdout)

    def test_alignment_table_row_missing_basis_fails(self):
        self.write_claims_marker()
        cm = self.root / "analysis/claims/chain-map.md"
        cm.write_text(
            "# Chain Map\n## Causal chain\nX -> M -> Y\n"
            "## Joint-by-joint alignment\n"
            "| Joint | Links | Check | Basis | Verdict | Evidence |\n"
            "|---|---|---|---|---|---|\n"
            "| J1 | 1->2 | ok | tested | connects | log |\n"
            "| J2 | 2->3 | split | unclear | diverges | log |\n"
            "## Joined-up chain assessment\nSummary.\n"
        )
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("row(s) missing evidential basis", proc.stdout)
        self.assertIn("J2", proc.stdout)


SENS_HEADER = (
    "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
    "variant_of,patch,moments,ledger_item,consumer,notes,"
    "variant_class,stacked_from,causal_timing,perturbation_group\n"
)
RES_SENS_HEADER = (
    "spec_id,artifact,estimate,std_error,p_value,ci_low,ci_high,"
    "published_estimate,published_se\n"
)


class SensitivityDisciplineTest(ManifestSchemaTest):
    """Check 13 — sensitivity-discipline schema, parent decomposition, CFP notes, and flags."""

    def write_results(self, csv_text):
        (self.d / "results.csv").write_text(csv_text)

    def test_legacy_manifest_passes_with_warn(self):
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,\n"
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("legacy schema without sensitivity-discipline columns", proc.stdout)
        self.assertIn("PASS — 0 fail(s), 1 warn(s)", proc.stdout)

    def test_invalid_variant_class_and_causal_timing_fail(self):
        man = (
            SENS_HEADER
            + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,bogus,,weird,\n"
        )
        proc = self.run_manifest(man)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("variant_class='bogus'", proc.stdout)
        self.assertIn("causal_timing='weird'", proc.stdout)

    def test_stacked_requires_two_parents_in_manifest_and_results_and_no_check4_collision(self):
        # 1. Missing parents and dangling parent fail
        man_bad = (
            SENS_HEADER
            + "p1,F1,h,parent1,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "st1,F1,h,stack,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "stacked,p1,pre_treatment,\n"
            + "st2,F1,h,stack2,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "stacked,p1;ghost,pre_treatment,\n"
        )
        self.write_results(
            RES_SENS_HEADER
            + "p1,work/out.txt,8.0,2.0,0.001,4.08,11.92,10.0,2.0\n"
            + "st1,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
            + "st2,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
        )
        proc = self.run_manifest(man_bad)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("st1: variant_class='stacked' requires >= 2", proc.stdout)
        self.assertIn("st2: stacked_from parent 'ghost' not found", proc.stdout)

        # 2. Parent in manifest without results.csv row fails
        (self.root / "work/p2.txt").write_text("ok\n")
        man_no_res = (
            SENS_HEADER
            + "p1,F1,h,parent1,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "p2,F1,h,parent2,NA,NA,NOT_RUN,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "st1,F1,h,stack,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "stacked,p1;p2,pre_treatment,\n"
        )
        proc2 = self.run_manifest(man_no_res)
        self.assertEqual(proc2.returncode, 1, proc2.stdout)
        self.assertIn("st1: stacked_from parent 'p2' has no matching row in results.csv", proc2.stdout)

        # 3. Valid stacked row with blank variant_of/patch/moments passes Check 4 & Check 13
        man_ok = (
            SENS_HEADER
            + "p1,F1,h,parent1,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "p2,F1,h,parent2,work/p2.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "st1,F1,h,stack,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "stacked,p1;p2,pre_treatment,\n"
        )
        self.write_results(
            RES_SENS_HEADER
            + "p1,work/out.txt,8.0,2.0,0.001,4.08,11.92,10.0,2.0\n"
            + "p2,work/p2.txt,8.5,2.0,0.001,4.58,12.42,10.0,2.0\n"
            + "st1,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
        )
        proc3 = self.run_manifest(man_ok)
        self.assertEqual(proc3.returncode, 0, proc3.stdout)
        self.assertIn("PASS — 0 fail(s), 0 warn(s)", proc3.stdout)

    def test_post_treatment_and_contemporaneous_cfp_note_rules(self):
        # Verdict-bearing without CFP note fails; rebuttal without note warns
        man = (
            SENS_HEADER
            + "c1,F1,h,add legor_so,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,post_treatment,\n"
            + "c2,F1,h,add gdp,work/out.txt,NA,done,clean,rebuttal,,,,,,,"
              "single_change,,contemporaneous,\n"
        )
        self.write_results(
            RES_SENS_HEADER
            + "c1,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
            + "c2,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
        )
        proc = self.run_manifest(man)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("FAIL c1: causal_timing='post_treatment' reviewer-added control lacks", proc.stdout)
        self.assertIn("WARN c2: causal_timing='contemporaneous' reviewer-added control lacks", proc.stdout)

        # Adding CFP / causal-model note passes cleanly
        man_ok = (
            SENS_HEADER
            + "c1,F1,h,add legor_so,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "CFP neutral control: orthogonal geopolitical shock not caused by treatment,"
              "single_change,,post_treatment,\n"
        )
        # Note: above line has an extra comma if unquoted — build cleanly:
        man_ok = (
            SENS_HEADER
            + 'c1,F1,h,add legor_so,work/out.txt,NA,done,clean,verdict-bearing,,,,,,'
              '"CFP neutral control: orthogonal geopolitical shock, not a mediator",'
              "single_change,,post_treatment,\n"
        )
        proc_ok = self.run_manifest(man_ok)
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout)
        self.assertIn("PASS — 0 fail(s), 0 warn(s)", proc_ok.stdout)

    def test_numeric_flags_and_correction_baseline_inference_exemptions(self):
        man = (
            SENS_HEADER
            + "b1,F1,h,base,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "baseline,,na,\n"
            + "cor1,F1,h,fix weights,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "correction,,na,\n"
            + "inf_ok,F1,h,cluster country,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "inference,,na,\n"
            + "inf_im,F1,h,3-cluster IM,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "inference,,na,\n"
            + "s_clean,F1,h,clean pre-treat kill,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "s_flag,F1,h,noisy ctrl,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
        )
        self.write_results(
            RES_SENS_HEADER
            + "b1,work/out.txt,10.0,3.0,0.001,4.12,15.88,10.0,3.0\n"
            + "cor1,work/out.txt,8.5,5.5,0.12,-2.28,19.28,10.0,3.0\n"
            + "inf_ok,work/out.txt,9.46,5.20,0.07,-0.73,19.65,9.46,3.41\n"
            + "inf_im,work/out.txt,-294.5,594.6,0.62,-1460.0,871.0,9.46,3.41\n"
            + "s_clean,work/out.txt,0.5,3.1,0.87,-5.58,6.58,10.0,3.0\n"
            + "s_flag,work/out.txt,8.2,5.5,0.14,-2.58,18.98,10.0,3.0\n"
        )
        proc = self.run_manifest(man)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        # Exempted rows must NOT warn
        self.assertNotIn("Check 13 (b1)", proc.stdout)
        self.assertNotIn("Check 13 (cor1)", proc.stdout)
        self.assertNotIn("Check 13 (inf_ok)", proc.stdout)
        self.assertNotIn("Check 13 (s_clean)", proc.stdout)
        # Flagged rows MUST warn
        self.assertIn("Check 13 (s_flag): 95% CI", proc.stdout)
        self.assertIn("Check 13 (s_flag): significance loss driven mainly by SE inflation", proc.stdout)
        self.assertIn("Check 13 (inf_im): extreme CI width", proc.stdout)

    def test_nested_subsample_and_multi_unit_interaction_rules(self):
        # 1. Nested subsample inside subsample without design partition fails
        man_nest = (
            SENS_HEADER
            + "sub1,F1,h,non-Europe,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "subsample,,na,drop_eur\n"
            + "sub2,F1,h,drop Turkey inside non-Europe,work/out.txt,NA,done,clean,verdict-bearing,,,,,,"
              "leave-one-out drop Turkey,subsample,sub1,na,drop_eur\n"
        )
        self.write_results(
            RES_SENS_HEADER
            + "sub1,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
            + "sub2,work/out.txt,0.8,2.0,0.69,-3.12,4.72,10.0,2.0\n"
        )
        proc = self.run_manifest(man_nest)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("sub2: verdict-bearing subsample nested inside subsample parent(s) sub1", proc.stdout)
        # sub1 also warns for lacking a paired interaction test
        self.assertIn("Check 13 (sub1): multi-unit subsample row has no paired interaction", proc.stdout)

        # 2. Design partition note clears nested FAIL; paired interaction clears sub1 WARN;
        #    single-unit LOO and measured-only are exempt from interaction WARN
        man_ok = (
            SENS_HEADER
            + "sub1,F1,h,non-Europe,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "subsample,,na,drop_eur\n"
            + "int1,F1,h,Europe interaction Gelman-Stern test,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,na,drop_eur\n"
            + "sub2,F1,h,explicit partition,work/out.txt,NA,done,clean,verdict-bearing,,,,,,"
              "paper's design partition; leave-one-out,subsample,sub1,na,drop_eur\n"
            + "loo1,F2,h,drop Russia,work/out.txt,NA,done,clean,verdict-bearing,,,,,,"
              "single-unit leave-one-out,subsample,,na,\n"
            + "meas1,F3,h,measured-only rows,work/out.txt,NA,done,clean,verdict-bearing,,,,,,"
              "measured-only subset per data audit,subsample,,na,\n"
        )
        self.write_results(
            RES_SENS_HEADER
            + "sub1,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
            + "int1,work/out.txt,7.36,3.31,0.029,0.87,13.85,9.46,3.41\n"
            + "sub2,work/out.txt,0.8,2.0,0.69,-3.12,4.72,10.0,2.0\n"
            + "loo1,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
            + "meas1,work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n"
        )
        proc_ok = self.run_manifest(man_ok)
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout)
        self.assertIn("PASS — 0 fail(s), 0 warn(s)", proc_ok.stdout)


class StatusAgreementTest(unittest.TestCase):
    """Check 14: the synthesis and the handoff give one answer to whether
    the run is finished."""

    def check(self, synthesis_status, handoff_status):
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "SYNTHESIS.md").write_text(
                "# Synthesis\n\nReplication: OPEN\n\n## Status\n\n"
                f"**`{synthesis_status}`.** Every row is decided.\n\n"
                "## What the paper establishes\n\nINTERIM is not this.\n")
            if handoff_status:
                (root / "HANDOFF.md").write_text(
                    f"status: {handoff_status}   # note\naudit: 2026-12-11\n")
            fails = []
            cm.status_agreement_check(root, fails)
            return fails

    def test_agreeing_statuses_pass(self):
        self.assertEqual(self.check("COMPLETE", "COMPLETE"), [])

    def test_disagreeing_statuses_fail(self):
        fails = self.check("INTERIM", "COMPLETE")
        self.assertEqual(len(fails), 1)
        self.assertIn("says INTERIM", fails[0])
        self.assertIn("HANDOFF.md says COMPLETE", fails[0])

    def test_no_handoff_yet_is_not_checked(self):
        self.assertEqual(self.check("INTERIM", None), [])

class ClaimIdTest(unittest.TestCase):
    def test_trailing_parenthetical_may_hold_parentheses(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        ids = {"CL01", "CL04", "CL04b"}
        self.assertEqual(cm._extract_claim_id("Claim (pp. 1, 22; CL01)", ids), "CL01")
        self.assertEqual(cm._extract_claim_id(
            "Claim (p. 1 (Abstract; Table 1 cols 1-2); CL04b)", ids), "CL04b")
        self.assertEqual(cm._extract_claim_id("Claim with no id (p. 2)", ids), "")


class v0912RegressionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write_completeness(self.root)
        (self.root / "work").mkdir()
        (self.root / "work/out.txt").write_text("ok\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_manifest(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root)],
            capture_output=True, text=True)

    def test_ledger_heading_with_trailing_period_and_superseded_state(self):
        cd = self.root / "analysis/code-and-data"
        (cd / "construction-ledger.md").write_text("### L2. Sample filter\nconsumers: F1\n")
        (cd / "battery-manifest.csv").write_text(
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,ledger_item,consumer,"
            "variant_class,stacked_from,causal_timing,perturbation_group\n"
            "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,L2,F1,baseline,,na,\n"
            "c_old,F1,h1,old placeholder,NA,NA,superseded,clean,rebuttal,L2,F1,single_change,,na,\n"
            "c_wd,F1,h1,withdrawn row,work/out.txt,NA,withdrawn,clean,rebuttal,,,single_change,,na,\n"
        )
        (cd / "results.csv").write_text("spec_id,artifact,estimate,std_error\nc1,work/out.txt,1.0,0.1\n")
        proc = self.run_manifest()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS — 0 fail(s), 0 warn(s)", proc.stdout)

    def test_check5_ignores_robustness_variants_and_check13_matches_prefixed_spec(self):
        cd = self.root / "analysis/code-and-data"
        (cd / "construction-ledger.md").write_text("# ledger\n")
        (cd / "battery-manifest.csv").write_text(
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
            "variant_class,stacked_from,causal_timing,perturbation_group\n"
            "B1,F1,base,baseline,work/out.txt,NA,done,clean,verdict-bearing,baseline,,na,\n"
            "CL-T1,F1,rob,+ control,work/out.txt,NA,done,clean,verdict-bearing,single_change,,pre_treatment,\n"
            "CL-T1b,F1,rob2,+ alt control,work/out.txt,NA,done,clean,verdict-bearing,single_change,,pre_treatment,\n"
        )
        (cd / "results.csv").write_text(
            "spec_id,estimand_id,artifact,estimate,std_error,p_value,published_estimate,published_se\n"
            "B1,E1,work/out.txt,10.0,1.0,0.001,10.0,1.0\n"
            "CL-T1:wvs,E1,work/out.txt,1.0,0.2,0.001,10.0,1.0\n"
            "CL-T1b:gps,E1,work/out.txt,9.5,1.0,0.001,10.0,1.0\n"
        )
        proc = self.run_manifest()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        # Robustness variants sharing E1 should NOT trigger Check 5 "defective variant" WARNs
        self.assertNotIn("defective variant", proc.stdout)
        # Prefixed spec_id matched properly (not falling back to B1)
        self.assertNotIn("Check 13 (CL-T1)", proc.stdout)

    def test_provisional_claim_row_warns_before_verdict_and_fails_when_complete(self):
        cd = self.root / "analysis/code-and-data"
        cl = self.root / "analysis/claims"; cl.mkdir(parents=True, exist_ok=True)
        (cd / "construction-ledger.md").write_text("# ledger\n")
        (cd / "battery-manifest.csv").write_text(
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
            "variant_class,stacked_from,causal_timing,perturbation_group\n"
            "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,baseline,,na,\n"
        )
        (cd / "results.csv").write_text("spec_id,artifact,estimate,std_error\nc1,work/out.txt,1.0,0.1\n")
        (cl / "chain-map.md").write_text("# Chain map\nStatus: NOT_APPLICABLE — single equation\n")
        (cl / "claim-ledger.csv").write_text(
            "claim_id,claim,centrality,holds,ground,status\n"
            "CL01,Main claim,headline,holds,none,settled\n"
            "CL02,Added audit row,headline,narrower,reach,provisional\n"
        )
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis\n\n"
            "Replication: OPEN · Headline: 0 error (0 not established, 0 narrower) · "
            "0 reach (0 not established, 0 narrower) · 1 hold\n\n"
            "## Status\nINTERIM\n\n"
            "## Claim ledger\n\n"
            "| Claim | Centrality | Holds | Ground |\n|---|---|---|---|\n"
            "| Main claim (p. 1; CL01) | headline | holds | none |\n"
        )
        proc = self.run_manifest()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("provisional row 'CL02' awaiting verdict re-run", proc.stdout)
        # Once HANDOFF.md says COMPLETE, a lingering provisional row MUST fail
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\naudit: 2026-12-12\n")
        proc2 = self.run_manifest()
        self.assertEqual(proc2.returncode, 1, proc2.stdout)
        self.assertIn("provisional row(s) CL02 cannot remain while HANDOFF.md status is COMPLETE", proc2.stdout)


if __name__ == "__main__":
    unittest.main()
