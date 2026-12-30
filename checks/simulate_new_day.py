"""Pretend a new day happened: add 2 orders and change 1 old order."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parents[1] / "ingestion"))
from db import get_connection  # noqa: E402

NEW_ORDERS = [
    ("PO90001", "ST001", "SUP003", "IT004", "OPEX", 10, 126),
    ("PO90002", "ST002", "SUP004", "IT005", "OPEX", 2, 472.50),
]

with get_connection("source_procurement") as conn:
    for order in NEW_ORDERS:
        conn.execute(
            "INSERT INTO purchase_orders (po_id, station_id, supplier_id, "
            "item_id, spend_type, quantity, unit_price, order_date, "
            "due_date, status, updated_at) VALUES (%s, %s, %s, %s, %s, %s, "
            "%s, '2026-12-14', '2026-12-24', 'OPEN', now()) "
            "ON CONFLICT (po_id) DO NOTHING", order
        )
    conn.execute(
        "UPDATE purchase_orders SET due_date = '2026-12-31', "
        "updated_at = now() WHERE po_id = 'PO00100'"
    )
print("Added PO90001 and PO90002, and changed the due date of PO00100")
