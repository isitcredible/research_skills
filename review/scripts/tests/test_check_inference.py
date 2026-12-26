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

    def test_a_wild_bootstrap_cited_without_the_word_cluster_fails_too(self):
        (self.root / "SYNTHESIS.md").write_text("The wild bootstrap p-value is 0.03.\nThe wild bootstrap (WCR-S) p-value is 0.04.\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("SYNTHESIS.md:1", out); self.assertNotIn("SYNTHESIS.md:2", out)

    def test_handoff_excluded_files_skipped(self):
        (self.root / "analysis").mkdir(parents=True, exist_ok=True)
        (self.root / "analysis/notes.md").write_text("old WCR p .01\n")
        self.assertEqual(run(self.root)[0], 1)
        (self.root / "HANDOFF.md").write_text("## inputs\n- SYNTHESIS.md\n## excluded\n- analysis/notes.md | exploratory | notes\n## conflicts\n")
        self.assertEqual(run(self.root)[0], 0)

    def test_handoff_excluded_folder_covers_everything_beneath_it(self):
        (self.root / "analysis/old").mkdir(parents=True)
        (self.root / "analysis/old/notes.md").write_text("old WCR p .01\n")
        for entry, rc in (("analysis/old/", 0), ("analysis/old", 0), ("analysis/ol", 1)):
            (self.root / "HANDOFF.md").write_text(f"## excluded\n- {entry} | exploratory | notes\n## conflicts\n")
            self.assertEqual(run(self.root)[0], rc, entry)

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

    def test_boottest_ar_and_nonull_follow_f1(self):
        f = self.root / "work/scripts/ar.do"
        # boottest >= 4.5.4 fixes AR null imposition and jk non-zero nulls/CIs: ar jk passes directly
        f.write_text("boottest x, ar jk reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # ar without jk is null-imposed WCR-C: fails F1 unless tagged as robustness
        f.write_text("boottest x, ar reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F1", out)
        f.write_text("boottest x, ar reps(9999) // WCR-C-robustness\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # Legacy AR-boottest-robustness tag stays accepted for backwards compatibility
        f.write_text("boottest x, ar reps(9999) // AR-boottest-robustness\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # nonull with jk (WCU-S) fails F1 unless tagged as WCU robustness
        f.write_text("boottest x, ar jk nonull reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F1", out)
        f.write_text("boottest x, ar jk nonull reps(9999) // WCU-S-robustness\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # cluster(ar) is a cluster varname, not an option
        f.write_text("boottest x, cluster(ar) jk reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_boottest_jk_in_comment_or_cluster_arg_fails_f1(self):
        f = self.root / "work/scripts/jk_trap.do"
        f.write_text("boottest x, reps(9999) // jk omitted\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F1", out)
        f.write_text("boottest x, cluster(jk) reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F1", out)

    def test_boottest_jk_ci_without_noci_or_p_assert_passes(self):
        # F8–F10 retired once boottest >= 4.5.4 fixed jk CIs, AR null imposition, and _rc exit
        f = self.root / "work/scripts/jk.do"
        f.write_text("boottest x, jk reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        f.write_text("boottest x = 0.2, jk level(90) reps(9999)\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # Legacy noci + assert !missing(r(p)) scripts remain green
        f.write_text("boottest x, jk noci reps(9999)\nassert !missing(r(p))\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)

    def test_honestdid_requires_universal_base_and_positive_positions(self):
        f = self.root / "work/scripts/did.do"
        f.write_text("csdid y, ivar(i) time(t) gvar(g)\nestat event, post\nhonestdid, pre(1/3) post(5/8)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F11", out)
        f.write_text("csdid y, ivar(i) time(t) gvar(g) base_period(varying)\nestat event, post\nhonestdid, pre(1/3) post(5/8)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F11", out)
        f.write_text("csdid y, ivar(i) time(t) gvar(g) base_period(universal)\nestat event, post\nhonestdid, pre(-4/-1) post(0/4)\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertIn("F11", out)
        # csdid >= 2.0 canonical base_period(universal) passes
        f.write_text("csdid y, ivar(i) time(t) gvar(g) base_period(universal)\nestat event, post\nhonestdid, pre(1/3) post(5/8)\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # csdid 1.8x / legacy long2 also passes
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

    def test_f4_accepts_shares_margin_not_applicable_line(self):
        d = self.root / "analysis/code-and-data"; d.mkdir(parents=True)
        p = d / "shift-share-diagnostics-REPORT.md"
        jk = "Shock-level jackknife: not applicable — design defended on the shares.\n"
        # The exact form, with no section at all.
        p.write_text("# Shift-share\n" + jk + "Placebo-shock rejection rates: not applicable — shares margin\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # Markdown emphasis, a hyphen for the dash, different case, and a trailing reason are tolerated.
        for line in ("**Placebo-shock rejection rates:** not applicable - shares margin (enclave instrument).",
                     "- `Placebo-shock rejection rates: not applicable — shares margin`",
                     "placebo-shock rejection rates: Not applicable – shares margin; the paper makes no shock-level claim"):
            p.write_text("# Shift-share\n" + jk + line + "\n")
            code, out = run(self.root); self.assertEqual(code, 0, (line, out))
        # The line also clears a section that carries no randomization p, and may itself be the heading.
        p.write_text("# Shift-share\n" + jk + "## Placebo-shock rejection rates\nPlacebo-shock rejection rates: not applicable — shares margin\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        p.write_text("# Shift-share\n" + jk + "## Placebo-shock rejection rates: not applicable — shares margin\nSee the margin adjudication.\n")
        code, out = run(self.root); self.assertEqual(code, 0, out)
        # It leaves F12 owed.
        p.write_text("# Shift-share\nPlacebo-shock rejection rates: not applicable — shares margin\n")
        code, out = run(self.root); self.assertEqual(code, 1); self.assertNotIn("F4", out); self.assertIn("F12", out)

    def test_f4_not_applicable_needs_the_shares_margin_reason(self):
        d = self.root / "analysis/code-and-data"; d.mkdir(parents=True)
        p = d / "shift-share-diagnostics-REPORT.md"
        jk = "Shock-level jackknife (CV3) SE = .14.\n"
        # Any other reason, or none, does not exempt the run: only the shares margin does.
        for line in ("Placebo-shock rejection rates: not applicable — too few shocks",
                     "Placebo-shock rejection rates: not applicable",
                     "Placebo-shock rejection rates: not applicable — shocks margin",
                     "Placebo-shock rejection rates are not applicable on the shares margin."):
            p.write_text("# Shift-share\n" + jk + line + "\n")
            code, out = run(self.root); self.assertEqual(code, 1, (line, out)); self.assertIn("F4", out)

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

    # ---- F3 and the paper's own words in a CSV --------------------------------
    HEAD = "claim_id,claim,page,centrality,kind,holds,strongest_defence,status,evidence\n"

    def f3(self, text, name="analysis/claims/claim-ledger.csv"):
        """The F3 line numbers a run gives for one CSV."""
        p = self.root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8")
        code, out = run(self.root)
        lines = [int(l.split(f"F3 {name}:")[1].split(":")[0]) for l in out.splitlines() if l.startswith("F3 ")]
        self.assertEqual(code, 1 if lines else 0, out)
        p.unlink()
        return lines

    def test_f3_skips_the_ledgers_columns_of_the_papers_words(self):
        self.assertEqual(self.f3(self.HEAD +
            'CL01,We report p-values from the wild cluster bootstrap.,3,headline,description,holds,none,settled,a.log\n'
            'CL02,"One, two.\nWild cluster bootstrap p-values are in brackets.",3,headline,description,holds,'
            '"The authors use the wild cluster bootstrap (WCR), p. 9",settled,a.log\n'), [])
        # the same words in any other column, or in another file's `claim` column, are the review's
        self.assertEqual(self.f3(self.HEAD +
            'CL01,A claim.,3,headline,description,holds,none,settled,a.log\n'
            'CL02,We use the wild cluster bootstrap.,3,headline,description,holds,none,settled,wild cluster bootstrap p = .04\n'), [3])
        self.assertEqual(self.f3("claim,x\nthe wild cluster bootstrap p is .04,1\n", "analysis/paper/robustness-claims.csv"), [2])

    def test_f3_skips_quoted_spans_in_a_cell_and_nothing_round_them(self):
        name = "analysis/code-and-data/results.csv"
        for cell, bad in (
                ('"The note says ""p-values from the wild cluster bootstrap"" (p. 4)"', False),
                ('The note says “wild cluster bootstrap” (p. 4)', False),
                ('note: "wild cluster bootstrap" p. 4', False),
                # the review's own statement beside a quotation, and between two of them
                ('"The note says ""wild cluster bootstrap""; our WCR p is .04"', True),
                ('"""Table 2"" by the wild cluster bootstrap, as in ""Table 3"""', True),
                # an ordinary quoted cell is not a quotation, nor is an inch mark or an unclosed mark
                ('"wild cluster bootstrap, p = .04"', True),
                ('"5"" pipes by the wild cluster bootstrap, 6"" pipes too"', True),
                ('"He said ""we use the wild cluster bootstrap, p. 4"', True),
                ('“wild cluster bootstrap p = .04', True)):
            self.assertEqual(self.f3(f"id,notes\nr1,{cell}\n", name), [2] if bad else [], cell)
        # a variant named in the quotation still counts for the line, as before
        self.assertEqual(self.f3('id,notes\nr1,"wild cluster bootstrap (""WCR-S"")"\n', name), [])

    def test_f3_skips_no_column_where_the_cells_cannot_be_told_apart(self):
        own = "wild cluster bootstrap p = .04"
        # an unclosed quotation mark in `claim` would otherwise swallow the rest of the file
        self.assertEqual(self.f3(self.HEAD + f'CL01,"A claim.,3,headline,description,holds,none,settled,{own}\n'), [2])
        # an unquoted comma shifts the row by one, so `strongest_defence` holds another column's text
        self.assertEqual(self.f3(self.HEAD + f"CL01,A claim, with a comma,3,headline,description,{own},none,settled,a.log\n"), [2])
        self.assertEqual(self.f3(self.HEAD + f"CL01,{own}\n"), [2])

    def test_f3_skips_quotations_in_a_report_and_nothing_round_them(self):
        name = "review/code-and-data-REPORT.md"
        quote = "We report wild cluster bootstrap p-values."
        for text, bad in (
                (f'The paper says "{quote}" (p. 4).', []), (f"The paper says “{quote}” (p. 4).", []),
                (f"> {quote}\n> WCR throughout.", []), (f"   > {quote}", []),
                ('The paper says "We report wild\ncluster bootstrap p-values and\nwild cluster bootstrap CIs." (p. 4)', []),
                (f'| C1 | "{quote}" | p. 4 |', []),
                # the review's own statement: bare, beside a quotation, between two, or after a block quote
                (quote, [1]), (f'"{quote}" Our WCR p is .04.', [1]),
                ('"Table 2" by the wild cluster bootstrap, as in "Table 3"', [1]),
                ("“Table 2” by the wild cluster bootstrap, as in “Table 3”", [1]),
                (f"> {quote}\n\nOur wild cluster bootstrap p is .04.", [3]),
                (f"> {quote}\nOur wild cluster bootstrap p is .04.", [2]),
                ("p > 0.05 by the wild cluster bootstrap", [1]),
                # inch marks, and a mark left open, which reaches no quotation further down
                ('5" pipes by the wild cluster bootstrap, 6" pipes too', [1]),
                ('He said "we use the wild cluster bootstrap, p. 4', [1]),
                ('He said "yes.\n\nOur wild cluster bootstrap p is .04."', [3]),
                ('- He said "yes.\n- Our wild cluster bootstrap p is .04."', [2]),
                ("He said “yes. Our wild cluster bootstrap p is .04, “Table 3”.", [1]),
                # fenced code is not a quotation
                ('```\n> boottest x  // wild cluster bootstrap\nnote "wild cluster bootstrap p"\n```\n"' + quote + '"', [2, 3])):
            self.assertEqual(self.f3(text + "\n", name), bad, text)
        # the synthesis and the digest's ledger are read the same way
        self.assertEqual(self.f3('## Summary\nThey "use WCR p-values"; so WCR it is.\n> WCR\n', "ISSUES.md"), [2])

    def test_report_own_words_keeps_every_line_and_length(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import check_inference as ci
        text = 'a "b\nc" d\r\n> e\n```r\n"f"\n```\n| "g" |\n\n“h”'
        own = ci.report_own_words(text)
        self.assertEqual((len(own), len(own.splitlines())), (len(text), len(text.splitlines())))
        self.assertEqual(own.split(), ["a", "d", "```r", '"f"', "```", "|", "|"])

    def test_csv_cells_split_as_the_csv_module_does(self):
        import csv, io
        sys.path.insert(0, str(SCRIPT.parent))
        import check_inference as ci
        for text in ('a,b,c\n1,"x, ""y""\nz",3\n', "a,b\r\n1,\r\n,2\r\n", 'a\n""\n', 'a,b\n1,he "said, so"\n',
                     "a,b\n\n1,2", ""):
            got = [[text[a:b].replace('""', '"') if q else text[a:b] for a, b, q in row] for row in ci.csv_cells(text)]
            self.assertEqual(got, [r for r in csv.reader(io.StringIO(text, newline="")) if r], repr(text))
        self.assertIsNone(ci.csv_cells('a,"b\n1,2\n'))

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

    def test_f7_rejects_cr1_null_imposed_ar_and_ar1_false_positives(self):
        rep = self.root / "analysis/code-and-data/iv-diagnostics-REPORT.md"
        rep.parent.mkdir(parents=True, exist_ok=True)
        for bad_line in (
            "WCR-S p = 0.04; residuals show AR(1) autocorrelation; effective F = 12.1\n",
            "WCR-S p = 0.04; residuals follow AR(p) errors; effective F = 12.1\n",
            "Null-imposed AR confidence set with ordinary CR1 clustered errors; effective F = 12.1\n",
            "The jackknife AR set was not computed; effective F = 12.1\n",
            "The jackknife AR set has not been computed; effective F = 12.1\n",
            "WCR-S p=.03; no Anderson-Rubin set is available; effective F = 12.1\n",
            "WCR-S p=.03. No Anderson-Rubin set is available. Effective F = 12.1\n",
            "WCR-S p=.03, and no Anderson-Rubin set is available; effective F = 12.1\n",
            "The jackknife AR set is unavailable; effective F = 12.1\n",
            "The jackknife AR set cannot be computed; effective F = 12.1\n",
            "Could not compute WCR-S Anderson-Rubin CI; effective F = 12.1\n",
            "No jackknife AR set reported; effective F = 12.1\n",
            "Jackknife VtF: omitted; effective F = 12.1\n",
            "Jackknife AR: —; effective F = 12.1\n",
            "| Method | Result |\n| --- | --- |\n| Jackknife AR | not computed |\nEffective F = 12.1\n",
            "| Method | Clusters | Result |\n| --- | --- | --- |\n| Jackknife AR | 20 | was not computed |\nEffective F = 12.1\n",
            "| Spec | Jackknife AR | Jackknife VtF |\n| --- | --- | --- |\n| (1) | not computed | omitted |\nEffective F = 12.1\n",
        ):
            rep.write_text(bad_line)
            code, out = run(self.root)
            self.assertEqual(code, 1, (bad_line, out))
            self.assertIn("F7 ", out, (bad_line, out))
        for good_line in (
            "Null-imposed Anderson-Rubin set via WCR-S (`boottest y, ar jk`); effective F = 12.1\n",
            "`boottest y, ar jk`: 95% CI [-0.2, 0.8]; effective F = 12.1\n",
            "Delete-one-cluster jackknife AR set is unbounded (does not exclude zero); effective F = 4.5\n",
            "Jackknife AR set computed after dropping missing rows; effective F = 12.1\n",
            "Randomization inference on the Anderson-Rubin statistic p = 0.08; effective F = 9.2\n",
            "Jackknife AR set [0.1, 0.9]; VtF not reported; effective F = 12.1\n",
            "Jackknife AR set is unbounded; VtF not reported; effective F = 4.5\n",
            "Jackknife AR set [0.1, 0.9]. VtF was not computed. Effective F = 12.1\n",
            "WCR-S Anderson-Rubin test cannot reject zero (p = 0.32); effective F = 12.1\n",
            "| Spec | AR | VtF |\n| --- | --- | --- |\n| (1) | Jackknife AR [0.1, 0.9] | VtF not reported |\nEffective F = 12.1\n",
            "| Spec | Jackknife AR | Jackknife VtF |\n| --- | --- | --- |\n| (1) | [-0.2, 0.8] | not reported |\nEffective F = 12.1\n",
            "| Method | Clusters | Result | Notes |\n| --- | --- | --- | --- |\n| Jackknife AR | 20 | [-0.2, 0.8] | — |\nEffective F = 12.1\n",
            "| Test | Estimator | 95% CI |\n| --- | --- | --- |\n| Anderson-Rubin | WCR-S | [-0.2, 0.8] |\nEffective F = 12.1\n",
        ):
            rep.write_text(good_line)
            code, out = run(self.root)
            self.assertEqual(code, 0, (good_line, out))

if __name__ == "__main__":
    unittest.main()
