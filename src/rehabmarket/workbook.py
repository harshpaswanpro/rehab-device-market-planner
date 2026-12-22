"""Excel planner. Change a weight or a trip assumption and every ranking updates."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .config import SEGMENTS, Config

HEAD = PatternFill("solid", fgColor="1F3A5F")
INPUT = PatternFill("solid", fgColor="FFF2CC")
PROSPECT_COLUMNS = ["market", "zone", "name", "segment", "fit", "subdistrict", "address", "lat", "lon", "map_link"]


def _header(ws, row: int, names: list[str]) -> None:
    for i, name in enumerate(names, 1):
        c = ws.cell(row, i, name)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center")


def _widths(ws, widths: list[int]) -> None:
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _title(ws, text: str, note: str) -> None:
    ws["A1"], ws["A2"] = text, note
    ws["A1"].font, ws["A2"].font = Font(bold=True, size=14), Font(italic=True, color="666666")


def _table(ws, df: pd.DataFrame, row: int) -> None:
    _header(ws, row, [c.replace("_", " ") for c in df.columns])
    for r in df.astype(object).where(df.notna(), None).itertuples(index=False):
        ws.append(list(r))


def write_workbook(data: dict[str, pd.DataFrame], cfg: Config, path: Path) -> None:
    p, m = data["prospects"], data["markets"]
    m = m[m["prospects"] >= cfg.ranking["min_prospects"]]
    end = len(p) + 1
    col = {name: f"Prospects!${get_column_letter(i)}$2:${get_column_letter(i)}${end}"
           for i, name in enumerate(PROSPECT_COLUMNS, 1)}

    wb = Workbook()
    ws = wb.active
    ws.title = "Markets"
    _title(ws, "Where to sell first", "Counts are what volunteers have mapped so far: a minimum, not the market size.")
    _header(ws, 3, ["Market", "Prospects", *(s.capitalize() for s in SEGMENTS), "Total fit", "Rank",
                    "In a visit zone", "Places mapped", "Prospects per 1,000 mapped"])
    first, last = 4, 3 + len(m)
    for i, r in enumerate(m.itertuples(), first):
        ws.cell(i, 1, r.market)
        ws.cell(i, 2, f"=COUNTIFS({col['market']},A{i})")
        for j in range(len(SEGMENTS)):
            ws.cell(i, 3 + j, f"=COUNTIFS({col['market']},$A{i},{col['segment']},Weights!$A${4 + j})")
        ws.cell(i, 8, f"=SUMIFS({col['fit']},{col['market']},A{i})").number_format = "0.0"
        ws.cell(i, 9, f"=RANK(H{i},$H${first}:$H${last})")
        ws.cell(i, 10, f'=COUNTIFS({col["market"]},A{i},{col["zone"]},">0")')
        ws.cell(i, 11, int(r.mapped_facilities)).number_format = "#,##0"
        ws.cell(i, 12, f"=1000*B{i}/K{i}").number_format = "0"
    ws.freeze_panes = "B4"
    _widths(ws, [22, 11, 14, 14, 13, 11, 15, 10, 8, 12, 12, 16])

    ws = wb.create_sheet("Weights")
    _title(ws, "How well each customer type fits", "Judgement calls from 0 to 1. Change a yellow cell to re-rank.")
    _header(ws, 3, ["Segment", "Fit"])
    for i, s in enumerate(SEGMENTS, 4):
        ws.cell(i, 1, s)
        ws.cell(i, 2, cfg.weights[s]).fill = INPUT
    _widths(ws, [24, 10])

    ws = wb.create_sheet("Trip planner")
    _title(ws, "Will a field trip pay for itself?", "Yellow cells are examples to replace with your own numbers.")
    rows = [
        ("Market", m["market"].iloc[0], None), ("Visits per day", 6, "0"), ("Cost per day, rupees", 5000, "#,##0"),
        ("Visits that end in a sale", 0.03, "0.0%"), ("Device price, rupees (press report)", 59000, "#,##0"),
        ("Profit margin on the device", 0.4, "0%"),
    ]
    for i, (label, value, fmt) in enumerate(rows, 4):
        ws.cell(i, 1, label)
        c = ws.cell(i, 2, value)
        c.fill = INPUT
        if fmt:
            c.number_format = fmt
    picker = DataValidation(type="list", formula1=f"=Markets!$A${first}:$A${last}", allow_blank=False)
    ws.add_data_validation(picker)
    picker.add("B4")
    in_zones = f"=INDEX(Markets!$J${first}:$J${last},MATCH(B4,Markets!$A${first}:$A${last},0))"
    out = [
        ("Prospects in visit zones", in_zones, "0"),
        ("Days to visit them all", "=ROUNDUP(B11/B5,0)", "0"), ("Trip cost", "=B12*B6", "#,##0"),
        ("Expected sales", "=B11*B7", "0.0"), ("Expected profit after the trip", "=B14*B8*B9-B13", "#,##0;-#,##0"),
        ("Sales needed to cover the trip", "=B13/(B8*B9)", "0.0"),
        ("Close rate needed to break even", "=IF(B11=0,0,B16/B11)", "0.0%"),
    ]
    for i, (label, formula, fmt) in enumerate(out, 11):
        ws.cell(i, 1, label)
        ws.cell(i, 2, formula).number_format = fmt
    _widths(ws, [38, 18])

    ws = wb.create_sheet("Zones")
    _title(ws, "Groups of prospects to visit together",
           f"Everything in a zone is within {cfg.zones['radius_km']:g} km of its starting prospect.")
    _table(ws, data["zones"].round({"total_fit": 1, "lat": 5, "lon": 5}), 3)
    ws.freeze_panes = "A4"
    _widths(ws, [20, 8, 24, 12, 14, 10, 11, 11])

    ws = wb.create_sheet("Competitors")
    _title(ws, "Devices that measure muscle activity", "'Search listing' means the page could not be read in full.")
    _table(ws, data["competitors"], 3)
    _widths(ws, [24, 26, 12, 24, 10, 30, 10, 15, 50, 60])

    ws = wb.create_sheet("Data checks")
    _title(ws, "Data checks on this run", "A fail stops the run. A warning is reported and the run continues.")
    _table(ws, data["checks"], 3)
    _widths(ws, [24, 10, 10, 70])

    ws = wb.create_sheet("Prospects")
    sheet = p[PROSPECT_COLUMNS]
    _header(ws, 1, [c.replace("_", " ") for c in PROSPECT_COLUMNS])
    for i, r in enumerate(sheet.astype(object).where(sheet.notna(), None).itertuples(index=False), 2):
        values = list(r)
        values[4] = f"=VLOOKUP(D{i},Weights!$A$4:$B$8,2,FALSE)"
        ws.append(values)
        # Names come from a public map: keep any that start with = as text.
        for c in (3, 6, 7):
            if isinstance(values[c - 1], str) and values[c - 1].startswith("="):
                ws.cell(i, c).data_type = "s"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(PROSPECT_COLUMNS))}{end}"
    ws.freeze_panes = "A2"
    _widths(ws, [20, 7, 48, 16, 7, 22, 40, 11, 11, 46])
    wb.save(path)
