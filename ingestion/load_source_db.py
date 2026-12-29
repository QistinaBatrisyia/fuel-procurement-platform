"""Source 1: copy the purchasing database into bronze."""
from psycopg import sql

from bronze import load_to_bronze
from db import get_connection

TABLES = [
    "stations",
    "suppliers",
    "items",
    "purchase_requests",
    "purchase_orders",
    "goods_receipts",
    "invoices",
]


def main():
    with get_connection("source_procurement") as conn:
        for table in TABLES:
            cursor = conn.execute(
                sql.SQL("SELECT * FROM {}").format(sql.Identifier(table))
            )
            columns = [column.name for column in cursor.description]
            load_to_bronze(f"db_{table}", columns, cursor.fetchall(),
                           source=f"source_procurement.{table}")


if __name__ == "__main__":
    main()
