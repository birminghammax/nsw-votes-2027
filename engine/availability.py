"""Research only. Reconcile universal ballot shares before applying entry masks."""

import numpy as np


def balance(primary, weights, target, *, tolerance=1e-10, limit=200):
    """Rake draw × district × group shares, preserving structural zeros."""
    x = np.array(primary, dtype=float, copy=True)
    w = np.asarray(weights, dtype=float)
    t = np.asarray(target, dtype=float)
    if x.ndim != 3 or w.shape != (x.shape[1],) or t.shape != (x.shape[0], x.shape[2]):
        raise ValueError("Inconsistent draw, district or party dimensions")
    for values in (x, w, t):
        if (not np.isfinite(values).all() or np.any(values < 0)
                or not np.allclose(values.sum(axis=-1), 1, atol=1e-12, rtol=0)):
            raise ValueError("Expected normalised nonnegative shares")
    if np.any(w == 0) or np.any(t > np.einsum("d,ndg->ng", w, x > 0) + tolerance):
        raise ValueError("Invalid weights or insufficient district support")
    for _ in range(limit):
        totals = np.einsum("d,ndg->ng", w, x)
        # Always apply exact zero targets, even for tiny positive starting shares.
        if np.max(np.abs(totals - t)) <= tolerance and not np.any((t == 0) & (totals > 0)):
            return x
        x *= np.divide(t, totals, out=np.zeros_like(t), where=totals > 0)[:, None, :]
        mass = x.sum(axis=2, keepdims=True)
        if np.any(mass <= 0):
            raise ValueError("No remaining support in a district")
        x /= mass
    raise ValueError("Statewide reconciliation did not converge")


def split_candidates(primary, codes, margins):
    """Keep within-group ratios, including independents grouped with other parties."""
    x = np.asarray(primary, dtype=float)
    codes = np.asarray(codes)
    result = np.zeros_like(x)
    for j, target in enumerate(margins.T):
        selected = codes == j
        total = x[:, selected].sum(axis=1)
        if np.any((total == 0) & (target > 0)):
            raise ValueError("Cannot allocate to an absent candidate group")
        ratio = np.divide(target, total, out=np.zeros_like(total), where=total > 0)
        result[:, selected] = x[:, selected] * ratio[:, None]
    if not np.allclose(result.sum(axis=1), 1, rtol=0, atol=1e-12):
        raise ValueError("Candidate shares do not sum to one")
    return result
