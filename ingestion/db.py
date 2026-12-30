import os

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection(database):
    # On the laptop: 127.0.0.1, port 5433. Inside Docker, Airflow sets both.
    return psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        port=os.environ.get("POSTGRES_PORT", "5433"),
        dbname=database,
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


if __name__ == "__main__":
    for database in ("source_procurement", "warehouse"):
        with get_connection(database) as conn:
            row = conn.execute(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = 'public'"
            ).fetchone()
            print(f"{database}: connected, {row[0]} tables")
