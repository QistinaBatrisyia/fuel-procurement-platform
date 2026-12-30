"""Run every reliability test, then put the data back as it was."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.append(str(ROOT / "ingestion"))
from db import get_connection  # noqa: E402

results = []


def run(*command):
    """Run one of our scripts and return its result."""
    return subprocess.run([sys.executable, *command], cwd=ROOT,
                          capture_output=True, text=True)


def ask(query):
    with get_connection("warehouse") as conn:
        return conn.execute(query).fetchone()


def check(name, passed):
    results.append(passed)
    print(f"{'PASS' if passed else 'FAIL'}  {name}")


def reset():
    run("checks/simulate_schema_change.py", "undo")
    run("ingestion/generate_source_data.py")
    return run("ingestion/load_source_db.py", "--full")


ROWS = ("SELECT count(*), count(DISTINCT po_id) "
        "FROM bronze.db_purchase_orders")


def main():
    reset()
    check("Full load brings in 615 orders", ask(ROWS) == (615, 615))

    run("ingestion/load_source_db.py")
    check("Running again creates no duplicates", ask(ROWS) == (615, 615))

    run("checks/simulate_new_day.py")
    run("ingestion/load_source_db.py")
    check("A new day adds 2 orders, giving 617", ask(ROWS) == (617, 617))
    due_date = ask("SELECT due_date FROM bronze.db_purchase_orders "
                   "WHERE po_id = 'PO00100'")[0]
    check("A changed order is updated", due_date == "2026-12-31")

    run("checks/simulate_schema_change.py", "add")
    load = run("ingestion/load_source_db.py")
    check("A new column is added and reported",
          load.returncode == 0 and "NEW COLUMN 'currency'" in load.stdout)

    before = ask(ROWS)
    run("checks/simulate_schema_change.py", "rename")
    load = run("ingestion/load_source_db.py")
    check("A missing column stops the load",
          load.returncode != 0 and "['unit_price']" in load.stderr)
    check("The old rows stay safe after that failure", ask(ROWS) == before)


if __name__ == "__main__":
    try:
        main()
    finally:
        reset()
        check("Everything is back to 615 orders", ask(ROWS) == (615, 615))
        print(f"\n{sum(results)} of {len(results)} passed")
    sys.exit(0 if all(results) else 1)
