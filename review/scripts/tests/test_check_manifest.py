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
        # the one warning lists the holding row whose test names no manifest row
        self.assertIn("WARN analysis/claims/claim-ledger.csv: " + self.NO_ROW + " CL03 — nothing here checked "
                      "those tests", proc.stdout)
        self.assertIn("PASS — 0 fail(s), 1 warn(s)", proc.stdout)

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


    NO_ROW = "`test:` names no battery-manifest row on"

    def ledger_check(self, unchecked=False):
        """(fails, warns) of the claim-ledger check alone, without a subprocess.
        The line that lists the rows whose `test:` names no manifest row is
        left out of the warnings unless `unchecked` asks for it."""
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        fails, warns = [], []
        cm.claim_ledger_check(self.root, fails, warns)
        return fails, [w for w in warns if unchecked or self.NO_ROW not in w]

    def test_untested_here_fails_on_a_headline_row_only(self):
        base = LEDGER_KIND.splitlines(keepends=True)
        for i, ok in ((2, False), (3, True)):
            rows = list(base)
            rows[i] = rows[i].replace("settled", "untested-here")
            self.assertIn("untested-here", rows[i])
            self.write_claims("".join(rows), None)
            proc = self.run_manifest(self.CLEAN)
            self.assertEqual(proc.returncode, 0 if ok else 1, proc.stdout)
            self.assertEqual("a headline claim with a feasible test unrun is `INTERIM`" in proc.stdout, not ok)

    def test_kind_column_only_warns_before_the_handoff_is_complete(self):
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

    def test_a_holds_row_names_the_test_it_could_have_failed(self):
        entry = "test: rival channel added; work/out.txt"
        self.assertIn(entry, LEDGER_KIND)
        for evidence, ok in (
                ("Test: placebo (work/logs/p.log)", True),
                ("\"Deciding level: state, CV3; **test:** placebo dates\"", True),
                ("\"CV3 at the state level\ntest: Table 2 recomputed from the printed counts (p. 14)\"", True),
                ("nothing was run", False), ("test:", False), ("test: ; work/out.txt", False),
                ("the latest: work/out.txt", False), ("no test: was run", False)):
            self.write_claims(LEDGER_KIND.replace(entry, evidence), None)
            (self.root / "HANDOFF.md").unlink(missing_ok=True)
            needle = "analysis/claims/claim-ledger.csv CL03: graded 'holds' with no `test:`"
            fails, warns = self.ledger_check()
            self.assertEqual(fails, [])
            self.assertEqual(any(needle in w for w in warns), not ok, (evidence, warns))
            (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
            fails, warns = self.ledger_check()
            self.assertEqual(warns, [])
            self.assertEqual(any(needle in f for f in fails), not ok, (evidence, fails))
        # a peripheral row owes no entry, and a row that does not hold is not asked for one
        self.write_claims(LEDGER_KIND.replace(entry, "none").replace(
            "p. 20,supporting,", "p. 20,peripheral,"), None)
        self.assertFalse(any("no `test:` entry" in m for m in sum(self.ledger_check(), [])))

    def holding_faults(self, evidence="test: rival channel added; work/out.txt", kind="association or prediction",
                       status="settled", centrality="supporting", manifest=""):
        """CL03 graded `holds` with these cells: (FAILs under COMPLETE, WARNs before it) that name it."""
        text = LEDGER_KIND.replace("test: rival channel added; work/out.txt", f'"{evidence}"').replace(
            "p. 20,supporting,association or prediction", f"p. 20,{centrality},{kind}").replace(
            "stands,none,none,no,settled", f"stands,none,none,no,{status}")
        self.write_claims(text, None)
        (self.d / "battery-manifest.csv").write_text(HEADER + manifest)
        got = []
        for handoff in ("COMPLETE", "INTERIM"):
            (self.root / "HANDOFF.md").write_text(f"status: {handoff}\n")
            got.append([[m for m in side if " CL03: " in m] for side in self.ledger_check()])
        (cf, cw), (wf, ww) = got
        self.assertEqual((cw, wf), ([], []))
        self.assertEqual(cf, ww)                # the same words, a WARN until the hand-off is COMPLETE
        return cf

    def test_a_holds_row_needs_a_known_kind(self):
        for kind in ("", "vibes", "causal"):
            faults = self.holding_faults(kind=kind)
            self.assertEqual(len(faults), 1, faults)
            self.assertIn("one of {causal effect,", faults[0])
        self.assertEqual(self.holding_faults(kind="Description"), [])
        self.assertEqual(self.holding_faults(kind="", centrality="peripheral"), [])
        # a ledger with no `kind` column gives no kind either
        self.write_claims(LEDGER_NEW, None)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        fails, _ = self.ledger_check()
        self.assertEqual(len([f for f in fails if "CL03: empty kind" in f]), 1, fails)
        # a row that does not hold is only warned, COMPLETE or not
        self.write_claims(LEDGER_KIND.replace("Measurement", "vibes"), None)
        fails, warns = self.ledger_check()
        self.assertEqual((fails, len(warns)), ([], 1))
        self.assertIn("CL02: kind='vibes' not one of", warns[0])

    def test_none_owed_is_refused_whatever_the_kind(self):
        # Every kind owes a test: for an interpretation or a description it is
        # the comparison with the paper's own results and sources.
        for kind in ("causal effect", "Measurement", "model result", "description", "argued interpretation",
                     "association or prediction"):
            for evidence in (f"test: none owed ({kind})", "Table 2; **test:** None owed (a conjecture)",
                             "test: none-owed"):
                faults = self.holding_faults(evidence, kind)
                self.assertEqual(len(faults), 1, (kind, evidence, faults))
                self.assertIn("graded 'holds' on `test: none owed` — every kind of claim owes a test", faults[0])
        # the words elsewhere in a real entry are not the entry
        self.assertEqual(self.holding_faults("test: sources opened (pp. 4-9); none owed more", "description"), [])

    def test_a_holds_row_cannot_be_untested(self):
        for status in ("untested", "untested-here", "INTERIM"):
            faults = [f for f in self.holding_faults(status=status) if "has been tested" in f]
            self.assertEqual(len(faults), 1, status)
        # a missing source is not a missing test
        for status in ("unverifiable", "unverified-here"):
            self.assertEqual([f for f in self.holding_faults(status=status) if "has been tested" in f], [], status)
        self.assertEqual(self.holding_faults(status="settled"), [])
        self.assertEqual(self.holding_faults(status="untested", centrality="peripheral"), [])
        # a claim that does not hold may be untested
        self.write_claims(LEDGER_KIND.replace("disclosed assumption,yes,settled", "disclosed assumption,yes,untested"), None)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        self.assertEqual(self.ledger_check(), ([], []))

    def test_a_test_entry_naming_only_rows_that_are_no_valid_test_is_refused(self):
        row = "{},F1,h,s,work/out.txt,NA,done,{},verdict-bearing,,\n"
        man = "".join(row.format(*r) for r in (("D2", "invalid"), ("D3", "unvalidated"), ("D4", "not-run"),
                                               ("D5", "clean"), ("D2:alt", "clean")))
        for evidence, ok in (("test: D2", False), ("test: placebo dates (d2, D3 and D4)", False),
                             ("test: D2, D5", True), ("test: D5", True), ("test: D2:alt", True),
                             ("test: placebo in work/logs/D2.log", False),
                             # only the entry is read, and only whole ids that the manifest holds
                             ("test: placebo dates; D2 was dropped", True), ("D2; test: D5", True),
                             ("test: D22", True), ("test: D2b", True), ("test: placebo dates, Table 3", True)):
            faults = self.holding_faults(evidence, manifest=man)
            self.assertEqual(len(faults), 0 if ok else 1, (evidence, faults))
            if not ok:
                self.assertIn("(invalid)" if "2" in evidence else "", faults[0])
        self.assertEqual(self.holding_faults("test: D2", manifest=man, centrality="peripheral"), [])

    def test_a_test_entry_naming_only_rows_the_claim_did_not_pass_is_refused(self):
        # Undecided, adverse, `rebuttal`, and baseline rows can all be read from the manifest.
        head = HEADER.rstrip("\n") + ",variant_class,notes\n"
        row = '{},F1,h,s,work/out.txt,NA,done,clean,{},,,{},"{}"\n'
        man = "".join(row.format(*r) for r in (
            ("T1", "verdict-bearing", "single_change", "matters: 0.5; movement: -0.2 [-0.9, 0.4]; case: cannot separate"),
            ("T2", "verdict-bearing", "single_change", "matters: 0.5; movement: -0.9 [-1.1, -0.7]; case: moved towards zero"),
            ("T3", "rebuttal", "single_change", "matters: 0.5; movement: 0.0 [-0.1, 0.1]; case: stable"),
            ("T4", "verdict-bearing", "baseline", ""),
            ("T5", "verdict-bearing", "single_change", "matters: 0.5; movement: -1.3 [-1.6, -1.1]; case: moved across zero"),
            ("T6", "verdict-bearing", "external_data", "matters: a change of sign; change: 0.1 to -0.2; case: claim reversed"),
            ("T7", "verdict-bearing", "external_data", "matters: the size stated; change: 0.4 to 0.1; case: claim narrowed"),
            ("P1", "verdict-bearing", "single_change", "matters: 0.5; movement: 0.0 [-0.1, 0.1]; case: stable"),
            ("P2", "verdict-bearing", "single_change", "matters: 0.5; movement: 0.9 [0.7, 1.1]; case: moved away from zero"),
            ("P3", "verdict-bearing", "external_data", "matters: a change of sign; change: 0.1 to 0.2; case: claim unaltered"),
            ("P4", "verdict-bearing", "correction", ""),
            ("P5", "verdict-bearing", "single_change", "")))           # no record of its case yet
        for evidence, reason in (("test: T1", "T1 (cannot separate)"),
                                 ("test: T2", "T2 (moved towards or across zero)"),
                                 ("test: T3", "T3 (rebuttal)"),
                                 ("test: T4", "T4 (baseline: a reproduction, not a test)"),
                                 ("test: T5", "T5 (moved towards or across zero)"),
                                 ("test: T6", "T6 (claim reversed)"), ("test: T7", "T7 (claim narrowed)"),
                                 ("test: added control (T1), placebo (T3) and the printed cell (T4)",
                                  "T1 (cannot separate), T3 (rebuttal), T4 (baseline: a reproduction, not a test)"),
                                 # one row the claim passed is enough, and an entry naming no row is not failed
                                 ("test: T1, T2 and P1", None), ("test: P2", None), ("test: P3", None),
                                 ("test: P4", None), ("test: placebo dates, Table 3", None),
                                 # a test row with no record of its case is the packet's "not tested"
                                 ("test: P5", "P5 (no recorded case)"),
                                 ("test: T1 and P5", "T1 (cannot separate), P5 (no recorded case)")):
            text = LEDGER_KIND.replace("test: rival channel added; work/out.txt", f'"{evidence}"')
            self.write_claims(text, None)
            (self.d / "battery-manifest.csv").write_text(head + man)
            (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
            faults = [f for f in self.ledger_check()[0] if " CL03: " in f]
            self.assertEqual(len(faults), 1 if reason else 0, (evidence, faults))
            if reason:
                self.assertIn("graded 'holds' on `test:` rows none of which is a test the claim passed: "
                              + reason + " — name the test the claim could have failed and did not", faults[0])
        # a reproduction is the test a description owes, and of no other kind
        for kind, ok in (("description", True), ("causal effect", False), ("measurement", False),
                         ("model result", False)):
            text = LEDGER_KIND.replace("test: rival channel added; work/out.txt", "test: T4").replace(
                "p. 20,supporting,association or prediction", f"p. 20,supporting,{kind}")
            self.write_claims(text, None)
            # whatever role the reproduction carries
            for role in ("verdict-bearing", "rebuttal"):
                (self.d / "battery-manifest.csv").write_text(head + man.replace(
                    "T4,F1,h,s,work/out.txt,NA,done,clean,verdict-bearing", f"T4,F1,h,s,work/out.txt,NA,done,clean,{role}"))
                faults = [f for f in self.ledger_check()[0] if " CL03: " in f]
                self.assertEqual(faults == [], ok, (kind, role))
                if not ok:
                    self.assertIn("T4 (baseline: a reproduction, not a test)", faults[0])

    def test_a_test_entry_is_read_beside_the_estimates(self):
        # Baseline 2.2 (SE 1.0): the half-width of its interval is 1.96.
        head = HEADER.rstrip("\n") + ",variant_class,notes\n"
        row = '{},F1,h,s,work/{}.txt,NA,done,clean,verdict-bearing,,,{},"{}"\n'
        gone = "matters: 1.1; movement: -0.8 [-1.0, -0.6]; case: {}"
        man = "".join(row.format(rid, rid, vc, notes) for rid, vc, notes in (
            ("B0", "baseline", ""),
            ("L1", "single_change", gone.format("stable")),             # 1.4 remains: the effect is lost
            ("L2", "single_change", gone.format("cannot separate")),
            ("K1", "single_change", "matters: 1.1; movement: -0.5 [-0.8, -0.2]; case: stable"),   # 1.7 remains
            ("M1", "single_change", "matters: 0.5; movement: -0.8 [-1.0, -0.6]; case: moved"),
            ("M2", "single_change", "matters: 0.5; movement: 0.8 [0.6, 1.0]; case: moved"),
            ("INF", "inference", ""), ("PL", "", "")))
        res = ("spec_id,artifact,estimate,std_error,p_value\nB0,work/B0.txt,2.2,1.0,0.03\n"
               "L1,work/L1.txt,1.4,1.0,0.16\nL2,work/L2.txt,1.4,1.0,0.16\nK1,work/K1.txt,1.7,1.0,0.09\n"
               "M1,work/M1.txt,1.4,1.0,0.16\nM2,work/M2.txt,3.0,1.0,0.003\n"
               "INF,work/INF.txt,2.2,1.6,0.18\nPL,work/PL.txt,3.0,0.5,0.0001\n")
        (self.d / "results.csv").write_text(res)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        for kind, evidence, reason in (
                ("causal effect", "test: L1", "L1 (recorded stable, but the effect is lost)"),
                ("association or prediction", "test: L1", "L1 (recorded stable, but the effect is lost)"),
                ("measurement", "test: L1", None),          # not a kind that needs an estimate to differ from zero
                ("causal effect", "test: L2", "L2 (cannot separate)"),
                ("causal effect", "test: K1", None),        # a fall of less than a quarter is stable
                # a bare `moved` takes its direction from the two estimates
                ("causal effect", "test: M1", "M1 (moved towards or across zero)"),
                ("causal effect", "test: M2", None),
                # significance is not read: an inference row or a placebo is not failed for its result
                ("causal effect", "test: INF", None), ("causal effect", "test: PL", None)):
            text = LEDGER_KIND.replace("test: rival channel added; work/out.txt", evidence).replace(
                "p. 20,supporting,association or prediction", f"p. 20,supporting,{kind}")
            self.write_claims(text, None)
            (self.d / "battery-manifest.csv").write_text(head + man)
            faults = [f for f in self.ledger_check()[0] if " CL03: " in f]
            self.assertEqual(len(faults), 1 if reason else 0, (kind, evidence, faults))
            if reason:
                self.assertIn("none of which is a test the claim passed: " + reason + " — name the test", faults[0])

    def test_a_movement_is_read_against_what_the_estimates_show_the_claim_asserts(self):
        # A movement towards zero is against a claim of an effect, and is failed as one where the
        # baseline's interval excludes zero. Where that interval includes zero, or the movement is
        # away from zero, the script cannot read what the claim asserts, and warns for the audit.
        head = HEADER.rstrip("\n") + ",variant_class,notes\n"
        row = '{},{},h,s,work/{}.txt,NA,done,clean,verdict-bearing,,,{},"{}"\n'
        man = "".join(row.format(rid, fam, rid, vc, notes) for rid, fam, vc, notes in (
            ("B0", "F1", "baseline", ""), ("N0", "F2", "baseline", ""),
            ("E1", "F1", "single_change", "matters: 0.5; movement: -0.8 [-1.0, -0.6]; case: moved towards zero"),
            ("E2", "F1", "single_change", "matters: 0.5; movement: 0.8 [0.6, 1.0]; case: moved away from zero"),
            ("E3", "F1", "single_change", "matters: 0.5; movement: 0.0 [-0.1, 0.1]; case: stable"),
            ("N1", "F2", "single_change", "matters: 0.05; movement: -0.07 [-0.09, -0.05]; case: moved towards zero"),
            ("N2", "F2", "single_change", "matters: 0.05; movement: 0.085 [0.06, 0.11]; case: moved away from zero"),
            ("N3", "F2", "single_change", "matters: 0.05; movement: 0.0 [-0.01, 0.01]; case: stable")))
        (self.d / "results.csv").write_text(
            "spec_id,artifact,estimate,std_error,p_value\nB0,work/B0.txt,2.2,0.5,0.001\n"
            "N0,work/N0.txt,0.08,0.1,0.42\nE1,work/E1.txt,1.4,0.5,0.01\nE2,work/E2.txt,3.0,0.5,0.001\n"
            "E3,work/E3.txt,2.2,0.5,0.001\nN1,work/N1.txt,0.01,0.1,0.92\nN2,work/N2.txt,0.165,0.1,0.1\n"
            "N3,work/N3.txt,0.08,0.1,0.42\n")
        (self.d / "battery-manifest.csv").write_text(head + man)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        null = "moved towards or across zero, from a baseline whose interval includes zero"
        for evidence, failed, warned in (
                ("test: E1", "E1 (moved towards or across zero)", None),     # a claim of an effect: still failed
                ("test: E2", None, "E2 (moved away from zero) alone"),
                ("test: E2 and E3", None, None),                             # a stable row beside it
                ("test: N1", None, f"N1 ({null}) alone"),                    # a claim of no effect is not failed
                ("test: N2", None, "N2 (moved away from zero) alone"),       # and does not hold in silence
                ("test: N1 and N2", None, f"N1 ({null}), N2 (moved away from zero) alone"),
                ("test: N2 and N3", None, None)):
            self.write_claims(LEDGER_KIND.replace("test: rival channel added; work/out.txt", evidence), None)
            fails, warns = self.ledger_check()
            faults = [f for f in fails if " CL03: " in f]
            self.assertEqual(len(faults), 1 if failed else 0, (evidence, faults))
            if failed:
                self.assertIn("none of which is a test the claim passed: " + failed, faults[0])
            noted = [w for w in warns if "depends on what the claim asserts" in w]
            self.assertEqual(len(noted), 1 if warned else 0, (evidence, warns))
            if warned:
                self.assertIn(" CL03: graded 'holds' on `test:` row(s) " + warned + " — ", noted[0])

    def test_an_adverse_row_beside_a_passed_one_and_an_unread_p_value_are_listed_for_the_audit(self):
        # One row the claim passed is enough, and significance is not read, so the audit is told
        # which claims hold beside a row that went against them or on a result nobody here judged.
        head = HEADER.rstrip("\n") + ",variant_class,notes\n"
        row = '{},F1,h,s,work/{}.txt,NA,done,clean,verdict-bearing,,,{},"{}"\n'
        man = "".join(row.format(rid, rid, vc, notes) for rid, vc, notes in (
            ("B0", "baseline", ""),
            ("S1", "single_change", "matters: 0.5; movement: 0.0 [-0.1, 0.1]; case: stable"),
            ("X1", "single_change", "matters: 0.5; movement: -2.5 [-2.8, -2.2]; case: moved across zero"),
            ("INF", "inference", ""), ("PL", "", "")))
        (self.d / "results.csv").write_text(
            "spec_id,artifact,estimate,std_error,p_value\nB0,work/B0.txt,2.2,0.5,0.001\n"
            "S1,work/S1.txt,2.2,0.5,0.001\nX1,work/X1.txt,-0.3,0.5,0.55\n"
            "INF,work/INF.txt,2.2,4.4,0.62\nPL,work/PL.txt,3.0,0.5,0.0001\n")
        (self.d / "battery-manifest.csv").write_text(head + man)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        for evidence, listed in (("test: INF", "CL03: INF (p = 0.62)"),
                                 ("test: S1 and X1", "CL03: X1 (moved towards or across zero)"),
                                 ("test: S1 with X1 and INF", "CL03: X1 (moved towards or across zero), INF (p = 0.62)"),
                                 ("test: S1", None), ("test: PL", None),
                                 ("test: X1", None)):       # failed already, and named there
            self.write_claims(LEDGER_KIND.replace("test: rival channel added; work/out.txt", evidence), None)
            fails, warns = self.ledger_check()
            self.assertEqual(any(" CL03: " in f for f in fails), evidence == "test: X1", (evidence, fails))
            noted = [w for w in warns if "which this script does not read" in w]
            self.assertEqual(len(noted), 1 if listed else 0, (evidence, warns))
            if listed:
                self.assertIn(" — " + listed + " — the audit reads each one", noted[0])

    def test_entries_that_name_no_manifest_row_are_listed_for_the_audit(self):
        man = HEADER + "D5,F1,h,s,work/out.txt,NA,done,clean,verdict-bearing,,\n"
        for evidence, listed in (("test: D5", False), ("test: placebo dates, Table 3", True),
                                 ("test: V9", True), ("test: NOSUCH row", True),
                                 ("test: placebo dates; test: D5", False),
                                 # these are failed already, and are not listed as well
                                 ("nothing was run", False), ("test: none owed", False)):
            for handoff in ("COMPLETE", "INTERIM"):
                self.write_claims(LEDGER_KIND.replace("test: rival channel added; work/out.txt", f'"{evidence}"'), None)
                (self.d / "battery-manifest.csv").write_text(man)
                (self.root / "HANDOFF.md").write_text(f"status: {handoff}\n")
                fails, warns = self.ledger_check(unchecked=True)
                lines = [w for w in warns if self.NO_ROW in w]
                self.assertEqual(len(lines), 1 if listed else 0, (evidence, warns))
                self.assertFalse(any(self.NO_ROW in f for f in fails))
                if listed:
                    self.assertIn(self.NO_ROW + " CL03 — nothing here checked those tests: the audit reads "
                                  "each one", lines[0])
        # a peripheral row, and a row that does not hold, are not listed
        self.write_claims(LEDGER_KIND.replace("p. 20,supporting,", "p. 20,peripheral,"), None)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        self.assertEqual(self.ledger_check(unchecked=True), ([], []))

    def test_the_whole_script_fails_a_complete_handoff_on_an_invalid_test_row(self):
        self.write_claims(LEDGER_KIND.replace("test: rival channel added", "test: c1"), None)
        (self.root / "HANDOFF.md").write_text("status: COMPLETE\n")
        needle = "FAIL analysis/claims/claim-ledger.csv CL03: graded 'holds' on `test:` rows none of which"
        tested = self.CLEAN.replace(",baseline,", ",correction,")
        self.assertNotIn(needle, self.run_manifest(tested).stdout)
        self.assertIn(needle + " is a test the claim passed: c1 (invalid)",
                      self.run_manifest(tested.replace(",clean,", ",invalid,")).stdout)
        # the reproduction of the printed cell is not a test the claim could have failed
        self.assertIn(needle + " is a test the claim passed: c1 (baseline: a reproduction, not a test)",
                      self.run_manifest(self.CLEAN).stdout)

    def test_status_values_are_validated(self):
        for value in ("settled", "INTERIM", "provisional", "untested", "untested-here",
                      "unverifiable", "unverified-here"):
            self.write_claims(LEDGER_NEW.replace("stands,none,none,no,settled", f"stands,none,none,no,{value}"), None)
            proc = self.run_manifest(self.CLEAN)
            self.assertNotIn("status=", proc.stdout, value)
        for value, needle in (
                ("INTERIM - deposit test unrun", "status='INTERIM - deposit test unrun' — the cell holds 'INTERIM' alone"),
                ("settled # checked twice", "the cell holds 'settled' alone"),
                ("untested (source awaited)", "the cell holds 'untested' alone"),
                ("unverified-here: Clark 2007 awaited", "the cell holds 'unverified-here' alone"),
                ("INTERIM-ish", "status='INTERIM-ish' not in {settled, INTERIM,"),
                ("survives", "status='survives' not in {settled, INTERIM, provisional, untested, "
                             "untested-here, unverifiable, unverified-here}"),
                ("untested-here (placebo unrun)", "the cell holds 'untested-here' alone"),
                ("", "CL03: empty status")):
            self.write_claims(LEDGER_NEW.replace("stands,none,none,no,settled", f"stands,none,none,no,{value}"), None)
            proc = self.run_manifest(self.CLEAN)
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertIn(needle, proc.stdout)

    def test_status_spelling_warns_and_missing_column_is_not_checked(self):
        self.write_claims(LEDGER_NEW.replace("stands,none,none,no,settled", "stands,none,none,no,Settled"), None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("status='Settled' — canonical spelling is 'settled'", proc.stdout)
        self.write_claims(LEDGER_NEW.replace("stands,none,none,no,settled", "stands,none,none,no,`interim`"), None)
        proc = self.run_manifest(self.CLEAN)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("status='`interim`' — canonical spelling is 'INTERIM'", proc.stdout)
        self.write_claims("claim_id,claim,centrality,holds,ground\nCL01,Main claim,headline,holds,none\n", None)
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
                      "was lost — a larger standard error is not a case: test the movement itself", proc.stdout)
        self.assertNotIn("precision loss", proc.stdout)
        self.assertIn("Check 13 (inf_im): extreme CI width", proc.stdout)
        # A verdict-bearing test row with no record of its movement warns
        # whatever its significance: an estimate that halves and stays
        # significant has moved, and one that lost it may not have.
        no_record = "): verdict-bearing single_change row with no complete record of the movement test in `notes`"
        self.assertIn("Check 13 (s_half" + no_record, proc.stdout)
        self.assertIn("Check 13 (s_clean" + no_record, proc.stdout)
        self.assertNotIn("Check 13 (s_flag" + no_record, proc.stdout)      # its flags already say so
        # Silent once the record is there, and on a rebuttal row that raised no flag
        self.assertNotIn("Check 13 (s_rec)", proc.stdout)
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
    """Check 15: a COMPLETE handoff needs the audit's soundness record."""
    SYN = ("# Synthesis\n\n## Status\nCOMPLETE\n\n## Design-level findings\n### D1. Coverage\n\n"
           "## Findings\n### F1. A slip\n### F2. Another\n")
    LEDGER = ("claim_id,claim,page,centrality,holds,ground,kernel,not_established,"
              "strongest_defence,defence_tested,status,evidence\n"
              "CL01,\"A claim.\",1,headline,holds,none,k,,,,settled,e\n"
              "CL02,\"B claim.\",2,supporting,narrower,reach,k,n,The paper answers on p. 9,,settled,e\n")
    GOOD = ("### D1. Coverage\nruling: sound\n\n### F1. A slip\nruling: sound\ncorrected: was reword\n\n"
            "### F2. Another (rows: CL02)\n**ruling:** `sound`\n\n### CL01. A claim\nruling: sound\n\n"
            "### Whole review\nruling: sound\nThe lead is the right one.\n\n"
            "### Opening section\nruling: sound\n")

    def _run(self, record, handoff="status: COMPLETE\n", ledger=None, synthesis=None, files=None):
        sys.path.insert(0, str(SCRIPT.parent))
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "analysis" / "claims").mkdir(parents=True)
            (root / "work" / "audit").mkdir(parents=True)
            for rel, text in (files or {}).items():
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text)
            (root / "SYNTHESIS.md").write_text(synthesis or self.SYN)
            (root / "analysis" / "claims" / "claim-ledger.csv").write_text(ledger or self.LEDGER)
            if handoff is not None:
                (root / "HANDOFF.md").write_text(handoff)
            if record is not None:
                (root / "work" / "audit" / "soundness.md").write_text(record)
            fails, warns = [], []
            cm.soundness_check(root, fails, warns)
            return fails, warns

    def test_complete_record_passes(self):
        self.assertEqual(self._run(self.GOOD), ([], []))

    def test_missing_record_fails_a_complete_handoff(self):
        fails, _ = self._run(None)
        self.assertTrue(any("has not judged whether the review's findings are right" in f for f in fails))

    def test_no_record_and_no_complete_handoff_is_silent(self):
        self.assertEqual(self._run(None, handoff="status: INTERIM\n"), ([], []))
        self.assertEqual(self._run(None, handoff=None), ([], []))

    def test_missing_finding_block_fails(self):
        fails, _ = self._run(self.GOOD.replace("### F2. Another (rows: CL02)\n**ruling:** `sound`\n\n", ""))
        self.assertTrue(any("no block for finding F2" in f for f in fails), fails)

    def test_open_ruling_fails_a_complete_handoff(self):
        fails, _ = self._run(self.GOOD.replace("### D1. Coverage\nruling: sound", "### D1. Coverage\nruling: rebuild"))
        self.assertTrue(any("still ruled 'rebuild'" in f for f in fails), fails)

    def test_a_withdrawn_finding_no_longer_in_the_synthesis_is_closed(self):
        rec = self.GOOD + "\n### F9. Withdrawn finding\nruling: withdraw\ncorrected: removed from the synthesis\n"
        self.assertEqual(self._run(rec), ([], []))

    def test_a_withdraw_ruling_on_a_finding_still_in_the_synthesis_fails(self):
        fails, _ = self._run(self.GOOD.replace("### F1. A slip\nruling: sound", "### F1. A slip\nruling: withdraw"))
        self.assertTrue(any("still ruled 'withdraw'" in f for f in fails), fails)

    def test_a_withdrawn_chain_or_stage_finding_is_open_while_its_file_still_states_it(self):
        # A CH or stage finding ruled `withdraw` is not in the synthesis to
        # begin with: it is closed once it is gone from the file that states it.
        rec = self.GOOD + "\n### CH1. Split margin\nruling: withdraw\n\n### C4. A slip\nruling: withdraw\n"
        files = {"analysis/claims/chain-map.md": "# Chain map\n\n## Findings\n### CH1. Split margin\nbears on: CL01\n",
                 "analysis/code-and-data/iv-diagnostics-REPORT.md": "## Findings\n### C4. A slip\n"}
        fails, _ = self._run(rec, files=files)
        self.assertEqual(len(fails), 2, fails)
        self.assertTrue(any("CH1" in f and "analysis/claims/chain-map.md" in f and "audit-review, step 6" in f
                            for f in fails), fails)
        self.assertTrue(any("C4" in f and "iv-diagnostics-REPORT.md" in f for f in fails), fails)
        gone = {k: v.split("### ")[0] for k, v in files.items()}
        self.assertEqual(self._run(rec, files=gone), ([], []))

    def test_an_operators_decision_closes_a_disputed_block_but_not_under_trustworthy(self):
        keep = "\noperator: keep — the verdict stage's reading of Table 4 stands (2026-12-25)"
        disputed = self.GOOD.replace("### D1. Coverage\nruling: sound", "### D1. Coverage\nruling: rebuild" + keep)
        open_syn = self.SYN.replace("COMPLETE\n", "COMPLETE\nReplication: OPEN\nopen because: D1 is disputed\n", 1)
        self.assertEqual(self._run(disputed, synthesis=open_syn), ([], []))
        # the rating cannot be TRUSTWORTHY over a dispute the audit lost
        fails, _ = self._run(disputed, synthesis=open_syn.replace("Replication: OPEN", "Replication: TRUSTWORTHY"))
        self.assertEqual(len(fails), 1, fails)
        self.assertIn("the rating is OPEN, with an `open because:` line", fails[0])
        # a line with no reason or no date decides nothing, and neither does one that is not `keep`
        for line in ("operator: keep (2026-12-25)", "operator: keep — the reading stands",
                     "operator: change — rebuild it (2026-12-25)"):
            fails, _ = self._run(disputed.replace(keep.strip(), line), synthesis=open_syn)
            self.assertTrue(any("still ruled 'rebuild'" in f for f in fails), (line, fails))
        # it does not stand in for a ruling, nor close an ADD block ruled `sound` but still titled ADD
        for block in ("### F1. A slip\n" + keep.strip() + "\n", ):
            fails, _ = self._run(self.GOOD.replace("### F1. A slip\nruling: sound\n", block), synthesis=open_syn)
            self.assertTrue(fails, block)
        fails, _ = self._run(self.GOOD + "\n### ADD. A strength not credited\nruling: sound" + keep + "\n",
                             synthesis=open_syn)
        self.assertTrue(any("still titled" in f for f in fails), fails)

    def test_an_add_block_not_yet_taken_up_fails_a_complete_handoff(self):
        fails, _ = self._run(self.GOOD + "\n### ADD. A strength not credited\nruling: add\n")
        self.assertTrue(any("still ruled 'add'" in f for f in fails), fails)

    def test_gaps_only_warn_before_the_handoff_is_complete(self):
        fails, warns = self._run("### D1. Coverage\nruling: rebuild\n", handoff="status: INTERIM\n")
        self.assertEqual(fails, [])
        self.assertTrue(any("no block for finding F1" in w for w in warns), warns)

    def test_open_rulings_warn_before_the_handoff_is_complete(self):
        rec = (self.GOOD.replace("### F1. A slip\nruling: sound\ncorrected: was reword",
                                 "### F1. A slip\nruling: rebuild")
               + "\n### ADD. A strength not credited\nruling: add\n")
        for handoff in (None, "status: INTERIM\n", "status: BLOCKED\n"):
            fails, warns = self._run(rec, handoff=handoff)
            self.assertEqual(fails, [], handoff)
            self.assertIn("work/audit/soundness.md: ruling `rebuild` on F1 is still open", warns)
            self.assertIn("work/audit/soundness.md: ruling `add` on 'ADD. A strength not credited' "
                          "is still open", warns)
            notice = [w for w in warns if "run check_manifest.py again after HANDOFF.md is written" in w]
            self.assertEqual(len(notice), 1, warns)
            self.assertIn("WARNs only (2 now)", notice[0])
            self.assertIn("they become FAILs once HANDOFF.md says `status: COMPLETE`", notice[0])
            self.assertEqual(len(warns), 3, warns)
        # the same record under a COMPLETE handoff fails on both rulings, with no notice
        fails, warns = self._run(rec)
        self.assertEqual(len(fails), 2, fails)
        self.assertEqual(warns, [])

    def test_a_clean_record_before_complete_still_says_to_run_again(self):
        fails, warns = self._run(self.GOOD, handoff=None)
        self.assertEqual(fails, [])
        self.assertEqual(len(warns), 1, warns)
        self.assertIn("HANDOFF.md does not say COMPLETE", warns[0])
        self.assertIn("WARNs only (0 now)", warns[0])
        fails, warns = self._run(self.GOOD, handoff="status: INTERIM  # verdict re-run pending\n")
        self.assertIn("HANDOFF.md says INTERIM", warns[0])

    def test_an_add_block_ruled_withdraw_is_closed(self):
        rec = self.GOOD + ("\n### ADD. A strength not credited\nruling: withdraw\n"
                           "correction: the verdict stage showed the point is already in F2\n")
        self.assertEqual(self._run(rec), ([], []))

    def test_an_add_block_still_ruled_add_or_sound_fails_a_complete_handoff(self):
        for ruling in ("add", "reword"):
            fails, _ = self._run(self.GOOD + f"\n### ADD. A strength not credited\nruling: {ruling}\n")
            self.assertEqual(len(fails), 1, (ruling, fails))
            self.assertIn(f"still ruled '{ruling}'", fails[0])
            self.assertIn("retitled with the new finding ID and ruled 'sound'", fails[0])

        # `sound` on a block still titled ADD: the message says what to do, at any status
        want = ("work/audit/soundness.md: `### ADD. A strength not credited` is ruled `sound` but still titled "
                "ADD: retitle it with the number of the finding that adopted it, or rule it `withdraw`")
        rec = self.GOOD + "\n### ADD. A strength not credited\nruling: sound\n"
        self.assertEqual(self._run(rec), ([want], []))
        fails, warns = self._run(rec, handoff="status: INTERIM\n")
        self.assertEqual((fails, warns[1:]), ([], [want]))

    def test_an_adopted_add_needs_its_block_retitled(self):
        syn = self.SYN + "### F3. A strength not credited\n"
        left = self.GOOD + "\n### ADD. A strength not credited\nruling: sound\n"
        fails, _ = self._run(left, synthesis=syn)
        self.assertTrue(any("no block for finding F3" in f for f in fails), fails)
        retitled = self.GOOD + ("\n### F3. A strength not credited\nruling: sound\n"
                                "corrected: add — adopted by the verdict stage as F3\n")
        self.assertEqual(self._run(retitled, synthesis=syn), ([], []))

    def test_a_withdraw_ruling_on_a_claim_still_in_the_ledger_is_open(self):
        fails, _ = self._run(self.GOOD.replace("### CL01. A claim\nruling: sound", "### CL01. A claim\nruling: withdraw"))
        self.assertTrue(any("'CL01. A claim' is still ruled 'withdraw'" in f for f in fails), fails)
        gone = self.GOOD + "\n### CL07. A claim the paper never makes\nruling: withdraw\n"
        self.assertEqual(self._run(gone), ([], []))

    def test_unaudited_headline_claim_fails(self):
        fails, _ = self._run(self.GOOD.replace("### CL01. A claim\nruling: sound\n\n", ""))
        self.assertTrue(any("headline claim CL01 is not named" in f for f in fails), fails)

    def test_supporting_claims_are_audited_too_and_named_in_a_heading(self):
        bare = self.GOOD.replace(" (rows: CL02)", "")
        # a mention in the body of a block is not enough
        for rec in (bare, bare.replace("The lead is", "CL02 was read. The lead is"),
                    bare.replace("F2. Another", "F2. Another (rows: CL021)")):
            fails, _ = self._run(rec)
            self.assertEqual(len(fails), 1, fails)
            self.assertIn("supporting claim CL02 is not named in any block heading", fails[0])
            fails, warns = self._run(rec, handoff="status: INTERIM\n")
            self.assertEqual(fails, [])
            self.assertTrue(any("supporting claim CL02" in w for w in warns), warns)
        self.assertEqual(self._run(bare.replace("F2. Another", "F2. Another (rows: CL03, CL02)")), ([], []))
        self.assertEqual(self._run(bare, ledger=self.LEDGER.replace(",supporting,", ",peripheral,")), ([], []))

    def test_empty_defence_on_a_non_holding_row_fails(self):
        fails, _ = self._run(self.GOOD, ledger=self.LEDGER.replace("The paper answers on p. 9", ""))
        self.assertTrue(any("empty strongest_defence" in f for f in fails), fails)

    def test_missing_whole_review_block_fails(self):
        for name in ("Whole review", "Opening section"):
            rec = self.GOOD.replace(f"### {name}\nruling: sound\n", "")
            fails, _ = self._run(rec)
            self.assertEqual(len(fails), 1, fails)
            self.assertIn(f"no '### {name}' block", fails[0])
            fails, warns = self._run(rec, handoff="status: INTERIM\n")
            self.assertEqual(fails, [])
            self.assertTrue(any(f"no '### {name}' block" in w for w in warns), warns)

    def test_whole_review_and_opening_section_are_closed_only_by_sound(self):
        for name in ("Whole review", "Opening section"):
            for ruling in ("rebuild", "reword", "withdraw", "add"):
                rec = self.GOOD.replace(f"### {name}\nruling: sound", f"### {name}\nruling: {ruling}")
                fails, _ = self._run(rec)
                self.assertEqual(len(fails), 1, (name, ruling, fails))
                self.assertIn(f"block '{name}' is still ruled '{ruling}'", fails[0])
                self.assertIn("closed only by 'sound'", fails[0])
                fails, warns = self._run(rec, handoff=None)
                self.assertEqual(fails, [])
                self.assertIn(f"work/audit/soundness.md: ruling `{ruling}` on '{name}' is still open", warns)
            fails, _ = self._run(self.GOOD.replace(f"### {name}\nruling: sound", f"### {name}"))
            self.assertEqual(len(fails), 1, fails)
            self.assertIn(f"block '{name}' has no 'ruling:' line", fails[0])
        # an id in the heading does not make either block withdrawable
        fails, _ = self._run(self.GOOD.replace("### Whole review\nruling: sound", "### Whole review (rows: CL09)\nruling: withdraw"))
        self.assertEqual(len(fails), 1, fails)

    def test_withdraw_on_a_block_that_names_nothing_is_open(self):
        fails, _ = self._run(self.GOOD + "\n### The point about canals\nruling: withdraw\n")
        self.assertEqual(len(fails), 1, fails)
        self.assertIn("'The point about canals' is ruled 'withdraw' but its heading names no finding or claim", fails[0])
        for head, ok in (("Finding F9, dropped", True), ("The claim CL07", True), ("Finding F1 again", False),
                         ("The claim CL01 again", False)):
            fails, _ = self._run(self.GOOD + f"\n### {head}\nruling: withdraw\n")
            self.assertEqual(len(fails), 0 if ok else 1, (head, fails))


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


class MovementAndExemptionTest(unittest.TestCase):
    """Check 13's reminder stops once the movement test is recorded; Check 4
    takes Rule 6's exemption in place of a moments file."""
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

    def test_reminder_is_silent_once_a_case_is_recorded(self):
        for notes, reminded in (("", True), ("matters: 0.03", True), ("matters: 0.03; case:", True),
                                ("case: stable | moved towards zero | precision loss", True),
                                ("a special case: stable weights", True),
                                ("matters: 0.03; movement: -0.04 [-0.2, 0.1]; case: cannot separate", False),
                                ("matters: 0.03; movement: -0.04 [-0.05, -0.03] Case: moved", False),
                                # a case without what it rests on is no record
                                ("case: stable", True), ("movement: -0.04 [-0.05, -0.03] Case: moved", True),
                                ("matters: 0.03; movement: ; case: stable", True),
                                ("matters: 0.03; movement: <estimate> [<low>, <high>]; case: stable", True),
                                # a measurement rests on `change:`, and only that form does
                                ("matters: a change of sign; change: 0.1 to -0.2; case: claim reversed", False),
                                ("matters: a change of sign; case: claim reversed", True),
                                ("matters: 0.03; change: 0.1 to 0.2; case: stable", True)):
            out = self._out(f'V1,F1,h,s,work/out.txt,NA,done,clean,verdict-bearing,,,,single_change,,na,,"{notes}"\n')
            self.assertEqual("test the movement itself" in out, reminded, (notes, out))

    def test_a_case_its_own_figures_contradict_fails(self):
        row = 'V1,F1,h,s,work/out.txt,NA,done,clean,{role},,,,single_change,,na,,"{notes}"\n'
        for notes, needle in (
                ("matters: 0.2; movement: -0.7 [-1.4, 0.0]; case: stable",
                 "`stable` is recorded, and the interval [-1.4, 0] reaches a movement that would matter (0.2)"),
                ("matters: 0.02; movement: -0.04 [-0.2, 0.1]; case: moved towards zero",
                 "a movement is recorded, and its interval [-0.2, 0.1] includes zero"),
                ("matters: 0.1; movement: -0.04 [-0.05, -0.03]; case: moved towards zero",
                 "the estimated movement -0.04 would not matter (0.1)"),
                ("matters: 0.1; movement: -0.04 [-0.05, -0.03]; case: cannot separate",
                 "excludes every movement that would matter (0.1): the case is stable, since the row's and "
                 "the baseline's estimates in results.csv do not show a lost effect"),
                ("matters: 0.02; movement: -0.04 [-0.05, -0.03]; case: cannot separate",
                 "excludes zero around a movement that would matter (0.02): the case is moved"),
                ("matters: 0.1; movement: -0.04 [-0.05, -0.03]; case: stable", None),
                ("matters: 0.02; movement: -0.04 [-0.05, -0.03]; case: moved towards zero", None),
                ("matters: 0.03; movement: -0.04 [-0.2, 0.1]; case: cannot separate", None),
                # nothing is compared where `matters:` is not a plain number
                ("matters: a change of sign; movement: -0.7 [-0.9, -0.5]; case: stable", None),
                ("matters: half the estimate; movement: -0.04 [-0.05, -0.03]; case: cannot separate", None)):
            for role in ("verdict-bearing", "rebuttal"):
                # a baseline of 0.2 (SE 0.04) leaves a remainder of 0.16 well clear of zero
                out = self._out(row.format(role=role, notes=notes), self.RES.replace("0.09,0.04", "0.2,0.04").replace(
                    "V1,work/out.txt,0.05", "V1,work/out.txt,0.16"))
                self.assertEqual("FAIL Check 13 (V1): the record contradicts itself: " in out, needle is not None,
                                 (notes, out))
                if needle:
                    self.assertIn(needle + " — correct the case or the figures in `notes`", out)
                    self.assertNotIn("no complete record of the movement test", out)

    def test_a_stable_row_that_lost_the_effect_is_warned(self):
        # Baseline 0.09 (SE 0.04): the half-width of its interval is 0.0784.
        row = 'V1,F1,h,s,work/out.txt,NA,done,clean,{role},,,,single_change,,na,,"{notes}"\n'
        res = "spec_id,artifact,estimate,std_error,p_value\nB0,work/out.txt,0.09,0.04,0.02\nV1,work/out.txt,{},{},0.3\n"
        stable = "matters: a change of sign; movement: {} [{}, {}]; case: stable"
        needle = ("WARN Check 13 (V1): `case: stable` is recorded, but the effect is lost (review Rule 8): more "
                  "than a quarter of the baseline (0.09) is gone, and what remains (0.03) is smaller than the "
                  "half-width of the baseline's interval (0.0784) — record `cannot separate`")
        for est, se, notes, role, warned in (
                (0.03, 0.04, stable.format(-0.06, -0.08, -0.04), "verdict-bearing", True),
                (0.03, 0.04, stable.format(-0.06, -0.08, -0.04), "rebuttal", False),
                # the estimate barely moved and only the interval widened: still stable
                (0.085, 0.08, stable.format(-0.005, -0.01, 0.0), "verdict-bearing", False),
                (0.03, 0.04, "matters: 0.045; movement: -0.06 [-0.08, -0.05]; case: moved towards zero",
                 "verdict-bearing", False),
                (0.03, 0.04, "matters: 0.045; movement: -0.06 [-0.2, 0.1]; case: cannot separate",
                 "verdict-bearing", False)):
            out = self._out(row.format(role=role, notes=notes), res.format(est, se))
            self.assertEqual(needle in out, warned, (est, notes, role, out))
            self.assertNotIn("FAIL Check 13", out)
        # `moved towards zero` is offered only where `matters:` is no plain number: where it is
        # one, a row that reads as stable has an estimated movement smaller than that figure
        tail = "record `cannot separate`{}, unless the claim does not need the estimate to differ from zero"
        out = self._out(row.format(role="verdict-bearing", notes=stable.format(-0.06, -0.08, -0.04)),
                        res.format(0.03, 0.04))
        self.assertIn(tail.format(" (or `moved towards zero`, where the interval of the movement excludes zero "
                                  "and the movement would matter)"), out)
        out = self._out(row.format(role="verdict-bearing",
                                   notes="matters: 0.07; movement: -0.06 [-0.065, -0.055]; case: stable"),
                        res.format(0.03, 0.04))
        self.assertIn(tail.format(""), out)
        # a baseline that could not itself be told from zero asserts no effect to lose
        out = self._out(row.format(role="verdict-bearing", notes=stable.format(-0.01, -0.02, 0.0)),
                        res.format(0.03, 0.04).replace("B0,work/out.txt,0.09,0.04", "B0,work/out.txt,0.04,0.04"))
        self.assertNotIn("the effect is lost", out)

    def lost_out(self, t, share, case, matters=None, base="", role="verdict-bearing"):
        """The script's output for a baseline of `t` (standard error 1) and a
        variant that removes `share` of it, its movement measured to within 0.05,
        recorded as `case`. `matters:` is half the baseline unless given, and
        `base` fills the baseline's `ci_low` and `ci_high` cells."""
        fall = round(t * share, 4)
        notes = (f"matters: {t / 2 if matters is None else matters}; "
                 f"movement: {-fall} [{round(-fall - 0.05, 4)}, {round(-fall + 0.05, 4)}]; case: {case}")
        return self._out(f'V1,F1,h,s,work/out.txt,NA,done,clean,{role},,,,single_change,,na,,"{notes}"\n',
                         "spec_id,artifact,estimate,std_error,p_value,ci_low,ci_high\n"
                         f"B0,work/out.txt,{t},1.0,0.03,{base or ','}\nV1,work/out.txt,{round(t - fall, 4)},1.0,0.2,,\n")

    def test_a_size_the_script_cannot_read_and_an_unaltered_change_of_sign_warn(self):
        # Nothing compares a case with a `matters:` that is not a bare number, or `claim unaltered`
        # with the figures beside it, so each is said.
        row = 'V1,F1,h,s,work/out.txt,NA,done,clean,{},,,,{},,na,,"{}"\n'
        unread = "WARN Check 13 (V1): `matters: {}` is not a bare number, so the recorded case was not compared with it"
        for notes, text in (
                ("matters: 0.05 log points; movement: -0.02 [-0.20, 0.16]; case: stable", "0.05 log points"),
                ("matters: half the estimate; movement: -0.04 [-0.05, -0.03]; case: cannot separate", "half the estimate"),
                ("matters: 0.05; movement: -0.02 [-0.03, -0.01]; case: stable", None),
                ("matters: ±0.05; movement: -0.02 [-0.03, -0.01]; case: stable", None),
                ("matters: -0.05 (the claim is a lower bound); movement: -0.02 [-0.03, -0.01]; case: stable", None),
                # a measurement's size is compared with nothing, and a row not yet run has no case
                ("matters: a change of sign; change: 0.1 to 0.2; case: claim unaltered", None),
                ("matters: 0.05 log points", None)):
            for role in ("verdict-bearing", "rebuttal"):
                out = self._out(row.format(role, "single_change", notes))
                self.assertEqual("is not a bare number" in out, text is not None, (notes, out))
                if text:
                    self.assertIn(unread.format(text), out)
        for notes, crossed in (
                ("matters: a change of sign; change: 1.2 to -0.3; case: claim unaltered", "1.2 to -0.3"),
                ("matters: the ranking; change: −0.4 per cent to 0.2 per cent; case: claim unaltered",
                 "−0.4 per cent to 0.2 per cent"),
                ("matters: a change of sign; change: 1.2 to 0.3; case: claim unaltered", None),
                ("matters: a change of sign; change: 1.2 to -0.3; case: claim reversed", None)):
            out = self._out(row.format("verdict-bearing", "external_data", notes))
            self.assertEqual("crosses zero" in out, crossed is not None, (notes, out))
            if crossed:
                self.assertIn("WARN Check 13 (V1): `case: claim unaltered` is recorded beside a change that "
                              f"crosses zero (`change: {crossed}`)", out)

    def test_the_baseline_rows_interval_is_read_whatever_the_variants_row_repeats(self):
        # Baseline 3.0, deciding interval [0.5, 5.5]: 2.19 remains, inside its half-width of 2.5 and
        # outside 1.96 standard errors. The published pair on the variant's row changes nothing.
        notes = "matters: 1.5; movement: -0.81 [-0.86, -0.76]; case: stable"
        row = f'V1,F1,h,s,work/out.txt,NA,done,clean,verdict-bearing,,,,single_change,,na,,"{notes}"\n'
        res = ("spec_id,artifact,estimate,std_error,p_value,ci_low,ci_high,published_estimate,published_se\n"
               "B0,work/out.txt,3.0,1.0,0.03,{},,\nV1,work/out.txt,2.19,1.0,0.2,,,{}\n")
        for ci, pub, lost in (("0.5,5.5", ",", True), ("0.5,5.5", "3.0,1.0", True),
                              (",", "3.0,1.0", False), (",", ",", False)):
            out = self._out(row, res.format(ci, pub))
            self.assertEqual("WARN Check 13 (V1): `case: stable` is recorded, but the effect is lost" in out,
                             lost, (ci, pub, out))

    def test_the_lost_effect_at_four_baselines(self):
        # Rule 8: the effect is lost where the baseline is further from zero than the half-width of
        # its interval (1.96 here), more than a quarter of it is gone, and less than 1.96 remains.
        for t, share, lost in ((2.0, 0.10, False), (2.0, 0.24, False), (2.0, 0.26, True), (2.0, 0.45, True),
                               (2.2, 0.12, False), (2.2, 0.23, False), (2.2, 0.27, True), (2.2, 0.45, True),
                               (3.0, 0.27, False), (3.0, 0.33, False), (3.0, 0.36, True), (3.0, 0.45, True),
                               # at t = 5 less than 1.96 remains only once 61 per cent is gone, past the half
                               (5.0, 0.27, False), (5.0, 0.45, False),
                               # a baseline that was not distinguishable from zero has no effect to lose
                               (1.9, 0.45, False)):
            cannot, stable = self.lost_out(t, share, "cannot separate"), self.lost_out(t, share, "stable")
            # exactly one of the two records passes clean, and it is the one the rule gives
            self.assertEqual("FAIL Check 13 (V1): the record contradicts itself: `cannot separate` is recorded"
                             in cannot, not lost, (t, share, cannot))
            self.assertEqual("WARN Check 13 (V1): `case: stable` is recorded, but the effect is lost" in stable,
                             lost, (t, share, stable))
            self.assertNotIn("FAIL Check 13", stable)
            if lost:
                self.assertNotIn("Check 13", cannot, (t, share))
                # the movement is smaller than `matters:`, so it is not `moved`
                self.assertIn("FAIL Check 13 (V1): the record contradicts itself: a movement is recorded, and "
                              "the estimated movement", self.lost_out(t, share, "moved towards zero"))
        # past the half the default `matters:` decides, and the lost effect adds nothing
        self.assertNotIn("Check 13", self.lost_out(5.0, 0.7, "moved towards zero"))
        self.assertIn("reaches a movement that would matter (2.5)", self.lost_out(5.0, 0.7, "stable"))

    def test_the_lost_effect_reads_the_baselines_interval_and_the_sign_on_matters(self):
        # The baseline's recorded interval is taken before 1.96 standard errors: with [0.4, 5.6]
        # on 3.0 the half-width is 2.6, so a remainder of 2.1 is lost; with 1.96 it is not.
        self.assertIn("the case is stable", self.lost_out(3.0, 0.3, "cannot separate"))
        self.assertNotIn("Check 13", self.lost_out(3.0, 0.3, "cannot separate", base="0.4,5.6"))
        self.assertIn("smaller than the half-width of the baseline's interval (2.6)",
                      self.lost_out(3.0, 0.3, "stable", base="0.4,5.6"))
        # a sign on `matters:` that says only a movement away from zero matters: nothing to lose
        self.assertNotIn("the effect is lost", self.lost_out(2.2, 0.4, "stable", matters="+1.1"))
        self.assertIn("the case is stable", self.lost_out(2.2, 0.4, "cannot separate", matters="+1.1"))
        self.assertIn("the effect is lost", self.lost_out(2.2, 0.4, "stable", matters="-1.1"))
        # a `rebuttal` row is not warned, and its `cannot separate` is accepted like any other
        self.assertNotIn("Check 13", self.lost_out(2.2, 0.4, "stable", role="rebuttal"))
        self.assertNotIn("Check 13", self.lost_out(2.2, 0.4, "cannot separate", role="rebuttal"))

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

    def test_a_single_figure_owes_its_mean_and_an_n_of_one_and_only_when_the_notes_say_so(self):
        def single(n=1, **gone):
            data = {side: {"outcome_mean": mean, "outcome_sd": None, "outcome_min": None,
                           "outcome_max": None, "outcome_n": n}
                    for side, mean in (("baseline", 2000), ("variant", 1700))}
            data["variant"].update(gone)
            return json.dumps(data)

        row = self.MOMENTS_ROW.rstrip("\n")
        exempt = "exempt: outcome is a single figure"
        for notes, text, needle in (
                (exempt, single(), None),
                ("matters: 500; " + exempt.upper() + " ; read from the printed table", single(), None),
                ("", single(), "has no value for baseline.outcome_sd"),                 # not said: all five are owed
                ("the outcome is a single figure", single(), "has no value for baseline.outcome_sd"),
                (exempt + " and more", single(), "has no value for baseline.outcome_sd"),
                (exempt, single(outcome_mean=None), "has no value for variant.outcome_mean"),
                (exempt, single(n=40), "gives N of 40 and 40 for an outcome the row's notes exempt"),
                (exempt, (SCRIPT.parent.parent / "assets/moments.json").read_text(), "is the unfilled template")):
            (self.root / "work/m.json").write_text(text)
            out = self._out(row.format(of="B0", st="done", vc="correction", patch="work/p.diff", val="clean")
                            + notes + "\n")
            self.assertEqual("FAIL V1:" in out, needle is not None, (notes, out))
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
        # Prefixed spec_id matched properly (not falling back to B1): the only
        # Check 13 line on either row is that its movement is not on record
        for rid in ("CL-T1", "CL-T1b"):
            lines = [l for l in proc.stdout.splitlines() if f"Check 13 ({rid})" in l]
            self.assertEqual(len(lines), 1, lines)
            self.assertIn("no complete record of the movement test", lines[0])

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
        # no numeric flag against a baseline in another estimand or unit: the
        # only Check 13 line on either row is that its movement is not on record
        for rid in ("v_diff_est", "v_diff_unit"):
            lines = [l for l in proc.stdout.splitlines() if f"Check 13 ({rid})" in l]
            self.assertEqual(len(lines), 1, lines)
            self.assertIn("no complete record of the movement test", lines[0])
        self.assertNotIn("v_zscore: variant outcome mean", proc.stdout)


class TransmissionSentenceTest(unittest.TestCase):
    """A joint with no transmission-test sentence is a WARN, never a FAIL."""

    MAP = ("## Status\nCOMPLETE\n\n## Causal chain\n1. X raises M (p. 3).\n2. M raises Y (p. 9).\n{line}\n\n"
           "## Joint-by-joint alignment\n| Joint | Links bridged | Check | Evidential basis | Verdict | Evidence |\n"
           "|---|---|---|---|---|---|\n| J1 | 1 → 2 | same units | tested | connects | log |\n\n"
           "## Joined-up chain assessment\nThe links connect.\n")

    def _run(self, line, joints=None):
        import sys, tempfile, pathlib
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
        import check_manifest as cm
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            p = root / cm.CHAIN_MAP
            p.parent.mkdir(parents=True)
            text = self.MAP.format(line=line)
            if joints:
                text = text.replace("| J1 | 1 → 2 | same units | tested | connects | log |\n", joints)
            p.write_text(text, encoding="utf-8")
            fails, warns = [], []
            cm.chain_map_check(root, True, fails, warns)
            return fails, warns

    def test_missing_sentence_warns(self):
        fails, warns = self._run("")
        self.assertEqual(fails, [])
        self.assertTrue(any("transmission-test sentence" in w and "J1" in w for w in warns))

    def test_sentence_present_is_clean(self):
        fails, warns = self._run("Transmission (J1): the effect on M must be in the districts where Y is measured.")
        self.assertEqual(fails, [])
        self.assertEqual(warns, [])

    def test_letter_suffixed_joints_and_the_line_that_covers_both(self):
        rows = ("| J2a | 2 → 3 | same units | tested | connects | log |\n"
                "| **J2b** | 2 → 3 | none | untested | untested | p. 9 |\n")
        for line in ("Transmission (J2): both parts need the same districts.",
                     "Transmission (J2a): needed.\nTransmission (J2b): needed."):
            self.assertEqual(self._run(line, rows), ([], []), line)
        fails, warns = self._run("Transmission (J2a): needed.", rows)
        self.assertEqual((fails, len(warns)), ([], 1))
        self.assertIn("joint(s) J2b —", warns[0])
        # a line for one part does not cover the whole joint, nor J2 cover J20
        for joint, line in (("J2", "Transmission (J2a): needed."), ("J20", "Transmission (J2): needed.")):
            _, warns = self._run(line, f"| {joint} | 2 → 3 | same | tested | connects | log |\n")
            self.assertTrue(any(f"joint(s) {joint} —" in w for w in warns), (joint, warns))

    def test_only_tables_with_joint_ids_are_read_as_joints(self):
        joint = "| J1 | 1 → 2 | same units | tested | connects | log |\n"
        shares = "\n| Region | Share of variation |\n|---|---|\n| North | 0.7 |\n| South | 0.3 |\n"
        line = "Transmission (J1): needed."
        self.assertEqual(self._run(line, joint + shares), ([], []))
        # before the joint table too, and a joint with no basis still fails
        fails, _ = self._run(line, joint + "| J2 | 2 → 3 | split | unclear | diverges | log |\n" + shares)
        self.assertEqual(len(fails), 1)
        self.assertTrue(fails[0].endswith(": J2"), fails)

    def test_a_joint_table_without_ids_is_said_not_to_be_read(self):
        fails, warns = self._run("", "| Link 1 | 1 → 2 | same units | tested | connects | log |\n")
        self.assertEqual(fails, [])
        self.assertEqual(len(warns), 1, warns)
        self.assertIn("no table under '## Joint-by-joint alignment' has joint ids", warns[0])

    def test_rival_routes_are_not_read_as_joints(self):
        rival = ("| J1 | 1 → 2 | same units | tested | connects | log |\n\n## Rival routes\n"
                 "- Balance on rainfall: shows a gap of 0.2 SD.\n\n"
                 "| Route | What it shows |\n|---|---|\n| J9 | not separable |\n")
        self.assertEqual(self._run("Transmission (J1): needed.", rival), ([], []))

    def test_audit_regression_fixes(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import check_manifest as cm
        # Retired manifest rows never pass Check 11 holds test:
        mrow = {
            "id": "R1", "state": "withdrawn", "validity": "clean",
            "variant_class": "single_change", "row_role": "verdict-bearing",
            "notes": "matters: 0.5; movement: 0.01 [-0.02, 0.04]; case: stable",
        }
        self.assertIn("withdrawn", cm.no_pass_reason(mrow, "causal effect"))
        # Chemical/stat headings like "CO2 emissions" do not falsely close on withdraw
        r = cm.soundness_rulings("### CO2 emissions\nruling: withdraw\n", "## Findings\n", {"CL01"})
        self.assertEqual(r, [("CO2 emissions", "withdraw", "open")])


if __name__ == "__main__":
    unittest.main()
