#!/usr/bin/env python3
"""source_accounting.py — within-estimator and across-link source accounting.

Decomposes a pooled linear or IV/fuzzy-RDD estimate across natural groups
(regions, cohorts, periods, sites, arms, episodes, or strata) after partialling
out controls and fixed effects via Frisch–Waugh–Lovell (FWL):

- OLS / DiD / panel / RCT / time series (`--mode ols`):
    pooled slope b = sum(w * x~ * y~) / sum(w * x~^2)
    Decomposes both the identifying variation sum(w * x~^2) and each outcome's
    covariance numerator sum(w * x~ * y~) across groups.
- IV / fuzzy RDD (`--mode iv`):
    pooled first stage g = sum(w * z~ * d~) / sum(w * z~^2)
    pooled reduced form p = sum(w * z~ * y~) / sum(w * z~^2)
    pooled 2SLS b = p / g = sum(w * z~ * y~) / sum(w * z~ * d~)
    Decomposes instrument variation, first-stage numerator, and reduced-form
    numerator across groups and compares where the two halves come from.
    (With multiple instruments, z~ is the weighted first-stage linear
    projection of d~ onto the residualized instruments Z~, which reproduces
    the overidentified 2SLS slope exactly.)

Within-group vs between-group split (always reported):
  For any weighted-residualized pair (a~, b~) and group g with weight W_g and
  group residual means a_bar_g, b_bar_g:
      sum_{i in g} w_i a~_i b~_i
        = sum_{i in g} w_i (a~_i - a_bar_g)(b~_i - b_bar_g)   [within-group]
        + W_g * a_bar_g * b_bar_g                             [between-group]
  When group fixed effects are absent, this separates genuine within-group
  identifying variation from between-group level contrasts — catching regressors
  collinear with group that otherwise read as balanced across groups. Opposite-
  sign cancellation (any group share < 0 or > 1, or sum(|C_g|)/|C| > 1.05) is
  flagged explicitly.

Descriptive accounting only — not a hypothesis test. Under review Rule 8,
subgroup cuts shrink N and power, so a share split or insignificant subgroup
estimate is not a broken chain without a direct between-group difference test
(Gelman–Stern), a joint common-ratio test, or an equivalence interval that
excludes the pooled effect.

Usage:
  python3 source_accounting.py --data FILE --mode ols --x X --y Y[,Y2] \\
      --group G [--controls C1,C2] [--fe FE1,FE2] [--weights W] \\
      [--filter COL=VAL ...] [--csv OUT.csv] [--json OUT.json]

  python3 source_accounting.py --data FILE --mode iv --z Z[,Z2] --d D \\
      --y Y[,Y2] --group G [--controls C1,C2] [--fe FE1,FE2] [--weights W] \\
      [--filter COL=VAL ...] [--csv OUT.csv] [--json OUT.json]

  python3 source_accounting.py --compare link_a.json link_b.json \\
      [--series-a NAME] [--series-b NAME] [--json OUT.json]
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np


def split_cols(spec):
    if not spec:
        return []
    return [c.strip() for c in spec.split(",") if c.strip()]


def parse_filters(specs):
    out = []
    for s in specs or []:
        if "=" not in s:
            raise ValueError(f"filter must be COL=VAL, got {s!r}")
        col, val = s.split("=", 1)
        out.append((col.strip(), val.strip()))
    return out


def match_filter_value(raw, target):
    if raw is None:
        return False
    s = str(raw).strip()
    if s == target:
        return True
    try:
        return float(s) == float(target)
    except ValueError:
        return False


def load_table(path, needed_cols, filters):
    """Load required columns as dict[col -> list]. Uses stdlib for CSV/TSV and
    imports pandas lazily for Stata (.dta) or Parquet files."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"data file not found: {path}")
    ext = p.suffix.lower()
    req = list(dict.fromkeys(needed_cols + [c for c, _ in filters]))

    if ext in (".dta", ".parquet", ".pq"):
        try:
            import pandas as pd
        except ImportError as exc:
            raise RuntimeError(
                f"reading {ext} requires pandas (not installed)"
            ) from exc
        if ext == ".dta":
            df = pd.read_stata(p, convert_categoricals=False)
        else:
            df = pd.read_parquet(p)
        missing = [c for c in req if c not in df.columns]
        if missing:
            raise ValueError(f"missing column(s) in {path}: {', '.join(missing)}")
        for col, val in filters:
            mask = df[col].map(lambda x: match_filter_value(x, val))
            df = df[mask]
        return {c: df[c].tolist() for c in needed_cols}

    delim = "\t" if ext == ".tsv" else ","
    with p.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        rd = csv.DictReader(fh, delimiter=delim)
        if not rd.fieldnames:
            raise ValueError(f"empty file: {path}")
        missing = [c for c in req if c not in rd.fieldnames]
        if missing:
            raise ValueError(f"missing column(s) in {path}: {', '.join(missing)}")
        cols = {c: [] for c in needed_cols}
        for row in rd:
            if any(not match_filter_value(row.get(c), v) for c, v in filters):
                continue
            for c in needed_cols:
                cols[c].append(row.get(c))
        return cols


def to_float(val):
    if val is None:
        return math.nan
    if isinstance(val, (int, float, np.number)):
        return float(val)
    s = str(val).strip()
    if s == "" or s.lower() in ("na", "nan", "null", "none", "."):
        return math.nan
    try:
        return float(s)
    except ValueError:
        return math.nan


def to_str(val):
    if val is None:
        return ""
    if isinstance(val, float) and math.isnan(val):
        return ""
    s = str(val).strip()
    if s.lower() in ("nan", "none"):
        return ""
    # Normalize integer-like floats from Stata/CSV ("1.0" -> "1") for clean group keys
    if isinstance(val, (float, np.floating)) and val.is_integer():
        return str(int(val))
    return s


def demean_weighted_fe(M, fe_codes_list, w, tol=1e-12, max_iter=2000):
    """Exact weighted alternating projections onto high-dimensional fixed effects."""
    X = M.astype(float, copy=True)
    if not fe_codes_list:
        wmean = (w[:, None] * X).sum(axis=0) / w.sum()
        return X - wmean
    # Precompute group sums of weights for each FE factor
    fe_info = []
    for codes, k in fe_codes_list:
        wsum = np.bincount(codes, weights=w, minlength=k)
        fe_info.append((codes, k, wsum))
    if len(fe_info) == 1:
        codes, k, wsum = fe_info[0]
        for j in range(X.shape[1]):
            num = np.bincount(codes, weights=w * X[:, j], minlength=k)
            means = np.divide(num, wsum, out=np.zeros_like(num), where=wsum > 0)
            X[:, j] -= means[codes]
        return X
    for _ in range(max_iter):
        max_delta = 0.0
        for codes, k, wsum in fe_info:
            for j in range(X.shape[1]):
                num = np.bincount(codes, weights=w * X[:, j], minlength=k)
                means = np.divide(num, wsum, out=np.zeros_like(num), where=wsum > 0)
                delta = means[codes]
                d = float(np.max(np.abs(delta)))
                if d > max_delta:
                    max_delta = d
                X[:, j] -= delta
        if max_delta < tol:
            break
    return X


def residualize(vectors, controls, fe_arrays, w, include_intercept=True):
    """Weighted FWL residualization of `vectors` (N x M) on intercept, controls, and FEs."""
    n = vectors.shape[0]
    fe_codes_list = []
    total_fe_cols = 0
    for arr in fe_arrays:
        _, inv = np.unique(arr, return_inverse=True)
        k = int(inv.max()) + 1 if len(inv) else 0
        fe_codes_list.append((inv, k))
        total_fe_cols += max(0, k - 1)

    sw = np.sqrt(w)

    # Low/moderate cardinality: exact weighted lstsq with full dummy matrix
    if total_fe_cols <= 500:
        cols = []
        if include_intercept:
            cols.append(np.ones((n, 1), dtype=float))
        if controls.shape[1] > 0:
            cols.append(controls)
        for inv, k in fe_codes_list:
            if k > 1:
                dum = np.zeros((n, k - 1), dtype=float)
                mask = inv > 0
                dum[np.arange(n)[mask], inv[mask] - 1] = 1.0
                cols.append(dum)
        if not cols:
            return vectors.astype(float, copy=True)
        Wmat = np.hstack(cols)
        beta, _, _, _ = np.linalg.lstsq(Wmat * sw[:, None], vectors * sw[:, None], rcond=None)
        return vectors - Wmat @ beta

    # High cardinality: FWL via weighted alternating projections on FEs, then controls
    V_dm = demean_weighted_fe(vectors, fe_codes_list, w)
    if controls.shape[1] == 0:
        return V_dm
    C_dm = demean_weighted_fe(controls, fe_codes_list, w)
    beta, _, _, _ = np.linalg.lstsq(C_dm * sw[:, None], V_dm * sw[:, None], rcond=None)
    return V_dm - C_dm @ beta


def decompose_pair(a, b, group_labels, w):
    """Decompose S = sum(w * a * b) into total, within-group, and between-group parts."""
    total = float(np.sum(w * a * b))
    uniq = sorted(set(group_labels))
    g_arr = np.asarray(group_labels)
    rows = []
    sum_abs = 0.0
    tot_within = 0.0
    tot_between = 0.0
    for g in uniq:
        m = g_arr == g
        wg = float(np.sum(w[m]))
        ng = int(np.sum(m))
        ag = float(np.sum(w[m] * a[m]) / wg)
        bg = float(np.sum(w[m] * b[m]) / wg)
        c_tot = float(np.sum(w[m] * a[m] * b[m]))
        c_within = float(np.sum(w[m] * (a[m] - ag) * (b[m] - bg)))
        c_between = float(wg * ag * bg)
        assert abs(c_tot - (c_within + c_between)) <= 1e-7 * max(1.0, abs(total), abs(c_tot)), (
            f"identity check failed for group {g}: {c_tot} vs {c_within} + {c_between}"
        )
        sum_abs += abs(c_tot)
        tot_within += c_within
        tot_between += c_between
        rows.append({
            "group": g,
            "n_obs": ng,
            "weight_sum": wg,
            "total": c_tot,
            "within": c_within,
            "between": c_between,
            "share": c_tot / total if abs(total) > 1e-15 else math.nan,
            "share_within": c_within / total if abs(total) > 1e-15 else math.nan,
            "share_between": c_between / total if abs(total) > 1e-15 else math.nan,
        })
    assert abs((tot_within + tot_between) - total) <= 1e-7 * max(1.0, abs(total)), (
        f"aggregate identity failed: {tot_within} + {tot_between} vs {total}"
    )

    within_share = tot_within / total if abs(total) > 1e-15 else math.nan
    between_share = tot_between / total if abs(total) > 1e-15 else math.nan
    cancel_ratio = sum_abs / abs(total) if abs(total) > 1e-15 else math.inf
    neg_groups = [r["group"] for r in rows if not math.isnan(r["share"]) and r["share"] < -1e-9]
    over1_groups = [r["group"] for r in rows if not math.isnan(r["share"]) and r["share"] > 1.0 + 1e-9]
    cancel_flag = bool(neg_groups or over1_groups or cancel_ratio > 1.05)

    return {
        "total": total,
        "within_total": tot_within,
        "between_total": tot_between,
        "within_share": within_share,
        "between_share": between_share,
        "cancellation_ratio": cancel_ratio,
        "opposite_sign_cancellation": cancel_flag,
        "negative_share_groups": neg_groups,
        "over_100pct_groups": over1_groups,
        "groups": rows,
    }


def raw_within_variance_share(v, group_labels, w):
    w_tot = float(np.sum(w))
    v_bar = float(np.sum(w * v) / w_tot)
    v_tot = float(np.sum(w * (v - v_bar) ** 2))
    if v_tot <= 1e-15:
        return math.nan, math.nan
    g_arr = np.asarray(group_labels)
    v_within = 0.0
    for g in sorted(set(group_labels)):
        m = g_arr == g
        wg = float(np.sum(w[m]))
        vg = float(np.sum(w[m] * v[m]) / wg)
        v_within += float(np.sum(w[m] * (v[m] - vg) ** 2))
    sh_w = v_within / v_tot
    return sh_w, 1.0 - sh_w


def compare_share_maps(map_a, map_b, label_a, label_b):
    groups = sorted(set(map_a) | set(map_b))
    rows = []
    l1 = 0.0
    max_gap = -1.0
    max_group = None
    only_a = []
    only_b = []
    for g in groups:
        sa = map_a.get(g)
        sb = map_b.get(g)
        if sa is None:
            only_b.append(g)
        if sb is None:
            only_a.append(g)
        va = 0.0 if (sa is None or math.isnan(sa)) else sa
        vb = 0.0 if (sb is None or math.isnan(sb)) else sb
        diff = vb - va
        l1 += abs(diff)
        if abs(diff) > max_gap:
            max_gap = abs(diff)
            max_group = g
        rows.append({
            "group": g,
            "share_a": sa,
            "share_b": sb,
            "diff_b_minus_a": diff if (sa is not None and sb is not None) else math.nan,
        })
    return {
        "series_a": label_a,
        "series_b": label_b,
        "l1_divergence": 0.5 * l1,
        "max_abs_gap": max_gap if max_gap >= 0 else math.nan,
        "max_gap_group": max_group,
        "groups_only_in_a": only_a,
        "groups_only_in_b": only_b,
        "groups": rows,
    }


def run_decomposition(args):
    y_cols = split_cols(args.y)
    if not y_cols:
        raise ValueError("--y is required")
    ctrl_cols = split_cols(args.controls)
    fe_cols = split_cols(args.fe)
    filters = parse_filters(args.filter)

    if args.mode == "ols":
        if not args.x:
            raise ValueError("--x is required in --mode ols")
        focal_cols = [args.x.strip()]
        endog_cols = []
    else:
        focal_cols = split_cols(args.z)
        if not focal_cols or not args.d:
            raise ValueError("--z and --d are required in --mode iv")
        endog_cols = [args.d.strip()]

    weight_cols = [args.weights.strip()] if args.weights else []
    needed = list(dict.fromkeys(
        focal_cols + endog_cols + y_cols + ctrl_cols + fe_cols + weight_cols + [args.group.strip()]
    ))
    raw = load_table(args.data, needed, filters)
    n_raw = len(raw[args.group.strip()])

    num_cols = list(dict.fromkeys(focal_cols + endog_cols + y_cols + ctrl_cols + weight_cols))
    num_parsed = {c: np.array([to_float(v) for v in raw[c]], dtype=float) for c in num_cols}
    cat_cols = list(dict.fromkeys(fe_cols + [args.group.strip()]))
    cat_parsed = {c: [to_str(v) for v in raw[c]] for c in cat_cols}

    valid = np.ones(n_raw, dtype=bool)
    for c in num_cols:
        valid &= np.isfinite(num_parsed[c])
    for c in cat_cols:
        valid &= np.array([s != "" for s in cat_parsed[c]], dtype=bool)
    if weight_cols:
        valid &= num_parsed[weight_cols[0]] > 0

    n_used = int(np.sum(valid))
    if n_used == 0:
        raise ValueError("no valid observations after listwise deletion / filters")

    w = num_parsed[weight_cols[0]][valid] if weight_cols else np.ones(n_used, dtype=float)
    groups = [cat_parsed[args.group.strip()][i] for i in range(n_raw) if valid[i]]
    fe_arrays = [
        np.array([cat_parsed[c][i] for i in range(n_raw) if valid[i]], dtype=object)
        for c in fe_cols
    ]
    controls = (
        np.column_stack([num_parsed[c][valid] for c in ctrl_cols])
        if ctrl_cols else np.empty((n_used, 0), dtype=float)
    )

    vec_cols = focal_cols + endog_cols + y_cols
    V = np.column_stack([num_parsed[c][valid] for c in vec_cols])
    V_res = residualize(V, controls, fe_arrays, w, include_intercept=not args.no_intercept)

    idx = {c: i for i, c in enumerate(vec_cols)}
    out = {
        "mode": args.mode,
        "data": str(args.data),
        "n_raw_after_filter": n_raw,
        "n_obs": n_used,
        "n_groups": len(set(groups)),
        "group_var": args.group.strip(),
        "controls": ctrl_cols,
        "fe": fe_cols,
        "weights": weight_cols[0] if weight_cols else None,
        "note": (
            "Descriptive source accounting of pooled FWL sums, not a hypothesis test. "
            "Apply Rule 8 (direct between-group difference test, common-ratio test, or "
            "equivalence interval) before calling a chain broken."
        ),
        "flags": [],
        "estimates": {},
        "decompositions": {},
        "comparisons": [],
    }

    if args.mode == "ols":
        xcol = focal_cols[0]
        x_raw = num_parsed[xcol][valid]
        raw_w, raw_b = raw_within_variance_share(x_raw, groups, w)
        out["focal"] = xcol
        out["raw_focal_within_var_share"] = raw_w
        out["raw_focal_between_var_share"] = raw_b
        if not math.isnan(raw_w) and raw_w < 1e-10:
            out["flags"].append(
                f"COLLINEAR_WITH_GROUP: raw {xcol} has 0.0% within-{args.group} variance "
                f"(100.0% between-{args.group})"
            )

        xt = V_res[:, idx[xcol]]
        dec_xx = decompose_pair(xt, xt, groups, w)
        out["decompositions"]["identifying_var"] = dec_xx
        if dec_xx["within_share"] < 1e-6:
            out["flags"].append(
                f"ZERO_WITHIN_IDENTIFYING_VAR: residualized {xcol}^2 is "
                f"{dec_xx['between_share']*100:.1f}% between-{args.group} and "
                f"{dec_xx['within_share']*100:.1f}% within-{args.group}"
            )

        num_keys = []
        for ycol in y_cols:
            yt = V_res[:, idx[ycol]]
            dec_xy = decompose_pair(xt, yt, groups, w)
            slope = dec_xy["total"] / dec_xx["total"] if abs(dec_xx["total"]) > 1e-15 else math.nan
            key = f"num_{ycol}"
            out["estimates"][ycol] = {"pooled_slope": slope}
            out["decompositions"][key] = dec_xy
            num_keys.append((ycol, key))
            if dec_xy["opposite_sign_cancellation"]:
                out["flags"].append(
                    f"OPPOSITE_SIGN_CANCELLATION ({ycol}): neg={dec_xy['negative_share_groups']}, "
                    f"over100%={dec_xy['over_100pct_groups']}, ratio={dec_xy['cancellation_ratio']:.2f}"
                )
            if not math.isnan(dec_xy["between_share"]) and abs(dec_xy["between_share"]) > 0.50:
                ws = 0.0 if abs(dec_xy["within_share"]) < 1e-12 else dec_xy["within_share"]
                bs = 0.0 if abs(dec_xy["between_share"]) < 1e-12 else dec_xy["between_share"]
                out["flags"].append(
                    f"BETWEEN_GROUP_DOMINATED ({ycol}): {bs*100:.1f}% between-"
                    f"{args.group} vs {ws*100:.1f}% within-{args.group}"
                )

        # Pairwise across-link comparisons when multiple outcomes are passed
        for i in range(len(num_keys)):
            for j in range(i + 1, len(num_keys)):
                y1, k1 = num_keys[i]
                y2, k2 = num_keys[j]
                m1 = {r["group"]: r["share"] for r in out["decompositions"][k1]["groups"]}
                m2 = {r["group"]: r["share"] for r in out["decompositions"][k2]["groups"]}
                out["comparisons"].append(compare_share_maps(m1, m2, y1, y2))

    else:
        dcol = endog_cols[0]
        dt = V_res[:, idx[dcol]]
        if len(focal_cols) == 1:
            zcol = focal_cols[0]
            zt = V_res[:, idx[zcol]]
            z_raw = num_parsed[zcol][valid]
            out["instrument"] = zcol
        else:
            Z_res = np.column_stack([V_res[:, idx[c]] for c in focal_cols])
            sw = np.sqrt(w)
            g_hat, _, _, _ = np.linalg.lstsq(Z_res * sw[:, None], dt * sw, rcond=None)
            zt = Z_res @ g_hat
            Z_raw = np.column_stack([num_parsed[c][valid] for c in focal_cols])
            z_raw = Z_raw @ g_hat
            out["instrument"] = f"proj({','.join(focal_cols)})"

        raw_w, raw_b = raw_within_variance_share(z_raw, groups, w)
        out["endogenous"] = dcol
        out["raw_focal_within_var_share"] = raw_w
        out["raw_focal_between_var_share"] = raw_b
        if not math.isnan(raw_w) and raw_w < 1e-10:
            out["flags"].append(
                f"COLLINEAR_WITH_GROUP: raw instrument has 0.0% within-{args.group} variance "
                f"(100.0% between-{args.group})"
            )

        dec_zz = decompose_pair(zt, zt, groups, w)
        dec_fs = decompose_pair(zt, dt, groups, w)
        fs_slope = dec_fs["total"] / dec_zz["total"] if abs(dec_zz["total"]) > 1e-15 else math.nan
        out["estimates"]["first_stage"] = {"pooled_slope": fs_slope}
        out["decompositions"]["identifying_var"] = dec_zz
        out["decompositions"]["first_stage"] = dec_fs

        if dec_zz["within_share"] < 1e-6:
            out["flags"].append(
                f"ZERO_WITHIN_IDENTIFYING_VAR: residualized z^2 is "
                f"{dec_zz['between_share']*100:.1f}% between-{args.group} and "
                f"{dec_zz['within_share']*100:.1f}% within-{args.group}"
            )
        if dec_fs["opposite_sign_cancellation"]:
            out["flags"].append(
                f"OPPOSITE_SIGN_CANCELLATION (first_stage): neg={dec_fs['negative_share_groups']}, "
                f"over100%={dec_fs['over_100pct_groups']}, ratio={dec_fs['cancellation_ratio']:.2f}"
            )

        fs_map = {r["group"]: r["share"] for r in dec_fs["groups"]}
        for ycol in y_cols:
            yt = V_res[:, idx[ycol]]
            dec_rf = decompose_pair(zt, yt, groups, w)
            rf_slope = dec_rf["total"] / dec_zz["total"] if abs(dec_zz["total"]) > 1e-15 else math.nan
            iv_slope = dec_rf["total"] / dec_fs["total"] if abs(dec_fs["total"]) > 1e-15 else math.nan
            key = f"reduced_form_{ycol}"
            out["estimates"][ycol] = {"reduced_form_slope": rf_slope, "iv_2sls_slope": iv_slope}
            out["decompositions"][key] = dec_rf
            if dec_rf["opposite_sign_cancellation"]:
                out["flags"].append(
                    f"OPPOSITE_SIGN_CANCELLATION (RF {ycol}): neg={dec_rf['negative_share_groups']}, "
                    f"over100%={dec_rf['over_100pct_groups']}, ratio={dec_rf['cancellation_ratio']:.2f}"
                )
            rf_map = {r["group"]: r["share"] for r in dec_rf["groups"]}
            out["comparisons"].append(compare_share_maps(fs_map, rf_map, f"FS:{dcol}", f"RF:{ycol}"))

    return out


def fmt_pct(x):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "NA"
    if abs(x) < 1e-12:
        x = 0.0
    return f"{x * 100:+.1f}%"


def print_report(res):
    print(f"Source accounting ({res['mode'].upper()}) — N = {res['n_obs']}, "
          f"groups ({res['group_var']}) = {res['n_groups']}")
    if res["controls"] or res["fe"]:
        print(f"  controls: {', '.join(res['controls']) or 'none'} | "
              f"FE: {', '.join(res['fe']) or 'none'} | weights: {res['weights'] or 'none'}")
    print(f"  raw focal variance split: within = {fmt_pct(res['raw_focal_within_var_share'])}, "
          f"between = {fmt_pct(res['raw_focal_between_var_share'])}")
    for k, est in res["estimates"].items():
        parts = ", ".join(f"{ek}={ev:.6g}" for ek, ev in est.items())
        print(f"  pooled {k}: {parts}")
    if res["flags"]:
        print("  FLAGS:")
        for fl in res["flags"]:
            print(f"    - {fl}")

    for name, dec in res["decompositions"].items():
        print(f"\n[{name}] total={dec['total']:.6g} | "
              f"within={fmt_pct(dec['within_share'])} | between={fmt_pct(dec['between_share'])} | "
              f"cancel_ratio={dec['cancellation_ratio']:.3f}")
        print(f"  {'group':<24s} {'N':>6s} {'total_sh':>10s} {'within_sh':>10s} {'between_sh':>10s}")
        for r in dec["groups"]:
            print(f"  {r['group']:<24s} {r['n_obs']:>6d} "
                  f"{fmt_pct(r['share']):>10s} {fmt_pct(r['share_within']):>10s} "
                  f"{fmt_pct(r['share_between']):>10s}")

    for cmp in res["comparisons"]:
        print(f"\n[alignment: {cmp['series_a']} vs {cmp['series_b']}] "
              f"L1_divergence={cmp['l1_divergence']:.3f} | "
              f"max_gap={fmt_pct(cmp['max_abs_gap'])} ({cmp['max_gap_group']})")
        print(f"  {'group':<24s} {cmp['series_a'][:14]:>14s} {cmp['series_b'][:14]:>14s} {'diff (B-A)':>12s}")
        for r in cmp["groups"]:
            print(f"  {r['group']:<24s} {fmt_pct(r['share_a']):>14s} "
                  f"{fmt_pct(r['share_b']):>14s} {fmt_pct(r['diff_b_minus_a']):>12s}")
    print(f"\nNote: {res['note']}")


def write_csv(res, path):
    rows = []
    for name, dec in res["decompositions"].items():
        for r in dec["groups"]:
            rows.append({
                "component": name,
                "group": r["group"],
                "n_obs": r["n_obs"],
                "weight_sum": r["weight_sum"],
                "total": r["total"],
                "within": r["within"],
                "between": r["between"],
                "share": r["share"],
                "share_within": r["share_within"],
                "share_between": r["share_between"],
                "component_within_share": dec["within_share"],
                "component_between_share": dec["between_share"],
                "opposite_sign_cancellation": dec["opposite_sign_cancellation"],
            })
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def pick_series(doc, requested):
    decs = doc["decompositions"]
    if requested:
        if requested not in decs:
            raise ValueError(f"series {requested!r} not in {sorted(decs)}")
        return requested, decs[requested]
    # Default: first non-identifying_var decomposition (the primary numerator)
    for k, v in decs.items():
        if k != "identifying_var":
            return k, v
    return "identifying_var", decs["identifying_var"]


def run_compare(args):
    doc_a = json.loads(Path(args.compare[0]).read_text(encoding="utf-8"))
    doc_b = json.loads(Path(args.compare[1]).read_text(encoding="utf-8"))
    ka, dec_a = pick_series(doc_a, args.series_a)
    kb, dec_b = pick_series(doc_b, args.series_b)
    ma = {r["group"]: r["share"] for r in dec_a["groups"]}
    mb = {r["group"]: r["share"] for r in dec_b["groups"]}
    cmp = compare_share_maps(ma, mb, f"A:{ka}", f"B:{kb}")
    cmp["file_a"] = args.compare[0]
    cmp["file_b"] = args.compare[1]
    cmp["within_share_a"] = dec_a["within_share"]
    cmp["within_share_b"] = dec_b["within_share"]
    print(f"Cross-link source alignment: {args.compare[0]} ({ka}) vs {args.compare[1]} ({kb})")
    print(f"  within-group share: A={fmt_pct(dec_a['within_share'])}, B={fmt_pct(dec_b['within_share'])}")
    print(f"  L1_divergence={cmp['l1_divergence']:.3f} | max_gap={fmt_pct(cmp['max_abs_gap'])} "
          f"({cmp['max_gap_group']})")
    if cmp["groups_only_in_a"]:
        print(f"  groups only in A: {', '.join(cmp['groups_only_in_a'])}")
    if cmp["groups_only_in_b"]:
        print(f"  groups only in B: {', '.join(cmp['groups_only_in_b'])}")
    print(f"  {'group':<24s} {'share_A':>12s} {'share_B':>12s} {'diff (B-A)':>12s}")
    for r in cmp["groups"]:
        print(f"  {r['group']:<24s} {fmt_pct(r['share_a']):>12s} "
              f"{fmt_pct(r['share_b']):>12s} {fmt_pct(r['diff_b_minus_a']):>12s}")
    if args.json:
        p = Path(args.json)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(cmp, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", help="input dataset (.csv, .tsv, .dta, .parquet)")
    ap.add_argument("--mode", choices=("ols", "iv"), default="ols")
    ap.add_argument("--x", help="focal regressor (ols mode)")
    ap.add_argument("--z", help="comma-separated excluded instrument(s) (iv mode)")
    ap.add_argument("--d", help="endogenous treatment (iv mode)")
    ap.add_argument("--y", help="comma-separated outcome(s) / mediator(s)")
    ap.add_argument("--controls", default="", help="comma-separated numeric control columns")
    ap.add_argument("--fe", default="", help="comma-separated categorical FE columns")
    ap.add_argument("--weights", default="", help="non-negative weight column")
    ap.add_argument("--group", help="grouping column for source accounting")
    ap.add_argument("--filter", action="append", default=[], help="COL=VAL filter (repeatable)")
    ap.add_argument("--no-intercept", action="store_true")
    ap.add_argument("--csv", help="write per-group decomposition table to CSV")
    ap.add_argument("--json", help="write structured JSON output")
    ap.add_argument("--compare", nargs=2, metavar=("JSON_A", "JSON_B"),
                    help="compare two saved JSON outputs across separate regressions")
    ap.add_argument("--series-a", default="", help="decomposition key in JSON_A")
    ap.add_argument("--series-b", default="", help="decomposition key in JSON_B")
    args = ap.parse_args()

    if args.compare:
        run_compare(args)
        return 0
    if not args.data or not args.group:
        ap.error("--data and --group are required unless --compare is given")
    res = run_decomposition(args)
    print_report(res)
    if args.csv:
        write_csv(res, args.csv)
    if args.json:
        p = Path(args.json)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
