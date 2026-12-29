"""Source 2: copy the Excel files into bronze."""
from pathlib import Path

from openpyxl import load_workbook

from bronze import load_to_bronze

FOLDER = Path("data/excel")

# file name, bronze table, columns that must be there
FILES = [
    ("supplier_price_list.xlsx", "excel_supplier_prices",
     ["supplier_name", "item_id", "item_name",
      "agreed_unit_price", "effective_from"]),
    ("station_budgets.xlsx", "excel_station_budgets",
     ["station_id", "spend_type", "quarter", "budget_amount"]),
]


def read_excel(path, expected_columns):
    workbook = load_workbook(path, read_only=True, data_only=True)
    header, *rows = workbook.active.iter_rows(values_only=True)
    workbook.close()

    missing = [name for name in expected_columns if name not in header]
    if missing:
        raise ValueError(f"{path.name} is missing columns: {missing}")

    # Keep only the columns we expect, and skip completely empty rows
    positions = [header.index(name) for name in expected_columns]
    return [
        [row[position] for position in positions]
        for row in rows
        if any(value is not None for value in row)
    ]


def main():
    for filename, table, columns in FILES:
        rows = read_excel(FOLDER / filename, columns)
        load_to_bronze(table, columns, rows, source=filename)


if __name__ == "__main__":
    main()
