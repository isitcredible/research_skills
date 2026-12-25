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
  - stata_mt64:rnormal    (Stata 14+ mt64 rnormal(); native Knuth Alg. M / Walker alias table)
  - stata_kiss32:runiform (Stata <=13 kiss32 runiform; launch seed 123456789)
  - stata_kiss32:invnormal(Stata <=13 kiss32 invnormal(runiform()))

Optional deep external scanner and pre-exported streams:
  If the environment variable RNG_SCANNER names an executable (for example an
  installed deep index scanner covering additional seeds, Excel/SPSS, MATLAB
  randn, Stata kiss32 rnormal, and PDF vector plots), this script invokes it
  unless --no-external is given. Optional pre-exported MATLAB randn streams are
  loaded when RNGDETECT_MATLAB_EXPORT points to a directory with seeds.txt and
  randn.bin. Optional pre-exported Stata kiss32 rnormal() streams are loaded
  when RNGDETECT_STATA_EXPORT points to a directory with seeds.txt and
  rnormal_kiss32.bin (or rnormal_kiss32_part*.dta).

Attribution:
  The Stata PRNG implementations (mt64 runiform(), mt64 rnormal() /
  rnormal_from_raw, kiss32 runiform(), and the RNGDETECT_STATA_EXPORT loader
  format) are adapted from Dan Elton and the Metascience Observatory's
  `rngdetect` (`rngdetect/generators/stata.py`, commit 9dc566d, Apache-2.0):
  https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector
  See ../THIRD_PARTY_NOTICES.md for the upstream NOTICE, change summary, and
  full Apache License 2.0 text.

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
        flat = u_clipped.ravel()
        out = np.fromiter((inv(float(x)) for x in flat), dtype=np.float64, count=flat.size)
        return out.reshape(u_clipped.shape)


def _r_rnorm(seed: int, length: int) -> np.ndarray:
    u = _r_runif(seed, 2 * length)
    big = 134217728.0  # 2^27
    p = (np.floor(big * u[0::2]) + u[1::2]) / big
    return _inv_normal(p)


# ---------------------------------------------------------------------------
# Stata PRNG generators (mt64 and kiss32)
#
# Adapted from `rngdetect/generators/stata.py` (commit 9dc566d, 2026-12-17) in:
#   Dan Elton and the Metascience Observatory contributors, `rngdetect`
#   https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector
#   Copyright 2026 Dan Elton and the Metascience Observatory contributors
#   Licensed under the Apache License, Version 2.0 (see ../THIRD_PARTY_NOTICES.md).
#
# Modifications for check_rng_streams.py:
#   - Wrapped vectorized mt64/kiss32 functions with single-seed and StreamBank
#     batch adapters and empty-seed guards.
#   - Added read-only RNGDETECT_STATA_EXPORT loader for kiss32 rnormal()
#     (memmap of rnormal_kiss32.bin or in-memory read of rnormal_kiss32_part*.dta).
# ---------------------------------------------------------------------------

STATA_LAUNCH_SEED = 123456789
STATA_MAX_SEED = 2**31 - 1
_U64 = np.uint64
_MT64_NN, _MT64_MM = 312, 156
_MT64_A = _U64(0xB5026F5AA96619E9)
_MT64_UM, _MT64_LM = _U64(0xFFFFFFFF80000000), _U64(0x7FFFFFFF)
_RNORMAL_H, _RNORMAL_TAIL = 0.125, 3.875        # cell width; tail starts after 31 cells
_RNORMAL_WEDGE, _RNORMAL_TAIL_CODE = 100, 200   # outcome codes above the 31 rectangle cells
_RNORMAL_TABLES = None


def _mt64_init(seeds: np.ndarray) -> np.ndarray:
    mt = np.empty((len(seeds), _MT64_NN), dtype=_U64)
    mt[:, 0] = seeds.astype(_U64)
    mul = _U64(6364136223846793005)
    with np.errstate(over="ignore"):
        for i in range(1, _MT64_NN):
            p = mt[:, i - 1]
            mt[:, i] = mul * (p ^ (p >> _U64(62))) + _U64(i)
    return mt


def _mt64_mag(y: np.ndarray) -> np.ndarray:
    return np.where((y & _U64(1)).astype(bool), _MT64_A, _U64(0))


def _mt64_twist(mt: np.ndarray) -> None:
    n, m = _MT64_NN, _MT64_MM
    y = (mt[:, :n - m] & _MT64_UM) | (mt[:, 1:n - m + 1] & _MT64_LM)
    mt[:, :n - m] = mt[:, m:] ^ (y >> _U64(1)) ^ _mt64_mag(y)
    y = (mt[:, n - m:n - 1] & _MT64_UM) | (mt[:, n - m + 1:n] & _MT64_LM)
    mt[:, n - m:n - 1] = mt[:, :m - 1] ^ (y >> _U64(1)) ^ _mt64_mag(y)
    y = (mt[:, n - 1] & _MT64_UM) | (mt[:, 0] & _MT64_LM)
    mt[:, n - 1] = mt[:, m - 1] ^ (y >> _U64(1)) ^ _mt64_mag(y)


def _mt64_temper(x: np.ndarray) -> np.ndarray:
    x = x ^ ((x >> _U64(29)) & _U64(0x5555555555555555))
    x = x ^ ((x << _U64(17)) & _U64(0x71D67FFFEDA60000))
    x = x ^ ((x << _U64(37)) & _U64(0xFFF7EEE000000000))
    return x ^ (x >> _U64(43))


def stata_mt64_raw(seeds, length: int) -> np.ndarray:
    """Raw 64-bit MT19937-64 outputs after Stata `set seed s`, one row per seed."""
    seeds_arr = np.asarray(seeds, dtype=np.int64)
    if seeds_arr.size == 0:
        return np.empty((0, length), dtype=_U64)
    mt = _mt64_init(seeds_arr)
    out = np.empty((len(seeds_arr), length), dtype=_U64)
    for k in range(0, length, _MT64_NN):
        _mt64_twist(mt)
        take = min(_MT64_NN, length - k)
        out[:, k:k + take] = _mt64_temper(mt[:, :take])
    return out


def _stata_mt64_u(raw: np.ndarray) -> np.ndarray:
    """Stata 14+ mt64 runiform(): top 53 bits with lowest bit set, times 2^-53 (always odd)."""
    return ((raw >> _U64(11)) | _U64(1)).astype(np.float64) * (2.0 ** -53)


def stata_mt64_uniform(seeds, length: int) -> np.ndarray:
    """Vectorized Stata 14+ mt64 runiform() streams, one row per seed."""
    return _stata_mt64_u(stata_mt64_raw(seeds, length))


def _stata_rnormal_tables():
    """64-bucket Walker alias table for Stata 14+ mt64 rnormal() (Knuth's Algorithm M,
    31 rectangle cells of width 1/8, 31 wedges, and tail > 3.875)."""
    phi2 = lambda x: 2.0 * math.exp(-x * x / 2.0) / math.sqrt(2.0 * math.pi)
    sf2 = lambda x: math.erfc(x / math.sqrt(2.0))
    rect = [_RNORMAL_H * phi2((i + 1) * _RNORMAL_H) for i in range(31)]
    wedge = [sf2(i * _RNORMAL_H) - sf2((i + 1) * _RNORMAL_H) - rect[i] for i in range(31)]
    a = np.zeros(64, dtype=np.int64)
    b = np.zeros(64, dtype=np.int64)
    t = np.ones(64, dtype=np.float64)
    a[15] = b[15] = 14
    for k in range(1, 15):
        a[k], b[k] = k - 1, k
    for k in range(16, 32):
        a[k], t[k] = k - 1, 64.0 * rect[k - 1]
    for k in range(32, 63):
        a[k], t[k] = _RNORMAL_WEDGE + k - 32, 64.0 * wedge[k - 32]
    a[63], t[63] = _RNORMAL_TAIL_CODE, 64.0 * sf2(_RNORMAL_TAIL)
    b[16:] = [
        1, 1, 1, 2, 2, 3, 3, 5, 5, 7, 8, 8, 9, 10, 11, 12,
        0, 1, 2, 3, 0, 1, 4, 2, 5, 3, 0, 1, 4, 6, 2, 5,
        3, 7, 0, 1, 4, 6, 2, 8, 5, 3, 7, 9, 0, 1, 4, 6,
    ]
    share = np.zeros(31, dtype=np.float64)
    for k in range(16, 64):
        share[b[k]] += 1.0 - t[k]
    share[0] += 1.0
    share[14] += 1.0
    for k in range(1, 15):
        t[k] = 64.0 * rect[k - 1] - share[k - 1]
        share[k] += 1.0 - t[k]
    e = np.array([
        1.0 / ((c + 1) * _RNORMAL_H * _RNORMAL_H) if c < 8
        else 1.0 / math.expm1((((c + 1) * _RNORMAL_H) ** 2 - (c * _RNORMAL_H) ** 2) / 2.0)
        for c in range(31)
    ], dtype=np.float64)
    return a, b, t, e


def rnormal_from_raw(raw: np.ndarray, n: int, start: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Generate `n` Stata mt64 rnormal() draws per row of 64-bit outputs `raw`,
    starting at raw output index `start`. Returns (draws, raw_words_used)."""
    global _RNORMAL_TABLES
    if _RNORMAL_TABLES is None:
        _RNORMAL_TABLES = _stata_rnormal_tables()
    if len(raw) == 0:
        return np.empty((0, n), dtype=np.float64), np.empty(0, dtype=np.int64)
    A, B, T, E = _RNORMAL_TABLES
    rows = np.arange(len(raw))
    width = raw.shape[1]
    p = np.full(len(raw), start, dtype=np.int64)
    out = np.empty((len(raw), n), dtype=np.float64)

    for k in range(n):
        if int(p.max()) + 3 > width:
            raise ValueError("not enough 64-bit outputs for the requested rnormal() draws")
        neg = (raw[rows, p] >> _U64(63)).astype(bool)
        bk = (_stata_mt64_u(raw[rows, p + 1]) * 64.0).astype(np.int64)
        u3 = _stata_mt64_u(raw[rows, p + 2])
        p += 3
        t = T[bk]
        low = u3 < t
        with np.errstate(divide="ignore", invalid="ignore"):
            x = np.where(low, (A[bk] + u3 / t) * _RNORMAL_H, (B[bk] + (u3 - t) / (1.0 - t)) * _RNORMAL_H)
        todo = np.flatnonzero(low & (A[bk] >= _RNORMAL_WEDGE))
        while len(todo):
            if int(p[todo].max()) + 2 > width:
                raise ValueError("not enough 64-bit outputs for the requested rnormal() draws")
            a1 = _stata_mt64_u(raw[todo, p[todo]])
            a2 = _stata_mt64_u(raw[todo, p[todo] + 1])
            p[todo] += 2
            code = A[bk[todo]]
            tail = code == _RNORMAL_TAIL_CODE
            c = np.where(tail, 0, code - _RNORMAL_WEDGE)
            lo, hi = np.minimum(a1, a2), np.maximum(a1, a2)
            xw = (c + lo) * _RNORMAL_H
            s = (c + 1) * _RNORMAL_H
            ok_w = hi - lo <= E[c] * np.expm1((s * s - xw * xw) / 2.0)
            xt = np.sqrt(_RNORMAL_TAIL * _RNORMAL_TAIL - 2.0 * np.log(a2))
            ok_t = a1 * xt < _RNORMAL_TAIL
            ok = np.where(tail, ok_t, ok_w)
            x[todo[ok]] = np.where(tail, xt, xw)[ok]
            todo = todo[~ok]
        out[:, k] = np.where(neg, -x, x)
    return out, p - start


def stata_mt64_rnormal(seeds, length: int) -> np.ndarray:
    """Vectorized Stata 14+ mt64 rnormal() streams after `set seed s`, one row per seed."""
    seeds_arr = np.asarray(seeds, dtype=np.int64)
    if seeds_arr.size == 0:
        return np.empty((0, length), dtype=np.float64)
    words = int(length * 3.2) + 600
    while True:
        try:
            return rnormal_from_raw(stata_mt64_raw(seeds_arr, words), length)[0]
        except ValueError:
            words = int(words * 1.1) + 600


def _stata_mt64_uniform(seed: int, length: int) -> np.ndarray:
    """Stata 14+ default mt64 runiform() (single-seed wrapper)."""
    return stata_mt64_uniform([int(seed)], length)[0]


def _stata_mt64_rnormal(seed: int, length: int) -> np.ndarray:
    """Stata 14+ default mt64 rnormal() (single-seed wrapper)."""
    return stata_mt64_rnormal([int(seed)], length)[0]


def _stata_kiss32_raw(seeds: np.ndarray, length: int) -> np.ndarray:
    m32 = _U64(0xFFFFFFFF)
    x = seeds.astype(_U64) & m32
    y = np.full_like(x, 521288629)
    z = np.full_like(x, 362436069)
    w = np.full_like(x, 2262615)
    out = np.empty((len(seeds), length), dtype=_U64)
    for k in range(length):
        x = (_U64(69069) * x + _U64(1234567)) & m32
        y = y ^ ((y << _U64(13)) & m32)
        y = y ^ (y >> _U64(17))
        y = y ^ ((y << _U64(5)) & m32)
        z = _U64(65184) * (z & _U64(0xFFFF)) + (z >> _U64(16))
        w = _U64(63663) * (w & _U64(0xFFFF)) + (w >> _U64(16))
        out[:, k] = (x + y + z + ((w << _U64(16)) & m32)) & m32
    return out


def stata_kiss32_uniform(seeds, length: int) -> np.ndarray:
    """Vectorized Stata <=13 kiss32 runiform() (launch seed 123456789 skips 0; others skip 100)."""
    seeds_arr = np.asarray(seeds, dtype=np.int64)
    if seeds_arr.size == 0:
        return np.empty((0, length), dtype=np.float64)
    extra = 16
    raw = _stata_kiss32_raw(seeds_arr, 100 + length + extra)
    out = np.empty((len(seeds_arr), length), dtype=np.float64)
    scale = 2.0 ** -32
    for i, s in enumerate(seeds_arr):
        r = raw[i, 0 if int(s) == STATA_LAUNCH_SEED else 100:]
        r = r[r != 0][:length]
        out[i] = r.astype(np.float64) * scale
    return out


def _stata_kiss32_uniform(seed: int, length: int) -> np.ndarray:
    """Stata <=13 kiss32 runiform() (single-seed wrapper)."""
    return stata_kiss32_uniform([int(seed)], length)[0]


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
        if not have:
            return {}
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
    except (OSError, ValueError):
        return {}


def _load_optional_stata_kiss32_rnormal(seeds: tuple[int, ...], length: int) -> dict[int, np.ndarray]:
    """Load pre-exported Stata kiss32 rnormal() streams if RNGDETECT_STATA_EXPORT is set.

    Reads rnormal_kiss32.bin (float64 little-endian, matching rngdetect's export
    layout) or falls back to reading rnormal_kiss32_part*.dta in memory without
    writing into the export directory.
    """
    env = os.environ.get("RNGDETECT_STATA_EXPORT")
    if not env:
        return {}
    d = Path(env).expanduser()
    seeds_f = d / "seeds.txt"
    if not seeds_f.is_file():
        return {}
    try:
        have = [int(s) for s in seeds_f.read_text().split()]
    except (OSError, ValueError):
        return {}
    if not have:
        return {}
    idx = {s: i for i, s in enumerate(have)}
    wanted = [s for s in seeds if s in idx and 0 <= s <= STATA_MAX_SEED]
    if not wanted:
        return {}

    bin_f = d / "rnormal_kiss32.bin"
    if bin_f.is_file():
        try:
            arr = np.memmap(bin_f, dtype="<f8", mode="r")
            stride = arr.size // len(have)
            if stride * len(have) != arr.size or stride < 10:
                return {}
            mat = arr.reshape(len(have), stride)
            take = min(length, stride)
            return {s: np.asarray(mat[idx[s], :take], dtype=np.float64) for s in wanted}
        except (OSError, ValueError):
            return {}

    # Read-only fallback: extract requested z<k> columns from rnormal_kiss32_part*.dta
    parts = sorted(
        d.glob("rnormal_kiss32_part*.dta"),
        key=lambda p: int(p.stem.rsplit("part", 1)[1]) if p.stem.rsplit("part", 1)[-1].isdigit() else 0,
    )
    if not parts:
        return {}
    try:
        import pandas as pd
    except ImportError:
        return {}
    col_to_seed = {f"z{idx[s] + 1}": s for s in wanted}
    out: dict[int, np.ndarray] = {}
    for p in parts:
        if len(out) == len(wanted):
            break
        try:
            df = pd.read_stata(p, convert_categoricals=False)
        except Exception:
            continue
        for col, s in col_to_seed.items():
            if col in df.columns and s not in out:
                vec = df[col].to_numpy(dtype=np.float64)[:length]
                if len(vec) >= 10:
                    out[s] = vec
    return out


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
    if gen_name == "stata_mt64:rnormal":
        return _stata_mt64_rnormal(seed, length)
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
    "stata_mt64:rnormal",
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

        stata_seeds = [s for s in seeds if 0 <= s <= STATA_MAX_SEED]
        gen_set = set(generators)
        mt64_raw_cache: np.ndarray | None = None
        mt64_u_cache: np.ndarray | None = None
        kiss32_u_cache: np.ndarray | None = None

        if stata_seeds:
            if "stata_mt64:rnormal" in gen_set:
                words = int(length * 3.2) + 600
                while True:
                    mt64_raw_cache = stata_mt64_raw(stata_seeds, words)
                    try:
                        mt64_rnormal_cache = rnormal_from_raw(mt64_raw_cache, length)[0]
                        break
                    except ValueError:
                        words = int(words * 1.1) + 600
            else:
                mt64_rnormal_cache = None
            if gen_set & {"stata_mt64:runiform", "stata_mt64:invnormal"}:
                if mt64_raw_cache is not None and mt64_raw_cache.shape[1] >= length:
                    mt64_u_cache = _stata_mt64_u(mt64_raw_cache[:, :length])
                else:
                    mt64_u_cache = stata_mt64_uniform(stata_seeds, length)
            if gen_set & {"stata_kiss32:runiform", "stata_kiss32:invnormal"}:
                kiss32_u_cache = stata_kiss32_uniform(stata_seeds, length)
        else:
            mt64_rnormal_cache = None

        for gen in generators:
            if gen == "stata_mt64:runiform" and mt64_u_cache is not None:
                for i, seed in enumerate(stata_seeds):
                    self._add(gen, seed, mt64_u_cache[i])
                continue
            if gen == "stata_mt64:invnormal" and mt64_u_cache is not None:
                inv_mat = _inv_normal(mt64_u_cache)
                for i, seed in enumerate(stata_seeds):
                    self._add(gen, seed, inv_mat[i])
                continue
            if gen == "stata_mt64:rnormal" and mt64_rnormal_cache is not None:
                for i, seed in enumerate(stata_seeds):
                    self._add(gen, seed, mt64_rnormal_cache[i])
                continue
            if gen == "stata_kiss32:runiform" and kiss32_u_cache is not None:
                for i, seed in enumerate(stata_seeds):
                    self._add(gen, seed, kiss32_u_cache[i])
                continue
            if gen == "stata_kiss32:invnormal" and kiss32_u_cache is not None:
                inv_mat = _inv_normal(kiss32_u_cache)
                for i, seed in enumerate(stata_seeds):
                    self._add(gen, seed, inv_mat[i])
                continue
            for seed in seeds:
                if gen.startswith("stata_") and not (0 <= seed <= STATA_MAX_SEED):
                    continue
                z = generate_stream(gen, seed, length)
                self._add(gen, seed, z)
        for seed, z in _load_optional_matlab_randn(seeds, length).items():
            self._add("matlab_twister:randn", seed, z)
        for seed, z in _load_optional_stata_kiss32_rnormal(seeds, length).items():
            self._add("stata_kiss32:rnormal", seed, z)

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
    elif gen.startswith("stata_") and seed == STATA_LAUNCH_SEED:
        alias = "fresh Stata session (default launch seed 123456789)"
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
    if len(sample):
        mag = np.maximum(1.0, np.abs(sample))
        tol64 = 1e-9 * mag
        max_tol64 = float(np.max(tol64))
        for d in range(0, 7):
            if max_tol64 < 0.05 * (10.0 ** -d) and np.all(np.abs(sample - np.round(sample, d)) <= tol64):
                return d, 0.5 * (10.0 ** -d)
        # Stata's default `float` storage is IEEE-754 float32 (half-ulp ~6e-8 relative),
        # so rounded columns like round(120 + 15*rnormal(), 0.1) sit ~5e-8 off exact decimals.
        if np.all(sample == sample.astype(np.float32).astype(np.float64)):
            tol32 = 2e-7 * mag
            max_tol32 = float(np.max(tol32))
            for d in range(0, 5):
                if max_tol32 < 0.05 * (10.0 ** -d) and np.all(np.abs(sample - np.round(sample, d)) <= tol32):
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

    if summaries and not screen_queue:
        reasons = sorted({str(s["skip_reason"]) for s in summaries if s["skip_reason"]})
        warnings.append(f"none of the {len(summaries)} column(s) could be screened ({', '.join(reasons)}): "
                        "0 hits here means that nothing was tested, not that no stream was found")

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
