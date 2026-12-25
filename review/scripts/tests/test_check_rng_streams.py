#!/usr/bin/env python3
"""Tests for check_rng_streams.py — validated against real MATLAB R2026b,
R 4.6.1, and StataNow 19.5 outputs, scaled/rounded mid-stream slices,
clean noisy data (zero false positives), .xlsx sheet summaries, and
the RNG_SCANNER / RNGDETECT_MATLAB_EXPORT hooks.

Run: python3 -m pytest review/scripts/tests/test_check_rng_streams.py
"""
import csv
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np

SCRIPT = Path(__file__).resolve().parents[1] / "check_rng_streams.py"
sys.path.insert(0, str(SCRIPT.parent))
import check_rng_streams as crs  # noqa: E402


# Ground-truth vectors generated on real MATLAB R2026b, R 4.6.1, and StataNow 19.5
REAL_MATLAB_RAND_0 = np.array([
    0.81472368639317894, 0.90579193707561922, 0.12698681629350606,
    0.91337585613901939, 0.63235924622540951, 0.097540404999409525,
    0.2784982188670484, 0.54688151920498385, 0.9575068354342976,
    0.96488853519927653, 0.15761308167754828, 0.9705927817606157,
    0.95716694824294557, 0.48537564872284122, 0.80028046888880011,
])
REAL_MATLAB_RANDN_0 = np.array([
    0.53766713954610001, 1.8338850145950865, -2.2588468610036481,
    0.86217332036812055, 0.31876523985898081, -1.3076882963052734,
    -0.43359202230568356, 0.34262446653864992, 3.5783969397257605,
    2.7694370298848772, -1.3498869401565212, 3.0349234663318545,
    0.72540422494610557, -0.063054873189656191, 0.71474290382609584,
])
REAL_R_RUNIF_0 = np.array([
    0.896697200136259, 0.2655086631421, 0.37212389963679, 0.572853363351896,
    0.908207789994776, 0.201681931037456, 0.898389684967697, 0.944675268605351,
    0.660797792486846, 0.62911404389888, 0.0617862704675645, 0.205974574899301,
    0.176556752528995, 0.687022846657783, 0.384103718213737,
])
REAL_R_RNORM_42 = np.array([
    1.37095844714667, -0.564698171396089, 0.363128411337339, 0.63286260496104,
    0.404268323140999, -0.106124516091484, 1.51152199743894, -0.0946590384130976,
    2.01842371387704, -0.062714099052421, 1.30486965422349, 2.28664539270111,
    -1.38886070111234, -0.278788766817371, -0.133321336393658,
])
REAL_STATA_MT64_12345 = np.array([
    0.35762972288842587, 0.40044261704406126, 0.68938331700276845,
    0.55973557064111568, 0.57445129399171091, 0.20769052686175471,
    0.028662699255184942, 0.68892447787945044, 0.46934335909645608,
    0.20715259577310696, 0.003932252392672253, 0.013029711513380282,
    0.42042242350709091, 0.61619145011275955, 0.89488361197528177,
])
REAL_STATA_MT64_RNORMAL_LAUNCH = np.array([
    2.0255878227497721, 1.0426311244960385, 0.29771235943439134,
    -1.7221316515320080, -0.72919952003246002, 0.86182607826047652,
    -0.23935401236963780, 0.51654899444716607, -1.8120157366949066,
    -1.0151243768332621, 1.0953675800026110, 1.3326492353548138,
    -0.36068799868094448, 0.73510559260267483, -0.96148293751206093,
])
REAL_STATA_MT64_RNORMAL_12345 = np.array([
    0.95919998379642624, -0.0018050319261233294, 0.54407705019581565,
    0.0016287139391725353, 0.35768090610132686, 1.8788676809982929,
    2.7547459803043308, -0.61259683342565530, 0.19730792650559859,
    1.6102238203743402, -0.80342252596873054, 1.0960116637624873,
    -0.44070272472332117, -1.0114265225747963, 1.0192273296824836,
])
REAL_STATA_KISS32_12345 = np.array([
    0.30910600628703833, 0.68522761762142181, 0.12778147077187896,
    0.56172438408248127, 0.31345157767646015, 0.50473739928565919,
    0.72328681824728847, 0.41768169356510043, 0.67688279831781983,
    0.36575805256143212, 0.71186054195277393, 0.79937445884570479,
    0.085551548982039094, 0.15515571925789118, 0.83048154297284782,
])
REAL_STATA_KISS32_RNORMAL_12345 = np.array([
    -0.95808332464153945, -0.29072745759918389, 0.84520195900845652,
    0.86171080961180357, -1.2191505358051875, 0.94573373320591803,
    0.17224685570323217, -1.3299489073555799, -1.1529096688725435,
    2.5164603007724509, 1.0737422820045661, 0.27501228452238996,
    0.014450438848520882, -0.34285997443349403, 0.13774361551513686,
])


def make_minimal_xlsx(path: Path, sheets: dict[str, list[list]]) -> None:
    """Create a valid .xlsx workbook using stdlib zipfile (no openpyxl needed)."""
    with zipfile.ZipFile(path, "w") as zf:
        wb_sheets = []
        rels = []
        for idx, (sname, rows) in enumerate(sheets.items(), 1):
            wb_sheets.append(f'<sheet name="{sname}" sheetId="{idx}" r:id="rId{idx}"/>')
            rels.append(
                f'<Relationship Id="rId{idx}" '
                f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                f'Target="worksheets/sheet{idx}.xml"/>'
            )
            xml_rows = []
            for r_i, row in enumerate(rows, 1):
                cells = []
                for c_j, val in enumerate(row):
                    if isinstance(val, (int, float)):
                        cells.append(f'<c><v>{val}</v></c>')
                    else:
                        cells.append(f'<c t="str"><v>{val}</v></c>')
                xml_rows.append(f'<row r="{r_i}">{"".join(cells)}</row>')
            sheet_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f'<sheetData>{"".join(xml_rows)}</sheetData></worksheet>'
            )
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", sheet_xml)
        wb_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<sheets>{"".join(wb_sheets)}</sheets></workbook>'
        )
        rels_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(rels)}</Relationships>'
        )
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)


class RngStreamsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_generators_match_real_matlab_r_and_stata_to_machine_precision(self):
        self.assertLess(np.max(np.abs(crs.generate_stream("numpy_legacy:uniform", 5489, 15) - REAL_MATLAB_RAND_0)), 1e-15)
        self.assertLess(np.max(np.abs(crs.generate_stream("r_mt:runif", 0, 15) - REAL_R_RUNIF_0)), 1e-14)
        self.assertLess(np.max(np.abs(crs.generate_stream("r_mt:rnorm", 42, 15) - REAL_R_RNORM_42)), 1e-13)
        # Stata 14+ mt64 runiform() is bit-exact (odd multiples of 2^-53)
        u_mt64 = crs.generate_stream("stata_mt64:runiform", 12345, 15)
        self.assertTrue(np.array_equal(u_mt64, REAL_STATA_MT64_12345))
        u_many = crs.stata_mt64_uniform([0, 1, 42, 123456789], 1000)
        self.assertTrue(np.all((u_many * (2.0 ** 53)) % 2 == 1))
        # Stata 14+ mt64 rnormal() matches StataNow 19.5 within 1e-13 (including tail draw)
        self.assertLess(np.max(np.abs(crs.generate_stream("stata_mt64:rnormal", 123456789, 15) - REAL_STATA_MT64_RNORMAL_LAUNCH)), 1e-13)
        self.assertLess(np.max(np.abs(crs.generate_stream("stata_mt64:rnormal", 12345, 15) - REAL_STATA_MT64_RNORMAL_12345)), 1e-13)
        self.assertAlmostEqual(float(crs.generate_stream("stata_mt64:rnormal", 2024, 5869)[5868]), -4.282132451903338, delta=1e-13)
        self.assertLess(np.max(np.abs(crs.generate_stream("stata_kiss32:runiform", 12345, 15) - REAL_STATA_KISS32_12345)), 1e-15)

    def test_stata_rnormal_from_raw_and_midstream_detection(self):
        raw = crs.stata_mt64_raw([5, 42], 20000)
        z, used = crs.rnormal_from_raw(raw, 5000)
        self.assertTrue(3.05 < float(used.mean()) / 5000.0 < 3.16)
        self.assertLess(abs(float(z.mean())), 0.05)
        self.assertLess(abs(float(z.std()) - 1.0), 0.05)
        # Mid-session start offset reproduces later draws identically
        _, u10 = crs.rnormal_from_raw(raw[1:2], 10)
        z_mid, _ = crs.rnormal_from_raw(raw[1:2], 20, start=int(u10[0]))
        self.assertTrue(np.array_equal(z_mid[0], z[1, 10:30]))
        with self.assertRaises(ValueError):
            crs.rnormal_from_raw(raw[:, :500], 5000)

        # End-to-end screening of Stata mt64 rnormal() launch seed, mid-stream, and float32 rounded values
        mid_rn = crs.generate_stream("stata_mt64:rnormal", 42, 3000)[2500:2520]
        dep = self.root / "stata_dep"
        dep.mkdir()
        with (dep / "stata_sim.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["fresh_rn", "mid_rn"])
            for i in range(15):
                w.writerow([
                    f"{120.0 + 15.0 * REAL_STATA_MT64_RNORMAL_LAUNCH[i]:.2f}",
                    f"{-8.5 * mid_rn[i] + 40.0:.2f}",
                ])
        out_json = self.root / "stata_rn.json"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(dep), "--out", str(out_json),
             "--length", "5000", "--no-external", "--seeds", "42,12345,123456789"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rep = json.loads(out_json.read_text())
        by_col = {h["column"]: h for h in rep["hits"]}
        self.assertIn("fresh_rn", by_col, proc.stdout)
        self.assertEqual(by_col["fresh_rn"]["generator"], "stata_mt64:rnormal")
        self.assertEqual(by_col["fresh_rn"]["seed"], 123456789)
        self.assertIn("fresh Stata session", by_col["fresh_rn"]["alias"])
        self.assertIn("mid_rn", by_col, proc.stdout)
        self.assertEqual(by_col["mid_rn"]["generator"], "stata_mt64:rnormal")
        self.assertEqual(by_col["mid_rn"]["seed"], 42)
        self.assertEqual(by_col["mid_rn"]["offset"], 2500)

    def test_stata_float32_rounded_grain_and_optional_kiss32_export(self):
        # Stata's default `float` storage is IEEE-754 float32: round(120 + 15*rnormal(), 0.1)
        rn42 = crs.generate_stream("stata_mt64:rnormal", 42, 20)
        flt32_vals = np.round(120.0 + 15.0 * rn42, 1).astype(np.float32).astype(np.float64)
        dec, grain = crs._infer_decimal_grain([], flt32_vals)
        self.assertEqual(dec, 1)
        self.assertAlmostEqual(grain, 0.05)

        bank = crs.StreamBank(seeds=(42,), length=100, generators=("stata_mt64:rnormal",))
        hits = bank.screen_series(flt32_vals, grain=grain, min_len=10, n_cols_total=1)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["generator"], "stata_mt64:rnormal")
        self.assertEqual(hits[0]["seed"], 42)

        # Optional RNGDETECT_STATA_EXPORT (.bin) loads stata_kiss32:rnormal
        sexp = self.root / "sexp"
        sexp.mkdir()
        (sexp / "seeds.txt").write_text("12345\n")
        REAL_STATA_KISS32_RNORMAL_12345.astype("<f8").tofile(sexp / "rnormal_kiss32.bin")

        dep = self.root / "kiss_dep"
        dep.mkdir()
        with (dep / "kiss.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["z_kiss"])
            for v in REAL_STATA_KISS32_RNORMAL_12345:
                w.writerow([f"{50.0 + 10.0 * v:.2f}"])

        out_json = self.root / "kiss.json"
        env = {**os.environ, "RNGDETECT_STATA_EXPORT": str(sexp)}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(dep), "--out", str(out_json),
             "--length", "100", "--seeds", "12345", "--no-external"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rep = json.loads(out_json.read_text())
        self.assertTrue(any(h["generator"] == "stata_kiss32:rnormal" and h["seed"] == 12345
                            for h in rep["hits"]), rep["hits"])

        # If pandas is available, also verify real .dta float32 screening and .dta export-part fallback
        try:
            import pandas as pd
        except ImportError:
            return
        dta_dep = self.root / "dta_dep"
        dta_dep.mkdir()
        pd.DataFrame({"sbp": flt32_vals.astype(np.float32)}).to_stata(dta_dep / "sim.dta", write_index=False)
        out_dta = self.root / "dta.json"
        proc_dta = subprocess.run(
            [sys.executable, str(SCRIPT), str(dta_dep), "--out", str(out_dta),
             "--length", "100", "--seeds", "42", "--no-external"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc_dta.returncode, 0, proc_dta.stdout + proc_dta.stderr)
        rep_dta = json.loads(out_dta.read_text())
        self.assertTrue(any(h["generator"] == "stata_mt64:rnormal" and h["seed"] == 42
                            for h in rep_dta["hits"]), rep_dta["hits"])

        # Read-only .dta part fallback when rnormal_kiss32.bin is absent
        sexp_dta = self.root / "sexp_dta"
        sexp_dta.mkdir()
        (sexp_dta / "seeds.txt").write_text("12345\n")
        pd.DataFrame({"z1": REAL_STATA_KISS32_RNORMAL_12345}).to_stata(
            sexp_dta / "rnormal_kiss32_part1.dta", write_index=False
        )
        out_part = self.root / "kiss_part.json"
        proc_part = subprocess.run(
            [sys.executable, str(SCRIPT), str(dep), "--out", str(out_part),
             "--length", "100", "--seeds", "12345", "--no-external"],
            capture_output=True, text=True, env={**os.environ, "RNGDETECT_STATA_EXPORT": str(sexp_dta)},
        )
        self.assertEqual(proc_part.returncode, 0, proc_part.stdout + proc_part.stderr)
        rep_part = json.loads(out_part.read_text())
        self.assertTrue(any(h["generator"] == "stata_kiss32:rnormal" and h["seed"] == 12345
                            for h in rep_part["hits"]), rep_part["hits"])
        self.assertFalse((sexp_dta / "rnormal_kiss32.bin").exists())

    def test_detects_scaled_rounded_midstream_and_real_software_slices(self):
        # Build a deposit CSV containing:
        # 1. Real MATLAB rand(rng(0,'twister')) scaled 30*x + 100 and rounded to 2 dp
        # 2. Real R rnorm(seed=42) scaled -15*x + 2.5 and rounded to 2 dp
        # 3. Real Stata mt64 runiform(12345) rounded to 3 dp
        # 4. NumPy PCG64 normal seed=2024 at mid-stream offset 7341, scaled 50*x - 10, 2 dp
        # 5. Python random.gauss(seed=123) at offset 1500, 3 dp
        pcg_mid = np.random.default_rng(2024).standard_normal(9000)[7341:7356]
        py_mid = crs.generate_stream("python_random:gauss", 123, 2000)[1500:1515]

        dep = self.root / "deposit"
        dep.mkdir()
        csv_path = dep / "measured.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "matlab_col", "r_col", "stata_col", "pcg_mid", "py_mid"])
            for i in range(15):
                w.writerow([
                    i + 1,
                    f"{30.0 * REAL_MATLAB_RAND_0[i] + 100.0:.2f}",
                    f"{-15.0 * REAL_R_RNORM_42[i] + 2.5:.2f}",
                    f"{REAL_STATA_MT64_12345[i]:.3f}",
                    f"{50.0 * pcg_mid[i] - 10.0:.2f}",
                    f"{py_mid[i]:.3f}",
                ])

        out_json = self.root / "rng.json"
        out_csv = self.root / "summary.csv"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(dep), "--out", str(out_json),
             "--summary-csv", str(out_csv), "--length", "10000", "--no-external",
             "--seeds", "0,42,123,5489,12345,2024"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rep = json.loads(out_json.read_text())
        by_col = {h["column"]: h for h in rep["hits"]}
        self.assertIn("matlab_col", by_col, proc.stdout)
        self.assertEqual(by_col["matlab_col"]["generator"], "numpy_legacy:uniform")
        self.assertEqual(by_col["matlab_col"]["seed"], 5489)
        self.assertIn("matlab:rand(rng(0,'twister'))", by_col["matlab_col"]["alias"])
        self.assertIn("r_col", by_col, proc.stdout)
        self.assertEqual(by_col["r_col"]["generator"], "r_mt:rnorm")
        self.assertEqual(by_col["r_col"]["seed"], 42)
        self.assertIn("stata_col", by_col, proc.stdout)
        self.assertEqual(by_col["stata_col"]["generator"], "stata_mt64:runiform")
        self.assertEqual(by_col["stata_col"]["seed"], 12345)
        self.assertIn("pcg_mid", by_col, proc.stdout)
        self.assertEqual(by_col["pcg_mid"]["generator"], "numpy_pcg64:normal")
        self.assertEqual(by_col["pcg_mid"]["offset"], 7341)
        self.assertIn("py_mid", by_col, proc.stdout)
        self.assertEqual(by_col["py_mid"]["generator"], "python_random:gauss")
        self.assertEqual(by_col["py_mid"]["offset"], 1500)
        # Summary CSV emitted for all columns including skipped monotonic ID column
        srows = list(csv.DictReader(out_csv.open()))
        self.assertEqual(len(srows), 6)
        id_row = next(r for r in srows if r["column"] == "id")
        self.assertEqual(id_row["skip_reason"], "monotonic_or_sorted")

    def test_zero_false_positives_on_clean_noisy_data(self):
        # 25 non-matching noisy series rounded to 2-4 decimal places -> 0 hits
        rng = np.random.default_rng(987654321)
        dep = self.root / "clean"
        dep.mkdir()
        with (dep / "empirical.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow([f"v{j}" for j in range(25)])
            mat = rng.normal(loc=100.0, scale=15.0, size=(30, 25))
            for i in range(30):
                w.writerow([f"{mat[i, j]:.{2 + (j % 3)}f}" for j in range(25)])
        out_json = self.root / "clean.json"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(dep), "--out", str(out_json),
             "--length", "5000", "--no-external",
             "--seeds", "0,1,42,123,5489,12345,2024"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rep = json.loads(out_json.read_text())
        self.assertEqual(rep["hits"], [], f"False positives: {rep['hits']}")

    def test_no_screened_column_is_reported_as_untested(self):
        dep = self.root / "tiny"
        dep.mkdir()
        (dep / "d.csv").write_text("id,y\n" + "".join(f"{i},{(i * 7) % 3}\n" for i in range(8)))
        proc = subprocess.run([sys.executable, str(SCRIPT), str(dep), "--no-external"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("0 screened, 0 built-in hit(s)", proc.stdout)
        self.assertIn("WARN none of the 2 column(s) could be screened", proc.stdout)
        self.assertIn("nothing was tested", proc.stdout)

    def test_xlsx_figure_only_sheet_and_optional_matlab_export_and_external_hook(self):
        dep = self.root / "nature_dep"
        dep.mkdir()
        # Figure-only "Representative" sheet containing scaled MATLAB randn(rng(0,'twister'))
        wb_path = dep / "source_data.xlsx"
        make_minimal_xlsx(wb_path, {
            "Fig1_main": [["arm", "val"]] + [["ctrl", round(float(v), 3)] for v in np.random.default_rng(777777).normal(5, 1, 12)],
            "Fig2_representative": [["trace_y"]] + [[round(30.0 * float(v) + 100.0, 2)] for v in REAL_MATLAB_RANDN_0],
        })
        # Stage a mini MATLAB export directory with seed 0 -> REAL_MATLAB_RANDN_0
        mexp = self.root / "mexp"
        mexp.mkdir()
        (mexp / "seeds.txt").write_text("0\n")
        REAL_MATLAB_RANDN_0.astype("<f8").tofile(mexp / "randn.bin")

        # Fake RNG_SCANNER executable returning a JSON hit
        fake_bin = self.root / "fake_rngdetect"
        fake_bin.write_text(
            "#!/usr/bin/env python3\n"
            "import json, sys\n"
            "from pathlib import Path\n"
            "out = Path(sys.argv[sys.argv.index('--out') + 1])\n"
            "out.mkdir(parents=True, exist_ok=True)\n"
            "(out / 'scan.json').write_text(json.dumps({'file': 'source_data.xlsx', 'hits': [{'generator': 'matlab:normal', 'seed': 0, 'offset': 0, 'n': 15, 'excess_bits': 120.0}]}))\n"
        )
        fake_bin.chmod(fake_bin.stat().st_mode | stat.S_IEXEC)

        out_json = self.root / "nature.json"
        env = {**os.environ, "RNGDETECT_MATLAB_EXPORT": str(mexp), "RNG_SCANNER": str(fake_bin)}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(dep), "--out", str(out_json),
             "--length", "100", "--seeds", "0"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rep = json.loads(out_json.read_text())
        self.assertTrue(any(h["sheet"] == "Fig2_representative" and h["generator"] == "matlab_twister:randn"
                            for h in rep["hits"]), rep["hits"])
        self.assertEqual(rep["external_scanner"]["status"], "ok")
        self.assertEqual(len(rep["external_scanner"]["hits"]), 1)

    def test_external_timeout_preserves_partial_hits(self):
        dep = self.root / "dep_timeout"
        dep.mkdir()
        (dep / "small.csv").write_text("x\n" + "\n".join(str(i * 0.1) for i in range(15)) + "\n")

        slow_bin = self.root / "slow_scanner"
        slow_bin.write_text(
            "#!/usr/bin/env python3\n"
            "import json, sys, time\n"
            "from pathlib import Path\n"
            "out = Path(sys.argv[sys.argv.index('--out') + 1])\n"
            "out.mkdir(parents=True, exist_ok=True)\n"
            "(out / 'partial.json').write_text(json.dumps({'file': 'small.csv', 'hits': [{'generator': 'matlab:normal', 'seed': 0, 'offset': 10, 'n': 15, 'excess_bits': 99.0}]}))\n"
            "time.sleep(5)\n"
        )
        slow_bin.chmod(slow_bin.stat().st_mode | stat.S_IEXEC)

        out_json = self.root / "timeout.json"
        env = {**os.environ, "RNG_SCANNER": str(slow_bin)}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(dep), "--out", str(out_json),
             "--length", "100", "--seeds", "0", "--external-timeout", "1"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rep = json.loads(out_json.read_text())
        self.assertEqual(rep["external_scanner"]["status"], "timeout")
        self.assertEqual(len(rep["external_scanner"]["hits"]), 1)
        self.assertEqual(rep["external_scanner"]["hits"][0]["seed"], 0)


if __name__ == "__main__":
    unittest.main()
