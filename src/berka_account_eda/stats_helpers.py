"""Veteran-grade statistical helper functions adapted for Berka Account EDA.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from math import sqrt

import numpy as np
from scipy import stats


def robust_summary(values: Sequence[float] | np.ndarray) -> dict[str, float]:
    """Compute parametric and non-parametric distribution diagnostics."""
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0:
        raise ValueError("Input array contains no non-NaN values.")

    q25, median, q75, p90, p99 = np.percentile(arr, [25, 50, 75, 90, 99])
    winsorized = stats.mstats.winsorize(arr, limits=(0.05, 0.05))
    return {
        "n": int(arr.size),
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
        "min": float(np.min(arr)),
        "p25": float(q25),
        "median": float(median),
        "p75": float(q75),
        "iqr": float(q75 - q25),
        "p90": float(p90),
        "p99": float(p99),
        "max": float(np.max(arr)),
        "skewness": float(stats.skew(arr, bias=False)) if arr.size > 2 else 0.0,
        "winsorized_mean_5pct": float(np.mean(winsorized)),
    }


def mad_modified_zscore(
    values: Sequence[float] | np.ndarray, threshold: float = 3.5
) -> tuple[np.ndarray, np.ndarray]:
    """Return (modified_z_scores, is_outlier_mask) using Median Absolute Deviation."""
    arr = np.asarray(values, dtype=float)
    med = np.nanmedian(arr)
    mad = np.nanmedian(np.abs(arr - med))
    if mad == 0:
        z = np.zeros_like(arr, dtype=float)
        return z, np.zeros_like(arr, dtype=bool)
    mod_z = 0.6745 * (arr - med) / mad
    return mod_z, np.abs(mod_z) > threshold


def gini_coefficient(values: Sequence[float] | np.ndarray) -> float:
    """Compute Gini concentration index (0 = equality, 1 = total concentration)."""
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0 or np.all(arr == 0):
        return 0.0
    if np.any(arr < 0):
        arr = arr - np.min(arr)
    arr = np.sort(arr)
    n = arr.size
    index = np.arange(1, n + 1, dtype=float)
    return float((2.0 * np.sum(index * arr)) / (n * np.sum(arr)) - (n + 1.0) / n)


def wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float, float]:
    """Compute (rate, lower, upper) Wilson score confidence interval for proportions."""
    if total <= 0:
        return 0.0, 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z**2) / total
    center = (p + (z**2) / (2.0 * total)) / denom
    half_width = (z * sqrt((p * (1.0 - p) + (z**2) / (4.0 * total)) / total)) / denom
    return p, max(0.0, center - half_width), min(1.0, center + half_width)


def cramers_v(chi2: float, n: int, r: int, c: int) -> float:
    """Compute bias-corrected Cramér's V effect size for contingency tables."""
    if n <= 1 or min(r - 1, c - 1) <= 0:
        return 0.0
    phi2 = chi2 / n
    phi2_corr = max(0.0, phi2 - ((c - 1) * (r - 1)) / (n - 1))
    r_corr = r - ((r - 1) ** 2) / (n - 1)
    c_corr = c - ((c - 1) ** 2) / (n - 1)
    denom = min(r_corr - 1, c_corr - 1)
    return float(sqrt(phi2_corr / denom)) if denom > 0 else 0.0


def bootstrap_ci(
    values: Sequence[float] | np.ndarray,
    stat_fn: Callable[[np.ndarray], float] = np.median,
    n_boot: int = 3000,
    ci: float = 0.95,
    seed: int = 42,
) -> dict[str, float]:
    """Compute bootstrap confidence interval for a single sample statistic."""
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    rng = np.random.default_rng(seed)
    stats_arr = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        sample = rng.choice(arr, size=arr.size, replace=True)
        stats_arr[i] = float(stat_fn(sample))
    alpha = (1.0 - ci) / 2.0
    low, high = np.percentile(stats_arr, [100 * alpha, 100 * (1.0 - alpha)])
    return {
        "estimate": float(stat_fn(arr)),
        "ci_low": float(low),
        "ci_high": float(high),
    }
