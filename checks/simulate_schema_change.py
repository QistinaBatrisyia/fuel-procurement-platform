"""Change the source table's columns on purpose, to test the loader.

add     a new 'currency' column appears
rename  'unit_price' is renamed to 'price'
undo    put everything back
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parents[1] / "ingestion"))
from db import get_connection  # noqa: E402


def has_column(conn, name):
    return conn.execute(
        "SELECT count(*) FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'purchase_orders' "
        "AND column_name = %s", [name]
    ).fetchone()[0] == 1


action = sys.argv[1] if len(sys.argv) > 1 else ""
if action not in ("add", "rename", "undo"):
    sys.exit("Choose one: add, rename or undo")

with get_connection("source_procurement") as conn:
    if action == "add":
        conn.execute("ALTER TABLE purchase_orders "
                     "ADD COLUMN IF NOT EXISTS currency TEXT DEFAULT 'MYR'")
    elif action == "rename" and has_column(conn, "unit_price"):
        conn.execute(
            "ALTER TABLE purchase_orders RENAME COLUMN unit_price TO price")
    elif action == "undo":
        if has_column(conn, "price"):
            conn.execute("ALTER TABLE purchase_orders "
                         "RENAME COLUMN price TO unit_price")
        conn.execute(
            "ALTER TABLE purchase_orders DROP COLUMN IF EXISTS currency")

if action == "undo":
    with get_connection("warehouse") as conn:
        conn.execute("ALTER TABLE bronze.db_purchase_orders "
                     "DROP COLUMN IF EXISTS currency")
print(f"Done: {action}")
