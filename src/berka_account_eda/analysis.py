"""Problem-matched statistical and forensic analytics for The Berka Account dataset.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.seasonal import STL

from berka_account_eda.stats_helpers import (
    bootstrap_ci,
    cramers_v,
    gini_coefficient,
    mad_modified_zscore,
    robust_summary,
    wilson_ci,
)


def _cliffs_delta_and_mwu(x: np.ndarray, y: np.ndarray) -> dict[str, float | str]:
    u_stat, p_val = stats.mannwhitneyu(x, y, alternative="two-sided")
    delta = float((2.0 * u_stat) / (len(x) * len(y)) - 1.0)
    abs_d = abs(delta)
    if abs_d < 0.147:
        mag = "negligible"
    elif abs_d < 0.33:
        mag = "small"
    elif abs_d < 0.474:
        mag = "medium"
    else:
        mag = "large"
    return {
        "u_statistic": float(u_stat),
        "p_value": float(p_val),
        "cliffs_delta": delta,
        "effect_magnitude": mag,
    }


def run_statistical_analysis(clean_df: pd.DataFrame, output_json: Path) -> dict:
    """Execute targeted distribution, hypothesis, temporal, and forensic checks."""
    total_n = int(len(clean_df))

    # 1. Statement Frequency Mix + Wilson 95% CIs
    freq_order = ["Monthly", "Weekly", "Per-Transaction"]
    freq_summary = []
    for label in freq_order:
        cnt = int((clean_df["frequency_en"] == label).sum())
        rate, ci_low, ci_high = wilson_ci(cnt, total_n)
        freq_summary.append(
            {
                "frequency_en": label,
                "count": cnt,
                "share_pct": round(rate * 100.0, 2),
                "wilson_ci_95_pct": [round(ci_low * 100.0, 2), round(ci_high * 100.0, 2)],
            }
        )

    # 2. District Concentration Forensics (77 Districts)
    dist_counts = (
        clean_df.groupby("district_id", as_index=False)
        .size()
        .rename(columns={"size": "account_count"})
        .sort_values("account_count", ascending=False)
        .reset_index(drop=True)
    )
    counts_arr = dist_counts["account_count"].to_numpy(dtype=float)
    dist_robust = robust_summary(counts_arr)
    dist_gini = gini_coefficient(counts_arr)
    dist_med_ci = bootstrap_ci(counts_arr, stat_fn=np.median, n_boot=3000, seed=42)
    mod_z, outlier_mask = mad_modified_zscore(counts_arr, threshold=3.5)
    dist_counts["mad_z"] = np.round(mod_z, 2)
    dist_counts["is_mad_outlier"] = outlier_mask

    mad_outliers = dist_counts.loc[dist_counts["is_mad_outlier"]].to_dict(orient="records")
    top1_share = float(dist_counts.iloc[0]["account_count"]) / total_n * 100.0
    top4_share = float(dist_counts.iloc[:4]["account_count"].sum()) / total_n * 100.0
    top15_n = max(1, round(0.20 * len(dist_counts)))  # ~20% of 77 = 15 districts
    top20pct_share = float(dist_counts.iloc[:top15_n]["account_count"].sum()) / total_n * 100.0

    # 3. Account ID Structural Regime (<= 4,000 vs > 4,000)
    std_df = clean_df[clean_df["account_id"] <= 4000]
    sparse_df = clean_df[clean_df["account_id"] > 4000]
    std_n, sparse_n = int(len(std_df)), int(len(sparse_df))
    max_aid = int(clean_df["account_id"].max())
    std_fill_pct = std_n / 4000.0 * 100.0
    sparse_fill_pct = sparse_n / (max_aid - 4000) * 100.0

    ct_id_freq = pd.crosstab(clean_df["id_regime"], clean_df["frequency_en"])[freq_order]
    chi2_id, p_id, _, _ = stats.chi2_contingency(ct_id_freq)
    v_id = cramers_v(float(chi2_id), total_n, ct_id_freq.shape[0], ct_id_freq.shape[1])

    std_non_m = int(std_df["is_non_monthly"].sum())
    sparse_non_m = int(sparse_df["is_non_monthly"].sum())
    r_std, r_std_lo, r_std_hi = wilson_ci(std_non_m, std_n)
    r_sp, r_sp_lo, r_sp_hi = wilson_ci(sparse_non_m, sparse_n)
    rr_non_monthly = r_sp / r_std if r_std > 0 else 0.0

    # Two-proportion z-test on non-monthly rate (Sparse vs Standard)
    p_pool = (std_non_m + sparse_non_m) / total_n
    se_pool = float(np.sqrt(p_pool * (1.0 - p_pool) * (1.0 / std_n + 1.0 / sparse_n)))
    z_non_m = (r_sp - r_std) / se_pool
    p_non_m = float(2.0 * stats.norm.sf(abs(z_non_m)))

    # 4. Temporal Regime Shifts & STL (60 Monthly Observations, 1993-01 .. 1997-12)
    monthly = (
        clean_df.groupby("opened_ym", as_index=False)
        .agg(
            openings=("account_id", "count"),
            year=("opened_year", "first"),
            month=("opened_month", "first"),
            non_monthly_count=("is_non_monthly", "sum"),
            d1_count=("district_id", lambda s: int((s == 1).sum())),
            sparse_id_count=("account_id", lambda s: int((s > 4000).sum())),
        )
        .sort_values("opened_ym")
        .reset_index(drop=True)
    )
    monthly["non_monthly_pct"] = monthly["non_monthly_count"] / monthly["openings"] * 100.0

    yearly_stats = []
    year_groups = []
    prev_total = None
    for yr in sorted(clean_df["opened_year"].unique()):
        m_sub = monthly[monthly["year"] == yr]["openings"].to_numpy(dtype=float)
        year_groups.append(m_sub)
        yr_total = int(m_sub.sum())
        yoy = ((yr_total - prev_total) / prev_total * 100.0) if prev_total is not None else None
        prev_total = yr_total
        yearly_stats.append(
            {
                "year": int(yr),
                "total_openings": yr_total,
                "share_pct": round(yr_total / total_n * 100.0, 2),
                "yoy_change_pct": round(yoy, 2) if yoy is not None else None,
                "monthly_mean": round(float(np.mean(m_sub)), 2),
                "monthly_median": round(float(np.median(m_sub)), 2),
                "monthly_iqr": round(float(np.percentile(m_sub, 75) - np.percentile(m_sub, 25)), 2),
                "monthly_min": int(np.min(m_sub)),
                "monthly_max": int(np.max(m_sub)),
            }
        )

    kw_year_stat, kw_year_p = stats.kruskal(*year_groups)
    trans_93_94 = _cliffs_delta_and_mwu(year_groups[1], year_groups[0])  # 1994 vs 1993
    trans_95_96 = _cliffs_delta_and_mwu(year_groups[3], year_groups[2])  # 1996 vs 1995
    trans_96_97 = _cliffs_delta_and_mwu(year_groups[4], year_groups[3])  # 1997 vs 1996

    # STL Decomposition on 60 monthly counts
    ts_series = pd.Series(
        monthly["openings"].to_numpy(dtype=float),
        index=pd.date_range("1993-01-01", periods=60, freq="MS"),
    )
    stl_res = STL(ts_series, period=12, robust=True).fit()
    var_total = float(np.var(ts_series, ddof=1))
    var_trend = float(np.var(stl_res.trend, ddof=1))
    var_seasonal = float(np.var(stl_res.seasonal, ddof=1))
    var_resid = float(np.var(stl_res.resid, ddof=1))

    # Month-of-year seasonality test across 60 months
    moy_groups = [
        monthly[monthly["month"] == m]["openings"].to_numpy(dtype=float) for m in range(1, 13)
    ]
    kw_moy_stat, kw_moy_p = stats.kruskal(*moy_groups)

    # 5. Stability Checks (Explicit Method-Fit Gate evidence)
    ct_yr_freq = pd.crosstab(clean_df["opened_year"], clean_df["frequency_en"])
    chi2_yr_freq, p_yr_freq, _, _ = stats.chi2_contingency(ct_yr_freq)

    is_d1 = clean_df["district_id"] == 1
    ct_d1_freq = pd.crosstab(is_d1, clean_df["frequency_en"])
    chi2_d1_freq, p_d1_freq, _, _ = stats.chi2_contingency(ct_d1_freq)

    ct_yr_d1 = pd.crosstab(clean_df["opened_year"], is_d1)
    chi2_yr_d1, p_yr_d1, _, _ = stats.chi2_contingency(ct_yr_d1)

    # 6. Calendar & Data-Generation Forensics
    dow_counts = clean_df["opened_dow"].value_counts().sort_index()
    chi2_dow, p_dow = stats.chisquare(dow_counts.to_numpy(dtype=float))
    dow_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    dow_table = {dow_names[int(k)]: int(v) for k, v in dow_counts.items()}

    dom_counts = clean_df["opened_dom"].value_counts().reindex(range(1, 32), fill_value=0)
    dom_1_29 = dom_counts.loc[1:29].to_numpy(dtype=float)
    dom_mod_z, dom_outliers = mad_modified_zscore(dom_1_29, threshold=3.5)
    dom_day8_z = float(dom_mod_z[7])  # index 7 = day 8
    dom_30_months = sorted(
        clean_df.loc[clean_df["opened_dom"] == 30, "opened_month"].unique().tolist()
    )
    feb_29_count = int(((clean_df["opened_month"] == 2) & (clean_df["opened_dom"] == 29)).sum())

    metrics = {
        "dataset_overview": {
            "total_accounts": total_n,
            "unique_districts": int(len(dist_counts)),
            "date_start": str(clean_df["opened_date"].min().date()),
            "date_end": str(clean_df["opened_date"].max().date()),
            "total_months": int(len(monthly)),
            "account_id_min": int(clean_df["account_id"].min()),
            "account_id_max": max_aid,
        },
        "frequency_mix": freq_summary,
        "district_concentration": {
            "robust_summary": {k: round(float(v), 2) for k, v in dist_robust.items()},
            "median_bootstrap_95_ci": {k: round(float(v), 2) for k, v in dist_med_ci.items()},
            "gini_coefficient": round(dist_gini, 4),
            "top1_district_id": int(dist_counts.iloc[0]["district_id"]),
            "top1_count": int(dist_counts.iloc[0]["account_count"]),
            "top1_share_pct": round(top1_share, 2),
            "top4_share_pct": round(top4_share, 2),
            "top20pct_districts_count": top15_n,
            "top20pct_share_pct": round(top20pct_share, 2),
            "mad_outliers": mad_outliers,
        },
        "id_regime_forensics": {
            "cutoff": 4000,
            "standard_le_4000": {
                "count": std_n,
                "share_of_accounts_pct": round(std_n / total_n * 100.0, 2),
                "id_space_fill_pct": round(std_fill_pct, 2),
                "non_monthly_count": std_non_m,
                "non_monthly_rate_pct": round(r_std * 100.0, 2),
                "non_monthly_wilson_95_pct": [
                    round(r_std_lo * 100.0, 2),
                    round(r_std_hi * 100.0, 2),
                ],
                "weekly_count": int((std_df["frequency_en"] == "Weekly").sum()),
                "per_tx_count": int((std_df["frequency_en"] == "Per-Transaction").sum()),
            },
            "sparse_gt_4000": {
                "count": sparse_n,
                "share_of_accounts_pct": round(sparse_n / total_n * 100.0, 2),
                "id_space_fill_pct": round(sparse_fill_pct, 2),
                "non_monthly_count": sparse_non_m,
                "non_monthly_rate_pct": round(r_sp * 100.0, 2),
                "non_monthly_wilson_95_pct": [round(r_sp_lo * 100.0, 2), round(r_sp_hi * 100.0, 2)],
                "weekly_count": int((sparse_df["frequency_en"] == "Weekly").sum()),
                "per_tx_count": int((sparse_df["frequency_en"] == "Per-Transaction").sum()),
            },
            "chi2_3x2_stat": round(float(chi2_id), 2),
            "chi2_3x2_p_value": float(p_id),
            "cramers_v_bias_corrected": round(v_id, 4),
            "non_monthly_z_stat": round(float(z_non_m), 2),
            "non_monthly_p_value": float(p_non_m),
            "non_monthly_diff_pp": round((r_sp - r_std) * 100.0, 2),
            "non_monthly_relative_risk": round(rr_non_monthly, 2),
        },
        "temporal_regimes": {
            "yearly_summary": yearly_stats,
            "kruskal_wallis_years_stat": round(float(kw_year_stat), 2),
            "kruskal_wallis_years_p_value": float(kw_year_p),
            "transition_1993_to_1994": trans_93_94,
            "transition_1995_to_1996": trans_95_96,
            "transition_1996_to_1997": trans_96_97,
            "stl_variance_decomposition": {
                "trend_var_pct_of_total": round(var_trend / var_total * 100.0, 2),
                "seasonal_var_pct_of_total": round(var_seasonal / var_total * 100.0, 2),
                "remainder_var_pct_of_total": round(var_resid / var_total * 100.0, 2),
            },
            "month_of_year_kruskal_stat": round(float(kw_moy_stat), 2),
            "month_of_year_kruskal_p_value": round(float(kw_moy_p), 4),
        },
        "stability_and_method_gate": {
            "frequency_by_year_chi2": round(float(chi2_yr_freq), 2),
            "frequency_by_year_p_value": round(float(p_yr_freq), 4),
            "frequency_by_district1_chi2": round(float(chi2_d1_freq), 2),
            "frequency_by_district1_p_value": round(float(p_d1_freq), 4),
            "district1_share_by_year_chi2": round(float(chi2_yr_d1), 2),
            "district1_share_by_year_p_value": round(float(p_yr_d1), 4),
            "kitagawa_skipped_reason": (
                f"Statement frequency share is stable across years (p={p_yr_freq:.4f}) "
                f"and District 1 vs Rest (p={p_d1_freq:.4f}); no confounded rate gap exists."
            ),
            "rfm_clv_skipped_reason": (
                "Dataset contains only the account master table without transaction, "
                "loan, or disposition history."
            ),
        },
        "calendar_forensics": {
            "day_of_week_counts": dow_table,
            "day_of_week_chi2_stat": round(float(chi2_dow), 2),
            "day_of_week_chi2_p_value": round(float(p_dow), 4),
            "dom_8_count": int(dom_counts.loc[8]),
            "dom_1_29_median": round(float(np.median(dom_1_29)), 1),
            "dom_8_mad_zscore": round(dom_day8_z, 2),
            "dom_30_count": int(dom_counts.loc[30]),
            "dom_30_months_present": dom_30_months,
            "dom_31_count": int(dom_counts.loc[31]),
            "feb_29_count": feb_29_count,
        },
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    return metrics
