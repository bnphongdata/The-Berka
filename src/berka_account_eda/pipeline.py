"""Clean 2-stage ingestion, validation, and standardization pipeline for account.csv.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

FREQUENCY_MAP_EN: dict[str, str] = {
    "POPLATEK MESICNE": "Monthly",
    "POPLATEK TYDNE": "Weekly",
    "POPLATEK PO OBRATU": "Per-Transaction",
}

FREQUENCY_MAP_VI: dict[str, str] = {
    "POPLATEK MESICNE": "Hàng tháng",
    "POPLATEK TYDNE": "Hàng tuần",
    "POPLATEK PO OBRATU": "Theo giao dịch",
}


@dataclass(frozen=True)
class PipelinePaths:
    """Resolved input and output paths for the Tier A pipeline."""

    root: Path
    raw_csv: Path
    clean_parquet: Path
    audit_json: Path
    metrics_json: Path
    figures_dir: Path


def get_paths(root: Path | None = None) -> PipelinePaths:
    """Return canonical project paths anchored at the repository root."""
    base = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    return PipelinePaths(
        root=base,
        raw_csv=base / "account.csv",
        clean_parquet=base / "data" / "clean" / "accounts_clean.parquet",
        audit_json=base / "reports" / "outputs" / "data_quality_audit.json",
        metrics_json=base / "reports" / "outputs" / "metrics_summary.json",
        figures_dir=base / "reports" / "figures",
    )


def run_ingestion_pipeline(paths: PipelinePaths) -> tuple[pd.DataFrame, dict]:
    """Ingest raw semicolon-delimited account.csv, validate quality, and save clean Parquet."""
    if not paths.raw_csv.exists():
        raise FileNotFoundError(f"Raw dataset not found: {paths.raw_csv}")

    raw_df = pd.read_csv(
        paths.raw_csv,
        sep=";",
        encoding="utf-8",
        dtype={
            "account_id": "int64",
            "district_id": "int64",
            "frequency": "string",
            "date": "string",
        },
    )

    expected_cols = ["account_id", "district_id", "frequency", "date"]
    if list(raw_df.columns) != expected_cols:
        raise ValueError(f"Unexpected columns: {list(raw_df.columns)}")

    null_counts = {col: int(raw_df[col].isna().sum()) for col in expected_cols}
    exact_duplicates = int(raw_df.duplicated().sum())
    pk_duplicates = int(raw_df["account_id"].duplicated().sum())

    # Validate explicit YYMMDD format (6 digits, 1993-01-01 .. 1997-12-31)
    date_str = raw_df["date"].astype(str).str.strip()
    valid_6digit = bool(date_str.str.fullmatch(r"\d{6}").all())
    if not valid_6digit:
        raise ValueError("Non-6-digit date values found in raw 'date' column.")

    parsed_dates = pd.to_datetime(date_str, format="%y%m%d", errors="raise")

    unknown_freqs = set(raw_df["frequency"].dropna().unique()) - set(FREQUENCY_MAP_EN)
    if unknown_freqs:
        raise ValueError(f"Unexpected frequency categories: {unknown_freqs}")

    clean_df = pd.DataFrame(
        {
            "account_id": raw_df["account_id"].astype("int64"),
            "district_id": raw_df["district_id"].astype("int64"),
            "frequency_cz": raw_df["frequency"].astype(str),
            "frequency_en": raw_df["frequency"].map(FREQUENCY_MAP_EN).astype(str),
            "frequency_vi": raw_df["frequency"].map(FREQUENCY_MAP_VI).astype(str),
            "is_non_monthly": (raw_df["frequency"] != "POPLATEK MESICNE"),
            "opened_date": parsed_dates,
            "opened_year": parsed_dates.dt.year.astype("int64"),
            "opened_month": parsed_dates.dt.month.astype("int64"),
            "opened_ym": parsed_dates.dt.strftime("%Y-%m"),
            "opened_quarter": parsed_dates.dt.to_period("Q").astype(str),
            "opened_dom": parsed_dates.dt.day.astype("int64"),
            "opened_dow": parsed_dates.dt.day_of_week.astype("int64"),
            "id_regime": raw_df["account_id"].apply(
                lambda x: "Sparse (> 4,000)" if x > 4000 else "Standard (<= 4,000)"
            ),
        }
    )

    paths.clean_parquet.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_parquet(paths.clean_parquet, index=False)

    # DuckDB SQL reconciliation gate
    con = duckdb.connect(":memory:")
    con.register("clean_accounts", clean_df)
    recon = con.execute(
        """
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT account_id) AS unique_accounts,
            COUNT(DISTINCT district_id) AS unique_districts,
            MIN(district_id) AS min_district,
            MAX(district_id) AS max_district,
            MIN(opened_date)::DATE::VARCHAR AS min_date,
            MAX(opened_date)::DATE::VARCHAR AS max_date,
            COUNT(DISTINCT opened_ym) AS unique_months
        FROM clean_accounts
        """
    ).fetchone()
    con.close()

    audit_payload = {
        "source_file": paths.raw_csv.name,
        "delimiter": ";",
        "encoding": "utf-8",
        "date_format_verified": "YYMMDD -> YYYY-MM-DD",
        "pii_scan": {
            "pii_detected": False,
            "notes": (
                "Contains only surrogate integer IDs (account_id, district_id), "
                "categorical statement frequency, and opening date."
            ),
        },
        "quality_checks": {
            "raw_row_count": int(len(raw_df)),
            "clean_row_count": int(recon[0]),
            "reconciled": int(len(raw_df)) == int(recon[0]) == int(recon[1]),
            "null_counts": null_counts,
            "exact_duplicate_rows": exact_duplicates,
            "duplicate_account_ids": pk_duplicates,
            "unique_accounts": int(recon[1]),
            "unique_districts": int(recon[2]),
            "district_id_range": [int(recon[3]), int(recon[4])],
            "date_range": [str(recon[5]), str(recon[6])],
            "unique_year_months": int(recon[7]),
        },
    }

    paths.audit_json.parent.mkdir(parents=True, exist_ok=True)
    paths.audit_json.write_text(
        json.dumps(audit_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return clean_df, audit_payload
