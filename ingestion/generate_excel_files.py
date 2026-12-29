"""Make two MADE-UP Excel files, with the kind of mistakes people make."""
import random
from datetime import date
from pathlib import Path

from openpyxl import Workbook

from generate_source_data import (
    ITEMS, PRICE_RISE_DATE, START, STATIONS, SUPPLIERS, agreed_price,
)

FOLDER = Path("data/excel")
QUARTERS = ["2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]
TYPICAL_BUDGET = {"CAPEX": 45000, "OPEX": 22000}  # invented amounts


def price_rows():
    supplier_names = {supplier[0]: supplier[1] for supplier in SUPPLIERS}
    rows = []
    for effective_from in (START, PRICE_RISE_DATE):
        for item in ITEMS:
            rows.append([supplier_names[item[6]], item[0], item[1],
                         agreed_price(item, effective_from), effective_from])

    # Planted mistakes
    rows[0][0] = "maju pump services "           # wrong case, extra space
    rows[3][0] = "Bersih Cleaning Suplies"       # misspelt supplier
    rows[1][3] = "RM 6,000.00"                   # price typed as text
    rows[12][4] = "01/07/2026"                   # date typed as text
    rows.append(list(rows[5]))                   # same row twice
    rows.append(["Teguh Maintenance Works", "IT005", "Pump repair visit",
                 None, date(2026, 10, 1)])       # price missing
    return rows


def budget_rows():
    rng = random.Random(7)
    rows = []
    for station in STATIONS:
        for spend_type, typical in TYPICAL_BUDGET.items():
            for quarter in QUARTERS:
                amount = round(typical * rng.uniform(0.8, 1.4), -2)
                rows.append([station[0], spend_type, quarter, amount])

    # Planted mistakes
    rows[4][1] = "opex "                                 # wrong case, space
    rows[10][3] = f"RM {rows[10][3]:,.2f}"               # typed as text
    rows.append(list(rows[20]))                          # same row twice
    rows.append(["ST003", "CAPEX", "2026-Q2", -5000])    # negative budget
    rows.append([None, "OPEX", "2026-Q3", 20000])        # station missing
    return rows


def save(filename, sheet_name, header, rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_name
    sheet.append(header)
    for row in rows:
        sheet.append(row)
    workbook.save(FOLDER / filename)
    print(f"{filename}: {len(rows)} rows")


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    save("supplier_price_list.xlsx", "Prices",
         ["supplier_name", "item_id", "item_name",
          "agreed_unit_price", "effective_from"], price_rows())
    save("station_budgets.xlsx", "Budgets",
         ["station_id", "spend_type", "quarter", "budget_amount"],
         budget_rows())
