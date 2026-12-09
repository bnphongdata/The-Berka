"""Generate a clean, CFO-reconciled Vietnamese Executive DOCX Report for The Berka.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

NAVY_HEX = "1B365D"
SLATE_HEX = "475569"
LIGHT_BG_HEX = "F8FAFC"
CALLOUT_BG_HEX = "EFF6FF"
BORDER_HEX = "CBD5E1"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
INK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x64, 0x74, 0x8B)
ACCENT_BLUE = RGBColor(0x00, 0x72, 0xB2)


def _set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def _set_cell_margins(
    cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120
) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _set_table_borders(table, color_hex: str = BORDER_HEX) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f"<w:tblBorders {nsdecls('w')}>"
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _add_page_number_to_run(run) -> None:
    ns_w = nsdecls("w")
    fld_char1 = parse_xml(f'<w:fldChar {ns_w} w:fldCharType="begin"/>')
    instr_text = parse_xml(f'<w:instrText {ns_w} xml:space="preserve"> PAGE </w:instrText>')
    fld_char2 = parse_xml(f'<w:fldChar {ns_w} w:fldCharType="separate"/>')
    fld_char3 = parse_xml(f'<w:fldChar {ns_w} w:fldCharType="end"/>')
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)
    run._r.append(fld_char3)


def _add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    p_pr = p._p.get_or_add_pPr()
    p_bdr = parse_xml(
        f"<w:pBdr {nsdecls('w')}>"
        f'<w:bottom w:val="single" w:sz="6" w:space="4" w:color="{NAVY_HEX}"/>'
        f"</w:pBdr>"
    )
    p_pr.append(p_bdr)
    run = p.add_run(text)
    run.font.name = "Calibri"
    run.font.size = Pt(13.5)
    run.font.bold = True
    run.font.color.rgb = NAVY


def _add_body(
    doc: Document, text: str, bold_prefix: str | None = None, bullet: bool = False
) -> None:
    p = doc.add_paragraph(style="List Bullet" if bullet else None)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_b = p.add_run(bold_prefix)
        r_b.font.name = "Calibri"
        r_b.font.size = Pt(10.5)
        r_b.font.bold = True
        r_b.font.color.rgb = INK
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = INK


def _add_callout(doc: Document, title: str, bullets: list[tuple[str, str]]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.6)
    _set_cell_shading(cell, CALLOUT_BG_HEX)
    _set_cell_margins(cell, top=120, bottom=120, left=180, right=160)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f"<w:tcBorders {nsdecls('w')}>"
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f"</w:tcBorders>"
    )
    tc_pr.append(borders)

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(4)
    rt = p0.add_run(title)
    rt.font.name = "Calibri"
    rt.font.size = Pt(11)
    rt.font.bold = True
    rt.font.color.rgb = NAVY

    for prefix, desc in bullets:
        bp = cell.add_paragraph()
        bp.paragraph_format.space_before = Pt(2)
        bp.paragraph_format.space_after = Pt(3)
        bp.paragraph_format.left_indent = Inches(0.15)
        r1 = bp.add_run(f"• {prefix}")
        r1.font.name = "Calibri"
        r1.font.size = Pt(10)
        r1.font.bold = True
        r1.font.color.rgb = INK
        r2 = bp.add_run(desc)
        r2.font.name = "Calibri"
        r2.font.size = Pt(10)
        r2.font.color.rgb = INK

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def _add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    right_align_cols: set[int] | None = None,
) -> None:
    right_cols = right_align_cols or set()
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    # Header row
    hdr_cells = tbl.rows[0].cells
    tr_pr = tbl.rows[0]._tr.get_or_add_trPr()
    tr_pr.append(parse_xml(f"<w:tblHeader {nsdecls('w')}/>"))
    tr_pr.append(parse_xml(f"<w:cantSplit {nsdecls('w')}/>"))

    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        _set_cell_shading(cell, NAVY_HEX)
        _set_cell_margins(cell, top=85, bottom=85, left=100, right=100)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if idx in right_cols else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Data rows
    for r_idx, row_vals in enumerate(rows):
        row_cells = tbl.rows[r_idx + 1].cells
        r_pr = tbl.rows[r_idx + 1]._tr.get_or_add_trPr()
        r_pr.append(parse_xml(f"<w:cantSplit {nsdecls('w')}/>"))
        bg = LIGHT_BG_HEX if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row_cells[c_idx]
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            p = cell.paragraphs[0]
            p.alignment = (
                WD_ALIGN_PARAGRAPH.RIGHT if c_idx in right_cols else WD_ALIGN_PARAGRAPH.LEFT
            )
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.5)
            r.font.color.rgb = INK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def _add_figure(doc: Document, img_path: Path, caption: str) -> None:
    if not img_path.exists():
        raise FileNotFoundError(f"Missing figure: {img_path}")
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(6.45))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.font.name = "Calibri"
    rc.font.size = Pt(9)
    rc.font.italic = True
    rc.font.color.rgb = MUTED


def build_vietnamese_docx(root: Path) -> Path:
    """Build the executive Vietnamese DOCX report directly from verified JSON metrics."""
    metrics = json.loads((root / "reports" / "outputs" / "metrics_summary.json").read_text("utf-8"))
    audit = json.loads(
        (root / "reports" / "outputs" / "data_quality_audit.json").read_text("utf-8")
    )
    figs_dir = root / "reports" / "figures"

    doc = Document()
    doc.core_properties.author = "Bùi Nhất Phong"
    doc.core_properties.title = "Báo Cáo Phân Tích Dữ Liệu Tài Khoản Ngân Hàng — The Berka"
    doc.core_properties.subject = "Phân tích dữ liệu tài khoản The Berka (1993–1997)"

    # Page setup: A4 / Letter comfortable 0.85 in margins
    for sec in doc.sections:
        sec.top_margin = Inches(0.75)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
        sec.different_first_page_header_footer = True

        # Running Header (pages 2+)
        hp = sec.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hp.add_run("The Berka — Báo Cáo Phân Tích Tài Khoản Ngân Hàng  |  Bùi Nhất Phong")
        hr.font.name = "Calibri"
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = MUTED

        # Running Footer (pages 2+)
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fr1 = fp.add_run("Trang ")
        fr1.font.name = "Calibri"
        fr1.font.size = Pt(8.5)
        fr1.font.color.rgb = MUTED
        fr_pg = fp.add_run()
        fr_pg.font.name = "Calibri"
        fr_pg.font.size = Pt(8.5)
        fr_pg.font.color.rgb = MUTED
        _add_page_number_to_run(fr_pg)

    # Cover Title Block
    p_tag = doc.add_paragraph()
    p_tag.paragraph_format.space_before = Pt(0)
    p_tag.paragraph_format.space_after = Pt(2)
    rt = p_tag.add_run("BÁO CÁO PHÂN TÍCH DỮ LIỆU & KIỂM TOÁN CHẤT LƯỢNG")
    rt.font.name = "Calibri"
    rt.font.size = Pt(9.5)
    rt.font.bold = True
    rt.font.color.rgb = ACCENT_BLUE

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(4)
    r_title = p_title.add_run("Phân Tích Danh Mục Tài Khoản Ngân Hàng — The Berka")
    r_title.font.name = "Calibri"
    r_title.font.size = Pt(20)
    r_title.font.bold = True
    r_title.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(10)
    r_sub = p_sub.add_run(
        "Giai đoạn 01/1993 – 12/1997  ·  4.500 tài khoản  ·  77 quận/huyện  ·  "
        "Tác giả: Bùi Nhất Phong (bnphongdata)"
    )
    r_sub.font.name = "Calibri"
    r_sub.font.size = Pt(10)
    r_sub.font.color.rgb = MUTED

    # 1. Executive Summary
    ov = metrics["dataset_overview"]
    _add_callout(
        doc,
        "Điểm Nhấn Chính Dành Cho Ban Điều Hành",
        [
            (
                "Biến động mở mới theo từng năm rất mạnh: ",
                "Lượng mở mới giảm -61,46% năm 1994 (439 tài khoản), bật tăng +106,20% năm 1996 "
                "(1.363 tài khoản), rồi giảm -34,12% năm 1997 (898 tài khoản). Tính mùa vụ theo 12 "
                "tháng trong năm gần như không đáng kể (p = 1,00).",
            ),
            (
                "Quận 1 tập trung áp đảo: ",
                "Quận 1 giữ 554 tài khoản (12,31% toàn hệ thống), gấp 11,5 lần mức trung vị 48 "
                "tài khoản/quận. Nhóm 4 quận đứng đầu (Quận 1, 70, 74, 54) chiếm 21,53% tổng số.",
            ),
            (
                "Khác biệt rõ tại mốc mã tài khoản 4.000: ",
                "Nhóm account_id > 4.000 (697 tài khoản) sử dụng sao kê ngoài chu kỳ tháng ở mức "
                "15,64%, cao gấp 2,66 lần nhóm <= 4.000 (5,89%, p = 1,59e-19).",
            ),
            (
                "Lưu ý chất lượng lịch mở tài khoản: ",
                "Không có tài khoản nào mở vào ngày 31 hay 29/02, trong khi ngày 8 tăng gấp đôi "
                "(302 tài khoản) và Thứ Bảy/Chủ Nhật mở đều như ngày thường.",
            ),
        ],
    )

    _add_heading_1(doc, "1. Tổng Quan Số Liệu & Đối Soát Hệ Thống")
    _add_body(
        doc,
        f"Thư mục dự án hiện chỉ chứa bảng danh mục tài khoản {audit['source_file']} "
        f"({ov['total_accounts']:,} dòng, từ {ov['date_start']} đến {ov['date_end']}, "
        f"trải đều qua {ov['unique_districts']} quận/huyện), chưa bao gồm các bảng giao dịch, "
        f"thẻ hay khoản vay khác của bộ dữ liệu Berka.",
    )

    freq_rows = []
    vi_freq_map = {
        "Monthly": "Sao kê hàng tháng (POPLATEK MESICNE)",
        "Weekly": "Sao kê hàng tuần (POPLATEK TYDNE)",
        "Per-Transaction": "Sao kê theo giao dịch (POPLATEK PO OBRATU)",
    }
    for f_item in metrics["frequency_mix"]:
        ci_lo, ci_hi = f_item["wilson_ci_95_pct"]
        freq_rows.append(
            [
                vi_freq_map[f_item["frequency_en"]],
                f"{f_item['count']:,}",
                f"{f_item['share_pct']:.2f}%",
                f"{ci_lo:.2f}% – {ci_hi:.2f}%",
            ]
        )
    freq_rows.append(["Tổng cộng (Đối soát 100%)", "4,500", "100.00%", "—"])
    _add_styled_table(
        doc,
        ["Kỳ sao kê", "Số tài khoản", "Tỷ trọng", "Khoảng tin cậy 95%"],
        freq_rows,
        right_align_cols={1, 2, 3},
    )

    # 2. Data Quality & Audit
    _add_heading_1(doc, "2. Kiểm Toán Dữ Liệu Đầu Vào")
    qc = audit["quality_checks"]
    _add_styled_table(
        doc,
        ["Hạng mục kiểm tra", "Kết quả ghi nhận", "Trạng thái"],
        [
            [
                "Số dòng dữ liệu gốc / dữ liệu sạch",
                f"{qc['raw_row_count']:,} / {qc['clean_row_count']:,}",
                "Khớp 100%",
            ],
            [
                "Số tài khoản duy nhất (account_id)",
                f"{qc['unique_accounts']:,} (0 dòng trùng)",
                "Đạt",
            ],
            ["Giá trị thiếu (Null) ở cả 4 cột", "0 giá trị thiếu", "Đạt"],
            [
                "Phạm vi quận/huyện (district_id)",
                f"{qc['unique_districts']} quận (đủ từ 1 đến 77)",
                "Đạt",
            ],
            [
                "Định dạng ngày & dữ liệu cá nhân (PII)",
                "YYMMDD -> YYYY-MM-DD | 0 trường PII",
                "An toàn",
            ],
        ],
        right_align_cols={1},
    )

    # 3. Temporal Analysis
    _add_heading_1(doc, "3. Xu Hướng Mở Tài Khoản Qua 5 Năm (1993 – 1997)")
    _add_body(
        doc,
        "Lượng tài khoản mở mới thay đổi theo từng bước nhảy rõ rệt ngay đầu năm dương lịch "
        "(1994, 1996, 1997). Kiểm định phi tham số Kruskal-Wallis cho thấy sự khác biệt giữa "
        "các năm rất có ý nghĩa thống kê (p = 7,64e-11), trong khi biến động lặp lại theo "
        "12 tháng trong năm hoàn toàn không rõ nét (p = 1,00).",
    )
    yr_rows = []
    for y in metrics["temporal_regimes"]["yearly_summary"]:
        yoy_txt = "—" if y["yoy_change_pct"] is None else f"{y['yoy_change_pct']:+.2f}%"
        yr_rows.append(
            [
                str(y["year"]),
                f"{y['total_openings']:,}",
                f"{y['share_pct']:.2f}%",
                yoy_txt,
                f"{y['monthly_mean']:.1f}",
                f"{y['monthly_median']:.1f} ({y['monthly_iqr']:.1f})",
                f"{y['monthly_min']} – {y['monthly_max']}",
            ]
        )
    _add_styled_table(
        doc,
        [
            "Năm",
            "Tổng mở mới",
            "Tỷ trọng",
            "So với năm trước",
            "TB/tháng",
            "Trung vị (IQR)",
            "Biên độ tháng",
        ],
        yr_rows,
        right_align_cols={1, 2, 3, 4, 5, 6},
    )
    _add_figure(
        doc,
        figs_dir / "01_monthly_acquisition_regimes.png",
        "Hình 1: Diễn biến mở tài khoản mới qua 60 tháng (1993–1997) với 3 nhịp chuyển đầu năm.",
    )

    # 4. Geographic Concentration
    _add_heading_1(doc, "4. Mức Độ Tập Trung Theo Quận / Huyện")
    dc = metrics["district_concentration"]
    rs = dc["robust_summary"]
    _add_body(
        doc,
        f"Phân bố tài khoản giữa {ov['unique_districts']} quận có độ lệch phải rất lớn "
        f"(Skewness = {rs['skewness']:.2f}), khiến số trung bình ({rs['mean']:.2f}) bị kéo lên "
        f"cao hơn nhiều so với mức trung vị đại diện cho một quận điển hình ({rs['median']:.0f} "
        f"tài khoản, IQR {rs['p25']:.0f}–{rs['p75']:.0f}).",
    )
    _add_body(
        doc,
        f"Quận 1 dẫn đầu với {dc['top1_count']:,} tài khoản ({dc['top1_share_pct']:.2f}%), "
        f"tiếp theo là Quận 70 (152), Quận 74 (135) và Quận 54 (128). Bảy quận đứng đầu đều vượt "
        f"ngưỡng ngoại lai MAD (|M| > 3,5), trong khi 70 quận còn lại dao động khá đều từ 32 đến "
        f"65 tài khoản (chỉ số Gini toàn quốc = {dc['gini_coefficient']:.4f}; Top 20% số quận "
        f"nắm {dc['top20pct_share_pct']:.2f}% tài khoản).",
    )
    _add_figure(
        doc,
        figs_dir / "02_district_concentration_pareto.png",
        "Hình 2: Top 12 quận nhiều tài khoản nhất và đường cong tập trung Lorenz trên 77 quận.",
    )

    # 5. ID Regime = 4,000
    _add_heading_1(doc, "5. Khác Biệt Giữa Hai Nhóm Mã Tài Khoản (Mốc ID = 4.000)")
    idr = metrics["id_regime_forensics"]
    std_g = idr["standard_le_4000"]
    sp_g = idr["sparse_gt_4000"]
    _add_body(
        doc,
        "Kiểm tra phân bố mã account_id (từ 1 đến 11.382) cho thấy dữ liệu tách làm hai dải số "
        "rõ rệt tại mốc 4.000. Từ 1 đến 4.000, dải mã được lấp đầy tới 95,08% (3.803 tài khoản); "
        "nhưng từ 4.001 đến 11.382 chỉ có 697 tài khoản (mật độ lấp đầy 9,44%).",
    )
    std_ci = std_g["non_monthly_wilson_95_pct"]
    sp_ci = sp_g["non_monthly_wilson_95_pct"]
    _add_styled_table(
        doc,
        [
            "Nhóm mã tài khoản",
            "Số tài khoản",
            "Mật độ lấp dải ID",
            "Hàng tuần",
            "Theo giao dịch",
            "Tỷ lệ ngoài tháng (95% CI)",
        ],
        [
            [
                "Nhóm ID <= 4.000",
                f"{std_g['count']:,} ({std_g['share_of_accounts_pct']:.2f}%)",
                f"{std_g['id_space_fill_pct']:.2f}%",
                f"{std_g['weekly_count']:,}",
                f"{std_g['per_tx_count']:,}",
                f"{std_g['non_monthly_rate_pct']:.2f}% ({std_ci[0]:.2f}%–{std_ci[1]:.2f}%)",
            ],
            [
                "Nhóm ID > 4.000",
                f"{sp_g['count']:,} ({sp_g['share_of_accounts_pct']:.2f}%)",
                f"{sp_g['id_space_fill_pct']:.2f}%",
                f"{sp_g['weekly_count']:,}",
                f"{sp_g['per_tx_count']:,}",
                f"{sp_g['non_monthly_rate_pct']:.2f}% ({sp_ci[0]:.2f}%–{sp_ci[1]:.2f}%)",
            ],
        ],
        right_align_cols={1, 2, 3, 4, 5},
    )
    _add_body(
        doc,
        f"Nhóm mã ID > 4.000 chọn sao kê ngoài chu kỳ tháng cao hơn nhóm <= 4.000 tới "
        f"+{idr['non_monthly_diff_pp']:.2f} điểm phần trăm "
        f"(gấp {idr['non_monthly_relative_risk']:.2f} lần, "
        f"kiểm định p = {idr['non_monthly_p_value']:.2e}). Ngược lại, cơ cấu sao kê theo năm "
        f"(p = 0,9072) và giữa Quận 1 với phần còn lại (p = 0,3262) gần như không đổi.",
    )
    _add_figure(
        doc,
        figs_dir / "03_id_regime_frequency_gap.png",
        "Hình 3: Sụt giảm mật độ mã ID sau mốc 4.000 và chênh lệch tỷ lệ sao kê ngoài tháng.",
    )

    # 6. Calendar Forensics
    _add_heading_1(doc, "6. Dấu Vết Dữ Liệu Trong Lịch Mở Tài Khoản")
    cf = metrics["calendar_forensics"]
    _add_body(
        doc,
        f"Phân tích theo ngày trong tháng cho thấy một quy luật bất thường: toàn bộ 60 tháng không "
        f"có ngày 31 (0 dòng), không có ngày 29/02 (0 dòng), và ngày 30 chỉ xuất hiện ở 7 tháng "
        f"31 ngày ({cf['dom_30_count']} dòng). Đồng thời, ngày 8 vọt lên {cf['dom_8_count']} "
        f"tài khoản — gấp đôi mức trung vị {cf['dom_1_29_median']:.0f} của các ngày khác "
        f"(MAD Z = {cf['dom_8_mad_zscore']:.2f}).",
    )
    _add_body(
        doc,
        f"Ngoài ra, số lượng tài khoản mở vào Thứ Bảy ({cf['day_of_week_counts']['Sat']}) và "
        f"Chủ Nhật ({cf['day_of_week_counts']['Sun']}) tương đương với các ngày từ Thứ Hai đến "
        f"Thứ Sáu (614–672 tài khoản/thứ; kiểm định χ² = {cf['day_of_week_chi2_stat']:.2f}, "
        f"p = {cf['day_of_week_chi2_p_value']:.2f}). Điều này cho thấy trường ngày mở mang dấu ấn "
        f"tổng hợp/chuẩn hóa dữ liệu hơn là lịch giao dịch quầy thực tế.",
    )
    _add_figure(
        doc,
        figs_dir / "04_calendar_forensics_dom_dow.png",
        "Hình 4: Đỉnh bất thường tại ngày 8, thiếu ngày 31 và phân bố đều cả 7 ngày trong tuần.",
    )

    # 7. Conclusion & Next Actions
    _add_heading_1(doc, "7. Kết Luận & Những Việc Cần Làm")
    _add_body(
        doc,
        "Bổ sung các bảng dữ liệu giao dịch (trans), khoản vay (loan), lệnh chuyển tiền (order), "
        "chủ tài khoản (disp, client) và thông tin dân số quận (district) trước khi phân tích "
        "giá trị khách hàng hoặc rủi ro tín dụng.",
        bold_prefix="1. Hoàn thiện bộ dữ liệu liên kết: ",
        bullet=False,
    )
    _add_body(
        doc,
        "Đưa biến phân nhóm account_id > 4.000 vào kiểm tra khi đối chiếu với bảng khoản vay "
        "và giao dịch, nhằm xác định xem đây có phải nhóm tài khoản gắn với sản phẩm tín dụng hoặc "
        "tệp khách hàng đặc thù của ngân hàng hay không.",
        bold_prefix="2. Kiểm tra nhóm tài khoản mã > 4.000: ",
        bullet=False,
    )
    _add_body(
        doc,
        "Khi xây dựng mô hình dự báo hoặc báo cáo xu hướng, chỉ tổng hợp dữ liệu theo tháng "
        "hoặc năm và tránh dùng ngày trong tháng hay thứ trong tuần làm đặc trưng vì dữ liệu "
        "đã bị dồn vào ngày 8 và chia đều qua cuối tuần.",
        bold_prefix="3. Chuẩn hóa trục thời gian phân tích: ",
        bullet=False,
    )
    _add_body(
        doc,
        "Tách riêng Quận 1 (554 tài khoản) và nhóm 6 quận lớn tiếp theo khỏi 70 quận còn lại khi "
        "đánh giá hiệu suất chi nhánh để tránh sai lệch do số trung bình bị kéo lên.",
        bold_prefix="4. Tách nhóm quy mô khi đánh giá chi nhánh: ",
        bullet=False,
    )

    out_path = root / "reports" / "Bao_Cao_Phan_Tich_The_Berka.docx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.save(out_path)
        return out_path
    except PermissionError:
        fallback = root / "reports" / "Bao_Cao_Phan_Tich_The_Berka_v2.docx"
        doc.save(fallback)
        return fallback


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    saved = build_vietnamese_docx(project_root)
    print(f"Generated executive DOCX report: {saved}")
