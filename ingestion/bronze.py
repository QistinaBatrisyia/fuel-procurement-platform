"""Shared code: save rows into the bronze layer exactly as they arrived."""
from psycopg import sql

from db import get_connection


def load_to_bronze(table, columns, rows, source):
    """Replace bronze.<table> with these rows. Every value is kept as text."""
    text_rows = [
        [None if value is None else str(value) for value in row] + [source]
        for row in rows
    ]
    target = sql.Identifier("bronze", table)
    all_columns = list(columns) + ["_source"]

    create = sql.SQL(
        "CREATE TABLE IF NOT EXISTS {} "
        "({}, _loaded_at TIMESTAMPTZ DEFAULT now())"
    ).format(target, sql.SQL(", ").join(
        sql.SQL("{} TEXT").format(sql.Identifier(name))
        for name in all_columns
    ))
    insert = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
        target,
        sql.SQL(", ").join(map(sql.Identifier, all_columns)),
        sql.SQL(", ").join(sql.Placeholder() * len(all_columns)),
    )

    # One transaction: if anything fails, the old rows stay untouched
    with get_connection("warehouse") as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS bronze")
        conn.execute(create)
        conn.execute(sql.SQL("TRUNCATE {}").format(target))
        with conn.cursor() as cur:
            cur.executemany(insert, text_rows)
    print(f"bronze.{table}: {len(text_rows)} rows")
