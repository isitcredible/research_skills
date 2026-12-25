#!/usr/bin/env python3
"""Tests for the code-translator skill (scan_package.py, ports.py, and lib/)."""
import ast
import importlib.util
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

SKILL_DIR = Path(__file__).resolve().parents[2]
SCRIPTS = SKILL_DIR / "scripts"
REFS = SKILL_DIR / "references"
LIB = SKILL_DIR / "lib"


def run_script(name, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / name), *args],
        capture_output=True,
        text=True,
    )


class ScanPackageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_open_local_delimit_mata_and_structure(self):
        (self.root / "analysis.do").write_text(
            "version 14.2\n"
            "/* block comment with gsem y x */\n"
            "program define myhelper\n"
            "  display 1\n"
            "end\n"
            "mata:\n"
            "  gsem_not_a_cmd = 1\n"
            "end\n"
            "#delimit ;\n"
            "xi: regress y i.g ///\n"
            "  x1, vce(cluster cl);\n"
            "#delimit cr\n"
            "foreach k in 1 2 {\n"
            "  qui reghdfe y i.g x1, absorb(fe)\n"
            "}\n"
            "myhelper\n",
            encoding="utf-8",
        )
        # Vendored .ado of a ported command should be listed, not scanned
        (self.root / "reghdfe.ado").write_text("gsem y x\n", encoding="utf-8")
        # MATLAB file with known shim
        (self.root / "model.m").write_text(
            "% readtable('comment.csv')\n"
            "opts = optimoptions('fmincon');\n",
            encoding="utf-8",
        )

        r = run_script("scan_package.py", str(self.root), "--by-file")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Vendored .ado files of ported commands", r.stdout)
        self.assertIn("reghdfe.ado", r.stdout)
        self.assertIn("LOCAL", r.stdout)
        self.assertIn("myhelper", r.stdout)
        self.assertIn("MATLAB-SHIM", r.stdout)
        self.assertIn("optimoptions", r.stdout)
        self.assertIn("version 14.2", r.stdout)
        self.assertIn("Estimations inside loops", r.stdout)
        self.assertIn("reghdfe@", r.stdout)
        self.assertIn("Files using factor variables both with `xi:` and bare", r.stdout)
        self.assertNotIn("true-GAP", r.stdout)

    def test_gap_command_exits_two(self):
        (self.root / "gap.do").write_text("gsem (y <- x)\n", encoding="utf-8")
        r = run_script("scan_package.py", str(self.root))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("true-GAP command(s): ['gsem']", r.stdout)

    def scan(self, text, name="a.do"):
        (self.root / name).write_text(text, encoding="utf-8")
        r = run_script("scan_package.py", str(self.root))
        self.assertEqual(r.stderr, "")
        return r

    def test_mata_blocks_are_listed_with_line_and_length(self):
        r = self.scan(
            "/* two\n   lines */\n"
            "mata:\n"
            "real colvector mygmm(x)\n{\n  return(x)\n}\n"
            "end\n"
            "regress y x\n"
            "mata: st_matrix(\"b\", mygmm(1))\n"
            "mata clear\n"
            "capture mata {\n  if (1) {\n    a = 1\n  }\n}\n"
            "probit y x\n")
        for line in ("a.do:3   6 line(s)", "a.do:10   1 line(s)", "a.do:12   5 line(s)"):
            self.assertIn(line, r.stdout)
        self.assertIn("3 block(s), 12 line(s)", r.stdout)
        self.assertIn("regress×1", r.stdout)
        self.assertIn("probit×1", r.stdout)
        self.assertNotIn("UNKNOWN", r.stdout)

    def test_an_unclosed_mata_block_and_a_mata_file_are_reported(self):
        self.scan("mata\nx = 1\nregress y x\n")
        r = self.scan("real f() return(1)\n", name="lib.mata")
        self.assertIn("a.do:1   3 line(s)   (no end found", r.stdout)
        self.assertIn("lib.mata:1   1 line(s)", r.stdout)

    def test_options_decide_the_class_of_the_known_gaps(self):
        for stmt, label in (
            ("xtreg y x, re vce(robust)", "xtreg, re"),
            ("xtreg y x if inlist(a, 1, 2)", "xtreg, re"),
            ("xi: xtreg y i.a, be", "xtreg, be"),
            ("eststo m1: qui xtreg y x, mle", "xtreg, mle"),
            ("xtpoisson y x, irr", "xtpoisson, re"),
            ("xtlogit y x, pa", "xtlogit, pa"),
            ("acreg y x, network links_mat(l*) id(i) time(t)", "acreg, links_mat network"),
            ("acreg y x [pw=w], spatial latitude(a) longitude(b) dist(9)", "acreg, [weight]"),
        ):
            with self.subTest(stmt):
                r = self.scan(stmt + "\n")
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertRegex(r.stdout, r"GAP +" + label.replace("[", r"\[").replace("]", r"\]"))

    def test_supported_options_stay_open(self):
        for stmt, expected in (
            ("xtreg y x if inlist(a, 1, 2), fe vce(cluster re)", "xtreg"),
            ("xtlogit y x", "xtlogit"),
            ("xtpoisson y x, fe", "xtpoisson"),
            ("bysort g: xtreg y x, fe", "xtreg"),
            ("xtivreg y (x = z), fe", "xtivreg"),
            ("acreg y x, spatial latitude(a) longitude(b) dist(9) bartlett", "acreg"),
            ("acreg y x, spatial latitude(a) longitude(b) dist(9) id(network) time(year)", "acreg"),
        ):
            with self.subTest(stmt):
                r = self.scan(stmt + "\n")
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertNotIn("GAP", r.stdout)
                self.assertIn(expected, r.stdout)

    def test_prefix_and_nested_paren_regressions(self):
        for stmt, needle in (
            ("bysort g: gsem (y <- x)", "gsem"),
            ("svy: xtreg y x, re", "xtreg, re"),
            ("xtreg y x, vce(bootstrap, reps(50) fe) re", "xtreg, re"),
            ("`qui' gsem (y <- x)", "gsem"),
            ("`qui': gsem (y <- x)", "gsem"),
            ("$qui: gsem (y <- x)", "gsem"),
            ("``qui'' gsem (y <- x)", "gsem"),
            ("{ gsem (y <- x) }", "gsem"),
            ("if r(N) > 0 gsem (y <- x)", "gsem"),
            ("if `flag' == 1 xtreg y x, re", "xtreg, re"),
            ('if "`x\'" != "" qui: gsem (y <- x)', "gsem"),
            ("if (a == 1 & b == 2) gsem (y <- x)", "gsem"),
            ("if x == 1 { gsem (y <- x) }", "gsem"),
            ("} else gsem (y <- x)", "gsem"),
            ("} else if x == 2 gsem (y <- x)", "gsem"),
        ):
            with self.subTest(stmt):
                r = self.scan(stmt + "\n")
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn(needle, r.stdout)

    def test_macro_before_comma_and_bare_xtivreg2_isolation(self):
        r = self.scan("acreg y x `opts'\n")
        self.assertRegex(r.stdout, r"PARTIAL +acreg, <macro>")
        r2 = self.scan("xtivreg2 y (x = z)\nxtivreg2 y (x = z), fe\n")
        self.assertEqual(r2.returncode, 2, r2.stdout)
        self.assertRegex(r2.stdout, r"GAP +xtivreg2, <no-model>×1")
        self.assertRegex(r2.stdout, r"OPEN +xtivreg2×1")

    def test_options_held_in_a_macro_are_flagged(self):
        r = self.scan("xtreg y x, `opts'\n")
        self.assertRegex(r.stdout, r"PARTIAL +xtreg, <macro>")

    def test_the_scanner_and_the_database_agree(self):
        spec = importlib.util.spec_from_file_location("scan_package", SCRIPTS / "scan_package.py")
        scan = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scan)
        c = sqlite3.connect(REFS / "ports.sqlite")
        rows = c.execute("SELECT keyword, class FROM commands WHERE section = 'Estimation'").fetchall()
        c.close()
        known = {}
        for words, cls in rows:
            for w in words.split():
                known.setdefault(w, set()).add(cls)
        for cmd in scan.PARTIAL:
            self.assertIn("PARTIAL", known.get(cmd, ()), cmd)
        for cmd in scan.GAP:
            self.assertEqual(known.get(cmd), {"GAP"}, cmd)
        for cmd in ("xtreg", "xtivreg", "xtpoisson", "acreg"):
            self.assertEqual(known[cmd], {"OPEN", "GAP"}, cmd)


class PortsKBTest(unittest.TestCase):
    def test_cli_queries(self):
        r = run_script("ports.py", "cmd", "reghdfe")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("reghdfe_stata", r.stdout)

        r = run_script("ports.py", "cmd", "not_a_real_stata_cmd")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("not in the command map", r.stdout)

        r = run_script("ports.py", "search", "collinearity", "xi")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("convention", r.stdout)

        r = run_script("ports.py", "show", "A1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("stata_rmcoll", r.stdout)

        r = run_script("ports.py", "show", "stata_reg")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("stata_reg", r.stdout)

        r = run_script("ports.py", "package", "Nunn")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Nunn", r.stdout)

        r = run_script("ports.py", "show", "NO_SUCH_ID")
        self.assertNotEqual(r.returncode, 0)

    def test_sql_dump_matches_sqlite_and_views(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy_dir = Path(tmp) / "code-translator"
            shutil.copytree(SCRIPTS, copy_dir / "scripts", ignore=shutil.ignore_patterns("__pycache__", "tests"))
            (copy_dir / "references").mkdir()
            shutil.copy2(REFS / "ports.sql", copy_dir / "references" / "ports.sql")

            r_load = subprocess.run(
                [sys.executable, str(copy_dir / "scripts" / "ports.py"), "load"],
                capture_output=True, text=True,
            )
            self.assertEqual(r_load.returncode, 0, r_load.stderr)

            r_render = subprocess.run(
                [sys.executable, str(copy_dir / "scripts" / "ports.py"), "render"],
                capture_output=True, text=True,
            )
            self.assertEqual(r_render.returncode, 0, r_render.stderr)

            self.assertEqual(
                (copy_dir / "references" / "COMMANDS.md").read_text(encoding="utf-8"),
                (REFS / "COMMANDS.md").read_text(encoding="utf-8"),
            )
            self.assertEqual(
                (copy_dir / "references" / "CONVENTIONS.md").read_text(encoding="utf-8"),
                (REFS / "CONVENTIONS.md").read_text(encoding="utf-8"),
            )

            c_orig = sqlite3.connect(REFS / "ports.sqlite")
            c_new = sqlite3.connect(copy_dir / "references" / "ports.sqlite")
            try:
                for tbl in ("commands", "ports", "conventions", "sources",
                            "convention_packages", "convention_keywords", "proposals"):
                    self.assertEqual(
                        c_orig.execute(f"SELECT count(*) FROM {tbl}").fetchone()[0],
                        c_new.execute(f"SELECT count(*) FROM {tbl}").fetchone()[0],
                        f"row count mismatch in {tbl}",
                    )
                self.assertEqual(c_orig.execute("SELECT count(*) FROM proposals").fetchone()[0], 0)
            finally:
                c_orig.close()
                c_new.close()


class PortLibraryTest(unittest.TestCase):
    def test_lib_files_and_syntax(self):
        for fn in ("common.R", "common.py", "LICENSE", "NOTICE"):
            p = LIB / fn
            self.assertTrue(p.is_file(), f"missing {p}")
            self.assertGreater(p.stat().st_size, 100)

        py_src = (LIB / "common.py").read_text(encoding="utf-8")
        tree = ast.parse(py_src, filename=str(LIB / "common.py"))
        fn_names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
        for expected in ("stata_reg", "stata_areg", "reghdfe_stata", "cem_stata",
                         "stata_merge", "stata_rng", "st_round", "st_gt"):
            self.assertIn(expected, fn_names)

        if shutil.which("Rscript"):
            r = subprocess.run(
                ["Rscript", "-e", f'parse("{LIB / "common.R"}")'],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stderr)

    @unittest.skipUnless(
        all(importlib.util.find_spec(m) is not None for m in ("numpy", "pandas", "scipy")),
        "numpy/pandas/scipy not installed in this Python",
    )
    def test_common_py_loads_and_runs_helpers(self):
        ns = {"__name__": "code_translator_common_test"}
        src = (LIB / "common.py").read_text(encoding="utf-8")
        exec(compile(src, str(LIB / "common.py"), "exec"), ns)

        # Stata half-away-from-zero rounding
        self.assertEqual(float(ns["st_round"](2.5)), 3.0)
        self.assertEqual(float(ns["st_round"](-2.5)), -2.0)

        # Stata missing > every number
        import numpy as np
        gt = ns["st_gt"](np.array([1.0, np.nan, -5.0]), 0.0)
        self.assertEqual(list(gt), [True, True, False])

        # Stata mt64 RNG deterministic across instances
        u1 = ns["stata_runiform"](5, 12345)
        u2 = ns["stata_runiform"](5, 12345)
        self.assertTrue(np.array_equal(u1, u2))
        self.assertEqual(len(u1), 5)

        # Core OLS estimator matches exact linear relationship
        import pandas as pd
        df = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0, 5.0], "y": [3.0, 5.0, 7.0, 9.0, 11.0]})
        fit = ns["stata_reg"](df, "y", ["x"])
        self.assertAlmostEqual(float(fit["b"]["x"]), 2.0, places=10)
        self.assertAlmostEqual(float(fit["b"]["_cons"]), 1.0, places=10)


if __name__ == "__main__":
    unittest.main()
