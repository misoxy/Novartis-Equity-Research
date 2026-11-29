"""Recalculate the Excel model in each scenario and compare it with the Python model.

    python src/check_workbook.py

LibreOffice is not needed: the `formulas` package evaluates the workbook formulas in Python.
For each scenario the script sets Assumptions!B3, recalculates every sheet, and reports the Excel
value per share, the Python value per share and the 'All checks pass' cell from Model Checks.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import formulas
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "financial_model" / "Novartis_Valuation.xlsx"


def find_cell(ws, label: str, col: str = "B") -> str:
    for row in ws.iter_rows(min_col=1, max_col=1):
        c = row[0]
        if isinstance(c.value, str) and c.value.startswith(label):
            return f"{col}{c.row}"
    raise KeyError(label)


def value(sol: dict, book: str, sheet: str, cell: str):
    key = f"'[{book}]{sheet.upper()}'!{cell}"
    v = sol[key].value
    return v[0, 0] if hasattr(v, "shape") else v


def main() -> int:
    wb = openpyxl.load_workbook(BOOK)
    vps_cell = find_cell(wb["DCF"], "Value per share (USD)")
    rating_cell = find_cell(wb["DCF"], "Rating (BUY above +10%, SELL below -10%)")
    checks_cell = find_cell(wb["Model Checks"], "All checks pass")
    growth_cell = find_cell(wb["Reverse DCF"], "Terminal growth implied by the share price")
    sc = pd.read_csv(ROOT / "data" / "processed" / "valuation_scenarios.csv").set_index("scenario")
    python, python_g = sc["value_per_share"], sc["implied_terminal_growth"]
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        for code, name in [(1, "Bear"), (2, "Base"), (3, "Bull")]:
            wb["Assumptions"]["B3"] = code
            path = Path(tmp) / f"check_{name.lower()}.xlsx"
            wb.save(path)
            sol = formulas.ExcelModel().loads(str(path)).finish().calculate()
            excel_v = float(value(sol, path.name, "DCF", vps_cell))
            rating = value(sol, path.name, "DCF", rating_cell)
            checks = bool(value(sol, path.name, "Model Checks", checks_cell))
            excel_g = float(value(sol, path.name, "Reverse DCF", growth_cell))
            diff = excel_v - python[name]
            g_diff = excel_g - python_g[name]
            ok &= abs(diff) < 0.05 and abs(g_diff) < 0.0001 and checks
            print(f"{name:5s}  Excel {excel_v:8.2f}  Python {python[name]:8.2f}  difference {diff:+.4f}  "
                  f"implied growth {excel_g:.4%} vs {python_g[name]:.4%}  rating {rating}  all checks pass: {checks}")
    print("Excel and Python reconcile" if ok else "MISMATCH: see above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
