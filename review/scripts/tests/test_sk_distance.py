#!/usr/bin/env python3
"""Tests for sk_distance.py — the normal-approximation check.

Run: python3 -m unittest discover -s review/scripts/tests
"""
import sys
sys.dont_write_bytecode = True  # never leave __pycache__ in the skill folder
import json, subprocess, tempfile, unittest
from pathlib import Path

import numpy as np

SCRIPT = Path(__file__).resolve().parents[1] / "sk_distance.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


class SKDistanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.dir = Path(self.tmp.name)
        self.rng = np.random.default_rng(7)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, values, header="b"):
        p = self.dir / "reps.csv"
        p.write_text(header + "\n" + "\n".join(str(v) for v in values) + "\n")
        return p

    def test_normal_replicates_adequate(self):
        p = self.write(self.rng.normal(0.048, 0.008, 10000))
        code, out, _ = run("--replicates", str(p), "--estimate", "0.048", "--se", "0.008")
        res = json.loads(out)
        self.assertEqual(res["verdict"], "ADEQUATE"); self.assertEqual(code, 0)
        self.assertLess(res["sk"], 0.05)

    def test_ratio_misdescribed(self):
        # Cost per unit K/effect with the effect near zero: right-skewed, not normal.
        eff = self.rng.normal(0.048, 0.019, 10000)
        eff = eff[eff > 0.004]
        cost = 0.42 / eff
        se_delta = 0.42 / 0.048 ** 2 * 0.019
        p = self.write(cost)
        code, out, _ = run("--replicates", str(p), "--estimate", str(0.42 / 0.048),
                           "--se", str(se_delta))
        res = json.loads(out)
        self.assertEqual(res["verdict"], "MISDESCRIBES"); self.assertEqual(code, 1)
        self.assertGreater(res["bootstrap_q025_q50_q975"][2], res["normal_q025_q50_q975"][2])

    def test_small_B_underpowered(self):
        # Exact normal quantiles: no sampling noise, so only the floor can decide.
        from statistics import NormalDist
        p = self.write([NormalDist().inv_cdf((i - 0.5) / 100) for i in range(1, 101)])
        code, out, _ = run("--replicates", str(p), "--estimate", "0", "--se", "1")
        res = json.loads(out)
        self.assertGreater(res["floor95"], 0.1)
        self.assertIn(res["verdict"], ("UNDERPOWERED", "INCONCLUSIVE")); self.assertEqual(code, 2)

    def test_claim_fails_under_small_distance(self):
        # The turnout case: the distance passes at 0.1, but a bound read off the
        # printed normal ("below 12") fails under the bootstrap.
        eff = self.rng.normal(0.048, 0.008, 10000)
        p = self.write(0.42 / eff)
        code, out, _ = run("--replicates", str(p), "--estimate", "8.75", "--se", "1.4583",
                           "--claim", "below:12", "--claim", "below:20", "--claim", "above:0")
        res = json.loads(out)
        self.assertEqual(res["verdict"], "ADEQUATE")
        st = {c["claim"]: c for c in res["claims"]}
        self.assertTrue(st["below:12"]["holds_under_normal"])
        self.assertEqual(st["below:12"]["status"], "FAILS")
        self.assertEqual(st["below:20"]["status"], "HOLDS")
        self.assertEqual(st["above:0"]["status"], "HOLDS")
        self.assertEqual(code, 1)

    def test_claims_holding_keep_exit_zero(self):
        p = self.write(self.rng.normal(0.048, 0.008, 10000))
        code, out, _ = run("--replicates", str(p), "--estimate", "0.048", "--se", "0.008",
                           "--claim", "above:0")
        self.assertEqual(json.loads(out)["claims"][0]["status"], "HOLDS"); self.assertEqual(code, 0)

    def test_zeros_and_failures_counted(self):
        vals = list(self.rng.normal(-0.7, 0.1, 900)) + [0.0] * 100 + ["", "nan"]
        p = self.write(vals)
        code, out, _ = run("--replicates", str(p), "--estimate", "-0.7", "--se", "0.1")
        res = json.loads(out)
        self.assertEqual(res["n_exact_zero"], 100); self.assertEqual(res["n_nonfinite"], 2)
        self.assertEqual(res["verdict"], "MISDESCRIBES")

    def test_column_selection_and_headerless(self):
        p = self.dir / "two.csv"
        p.write_text("a,b\n" + "\n".join(f"{x},{y}" for x, y in
                                          zip(self.rng.normal(0, 1, 5000), self.rng.normal(5, 2, 5000))))
        code, out, _ = run("--replicates", str(p), "--column", "b", "--estimate", "5", "--se", "2")
        self.assertEqual(json.loads(out)["verdict"], "ADEQUATE")
        q = self.dir / "bare.csv"
        q.write_text("\n".join(str(v) for v in self.rng.normal(0, 1, 5000)))
        code, out, _ = run("--replicates", str(q), "--estimate", "0", "--se", "1")
        self.assertEqual(json.loads(out)["B_finite"], 5000)

    def test_floor_shrinks_with_B(self):
        _, o1, _ = run("--floor-only", "--B", "1000", "--floor-sims", "100")
        _, o2, _ = run("--floor-only", "--B", "10000", "--floor-sims", "100")
        self.assertGreater(json.loads(o1)["floor95"], json.loads(o2)["floor95"])

    def test_bad_input(self):
        code, _, _ = run("--replicates", str(self.dir / "missing.csv"), "--estimate", "0", "--se", "1")
        self.assertEqual(code, 3)
        p = self.write([1.0, 2.0])
        code, _, _ = run("--replicates", str(p), "--estimate", "0", "--se", "0")
        self.assertEqual(code, 3)
        p = self.write(self.rng.normal(0, 1, 100))
        code, _, _ = run("--replicates", str(p), "--estimate", "0", "--se", "1", "--claim", "under:3")
        self.assertEqual(code, 3)


if __name__ == "__main__":
    unittest.main()
