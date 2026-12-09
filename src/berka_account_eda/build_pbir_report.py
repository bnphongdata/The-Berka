"""Generate PBIP, PBIR (2.0.0), and Bento Executive Theme matching the reference HR Bento style.

Author: Bùi Nhất Phong
"""

from __future__ import annotations

import json
import re
import shutil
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


def _bento_shadow() -> list[dict[str, Any]]:
    return [
        {
            "properties": {
                "show": _lit("true"),
                "color": {"solid": {"color": _lit("'#475569'")}},
                "preset": _lit("'Custom'"),
                "position": _lit("'Outer'"),
                "angle": _lit("90D"),
                "shadowBlur": _lit("18D"),
                "shadowSpread": _lit("1D"),
                "shadowDistance": _lit("4D"),
                "transparency": _lit("84D"),
            }
        }
    ]


def _card_container_objects(
    title: str,
    subtitle: str | dict[str, Any] | None = None,
    bg_hex: str = "#FFFFFF",
    border_hex: str = "#E5E7EB",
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
        "dropShadow": _bento_shadow(),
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
    border_hex: str = "#E5E7EB",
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
        vco["dropShadow"] = _bento_shadow()
        vco["padding"] = [
            {
                "properties": {
                    "top": _lit("8D"),
                    "bottom": _lit("6D"),
                    "left": _lit("12D"),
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
) -> dict[str, Any]:
    vco = _card_container_objects(
        title=title,
        subtitle={"expr": _msr(entity, sub_msr_name)},
        bg_hex="#FFFFFF",
        border_hex="#E5E7EB",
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
                            "fontSize": _lit("20D"),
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
                    "gridlineColor": {"solid": {"color": _lit("'#F1F5F9'")}},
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
                            "backColor": {"solid": {"color": _lit("'#F8FAFC'")}},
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
            "visualContainerObjects": _card_container_objects(title=title, radius=14),
            "drillFilterOtherVisuals": True,
        },
    }


def _header_and_slicers(title: str, subtitle: str) -> list[dict[str, Any]]:
    return [
        _make_textbox(
            name="header_title",
            x=16,
            y=10,
            w=532,
            h=58,
            z=0,
            lines=[
                {
                    "text": title,
                    "fontFamily": "Segoe UI Semibold",
                    "fontSize": 17,
                    "color": "#1E293B",
                    "bold": True,
                },
                {"text": subtitle, "fontFamily": "Segoe UI", "fontSize": 9.5, "color": "#64748B"},
            ],
            card_style=False,
        ),
        _make_slicer("slicer_nam", 564, 12, 166, 56, 100, "Năm", "dim_date", "nam"),
        _make_slicer(
            "slicer_ky", 742, 12, 166, 56, 101, "Kỳ Sao Kê", "dim_frequency", "ky_sao_ke_vi"
        ),
        _make_slicer(
            "slicer_id", 920, 12, 166, 56, 102, "Nhóm Mã ID", "dim_id_regime", "nhom_id_vi"
        ),
        _make_slicer(
            "slicer_quan", 1098, 12, 166, 56, 103, "Quận / Huyện", "dim_district", "ten_quan_vi"
        ),
    ]


def build_powerbi_project(pbi_root: Path) -> dict[str, Any]:
    """Write .pbip, .pbism, .pbir, ExecutiveTheme.json, and 3-page Bento PBIR definitions."""
    sm_dir = pbi_root / f"{PROJECT_NAME}.SemanticModel"
    rep_dir = pbi_root / f"{PROJECT_NAME}.Report"
    def_dir = rep_dir / "definition"
    if (def_dir / "pages").exists():
        shutil.rmtree(def_dir / "pages")
    theme_path = rep_dir / "StaticResources" / "RegisteredResources" / "ExecutiveTheme.json"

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

    # Reference HR Bento Color Palette + Shadows
    theme = {
        "name": "BerkaBentoReferenceTheme",
        "dataColors": [
            "#3B6FF5",
            "#22C55E",
            "#F59E0B",
            "#6D4AFF",
            "#14B8A6",
            "#EC4899",
            "#94A3B8",
            "#38BDF8",
        ],
        "background": "#F4F5F8",
        "foreground": "#1E293B",
        "tableAccent": "#6D4AFF",
        "good": "#22C55E",
        "neutral": "#F59E0B",
        "bad": "#EC4899",
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "color": "#1E293B", "fontSize": 10},
            "header": {"fontFace": "Segoe UI Semibold", "color": "#1E293B", "fontSize": 10},
            "label": {"fontFace": "Segoe UI", "color": "#64748B", "fontSize": 8.5},
            "callout": {"fontFace": "Segoe UI Semibold", "color": "#1E293B", "fontSize": 20},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                    "border": [
                        {"show": True, "color": {"solid": {"color": "#E5E7EB"}}, "radius": 14}
                    ],
                    "dropShadow": [
                        {
                            "show": True,
                            "color": {"solid": {"color": "#475569"}},
                            "preset": "Custom",
                            "position": "Outer",
                            "angle": 90,
                            "shadowBlur": 18,
                            "shadowSpread": 1,
                            "shadowDistance": 4,
                            "transparency": 84,
                        }
                    ],
                }
            }
        },
    }
    _write_json(theme_path, theme)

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

    pages_meta = [
        ("TongQuan", "Tổng Quan"),
        ("CauTrucPhapY", "Phân Tích Chi Tiết"),
        ("ChiTietQuanHuyen", "Bảng Dữ Liệu Quận"),
    ]
    _write_json(
        def_dir / "pages" / "pages.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": [p[0] for p in pages_meta],
            "activePageName": "TongQuan",
        },
    )

    page_visuals: dict[str, list[dict[str, Any]]] = {
        "TongQuan": [
            *_header_and_slicers(
                "Báo Cáo Tài Khoản Ngân Hàng",
                "Tổng quan số lượng & cơ cấu tài khoản (1993 – 1997)",
            ),
            # Row 1: 6 Bento KPI Cards (198px each, 12px gutters)
            _make_kpi_card(
                "kpi_tong_tk",
                16,
                80,
                198,
                92,
                200,
                "Tổng Tài Khoản",
                "fact_account",
                "Tong Tai Khoan",
                "Sub Tong TK",
                "#4F46E5",
            ),
            _make_kpi_card(
                "kpi_tb_thang",
                226,
                80,
                198,
                92,
                201,
                "Bình Quân / Tháng",
                "fact_account",
                "TB TK Moi Thang",
                "Sub TB Thang",
                "#22C55E",
            ),
            _make_kpi_card(
                "kpi_hang_thang",
                436,
                80,
                198,
                92,
                202,
                "Sao Kê Hàng Tháng",
                "fact_account",
                "Ty Le Hang Thang",
                "Sub Hang Thang",
                "#3B6FF5",
            ),
            _make_kpi_card(
                "kpi_ngoai_thang",
                646,
                80,
                198,
                92,
                203,
                "Sao Kê Ngoài Tháng",
                "fact_account",
                "Ty Le Ngoai Thang",
                "Sub Ngoai Thang",
                "#EC4899",
            ),
            _make_kpi_card(
                "kpi_quan_1",
                856,
                80,
                198,
                92,
                204,
                "Tỷ Trọng Quận 1",
                "fact_account",
                "Ty Trong Quan 1",
                "Sub Quan 1",
                "#14B8A6",
            ),
            _make_kpi_card(
                "kpi_id_lon",
                1066,
                80,
                198,
                92,
                205,
                "Nhóm Mã > 4.000",
                "fact_account",
                "Ty Le ID Lon Hon 4000",
                "Sub ID Lon",
                "#F59E0B",
            ),
            # Row 2: 3 Meso Bento Charts (Purple Area + Multi Donut + Blue Bar)
            _make_chart(
                "ch_trend_thang",
                "areaChart",
                16,
                184,
                448,
                226,
                300,
                "Xu Hướng Mở Tài Khoản",
                "dim_date",
                "thang_nam",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Tháng",
                y_label="Tài khoản",
                bar_color="#6D4AFF",
                show_labels=False,
                sort_desc_by_y=False,
            ),
            _make_chart(
                "ch_co_cau_ky",
                "donutChart",
                476,
                184,
                368,
                226,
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
                856,
                184,
                408,
                226,
                302,
                "Top 8 Quận / Huyện",
                "dim_district",
                "ten_quan_vi",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Quận/Huyện",
                y_label="Tài khoản",
                bar_color="#3B6FF5",
                show_labels=True,
                sort_desc_by_y=True,
                top_n=8,
            ),
            # Row 3: 3 Lower Bento Charts (Purple Column + Pink Rate Bar + Emerald Bar)
            _make_chart(
                "ch_mo_theo_nam",
                "clusteredColumnChart",
                16,
                422,
                408,
                218,
                400,
                "Tài Khoản Theo Năm",
                "dim_date",
                "nam",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Năm",
                y_label="Tài khoản",
                bar_color="#6D4AFF",
                show_labels=True,
                sort_desc_by_y=False,
            ),
            _make_chart(
                "ch_ngoai_thang_id",
                "clusteredBarChart",
                436,
                422,
                408,
                218,
                401,
                "Tỷ Lệ Ngoài Tháng Theo Nhóm",
                "dim_id_regime",
                "nhom_id_vi",
                "fact_account",
                "Ty Le Ngoai Thang",
                cat_label="Nhóm mã",
                y_label="Tỷ lệ",
                bar_color="#EC4899",
                show_labels=True,
                sort_desc_by_y=True,
            ),
            _make_chart(
                "ch_thu_trong_tuan",
                "clusteredBarChart",
                856,
                422,
                408,
                218,
                402,
                "Phân Bố Theo Ngày Trong Tuần",
                "dim_date",
                "thu_vi",
                "fact_account",
                "Tong Tai Khoan",
                cat_label="Thứ",
                y_label="Tài khoản",
                bar_color="#22C55E",
                show_labels=True,
                sort_desc_by_y=False,
            ),
            # Row 4: 4 Clean Insight Pills (Plain Vietnamese, zero clutter)
            _make_textbox(
                "pill_1",
                16,
                652,
                303,
                54,
                500,
                [
                    {
                        "text": "Năm 1996 cao nhất: 1.363 tài khoản",
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 9,
                        "color": "#6D4AFF",
                        "bold": True,
                    },
                    {
                        "text": "Tăng +106% so với năm 1995",
                        "fontFamily": "Segoe UI",
                        "fontSize": 8.5,
                        "color": "#475569",
                    },
                ],
                card_style=True,
            ),
            _make_textbox(
                "pill_2",
                331,
                652,
                303,
                54,
                501,
                [
                    {
                        "text": "Quận 1 dẫn đầu: 554 tài khoản",
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 9,
                        "color": "#3B6FF5",
                        "bold": True,
                    },
                    {
                        "text": "Chiếm 12,3% tổng số toàn hệ thống",
                        "fontFamily": "Segoe UI",
                        "fontSize": 8.5,
                        "color": "#475569",
                    },
                ],
                card_style=True,
            ),
            _make_textbox(
                "pill_3",
                646,
                652,
                303,
                54,
                502,
                [
                    {
                        "text": "92,6% chọn sao kê hàng tháng",
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 9,
                        "color": "#22C55E",
                        "bold": True,
                    },
                    {
                        "text": "Nhóm ngoài tháng chiếm 7,4% (333 TK)",
                        "fontFamily": "Segoe UI",
                        "fontSize": 8.5,
                        "color": "#475569",
                    },
                ],
                card_style=True,
            ),
            _make_textbox(
                "pill_4",
                961,
                652,
                303,
                54,
                503,
                [
                    {
                        "text": "Mã > 4.000 dùng ngoài tháng 15,6%",
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 9,
                        "color": "#EC4899",
                        "bold": True,
                    },
                    {
                        "text": "Cao hơn nhóm ≤ 4.000 (5,9%)",
                        "fontFamily": "Segoe UI",
                        "fontSize": 8.5,
                        "color": "#475569",
                    },
                ],
                card_style=True,
            ),
        ],
        "CauTrucPhapY": [
            *_header_and_slicers(
                "Phân Tích Chi Tiết Tài Khoản",
                "Phân bố theo ngày mở, dải mã tài khoản & nhóm quận",
            ),
            _make_chart(
                "p2_id_density",
                "clusteredColumnChart",
                16,
                82,
                618,
                304,
                200,
                "Phân Bố Theo Dải Mã Tài Khoản",
                "fact_account",
                "id_bucket_500",
                "fact_account",
                "Tong Tai Khoan",
                bar_color="#6D4AFF",
                show_labels=False,
                sort_desc_by_y=False,
            ),
            _make_chart(
                "p2_dom",
                "clusteredColumnChart",
                646,
                82,
                618,
                304,
                201,
                "Phân Bố Theo Ngày Trong Tháng",
                "dim_date",
                "ngay_trong_thang",
                "fact_account",
                "Tong Tai Khoan",
                bar_color="#F59E0B",
                show_labels=False,
                sort_desc_by_y=False,
            ),
            _make_chart(
                "p2_freq_by_id",
                "clusteredBarChart",
                16,
                398,
                618,
                306,
                300,
                "Kỳ Sao Kê Theo Nhóm Mã ID",
                "dim_id_regime",
                "nhom_id_vi",
                "fact_account",
                "Tong Tai Khoan",
                series_entity="dim_frequency",
                series_prop="ky_sao_ke_vi",
                show_labels=True,
                sort_desc_by_y=True,
            ),
            _make_chart(
                "p2_mad_groups",
                "clusteredBarChart",
                646,
                398,
                618,
                306,
                301,
                "Số Tài Khoản Theo Nhóm Quận",
                "dim_district",
                "nhom_mad_vi",
                "fact_account",
                "Tong Tai Khoan",
                bar_color="#EC4899",
                show_labels=True,
                sort_desc_by_y=True,
            ),
        ],
        "ChiTietQuanHuyen": [
            *_header_and_slicers(
                "Bảng Dữ Liệu 77 Quận / Huyện",
                "Chi tiết số lượng tài khoản, kỳ sao kê & tỷ lệ theo quận",
            ),
            _make_table(
                "p3_table_quan",
                16,
                82,
                776,
                622,
                200,
                "Chi Tiết Theo Quận / Huyện",
                [
                    _proj_col("dim_district", "ten_quan_vi", "Quận/Huyện"),
                    _proj_col("dim_district", "nhom_mad_vi", "Phân Nhóm"),
                    _proj_msr("fact_account", "Tong Tai Khoan", "Tổng TK"),
                    _proj_msr("fact_account", "Ty Trong Tong TK", "Tỷ Trọng"),
                    _proj_msr("fact_account", "So TK Hang Thang", "Hàng Tháng"),
                    _proj_msr("fact_account", "So TK Ngoai Thang", "Ngoài Tháng"),
                    _proj_msr("fact_account", "Ty Le Ngoai Thang", "% Ngoài Tháng"),
                    _proj_msr("fact_account", "Ty Le ID Lon Hon 4000", "% ID > 4.000"),
                ],
            ),
            _make_chart(
                "p3_top15_quan",
                "clusteredBarChart",
                804,
                82,
                460,
                622,
                201,
                "Top 15 Quận Nhiều Tài Khoản Nhất",
                "dim_district",
                "ten_quan_vi",
                "fact_account",
                "Tong Tai Khoan",
                bar_color="#3B6FF5",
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
                                "color": {"solid": {"color": _lit("'#F4F5F8'")}},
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
