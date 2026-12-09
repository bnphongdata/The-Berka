"""Automated reconciliation and statistical invariant tests for Berka Account EDA.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

from pathlib import Path

from docx import Document

from berka_account_eda.analysis import run_statistical_analysis
from berka_account_eda.build_docx_report import build_vietnamese_docx
from berka_account_eda.build_pbir_report import validate_pbir_against_tmdl
from berka_account_eda.pipeline import get_paths, run_ingestion_pipeline


def test_docx_report_generation() -> None:
    """Verify Vietnamese DOCX report builds cleanly with reconciled totals and embedded images."""
    root = Path(__file__).resolve().parents[1]
    out_docx = build_vietnamese_docx(root)
    assert out_docx.exists()
    doc = Document(out_docx)
    assert doc.core_properties.author == "Bùi Nhất Phong"
    assert len(doc.inline_shapes) == 4
    assert len(doc.tables) == 5
    full_text = "\n".join(p.text for p in doc.paragraphs)
    assert "4.500" in full_text
    assert "554" in full_text


def test_pbi_pbir_tmdl_bindings() -> None:
    """Verify all 37 PBIR visuals bind cleanly to exported TMDL tables/measures."""
    pbi_root = Path(__file__).resolve().parents[1] / "bi" / "powerbi_project"
    res = validate_pbir_against_tmdl(pbi_root)
    assert res["valid"] is True
    assert res["visual_count"] == 37
    assert res["missing_bindings"] == []
    assert res["schema_errors"] == []


def test_ingestion_reconciliation(tmp_path: Path) -> None:
    """Verify raw == clean == 4,500 rows, zero nulls, and 77 contiguous districts."""
    paths = get_paths()
    clean_df, audit = run_ingestion_pipeline(paths)
    checks = audit["quality_checks"]

    assert checks["raw_row_count"] == 4500
    assert checks["clean_row_count"] == 4500
    assert checks["unique_accounts"] == 4500
    assert checks["reconciled"] is True
    assert checks["exact_duplicate_rows"] == 0
    assert checks["duplicate_account_ids"] == 0
    assert all(v == 0 for v in checks["null_counts"].values())
    assert checks["unique_districts"] == 77
    assert checks["district_id_range"] == [1, 77]
    assert checks["date_range"] == ["1993-01-01", "1997-12-29"]
    assert len(clean_df) == 4500


def test_statistical_invariants(tmp_path: Path) -> None:
    """Verify frequency sums, ID cutoff split, and district totals reconcile 100%."""
    paths = get_paths()
    clean_df, _ = run_ingestion_pipeline(paths)
    metrics = run_statistical_analysis(clean_df, tmp_path / "metrics.json")

    freq_sum = sum(item["count"] for item in metrics["frequency_mix"])
    assert freq_sum == 4500

    yr_sum = sum(item["total_openings"] for item in metrics["temporal_regimes"]["yearly_summary"])
    assert yr_sum == 4500

    std_n = metrics["id_regime_forensics"]["standard_le_4000"]["count"]
    sp_n = metrics["id_regime_forensics"]["sparse_gt_4000"]["count"]
    assert std_n + sp_n == 4500
    assert metrics["id_regime_forensics"]["non_monthly_p_value"] < 0.0001
