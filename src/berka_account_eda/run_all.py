"""End-to-end Tier A pipeline runner for The Berka Account EDA.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

from berka_account_eda.analysis import run_statistical_analysis
from berka_account_eda.charts import generate_all_charts
from berka_account_eda.pipeline import get_paths, run_ingestion_pipeline


def main() -> None:
    """Run ingestion, statistical diagnostics, and chart generation."""
    paths = get_paths()
    clean_df, audit = run_ingestion_pipeline(paths)
    metrics = run_statistical_analysis(clean_df, paths.metrics_json)
    chart_paths = generate_all_charts(clean_df, metrics, paths.figures_dir)

    print(f"Reconciled rows: {audit['quality_checks']['clean_row_count']:,}")
    print(f"Audit JSON: {paths.audit_json}")
    print(f"Metrics JSON: {paths.metrics_json}")
    print("Generated charts:", [p.name for p in chart_paths])


if __name__ == "__main__":
    main()
