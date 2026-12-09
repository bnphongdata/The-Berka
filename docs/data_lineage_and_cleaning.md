# Data Lineage, Cleaning & Quality Audit Log

Author: **Bùi Nhất Phong** (`bnphongdata`)

## 1. Source Ingestion Specification

| Attribute | Verified Value |
|---|---|
| Raw Input File | `account.csv` (155,356 bytes) |
| Encoding & Delimiter | `UTF-8`, semicolon (`;`), double-quoted strings |
| Date Format Verification | Explicit 6-digit `YYMMDD` (`%y%m%d` → `YYYY-MM-DD`), spanning `1993-01-01` to `1997-12-29` (60 full months) |
| PII Scan | **None detected** — contains only surrogate integer keys (`account_id`, `district_id`), categorical statement frequency, and opening date |

## 2. Cleaning & Enrichment Rules (`src/berka_account_eda/pipeline.py`)

1. **Strict Type Casting**: Cast `account_id` and `district_id` to `int64`; strip whitespace on `date` and validate regex `^\d{6}$`.
2. **Date Standardization**: Parse `YYMMDD` via `pd.to_datetime(..., format="%y%m%d", errors="raise")` to eliminate `DD/MM` vs `MM/DD` ambiguity. Derive `opened_year`, `opened_month`, `opened_ym`, `opened_quarter`, `opened_dom` (day of month), and `opened_dow` (day of week).
3. **Categorical Mapping (Czech → English / Vietnamese)**:
   - `POPLATEK MESICNE` → `Monthly` / `Hàng tháng`
   - `POPLATEK TYDNE` → `Weekly` / `Hàng tuần`
   - `POPLATEK PO OBRATU` → `Per-Transaction` / `Theo giao dịch`
4. **Structural Feature (`id_regime`)**: Flag `account_id <= 4000` (`Standard (<= 4,000)`) vs `account_id > 4000` (`Sparse (> 4,000)`) based on the observed 10× drop in ID-space fill density above `4,000`.

## 3. Row & Key Reconciliation Gate (DuckDB SQL)

| Check | Raw (`account.csv`) | Clean (`accounts_clean.parquet`) | Status |
|---|---:|---:|---|
| Total Rows | 4,500 | 4,500 | Pass (`100%`) |
| Distinct `account_id` | 4,500 | 4,500 | Pass (`0` duplicates) |
| Null Values (all 4 columns) | 0 | 0 | Pass |
| Distinct `district_id` | 77 (`1–77` contiguous) | 77 (`1–77` contiguous) | Pass |
| Frequency Sum (`Monthly + Weekly + Per-Tx`) | 4,500 | `4,167 + 240 + 93 = 4,500` | Pass |
