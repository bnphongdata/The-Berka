"""Generate PBIP, PBIR (2.0.0), and Bento Executive Theme for The Berka Vietnamese Dashboard.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

PROJECT_NAME = "TheBerka"
AUTHOR = "Bùi Nhất Phong"


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _lit(val: str) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": val}}}


def _col(entity: str, prop: str) -> dict[str, Any]:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _msr(entity: str, prop: str) -> dict[str, Any]:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _proj_col(entity: str, prop: str, display_name: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "field": _col(entity, prop),
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if display_name:
        out["displayName"] = display_name
    return out


def _proj_msr(entity: str, prop: str, display_name: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "field": _msr(entity, prop),
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if display_name:
        out["displayName"] = display_name
    return out


def _card_container_objects(
    title: str,
    subtitle: str | dict[str, Any] | None = None,
    bg_hex: str = "#FFFFFF",
    border_hex: str = "#E2E8F0",
    radius: int = 14,
) -> dict[str, Any]:
    objs: dict[str, Any] = {
        "background": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{bg_hex}'")}},
                    "transparency": _lit("0D"),
                }
            }
        ],
        "border": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{border_hex}'")}},
                    "width": _lit("1D"),
                    "radius": _lit(f"{radius}D"),
                }
            }
        ],
        "dropShadow": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#0F172A'")}},
                    "preset": _lit("'Custom'"),
                    "position": _lit("'Outer'"),
                    "angle": _lit("90D"),
                    "shadowBlur": _lit("16D"),
                    "shadowSpread": _lit("0D"),
                    "shadowDistance": _lit("4D"),
                    "transparency": _lit("90D"),
                }
            }
        ],
        "title": [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{title}'"),
                    "fontFamily": _lit("'Segoe UI Semibold'"),
                    "fontSize": _lit("10D"),
                    "fontColor": {"solid": {"color": _lit("'#1E293B'")}},
                }
            }
        ],
        "visualHeader": [{"properties": {"show": _lit("false")}}],
    }
    if subtitle is not None:
        sub_expr = subtitle if isinstance(subtitle, dict) else _lit(f"'{subtitle}'")
        objs["subTitle"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": sub_expr,
                    "fontFamily": _lit("'Segoe UI'"),
                    "fontSize": _lit("8.5D"),
                    "fontColor": {"solid": {"color": _lit("'#64748B'")}},
                }
            }
        ]
    return objs


def _make_textbox(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    lines: list[dict[str, Any]],
    card_style: bool = False,
    bg_hex: str = "#FFFFFF",
    border_hex: str = "#E2E8F0",
    accent_hex: str | None = None,
) -> dict[str, Any]:
    paragraphs = []
    for ln in lines:
        run_style: dict[str, Any] = {
            "fontFamily": ln.get("fontFamily", "Segoe UI"),
            "fontSize": f"{ln.get('fontSize', 10)}pt",
            "color": ln.get("color", "#1E293B"),
        }
        if ln.get("bold"):
            run_style["fontWeight"] = "bold"
        paragraphs.append(
            {
                "textRuns": [{"value": ln["text"], "textStyle": run_style}],
                "horizontalTextAlignment": ln.get("align", "left"),
            }
        )

    vco: dict[str, Any] = {
        "title": [{"properties": {"show": _lit("false")}}],
        "visualHeader": [{"properties": {"show": _lit("false")}}],
    }
    if card_style:
        vco["background"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{bg_hex}'")}},
                    "transparency": _lit("0D"),
                }
            }
        ]
        vco["border"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{border_hex}'")}},
                    "width": _lit("1D"),
                    "radius": _lit("14D"),
                }
            }
        ]
        vco["dropShadow"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#0F172A'")}},
                    "preset": _lit("'Custom'"),
                    "position": _lit("'Outer'"),
                    "angle": _lit("90D"),
                    "shadowBlur": _lit("14D"),
                    "shadowSpread": _lit("0D"),
                    "shadowDistance": _lit("3D"),
                    "transparency": _lit("91D"),
                }
            }
        ]
        if accent_hex:
            vco["padding"] = [
                {
                    "properties": {
                        "top": _lit("10D"),
                        "bottom": _lit("6D"),
                        "left": _lit("14D"),
                        "right": _lit("12D"),
                    }
                }
            ]
    else:
        vco["background"] = [{"properties": {"show": _lit("false")}}]
        vco["border"] = [{"properties": {"show": _lit("false")}}]

    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
            "visualContainerObjects": vco,
            "drillFilterOtherVisuals": True,
        },
    }


def _make_slicer(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    title: str,
    entity: str,
    prop: str,
) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [_proj_col(entity, prop)]}}},
            "objects": {
                "data": [{"properties": {"mode": _lit("'Dropdown'")}}],
                "header": [{"properties": {"show": _lit("false")}}],
                "items": [
                    {
                        "properties": {
                            "fontColor": {"solid": {"color": _lit("'#1E293B'")}},
                            "textSize": _lit("9D"),
                        }
                    }
                ],
            },
            "visualContainerObjects": _card_container_objects(title=title, radius=12),
            "drillFilterOtherVisuals": True,
        },
    }


def _make_kpi_card(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    title: str,
    entity: str,
    msr_name: str,
    sub_msr_name: str,
    accent_hex: str = "#1E293B",
    bg_hex: str = "#FFFFFF",
    border_hex: str = "#E2E8F0",
) -> dict[str, Any]:
    vco = _card_container_objects(
        title=title,
        subtitle={"expr": _msr(entity, sub_msr_name)},
        bg_hex=bg_hex,
        border_hex=border_hex,
        radius=14,
    )
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [_proj_msr(entity, msr_name)]}}},
            "objects": {
                "categoryLabels": [{"properties": {"show": _lit("false")}}],
                "labels": [
                    {
                        "properties": {
                            "color": {"solid": {"color": _lit(f"'{accent_hex}'")}},
                            "fontFamily": _lit("'Segoe UI Semibold'"),
                            "fontSize": _lit("22D"),
                        }
                    }
                ],
            },
            "visualContainerObjects": vco,
            "drillFilterOtherVisuals": True,
        },
    }


def _make_chart(
    name: str,
    visual_type: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    title: str,
    cat_entity: str,
    cat_prop: str,
    y_entity: str,
    y_msr: str,
    cat_label: str | None = None,
    y_label: str | None = None,
    series_entity: str | None = None,
    series_prop: str | None = None,
    subtitle: str | None = None,
    bar_color: str | None = None,
    show_labels: bool = True,
    sort_desc_by_y: bool = True,
    top_n: int | None = None,
) -> dict[str, Any]:
    query_state: dict[str, Any] = {
        "Category": {"projections": [_proj_col(cat_entity, cat_prop, cat_label)]},
        "Y": {"projections": [_proj_msr(y_entity, y_msr, y_label)]},
    }
    if series_entity and series_prop:
        query_state["Series"] = {"projections": [_proj_col(series_entity, series_prop)]}

    if sort_desc_by_y:
        sort_def = {
            "sort": [{"field": _msr(y_entity, y_msr), "direction": "Descending"}],
            "isDefaultSort": True,
        }
    else:
        sort_def = {
            "sort": [{"field": _col(cat_entity, cat_prop), "direction": "Ascending"}],
            "isDefaultSort": True,
        }

    objects: dict[str, Any] = {
        "labels": [
            {
                "properties": {
                    "show": _lit("true" if show_labels else "false"),
                    "color": {"solid": {"color": _lit("'#334155'")}},
                    "fontSize": _lit("8.5D"),
                }
            }
        ],
    }
    if visual_type != "donutChart":
        objects["categoryAxis"] = [
            {
                "properties": {
                    "showAxisTitle": _lit("false"),
                    "labelColor": {"solid": {"color": _lit("'#475569'")}},
                    "fontSize": _lit("8.5D"),
                }
            }
        ]
        objects["valueAxis"] = [
            {
                "properties": {
                    "showAxisTitle": _lit("false"),
                    "gridlineShow": _lit("true"),
                    "gridlineColor": {"solid": {"color": _lit("'#EEF2F6'")}},
                    "labelColor": {"solid": {"color": _lit("'#64748B'")}},
                    "fontSize": _lit("8D"),
                }
            }
        ]
        if bar_color:
            objects["dataPoint"] = [
                {"properties": {"fill": {"solid": {"color": _lit(f"'{bar_color}'")}}}}
            ]
        if visual_type in ("areaChart", "lineChart"):
            objects["legend"] = [{"properties": {"show": _lit("false")}}]
            objects["lineStyles"] = [{"properties": {"strokeWidth": _lit("2D")}}]
    else:
        objects["legend"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "position": _lit("'RightCenter'"),
                    "fontSize": _lit("8.5D"),
                    "labelColor": {"solid": {"color": _lit("'#334155'")}},
                }
            }
        ]

    visual_block: dict[str, Any] = {
        "visualType": visual_type,
        "query": {"queryState": query_state, "sortDefinition": sort_def},
        "objects": objects,
        "visualContainerObjects": _card_container_objects(
            title=title, subtitle=subtitle, radius=14
        ),
        "drillFilterOtherVisuals": True,
    }

    container: dict[str, Any] = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": visual_block,
    }

    if top_n is not None:
        container["filterConfig"] = {
            "filters": [
                {
                    "name": f"Top{top_n}_{cat_prop}",
                    "field": _col(cat_entity, cat_prop),
                    "type": "TopN",
                    "filter": {
                        "Version": 2,
                        "From": [
                            {"Name": "d", "Entity": cat_entity, "Type": 0},
                            {"Name": "f", "Entity": y_entity, "Type": 0},
                        ],
                        "Where": [
                            {
                                "Condition": {
                                    "In": {
                                        "Expressions": [
                                            {
                                                "Column": {
                                                    "Expression": {"SourceRef": {"Source": "d"}},
                                                    "Property": cat_prop,
                                                }
                                            }
                                        ],
                                        "Table": {
                                            "Subquery": {
                                                "Query": {
                                                    "Version": 2,
                                                    "From": [
                                                        {
                                                            "Name": "d1",
                                                            "Entity": cat_entity,
                                                            "Type": 0,
                                                        },
                                                        {
                                                            "Name": "f1",
                                                            "Entity": y_entity,
                                                            "Type": 0,
                                                        },
                                                    ],
                                                    "Select": [
                                                        {
                                                            "Column": {
                                                                "Expression": {
                                                                    "SourceRef": {"Source": "d1"}
                                                                },
                                                                "Property": cat_prop,
                                                            }
                                                        }
                                                    ],
                                                    "OrderBy": [
                                                        {
                                                            "Direction": 2,
                                                            "Expression": {
                                                                "Measure": {
                                                                    "Expression": {
                                                                        "SourceRef": {
                                                                            "Source": "f1"
                                                                        }
                                                                    },
                                                                    "Property": y_msr,
                                                                }
                                                            },
                                                        }
                                                    ],
                                                    "Top": top_n,
                                                }
                                            }
                                        },
                                    }
                                }
                            }
                        ],
                    },
                }
            ]
        }

    return container


def _make_table(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    title: str,
    subtitle: str,
    projections: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "tableEx",
            "query": {
                "queryState": {"Values": {"projections": projections}},
                "sortDefinition": {
                    "sort": [
                        {"field": _msr("fact_account", "Tong Tai Khoan"), "direction": "Descending"}
                    ],
                    "isDefaultSort": True,
                },
            },
            "objects": {
                "columnHeaders": [
                    {
                        "properties": {
                            "fontColor": {"solid": {"color": _lit("'#1E293B'")}},
                            "backColor": {"solid": {"color": _lit("'#F1F5F9'")}},
                            "fontFamily": _lit("'Segoe UI Semibold'"),
                            "fontSize": _lit("9D"),
                        }
                    }
                ],
                "values": [
                    {
                        "properties": {
                            "fontColorPrimary": {"solid": {"color": _lit("'#1E293B'")}},
                            "fontSize": _lit("8.8D"),
                        }
                    }
                ],
            },
            "visualContainerObjects": _card_container_objects(
                title=title, subtitle=subtitle, radius=14
            ),
            "drillFilterOtherVisuals": True,
        },
    }


def _header_and_slicers(title: str, subtitle: str) -> list[dict[str, Any]]:
    items = [
        _make_textbox(
            name="header_title",
            x=16,
            y=10,
            w=532,
            h=60,
            z=0,
            lines=[
                {
                    "text": title,
                    "fontFamily": "Segoe UI Semibold",
                    "fontSize": 16,
                    "color": "#1E293B",
                    "bold": True,
                },
                {"text": subtitle, "fontFamily": "Segoe UI", "fontSize": 9.5, "color": "#64748B"},
            ],
            card_style=False,
        ),
        _make_slicer("slicer_nam", 564, 12, 166, 58, 100, "Năm Mở TK", "dim_date", "nam"),
        _make_slicer(
            "slicer_ky", 742, 12, 166, 58, 101, "Kỳ Sao Kê", "dim_frequency", "ky_sao_ke_vi"
        ),
        _make_slicer(
            "slicer_id", 920, 12, 166, 58, 102, "Nhóm Mã ID", "dim_id_regime", "nhom_id_vi"
        ),
        _make_slicer(
            "slicer_quan", 1098, 12, 166, 58, 103, "Quận / Huyện", "dim_district", "ten_quan_vi"
        ),
    ]
    return items


def build_powerbi_project(pbi_root: Path) -> dict[str, Any]:
    """Write .pbip, .pbism, .pbir, ExecutiveTheme.json, and 3-page PBIR definitions."""
    sm_dir = pbi_root / f"{PROJECT_NAME}.SemanticModel"
    rep_dir = pbi_root / f"{PROJECT_NAME}.Report"
    def_dir = rep_dir / "definition"
    theme_path = rep_dir / "StaticResources" / "RegisteredResources" / "ExecutiveTheme.json"

    # 1. .pbip & .pbism & .pbir & version.json
    _write_json(
        pbi_root / f"{PROJECT_NAME}.pbip",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": f"{PROJECT_NAME}.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    _write_json(
        sm_dir / "definition.pbism",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.2",
            "settings": {},
        },
    )
    _write_json(
        rep_dir / "definition.pbir",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": f"../{PROJECT_NAME}.SemanticModel"}},
        },
    )
    _write_json(
        def_dir / "version.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )

    # 2. Calm Bento Executive Theme
    theme = {
        "name": "BerkaBentoVietnamese",
        "dataColors": [
            "#4F6BED",
            "#0EA5E9",
            "#10B981",
            "#F59E0B",
            "#EF5350",
            "#8B5CF6",
            "#64748B",
            "#1E293B",
        ],
        "background": "#F4F6FA",
        "foreground": "#1E293B",
        "tableAccent": "#4F6BED",
        "good": "#10B981",
        "neutral": "#F59E0B",
        "bad": "#EF5350",
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "color": "#1E293B", "fontSize": 10},
            "header": {"fontFace": "Segoe UI Semibold", "color": "#1E293B", "fontSize": 10},
            "label": {"fontFace": "Segoe UI", "color": "#64748B", "fontSize": 8.5},
            "callout": {"fontFace": "Segoe UI Semibold", "color": "#1E293B", "fontSize": 22},
        },
    }
    _write_json(theme_path, theme)

    # 3. report.json
    _write_json(
        def_dir / "report.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json",
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU10",
                    "reportVersionAtImport": "5.59",
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": "ExecutiveTheme.json",
                    "reportVersionAtImport": "5.59",
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": "ExecutiveTheme.json",
                            "path": "ExecutiveTheme.json",
                            "type": "CustomTheme",
                        }
                    ],
                }
            ],
            "settings": {"useStylableVisualContainerHeader": True},
        },
    )

    # 4. pages.json
    pages_meta = [
        ("TongQuan", "Tổng Quan"),
        ("CauTrucPhapY", "Cấu Trúc & Pháp Y"),
        ("ChiTietQuanHuyen", "Chi Tiết Quận/Huyện"),
    ]
    _write_json(
        def_dir / "pages" / "pages.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": [p[0] for p in pages_meta],
            "activePageName": "TongQuan",
        },
    )

    # 5. Page definitions + visuals
    page_visuals: dict[str, list[dict[str, Any]]] = {
        "TongQuan": [
            *_header_and_slicers(
                "Phân Tích Tài Khoản Ngân Hàng — The Berka",
                "Danh Mục Tài Khoản (1993 – 1997) · 4.500 Tài Khoản · 77 Quận/Huyện",
            ),
            # Row 1: 5 Bento KPI Cards
            _make_kpi_card(
                "kpi_tong_tk",
                16,
                82,
                238,
                92,
                200,
                "Tổng Tài Khoản",
                "fact_account",
                "Tong Tai Khoan",
                "Sub Tong TK",
                "#4F6BED",
                "#F8FAFF",
                "#C7D2FE",
            ),
            _make_kpi_card(
                "kpi_hang_thang",
                268,
                82,
                238,
                92,
                201,
                "Sao Kê Hàng Tháng",
                "fact_account",
                "Ty Le Hang Thang",
                "Sub Hang Thang",
                "#10B981",
            ),
            _make_kpi_card(
                "kpi_ngoai_thang",
                520,
                82,
                238,
                92,
                202,
                "Sao Kê Ngoài Tháng",
                "fact_account",
                "Ty Le Ngoai Thang",
                "Sub Ngoai Thang",
                "#F59E0B",
            ),
            _make_kpi_card(
                "kpi_id_lon",
                772,
                82,
                238,
                92,
                203,
                "Nhóm ID > 4.000",
                "fact_account",
                "Ty Le ID Lon Hon 4000",
                "Sub ID Lon",
                "#EF5350",
            ),
            _make_kpi_card(
                "kpi_quan_1",
                1024,
                82,
                240,
                92,
                204,
                "Tỷ Trọng Quận 1",
                "fact_account",
                "Ty Trong Quan 1",
                "Sub Quan 1",
                "#0EA5E9",
            ),
            # Row 2: 3 Meso Charts
            _make_chart(
                "ch_trend_thang",
                "areaChart",
                16,
                186,
                452,
                232,
                300,
                "Xu Hướng Mở Tài Khoản Theo Tháng",
                "dim_date",
                "thang_nam",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Tháng",
                y_label="Tài khoản",
                bar_color="#4F6BED",
                show_labels=False,
                sort_desc_by_y=False,
            ),
            _make_chart(
                "ch_co_cau_ky",
                "donutChart",
                480,
                186,
                368,
                232,
                301,
                "Cơ Cấu Kỳ Sao Kê",
                "dim_frequency",
                "ky_sao_ke_vi",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Kỳ sao kê",
                y_label="Tài khoản",
                show_labels=True,
                sort_desc_by_y=True,
            ),
            _make_chart(
                "ch_top8_quan",
                "clusteredBarChart",
                860,
                186,
                404,
                232,
                302,
                "Top 8 Quận Nhiều Tài Khoản Nhất",
                "dim_district",
                "ten_quan_vi",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Quận/Huyện",
                y_label="Tài khoản",
                bar_color="#4F6BED",
                show_labels=True,
                sort_desc_by_y=True,
                top_n=8,
            ),
            # Row 3: 3 Lower Charts
            _make_chart(
                "ch_mo_theo_nam",
                "clusteredColumnChart",
                16,
                430,
                408,
                212,
                400,
                "Mở Mới Theo Năm (1993 – 1997)",
                "dim_date",
                "nam",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Năm",
                y_label="Tài khoản",
                bar_color="#6366F1",
                show_labels=True,
                sort_desc_by_y=False,
            ),
            _make_chart(
                "ch_ngoai_thang_id",
                "clusteredBarChart",
                436,
                430,
                412,
                212,
                401,
                "Tỷ Lệ Ngoài Tháng Theo Nhóm ID",
                "dim_id_regime",
                "nhom_id_vi",
                "fact_account",
                "Ty Le Ngoai Thang",
                cat_label="Nhóm ID",
                y_label="Tỷ lệ ngoài tháng",
                bar_color="#EF5350",
                show_labels=True,
                sort_desc_by_y=True,
            ),
            _make_chart(
                "ch_thu_trong_tuan",
                "clusteredColumnChart",
                860,
                430,
                404,
                212,
                402,
                "Phân Bố Theo Thứ Trong Tuần",
                "dim_date",
                "thu_vi",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Thứ",
                y_label="Tài khoản",
                bar_color="#0EA5E9",
                show_labels=True,
                sort_desc_by_y=False,
            ),
            # Row 4: 4 Compact Insight Pills (No rambling prose!)
            _make_textbox(
                "pill_1",
                16,
                654,
                303,
                52,
                500,
                [
                    {
                        "text": "Đỉnh tăng trưởng 1996",
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 8.5,
                        "color": "#4F6BED",
                        "bold": True,
                    },
                    {
                        "text": "1.363 tài khoản (+106,2% YoY)",
                        "fontFamily": "Segoe UI",
                        "fontSize": 9,
                        "color": "#1E293B",
                    },
                ],
                card_style=True,
            ),
            _make_textbox(
                "pill_2",
                331,
                654,
                303,
                52,
                501,
                [
                    {
                        "text": "Quận 1 dẫn đầu áp đảo",
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 8.5,
                        "color": "#0EA5E9",
                        "bold": True,
                    },
                    {
                        "text": "554 TK (12,3%) · Gấp 11,5× trung vị",
                        "fontFamily": "Segoe UI",
                        "fontSize": 9,
                        "color": "#1E293B",
                    },
                ],
                card_style=True,
            ),
            _make_textbox(
                "pill_3",
                646,
                654,
                303,
                52,
                502,
                [
                    {
                        "text": "Mốc cấu trúc ID > 4.000",
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 8.5,
                        "color": "#EF5350",
                        "bold": True,
                    },
                    {
                        "text": "15,6% ngoài tháng (gấp 2,66×)",
                        "fontFamily": "Segoe UI",
                        "fontSize": 9,
                        "color": "#1E293B",
                    },
                ],
                card_style=True,
            ),
            _make_textbox(
                "pill_4",
                961,
                654,
                303,
                52,
                503,
                [
                    {
                        "text": "Bất thường lịch mở TK",
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 8.5,
                        "color": "#F59E0B",
                        "bold": True,
                    },
                    {
                        "text": "Ngày 8 vọt 302 TK · Ngày 31 = 0",
                        "fontFamily": "Segoe UI",
                        "fontSize": 9,
                        "color": "#1E293B",
                    },
                ],
                card_style=True,
            ),
        ],
        "CauTrucPhapY": [
            *_header_and_slicers(
                "Cấu Trúc Mã ID & Pháp Y Lịch Mở Tài Khoản",
                "Phân Tích Mật Độ ID (Mốc 4.000) · Ngày Trong Tháng · Kỳ Sao Kê",
            ),
            _make_chart(
                "p2_id_density",
                "clusteredColumnChart",
                16,
                84,
                618,
                300,
                200,
                "Mật Độ Dải Mã Account ID (Bước 500)",
                "fact_account",
                "id_bucket_500",
                "fact_account",
                "Tong Tai Khoan",
                subtitle="Mật độ giảm 10× ngay sau mốc ID = 4.000",
                bar_color="#4F6BED",
                show_labels=False,
                sort_desc_by_y=False,
            ),
            _make_chart(
                "p2_dom",
                "clusteredColumnChart",
                646,
                84,
                618,
                300,
                201,
                "Phân Bố Theo Ngày Trong Tháng (1–31)",
                "dim_date",
                "ngay_trong_thang",
                "fact_account",
                "Tong Tai Khoan",
                subtitle="Ngày 8 tăng gấp đôi (302) · Ngày 31 = 0",
                bar_color="#F59E0B",
                show_labels=False,
                sort_desc_by_y=False,
            ),
            _make_chart(
                "p2_freq_by_id",
                "clusteredBarChart",
                16,
                396,
                618,
                308,
                300,
                "Cơ Cấu Kỳ Sao Kê Theo Nhóm ID",
                "dim_id_regime",
                "nhom_id_vi",
                "fact_account",
                "Tong Tai Khoan",
                series_entity="dim_frequency",
                series_prop="ky_sao_ke_vi",
                subtitle="So sánh Hàng tháng / Hàng tuần / Theo giao dịch",
                show_labels=True,
                sort_desc_by_y=True,
            ),
            _make_chart(
                "p2_mad_groups",
                "clusteredBarChart",
                646,
                396,
                618,
                308,
                301,
                "Tập Trung Tài Khoản Theo Nhóm Quận MAD",
                "dim_district",
                "nhom_mad_vi",
                "fact_account",
                "Tong Tai Khoan",
                subtitle="Quận 1 & Top 2–7 vượt ngưỡng ngoại lai |M| > 3,5",
                bar_color="#0EA5E9",
                show_labels=True,
                sort_desc_by_y=True,
            ),
        ],
        "ChiTietQuanHuyen": [
            *_header_and_slicers(
                "Bảng Chi Tiết 77 Quận / Huyện",
                "Đối Soát Đầy Đủ Theo Quận · Tỷ Trọng · Kỳ Sao Kê · Nhóm ID > 4.000",
            ),
            _make_table(
                "p3_table_quan",
                16,
                84,
                776,
                620,
                200,
                "Chi Tiết 77 Quận / Huyện",
                "Sắp xếp giảm dần theo tổng tài khoản",
                [
                    _proj_col("dim_district", "ten_quan_vi", "Quận/Huyện"),
                    _proj_col("dim_district", "nhom_mad_vi", "Phân Nhóm MAD"),
                    _proj_msr("fact_account", "Tong Tai Khoan", "Tổng TK"),
                    _proj_msr("fact_account", "Ty Trong Tong TK", "Tỷ Trọng"),
                    _proj_msr("fact_account", "So TK Hang Thang", "Hàng Tháng"),
                    _proj_msr("fact_account", "So TK Ngoai Thang", "Ngoài Tháng"),
                    _proj_msr("fact_account", "Ty Le Ngoai Thang", "% Ngoài Tháng"),
                    _proj_msr("fact_account", "Ty Le ID Lon Hon 4000", "% ID > 4.000"),
                    _proj_msr("fact_account", "Canh Bao Mau Nho", "Kiểm Định Mẫu"),
                ],
            ),
            _make_chart(
                "p3_top15_quan",
                "clusteredBarChart",
                804,
                84,
                460,
                620,
                201,
                "Top 15 Quận Nhiều Tài Khoản Nhất",
                "dim_district",
                "ten_quan_vi",
                "fact_account",
                "Tong Tai Khoan",
                subtitle="Quận 1 (554) bỏ xa phần còn lại",
                bar_color="#4F6BED",
                show_labels=True,
                sort_desc_by_y=True,
                top_n=15,
            ),
        ],
    }

    for page_id, page_title in pages_meta:
        page_dir = def_dir / "pages" / page_id
        _write_json(
            page_dir / "page.json",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
                "name": page_id,
                "displayName": page_title,
                "displayOption": "FitToPage",
                "height": 720,
                "width": 1280,
                "objects": {
                    "background": [
                        {
                            "properties": {
                                "color": {"solid": {"color": _lit("'#F4F6FA'")}},
                                "transparency": _lit("0D"),
                            }
                        }
                    ]
                },
            },
        )
        for vis in page_visuals[page_id]:
            _write_json(page_dir / "visuals" / vis["name"] / "visual.json", vis)

    return validate_pbir_against_tmdl(pbi_root)


def validate_pbir_against_tmdl(pbi_root: Path) -> dict[str, Any]:
    """Verify 0 missing Entity/Property bindings against exported TMDL tables and measures."""
    tmdl_tables_dir = pbi_root / f"{PROJECT_NAME}.SemanticModel" / "definition" / "tables"
    valid_entities: dict[str, set[str]] = {}
    for tmdl_file in tmdl_tables_dir.glob("*.tmdl"):
        entity = tmdl_file.stem
        text = tmdl_file.read_text(encoding="utf-8")
        cols = set(re.findall(r"^\tcolumn\s+([^\r\n]+)", text, flags=re.MULTILINE))
        msrs = set(re.findall(r"^\tmeasure\s+([^=\r\n]+?)\s*=", text, flags=re.MULTILINE))
        cleaned = {c.strip().strip("'") for c in cols | msrs}
        valid_entities[entity] = cleaned

    rep_pages_dir = pbi_root / f"{PROJECT_NAME}.Report" / "definition" / "pages"
    visual_files = list(rep_pages_dir.glob("*/visuals/*/visual.json"))
    missing_bindings: list[str] = []
    schema_errors: list[str] = []

    def _walk(node: Any, path_str: str) -> None:
        if isinstance(node, dict):
            for key in ("Column", "Measure"):
                if key in node and isinstance(node[key], dict):
                    expr = node[key].get("Expression", {})
                    src = expr.get("SourceRef", {})
                    entity = src.get("Entity")
                    prop = node[key].get("Property")
                    if entity and prop:
                        if entity not in valid_entities or prop not in valid_entities[entity]:
                            missing_bindings.append(f"{path_str}: {entity}[{prop}]")
            for k, v in node.items():
                if k == "visual" and isinstance(v, dict) and "$schema" in v:
                    schema_errors.append(f"{path_str}: unexpected $schema inside nested visual")
                _walk(v, path_str)
        elif isinstance(node, list):
            for item in node:
                _walk(item, path_str)

    for vf in visual_files:
        data = json.loads(vf.read_text(encoding="utf-8"))
        _walk(data, str(vf.relative_to(pbi_root)))

    return {
        "tmdl_tables": sorted(valid_entities.keys()),
        "visual_count": len(visual_files),
        "missing_bindings": missing_bindings,
        "schema_errors": schema_errors,
        "valid": len(missing_bindings) == 0 and len(schema_errors) == 0,
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2] / "bi" / "powerbi_project"
    res = build_powerbi_project(root)
    print("Power BI PBIR Validation:", json.dumps(res, indent=2, ensure_ascii=False))
    if not res["valid"]:
        raise SystemExit(1)
