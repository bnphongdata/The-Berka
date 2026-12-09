# The Berka Account Registry — Exploratory Data Analysis & Forensics (Python, DuckDB & SciPy)

![Python](https://img.shields.io/badge/Python-3.12%2B-1B365D?logo=python&logoColor=white)
![Engine](https://img.shields.io/badge/Engine-DuckDB%20%2B%20Pandas%20%2B%20SciPy-0072B2)
![QA](https://img.shields.io/badge/QA-Pytest%20%2B%20Ruff-009E73)
![License](https://img.shields.io/badge/License-MIT-64748B)
![Author](https://img.shields.io/badge/Author-B%C3%B9i%20Nh%E1%BA%A5t%20Phong-D55E00)

> **TL;DR:** End-to-end Tier A exploratory engineering, statistical diagnostics, and data forensics on the Czech Bank ("Berka") account registry (`account.csv`, `n = 4,500` accounts across `77` districts, `1993-01-01` to `1997-12-29`). Uncovers three abrupt Jan-1 acquisition regime shifts, extreme District 1 concentration (`11.5×` the national median), a hidden `account_id = 4,000` structural cutoff (`2.66×` higher non-monthly statement adoption), and synthetic calendar folding on day 8. Authored by **Bùi Nhất Phong** (`bnphongdata`).

## Table of Contents

- [Executive Summary & Key Metrics](#executive-summary--key-metrics)
- [Pipeline Architecture & Stack](#pipeline-architecture--stack)
- [Data Quality & Lineage Summary](#data-quality--lineage-summary)
- [Key Analytical Findings](#key-analytical-findings)
- [Visual Analytics Gallery](#visual-analytics-gallery)
- [Deliverables & Reports](#deliverables--reports)
- [Repository Structure](#repository-structure)
- [Quickstart & Reproduction](#quickstart--reproduction)
- [Citation, Author & License](#citation-author--license)

---

## Executive Summary & Key Metrics

| Metric / Segment | Verified Value | Statistical / Business Context |
|---|---:|---|
| Total Accounts (`account_id`) | **4,500** | 100% reconciled against raw CSV; `0` nulls, `0` duplicates |
| Geographic Coverage (`district_id`) | **77** | Contiguous IDs `1–77`; District 1 holds **554** (`12.31%`) |
| Date Span | **1993-01-01 – 1997-12-29** | 60 full calendar months (`YYMMDD` verified) |
| Monthly Statements (`POPLATEK MESICNE`) | **4,167 (92.60%)** | Wilson 95% CI: `91.80% – 93.33%` |
| Weekly Statements (`POPLATEK TYDNE`) | **240 (5.33%)** | Wilson 95% CI: `4.71% – 6.03%` |
| Per-Transaction (`POPLATEK PO OBRATU`) | **93 (2.07%)** | Wilson 95% CI: `1.69% – 2.53%` |
| District Median (IQR) | **48 (42–53)** | Mean `58.44`, Skewness `7.43`, Gini `0.2431`, 7 MAD outliers |
| ID Regime Cutoff (`account_id > 4,000`) | **697 (15.49%)** | **15.64%** non-monthly vs **5.89%** for `<= 4,000` (`2.66×` RR, `p = 1.59e-19`) |

---

## Pipeline Architecture & Stack

```mermaid
flowchart LR
    A["Raw CSV<br/>account.csv (4,500 rows, ';')"] --> B["Ingestion & Validation<br/>pipeline.py (YYMMDD + DuckDB SQL)"]
    B --> C["Clean Parquet<br/>data/clean/accounts_clean.parquet"]
    B --> D["Quality Audit<br/>data_quality_audit.json"]
    C --> E["Statistical & Forensic Engine<br/>analysis.py (SciPy + Statsmodels)"]
    E --> F["200-DPI Visuals, DOCX & BI<br/>figures/*.png + Bao_Cao.docx + TheBerka.pbip"]
```

| Layer | Tooling | Why Chosen (Tier A Right-Sizing) |
|---|---|---|
| Ingestion & SQL Audit | `pandas` + `duckdb` + `pyarrow` | Fast single-file parsing (`;`, `YYMMDD`) with SQL row/key reconciliation |
| Statistical Rigor | `scipy` + `statsmodels` + `numpy` | Robust estimators (MAD, Gini, Wilson CI), Kruskal-Wallis, Cliff's Delta, STL |
| Visual Storytelling | `matplotlib` (200 DPI) | Action-titled, Okabe-Ito colorblind-safe charts inspected visually |
| Engineering QA | `uv` + `pytest` + `ruff` | Reproducible environment, automated invariant checks, clean linting |

---

## Data Quality & Lineage Summary

- **PII Scan:** Zero PII detected (`account_id` and `district_id` are surrogate integers).
- **Reconciliation:** Raw `4,500` rows == Clean `4,500` rows == `4,500` unique `account_id`s across `77` districts (`0` nulls, `0` duplicates).
- **Full Log:** See [docs/data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md) and [reports/outputs/data_quality_audit.json](reports/outputs/data_quality_audit.json).

---

## Key Analytical Findings

1. **Three Sharp Jan-1 Acquisition Regime Shifts:** Annual openings fell **-61.46%** in 1994 (`1,139` → `439`), surged **+106.20%** in 1996 (`661` → `1,363`), and pulled back **-34.12%** in 1997 (`898`). Each regime jump exhibits zero monthly overlap (`Cliff's Delta = ±1.0`, `p < 4e-5`), while within-year calendar seasonality is absent (`Kruskal-Wallis p = 1.00`).
2. **Extreme District 1 Skew (`11.5×` Median):** District 1 accounts for **554** accounts (`12.31%`), followed by MAD outliers Districts `70` (`152`), `74` (`135`), and `54` (`128`). Together the top 4 districts hold **21.53%** of accounts while the remaining 70 districts cluster tightly (`32–65`).
3. **Hidden `account_id = 4,000` Structural Cutoff:** IDs `1–4,000` have **95.08%** fill density (`3,803` accounts) vs **9.44%** (`697` accounts) for IDs `4,001–11,382`. Sparse IDs (`> 4,000`) adopt non-monthly statements at **15.64%** (`109/697`) vs **5.89%** (`224/3,803`) for standard IDs (`+9.75 pp`, `2.66×` Relative Risk, `z = 9.04`, `p = 1.59e-19`).
4. **Synthetic Calendar Forensics:** Day `31` (`0` rows), Feb `29` (`0` rows), and 30-day-month Day `30`s are completely absent, while **Day 8 spikes to `302` accounts** (`MAD Z = 8.77` vs `146.0` median). Day-of-week counts are uniform across Mon–Sun (`χ² = 3.31`, `p = 0.7688`), including Saturday (`636`) and Sunday (`652`).
5. **Method-Fit Discipline:** Kitagawa Mix-Shift is explicitly skipped because statement-frequency composition is invariant across years (`p = 0.9072`) and District 1 vs Rest (`p = 0.3262`). RFM/CLV/Survival are skipped because only the static account table is present.

---

## Visual Analytics Gallery

| Acquisition Regimes (1993–1997) | District Concentration & Lorenz Curve |
|---|---|
| ![60-month account openings line chart showing sharp Jan-1 regime drops in 1994 and 1997 and surge in 1996](reports/figures/01_monthly_acquisition_regimes.png) | ![Horizontal bar chart of top 12 districts highlighting District 1 outlier and Lorenz concentration curve](reports/figures/02_district_concentration_pareto.png) |
| **Account ID = 4,000 Structural Cutoff** | **Calendar & Date-Generation Forensics** |
| ![Histogram of account_id density dropping at 4000 paired with 2.66x higher non-monthly statement rate](reports/figures/03_id_regime_frequency_gap.png) | ![Day-of-month bar chart showing Day 8 spike and missing Day 31 alongside uniform Mon-Sun openings](reports/figures/04_calendar_forensics_dom_dow.png) |

---

## Deliverables & Reports

- **Power BI Bento Dashboard (Vietnamese `.pbip`):** [bi/powerbi_project/TheBerka.pbip](bi/powerbi_project/TheBerka.pbip)
- **Vietnamese Executive Report (DOCX):** [reports/Bao_Cao_Phan_Tich_The_Berka.docx](reports/Bao_Cao_Phan_Tich_The_Berka.docx)
- **Data Lineage & Cleaning Log:** [docs/data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md)
- **Machine-Readable Audit & Metrics:** [reports/outputs/data_quality_audit.json](reports/outputs/data_quality_audit.json) | [reports/outputs/metrics_summary.json](reports/outputs/metrics_summary.json)

---

## Repository Structure

```text
The Berka/
├── account.csv                                   # Immutable raw input (4,500 rows)
├── pyproject.toml                                # uv project & Ruff/Pytest config
├── LICENSE                                       # MIT License (Bùi Nhất Phong)
├── bi/powerbi_project/
│   ├── TheBerka.pbip                             # Power BI Project entry point
│   ├── TheBerka.SemanticModel/                   # TMDL Star Schema + 23 DAX measures
│   ├── TheBerka.Report/                          # 3-page Vietnamese Bento PBIR report
│   └── data/                                     # Gold Star Schema CSVs
├── docs/
│   └── data_lineage_and_cleaning.md              # Cleaning rules & DuckDB reconciliation
├── reports/
│   ├── Bao_Cao_Phan_Tich_The_Berka.docx          # Vietnamese executive DOCX report
│   ├── figures/                                  # 4 publication-grade 200-DPI PNGs
│   └── outputs/                                  # JSON audit & statistical metrics
├── src/berka_account_eda/
│   ├── __init__.py
│   ├── pipeline.py                               # Stage 1 ingestion & Parquet export
│   ├── stats_helpers.py                          # Robust estimators, Wilson CI, Gini
│   ├── analysis.py                               # Targeted statistical & forensic suite
│   ├── charts.py                                 # 200-DPI Matplotlib visualization suite
│   ├── export_pbi_star_schema.py                 # Gold Star Schema CSV exporter
│   ├── build_pbir_report.py                      # PBIR Bento generator & TMDL validator
│   ├── build_docx_report.py                      # Vietnamese DOCX executive report builder
│   └── run_all.py                                # End-to-end CLI entrypoint
└── tests/
    └── test_pipeline.py                          # Automated reconciliation & invariant tests
```

---

## Quickstart & Reproduction

```powershell
# 1. Install dependencies into .venv
uv sync

# 2. Run full ingestion, statistical analysis, and chart generation
uv run python -m berka_account_eda.run_all

# 3. Verify automated tests & code quality
uv run pytest -v
uv run ruff check .
```

---

## Citation, Author & License

- **Author:** **Bùi Nhất Phong** (`@bnphongdata`)
- **Dataset:** PKDD'99 Discovery Challenge — Czech Bank Financial Dataset ("The Berka Dataset", `account.csv`, P. Berka, University of Economics, Prague).
- **License:** [MIT License](LICENSE)
