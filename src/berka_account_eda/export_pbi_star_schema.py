"""Export Kimball Gold Star Schema CSVs for Power BI (.pbip + TMDL + PBIR).

Author: Bùi Nhất Phong
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from berka_account_eda.pipeline import get_paths, run_ingestion_pipeline

DOW_VI = {
    0: "Thứ 2",
    1: "Thứ 3",
    2: "Thứ 4",
    3: "Thứ 5",
    4: "Thứ 6",
    5: "Thứ 7",
    6: "CN",
}

FREQ_SK_MAP = {
    "POPLATEK MESICNE": 1,
    "POPLATEK TYDNE": 2,
    "POPLATEK PO OBRATU": 3,
}


def build_pbi_gold_csvs(out_dir: Path) -> dict[str, int]:
    """Generate dim_date, dim_district, dim_frequency, dim_id_regime, and fact_account."""
    paths = get_paths()
    clean_df, _ = run_ingestion_pipeline(paths)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. dim_date (contiguous daily spine 1993-01-01 .. 1997-12-31)
    dates = pd.date_range("1993-01-01", "1997-12-31", freq="D")
    dim_date = pd.DataFrame(
        {
            "date_sk": dates.strftime("%Y%m%d").astype("int64"),
            "full_date": dates.strftime("%Y-%m-%d"),
            "nam": dates.year.astype("int64"),
            "quy": "Q" + dates.quarter.astype(str),
            "thang_so": dates.month.astype("int64"),
            "thang_nam": dates.strftime("%Y-%m"),
            "thang_nhan": dates.strftime("%m/%y"),
            "ngay_trong_thang": dates.day.astype("int64"),
            "thu_so": (dates.day_of_week + 1).astype("int64"),
            "thu_vi": [DOW_VI[d] for d in dates.day_of_week],
            "cuoi_tuan": ["Cuối tuần" if d >= 5 else "Ngày thường" for d in dates.day_of_week],
        }
    )
    dim_date.to_csv(out_dir / "dim_date.csv", index=False, encoding="utf-8")

    # 2. dim_district (77 districts + sk=-1 Unknown row)
    dist_counts = clean_df["district_id"].value_counts()
    mad_top_other = {70, 74, 54, 64, 72, 68}
    dist_rows = [
        {
            "district_sk": -1,
            "district_id": -1,
            "ten_quan_vi": "Không xác định",
            "nhom_mad_vi": "Không xác định",
            "tong_tk_quan": 0,
        }
    ]
    for did in range(1, 78):
        if did == 1:
            grp = "Quận 1 (Đầu tàu)"
        elif did in mad_top_other:
            grp = "Ngoại lai MAD (Top 2–7)"
        else:
            grp = "Nhóm phổ thông (70 quận)"
        dist_rows.append(
            {
                "district_sk": did,
                "district_id": did,
                "ten_quan_vi": f"Quận {did:02d}",
                "nhom_mad_vi": grp,
                "tong_tk_quan": int(dist_counts.get(did, 0)),
            }
        )
    dim_district = pd.DataFrame(dist_rows)
    dim_district.to_csv(out_dir / "dim_district.csv", index=False, encoding="utf-8")

    # 3. dim_frequency
    dim_frequency = pd.DataFrame(
        [
            {
                "frequency_sk": -1,
                "frequency_cz": "UNKNOWN",
                "ky_sao_ke_vi": "Không xác định",
                "nhom_chu_ky_vi": "Không xác định",
                "thu_tu_sap_xep": 99,
            },
            {
                "frequency_sk": 1,
                "frequency_cz": "POPLATEK MESICNE",
                "ky_sao_ke_vi": "Hàng tháng",
                "nhom_chu_ky_vi": "Hàng tháng",
                "thu_tu_sap_xep": 1,
            },
            {
                "frequency_sk": 2,
                "frequency_cz": "POPLATEK TYDNE",
                "ky_sao_ke_vi": "Hàng tuần",
                "nhom_chu_ky_vi": "Ngoài tháng",
                "thu_tu_sap_xep": 2,
            },
            {
                "frequency_sk": 3,
                "frequency_cz": "POPLATEK PO OBRATU",
                "ky_sao_ke_vi": "Theo giao dịch",
                "nhom_chu_ky_vi": "Ngoài tháng",
                "thu_tu_sap_xep": 3,
            },
        ]
    )
    dim_frequency.to_csv(out_dir / "dim_frequency.csv", index=False, encoding="utf-8")

    # 4. dim_id_regime
    dim_id_regime = pd.DataFrame(
        [
            {
                "id_regime_sk": -1,
                "nhom_id_vi": "Không xác định",
                "mo_ta_mat_do_vi": "Không xác định",
                "thu_tu_sap_xep": 99,
            },
            {
                "id_regime_sk": 1,
                "nhom_id_vi": "ID <= 4.000",
                "mo_ta_mat_do_vi": "Mật độ dày (95,1%)",
                "thu_tu_sap_xep": 1,
            },
            {
                "id_regime_sk": 2,
                "nhom_id_vi": "ID > 4.000",
                "mo_ta_mat_do_vi": "Mật độ thưa (9,4%)",
                "thu_tu_sap_xep": 2,
            },
        ]
    )
    dim_id_regime.to_csv(out_dir / "dim_id_regime.csv", index=False, encoding="utf-8")

    # 5. fact_account
    bucket_idx = ((clean_df["account_id"] - 1) // 500) + 1
    bucket_label = ((bucket_idx - 1) * 500 + 1).astype(str) + "–" + (bucket_idx * 500).astype(str)
    fact_account = pd.DataFrame(
        {
            "account_id": clean_df["account_id"].astype("int64"),
            "date_sk": clean_df["opened_date"].dt.strftime("%Y%m%d").astype("int64"),
            "opened_date": clean_df["opened_date"].dt.strftime("%Y-%m-%d"),
            "district_sk": clean_df["district_id"].astype("int64"),
            "frequency_sk": clean_df["frequency_cz"].map(FREQ_SK_MAP).fillna(-1).astype("int64"),
            "id_regime_sk": clean_df["account_id"]
            .apply(lambda x: 2 if x > 4000 else 1)
            .astype("int64"),
            "id_bucket_500": bucket_label,
            "id_bucket_sort": bucket_idx.astype("int64"),
            "is_non_monthly": clean_df["is_non_monthly"].astype("int64"),
            "is_id_gt_4000": (clean_df["account_id"] > 4000).astype("int64"),
            "is_district_1": (clean_df["district_id"] == 1).astype("int64"),
        }
    )
    fact_account.to_csv(out_dir / "fact_account.csv", index=False, encoding="utf-8")

    return {
        "dim_date": len(dim_date),
        "dim_district": len(dim_district),
        "dim_frequency": len(dim_frequency),
        "dim_id_regime": len(dim_id_regime),
        "fact_account": len(fact_account),
    }


if __name__ == "__main__":
    pbi_data = Path(__file__).resolve().parents[2] / "bi" / "powerbi_project" / "data"
    counts = build_pbi_gold_csvs(pbi_data)
    print("Exported Power BI Gold Star Schema CSVs:", counts)
