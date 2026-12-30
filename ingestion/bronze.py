"""Shared code: save rows into the bronze layer exactly as they arrived."""
from psycopg import sql

from db import get_connection


def match_columns(conn, table, target, columns):
    """Add columns that are new. Stop if a column has disappeared."""
    existing = {row[0] for row in conn.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'bronze' AND table_name = %s", [table]
    )} - {"_source", "_loaded_at"}

    missing = existing - set(columns)
    if missing:
        raise ValueError(
            f"bronze.{table}: the source no longer has {sorted(missing)}. "
            "Nothing was loaded. Check if it was renamed or removed."
        )
    for name in columns:
        if name not in existing:
            conn.execute(sql.SQL("ALTER TABLE {} ADD COLUMN {} TEXT").format(
                target, sql.Identifier(name)))
            print(f"bronze.{table}: NEW COLUMN '{name}' was added")


def load_to_bronze(table, columns, rows, source, key=None):
    """Save rows into bronze.<table>. Every value is kept as text.

    Without a key: replace the whole table.
    With a key: replace only the rows that have the same key, so running
    the same load twice never creates duplicates.
    """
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
        match_columns(conn, table, target, columns)
        if key is None:
            conn.execute(sql.SQL("TRUNCATE {}").format(target))
        else:
            position = list(columns).index(key)
            conn.execute(
                sql.SQL("DELETE FROM {} WHERE {} = ANY(%s)").format(
                    target, sql.Identifier(key)),
                [[row[position] for row in text_rows]],
            )
        with conn.cursor() as cur:
            cur.executemany(insert, text_rows)
    print(f"bronze.{table}: {len(text_rows)} rows loaded")


def latest_update(table):
    """The newest updated_at already in bronze, or None if there is none."""
    with get_connection("warehouse") as conn:
        exists = conn.execute(
            "SELECT to_regclass(%s) IS NOT NULL", [f"bronze.{table}"]
        ).fetchone()[0]
        if not exists:
            return None
        return conn.execute(
            sql.SQL("SELECT max(updated_at::timestamptz) FROM {}").format(
                sql.Identifier("bronze", table))
        ).fetchone()[0]
