"""Metrics. pass@k uses the unbiased estimator of Chen et al. (2021):
    pass@k = 1 - C(n-c, k) / C(n, k)   for n samples of which c pass.
"""
from math import comb


def pass_at_k(n, c, k):
    if k > n:
        return None
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def pass_curve(n, c, ks=(1, 2, 4, 8, 16, 32)):
    return {k: pass_at_k(n, c, k) for k in ks if k <= n}


def coverage(verdicts):
    """verdicts: [{'verdict': captured|distorted|missing}] -> rates."""
    n = len(verdicts)
    if not n:
        return {"n": 0, "captured": None, "distorted": None, "missing": None}
    cnt = {v: sum(1 for x in verdicts if x.get("verdict") == v) for v in ("captured", "distorted", "missing")}
    return {"n": n, **{k: v / n for k, v in cnt.items()}}


def fidelity(cov, support):
    """Single selection score: captured rate minus the unsupported-rule rate (both in [0,1])."""
    if cov.get("captured") is None:
        return None
    n = support.get("n_rules") or 0
    unsup = len(support.get("unsupported") or []) / n if n else 0.0
    return cov["captured"] + 0.5 * (cov.get("distorted") or 0) - unsup
