"""Break the pipeline on purpose, to practise finding and fixing problems.

1  the purchasing system renames a column
2  someone renames a heading in the Excel price list
3  a new kind of item appears that has no spend type rule
"""
import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).parents[1]
sys.path.append(str(ROOT / "ingestion"))
from db import get_connection  # noqa: E402

PRICE_LIST = ROOT / "data/excel/supplier_price_list.xlsx"


def rename_database_column():
    subprocess.run([sys.executable, "checks/simulate_schema_change.py",
                    "rename"], cwd=ROOT, check=True)


def rename_excel_heading():
    workbook = load_workbook(PRICE_LIST)
    for cell in workbook.active[1]:
        if cell.value == "agreed_unit_price":
            cell.value = "price (RM)"
    workbook.save(PRICE_LIST)


def add_item_without_rule():
    with get_connection("source_procurement") as conn:
        conn.execute(
            "INSERT INTO items VALUES "
            "('IT009', 'Solar panel', 'Energy', 'unit') "
            "ON CONFLICT (item_id) DO NOTHING"
        )


FAILURES = {
    "1": rename_database_column,
    "2": rename_excel_heading,
    "3": add_item_without_rule,
}

choice = sys.argv[1] if len(sys.argv) > 1 else ""
if choice not in FAILURES:
    sys.exit("Choose a failure: 1, 2 or 3")
FAILURES[choice]()
print(f"Failure {choice} is ready. Now click Trigger in Airflow")
