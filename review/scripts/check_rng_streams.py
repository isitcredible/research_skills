#!/usr/bin/env python3
"""check_rng_streams.py — screen deposited numeric data for seeded PRNG streams
and emit per-sheet/per-column numeric summaries for sample-size reconciliation.

Scans numeric columns across deposited files (.csv, .tsv, .xlsx, .xlsm, .xls,
.dta, .rds/.rdata/.rda, .mat, .json, .parquet), including figure-only and
"representative" sheets as well as digitized vector-plot coordinates.

Matching uses FFT normalized cross-correlation (Pearson |r| across all offsets
up to --length) followed by an exact OLS affine fit y ≈ a*z + b, rounding-grain
residual check, and multiplicity-adjusted evidence bits. This detects linear
rescalings (such as 30 * randn + 50), negation, rounding to 2-6 decimal places,
and mid-stream offsets without ratio division-by-zero blow-ups.

Built-in generators (validated bit-exactly in Python/NumPy):
  - numpy_legacy:uniform  (also MATLAB rng(seed,'twister') rand; seed 5489 = rng(0)/default)
  - numpy_legacy:normal   (NumPy RandomState standard_normal)
  - numpy_pcg64:uniform   (NumPy default_rng random)
  - numpy_pcg64:normal    (NumPy default_rng standard_normal)
  - python_random:uniform (Python stdlib random.Random.random)
  - python_random:gauss   (Python stdlib random.Random.gauss)
  - r_mt:runif            (R set.seed MT19937 runif)
  - r_mt:rnorm            (R set.seed MT19937 Inversion rnorm)
  - stata_mt64:runiform   (Stata 14+ mt64 runiform; launch seed 123456789)
  - stata_mt64:invnormal  (Stata 14+ mt64 invnormal(runiform()))
  - stata_kiss32:runiform (Stata <=13 kiss32 runiform; launch seed 123456789)
  - stata_kiss32:invnormal(Stata <=13 kiss32 invnormal(runiform()))

Optional deep external scanner:
  If the environment variable RNG_SCANNER names an executable (for example an
  installed deep index scanner covering additional seeds, Excel/SPSS, MATLAB
  randn, Stata rnormal, and PDF vector plots), this script invokes it unless
  --no-external is given. Optional pre-exported MATLAB randn streams are also
  loaded when RNGDETECT_MATLAB_EXPORT points to a directory with seeds.txt and
  randn.bin.

Usage:
  python3 check_rng_streams.py <path> [<path> ...]
      [--out work/logs/rng-screen.json]
      [--summary-csv work/results/sheet-summary.csv]
      [--length 20000] [--min-len 10] [--max-rows 200]
      [--seeds 0,1,42,...] [--no-external]

Exit codes:
  0  completed cleanly (hits, if any, are reported in stdout and JSON; a match
     requires ruling out disclosed simulation, jitter, or placeholder data
     before escalating).
  1  usage or input error.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np

DEFAULT_SEEDS = (
    0, 1, 2, 3, 42, 99, 100, 123, 1000, 1234, 5489, 12345,
    2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026,
    123456789,
)

SUPPORTED_EXTS = {
    ".csv", ".tsv", ".xlsx", ".xlsm", ".xls",
    ".dta", ".rds", ".rdata", ".rda", ".mat", ".json", ".parquet",
}
SKIP_DIRS = {".git", "__pycache__", ".ipynb_checkpoints", "__MACOSX"}
NUM_TOKEN_RE = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$")

_NORMAL_DIST = statistics.NormalDist()


# ---------------------------------------------------------------------------
# Bit-exact PRNG stream generators (pure Python / NumPy)
# ---------------------------------------------------------------------------

def _r_mt_uint32(seed: int, length: int) -> np.ndarray:
    """R's exact MT19937 initialization (50 warm-up + dummy[0] = 51 LCG steps)."""
    s = int(seed) & 0xFFFFFFFF
    for _ in range(51):
        s = (69069 * s + 1) & 0xFFFFFFFF
    mt = np.empty(624, dtype=np.uint32)
    for i in range(624):
        s = (69069 * s + 1) & 0xFFFFFFFF
        mt[i] = s

    out = np.empty(length, dtype=np.uint32)
    pos = 0
    while pos < length:
        # Vectorized twist of all 624 words
        for i in range(624):
            y = (int(mt[i]) & 0x80000000) | (int(mt[(i + 1) % 624]) & 0x7FFFFFFF)
            mt[i] = int(mt[(i + 397) % 624]) ^ (y >> 1) ^ (0x9908B0DF if (y & 1) else 0)
        take = min(624, length - pos)
        y = mt[:take].copy()
        y ^= (y >> np.uint32(11))
        y ^= (y << np.uint32(7)) & np.uint32(0x9D2C5680)
        y ^= (y << np.uint32(15)) & np.uint32(0xEFC60000)
        y ^= (y >> np.uint32(18))
        out[pos:pos + take] = y
        pos += take
    return out


def _r_runif(seed: int, length: int) -> np.ndarray:
    u = _r_mt_uint32(seed, length).astype(np.float64) * (2.0 ** -32)
    u = np.where(u == 0.0, 0.5 * (2.0 ** -32), u)
    return np.where(u == 1.0, 1.0 - 0.5 * (2.0 ** -32), u)


def _inv_normal(u: np.ndarray) -> np.ndarray:
    """Inverse standard normal CDF; uses scipy.special.ndtri when installed."""
    u_clipped = np.clip(u, 1e-15, 1.0 - 1e-15)
    try:
        from scipy.special import ndtri
        return ndtri(u_clipped)
    except ImportError:
        inv = _NORMAL_DIST.inv_cdf
        return np.fromiter((inv(float(x)) for x in u_clipped), dtype=np.float64, count=len(u_clipped))


def _r_rnorm(seed: int, length: int) -> np.ndarray:
    u = _r_runif(seed, 2 * length)
    big = 134217728.0  # 2^27
    p = (np.floor(big * u[0::2]) + u[1::2]) / big
    return _inv_normal(p)


_U64 = np.uint64
_MT64_NN, _MT64_MM = 312, 156
_MT64_A = _U64(0xB5026F5AA96619E9)
_MT64_UM, _MT64_LM = _U64(0xFFFFFFFF80000000), _U64(0x7FFFFFFF)


def _stata_mt64_uniform(seed: int, length: int) -> np.ndarray:
    """Stata 14+ default mt64 runiform() (top 53 bits * 2^-53)."""
    mt = np.empty(_MT64_NN, dtype=_U64)
    mt[0] = _U64(int(seed) & 0xFFFFFFFFFFFFFFFF)
    mul = _U64(6364136223846793005)
    with np.errstate(over="ignore"):
        for i in range(1, _MT64_NN):
            p = mt[i - 1]
            mt[i] = mul * (p ^ (p >> _U64(62))) + _U64(i)
    out = np.empty(length, dtype=np.float64)
    pos = 0
    while pos < length:
        for i in range(_MT64_NN - _MT64_MM):
            y = (mt[i] & _MT64_UM) | (mt[i + 1] & _MT64_LM)
            mt[i] = mt[i + _MT64_MM] ^ (y >> _U64(1)) ^ (_MT64_A if (y & _U64(1)) else _U64(0))
        for i in range(_MT64_NN - _MT64_MM, _MT64_NN - 1):
            y = (mt[i] & _MT64_UM) | (mt[i + 1] & _MT64_LM)
            mt[i] = mt[i + _MT64_MM - _MT64_NN] ^ (y >> _U64(1)) ^ (_MT64_A if (y & _U64(1)) else _U64(0))
        y = (mt[_MT64_NN - 1] & _MT64_UM) | (mt[0] & _MT64_LM)
        mt[_MT64_NN - 1] = mt[_MT64_MM - 1] ^ (y >> _U64(1)) ^ (_MT64_A if (y & _U64(1)) else _U64(0))
        take = min(_MT64_NN, length - pos)
        x = mt[:take].copy()
        x ^= (x >> _U64(29)) & _U64(0x5555555555555555)
        x ^= (x << _U64(17)) & _U64(0x71D67FFFEDA60000)
        x ^= (x << _U64(37)) & _U64(0xFFF7EEE000000000)
        x ^= (x >> _U64(43))
        out[pos:pos + take] = (x >> _U64(11)).astype(np.float64) * (2.0 ** -53)
        pos += take
    return out


def _stata_kiss32_uniform(seed: int, length: int) -> np.ndarray:
    """Stata <=13 kiss32 runiform() (launch seed 123456789 skips 0; others skip 100)."""
    m32 = 0xFFFFFFFF
    x, y, z, w = int(seed) & m32, 521288629, 362436069, 2262615
    skip = 0 if int(seed) == 123456789 else 100
    out = np.empty(length, dtype=np.float64)
    got = 0
    step = 0
    scale = 2.0 ** -32
    while got < length:
        x = (69069 * x + 1234567) & m32
        y ^= (y << 13) & m32
        y ^= (y >> 17)
        y ^= (y << 5) & m32
        z = 65184 * (z & 0xFFFF) + (z >> 16)
        w = 63663 * (w & 0xFFFF) + (w >> 16)
        r = (x + y + z + ((w << 16) & m32)) & m32
        step += 1
        if step > skip and r != 0:
            out[got] = r * scale
            got += 1
    return out


def _load_optional_matlab_randn(seeds: tuple[int, ...], length: int) -> dict[int, np.ndarray]:
    """Load pre-exported MATLAB randn streams if RNGDETECT_MATLAB_EXPORT is set."""
    env = os.environ.get("RNGDETECT_MATLAB_EXPORT")
    if not env:
        return {}
    d = Path(env).expanduser()
    seeds_f, data_f = d / "seeds.txt", d / "randn.bin"
    if not (seeds_f.is_file() and data_f.is_file()):
        return {}
    try:
        have = [int(s) for s in seeds_f.read_text().split()]
        arr = np.memmap(data_f, dtype="<f8", mode="r")
        stride = arr.size // len(have)
        if stride * len(have) != arr.size or stride < 10:
            return {}
        mat = arr.reshape(len(have), stride)
        idx = {s: i for i, s in enumerate(have)}
        out = {}
        take = min(length, stride)
        for s in seeds:
            if s in idx:
                out[s] = np.asarray(mat[idx[s], :take], dtype=np.float64)
        return out
    except OSError:
        return {}


def generate_stream(gen_name: str, seed: int, length: int) -> np.ndarray:
    """Generate a 1-D float64 PRNG stream of `length` draws."""
    if gen_name == "numpy_legacy:uniform":
        return np.random.RandomState(seed & 0xFFFFFFFF).random_sample(length)
    if gen_name == "numpy_legacy:normal":
        return np.random.RandomState(seed & 0xFFFFFFFF).standard_normal(length)
    if gen_name == "numpy_pcg64:uniform":
        return np.random.default_rng(seed).random(length)
    if gen_name == "numpy_pcg64:normal":
        return np.random.default_rng(seed).standard_normal(length)
    if gen_name == "python_random:uniform":
        rng = random.Random(seed)
        return np.fromiter((rng.random() for _ in range(length)), dtype=np.float64, count=length)
    if gen_name == "python_random:gauss":
        rng = random.Random(seed)
        return np.fromiter((rng.gauss(0.0, 1.0) for _ in range(length)), dtype=np.float64, count=length)
    if gen_name == "r_mt:runif":
        return _r_runif(seed, length)
    if gen_name == "r_mt:rnorm":
        return _r_rnorm(seed, length)
    if gen_name == "stata_mt64:runiform":
        return _stata_mt64_uniform(seed, length)
    if gen_name == "stata_mt64:invnormal":
        return _inv_normal(_stata_mt64_uniform(seed, length))
    if gen_name == "stata_kiss32:runiform":
        return _stata_kiss32_uniform(seed, length)
    if gen_name == "stata_kiss32:invnormal":
        return _inv_normal(_stata_kiss32_uniform(seed, length))
    raise ValueError(f"unknown generator: {gen_name}")


BUILTIN_GENERATORS = (
    "numpy_legacy:uniform",
    "numpy_legacy:normal",
    "numpy_pcg64:uniform",
    "numpy_pcg64:normal",
    "python_random:uniform",
    "python_random:gauss",
    "r_mt:runif",
    "r_mt:rnorm",
    "stata_mt64:runiform",
    "stata_mt64:invnormal",
    "stata_kiss32:runiform",
    "stata_kiss32:invnormal",
)


# ---------------------------------------------------------------------------
# FFT normalized cross-correlation + exact affine verification
# ---------------------------------------------------------------------------

class StreamBank:
    """Precomputed streams and FFT spectra for fast multi-column screening."""

    def __init__(self, seeds: tuple[int, ...], length: int,
                 generators: tuple[str, ...] = BUILTIN_GENERATORS):
        self.seeds = seeds
        self.length = length
        self.n_fft = 1 << (length + 64 - 1).bit_length()
        self.entries: list[tuple[str, int, np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = []
        for gen in generators:
            for seed in seeds:
                # Stata seeds are 0..2^31-1; skip 123456789 for non-Stata only? No, keep fast.
                if gen.startswith("stata_") and seed < 0:
                    continue
                z = generate_stream(gen, seed, length)
                self._add(gen, seed, z)
        for seed, z in _load_optional_matlab_randn(seeds, length).items():
            self._add("matlab_twister:randn", seed, z)

    def _add(self, gen: str, seed: int, z: np.ndarray) -> None:
        z = np.asarray(z, dtype=np.float64)
        L = len(z)
        n_fft = self.n_fft
        csum = np.empty(L + 1, dtype=np.float64)
        csum[0] = 0.0
        np.cumsum(z, out=csum[1:])
        csum2 = np.empty(L + 1, dtype=np.float64)
        csum2[0] = 0.0
        np.cumsum(z * z, out=csum2[1:])
        z_fft = np.fft.rfft(z, n=n_fft)
        self.entries.append((gen, seed, z, csum, csum2, z_fft))

    @property
    def n_windows(self) -> int:
        return sum(max(1, len(e[2]) - 10) for e in self.entries)

    def screen_series(self, vals: np.ndarray, grain: float | None,
                      min_len: int = 10, n_cols_total: int = 1,
                      corr_threshold: float = 0.999) -> list[dict]:
        """Match `vals` against every stream in the bank using FFT Pearson |r|
        followed by exact affine OLS verification and multiplicity-adjusted evidence bits."""
        if len(vals) < min_len:
            return []
        # Use up to 64 points for the fast FFT window, then verify on the full prefix
        m_scan = min(len(vals), 64)
        y_scan = vals[:m_scan]
        y_c = y_scan - np.mean(y_scan)
        y_norm = float(np.linalg.norm(y_c))
        if y_norm <= 0.0:
            return []
        y_unit = y_c / y_norm
        y_rev_fft = np.fft.rfft(y_unit[::-1], n=self.n_fft)

        # Multiplicity threshold: log2(windows * cols) + 16 bits margin (FWER < 2^-16)
        n_tests = max(1, self.n_windows * max(1, n_cols_total))
        min_bits = math.log2(n_tests) + 16.0

        hits = []
        for gen, seed, z, csum, csum2, z_fft in self.entries:
            L = len(z)
            if L < m_scan:
                continue
            n_off = L - m_scan + 1
            # Linear cross-correlation dot(z[k:k+m], y_unit) sits at indices m-1 .. L-1
            conv = np.fft.irfft(z_fft * y_rev_fft, n=self.n_fft)[m_scan - 1:m_scan - 1 + n_off]
            sum_z = csum[m_scan:m_scan + n_off] - csum[:n_off]
            sum_z2 = csum2[m_scan:m_scan + n_off] - csum2[:n_off]
            var_z = sum_z2 - (sum_z * sum_z) / m_scan
            # Guard against numerical underflow
            valid = var_z > 1e-24
            denom = np.where(valid, np.sqrt(np.maximum(var_z, 1e-30)), np.inf)
            r = conv / denom
            cand_idx = np.flatnonzero(np.abs(r) >= corr_threshold)
            if cand_idx.size == 0:
                continue
            # Take best offset per (generator, seed)
            best_k = int(cand_idx[int(np.argmax(np.abs(r[cand_idx])))])
            hit = _verify_candidate(gen, seed, best_k, z, vals, grain, min_bits)
            if hit is not None:
                hits.append(hit)
        hits.sort(key=lambda h: -h["evidence_bits"])
        return hits


def _verify_candidate(gen: str, seed: int, offset: int, z: np.ndarray,
                      vals: np.ndarray, grain: float | None,
                      min_bits: float) -> dict | None:
    """Verify a candidate (gen, seed, offset) by exact affine OLS fit on the full
    available prefix and rounding-grain residual consistency."""
    m = min(len(vals), len(z) - offset)
    if m < 10:
        return None
    y = vals[:m]
    x = z[offset:offset + m]
    xm = float(np.mean(x))
    ym = float(np.mean(y))
    xc = x - xm
    yc = y - ym
    sxx = float(np.dot(xc, xc))
    syy = float(np.dot(yc, yc))
    if sxx <= 1e-24 or syy <= 1e-24:
        return None
    a = float(np.dot(xc, yc) / sxx)
    b = ym - a * xm
    resid = y - (a * x + b)
    rss = float(np.dot(resid, resid))
    r2 = max(0.0, min(1.0, 1.0 - rss / syy))
    one_minus_r2 = max(1e-30, 1.0 - r2)
    bits = -0.5 * (m - 2) * math.log2(one_minus_r2)
    max_abs_resid = float(np.max(np.abs(resid)))
    sd_y = math.sqrt(syy / m)
    rel_resid = max_abs_resid / sd_y if sd_y > 0 else float("inf")

    if bits < min_bits:
        return None
    # If the column has a known decimal rounding grain, residuals must lie within
    # rounding tolerance (half-ulp plus affine-fit estimation slack)
    if grain is not None and grain > 0:
        tol = max(1.5 * grain, 1e-6 * sd_y)
        if max_abs_resid > tol:
            return None
    elif rel_resid > 1e-3:
        return None

    alias = None
    if gen == "numpy_legacy:uniform":
        alias = "matlab:rand(rng(0,'twister'))" if seed == 5489 else f"matlab:rand(rng({seed},'twister'))"
    return {
        "generator": gen,
        "alias": alias,
        "seed": int(seed),
        "offset": int(offset),
        "n_matched": int(m),
        "scale_a": round(a, 10),
        "shift_b": round(b, 10),
        "pearson_r": round(math.copysign(math.sqrt(r2), a), 12),
        "max_abs_resid": float(f"{max_abs_resid:.3e}"),
        "rel_resid": float(f"{rel_resid:.3e}"),
        "evidence_bits": round(bits, 1),
        "threshold_bits": round(min_bits, 1),
    }


# ---------------------------------------------------------------------------
# File readers and numeric summaries
# ---------------------------------------------------------------------------

def _infer_decimal_grain(raw_tokens: list[str], vals: np.ndarray) -> tuple[int | None, float | None]:
    """Infer decimal places and half-ulp rounding grain from string tokens or floats."""
    decs = []
    for tok in raw_tokens[:500]:
        s = tok.strip()
        if not s or not NUM_TOKEN_RE.match(s):
            continue
        if "e" in s.lower():
            continue
        if "." in s:
            decs.append(len(s.split(".", 1)[1]))
        else:
            decs.append(0)
    if decs:
        max_d = max(decs)
        if max_d <= 8:
            return max_d, 0.5 * (10.0 ** -max_d)
        return max_d, None
    # Fallback for binary numeric formats (float64/float32): probe 0..6 decimal rounding
    sample = vals[:500]
    for d in range(0, 7):
        if np.all(np.abs(sample - np.round(sample, d)) <= 1e-9 * np.maximum(1.0, np.abs(sample))):
            return d, 0.5 * (10.0 ** -d)
    return None, None


def _is_screenable(vals: np.ndarray, min_len: int) -> tuple[bool, str]:
    """Filter out constants, short columns, binaries, small integers, and linear sequences."""
    if len(vals) < min_len:
        return False, f"too_short(<{min_len})"
    if float(np.std(vals)) == 0.0:
        return False, "constant"
    uniq = np.unique(vals)
    if len(uniq) < 5:
        return False, f"few_unique({len(uniq)})"
    diffs = np.diff(vals)
    if np.all(diffs >= 0) or np.all(diffs <= 0):
        return False, "monotonic_or_sorted"
    if np.all(np.abs(vals - np.round(vals)) < 1e-12):
        rng = float(np.max(vals) - np.min(vals))
        if rng <= 20:
            return False, f"small_integers(range={int(rng)})"
    return True, ""


def _summarize_column(rel: str, sheet: str, col: str, vals: np.ndarray,
                      raw_tokens: list[str], total_rows: int,
                      min_len: int) -> tuple[dict, float | None, bool]:
    dec_places, grain = _infer_decimal_grain(raw_tokens, vals)
    screenable, skip_reason = _is_screenable(vals, min_len)
    n_num = int(len(vals))
    n_uniq = int(len(np.unique(vals))) if n_num else 0
    rec = {
        "file": rel,
        "sheet": sheet,
        "column": str(col),
        "n_rows": int(total_rows),
        "n_numeric": n_num,
        "n_unique": n_uniq,
        "n_duplicates": int(n_num - n_uniq),
        "decimal_places": dec_places,
        "min": float(np.min(vals)) if n_num else None,
        "max": float(np.max(vals)) if n_num else None,
        "mean": float(np.mean(vals)) if n_num else None,
        "sd": float(np.std(vals, ddof=1)) if n_num > 1 else (0.0 if n_num == 1 else None),
        "screened": screenable,
        "skip_reason": skip_reason,
    }
    return rec, grain, screenable


def _columns_from_rows(rows: list[list], max_summary_rows: int = 100_000) -> list[tuple[str, np.ndarray, list[str], int]]:
    """Extract (col_name, float64_vals, raw_tokens, total_data_rows) from row-oriented table."""
    if not rows:
        return []
    # Find first non-empty row; treat as header if mostly non-numeric strings
    nonempty = [r for r in rows if any(c is not None and str(c).strip() != "" for c in r)]
    if not nonempty:
        return []
    first = nonempty[0]
    n_num_first = sum(1 for c in first if c is not None and NUM_TOKEN_RE.match(str(c).strip()))
    if n_num_first < max(1, len(first) // 2):
        headers = [str(c).strip() if c is not None and str(c).strip() else f"col_{j+1}"
                   for j, c in enumerate(first)]
        data = nonempty[1:1 + max_summary_rows]
    else:
        headers = [f"col_{j+1}" for j in range(len(first))]
        data = nonempty[:max_summary_rows]
    ncols = max([len(headers)] + [len(r) for r in data])
    while len(headers) < ncols:
        headers.append(f"col_{len(headers)+1}")

    out = []
    total_rows = len(data)
    for j in range(ncols):
        vals, toks = [], []
        for r in data:
            if j >= len(r):
                continue
            cell = r[j]
            if cell is None or isinstance(cell, bool):
                continue
            if isinstance(cell, (int, float, np.number)):
                fv = float(cell)
                if math.isfinite(fv):
                    vals.append(fv)
            else:
                s = str(cell).strip()
                if s and NUM_TOKEN_RE.match(s):
                    fv = float(s)
                    if math.isfinite(fv):
                        vals.append(fv)
                        toks.append(s)
        if vals:
            out.append((headers[j], np.asarray(vals, dtype=np.float64), toks, total_rows))
    return out


def _read_csv_tsv(path: Path, delim: str) -> list[tuple[str, list[tuple[str, np.ndarray, list[str], int]]]]:
    with path.open(encoding="utf-8", errors="replace", newline="") as fh:
        rows = list(csv.reader(fh, delimiter=delim))
    return [("", _columns_from_rows(rows))]


def _read_xlsx_stdlib(path: Path) -> list[tuple[str, list[tuple[str, np.ndarray, list[str], int]]]]:
    """Minimal stdlib OOXML reader fallback when openpyxl is unavailable."""
    out = []
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot:
                txt = "".join(t.text or "" for t in si.iter() if t.tag.endswith("}t") or t.tag == "t")
                shared.append(txt)
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rroot = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
            for rel in rroot:
                rid = rel.attrib.get("Id")
                tgt = rel.attrib.get("Target", "").lstrip("/")
                if rid and tgt:
                    rels[rid] = tgt if tgt.startswith("xl/") else f"xl/{tgt}"
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        sheet_specs = []
        for elem in wb.iter():
            if elem.tag.endswith("}sheet") or elem.tag == "sheet":
                sname = elem.attrib.get("name", "Sheet")
                rid = next((v for k, v in elem.attrib.items() if k.endswith("}id") or k == "r:id"), None)
                tgt = rels.get(rid)
                if tgt and tgt in names:
                    sheet_specs.append((sname, tgt))
        for sname, tgt in sheet_specs:
            sxml = ET.fromstring(zf.read(tgt))
            rows = []
            for row_el in sxml.iter():
                if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                    continue
                row_vals = []
                for c_el in row_el:
                    if not (c_el.tag.endswith("}c") or c_el.tag == "c"):
                        continue
                    ctype = c_el.attrib.get("t", "")
                    v_el = next((ch for ch in c_el if ch.tag.endswith("}v") or ch.tag == "v"), None)
                    if v_el is None or v_el.text is None:
                        row_vals.append(None)
                    elif ctype == "s":
                        idx = int(v_el.text)
                        row_vals.append(shared[idx] if 0 <= idx < len(shared) else None)
                    elif ctype in ("b", "e", "str"):
                        row_vals.append(v_el.text)
                    else:
                        row_vals.append(v_el.text)
                if row_vals:
                    rows.append(row_vals)
            out.append((sname, _columns_from_rows(rows)))
    return out


def _read_xlsx(path: Path) -> list[tuple[str, list[tuple[str, np.ndarray, list[str], int]]]]:
    try:
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        out = []
        try:
            for sname in wb.sheetnames:
                ws = wb[sname]
                rows = [list(r) for r in ws.iter_rows(values_only=True, max_row=100_001)]
                out.append((sname, _columns_from_rows(rows)))
        finally:
            wb.close()
        return out
    except Exception:
        return _read_xlsx_stdlib(path)


def _columns_from_dataframe(df) -> list[tuple[str, np.ndarray, list[str], int]]:
    out = []
    total_rows = len(df)
    for col in df.columns:
        ser = df[col]
        if str(ser.dtype) == "bool":
            continue
        try:
            num = ser.to_numpy(dtype=np.float64, na_value=np.nan)
        except (ValueError, TypeError):
            continue
        finite = num[np.isfinite(num)]
        if len(finite):
            out.append((str(col), finite, [], total_rows))
    return out


def _read_json(path: Path) -> list[tuple[str, list[tuple[str, np.ndarray, list[str], int]]]]:
    data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    cols = []

    def walk(obj, prefix=""):
        if isinstance(obj, list) and obj:
            if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in obj):
                arr = np.asarray([float(x) for x in obj if math.isfinite(float(x))], dtype=np.float64)
                if len(arr):
                    cols.append((prefix or "series", arr, [], len(obj)))
            elif all(isinstance(x, dict) for x in obj):
                keys = list(dict.fromkeys(k for d in obj[:200] for k in d.keys()))
                for k in keys:
                    vals = [float(d[k]) for d in obj[:100_000]
                            if isinstance(d.get(k), (int, float))
                            and not isinstance(d.get(k), bool)
                            and math.isfinite(float(d[k]))]
                    if vals:
                        name = f"{prefix}.{k}" if prefix else str(k)
                        cols.append((name, np.asarray(vals, dtype=np.float64), [], len(obj)))
        elif isinstance(obj, dict):
            for k, v in obj.items():
                walk(v, f"{prefix}.{k}" if prefix else str(k))

    walk(data)
    return [("", cols)]


def extract_file_columns(path: Path) -> tuple[list[tuple[str, list[tuple[str, np.ndarray, list[str], int]]]], str | None]:
    """Return ([(sheet_name, [(col, vals, raw_tokens, n_rows)])], warning_or_None)."""
    ext = path.suffix.lower()
    try:
        if ext == ".csv":
            return _read_csv_tsv(path, ","), None
        if ext == ".tsv":
            return _read_csv_tsv(path, "\t"), None
        if ext in (".xlsx", ".xlsm"):
            return _read_xlsx(path), None
        if ext == ".json":
            return _read_json(path), None
        if ext == ".xls":
            import pandas as pd
            xls = pd.read_excel(path, sheet_name=None)
            return [(str(s), _columns_from_dataframe(df)) for s, df in xls.items()], None
        if ext == ".dta":
            import pandas as pd
            df = pd.read_stata(path, convert_categoricals=False)
            return [("", _columns_from_dataframe(df))], None
        if ext == ".parquet":
            import pandas as pd
            df = pd.read_parquet(path)
            return [("", _columns_from_dataframe(df))], None
        if ext in (".rds", ".rdata", ".rda"):
            import pyreadr
            res = pyreadr.read_r(str(path))
            return [(str(k), _columns_from_dataframe(df)) for k, df in res.items()], None
        if ext == ".mat":
            from scipy.io import loadmat
            mat = loadmat(path)
            cols = []
            for k, v in mat.items():
                if k.startswith("__"):
                    continue
                if isinstance(v, np.ndarray) and np.issubdtype(v.dtype, np.number):
                    if v.ndim == 1:
                        arr = v.astype(np.float64)
                        arr = arr[np.isfinite(arr)]
                        if len(arr):
                            cols.append((k, arr, [], len(v)))
                    elif v.ndim == 2:
                        # MATLAB fills column-major, so scan columns (and rows if wide 1-row)
                        if v.shape[0] == 1 and v.shape[1] >= 10:
                            arr = v[0].astype(np.float64)
                            arr = arr[np.isfinite(arr)]
                            if len(arr):
                                cols.append((k, arr, [], v.shape[1]))
                        else:
                            for j in range(min(v.shape[1], 500)):
                                arr = v[:, j].astype(np.float64)
                                arr = arr[np.isfinite(arr)]
                                if len(arr):
                                    cols.append((f"{k}[:,{j}]", arr, [], v.shape[0]))
            return [("", cols)], None
    except ImportError as e:
        return [], f"optional reader unavailable for {path.name}: {e}"
    except Exception as e:
        return [], f"failed to read {path.name}: {e}"
    return [], None


def collect_files(inputs: list[str]) -> list[tuple[Path, str]]:
    out = []
    for raw in inputs:
        p = Path(raw).resolve()
        if p.is_file():
            if p.suffix.lower() in SUPPORTED_EXTS:
                out.append((p, p.name))
        elif p.is_dir():
            for root, dirs, files in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
                for fn in sorted(files):
                    if fn.startswith("."):
                        continue
                    fp = Path(root) / fn
                    if fp.suffix.lower() in SUPPORTED_EXTS:
                        out.append((fp, fp.relative_to(p).as_posix()))
    return out


# ---------------------------------------------------------------------------
# Optional external scanner hook (RNG_SCANNER)
# ---------------------------------------------------------------------------

def _collect_external_hits(out_dir: Path) -> list[dict]:
    """Harvest any hit records already written by an external scanner."""
    ext_hits = []
    for jf in sorted(out_dir.glob("*.json")):
        try:
            data = json.loads(jf.read_text(encoding="utf-8", errors="replace"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and data.get("hits"):
            for h in data["hits"]:
                ext_hits.append({"file": data.get("file", jf.name), **h})
    return ext_hits


def run_external_scanner(scanner: str, inputs: list[str], out_dir: Path, timeout: int = 1800) -> dict:
    """Invoke external deep scanner (e.g. rngdetect) via RNG_SCANNER env var."""
    exe = shutil.which(scanner) or (scanner if os.path.isfile(scanner) and os.access(scanner, os.X_OK) else None)
    if not exe:
        return {"status": "unavailable", "scanner": scanner, "error": f"executable not found: {scanner}"}
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [exe, "screen", *inputs, "--out", str(out_dir), "--margin-bits", "auto"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        return {
            "status": "timeout",
            "scanner": exe,
            "command": cmd,
            "out_dir": str(out_dir),
            "hits": _collect_external_hits(out_dir),
            "error": str(e),
        }
    except OSError as e:
        return {"status": "error", "scanner": exe, "command": cmd, "error": str(e)}

    ext_hits = _collect_external_hits(out_dir)
    return {
        "status": "ok" if proc.returncode == 0 else "error",
        "scanner": exe,
        "returncode": proc.returncode,
        "out_dir": str(out_dir),
        "hits": ext_hits,
        "stderr": proc.stderr.strip()[:1000] if proc.stderr else "",
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("inputs", nargs="+", help="file(s) or deposit directory(ies) to screen")
    ap.add_argument("--out", default="", help="optional JSON output path")
    ap.add_argument("--summary-csv", default="", help="optional per-sheet/column summary CSV path")
    ap.add_argument("--length", type=int, default=20000, help="reference stream length (default 20000)")
    ap.add_argument("--min-len", type=int, default=10, help="minimum non-constant column length (default 10)")
    ap.add_argument("--max-rows", type=int, default=200, help="leading numeric values per column to match (default 200)")
    ap.add_argument("--seeds", default="", help="comma-separated integer seeds (default common seed set)")
    ap.add_argument("--no-external", action="store_true", help="skip RNG_SCANNER even if set in environment")
    ap.add_argument("--external-timeout", type=int, default=1800,
                    help="seconds before timing out RNG_SCANNER (default 1800)")
    a = ap.parse_args(argv)

    missing = [p for p in a.inputs if not Path(p).exists()]
    if missing:
        sys.exit(f"FAIL: input path(s) not found: {', '.join(missing)}")

    seeds = (tuple(int(s.strip()) for s in a.seeds.split(",") if s.strip())
             if a.seeds else DEFAULT_SEEDS)

    files = collect_files(a.inputs)
    summaries = []
    screen_queue = []
    warnings = []

    for fp, rel in files:
        sheets, warn = extract_file_columns(fp)
        if warn:
            warnings.append(warn)
            continue
        for sname, cols in sheets:
            for col_name, vals, raw_toks, total_rows in cols:
                rec, grain, ok = _summarize_column(rel, sname, col_name, vals, raw_toks, total_rows, a.min_len)
                summaries.append(rec)
                if ok:
                    screen_queue.append((rel, sname, col_name, vals[:a.max_rows], grain))

    hits = []
    if screen_queue:
        bank = StreamBank(seeds=seeds, length=a.length)
        n_cols_total = len(screen_queue)
        for rel, sname, col_name, vals, grain in screen_queue:
            col_hits = bank.screen_series(vals, grain=grain, min_len=a.min_len, n_cols_total=n_cols_total)
            for h in col_hits:
                hits.append({"file": rel, "sheet": sname, "column": col_name, **h})

    external = None
    scanner_env = os.environ.get("RNG_SCANNER", "").strip()
    if scanner_env and not a.no_external:
        ext_dir = (Path(a.out).parent / (Path(a.out).stem + "_external")) if a.out else Path(tempfile.mkdtemp(prefix="rng_ext_"))
        external = run_external_scanner(
            scanner_env, [str(Path(p).resolve()) for p in a.inputs], ext_dir, timeout=a.external_timeout
        )

    report = {
        "files_scanned": len(files),
        "columns_summarized": len(summaries),
        "columns_screened": len(screen_queue),
        "stream_length": a.length,
        "seeds": list(seeds),
        "hits": hits,
        "warnings": warnings,
        "summaries": summaries,
        "external_scanner": external,
    }

    if a.out:
        op = Path(a.out)
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if a.summary_csv:
        sp = Path(a.summary_csv)
        sp.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = ["file", "sheet", "column", "n_rows", "n_numeric", "n_unique",
                      "n_duplicates", "decimal_places", "min", "max", "mean", "sd",
                      "screened", "skip_reason"]
        with sp.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(summaries)

    print(f"check_rng_streams: {len(files)} file(s), {len(summaries)} column(s) summarized, "
          f"{len(screen_queue)} screened, {len(hits)} built-in hit(s)")
    for h in hits:
        loc = f"{h['file']}" + (f"[{h['sheet']}]" if h["sheet"] else "") + f":{h['column']}"
        alias = f" ({h['alias']})" if h.get("alias") else ""
        print(f"  HIT  {loc} -> {h['generator']}{alias} seed={h['seed']} offset={h['offset']} "
              f"n={h['n_matched']} a={h['scale_a']:g} b={h['shift_b']:g} "
              f"r={h['pearson_r']:.9f} max_resid={h['max_abs_resid']:.2e} "
              f"bits={h['evidence_bits']:.1f} (min {h['threshold_bits']:.1f})")
    if external:
        ehits = external.get("hits") or []
        print(f"  external ({external.get('scanner')}): status={external.get('status')}, {len(ehits)} hit(s)")
        for eh in ehits[:20]:
            print(f"    EXT-HIT  {eh.get('file')} {eh.get('locator', '')} -> "
                  f"{eh.get('generator')} seed={eh.get('seed')} offset={eh.get('offset')} "
                  f"n={eh.get('n')} excess_bits={eh.get('excess_bits')}")
    for w in warnings:
        print(f"  WARN {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
