"""Source 1: copy the purchasing database into bronze.

Normal run: only orders that are new or changed since the last load.
Full run:   python load_source_db.py --full   reloads everything.
"""
import sys

from psycopg import sql

from bronze import latest_update, load_to_bronze
from db import get_connection

# Small lists: replace the whole table every time
SMALL_TABLES = ["stations", "suppliers", "items"]

# Growing tables and their keys: load only what is new or changed
GROWING_TABLES = {
    "purchase_requests": "request_id",
    "purchase_orders": "po_id",
    "goods_receipts": "receipt_id",
    "invoices": "invoice_id",
}


def copy_table(conn, table, key=None, since=None):
    query = sql.SQL("SELECT * FROM {}").format(sql.Identifier(table))
    values = []
    if since is not None:
        # >= and not >, so rows saved at the same moment are never missed
        query += sql.SQL(" WHERE updated_at >= %s")
        values = [since]

    cursor = conn.execute(query, values)
    columns = [column.name for column in cursor.description]
    load_to_bronze(f"db_{table}", columns, cursor.fetchall(),
                   source=f"source_procurement.{table}",
                   key=key if since is not None else None)


def main():
    full_load = "--full" in sys.argv
    with get_connection("source_procurement") as conn:
        for table in SMALL_TABLES:
            copy_table(conn, table)
        for table, key in GROWING_TABLES.items():
            since = None if full_load else latest_update(f"db_{table}")
            copy_table(conn, table, key, since)


if __name__ == "__main__":
    main()
