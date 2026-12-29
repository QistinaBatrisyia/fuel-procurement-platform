CREATE TABLE IF NOT EXISTS stations (
    station_id    TEXT PRIMARY KEY,
    station_name  TEXT NOT NULL,
    state         TEXT,
    opened_date   DATE
);

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id         TEXT PRIMARY KEY,
    supplier_name       TEXT NOT NULL,
    category            TEXT,
    payment_terms_days  INTEGER
);