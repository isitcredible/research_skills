#!/usr/bin/env python3
"""Tests for check_inference.py — the few-cluster inference gate.

Run: python3 -m unittest discover -s review/scripts/tests
"""
import sys
sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
import subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "check_inference.py"


def run(root):
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "--list"], capture_output=True, text=True)
    return r.returncode, r.stdout


class InferenceGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        (self.root / "work/scripts").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_copied_skill_folder_is_skipped(self):
        d = self.root / "_skill/review/scripts/tests"; d.mkdir(parents=True)
        (d / "fixture.do").write_text("boottest x, weight(webb) reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_plain_boottest_fails(self):
        (self.root / "work/scripts/a.do").write_text("reg y x, cluster(s)\nboottest x, weight(webb) reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F1", out)

    def test_jk_and_continuation_pass(self):
        (self.root / "work/scripts/a.do").write_text(
            "boottest x, weight(webb) ///\n   reps(9999) jk noci\nassert !missing(r(p))\n* boottest x in a comment\n"
        )
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_which_and_comments_ignored(self):
        (self.root / "work/scripts/a.do").write_text(
            "which boottest\nhelp boottest\ncap noisily boottest x, jk noci reps(9999)\nassert !missing(r(p))\n"
        )
        (self.root / "work/scripts/b.py").write_text('# compare with boottest (x)\n"""docs: wildboottest(model)"""\nx = 1\n')
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_prefixed_plain_boottest_fails(self):
        (self.root / "work/scripts/a.do").write_text("capture noisily boottest x, reps(9999)\nassert !missing(r(p))\n")
        self.assertEqual(run(self.root)[0], 1)

    def test_robustness_tag_passes(self):
        (self.root / "work/scripts/a.do").write_text("boottest x, nonull reps(9999) // WCU-robustness\nassert !missing(r(p))\n")
        self.assertEqual(run(self.root)[0], 0)

    def test_r_default_type_fails_and_31_passes(self):
        f = self.root / "work/scripts/b.R"
        f.write_text('b <- fwildclusterboot::boottest(fit, clustid="s", param="x", B=9999)\n')
        self.assertEqual(run(self.root)[0], 1)
        f.write_text('b <- fwildclusterboot::boottest(fit, clustid="s", param="x", B=9999, bootstrap_type="31")\n')
        self.assertEqual(run(self.root)[0], 0)

    def test_r_type_33_is_wcr_b_and_fails(self):
        (self.root / "work/scripts/c.R").write_text('b <- fwildclusterboot::boottest(fit, clustid="s", param="x", B=9999, bootstrap_type="33")\n')
        self.assertEqual(run(self.root)[0], 1)

    def test_r_type_33_tagged_wcr_b_robustness_passes(self):
        (self.root / "work/scripts/c.R").write_text('b <- fwildclusterboot::boottest(fit, clustid="s", param="x", B=9999, bootstrap_type="33")  # WCR-B-robustness\n')
        self.assertEqual(run(self.root)[0], 0)

    def test_stata_honest_variant_tags_pass(self):
        (self.root / "work/scripts/a.do").write_text(
            "boottest x, reps(9999) // WCR-C-robustness\nassert !missing(r(p))\n"
            "boottest x, reps(9999) // WRE-robustness\nassert !missing(r(p))\n"
        )
        self.assertEqual(run(self.root)[0], 0)

    def test_wcr_s_tag_is_not_a_robustness_pass(self):
        (self.root / "work/scripts/a.do").write_text("boottest x, reps(9999) // WCR-S-robustness\nassert !missing(r(p))\n")
        self.assertEqual(run(self.root)[0], 1)

    def test_wcr_b_named_in_report_passes(self):
        (self.root / "SYNTHESIS.md").write_text("WCR-B p .03 sits beside WCR-S p .04.\n")
        self.assertEqual(run(self.root)[0], 0)

    def test_bare_wcr_in_report_fails(self):
        (self.root / "SYNTHESIS.md").write_text("The estimate is negative (WCR p .01).\nWCR-S p .04 is fine.\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("SYNTHESIS.md:1", out); self.assertNotIn("SYNTHESIS.md:2", out)

    def test_handoff_excluded_files_skipped(self):
        (self.root / "analysis").mkdir(parents=True, exist_ok=True)
        (self.root / "analysis/notes.md").write_text("old WCR p .01\n")
        self.assertEqual(run(self.root)[0], 1)
        (self.root / "HANDOFF.md").write_text("## inputs\n- SYNTHESIS.md\n## excluded\n- analysis/notes.md | exploratory | notes\n## conflicts\n")
        self.assertEqual(run(self.root)[0], 0)

    def test_shift_share_needs_rejection_table(self):
        d = self.root / "analysis/code-and-data"; d.mkdir(parents=True)
        (d / "shift-share-diagnostics-REPORT.md").write_text("# Shift-share\n")
        self.assertEqual(run(self.root)[0], 1)
        (d / "shift-share-diagnostics-REPORT.md").write_text(
            "# Shift-share\nShock-level jackknife (CV3) SE = .14.\n## Placebo-shock rejection rates\n| test | rate |\nRandomization p = .08.\n"
        )
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_not_applicable_stubs_owe_no_module_lines(self):
        d = self.root / "analysis/code-and-data"; d.mkdir(parents=True)
        (d / "shift-share-diagnostics-REPORT.md").write_text("# Shift-share\nNo exposure-weighted regressor.\n")
        (d / "iv-diagnostics-REPORT.md").write_text("# IV\nNo instrument.\n")
        code, out = run(self.root); self.assertEqual(code, 1)
        for f in ("F4", "F7", "F12", "F13"): self.assertIn(f, out)
        (d / "shift-share-diagnostics-REPORT.md").write_text("# Shift-share\nStatus: NOT_APPLICABLE — no exposure-weighted regressor or instrument.\n")
        (d / "iv-diagnostics-REPORT.md").write_text("# IV\n**Status:** `NOT_APPLICABLE` — no instrument in any result family.\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        (d / "iv-diagnostics-REPORT.md").write_text("# IV\nStatus: NOT_APPLICABLE\n")   # no reason: not a stub
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F7", out)

    def test_deposit_copies_ignored(self):
        for d in ("work/pkg", "work/pkg_variant/dofiles", "work/ado_local", "04_replication_x"):
            (self.root / d).mkdir(parents=True)
            (self.root / d / "x.do").write_text("boottest x, reps(999)\n")
        self.assertEqual(run(self.root)[0], 0)
        (self.root / "work/scripts/package.do").write_text("boottest x, reps(999)\n")
        self.assertEqual(run(self.root)[0], 1)


    def test_superseded_list(self):
        (self.root / "work/old").mkdir(parents=True); (self.root / "work/new").mkdir(parents=True)
        (self.root / "work/old/a.do").write_text("boottest x, reps(999)\n")
        sup = self.root / "inference-superseded.csv"
        sup.write_text("path,reason,replaced_by\nwork/old,historical WCR-C runs,work/new\n")
        self.assertEqual(run(self.root)[0], 0)
        sup.write_text("path,reason,replaced_by\nwork/old,,work/new\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F5", out)
        sup.write_text("path,reason,replaced_by\nwork/old,x,work/missing\n")
        self.assertEqual(run(self.root)[0], 1)


    def test_untagged_vtf_fails_and_tagged_passes(self):
        (self.root / "work/scripts/v.do").write_text("capture noisily vtf y (x=z) [aw=w], cluster(s)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F6", out)
        (self.root / "work/scripts/v.do").write_text("capture noisily vtf y (x=z) [aw=w], cluster(s) // VtF-CR1-robustness\n* vtf in a comment\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_iv_report_needs_jackknife_vtf(self):
        d = self.root / "analysis/code-and-data"; d.mkdir(parents=True)
        (d / "iv-diagnostics-REPORT.md").write_text("VtF on CR1: [-.59, -.21]\nMOP effective F = 3.1.\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F7", out)
        (d / "iv-diagnostics-REPORT.md").write_text("VtF on CR1: [-.59, -.21]\nVtF, state jackknife inputs (F 2.98): unbounded\nMOP effective F = 3.1.\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_boottest_ar_fails_unless_tagged(self):
        f = self.root / "work/scripts/ar.do"
        f.write_text("boottest x, ar reps(9999)\nassert !missing(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F8", out)
        # Tagged AR companion row does not use jk and must pass both F8 and F1
        f.write_text("boottest x, ar reps(9999) // AR-boottest-robustness\nassert !missing(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # cluster(ar) is a cluster varname, not the ar option
        f.write_text("boottest x, cluster(ar) jk noci reps(9999)\nassert !missing(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_boottest_jk_in_comment_or_cluster_arg_fails_f1(self):
        f = self.root / "work/scripts/jk_trap.do"
        f.write_text("boottest x, reps(9999) // jk omitted\nassert !missing(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F1", out)
        f.write_text("boottest x, cluster(jk) reps(9999)\nassert !missing(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F1", out)

    def test_boottest_jk_requires_noci_and_p_assert(self):
        f = self.root / "work/scripts/jk.do"
        f.write_text("boottest x, jk reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F9", out); self.assertIn("F10", out)
        f.write_text("boottest x, jk noci reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertNotIn("F9", out); self.assertIn("F10", out)
        f.write_text("boottest x, jk noci reps(9999)\nlocal p = r(p)\nassert `p' < .\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F10", out)
        # Commented or un-negated missing(r(p)) must fail F10
        f.write_text("boottest x, jk noci reps(9999)\n// assert !missing(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F10", out)
        f.write_text("boottest x, jk noci reps(9999)\nassert missing(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F10", out)
        f.write_text("boottest x, jk noci reps(9999)\nassert r(p) < .\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        f.write_text("boottest x, jk noci reps(9999)\nassert !mi(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_honestdid_requires_universal_base_and_positive_positions(self):
        f = self.root / "work/scripts/did.do"
        f.write_text("csdid y, ivar(i) time(t) gvar(g)\nestat event, estore(cs)\nhonestdid, pre(3/6) post(7/11)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F11", out)
        f.write_text("csdid y, ivar(i) time(t) gvar(g) long2\nestat event, estore(cs)\nhonestdid, pre(-4/-1) post(0/4)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F11", out)
        f.write_text("csdid y, ivar(i) time(t) gvar(g) long2\nestat event, estore(cs)\nhonestdid, pre(3/6) post(7/11)\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        r = self.root / "work/scripts/did.R"
        r.write_text('out <- did::att_gt(yname="y", tname="t", idname="i", gname="g", data=d)\nHonestDiD::createSensitivityResults(betahat, sigma)\n')
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F11", out)
        r.write_text('out <- did::att_gt(yname="y", tname="t", idname="i", gname="g", base_period="universal", data=d)\nHonestDiD::createSensitivityResults(betahat, sigma)\n')
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_shift_share_requires_ri_and_shock_jackknife_and_allows_subheadings(self):
        d = self.root / "analysis/code-and-data"; d.mkdir(parents=True)
        p = d / "shift-share-diagnostics-REPORT.md"
        p.write_text("# Shift-share\n## Placebo-shock rejection rates\n| test | rate |\n| AKM | .18 |\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F4", out); self.assertIn("F12", out)
        p.write_text("# Shift-share\n## Placebo-shock rejection rates\n### Subheading inside section\nRandomization p = .09.\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertNotIn("F4", out); self.assertIn("F12", out)
        p.write_text("# Shift-share\nDelete-one-shock jackknife SE = .12.\n## Placebo-shock rejection rates\n### Subheading inside section\nRandomization p = .09.\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_iv_report_needs_effective_f_and_lowercase_mop_fails(self):
        d = self.root / "analysis/code-and-data"; d.mkdir(parents=True)
        p = d / "iv-REPORT.md"
        p.write_text("First-stage Cragg-Donald F = 18.4; mop up the table.\nVtF on jackknife inputs: [-.5, .2]\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F13", out)
        p.write_text("Montiel Olea-Pflueger effective F = 6.2.\nVtF on jackknife inputs: [-.5, .2]\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_cointegration_and_cv3_warns(self):
        (self.root / "work/scripts/eg.R").write_text("# Engle-Granger cointegration test\nadf <- ur.df(e, type='none', lags=2)\n")
        (self.root / "work/scripts/cv3.py").write_text(
            "# hand-coded CV3 cluster jackknife\ny_til = demean(y, fe)\nfor g in clusters:\n    b.append(ols(y_til[c != g], x_til[c != g]))\n"
        )
        code, out = run(self.root); self.assertEqual(code, 0, out)
        self.assertIn("ur.df()", out); self.assertIn("CV3/jackknife loop", out)

    def test_fixest_conley_untagged_fails(self):
        f = self.root / "work/scripts/ckk.R"
        for line in ("v <- fixest::vcov_conley(fit, cutoff = 500)\n",
                     "fit <- feols(y ~ x, d, vcov = conley(cutoff = 500))\n",
                     'fit <- feols(y ~ x, d, vcov = "conley")\n',
                     "fit <- feols(y ~ x, d, vcov = ~conley)\n",
                     "v <- vcov_conley(fit, cutoff = 500, vcov_fix = FALSE)\n",
                     "s <- summary(fit, vcov = conley(500), vcov_fix = FALSE)\n"):
            f.write_text(line)
            code, out = run(self.root)
            self.assertEqual(code, 1, line); self.assertIn("F14", out); self.assertIn("untagged", out)

    def test_fixest_conley_tagged_diagnostic_passes(self):
        f = self.root / "work/scripts/ckk.R"
        # Unrepaired variance, tagged: passes cleanly.
        f.write_text(
            "v <- vcov_conley(fit, cutoff = 500, vcov_fix = FALSE)  # conley-uniform-robustness\n"
            "s <- summary(fit, vcov = conley(500), vcov_fix = FALSE)  # conley-uniform-robustness\n"
            "b <- se(fit, vcov = conley(500), vcov_fix = F)  # conley-uniform-robustness\n"
        )
        code, out = run(self.root); self.assertEqual(code, 0, out); self.assertNotIn("eigen repair", out)
        # A deliberate with-repair comparison, tagged: passes with a WARN.
        f.write_text(
            "Vf <- vcov(m, vcov = conley(1200), vcov_fix = TRUE)  # conley-uniform-robustness: repaired, for comparison\n"
            "Vu <- vcov(m, vcov = conley(1200), vcov_fix = FALSE)  # conley-uniform-robustness\n"
        )
        code, out = run(self.root); self.assertEqual(code, 0, out); self.assertIn("eigen repair", out)

    def test_vcov_fix_inside_estimator_fails_even_when_tagged(self):
        f = self.root / "work/scripts/ckk.R"
        for line in ("fit <- feols(y ~ x, d, vcov = conley(cutoff = 500), vcov_fix = FALSE)  # conley-uniform-robustness\n",
                     'fit <- fixest::fepois(y ~ x | s, d, vcov = "conley", vcov_fix = FALSE)  # conley-uniform-robustness\n'):
            f.write_text(line)
            code, out = run(self.root)
            self.assertEqual(code, 1, line); self.assertIn("F14", out); self.assertIn("ignores it", out)

    def test_bartlett_and_conleyreg_pass_cleanly(self):
        f = self.root / "work/scripts/bartlett.R"
        f.write_text(
            "# Avoid fixest::vcov_conley(fit)\n"
            "se <- conley_bartlett_focal(xt, e, d$lon, d$lat, 1200)\n"
            "r <- conleyreg::conleyreg(y ~ x, data = d, dist_cutoff = 500)\n"
        )
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_spatial_prewhiten_without_fe_warns_when_fe_fitted(self):
        f = self.root / "work/scripts/pw.R"
        f.write_text("fit <- feols(y ~ x | state, d)\npw <- spatial_prewhiten(d$y, d$x, d[c('X', 'Y')])\n")
        code, out = run(self.root); self.assertEqual(code, 0, out); self.assertIn("spatial_prewhiten()", out)
        f.write_text("fit <- feols(y ~ x | state, d)\npw <- spatial_prewhiten(d$y, d$x, d[c('X', 'Y')], fe = NULL)\n")
        code, out = run(self.root); self.assertEqual(code, 0, out); self.assertIn("spatial_prewhiten()", out)
        f.write_text("fit <- feols(y ~ x | state, d)\npw <- spatial_prewhiten(d$y, d$x, d[c('X', 'Y')], fe = d['state'])\n")
        code, out = run(self.root); self.assertEqual(code, 0, out); self.assertNotIn("spatial_prewhiten()", out)

    def test_boottest_f10_stops_at_next_command_and_catches_rc_guard(self):
        f = self.root / "work/scripts/bt_window.do"
        # First call lacks assert; second call's assert within 6 lines must NOT rescue first call
        f.write_text(
            "boottest x, reps(9999) // WCR-C-robustness\n"
            "boottest x, jk noci reps(9999)\n"
            "assert !missing(r(p))\n"
        )
        code, out = run(self.root)
        self.assertEqual(code, 1, out); self.assertIn("F10", out); self.assertIn(":1:", out)
        # capture noisily boottest followed by `if _rc == 0 { assert !missing(r(p)) }` swallows errors
        f.write_text(
            "capture noisily boottest x, jk noci reps(9999)\n"
            "if _rc == 0 {\n"
            "    assert !missing(r(p))\n"
            "}\n"
        )
        code, out = run(self.root)
        self.assertEqual(code, 1, out); self.assertIn("F10", out)
        # Unconditional assert after capture noisily boottest still passes
        f.write_text(
            "capture noisily boottest x, jk noci reps(9999)\n"
            "assert !missing(r(p))\n"
        )
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_stata_jackknife_cluster_reghdfe_requires_nreps_assert(self):
        f = self.root / "work/scripts/jk_hdfe.do"
        f.write_text("jackknife, cluster(state) mse: reghdfe y x, absorb(fe1 fe2)\n")
        code, out = run(self.root)
        self.assertEqual(code, 1, out); self.assertIn("F15", out)
        f.write_text(
            "jackknife, cluster(state) mse: reghdfe y x, absorb(fe1 fe2)\n"
            "assert e(N_reps) == `n_clusters'\n"
        )
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_cv3_warn_ignores_string_literals_in_ledger_writers(self):
        (self.root / "work/scripts/sn_write_ledgers.py").write_text(
            'rows = [{"note": "CV3 jackknife vs reghdfe resid(e)"}]\n'
            'for r in rows:\n'
            '    print(r["note"])\n'
        )
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertNotIn("CV3/jackknife loop", out)

    def test_hand_written_wild_bootstrap_warn_ignores_combinatorics_only_script(self):
        # Arithmetic/combinatorics script mentioning Rademacher & wild-bootstrap only in print strings
        (self.root / "work/scripts/paper_printed_checks.py").write_text(
            'G = 12\n'
            'rademacher_draws = 2**G\n'
            'print("Exact wild-bootstrap combinatorics:")\n'
            'print(f"Rademacher sign draws: {rademacher_draws}")\n'
        )
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertNotIn("hand-written wild bootstrap", out)
        # Actual resampling script with Rademacher wild bootstrap in comment still warns
        (self.root / "work/scripts/wb_manual.py").write_text(
            '# Hand-written wild bootstrap with Rademacher weights\n'
            'for b in range(999):\n'
            '    w = rng.choice([-1, 1], size=12)\n'
        )
        code2, out2 = run(self.root)
        self.assertEqual(code2, 0, out2)
        self.assertIn("hand-written wild bootstrap", out2)

    def test_f3_allows_plain_prose_wild_cluster_bootstrap_in_summary_and_issues(self):
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis\n"
            "## What the paper establishes and what it does not\n"
            "Under a wild cluster bootstrap across regions, the gap is not significant.\n"
            "## Estimator table\n"
            "Wild cluster bootstrap (WCR-S) p = 1.00.\n"
        )
        (self.root / "ISSUES.md").write_text(
            "## Summary\nA wild cluster bootstrap at the regional level yields p = 1.00.\n"
        )
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        # Bare technical acronym WCR still fails everywhere, even in Section 2 / ISSUES.md
        (self.root / "ISSUES.md").write_text("## Summary\nBare WCR p = 1.00.\n")
        code2, out2 = run(self.root)
        self.assertEqual(code2, 1, out2)
        self.assertIn("F3 ISSUES.md:2", out2)
        # Technical sections still require the variant on "wild cluster bootstrap"
        (self.root / "ISSUES.md").unlink()
        (self.root / "SYNTHESIS.md").write_text(
            "# Synthesis\n"
            "## What the paper establishes and what it does not\n"
            "Under a wild cluster bootstrap across regions, the gap is not significant.\n"
            "## Estimator table\n"
            "Wild cluster bootstrap p = 1.00.\n"
        )
        code3, out3 = run(self.root)
        self.assertEqual(code3, 1, out3)
        self.assertIn("F3 SYNTHESIS.md:5", out3)

    def test_cv3_warn_ignores_python_def_resid_helper_and_unrelated_loops(self):
        # Pattern from real IV/validity scripts: helper `def resid(...)` using lstsq + later loops
        (self.root / "work/scripts/iv_core.py").write_text(
            "# Computes CV3 cluster jackknife\n"
            "def resid(A, W):\n"
            "    coef, *_ = np.linalg.lstsq(W, A, rcond=None)\n"
            "    return A - W @ coef\n"
            "def jack(d, clusters):\n"
            "    out = []\n"
            "    for g in clusters:\n"
            "        out.append(resid(d[d.c != g].y, d[d.c != g].W))\n"
            "    return out\n"
            "zt = resid(z, W)\n"
            "for lo, hi in [(0, 50), (50, 100)]:\n"
            "    print(lo, hi)\n"
        )
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertNotIn("CV3/jackknife loop", out)

if __name__ == "__main__":
    unittest.main()
