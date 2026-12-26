#!/usr/bin/env python3
"""Tests for check_manifest.py — the three-stage default layout and the legacy
analysis/fragility/ fallback.

Run: python3 -m unittest discover -s review/scripts/tests
"""
import json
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
MODULES = sorted(p.name for p in (SCRIPT.parent.parent / "modules").iterdir()
                 if (p / "SKILL.md").is_file())
WALK_HEAD = "| module | fired | evidence | report |\n|---|---|---|---|\n"
IV_ROW = "| iv-diagnostics | yes | 2SLS | `analysis/code-and-data/iv-diagnostics-REPORT.md` |\n"
RDD_ROW = "| rdd-diagnostics | no | no cutoff | `analysis/code-and-data/rdd-diagnostics-REPORT.md` |\n"


def walk(*rows):
    """A module walk: the rows given, then a not-fired row with its reason for
    every other module of the review skill (Check 8 wants a row per module)."""
    given = "".join(rows)
    rest = "".join(f"| {m} | no | no such design in the paper | |\n"
                   for m in MODULES if f"| {m} |" not in given)
    return WALK_HEAD + given + rest


WALK_OK = walk(IV_ROW, RDD_ROW)
# A moments file with the outcome's five moments filled in on both sides.
MOMENTS_OK = json.dumps({side: {f"outcome_{k}": v for k, v in
                                (("mean", 5), ("sd", 2), ("min", 0), ("max", 10), ("n", 1000))}
                         for side in ("baseline", "variant")})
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

    def test_default_layout(self):
        d = self.root / "analysis/code-and-data"
        d.mkdir(parents=True, exist_ok=True)
        (self.root / "work").mkdir()
        (self.root / "work/out.txt").write_text("ok\n")
        (d / "results.csv").write_text("spec_id,artifact,estimate,std_error\n")
        (d / "battery-manifest.csv").write_text(
            MANIFEST.format(artifact="work/missing.txt"))
        proc = self.run_manifest()
        self.assertIn("FAIL c1: artifact 'work/missing.txt' missing or empty",
                      proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_explicit_manifest_missing_fails(self):
        proc = self.run_manifest("--manifest", "custom/manifest.csv")
        self.assertIn("missing", proc.stdout)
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

    def test_non_canonical_state_fails(self):
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,work/out.txt,NA,executed,clean,verdict-bearing,,\n")
        self.assertIn("FAIL c1: state='executed' not in", proc.stdout)
        self.assertEqual(proc.returncode, 1)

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

    def test_missing_seed_column_fails(self):
        proc = self.run_manifest(
            "id,family,hypothesis,spec,artifact,state,validity,row_role\n"
            "c1,F1,h1,s1,work/out.txt,done,clean,verdict-bearing\n")
        self.assertIn("missing required column 'seed'", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_missing_required_column_fails(self):
        proc = self.run_manifest(
            "id,state,artifact,validity,row_role\n"
            "c1,done,work/out.txt,clean,verdict-bearing\n")
        for c in ("family", "hypothesis", "spec", "seed"):
            self.assertIn(f"missing required column '{c}'", proc.stdout)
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


class CompletenessGateTest(ManifestSchemaTest):
    """Checks 8-9 — missing module reports and unassessed robustness claims FAIL."""
    CLEAN = HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,\n"

    def test_fired_module_without_report_fails(self):
        (self.d / "iv-diagnostics-REPORT.md").unlink()
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("module iv-diagnostics: fired but no report found", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_should_fire_gap_row_fails(self):
        write_completeness(self.root, walk=walk(
            IV_ROW, RDD_ROW, "| theory-diagnostics | **SHOULD FIRE** | none | **GAP** |\n"))
        proc = self.run_manifest(self.CLEAN)
        self.assertIn("module theory-diagnostics: fired but no report found", proc.stdout)
        self.assertEqual(proc.returncode, 1)

    def test_na_in_another_cell_does_not_make_a_fired_module_unfired(self):
        """A fired row with `NA` in a later cell is still fired, and owes its report."""
        (self.d / "iv-diagnostics-REPORT.md").unlink()
        fired = "module iv-diagnostics: fired but no report found"
        write_completeness(self.root, reports=False, walk=walk(
            "| iv-diagnostics | yes | 2SLS in Table 2 | NA |\n", RDD_ROW))
        proc = self.run_manifest(self.CLEAN)
        self.assertIn(fired, proc.stdout)
        self.assertEqual(proc.returncode, 1)
        # with no header row: the first value after the module's name
        write_completeness(self.root, reports=False, walk=(
            "| iv-diagnostics | yes | 2SLS in Table 2 | NA |\n"))
        self.assertIn(fired, self.run_manifest(self.CLEAN).stdout)
        # the header's fired column governs where an `NA` stands before it
        write_completeness(self.root, reports=False, walk=(
            "| Module | Condition | Fired | Evidence | Report |\n|---|---|---|---|---|\n"
            "| iv-diagnostics | NA | yes | 2SLS in Table 2 | |\n"))
        self.assertIn(fired, self.run_manifest(self.CLEAN).stdout)
        # a module marked not fired by `NA` in that column is still not fired
        write_completeness(self.root, reports=False, walk=walk(
            "| iv-diagnostics | NA | no instrument in the paper | yes |\n", RDD_ROW))
        self.assertNotIn("iv-diagnostics", self.run_manifest(self.CLEAN).stdout)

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

    def test_robustness_ledger_is_checked_before_a_battery_exists(self):
        """The paper stage runs the gate before `code-and-data` writes a manifest:
        the run still fails on the missing manifest, and still reports the ledger."""
        with tempfile.TemporaryDirectory() as d:
            def run():
                return subprocess.run([sys.executable, str(SCRIPT), "--root", d], capture_output=True, text=True)
            write_completeness(Path(d), robust=ROBUST_OK + "similar for Y,p.2,Table 2,all,,\n")
            proc = run()
            self.assertEqual(proc.returncode, 1)
            self.assertIn("battery-manifest.csv", proc.stdout.splitlines()[0])
            self.assertIn("1 of 2 robustness claims unassessed", proc.stdout)
            write_completeness(Path(d))
            proc = run()
            self.assertEqual(proc.returncode, 1)
            self.assertNotIn("robustness", proc.stdout)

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

    def test_walk_listing_one_module_fails_and_names_the_rest(self):
        write_completeness(self.root, walk=WALK_HEAD + IV_ROW)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        line = [l for l in proc.stdout.splitlines() if "no row for" in l]
        self.assertEqual(len(line), 1, proc.stdout)              # one FAIL names them all
        self.assertIn(f"no row for {len(MODULES) - 1} of the review skill's {len(MODULES)} modules", line[0])
        for m in MODULES:
            (self.assertNotIn if m == "iv-diagnostics" else self.assertIn)(f" {m}", line[0])

    def test_module_named_only_in_prose_or_without_its_suffix_has_no_row(self):
        short = walk(IV_ROW, RDD_ROW).replace(
            "| theory-diagnostics | no | no such design in the paper | |\n",
            "| theory | no | no theorem in the paper | |\n")
        write_completeness(self.root, walk=short + "\ntheory-diagnostics was not needed.\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("no row for 1 of the review skill's", proc.stdout)
        self.assertIn("modules: theory-diagnostics —", proc.stdout)

    def test_module_list_comes_from_the_skill_not_the_job(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        mods = self.root / "skill/modules"
        for name in ("iv-diagnostics", "rdd-diagnostics", "ledger-audit"):
            (mods / name).mkdir(parents=True)
            (mods / name / "SKILL.md").write_text("# module\n")
        (mods / "drafts").mkdir()                                  # no SKILL.md: not a module
        write_completeness(self.root, walk=WALK_HEAD + IV_ROW + RDD_ROW)
        fails, warns = [], []
        cm.module_walk_check(self.root, fails, warns, modules_dir=mods)
        self.assertEqual(len(fails), 1, fails)
        self.assertIn("no row for 1 of the review skill's 3 modules: ledger-audit", fails[0])
        write_completeness(self.root, walk=WALK_HEAD + IV_ROW + RDD_ROW
                           + "| ledger-audit | no | no ledger in the deposit | |\n")
        fails = []
        cm.module_walk_check(self.root, fails, warns, modules_dir=mods)
        self.assertEqual(fails, [])
        # a skill folder that cannot be found is a WARN, never a silent pass
        cm.module_walk_check(self.root, fails, warns, modules_dir=self.root / "nowhere")
        self.assertEqual(fails, [])
        self.assertTrue(any("was not checked" in w for w in warns), warns)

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
        write_completeness(self.root, walk=walk(IV_ROW, RDD_ROW, WHIMSY_ROW))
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
    "stands,none,none,no,settled,test: rival channel added; work/out.txt\n"
)
# The same ledger with the `kind` column of the template, after `centrality`.
LEDGER_KIND = "".join(
    line.replace(",centrality,", ",centrality,kind,", 1) if i == 0 else
    line.replace(",supporting,", ",supporting,association or prediction,", 1)
        .replace(",headline,", ",headline,Measurement,", 1)
    for i, line in enumerate(LEDGER_NEW.splitlines(keepends=True)))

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


class ClaimLedgerCheckTest(ManifestSchemaTest):
    """Check 11 — claim-ledger.csv single-source schema and ground validation."""
    CLEAN = (
        HEADER.rstrip("\n") + ",variant_class,stacked_from,causal_timing,perturbation_group\n"
        "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,,baseline,,na,\n"
    )

    def write_claims(self, csv_text=LEDGER_KIND, syn_text="# Synthesis\n\n## Status\nCOMPLETE\n"):
        cl = self.root / "analysis/claims"
        cl.mkdir(parents=True, exist_ok=True)
        (cl / "chain-map.md").write_text(CHAIN_OK)
        if csv_text is not None:
            (cl / "claim-ledger.csv").write_text(csv_text)
        if syn_text is not None:
            (self.root / "SYNTHESIS.md").write_text(syn_text)

    def test_valid_single_source_ledger_passes(self):
        self.write_claims()
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS — 0 fail(s), 0 warn(s)", proc.stdout)

    def test_invalid_ground_values_fail(self):
        bad_csv = LEDGER_NEW.replace("not established,error", "not established,none").replace(
            "holds,none", "holds,error"
        )
        self.write_claims(bad_csv, None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("CL01: holds='not established' requires ground in {error, reach}", proc.stdout)
        self.assertIn("CL03: holds='holds' must have ground='none'", proc.stdout)

    def test_missing_ground_column_fails(self):
        no_ground = (
            "claim_id,claim,page,centrality,holds,kernel,not_established,"
            "strongest_defence,defence_tested,status,evidence\n"
            "CL01,Claim one,p. 1,headline,holds,stands,none,none,no,settled,work/out.txt\n"
        )
        self.write_claims(no_ground, None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("missing required 'ground' column", proc.stdout)

    def test_synthesis_without_csv_fails(self):
        self.write_claims(None, "# Synthesis\n\n## Status\nCOMPLETE\n")
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("SYNTHESIS.md exists but analysis/claims/claim-ledger.csv is missing", proc.stdout)


    def ledger_check(self):
        """(fails, warns) of the claim-ledger check alone, without a subprocess."""
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        fails, warns = [], []
        cm.claim_ledger_check(self.root, fails, warns)
        return fails, warns

    def test_untested_here_fails_on_a_headline_row_only(self):
        base = LEDGER_KIND.splitlines(keepends=True)
        # CL02 is headline/narrower, CL01 is supporting/not established (testing on non-holding rows)
        for i, ok in ((2, False), (1, True)):
            rows = list(base)
            rows[i] = rows[i].replace("settled", "untested-here")
            self.assertIn("untested-here", rows[i])
            self.write_claims("".join(rows), None)
            proc = self.run_manifest(self.CLEAN)
            self.assertEqual(proc.returncode, 0 if ok else 1, proc.stdout)
            self.assertEqual("a headline claim with a feasible test unrun is `INTERIM`" in proc.stdout, not ok)

    def test_kind_column_warns_when_missing_or_unknown(self):
        note = ("WARN analysis/claims/claim-ledger.csv: the ledger records no kind of claim; later stages "
                "cannot check that each claim was tested for what its kind owes")
        self.write_claims(LEDGER_NEW, None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(proc.stdout.count("records no kind of claim"), 1)
        self.assertIn(note, proc.stdout)
        # an empty cell and an unknown word warn on headline and supporting rows, not on a peripheral one
        rows = LEDGER_KIND.splitlines(keepends=True)
        rows[1] = rows[1].replace("supporting,association or prediction", "supporting,")
        rows[2] = rows[2].replace("Measurement", "causal")
        rows[3] = rows[3].replace("supporting,association or prediction", "peripheral,")
        self.write_claims("".join(rows), None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertNotIn(note, proc.stdout)
        self.assertIn("CL01: empty kind — not one of {causal effect, measurement,", proc.stdout)
        self.assertIn("CL02: kind='causal' not one of", proc.stdout)
        self.assertNotIn("CL03: empty kind", proc.stdout)

    def test_the_template_carries_kind_after_centrality(self):
        head = (SCRIPT.parent.parent / "assets/claim-ledger.csv").read_text().splitlines()[0].split(",")
        self.assertEqual(head[head.index("centrality") + 1], "kind")
        self.assertEqual(LEDGER_KIND.splitlines()[0].split(","), head)

    def test_holds_row_requires_nonempty_evidence_and_rejects_none_owed(self):
        entry = "test: rival channel added; work/out.txt"
        self.assertIn(entry, LEDGER_KIND)
        for evidence, ok in (
                ("Placebo dates checked in Table 3 (p. 14)", True),
                ("Test: placebo (work/logs/p.log)", True),
                ("Sources opened (pp. 4-9); none owed more", True),
                ("", False),
                ("none owed", False),
                ("test: none owed (description)", False)):
            self.write_claims(LEDGER_KIND.replace(entry, evidence), None)
            (self.root / "HANDOFF.md").unlink(missing_ok=True)
            fails, warns = self.ledger_check()
            self.assertEqual(fails, [])
            self.assertEqual(any("CL03: graded 'holds'" in w for w in warns), not ok, (evidence, warns))
            (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
            fails, warns = self.ledger_check()
            self.assertEqual(any("CL03: graded 'holds'" in f for f in fails), not ok, (evidence, fails))
        # peripheral holds row owes no evidence check
        self.write_claims(LEDGER_KIND.replace(entry, "").replace("p. 20,supporting,", "p. 20,peripheral,"), None)
        self.assertEqual(self.ledger_check(), ([], []))

    def test_a_holds_row_cannot_be_untested(self):
        for status in ("untested", "untested-here", "INTERIM"):
            self.write_claims(LEDGER_KIND.replace("stands,none,none,no,settled", f"stands,none,none,no,{status}"), None)
            fails, _ = self.ledger_check()
            self.assertTrue(any("graded 'holds' with status" in f for f in fails), (status, fails))
        # missing source is not a missing test
        for status in ("unverifiable", "unverified-here", "settled"):
            self.write_claims(LEDGER_KIND.replace("stands,none,none,no,settled", f"stands,none,none,no,{status}"), None)
            fails, _ = self.ledger_check()
            self.assertEqual(fails, [], (status, fails))
        # non-holding row may be untested
        self.write_claims(LEDGER_KIND.replace("disclosed assumption,yes,settled", "disclosed assumption,yes,untested"), None)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        self.assertEqual(self.ledger_check(), ([], []))

    def test_non_holding_row_requires_strongest_defence_at_complete(self):
        self.write_claims(LEDGER_KIND.replace("disclosed assumption", ""), None)
        (self.root / "HANDOFF.md").unlink(missing_ok=True)
        fails, warns = self.ledger_check()
        self.assertEqual(fails, [])
        self.assertTrue(any("empty strongest_defence" in w for w in warns), warns)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        fails, _ = self.ledger_check()
        self.assertTrue(any("empty strongest_defence" in f for f in fails), fails)

    def test_status_values_accept_canonical_word_with_optional_reason(self):
        for value in ("settled", "INTERIM", "provisional", "untested", "untested-here",
                      "unverifiable", "unverified-here",
                      "INTERIM - deposit test unrun", "settled # checked twice",
                      "untested (source awaited)", "unverified-here: Clark 2007 awaited"):
            self.write_claims(LEDGER_NEW.replace("disclosed assumption,yes,settled",
                                                 f"disclosed assumption,yes,{value}"), None)
            proc = self.run_manifest(self.CLEAN)
            self.assertNotIn("status=", proc.stdout, value)
        for value, needle in (
                ("INTERIM-ish", "status='INTERIM-ish' not in {settled, INTERIM,"),
                ("survives", "status='survives' not in {settled, INTERIM, provisional, untested, "
                             "untested-here, unverifiable, unverified-here}"),
                ("", "CL02: empty status")):
            self.write_claims(LEDGER_NEW.replace("disclosed assumption,yes,settled",
                                                 f"disclosed assumption,yes,{value}"), None)
            proc = self.run_manifest(self.CLEAN)
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertIn(needle, proc.stdout)

    def test_status_spelling_warns_and_missing_column_is_not_checked(self):
        self.write_claims(LEDGER_NEW.replace("stands,none,none,no,settled", "stands,none,none,no,Settled"), None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("status='Settled' — canonical spelling is 'settled'", proc.stdout)
        self.write_claims(LEDGER_NEW.replace("disclosed assumption,yes,settled", "disclosed assumption,yes,`interim`"), None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("status='`interim`' — canonical spelling is 'INTERIM'", proc.stdout)
        self.write_claims("claim_id,claim,centrality,holds,ground,evidence\nCL01,Main claim,headline,holds,none,Table 2\n", None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertNotIn("status", proc.stdout)


class ChainMapTest(ManifestSchemaTest):
    """Check 12 — analysis/claims/chain-map.md gate and NOT_APPLICABLE stub."""
    CLEAN = HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,\n"

    def write_claims_marker(self):
        cl = self.root / "analysis/claims"
        cl.mkdir(parents=True, exist_ok=True)
        (cl / "claim-ledger.csv").write_text(LEDGER_NEW)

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

    def test_untested_basis_and_not_a_transmission_joint_are_accepted(self):
        self.write_claims_marker()
        cm = self.root / "analysis/claims/chain-map.md"
        table = (
            "# Chain Map\n## Causal chain\nX -> M -> Y\n"
            "## Joint-by-joint alignment\n"
            "| Joint | Links | Check | Basis | Verdict | Evidence |\n"
            "|---|---|---|---|---|---|\n"
            "| J1 | 1->2 | same cohorts | tested (exact identity) | connects | log |\n"
            "| J2 | 2->3 | rule on p. 4 | tested (primary source) | diverges | p. 4 |\n"
            "| J3 | 3->4 | shares only | descriptive | diverges | log |\n"
            "| J4 | 4->5 | argued in prose | untested | untested | p. 9 |\n"
            "| J5 | 5->6 | general mechanism | n/a | not a transmission joint | p. 2 |\n"
            "{extra}"
            "## Joined-up chain assessment\nSummary.\n"
        )
        cm.write_text(table.format(extra=""))
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        cm.write_text(table.format(extra="| J6 | 6->7 | split | unclear | diverges | log |\n"
                                         "| J7 | 7->8 | split | n/a | not transmitted | log |\n"))
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("'untested' for a link never estimated, or the verdict "
                      "'not a transmission joint': J6, J7", proc.stdout)
        # prose form, no table: either new wording satisfies the section
        for words in ("The single joint is untested.", "Not a transmission joint: Link 1 is general."):
            cm.write_text("# Chain Map\n## Causal chain\nX -> Y\n## Joint-by-joint alignment\n"
                          f"{words}\n## Joined-up chain assessment\nSummary.\n")
            self.assertEqual(self.run_manifest(self.CLEAN).returncode, 0, words)


SENS_HEADER = (
    "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
    "variant_of,patch,moments,ledger_item,consumer,notes,"
    "variant_class,stacked_from,causal_timing,perturbation_group\n"
)
RES_SENS_HEADER = (
    "spec_id,artifact,estimate,std_error,p_value,ci_low,ci_high,"
    "published_estimate,published_se\n"
)
# A complete record of the movement test, as a `notes` cell.
RECORD = "matters: 5; movement: -2.0 [-6.1 to 2.1]; case: cannot separate"


class SensitivityDisciplineTest(ManifestSchemaTest):
    """Check 13 — sensitivity-discipline schema, parent decomposition, CFP notes, and flags."""

    def write_results(self, csv_text):
        (self.d / "results.csv").write_text(csv_text)

    def test_manifest_without_sens_cols_passes_with_warn(self):
        proc = self.run_manifest(
            HEADER + "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,,\n"
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("omits sensitivity-discipline columns", proc.stdout)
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
            + f"p1,F1,h,parent1,work/out.txt,NA,done,clean,verdict-bearing,,,,,,{RECORD},"
              "single_change,,pre_treatment,\n"
            + f"p2,F1,h,parent2,work/p2.txt,NA,done,clean,verdict-bearing,,,,,,{RECORD},"
              "single_change,,pre_treatment,\n"
            + f"st1,F1,h,stack,work/out.txt,NA,done,clean,verdict-bearing,,,,,,{RECORD},"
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
              f'"CFP neutral control: orthogonal geopolitical shock, not a mediator; {RECORD}",'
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
            + f"s_rec,F1,h,noisy ctrl tested,work/out.txt,NA,done,clean,verdict-bearing,,,,,,{RECORD},"
              "single_change,,pre_treatment,\n"
            + "s_half,F1,h,halved and significant,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,"
              "single_change,,pre_treatment,\n"
            + "s_reb,F1,h,halved rebuttal,work/out.txt,NA,done,clean,rebuttal,,,,,,,"
              "single_change,,pre_treatment,\n"
        )
        self.write_results(
            RES_SENS_HEADER
            + "s_rec,work/out.txt,8.2,5.5,0.14,-2.58,18.98,10.0,3.0\n"
            + "s_half,work/out.txt,5.0,1.5,0.001,2.06,7.94,10.0,3.0\n"
            + "s_reb,work/out.txt,5.0,1.5,0.001,2.06,7.94,10.0,3.0\n"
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
        # Flagged rows MUST warn
        self.assertIn("Check 13 (s_flag): 95% CI", proc.stdout)
        self.assertIn("Check 13 (s_flag): standard error grew 1.83× (coefficient ratio 0.82×) and significance "
                      "was lost — test the paired difference", proc.stdout)
        self.assertNotIn("precision loss", proc.stdout)
        self.assertIn("Check 13 (inf_im): extreme CI width", proc.stdout)
        # Clean rows (whether significant or cleanly attenuated) do not trigger notes mini-DSL warnings
        self.assertNotIn("Check 13 (s_half)", proc.stdout)
        self.assertNotIn("Check 13 (s_clean)", proc.stdout)
        self.assertNotIn("Check 13 (s_reb)", proc.stdout)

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
        #    single-unit LOO and measured-only are exempt from interaction WARN.
        #    Each split carries its moments, so the empty-moments WARN stays quiet.
        (self.root / "work/sub.json").write_text(MOMENTS_OK)
        man_ok = (
            SENS_HEADER
            + f"sub1,F1,h,non-Europe,work/out.txt,NA,done,clean,verdict-bearing,,,work/sub.json,,,{RECORD},"
              "subsample,,na,drop_eur\n"
            + f"int1,F1,h,Europe interaction Gelman-Stern test,work/out.txt,NA,done,clean,verdict-bearing,,,,,,{RECORD},"
              "single_change,,na,drop_eur\n"
            + "sub2,F1,h,explicit partition,work/out.txt,NA,done,clean,verdict-bearing,,,work/sub.json,,,"
              f"paper's design partition; leave-one-out; {RECORD},subsample,sub1,na,drop_eur\n"
            + "loo1,F2,h,drop Russia,work/out.txt,NA,done,clean,verdict-bearing,,,work/sub.json,,,"
              f"single-unit leave-one-out; {RECORD},subsample,,na,\n"
            + "meas1,F3,h,measured-only rows,work/out.txt,NA,done,clean,verdict-bearing,,,work/sub.json,,,"
              f"measured-only subset per data audit; {RECORD},subsample,,na,\n"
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

    def test_leave_one_named_unit_out_is_a_single_unit_row(self):
        # "leave-one-workshop-out" drops one unit as "leave-one-out" does, so it
        # owes no paired interaction test; a row that leaves several out still does.
        (self.root / "work/sub.json").write_text(MOMENTS_OK)
        man = SENS_HEADER + "".join(
            f"{rid},{fam},h,drop units,work/out.txt,NA,done,clean,verdict-bearing,,,work/sub.json,,,"
            f"{words}; {RECORD},subsample,,na,\n"
            for rid, fam, words in (("one_a", "F1", "leave-one-workshop-out"),
                                    ("one_b", "F2", "leave one cluster out"),
                                    ("many", "F3", "leave-two-workshops-out")))
        self.write_results(RES_SENS_HEADER + "".join(
            f"{rid},work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n" for rid in ("one_a", "one_b", "many")))
        proc = self.run_manifest(man)
        self.assertNotIn("Check 13 (one_a): multi-unit", proc.stdout)
        self.assertNotIn("Check 13 (one_b): multi-unit", proc.stdout)
        self.assertIn("Check 13 (many): multi-unit subsample row has no paired interaction", proc.stdout)

    def test_leave_two_to_three_clusters_exempt_four_clusters_warns(self):
        (self.root / "work/sub.json").write_text(MOMENTS_OK)
        cases = (
            ("two_c", "F1", "leave-two-clusters-out"),
            ("three_c", "F2", "drop 3 clusters"),
            ("four_c", "F3", "drop 4 clusters"),
            ("twelve_c", "F4", "drop 12 clusters"),
            ("thirteen_c", "F5", "drop 13 clusters"),
            ("twentyone_c", "F6", "drop 21 clusters"),
            ("incidental_c", "F7", "sample has 3 clusters; drop north region"),
            ("word_twentythree", "F8", "twenty-three clusters dropped"),
            ("word_twentyone", "F9", "twenty-one clusters dropped"),
            ("word_spaced", "F10", "thirty two clusters omitted"),
        )
        man = SENS_HEADER + "".join(
            f"{rid},{fam},h,drop clusters,work/out.txt,NA,done,clean,verdict-bearing,,,work/sub.json,,,"
            f"{words}; {RECORD},subsample,,na,\n"
            for rid, fam, words in cases)
        self.write_results(RES_SENS_HEADER + "".join(
            f"{rid},work/out.txt,1.0,2.0,0.62,-2.92,4.92,10.0,2.0\n" for rid, _, _ in cases))
        proc = self.run_manifest(man)
        self.assertNotIn("Check 13 (two_c): multi-unit", proc.stdout)
        self.assertNotIn("Check 13 (three_c): multi-unit", proc.stdout)
        for rid in ("four_c", "twelve_c", "thirteen_c", "twentyone_c", "incidental_c",
                    "word_twentythree", "word_twentyone", "word_spaced"):
            self.assertIn(f"Check 13 ({rid}): multi-unit subsample row has no paired interaction", proc.stdout)

    def test_subsample_without_moments_and_family_without_baseline_warn(self):
        for name in ("p.diff",):
            (self.root / "work" / name).write_text("{}\n")
        (self.root / "work/m.json").write_text(MOMENTS_OK)
        man = (
            SENS_HEADER
            # the paper's own split and a split the review built look alike: WARN, never FAIL
            + "s_paper,F1,h,urban sample (Table 3),work/out.txt,NA,done,clean,rebuttal,,,,,,"
              "single-unit leave-one-out,subsample,,na,\n"
            + "s_ok,F1,h,rural sample,work/out.txt,NA,done,clean,rebuttal,,,work/m.json,,,"
              "single-unit leave-one-out,subsample,,na,\n"
            + "s_blocked,F1,h,coastal sample,NA,NA,BLOCKED,clean,rebuttal,,,,,,,subsample,,na,\n"
            # F2 has a review-built variant and no baseline row; F3's variant names a baseline elsewhere
            + "b1,F1,h,base,work/out.txt,NA,done,clean,verdict-bearing,,,,,,,baseline,,na,\n"
            + "v_f1,F1,h,drop Berlin,work/out.txt,NA,done,clean,rebuttal,b1,work/p.diff,work/m.json,,,,"
              "single_change,,pre_treatment,\n"
            + "v_f2,F2,h,drop Paris,work/out.txt,NA,done,clean,rebuttal,x9,work/p.diff,work/m.json,,,,"
              "single_change,,pre_treatment,\n"
            + "x9,F2,h,anchor,work/out.txt,NA,done,clean,rebuttal,,,,,,,correction,,na,\n"
            + "v_f3,chain-alignment,h,difference test,work/out.txt,NA,done,clean,rebuttal,b1,work/p.diff,"
              "work/m.json,,,,single_change,,pre_treatment,\n"
        )
        proc = self.run_manifest(man)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("WARN Check 13 (s_paper): subsample row with empty moments — if the review built "
                      "this split, Rule 6 requires its moments", proc.stdout)
        for quiet in ("s_ok", "s_blocked"):
            self.assertNotIn(f"({quiet})", proc.stdout)
        self.assertIn("WARN Check 13 (family F2): review-built row(s) v_f2 (variant_of filled) "
                      "but no `baseline` row", proc.stdout)
        self.assertNotIn("family F1", proc.stdout)
        self.assertNotIn("family chain-alignment", proc.stdout)
        self.assertIn("PASS — 0 fail(s), 2 warn(s)", proc.stdout)


class StatusAgreementTest(unittest.TestCase):
    """Check 14: the synthesis and the handoff give one answer to whether
    the run is finished."""

    def check(self, synthesis_status, handoff_status, synthesis=None, handoff=None):
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "SYNTHESIS.md").write_text(synthesis or (
                "# Synthesis\n\nReplication: OPEN\n\n## Status\n\n"
                f"**`{synthesis_status}`.** Every row is decided.\n\nopen because: Table 4 was not re-run\n\n"
                "## What the paper establishes\n\nINTERIM is not this.\n"))
            if handoff or handoff_status:
                (root / "HANDOFF.md").write_text(handoff or
                    f"status: {handoff_status}   # note\naudit: 2026-12-11\n")
            fails = []
            cm.status_agreement_check(root, fails)
            return fails

    UNSOUND = ("# Synthesis\n\n## Status\n\n`{status}`. {line}\n\n"
               "## Moves and rulings\n\n- Replication: OPEN before the audit.\n")

    def test_complete_handoff_over_an_unsound_review_fails(self):
        for line in ("Replication: UNSOUND", "`Replication: UNSOUND`", "- **Replication:** `UNSOUND`.",
                     "Deposit shipped · Replication: UNSOUND · F2 stands uncorrected"):
            fails = self.check(None, "COMPLETE", synthesis=self.UNSOUND.format(status="COMPLETE", line=line))
            self.assertEqual(len(fails), 1, (line, fails))
            self.assertIn("an audit cannot be COMPLETE while the review is UNSOUND: "
                          "correct the finding or lower the status", fails[0])
        # the list-item form of the handoff status is read too
        fails = self.check(None, None, synthesis=self.UNSOUND.format(status="COMPLETE", line="Replication: UNSOUND"),
                           handoff="- status: COMPLETE\n- audit: 2026-12-11\n")
        self.assertEqual(len(fails), 1, fails)
        # a rating printed above the first section, where older syntheses put it
        fails = self.check(None, "COMPLETE", synthesis="# Synthesis\n\n> **Replication: UNSOUND** (F2)\n\n"
                                                       "## Status\n\nCOMPLETE\n")
        self.assertEqual(len(fails), 1, fails)

    def test_unsound_is_allowed_below_complete_and_history_lines_are_ignored(self):
        syn = self.UNSOUND.format(status="INTERIM", line="Replication: UNSOUND")
        self.assertEqual(self.check(None, "INTERIM", synthesis=syn), [])
        for line in ("Replication: TRUSTWORTHY", "Replication: OPEN\nopen because: Table 4 needs restricted data"):
            syn = (self.UNSOUND.format(status="COMPLETE", line=line)
                   + "- Replication: UNSOUND was the rating before F2 was rebuilt.\n")
            self.assertEqual(self.check(None, "COMPLETE", synthesis=syn), [], line)

    def test_a_complete_handoff_over_an_open_review_needs_its_reason(self):
        for line, ok in (("Replication: OPEN", False),
                         ("Replication: OPEN\nopen because:", False),
                         ("Replication: OPEN\nopen because:\n\nDeposit shipped.", False),
                         ("Replication: OPEN, open because: said on the same line", False),
                         ("Replication: OPEN\nopen because: Table 4 was not re-run", True),
                         ("- **Replication:** `OPEN`\n- **Open because:** Table 4 was not re-run", True)):
            syn = self.UNSOUND.format(status="COMPLETE", line=line)
            fails = self.check(None, "COMPLETE", synthesis=syn)
            self.assertEqual(len(fails), 0 if ok else 1, (line, fails))
            if not ok:
                self.assertIn("with no line `open because:", fails[0])
            self.assertEqual(self.check(None, "INTERIM", synthesis=syn.replace("`COMPLETE`", "`INTERIM`")), [])
        # a reason given under another heading is not the review's current one
        fails = self.check(None, "COMPLETE", synthesis=self.UNSOUND.format(
            status="COMPLETE", line="Replication: OPEN") + "open because: an old reason\n")
        self.assertEqual(len(fails), 1, fails)

    def test_agreeing_statuses_pass(self):
        self.assertEqual(self.check("COMPLETE", "COMPLETE"), [])

    def test_disagreeing_statuses_fail(self):
        fails = self.check("INTERIM", "COMPLETE")
        self.assertEqual(len(fails), 1)
        self.assertIn("says INTERIM", fails[0])
        self.assertIn("HANDOFF.md says COMPLETE", fails[0])

    def test_no_handoff_yet_is_not_checked(self):
        self.assertEqual(self.check("INTERIM", None), [])

class SoundnessRecordTest(unittest.TestCase):
    """Check 15: exception-based soundness record (no 10-field boilerplate or stage-report chasing)."""
    SYN = ("# Synthesis\n\n## Status\nCOMPLETE\n\n## Design-level findings\n### D1. Coverage\n\n"
           "## Findings\n### F1. A slip\n### F2. Another\n")
    GOOD_EXC = ("## Overall assessment\nStatus: SOUND\n\nOpening section and lead ordering match.\n\n"
                "## Standing findings and claims\nAll findings (D1, F1, F2) and claims confirmed sound.\n")
    GOOD_FULL = ("### D1. Coverage\nruling: sound\n\n### F1. A slip\nruling: sound\n\n"
                 "### F2. Another\n**ruling:** `sound`\n")

    def _run(self, record, handoff="status: COMPLETE\n", synthesis=None, files=None):
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "work" / "audit").mkdir(parents=True)
            for rel, text in (files or {}).items():
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text)
            (root / "SYNTHESIS.md").write_text(synthesis or self.SYN)
            if handoff is not None:
                (root / "HANDOFF.md").write_text(handoff)
            if record is not None:
                (root / "work" / "audit" / "soundness.md").write_text(record)
            fails, warns = [], []
            cm.soundness_check(root, fails, warns)
            return fails, warns

    def test_exception_based_and_full_records_pass(self):
        self.assertEqual(self._run(self.GOOD_EXC), ([], []))
        self.assertEqual(self._run(self.GOOD_FULL), ([], []))

    def test_missing_or_empty_record_fails_a_complete_handoff(self):
        for rec in (None, ""):
            fails, _ = self._run(rec)
            self.assertTrue(any("missing or empty" in f for f in fails), fails)

    def test_no_record_and_no_complete_handoff_is_silent(self):
        self.assertEqual(self._run(None, handoff="status: INTERIM\n"), ([], []))
        self.assertEqual(self._run(None, handoff=None), ([], []))

    def test_open_top_status_or_open_ruling_fails_at_complete_and_warns_before(self):
        for rec, needle in (
                ("## Overall assessment\nStatus: NEEDS_REVISION\n", "overall status is `NEEDS_REVISION`"),
                ("## Overall assessment\nStatus: SOUND\n\n### D1. Coverage\nruling: rebuild\n", "open ruling `rebuild`"),
                ("## Overall assessment\nStatus: SOUND\n\n### F1. A slip\nruling: reword\n", "open ruling `reword`"),
                ("## Overall assessment\nStatus: SOUND\n\n### ADD. Missed point\nruling: add\n", "open ruling `add`"),
                ("## Overall assessment\nStatus: SOUND\n\n### F1. A slip\nruling: withdraw\n", "F1 is still in SYNTHESIS.md"),
                ("## Overall assessment\nStatus: SOUND\n\n### F1. A slip\nruling: bogus\n", "unrecognized ruling `bogus`")):
            fails, warns = self._run(rec)
            self.assertEqual((len(fails), warns), (1, []), (rec, fails, warns))
            self.assertIn(needle, fails[0])
            fails_pre, warns_pre = self._run(rec, handoff="status: INTERIM\n")
            self.assertEqual((fails_pre, len(warns_pre)), ([], 1), (rec, fails_pre, warns_pre))
            self.assertIn(needle, warns_pre[0])

    def test_resolved_line_or_updated_ruling_closes_item(self):
        for rec in (
                "## Overall assessment\nStatus: SOUND\n\n### D1. Coverage\nruling: rebuild\nresolved: rebuilt by verdict\n",
                "## Overall assessment\nStatus: SOUND\n\n### F1. A slip\nruling: reword\nruling: sound\n",
                "## Overall assessment\nStatus: SOUND\n\n### F9. Dropped\nruling: withdraw\n",
                "## Overall assessment\nStatus: SOUND\n\n### ADD. Missed point\nruling: withdraw\n",
                "## Overall assessment\nStatus: SOUND\n\n### Close call note\nJust prose, no ruling line.\n"):
            self.assertEqual(self._run(rec), ([], []), rec)

    def test_withdrawn_finding_remaining_in_old_stage_report_does_not_block(self):
        rec = "## Overall assessment\nStatus: SOUND\n\n### CH1. Split margin\nruling: withdraw\n\n### C4. A slip\nruling: withdraw\n"
        files = {"analysis/claims/chain-map.md": "# Chain map\n\n## Findings\n### CH1. Split margin\n",
                 "review/code-and-data-REPORT.md": "## Findings\n### C4. A slip\n",
                 "review/investigate-REPORT.md": "## Findings\n### INV1. Old lead\n"}
        self.assertEqual(self._run(rec, files=files), ([], []))


class FinishedFilesTest(unittest.TestCase):
    """Check 16 (files a COMPLETE handoff rests on) and Check 17 (stray blocks)."""
    REPORTS = ("review/paper-REPORT.md", "review/code-and-data-REPORT.md", "review/claims-REPORT.md")
    CD = "analysis/code-and-data/"
    ARTEFACTS = ("analysis/paper/drift-table.md", "analysis/paper/robustness-claims.csv", CD + "formula-map.csv",
                 CD + "battery-manifest.csv", CD + "results.csv", CD + "source-coverage.csv", CD + "module-walk.md",
                 "analysis/claims/chain-map.md", "analysis/claims/claim-ledger.csv")

    def _run(self, absent=(), handoff="status: COMPLETE\n", fails=(), challenge="review/challenge-REPORT-CL01.md"):
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for rel in ("SYNTHESIS.md", *self.REPORTS, challenge, *self.ARTEFACTS):
                if rel not in absent:
                    (root / rel).parent.mkdir(parents=True, exist_ok=True)
                    (root / rel).write_text("x\n")
            (root / "HANDOFF.md").write_text(handoff)
            fails, warns = list(fails), []
            cm.finished_files_check(root, fails, warns, cm.DEFAULTS["manifest"], cm.DEFAULTS["results"])
            return fails, warns

    def test_a_finished_job_is_quiet(self):
        self.assertEqual(self._run(), ([], []))
        self.assertEqual(self._run(challenge="review/challenge-REPORT.md"), ([], []))

    def test_each_missing_report_fails_and_only_when_complete(self):
        for rel in ("SYNTHESIS.md", *self.REPORTS, "review/challenge-REPORT-CL01.md"):
            fails, warns = self._run(absent=(rel,))
            self.assertEqual((len(fails), warns), (1, []), (rel, fails))
            self.assertIn("review/challenge-REPORT*.md" if "challenge" in rel else rel, fails[0])
            self.assertEqual(self._run(absent=(rel,), handoff="status: INTERIM\n"), ([], []))

    def test_each_missing_artefact_warns_unless_another_check_failed_it(self):
        for rel in self.ARTEFACTS:
            fails, warns = self._run(absent=(rel,))
            self.assertEqual((fails, len(warns)), ([], 1), rel)
            self.assertIn(rel, warns[0])
            before = [f"{rel} missing — already said"]
            self.assertEqual(self._run(absent=(rel,), fails=before), (before, []))

    def test_whole_script_names_missing_stages_once(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_completeness(root)
            (root / "work").mkdir(); (root / "work/out.txt").write_text("ok\n")
            cd = root / self.CD
            (cd / "battery-manifest.csv").write_text(MANIFEST.format(artifact="work/out.txt"))
            (cd / "results.csv").write_text(RESULTS_OK)
            (root / "SYNTHESIS.md").write_text("# S\n\n## Status\nCOMPLETE\nReplication: TRUSTWORTHY\n")
            (root / "HANDOFF.md").write_text("status: COMPLETE\n")
            out = subprocess.run([sys.executable, str(SCRIPT), "--root", d], capture_output=True, text=True).stdout
        self.assertIn("FAIL review/challenge-REPORT*.md absent", out)
        self.assertIn("WARN analysis/paper/drift-table.md absent", out)
        self.assertEqual(sum("chain-map.md" in l for l in out.splitlines()), 1, out)
        self.assertEqual(sum("claim-ledger.csv" in l for l in out.splitlines()), 1, out)

    def test_finding_blocks_outside_a_findings_section_warn(self):
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root / "review").mkdir()
            (root / "review/code-and-data-REPORT.md").write_text(
                "# R\n\n## Findings\n### C1. Fine\n\n## Data audit\n### C2. Stray\n### CL01. About a claim\n### Coverage\n")
            (root / "review/claims-REPORT.md").write_text("## Main findings\n### L1. Fine\n")
            (root / "review/challenge-REPORT.md").write_text("## (a) Rulings\n### C1. STANDS\n")
            warns = []
            cm.stray_findings_check(root, warns)
        self.assertEqual(len(warns), 1, warns)
        self.assertIn("review/code-and-data-REPORT.md: finding block(s) outside a Findings section: C2 (line 7) —", warns[0])

    def _coverage(self, text):
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root / self.CD).mkdir(parents=True)
            if text is not None:
                (root / self.CD / "source-coverage.csv").write_text(text)
            warns = []
            cm.source_coverage_check(root, warns)
            return warns

    def test_source_coverage_status_words(self):
        """Check 18: `coverage_status` holds one of the five words, alone; a WARN otherwise."""
        head = (SCRIPT.parents[1] / "assets/source-coverage.csv").read_text().strip().split(",")
        def table(*rows):
            return "\n".join([",".join(head)] + [
                ",".join({"variable": v, "coverage_status": s}.get(c, "x") for c in head) for v, s in rows]) + "\n"
        good = ("SOURCE_CHECKED", "PARTIAL", "INTERNAL_ONLY", "BLOCKED", "NOT_APPLICABLE")
        self.assertEqual(self._coverage(table(*((f"v{i}", s) for i, s in enumerate(good)))), [])
        self.assertEqual(self._coverage(table()), [])
        self.assertEqual(self._coverage(None), [])                  # its absence is check 16's
        warns = self._coverage(table(("gdp", "PARTIAL"), ("pop", "CHECKED"), ("wage", ""), ("", "partial - p. 3")))
        self.assertEqual(len(warns), 1, warns)
        self.assertTrue(warns[0].endswith(": pop (`CHECKED`), wage (empty), row 5 (`partial - p. 3`)"), warns)
        self.assertNotIn("gdp", warns[0])
        self.assertIn("no `coverage_status` column", self._coverage("variable,status\ngdp,PARTIAL\n")[0])

    def test_source_coverage_only_warns_in_the_whole_script(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_completeness(root)
            (root / "work").mkdir(); (root / "work/out.txt").write_text("ok\n")
            cd = root / self.CD
            (cd / "battery-manifest.csv").write_text(MANIFEST.format(artifact="work/out.txt"))
            (cd / "results.csv").write_text(RESULTS_OK)
            (cd / "source-coverage.csv").write_text("variable,coverage_status\ngdp,verified\n")
            r = subprocess.run([sys.executable, str(SCRIPT), "--root", d], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("WARN analysis/code-and-data/source-coverage.csv: coverage_status not one of", r.stdout)


class MomentsAndExemptionTest(unittest.TestCase):
    """Check 4 & Check 6: moments validation (including automatic N = 1 single-figure handling) and not-run validity."""
    HEAD = ("id,family,hypothesis,spec,artifact,seed,state,validity,row_role,variant_of,patch,moments,"
            "variant_class,stacked_from,causal_timing,perturbation_group,notes\n"
            "B0,F1,h,base,work/out.txt,NA,done,clean,verdict-bearing,,,,baseline,,na,,\n")
    RES = ("spec_id,artifact,estimate,std_error,p_value\nB0,work/out.txt,0.09,0.04,0.02\n"
           "V1,work/out.txt,0.05,0.045,0.3\n")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write_completeness(self.root)
        (self.root / "work").mkdir()
        (self.root / "work/out.txt").write_text("ok\n")

    def tearDown(self):
        self.tmp.cleanup()

    def _out(self, row, results=None):
        (self.root / "work/p.diff").write_text("--- a\n+++ b\n")
        cd = self.root / "analysis/code-and-data"
        (cd / "battery-manifest.csv").write_text(self.HEAD + row)
        (cd / "results.csv").write_text(results or self.RES)
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root)],
                              capture_output=True, text=True).stdout

    MOMENTS_ROW = "V1,F1,h,s,work/out.txt,NA,{st},{val},verdict-bearing,{of},{patch},work/m.json,{vc},,na,,\n"

    def moments_out(self, text, of="B0", st="done", vc="correction"):
        p = self.root / "work/m.json"
        p.unlink(missing_ok=True)
        if text is not None:
            p.write_text(text)
        return self._out(self.MOMENTS_ROW.format(of=of, st=st, vc=vc, patch="work/p.diff" if of else "",
                                                 val="clean" if st == "done" else "not-run"))

    @staticmethod
    def moments(**variant):
        data = json.loads(MOMENTS_OK)
        data["variant"].update({f"outcome_{k}": v for k, v in variant.items()})
        return json.dumps(data)

    def test_a_moments_file_that_records_nothing_fails(self):
        template = (SCRIPT.parent.parent / "assets/moments.json").read_text()
        for text, needle in ((template, "is the unfilled template"),
                             ("{not json", "cannot be read as JSON"),
                             ("", "cannot be read as JSON"),
                             ("[1, 2]", "has no `baseline` and `variant` blocks"),
                             (self.moments(n=None), "has no value for variant.outcome_n"),
                             (self.moments(sd="NaN"), "has no value for variant.outcome_sd"),
                             (MOMENTS_OK.replace('"outcome_min": 0, ', "", 1), "has no value for baseline.outcome_min")):
            for of, vc in (("B0", "correction"), ("", "subsample")):        # a repair, and a split the review built
                out = self.moments_out(text, of=of, vc=vc)
                self.assertIn("FAIL V1: moments 'work/m.json' " + needle, out)
        self.assertEqual(self.moments_out(None).count("moments 'work/m.json' missing"), 1)
        self.assertEqual(self.moments_out(None, of="", vc="subsample").count("moments 'work/m.json' missing"), 1)
        # nothing was computed for a blocked row, and a superseded one is history
        for st in ("BLOCKED", "superseded"):
            self.assertNotIn("m.json", self.moments_out(template, st=st))

    def test_a_filled_moments_file_warns_on_n_and_range_as_well_as_the_mean(self):
        for variant, needle in (({}, None), ({"n": 800}, None), ({"n": 1200}, None),
                                ({"n": 799}, "N goes from 1000 to 799"), ({"n": 1201}, "N goes from 1000 to 1201"),
                                ({"min": -2, "max": 12}, None),               # just one baseline SD outside
                                ({"min": -2.1}, "variant outcome minimum -2.1 outside the baseline's range [0, 10]"),
                                ({"max": 12.1}, "variant outcome maximum 12.1 outside"),
                                ({"mean": 250}, "variant outcome mean 250 is 50× baseline 5")):
            out = self.moments_out(self.moments(**variant))
            self.assertNotIn("FAIL V1", out)
            self.assertEqual("WARN V1:" in out, needle is not None, (variant, out))
            if needle:
                self.assertIn("WARN V1: " + needle, out)

    def test_moments_exemption_is_accepted_only_word_for_word(self):
        for cell, ok in (("exempt: sample and outcome unchanged", True),
                         ("  Exempt: Sample and Outcome Unchanged ", True),
                         ("exempt", False), ("exempt: sample unchanged", False), ("", False)):
            out = self._out(f"V1,F1,h,s,work/out.txt,NA,done,clean,verdict-bearing,B0,work/p.diff,{cell},correction,,na,,\n")
            self.assertEqual("FAIL V1:" not in out, ok, (cell, out))
        # the patch is still owed
        out = self._out("V1,F1,h,s,work/out.txt,NA,done,clean,verdict-bearing,B0,,"
                        "exempt: sample and outcome unchanged,correction,,na,,\n")
        self.assertIn("FAIL V1: variant of B0 has no patch", out)

    def test_single_figure_outcome_with_n_equal_1_needs_no_notes_incantation(self):
        def single(n=1, **gone):
            data = {side: {"outcome_mean": mean, "outcome_sd": None, "outcome_min": None,
                           "outcome_max": None, "outcome_n": n}
                    for side, mean in (("baseline", 2000), ("variant", 1700))}
            data["variant"].update(gone)
            return json.dumps(data)

        row = self.MOMENTS_ROW.rstrip("\n")
        for text, needle in (
                (single(n=1), None),
                (single(n=1, outcome_mean=None), "has no value for variant.outcome_mean"),
                (single(n=40), "has no value for baseline.outcome_sd"),
                ((SCRIPT.parent.parent / "assets/moments.json").read_text(), "is the unfilled template")):
            (self.root / "work/m.json").write_text(text)
            out = self._out(row.format(of="B0", st="done", vc="correction", patch="work/p.diff", val="clean") + "\n")
            self.assertEqual("FAIL V1:" in out, needle is not None, (text, out))
            if needle:
                self.assertIn("FAIL V1: moments 'work/m.json' " + needle, out)

    def test_not_run_validity_is_for_rows_never_computed(self):
        row = "V1,F1,h,s,NA,NA,{st},not-run,verdict-bearing,,,,single_change,,na,,{notes}\n"
        for st, notes, ok in (("BLOCKED", "error: file missing", True),
                              ("NOT_APPLICABLE", "no panel dimension", True),
                              ("done", "", False),
                              ("done", "read from logs, not re-run", True)):
            out = self._out(row.format(st=st, notes=notes))
            self.assertEqual("validity=not-run on a row whose state is done" not in out, ok, (st, out))
            self.assertNotIn("'validity'", out, out)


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
        # Prefixed spec_id matched properly (not falling back to B1) and no Check 13 warning
        for rid in ("CL-T1", "CL-T1b"):
            self.assertNotIn(f"Check 13 ({rid})", proc.stdout)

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
        self.assertIn("provisional row(s) CL02 awaiting verdict re-run", proc.stdout)
        # Once HANDOFF.md says COMPLETE, a lingering provisional row MUST fail
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\naudit: 2026-12-12\n")
        proc2 = self.run_manifest()
        self.assertEqual(proc2.returncode, 1, proc2.stdout)
        self.assertIn("provisional row(s) CL02 cannot remain while HANDOFF.md status is COMPLETE", proc2.stdout)
        # So must a row still marked INTERIM: a feasible test is unrun
        cl_path = cl / "claim-ledger.csv"
        cl_path.write_text(cl_path.read_text().replace("narrower,reach,provisional",
                                                       "narrower,reach,INTERIM: placebo dates still to run"))
        proc3 = self.run_manifest()
        self.assertEqual(proc3.returncode, 1, proc3.stdout)
        self.assertIn("INTERIM row(s) CL02 cannot remain while HANDOFF.md status is COMPLETE", proc3.stdout)
        self.assertNotIn("provisional row(s)", proc3.stdout)
        (self.root / "HANDOFF.md").write_text("status: INTERIM\n")
        self.assertNotIn("INTERIM row(s)", self.run_manifest().stdout)

    def test_claim_ledger_and_manifest_overflow_columns_fail(self):
        cd = self.root / "analysis/code-and-data"
        cl = self.root / "analysis/claims"; cl.mkdir(parents=True, exist_ok=True)
        (cd / "battery-manifest.csv").write_text(
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
            "variant_class,stacked_from,causal_timing,perturbation_group\n"
            "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,baseline,,na,\n"
        )
        (cd / "results.csv").write_text("spec_id,artifact,estimate,std_error\nc1,work/out.txt,1.0,0.1\n")
        (cl / "chain-map.md").write_text("# Chain map\nStatus: NOT_APPLICABLE — single equation\n")
        # Unquoted comma in trailing evidence field creates DictReader None overflow column
        (cl / "claim-ledger.csv").write_text(
            "claim_id,claim,centrality,holds,ground,evidence\n"
            "CL01,Main claim,headline,holds,none,Table 1, extra unquoted comma\n"
        )
        proc = self.run_manifest()
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("overflow column", proc.stdout)
        # Same for battery-manifest.csv
        (cl / "claim-ledger.csv").write_text(
            "claim_id,claim,centrality,holds,ground,evidence\n"
            'CL01,Main claim,headline,holds,none,"Table 1, quoted"\n'
        )
        (cd / "battery-manifest.csv").write_text(
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
            "variant_class,stacked_from,causal_timing,perturbation_group\n"
            "c1,F1,h1,s1,work/out.txt,NA,done,clean,verdict-bearing,baseline,,na,,extra\n"
        )
        proc2 = self.run_manifest()
        self.assertEqual(proc2.returncode, 1, proc2.stdout)
        self.assertIn("overflow column", proc2.stdout)

    def test_check13_skips_mismatched_estimand_or_unit_fallback_and_zscore_moments(self):
        cd = self.root / "analysis/code-and-data"
        (self.root / "work/m_z.json").write_text(
            '{"baseline": {"outcome_mean": 0.00074, "outcome_sd": 1.0, "outcome_min": -2, "outcome_max": 2, "outcome_n": 100}, '
            '"variant": {"outcome_mean": -0.026, "outcome_sd": 0.98, "outcome_min": -2, "outcome_max": 2, "outcome_n": 99}}\n'
        )
        (self.root / "work/p.diff").write_text("--- a\n+++ b\n")
        (cd / "battery-manifest.csv").write_text(
            "id,family,hypothesis,spec,artifact,seed,state,validity,row_role,"
            "variant_of,patch,moments,variant_class,stacked_from,causal_timing,perturbation_group\n"
            "b1,F1,h,base,work/out.txt,NA,done,clean,verdict-bearing,,,,baseline,,na,\n"
            "v_diff_est,F1,h,alt outcome,work/out.txt,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,\n"
            "v_diff_unit,F1,h,alt unit,work/out.txt,NA,done,clean,verdict-bearing,,,,single_change,,pre_treatment,\n"
            "v_zscore,F1,h,drop Berlin,work/out.txt,NA,done,clean,verdict-bearing,b1,work/p.diff,work/m_z.json,single_change,,pre_treatment,\n"
        )
        (cd / "results.csv").write_text(
            "spec_id,estimand_id,scale_unit,artifact,estimate,std_error,p_value,published_estimate,published_se\n"
            "b1,T3_total,pct_share,work/out.txt,0.214,0.060,0.001,0.214,0.060\n"
            "v_diff_est,PAN_B02,pct_share,work/out.txt,0.44,4.0,0.91,,\n"
            "v_diff_unit,T3_total,log_points,work/out.txt,0.20,0.15,0.18,,\n"
            "v_zscore,T3_total,pct_share,work/out.txt,0.20,0.05,0.001,0.214,0.060\n"
        )
        proc = self.run_manifest()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        # No numeric flag against a baseline in another estimand or unit
        for rid in ("v_diff_est", "v_diff_unit"):
            self.assertNotIn(f"Check 13 ({rid})", proc.stdout)
        self.assertNotIn("v_zscore: variant outcome mean", proc.stdout)


class ChainTableAndV010Test(unittest.TestCase):
    """Chain-map table parsing and v0.10.1 investigate stage gates."""

    MAP = ("## Status\nCOMPLETE\n\n## Causal chain\n1. X raises M (p. 3).\n2. M raises Y (p. 9).\n\n"
           "## Joint-by-joint alignment\n| Joint | Links bridged | Check | Evidential basis | Verdict | Evidence |\n"
           "|---|---|---|---|---|---|\n| J1 | 1 → 2 | same units | tested | connects | log |\n\n"
           "## Joined-up chain assessment\nThe links connect.\n")

    def _run(self, joints=None):
        import sys, tempfile, pathlib
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            p = root / cm.CHAIN_MAP
            p.parent.mkdir(parents=True)
            text = self.MAP
            if joints:
                text = text.replace("| J1 | 1 → 2 | same units | tested | connects | log |\n", joints)
            p.write_text(text, encoding="utf-8")
            fails, warns = [], []
            cm.chain_map_check(root, True, fails, warns)
            return fails, warns

    def test_no_transmission_regex_warning_needed(self):
        self.assertEqual(self._run(), ([], []))

    def test_only_tables_with_joint_ids_are_read_as_joints(self):
        joint = "| J1 | 1 → 2 | same units | tested | connects | log |\n"
        shares = "\n| Region | Share of variation |\n|---|---|\n| North | 0.7 |\n| South | 0.3 |\n"
        self.assertEqual(self._run(joint + shares), ([], []))
        fails, _ = self._run(joint + "| J2 | 2 → 3 | split | unclear | diverges | log |\n" + shares)
        self.assertEqual(len(fails), 1)
        self.assertTrue(fails[0].endswith(": J2"), fails)

    def test_a_joint_table_without_ids_is_said_not_to_be_read(self):
        fails, warns = self._run("| Link 1 | 1 → 2 | same units | tested | connects | log |\n")
        self.assertEqual(fails, [])
        self.assertEqual(len(warns), 1, warns)
        self.assertIn("no table under '## Joint-by-joint alignment' has joint ids", warns[0])

    def test_rival_routes_are_not_read_as_joints(self):
        rival = ("| J1 | 1 → 2 | same units | tested | connects | log |\n\n## Rival routes\n"
                 "- Balance on rainfall: shows a gap of 0.2 SD.\n\n"
                 "| Route | What it shows |\n|---|---|\n| J9 | not separable |\n")
        self.assertEqual(self._run(rival), ([], []))

    def test_investigate_stage_gates_v010(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for rel in ("SYNTHESIS.md", *cm.STAGE_REPORTS, "review/challenge-REPORT.md", *cm.ARTEFACTS,
                        cm.DEFAULTS["manifest"], cm.DEFAULTS["results"]):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("x\n")
            (root / "HANDOFF.md").write_text("status: COMPLETE\n")
            # Pre-0.10 run passes without investigate-REPORT.md
            (root / "00_INTAKE.md").write_text("Suite version: 0.9.24\n")
            fails, warns = [], []
            cm.finished_files_check(root, fails, warns, cm.DEFAULTS["manifest"], cm.DEFAULTS["results"])
            self.assertEqual((fails, warns), ([], []))
            # v0.10.1 run requires review/investigate-REPORT.md
            (root / "00_INTAKE.md").write_text("Suite version: 0.10.1\n")
            fails, warns = [], []
            cm.finished_files_check(root, fails, warns, cm.DEFAULTS["manifest"], cm.DEFAULTS["results"])
            self.assertEqual(len(fails), 1)
            self.assertIn("review/investigate-REPORT.md", fails[0])
            # Adding investigate-REPORT.md clears Check 16 and warns on stray findings
            (root / "review/investigate-REPORT.md").write_text(
                "# Investigate\n\n## Findings\n### INV1. Real bug\n\n## Threads checked and cleared\n### INV2. Stray\n")
            fails, warns = [], []
            cm.finished_files_check(root, fails, warns, cm.DEFAULTS["manifest"], cm.DEFAULTS["results"])
            self.assertEqual((fails, warns), ([], []))
            cm.stray_findings_check(root, warns)
            self.assertEqual(len(warns), 1)
            self.assertIn("INV2", warns[0])


if __name__ == "__main__":
    unittest.main()
