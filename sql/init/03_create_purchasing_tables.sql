CREATE TABLE IF NOT EXISTS items (
    item_id        TEXT PRIMARY KEY,
    item_name      TEXT NOT NULL,
    item_category  TEXT,
    unit           TEXT
);

CREATE TABLE IF NOT EXISTS purchase_requests (
    request_id            TEXT PRIMARY KEY,
    station_id            TEXT REFERENCES stations (station_id),
    item_id               TEXT REFERENCES items (item_id),
    spend_type            TEXT,
    quantity              NUMERIC(12, 2),
    estimated_unit_price  NUMERIC(12, 2),
    request_date          DATE,
    status                TEXT,
    updated_at            TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    po_id        TEXT PRIMARY KEY,
    request_id   TEXT REFERENCES purchase_requests (request_id),
    station_id   TEXT REFERENCES stations (station_id),
    supplier_id  TEXT REFERENCES suppliers (supplier_id),
    item_id      TEXT REFERENCES items (item_id),
    spend_type   TEXT,
    quantity     NUMERIC(12, 2),
    unit_price   NUMERIC(12, 2),
    order_date   DATE,
    due_date     DATE,
    status       TEXT,
    updated_at   TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS goods_receipts (
    receipt_id         TEXT PRIMARY KEY,
    po_id              TEXT REFERENCES purchase_orders (po_id),
    quantity_received  NUMERIC(12, 2),
    received_date      DATE,
    updated_at         TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS invoices (
    invoice_id         TEXT PRIMARY KEY,
    invoice_number     TEXT,
    po_id              TEXT REFERENCES purchase_orders (po_id),
    quantity_invoiced  NUMERIC(12, 2),
    unit_price         NUMERIC(12, 2),
    invoice_date       DATE,
    paid_date          DATE,
    paid_amount        NUMERIC(12, 2),
    updated_at         TIMESTAMPTZ DEFAULT now()
);