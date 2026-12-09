"""Publication-grade 200-DPI chart suite for The Berka Account EDA.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from berka_account_eda.stats_helpers import wilson_ci

NAVY = "#1B365D"
BLUE = "#0072B2"
VERMILION = "#D55E00"
AMBER = "#E69F00"
TEAL = "#009E73"
SLATE = "#64748B"
LIGHT_BG = "#F8FAFC"


def _apply_clean_style(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#94A3B8")
    ax.set_axisbelow(True)


def plot_monthly_regimes(clean_df: pd.DataFrame, metrics: dict, out_path: Path) -> None:
    """Chart 1: 60-month acquisition timeline showing sharp Jan-1 structural breaks."""
    monthly = (
        clean_df.groupby("opened_ym", as_index=False)
        .agg(openings=("account_id", "count"), year=("opened_year", "first"))
        .sort_values("opened_ym")
    )
    monthly["dt"] = pd.to_datetime(monthly["opened_ym"] + "-01")

    fig, ax = plt.subplots(figsize=(11.5, 5.4), dpi=200)
    fig.patch.set_facecolor("white")

    # Alternating year shading for regime clarity
    year_bands = [
        ("1993-01-01", "1994-01-01", "#EFF6FF"),
        ("1994-01-01", "1995-01-01", "#FEF2F2"),
        ("1995-01-01", "1996-01-01", "#F8FAFC"),
        ("1996-01-01", "1997-01-01", "#ECFDF5"),
        ("1997-01-01", "1998-01-01", "#FFFBEB"),
    ]
    for start, end, color in year_bands:
        ax.axvspan(pd.Timestamp(start), pd.Timestamp(end), color=color, alpha=0.75, zorder=0)

    ax.plot(
        monthly["dt"],
        monthly["openings"],
        color=NAVY,
        linewidth=2.0,
        marker="o",
        markersize=4.2,
        label="Monthly Account Openings",
        zorder=3,
    )

    # Annual horizontal mean lines
    for yr_info in metrics["temporal_regimes"]["yearly_summary"]:
        yr = yr_info["year"]
        mean_val = yr_info["monthly_mean"]
        tot_val = yr_info["total_openings"]
        yoy = yr_info["yoy_change_pct"]
        t0 = pd.Timestamp(f"{yr}-01-01")
        t1 = pd.Timestamp(f"{yr}-12-01")
        ax.hlines(mean_val, t0, t1, colors=VERMILION, linestyles="--", linewidth=1.8, zorder=4)
        yoy_txt = f" ({yoy:+.1f}% YoY)" if yoy is not None else ""
        label_y = 148 if yr in (1993, 1996) else (12 if yr == 1994 else 148)
        if yr == 1994:
            label_y = 66
        elif yr == 1995:
            label_y = 82
        elif yr == 1997:
            label_y = 104
        ax.text(
            pd.Timestamp(f"{yr}-06-15"),
            label_y,
            f"{yr}: {tot_val:,}\n({mean_val:.1f}/mo){yoy_txt}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=NAVY if yr != 1994 else VERMILION,
            bbox={
                "boxstyle": "round,pad=0.25",
                "facecolor": "white",
                "edgecolor": "#CBD5E1",
                "alpha": 0.9,
            },
        )

    for b_date in ["1994-01-01", "1996-01-01", "1997-01-01"]:
        ax.axvline(pd.Timestamp(b_date), color=SLATE, linestyle=":", linewidth=1.2, alpha=0.8)

    ax.set_ylim(0, 175)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right", fontsize=8.5)
    ax.set_ylabel("New Accounts Opened per Month", fontsize=10, fontweight="bold", color=NAVY)
    _apply_clean_style(ax)

    kw_p = metrics["temporal_regimes"]["kruskal_wallis_years_p_value"]
    stl = metrics["temporal_regimes"]["stl_variance_decomposition"]
    fig.suptitle(
        "Account Openings Experienced Three Sharp Jan-1 Regime Shifts (1993–1997)",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        x=0.06,
        ha="left",
        y=0.97,
    )
    ax.set_title(
        f"60-month series (n = 4,500) | Kruskal-Wallis across years p = {kw_p:.2e} | "
        f"STL Trend explains {stl['trend_var_pct_of_total']:.1f}% of variance vs "
        f"{stl['seasonal_var_pct_of_total']:.1f}% Seasonal",
        fontsize=9.3,
        color=SLATE,
        loc="left",
        pad=12,
    )
    fig.text(
        0.06,
        0.01,
        "Source: The Berka Dataset (account.csv, n = 4,500) | "
        "Dashed vermilion lines = annual monthly means | Author: Bùi Nhất Phong",
        fontsize=8,
        color=SLATE,
    )
    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.92])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def plot_district_concentration(clean_df: pd.DataFrame, metrics: dict, out_path: Path) -> None:
    """Chart 2: Extreme geographic concentration (District 1 + MAD outliers + Lorenz)."""
    dc = (
        clean_df.groupby("district_id", as_index=False)
        .size()
        .rename(columns={"size": "count"})
        .sort_values("count", ascending=False)
        .reset_index(drop=True)
    )
    outlier_ids = {int(d["district_id"]) for d in metrics["district_concentration"]["mad_outliers"]}
    top12 = dc.head(12).iloc[::-1]

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12, 5.4), dpi=200, gridspec_kw={"width_ratios": [1.25, 1.0]}
    )
    fig.patch.set_facecolor("white")

    colors = [
        VERMILION if int(did) == 1 else (AMBER if int(did) in outlier_ids else BLUE)
        for did in top12["district_id"]
    ]
    labels = [f"District {int(did)}" for did in top12["district_id"]]
    bars = ax1.barh(labels, top12["count"], color=colors, edgecolor="none", height=0.68)
    for bar, val in zip(bars, top12["count"], strict=True):
        pct = val / len(clean_df) * 100.0
        ax1.text(
            val + 8,
            bar.get_y() + bar.get_height() / 2,
            f"{val} ({pct:.1f}%)",
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold" if val > 100 else "normal",
            color=NAVY,
        )
    med = metrics["district_concentration"]["robust_summary"]["median"]
    ax1.axvline(med, color=SLATE, linestyle="--", linewidth=1.4, zorder=4)
    ax1.annotate(
        f"77-District Median = {med:.0f}",
        xy=(med, 1.5),
        xytext=(195, 1.4),
        arrowprops={"arrowstyle": "->", "color": SLATE, "lw": 1.2},
        fontsize=8.5,
        color=NAVY,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": "#CBD5E1"},
    )
    ax1.set_xlim(0, 665)
    ax1.set_xlabel("Number of Accounts", fontsize=9.5, fontweight="bold", color=NAVY)
    ax1.set_title(
        "Top 12 Districts (Vermilion/Amber = MAD Outliers |M| > 3.5)",
        fontsize=10,
        fontweight="bold",
        color=NAVY,
        loc="left",
    )
    _apply_clean_style(ax1)
    ax1.grid(axis="x", linestyle="--", alpha=0.35, color="#94A3B8")
    ax1.grid(axis="y", visible=False)

    # Lorenz Curve
    sorted_vals = np.sort(dc["count"].to_numpy(dtype=float))
    cum_pop = np.insert(np.arange(1, len(sorted_vals) + 1) / len(sorted_vals) * 100.0, 0, 0.0)
    cum_acc = np.insert(np.cumsum(sorted_vals) / np.sum(sorted_vals) * 100.0, 0, 0.0)

    ax2.plot(
        [0, 100], [0, 100], linestyle="--", color=SLATE, linewidth=1.3, label="Perfect Equality"
    )
    ax2.plot(
        cum_pop,
        cum_acc,
        color=NAVY,
        linewidth=2.4,
        label=f"Observed (Gini = {metrics['district_concentration']['gini_coefficient']:.3f})",
    )
    ax2.fill_between(cum_pop, cum_acc, cum_pop, color=BLUE, alpha=0.12)

    top20_share = metrics["district_concentration"]["top20pct_share_pct"]
    bot80_share = 100.0 - top20_share
    ax2.scatter([80.5], [bot80_share], color=VERMILION, zorder=5, s=45)
    ax2.annotate(
        f"Top 20% (15 districts)\nhold {top20_share:.1f}% of accounts",
        xy=(80.5, bot80_share),
        xytext=(34, 72),
        arrowprops={"arrowstyle": "->", "color": VERMILION, "lw": 1.3},
        fontsize=8.8,
        fontweight="bold",
        color=VERMILION,
        bbox={
            "boxstyle": "round,pad=0.25",
            "facecolor": "white",
            "edgecolor": VERMILION,
            "alpha": 0.95,
        },
    )
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 100)
    ax2.set_xlabel(
        "Cumulative % of Districts (Smallest to Largest)",
        fontsize=9.5,
        fontweight="bold",
        color=NAVY,
    )
    ax2.set_ylabel("Cumulative % of Accounts", fontsize=9.5, fontweight="bold", color=NAVY)
    ax2.set_title(
        "Lorenz Concentration Curve (77 Districts)",
        fontsize=10,
        fontweight="bold",
        color=NAVY,
        loc="left",
    )
    ax2.legend(loc="upper left", frameon=True, fontsize=8.5)
    _apply_clean_style(ax2)

    rs = metrics["district_concentration"]["robust_summary"]
    d_conc = metrics["district_concentration"]
    ratio_vs_med = d_conc["top1_count"] / med
    fig.suptitle(
        f"District 1 Dominates with {d_conc['top1_share_pct']:.1f}% of All Accounts — "
        f"{ratio_vs_med:.1f}× the National Median",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        x=0.05,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.05,
        0.91,
        f"77 districts | Median = {rs['median']:.0f} (IQR {rs['p25']:.0f}–{rs['p75']:.0f}) "
        f"vs Mean = {rs['mean']:.1f} (Skewness = {rs['skewness']:.2f}) | "
        f"Top 4 outliers hold {d_conc['top4_share_pct']:.1f}%",
        fontsize=9.2,
        color=SLATE,
    )
    fig.text(
        0.05,
        0.01,
        "Source: The Berka Dataset (account.csv, n = 4,500) | "
        "Outliers flagged via MAD Modified Z-Score > 3.5 | Author: Bùi Nhất Phong",
        fontsize=8,
        color=SLATE,
    )
    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.89])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def plot_id_regime_frequency(clean_df: pd.DataFrame, metrics: dict, out_path: Path) -> None:
    """Chart 3: ID = 4,000 cutoff separates dense/sparse IDs & 2.66x frequency gap."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12, 5.3), dpi=200, gridspec_kw={"width_ratios": [1.15, 1.0]}
    )
    fig.patch.set_facecolor("white")

    # Left: 500-ID bin density
    bins = np.arange(0, 12000, 500)
    counts, edges = np.histogram(clean_df["account_id"], bins=bins)
    centers = edges[:-1] + 250
    bar_colors = [BLUE if c < 4000 else VERMILION for c in centers]
    ax1.bar(centers, counts, width=430, color=bar_colors, alpha=0.9)
    ax1.axvline(4000, color=NAVY, linestyle="--", linewidth=1.8)
    id_reg = metrics["id_regime_forensics"]
    std_fill = id_reg["standard_le_4000"]["id_space_fill_pct"]
    sp_fill = id_reg["sparse_gt_4000"]["id_space_fill_pct"]
    ax1.text(
        4200,
        440,
        "Structural Cutoff: ID = 4,000\n"
        f"ID <= 4,000: {std_fill:.1f}% ID fill\n"
        f"ID > 4,000:  {sp_fill:.1f}% ID fill",
        fontsize=8.6,
        fontweight="bold",
        color=NAVY,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "white", "edgecolor": NAVY},
    )
    ax1.set_ylim(0, 540)
    ax1.set_xlabel("account_id (500-ID Buckets)", fontsize=9.5, fontweight="bold", color=NAVY)
    ax1.set_ylabel("Accounts per 500-ID Bucket", fontsize=9.5, fontweight="bold", color=NAVY)
    ax1.set_title(
        "ID Space Fill Density Drops 10× Above ID 4,000",
        fontsize=10,
        fontweight="bold",
        color=NAVY,
        loc="left",
    )
    _apply_clean_style(ax1)

    # Right: Non-monthly frequency breakdown with Wilson 95% CIs
    regimes = ["Standard (<= 4,000)", "Sparse (> 4,000)"]
    weekly_pcts = []
    pertx_pcts = []
    tot_non_m = []
    ci_lows = []
    ci_highs = []
    for reg in regimes:
        sub = clean_df[clean_df["id_regime"] == reg]
        n = len(sub)
        w = int((sub["frequency_en"] == "Weekly").sum())
        pt = int((sub["frequency_en"] == "Per-Transaction").sum())
        r, lo, hi = wilson_ci(w + pt, n)
        weekly_pcts.append(w / n * 100.0)
        pertx_pcts.append(pt / n * 100.0)
        tot_non_m.append(r * 100.0)
        ci_lows.append((r - lo) * 100.0)
        ci_highs.append((hi - r) * 100.0)

    x = np.arange(len(regimes))
    w_bar = 0.48
    ax2.bar(x, weekly_pcts, width=w_bar, color=AMBER, label="Weekly (POPLATEK TYDNE)")
    ax2.bar(
        x,
        pertx_pcts,
        width=w_bar,
        bottom=weekly_pcts,
        color=VERMILION,
        label="Per-Transaction (POPLATEK PO OBRATU)",
    )
    ax2.errorbar(
        x,
        tot_non_m,
        yerr=[ci_lows, ci_highs],
        fmt="none",
        ecolor=NAVY,
        elinewidth=1.8,
        capsize=6,
        zorder=5,
    )

    for idx, tot in enumerate(tot_non_m):
        n_reg = (
            metrics["id_regime_forensics"]["standard_le_4000"]["count"]
            if idx == 0
            else metrics["id_regime_forensics"]["sparse_gt_4000"]["count"]
        )
        ax2.text(
            idx,
            tot + ci_highs[idx] + 0.7,
            f"{tot:.2f}% non-monthly\n(n = {n_reg:,})",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
            color=NAVY,
        )

    rr = id_reg["non_monthly_relative_risk"]
    p_nm = id_reg["non_monthly_p_value"]
    diff_pp = id_reg["non_monthly_diff_pp"]
    ax2.annotate(
        f"{rr:.2f}× Relative Risk\n(+{diff_pp:.2f} pp, p = {p_nm:.1e})",
        xy=(1, tot_non_m[1] * 0.65),
        xytext=(0.12, 14.5),
        arrowprops={"arrowstyle": "->", "color": NAVY, "lw": 1.3},
        fontsize=8.6,
        fontweight="bold",
        color=NAVY,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FFFBEB", "edgecolor": AMBER},
    )
    ax2.set_xticks(x)
    ax2.set_xticklabels(
        ["Standard IDs\n(<= 4,000)", "Sparse IDs\n(> 4,000)"],
        fontsize=9.5,
        fontweight="bold",
        color=NAVY,
    )
    ax2.set_ylim(0, 22)
    ax2.set_ylabel("Non-Monthly Statement Share (%)", fontsize=9.5, fontweight="bold", color=NAVY)
    ax2.set_title(
        "Non-Monthly Statement Adoption (Wilson 95% CI)",
        fontsize=10,
        fontweight="bold",
        color=NAVY,
        loc="left",
    )
    ax2.legend(loc="upper left", frameon=True, fontsize=8.3)
    _apply_clean_style(ax2)

    fig.suptitle(
        "Accounts With ID > 4,000 Are 2.66× More Likely to Use Non-Monthly Statements",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        x=0.05,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.05,
        0.91,
        f"Structural split at ID = 4,000 | Standard (n = 3,803): 5.89% non-monthly vs "
        f"Sparse (n = 697): 15.64% | Cramér's V = {id_reg['cramers_v_bias_corrected']:.3f}",
        fontsize=9.2,
        color=SLATE,
    )
    fig.text(
        0.05,
        0.01,
        "Source: The Berka Dataset (account.csv, n = 4,500) | "
        "Error bars show 95% Wilson score CIs | Author: Bùi Nhất Phong",
        fontsize=8,
        color=SLATE,
    )
    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.89])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def plot_calendar_forensics(clean_df: pd.DataFrame, metrics: dict, out_path: Path) -> None:
    """Chart 4: Calendar & synthetic-generation forensics (DOM 8 spike, DOM 31=0, flat DoW)."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.35, 1.0]}
    )
    fig.patch.set_facecolor("white")

    dom_counts = clean_df["opened_dom"].value_counts().reindex(range(1, 32), fill_value=0)
    dom_colors = [
        VERMILION if d == 8 else (AMBER if d in (30, 31) else BLUE) for d in dom_counts.index
    ]
    ax1.bar(dom_counts.index, dom_counts.values, color=dom_colors, width=0.75)
    med_dom = metrics["calendar_forensics"]["dom_1_29_median"]
    ax1.axhline(med_dom, color=NAVY, linestyle="--", linewidth=1.3, zorder=4)
    ax1.annotate(
        f"Days 1–29 Median = {med_dom:.0f}",
        xy=(18, med_dom),
        xytext=(15.5, 200),
        arrowprops={"arrowstyle": "->", "color": NAVY, "lw": 1.2},
        fontsize=8.4,
        color=NAVY,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": "#CBD5E1"},
    )
    dom8_z = metrics["calendar_forensics"]["dom_8_mad_zscore"]
    ax1.annotate(
        f"Day 8 Spike: {int(dom_counts.loc[8])}\n(MAD Z = {dom8_z:.1f})",
        xy=(8, int(dom_counts.loc[8])),
        xytext=(11.5, 290),
        arrowprops={"arrowstyle": "->", "color": VERMILION, "lw": 1.3},
        fontsize=8.6,
        fontweight="bold",
        color=VERMILION,
    )
    ax1.annotate(
        "Day 30 = 76 (31-day mos only)\nDay 31 = 0 (missing)",
        xy=(30, int(dom_counts.loc[30])),
        xytext=(19.2, 248),
        arrowprops={"arrowstyle": "->", "color": AMBER, "lw": 1.3},
        fontsize=8.4,
        fontweight="bold",
        color="#9A5B00",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FFFBEB", "edgecolor": AMBER},
    )
    ax1.set_xticks(range(1, 32, 2))
    ax1.set_ylim(0, 345)
    ax1.set_xlabel("Day of Month (1–31)", fontsize=9.5, fontweight="bold", color=NAVY)
    ax1.set_ylabel("Account Openings", fontsize=9.5, fontweight="bold", color=NAVY)
    ax1.set_title(
        "Day-of-Month Anomalies (Day 8 = 2×, Day 31 = 0)",
        fontsize=10,
        fontweight="bold",
        color=NAVY,
        loc="left",
    )
    _apply_clean_style(ax1)

    # Right: Day of Week
    dow_dict = metrics["calendar_forensics"]["day_of_week_counts"]
    days = list(dow_dict.keys())
    vals = list(dow_dict.values())
    dow_colors = [TEAL if d in ("Sat", "Sun") else NAVY for d in days]
    bars = ax2.bar(days, vals, color=dow_colors, width=0.62)
    expected = len(clean_df) / 7.0
    ax2.axhline(
        expected,
        color=VERMILION,
        linestyle="--",
        linewidth=1.4,
        label=f"Uniform Expected ({expected:.1f}/day)",
    )
    for b, v in zip(bars, vals, strict=True):
        ax2.text(
            b.get_x() + b.get_width() / 2,
            v + 12,
            f"{v}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=NAVY,
        )

    ax2.set_ylim(0, 820)
    ax2.set_xlabel("Day of Week (Teal = Weekend)", fontsize=9.5, fontweight="bold", color=NAVY)
    ax2.set_ylabel("Account Openings", fontsize=9.5, fontweight="bold", color=NAVY)
    dow_chi2 = metrics["calendar_forensics"]["day_of_week_chi2_stat"]
    dow_p = metrics["calendar_forensics"]["day_of_week_chi2_p_value"]
    ax2.set_title(
        f"Uniform 7-Day Activity (χ² = {dow_chi2:.2f}, p = {dow_p:.2f})",
        fontsize=10,
        fontweight="bold",
        color=NAVY,
        loc="left",
    )
    ax2.legend(loc="upper right", frameon=True, fontsize=8.3)
    _apply_clean_style(ax2)

    fig.suptitle(
        "Calendar Forensics Reveal End-of-Month Date Folding on Day 8 & Equal Weekend Openings",
        fontsize=12.6,
        fontweight="bold",
        color=NAVY,
        x=0.05,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.05,
        0.91,
        "Day 31 (0 rows), Feb 29 (0 rows), and 30-day-month Day 30s are absent "
        "while Day 8 doubles — consistent with synthetic/clamped date generation",
        fontsize=9.0,
        color=SLATE,
    )
    fig.text(
        0.05,
        0.01,
        "Source: The Berka Dataset (account.csv, n = 4,500) | Author: Bùi Nhất Phong",
        fontsize=8,
        color=SLATE,
    )
    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.89])
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def generate_all_charts(clean_df: pd.DataFrame, metrics: dict, figures_dir: Path) -> list[Path]:
    """Render all 4 charts to 200-DPI PNG files."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    outputs = [
        figures_dir / "01_monthly_acquisition_regimes.png",
        figures_dir / "02_district_concentration_pareto.png",
        figures_dir / "03_id_regime_frequency_gap.png",
        figures_dir / "04_calendar_forensics_dom_dow.png",
    ]
    plot_monthly_regimes(clean_df, metrics, outputs[0])
    plot_district_concentration(clean_df, metrics, outputs[1])
    plot_id_regime_frequency(clean_df, metrics, outputs[2])
    plot_calendar_forensics(clean_df, metrics, outputs[3])
    return outputs
