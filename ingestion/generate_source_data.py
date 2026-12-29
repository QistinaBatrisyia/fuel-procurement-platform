"""Fill source_procurement with MADE-UP data, including planted mistakes."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

from db import get_connection

random.seed(42)  # same "random" data every time
ORDER_COUNT = 600
START = date(2026, 1, 1)
PRICE_RISE_DATE = date(2026, 7, 1)
DATA_END = date(2026, 12, 15)  # later payments have not happened yet

STATIONS = [
    ("ST001", "Seri Maju Station", "Selangor", date(2015, 3, 1)),
    ("ST002", "Bukit Cahaya Station", "Selangor", date(2018, 6, 15)),
    ("ST003", "Taman Damai Station", "Kuala Lumpur", date(2012, 1, 10)),
    ("ST004", "Pantai Biru Station", "Penang", date(2019, 9, 1)),
    ("ST005", "Kampung Baiduri Station", "Johor", date(2016, 11, 20)),
    ("ST006", "Lembah Hijau Station", "Perak", date(2020, 2, 5)),
    ("ST007", "Sungai Permata Station", "Pahang", date(2014, 7, 30)),
    ("ST008", "Desa Kenanga Station", "Melaka", date(2021, 4, 12)),
]

SUPPLIERS = [
    ("SUP001", "Maju Pump Services", "Equipment", 30),
    ("SUP002", "Cahaya Security Systems", "Equipment", 30),
    ("SUP003", "Bersih Cleaning Supplies", "Cleaning", 14),
    ("SUP004", "Teguh Maintenance Works", "Maintenance", 30),
    ("SUP005", "Lestari Fuel Trading", "Fuel", 7),
]

# item_id, name, category, unit, base price, correct spend type, supplier
ITEMS = [
    ("IT001", "Fuel pump", "Equipment", "unit", 25000, "CAPEX", "SUP001"),
    ("IT002", "Security camera set", "Equipment", "set", 6000, "CAPEX", "SUP002"),
    ("IT003", "Air compressor", "Equipment", "unit", 8000, "CAPEX", "SUP001"),
    ("IT004", "Cleaning supplies", "Cleaning", "box", 120, "OPEX", "SUP003"),
    ("IT005", "Pump repair visit", "Maintenance", "visit", 450, "OPEX", "SUP004"),
    ("IT006", "Light replacement", "Maintenance", "unit", 85, "OPEX", "SUP004"),
    ("IT007", "RON95 fuel", "Fuel", "litre", 3, "INVENTORY", "SUP005"),
    ("IT008", "Diesel fuel", "Fuel", "litre", 4, "INVENTORY", "SUP005"),
]

QUANTITIES = {
    "Equipment": (1, 2),
    "Cleaning": (5, 30),
    "Maintenance": (1, 10),
    "Fuel": (10000, 30000),
}


def agreed_price(item, on_date):
    """Suppliers raise their prices by 5% on 1 July 2026."""
    rise = 1.05 if on_date >= PRICE_RISE_DATE else 1.00
    return round(item[4] * rise, 2)


def build_orders():
    """Choose what each order buys, and which mistake it gets (if any)."""
    mistakes = (
        ["missing_station"] * 8
        + ["negative_quantity"] * 5
        + ["wrong_spend_type"] * 25
        + ["price_above_agreed"] * 30
        + ["invoiced_more_than_received"] * 20
        + ["duplicate_invoice"] * 10
        + ["not_delivered"] * 15
        + ["late_delivery"] * 60
    )
    mistakes += [None] * (ORDER_COUNT - len(mistakes))
    random.shuffle(mistakes)

    orders = []
    for mistake in mistakes:
        item = random.choices(ITEMS, weights=[1, 2, 1, 6, 6, 5, 4, 4])[0]
        if mistake == "invoiced_more_than_received":
            item = random.choice([ITEMS[3], ITEMS[6], ITEMS[7]])
        orders.append({
            "item": item,
            "station_id": random.choice(STATIONS)[0],
            "order_date": START + timedelta(days=random.randint(0, 330)),
            "quantity": random.randint(*QUANTITIES[item[2]]),
            "mistake": mistake,
        })

    # 5 groups: one camera purchase split into 3 small orders in 3 days
    for group in range(5):
        first_day = START + timedelta(days=30 + group * 60)
        for day in range(3):
            orders.append({
                "item": ITEMS[1],
                "station_id": STATIONS[group][0],
                "order_date": first_day + timedelta(days=day),
                "quantity": 1,
                "mistake": "split_order",
            })
    return sorted(orders, key=lambda order: order["order_date"])


def build_rows(orders):
    """Turn each order into request, order, receipt and invoice rows."""
    requests, pos, receipts, invoices, planted = [], [], [], [], []

    for number, order in enumerate(orders, start=1):
        item, mistake = order["item"], order["mistake"]
        order_date, quantity = order["order_date"], order["quantity"]
        station_id, spend_type = order["station_id"], item[5]
        price = agreed_price(item, order_date)
        request_id, po_id = f"PR{number:05d}", f"PO{number:05d}"
        request_date = order_date - timedelta(days=random.randint(1, 5))
        due_date = order_date + timedelta(days=random.randint(5, 14))

        if mistake == "missing_station":
            station_id = None
        elif mistake == "negative_quantity":
            quantity = -quantity
        elif mistake == "wrong_spend_type":
            spend_type = "OPEX" if spend_type != "OPEX" else "CAPEX"
        elif mistake == "price_above_agreed":
            price = round(price * 1.10, 2)
        elif mistake == "split_order":
            spend_type = "OPEX"

        if mistake:
            planted.append((po_id, mistake))

        requests.append((request_id, station_id, item[0], spend_type, quantity,
                         price, request_date, "APPROVED", request_date))

        delivered = mistake != "not_delivered"
        pos.append((po_id, request_id, station_id, item[6], item[0], spend_type,
                    quantity, price, order_date, due_date,
                    "RECEIVED" if delivered else "OPEN", order_date))
        if not delivered:
            continue

        if mistake == "late_delivery":
            received_date = due_date + timedelta(days=random.randint(1, 20))
        else:
            received_date = due_date - timedelta(days=random.randint(0, 3))

        received = quantity
        if mistake == "invoiced_more_than_received":
            received = quantity - quantity // 5  # about 20% missing
        receipts.append((f"GR{number:05d}", po_id, received,
                         received_date, received_date))

        invoice_date = received_date + timedelta(days=random.randint(1, 5))
        paid_date = invoice_date + timedelta(days=random.randint(5, 30))
        paid_amount = round(quantity * price, 2)
        if paid_date > DATA_END:
            paid_date, paid_amount = None, None
        copies = 2 if mistake == "duplicate_invoice" else 1
        for copy in range(1, copies + 1):
            invoices.append((f"INV{number:05d}-{copy}", f"BILL-{number:05d}",
                             po_id, quantity, price, invoice_date, paid_date,
                             paid_amount, paid_date or invoice_date))

    return requests, pos, receipts, invoices, planted


def insert(conn, table, columns, rows):
    placeholders = ", ".join(["%s"] * len(columns.split(",")))
    with conn.cursor() as cur:
        cur.executemany(
            f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", rows
        )
    print(f"{table}: {len(rows)} rows")


def main():
    requests, pos, receipts, invoices, planted = build_rows(build_orders())

    with get_connection("source_procurement") as conn:
        conn.execute(
            "TRUNCATE invoices, goods_receipts, purchase_orders, "
            "purchase_requests, items, suppliers, stations"
        )
        insert(conn, "stations",
               "station_id, station_name, state, opened_date", STATIONS)
        insert(conn, "suppliers",
               "supplier_id, supplier_name, category, payment_terms_days",
               SUPPLIERS)
        insert(conn, "items", "item_id, item_name, item_category, unit",
               [item[:4] for item in ITEMS])
        insert(conn, "purchase_requests",
               "request_id, station_id, item_id, spend_type, quantity, "
               "estimated_unit_price, request_date, status, updated_at",
               requests)
        insert(conn, "purchase_orders",
               "po_id, request_id, station_id, supplier_id, item_id, "
               "spend_type, quantity, unit_price, order_date, due_date, "
               "status, updated_at", pos)
        insert(conn, "goods_receipts",
               "receipt_id, po_id, quantity_received, received_date, "
               "updated_at", receipts)
        insert(conn, "invoices",
               "invoice_id, invoice_number, po_id, quantity_invoiced, "
               "unit_price, invoice_date, paid_date, paid_amount, updated_at",
               invoices)

    # The answer key: which orders have a planted mistake
    Path("data").mkdir(exist_ok=True)
    with open("data/planted_mistakes.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["po_id", "mistake"])
        writer.writerows(planted)
    print(f"planted mistakes: {len(planted)}")


if __name__ == "__main__":
    main()
