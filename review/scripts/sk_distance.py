#!/usr/bin/env python3
"""Normal-approximation check: signed Kolmogorov (SK) distance between bootstrap
replicates and the normal a paper prints.

Why this exists. A printed point estimate and standard error claim that
N(estimate, SE^2) describes the uncertainty in an object. Andrews and Shapiro
(2026, Econometrica) bound the harm of that claim by the SK distance between the
normal and a bootstrap distribution: the largest gap above the 45-degree line of
the p-p plot plus the largest gap below it. Their census of AER 2021 found the
distance above 0.1 for 72% of bootstrapped objects. Method crib:
references/methods/andrews_moon_shapiro_2026_bayesian_bootstrap.md.

The plug-in distance has Monte Carlo noise. The script calibrates it: it draws B
values from the normal itself, `--floor-sims` times, and reads the observed
distance only above the 95th percentile of those null distances.

Verdict (tau fixed before computing; default 0.1, the census's own cut-point):
  MISDESCRIBES   SK > tau and SK > floor95: the printed SE misdescribes the object
  ADEQUATE       SK <= tau and floor95 <= tau
  UNDERPOWERED   floor95 > tau and SK <= floor95: raise B before reading it
  INCONCLUSIVE   anything else (SK above tau but inside the noise floor)

Also reported: non-finite replicates (failed draws), replicates exactly equal to
zero (a coefficient the software dropped and zeroed), bootstrap quantiles, and the
split-half check (quantiles and SK of each half of the replicates).

Claim bounds. A claim read off the printed normal ("below 14", "excludes zero") is
tested directly, whatever the distance: `--claim below:14` or `--claim above:0`
(repeatable). Each claim says the object lies below (or above) the bound at the
paper's interval level (`--claim-level`, default 0.95, so a one-sided tail of 0.025).
The script reports the tail mass beyond the bound under the printed normal and under
the bootstrap, and calls the claim HOLDS, FAILS (the bootstrap tail exceeds the
allowed tail) or BORDERLINE (within two Monte Carlo standard errors of it). A claim
that holds under the normal and fails under the bootstrap is restated, even when the
distance verdict is ADEQUATE.

Run:
  python3 sk_distance.py --replicates reps.csv [--column b_x] --estimate 8.78 --se 1.9
      [--tau 0.1] [--claim below:14 ...] [--claim-level 0.95] [--floor-sims 200]
      [--seed 1] [--json out.json] [--plot pp.png]
  python3 sk_distance.py --floor-only --B 1000      # the noise floor alone
Exit 1 on MISDESCRIBES or any claim that FAILS; otherwise 0 on ADEQUATE, 2 on
UNDERPOWERED, INCONCLUSIVE or a BORDERLINE claim; 3 on input error.
"""
import argparse
import csv
import json
import math
import sys

import numpy as np

_erf = np.frompyfunc(math.erf, 1, 1)


def norm_cdf(z):
    return 0.5 * (1.0 + np.asarray(_erf(np.asarray(z, dtype=float) / math.sqrt(2.0)), dtype=float))


def sk_from_cdf(sorted_cdf):
    """SK distance between the empirical CDF of B sorted draws and a continuous CDF
    evaluated at those draws."""
    b = len(sorted_cdf)
    i = np.arange(1, b + 1)
    d_plus = max(float((i / b - sorted_cdf).max()), 0.0)
    d_minus = max(float((sorted_cdf - (i - 1) / b).max()), 0.0)
    return d_plus, d_minus, d_plus + d_minus


def sk(reps, estimate, se):
    r = np.sort(np.asarray(reps, dtype=float))
    return sk_from_cdf(norm_cdf((r - estimate) / se))


def noise_floor(b, sims, rng):
    """95th percentile of the SK distance when the B draws really are normal."""
    vals = [sk_from_cdf(norm_cdf(np.sort(rng.standard_normal(b))))[2] for _ in range(sims)]
    return float(np.percentile(vals, 95)), float(np.percentile(vals, 50))


def read_replicates(path, column):
    with open(path, newline="") as fh:
        rows = list(csv.reader(fh))
    if not rows:
        raise ValueError("empty replicate file")
    header = rows[0]
    try:
        [float(x) for x in header if x.strip()]
        body, names = rows, None
    except ValueError:
        body, names = rows[1:], header
    if column is not None:
        if names is None or column not in names:
            raise ValueError(f"column {column!r} not in header {names}")
        j = names.index(column)
    else:
        j = 0
    out = []
    for row in body:
        if j >= len(row) or not row[j].strip():
            out.append(float("nan"))
            continue
        try:
            out.append(float(row[j]))
        except ValueError:
            out.append(float("nan"))
    return np.asarray(out, dtype=float)


def parse_claim(text):
    side, _, val = text.partition(":")
    if side not in ("below", "above") or not val:
        raise ValueError(f"claim {text!r} must be below:<number> or above:<number>")
    return side, float(val)


def claim_check(side, bound, finite, estimate, se, level):
    """Tail mass on the wrong side of the bound, under the printed normal and the
    bootstrap, against the one-sided tail the paper's interval allows."""
    alpha = (1.0 - level) / 2.0
    z = (bound - estimate) / se
    if side == "below":      # claim: the object lies below the bound
        normal_tail = 1.0 - float(norm_cdf(z))
        boot_tail = float((finite >= bound).mean())
    else:                    # claim: the object lies above the bound
        normal_tail = float(norm_cdf(z))
        boot_tail = float((finite <= bound).mean())
    mc_se = math.sqrt(alpha * (1.0 - alpha) / len(finite))
    if abs(boot_tail - alpha) < 2.0 * mc_se:
        status = "BORDERLINE"
    elif boot_tail > alpha:
        status = "FAILS"
    else:
        status = "HOLDS"
    return {"claim": f"{side}:{bound:g}", "allowed_tail": round(alpha, 6),
            "normal_tail": round(normal_tail, 6), "bootstrap_tail": round(boot_tail, 6),
            "mc_se": round(mc_se, 6), "holds_under_normal": normal_tail <= alpha,
            "status": status}


def verdict(d, floor95, tau):
    if d > tau and d > floor95:
        return "MISDESCRIBES"
    if d <= tau and floor95 <= tau:
        return "ADEQUATE"
    if floor95 > tau and d <= floor95:
        return "UNDERPOWERED"
    return "INCONCLUSIVE"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--replicates")
    ap.add_argument("--column")
    ap.add_argument("--estimate", type=float)
    ap.add_argument("--se", type=float)
    ap.add_argument("--tau", type=float, default=0.1)
    ap.add_argument("--claim", action="append", default=[])
    ap.add_argument("--claim-level", type=float, default=0.95)
    ap.add_argument("--floor-sims", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--json")
    ap.add_argument("--plot")
    ap.add_argument("--floor-only", action="store_true")
    ap.add_argument("--B", type=int)
    a = ap.parse_args(argv)
    rng = np.random.default_rng(a.seed)

    if a.floor_only:
        if not a.B:
            print("--floor-only needs --B", file=sys.stderr)
            return 3
        f95, f50 = noise_floor(a.B, a.floor_sims, rng)
        print(json.dumps({"B": a.B, "floor_sims": a.floor_sims, "seed": a.seed,
                          "floor_median": round(f50, 4), "floor95": round(f95, 4)}))
        return 0

    if a.replicates is None or a.estimate is None or a.se is None:
        print("need --replicates, --estimate and --se", file=sys.stderr)
        return 3
    if not a.se > 0:
        print("--se must be positive", file=sys.stderr)
        return 3
    try:
        claims = [parse_claim(c) for c in a.claim]
        if not 0 < a.claim_level < 1:
            raise ValueError("--claim-level must lie between 0 and 1")
        raw = read_replicates(a.replicates, a.column)
    except (OSError, ValueError) as e:
        print(f"input error: {e}", file=sys.stderr)
        return 3
    finite = raw[np.isfinite(raw)]
    if len(finite) < 20:
        print(f"input error: only {len(finite)} finite replicates", file=sys.stderr)
        return 3

    b = len(finite)
    d_plus, d_minus, d = sk(finite, a.estimate, a.se)
    f95, f50 = noise_floor(b, a.floor_sims, rng)
    q = lambda x: [round(float(v), 6) for v in np.percentile(x, [2.5, 50, 97.5])]
    half = b // 2
    halves = [finite[:half], finite[half:2 * half]]
    res = {
        "B_total": int(len(raw)),
        "B_finite": b,
        "n_nonfinite": int(len(raw) - b),
        "n_exact_zero": int((finite == 0).sum()),
        "estimate": a.estimate,
        "se": a.se,
        "d_plus": round(d_plus, 4),
        "d_minus": round(d_minus, 4),
        "sk": round(d, 4),
        "tau": a.tau,
        "floor95": round(f95, 4),
        "floor_median": round(f50, 4),
        "floor_sims": a.floor_sims,
        "seed": a.seed,
        "bootstrap_q025_q50_q975": q(finite),
        "normal_q025_q50_q975": [round(a.estimate - 1.959964 * a.se, 6), a.estimate,
                                 round(a.estimate + 1.959964 * a.se, 6)],
        "split_half": [{"q025_q50_q975": q(h), "sk": round(sk(h, a.estimate, a.se)[2], 4)}
                       for h in halves],
        "verdict": verdict(d, f95, a.tau),
        "claims": [claim_check(s, v, finite, a.estimate, a.se, a.claim_level)
                   for s, v in claims],
    }
    out = json.dumps(res, indent=2)
    print(out)
    if a.json:
        with open(a.json, "w") as fh:
            fh.write(out + "\n")
    if a.plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError:
            print("matplotlib not available; no plot written", file=sys.stderr)
        else:
            r = np.sort(finite)
            fig, ax = plt.subplots(figsize=(4, 4))
            ax.plot(norm_cdf((r - a.estimate) / a.se), np.arange(1, b + 1) / b, lw=1.2)
            ax.plot([0, 1], [0, 1], ls="--", lw=0.8, color="grey")
            ax.set_xlabel("CDF of the printed normal")
            ax.set_ylabel("CDF of the bootstrap replicates")
            ax.set_title(f"SK = {d:.3f} (noise floor {f95:.3f})", fontsize=9)
            fig.tight_layout()
            fig.savefig(a.plot, dpi=150)
    statuses = {c["status"] for c in res["claims"]}
    if res["verdict"] == "MISDESCRIBES" or "FAILS" in statuses:
        return 1
    if res["verdict"] == "ADEQUATE" and "BORDERLINE" not in statuses:
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
