#!/usr/bin/env python3
"""Tests for source_accounting.py — within/between splits, IV FS/RF alignment,
opposite-sign cancellation, high-cardinality FEs, weights, and cross-link compare.

Run: python3 -m unittest discover -s review/scripts/tests
"""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np

SCRIPT = Path(__file__).resolve().parents[1] / "source_accounting.py"


def run_sa(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def write_rows(path, fieldnames, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


class SourceAccountingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_collinear_with_group_surfaces_100pct_between_0pct_within(self):
        """Matches the fixture geometry: regressor constant within region looks 50/50
        in total shares but is 100% between-region and 0% within-region."""
        rows = []
        baselines = [9, 10, 8, 10, 9, 11, 10, 9, 8, 9, 9, 10]
        west_y = [10, 11, 9, 11, 10, 12, 11, 10, 9, 10, 10, 11]
        east_y = [13, 14, 12, 14, 13, 15, 14, 13, 12, 13, 13, 20]
        for i in range(12):
            rows.append({"region": "West", "training": 0, "baseline": baselines[i], "output": west_y[i]})
            rows.append({"region": "East", "training": 1, "baseline": baselines[i], "output": east_y[i]})
        data = self.root / "fixture.csv"
        write_rows(data, ["region", "training", "baseline", "output"], rows)
        out_json = self.root / "out.json"
        code, out = run_sa("--data", str(data), "--mode", "ols",
                           "--x", "training", "--y", "output",
                           "--controls", "baseline", "--group", "region",
                           "--json", str(out_json))
        self.assertEqual(code, 0, out)
        res = json.loads(out_json.read_text())
        self.assertAlmostEqual(res["estimates"]["output"]["pooled_slope"], 3.5, places=6)
        self.assertAlmostEqual(res["raw_focal_within_var_share"], 0.0, places=9)
        self.assertAlmostEqual(res["raw_focal_between_var_share"], 1.0, places=9)
        dec_xx = res["decompositions"]["identifying_var"]
        dec_xy = res["decompositions"]["num_output"]
        self.assertAlmostEqual(dec_xx["within_share"], 0.0, places=9)
        self.assertAlmostEqual(dec_xx["between_share"], 1.0, places=9)
        self.assertAlmostEqual(dec_xy["within_share"], 0.0, places=9)
        self.assertAlmostEqual(dec_xy["between_share"], 1.0, places=9)
        # Total shares read 50/50, proving why the within/between split is needed
        for g in dec_xy["groups"]:
            self.assertAlmostEqual(g["share"], 0.5, places=6)
        self.assertTrue(any("COLLINEAR_WITH_GROUP" in f for f in res["flags"]))

    def test_iv_split_identifying_margin_and_opposite_sign(self):
        """Synthetic IV where Group A supplies FS and Group B supplies RF, plus
        opposite-sign cancellation in Group C."""
        rng = np.random.default_rng(42)
        rows = []
        # Group A: strong FS (d = 2*z), near-zero RF (y = 0.05*z)
        for _ in range(100):
            z = float(rng.normal())
            rows.append({"grp": "A", "z": z, "d": 2.0 * z + 0.1 * float(rng.normal()),
                         "y": 0.05 * z + 0.1 * float(rng.normal())})
        # Group B: weak/zero FS (d = 0.05*z), strong RF (y = 2.0*z)
        for _ in range(100):
            z = float(rng.normal())
            rows.append({"grp": "B", "z": z, "d": 0.05 * z + 0.1 * float(rng.normal()),
                         "y": 2.0 * z + 0.1 * float(rng.normal())})
        # Group C: opposite-sign FS (d = -0.5*z), positive RF (y = 0.5*z)
        for _ in range(60):
            z = float(rng.normal())
            rows.append({"grp": "C", "z": z, "d": -0.5 * z + 0.1 * float(rng.normal()),
                         "y": 0.5 * z + 0.1 * float(rng.normal())})
        data = self.root / "iv.csv"
        write_rows(data, ["grp", "z", "d", "y"], rows)
        out_json = self.root / "iv.json"
        out_csv = self.root / "iv.csv.out"
        code, out = run_sa("--data", str(data), "--mode", "iv",
                           "--z", "z", "--d", "d", "--y", "y",
                           "--fe", "grp", "--group", "grp",
                           "--json", str(out_json), "--csv", str(out_csv))
        self.assertEqual(code, 0, out)
        res = json.loads(out_json.read_text())
        fs = res["decompositions"]["first_stage"]
        rf = res["decompositions"]["reduced_form_y"]
        # With group FE absorbed, between share must be ~0 and within share ~1
        self.assertAlmostEqual(fs["within_share"], 1.0, places=6)
        self.assertAlmostEqual(fs["between_share"], 0.0, places=6)
        self.assertAlmostEqual(rf["within_share"], 1.0, places=6)
        # Opposite-sign cancellation flagged on FS (Group C negative, Group A > 100%)
        self.assertTrue(fs["opposite_sign_cancellation"])
        self.assertIn("C", fs["negative_share_groups"])
        self.assertIn("A", fs["over_100pct_groups"])
        # FS vs RF divergence should be large
        cmp = res["comparisons"][0]
        self.assertGreater(cmp["l1_divergence"], 0.8)
        self.assertTrue(out_csv.is_file())

    def test_cross_link_compare_separate_runs_and_weights(self):
        """Two separate OLS regressions (X -> M carried by early cohorts,
        X -> Y carried by late cohorts) compared via --compare."""
        rng = np.random.default_rng(7)
        rows_m, rows_y = [], []
        for cohort, bm, by in (("early", 2.0, 0.0), ("late", 0.0, 2.0)):
            for _ in range(80):
                x = float(rng.normal())
                w = float(rng.uniform(0.5, 2.0))
                rows_m.append({"cohort": cohort, "x": x, "w": w, "m": bm * x + 0.05 * float(rng.normal())})
                rows_y.append({"cohort": cohort, "x": x, "w": w, "y": by * x + 0.05 * float(rng.normal())})
        dm, dy = self.root / "m.csv", self.root / "y.csv"
        write_rows(dm, ["cohort", "x", "w", "m"], rows_m)
        write_rows(dy, ["cohort", "x", "w", "y"], rows_y)
        jm, jy, jc = self.root / "m.json", self.root / "y.json", self.root / "cmp.json"
        c1, o1 = run_sa("--data", str(dm), "--mode", "ols", "--x", "x", "--y", "m",
                        "--fe", "cohort", "--weights", "w", "--group", "cohort", "--json", str(jm))
        c2, o2 = run_sa("--data", str(dy), "--mode", "ols", "--x", "x", "--y", "y",
                        "--fe", "cohort", "--weights", "w", "--group", "cohort", "--json", str(jy))
        self.assertEqual(c1, 0, o1)
        self.assertEqual(c2, 0, o2)
        cc, oc = run_sa("--compare", str(jm), str(jy), "--json", str(jc))
        self.assertEqual(cc, 0, oc)
        cmp = json.loads(jc.read_text())
        self.assertGreater(cmp["l1_divergence"], 0.9)

    def test_high_cardinality_fe_matches_exact_slope(self):
        """Exercise the >500 FE alternating-projections branch against known slope."""
        rng = np.random.default_rng(99)
        rows = []
        for u in range(520):
            fe_u = float(rng.normal(scale=5.0))
            grp = "G1" if u < 260 else "G2"
            for t in (0, 1):
                c = float(rng.normal())
                x = float(rng.normal()) + 0.5 * fe_u
                y = fe_u + 1.5 * x - 0.7 * c
                rows.append({"unit": f"u{u}", "grp": grp, "c": c, "x": x, "y": y})
        data = self.root / "panel.csv"
        write_rows(data, ["unit", "grp", "c", "x", "y"], rows)
        out_json = self.root / "panel.json"
        code, out = run_sa("--data", str(data), "--mode", "ols",
                           "--x", "x", "--y", "y", "--controls", "c",
                           "--fe", "unit", "--group", "grp", "--json", str(out_json))
        self.assertEqual(code, 0, out)
        res = json.loads(out_json.read_text())
        self.assertAlmostEqual(res["estimates"]["y"]["pooled_slope"], 1.5, places=6)
        # Unit FEs are nested in grp, so between-grp share must be ~0
        self.assertAlmostEqual(res["decompositions"]["num_y"]["between_share"], 0.0, places=5)

    def test_multi_instrument_iv_reproduces_2sls(self):
        """Overidentified 2SLS with two instruments uses the first-stage projection."""
        rng = np.random.default_rng(123)
        n = 200
        z1 = rng.normal(size=n)
        z2 = rng.normal(size=n)
        grp = np.where(np.arange(n) < 100, "G1", "G2")
        u = rng.normal(size=n)
        d = 1.2 * z1 - 0.8 * z2 + 0.5 * u + rng.normal(scale=0.2, size=n)
        y = 2.5 * d + u + rng.normal(scale=0.2, size=n)
        rows = [{"grp": grp[i], "z1": float(z1[i]), "z2": float(z2[i]),
                 "d": float(d[i]), "y": float(y[i])} for i in range(n)]
        data = self.root / "overid.csv"
        write_rows(data, ["grp", "z1", "z2", "d", "y"], rows)
        out_json = self.root / "overid.json"
        code, out = run_sa("--data", str(data), "--mode", "iv",
                           "--z", "z1,z2", "--d", "d", "--y", "y",
                           "--group", "grp", "--json", str(out_json))
        self.assertEqual(code, 0, out)
        res = json.loads(out_json.read_text())
        # Compute exact 2SLS directly via matrix algebra
        Z = np.column_stack([np.ones(n), z1, z2])
        d_hat = Z @ np.linalg.lstsq(Z, d, rcond=None)[0]
        X = np.column_stack([np.ones(n), d_hat])
        b_2sls = np.linalg.lstsq(X, y, rcond=None)[0][1]
        self.assertAlmostEqual(res["estimates"]["y"]["iv_2sls_slope"], float(b_2sls), places=8)


if __name__ == "__main__":
    unittest.main()
