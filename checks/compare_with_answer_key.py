"""Compare what the platform found with the mistakes we planted."""
import csv
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parents[1] / "ingestion"))
from db import get_connection  # noqa: E402

# check in the platform: planted mistakes it should find
EXPECTED = {
    "late": ["late_delivery", "not_delivered"],
    "price_above_agreed": ["price_above_agreed"],
    "invoiced_more_than_received": ["invoiced_more_than_received"],
    "duplicate_invoice": ["duplicate_invoice"],
    "wrong_spend_type": ["wrong_spend_type", "split_order"],
    "possible_split": ["split_order"],
    "rejected": ["missing_station", "negative_quantity"],
}


def main():
    with open("data/planted_mistakes.csv", newline="") as file:
        planted = [(row["po_id"], row["mistake"])
                   for row in csv.DictReader(file)]

    with get_connection("warehouse") as conn:
        found = conn.execute(
            "SELECT issue, po_id FROM gold.fct_order_issues "
            "UNION ALL SELECT 'rejected', row_key FROM silver.rejected_rows "
            "WHERE table_name = 'purchase_orders'"
        ).fetchall()

    mistakes_made = 0
    print(f"{'check':<30}{'planted':>8}{'found':>8}{'missed':>8}{'extra':>8}")
    for check, mistakes in EXPECTED.items():
        should_find = {po for po, mistake in planted if mistake in mistakes}
        did_find = {po for issue, po in found if issue == check}
        print(f"{check:<30}{len(should_find):>8}"
              f"{len(should_find & did_find):>8}"
              f"{len(should_find - did_find):>8}"
              f"{len(did_find - should_find):>8}")
        mistakes_made += len(should_find ^ did_find)

    # A non-zero exit tells GitHub that this check failed
    sys.exit(1 if mistakes_made else 0)


if __name__ == "__main__":
    main()
