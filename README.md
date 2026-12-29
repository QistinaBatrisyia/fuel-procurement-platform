# Fuel Station Procurement Data Platform

A data platform that brings together purchase orders, supplier prices, budgets
and fuel prices, so problems in fuel station purchasing are easier to find.

> **Status: in progress.** Stage 1 (loading all sources) is finished.
> Parts marked *planned* are not built yet.

## The problem

Orders sit in one system, while agreed prices and budgets sit in Excel files.
That makes three questions hard to answer:

1. Which purchase orders are late or cost more than agreed? *(buyer)*
2. Are stations within their CAPEX and OPEX budgets? *(finance analyst)*
3. Which orders look misclassified, and what should be done? *(finance analyst)*

## Architecture

```mermaid
flowchart LR
    A[(PostgreSQL<br>purchasing database)] --> P[Python loaders]
    B[Excel<br>prices and budgets] --> P
    C[data.gov.my<br>fuel prices] --> P
    P --> D[(Bronze<br>raw copy)]
    D -.-> E[(Silver<br>clean data)]
    E -.-> F[(Gold<br>star schema)]
    F -.-> G[Power BI]
```

Solid lines are built. Dotted lines are planned, using dbt for silver and gold,
Airflow for scheduling and Power BI for reporting.

## What is real and what is made up

| Data | Real or made up |
|---|---|
| Stations, suppliers, requests, orders, receipts, invoices | **Made up** by `generate_source_data.py` |
| Supplier price list and station budgets | **Made up** by `generate_excel_files.py` |
| Weekly fuel prices | **Real**, from data.gov.my |

No real company data, rules or thresholds are used. The fuel prices are retail
pump prices, so they are used as background and not as supplier costs.

The made-up data includes 188 orders with a planted mistake, such as late
deliveries, duplicate invoices and prices above the agreed price. The answer
key is in `data/planted_mistakes.csv`, so later checks can be measured
against it.

## What is loaded so far

| Source | Bronze tables | Rows |
|---|---|---|
| Purchasing database | 7 | 2,461 |
| Excel files | 2 | 85 |
| Fuel prices (on 30 Dec 2026) | 1 | 985 |

## How to run it

You need Docker Desktop, Python 3.13 and Git. These commands are for Windows
PowerShell.

1. Clone the repository and open the folder.
2. Copy `.env.example` to `.env` and choose your own password.
3. Run:

```powershell
docker compose up -d
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

# Make the made-up data
.venv\Scripts\python ingestion\generate_source_data.py
.venv\Scripts\python ingestion\generate_excel_files.py

# Load the three sources into bronze
.venv\Scripts\python ingestion\load_source_db.py
.venv\Scripts\python ingestion\load_excel.py
.venv\Scripts\python ingestion\load_fuel_api.py
```

## Design choices and trade-offs

| Choice | Why | Trade-off |
|---|---|---|
| Bronze stores every value as text | A messy value like `RM 6,000.00` cannot break the load | Silver has to convert the types |
| Each load replaces the whole table | Simple, and running it twice never creates duplicates | Slower as data grows, and keeps no history |
| Fuel prices fall back to the official CSV | The API was down for part of the build | Two routes to look after |
| Source and warehouse share one PostgreSQL server | Light enough for a laptop | A real company would keep them apart |

## Failures and fixes

**Fuel price API outage, 30 December 2026**

- **What happened:** the load stopped with a 30-second timeout.
- **How I found the cause:** I sent the smallest possible request, for 2 rows.
  It returned a server error page (HTTP 504), so the problem was not my code.
- **Fix:** the script now tries the API first, then the official CSV on a
  separate server. The `_source` column records which one was used.
- **Check:** when the API came back, both routes returned 985 rows with the
  same first and last dates.

## Limitations

- The business data is made up, so results show that the process works. They
  say nothing about a real business.
- Each purchase order has only one item.
- Loads are started by hand until Airflow is added.

## Data credit

Fuel prices: Ministry of Finance Malaysia, via
[data.gov.my](https://data.gov.my/data-catalogue/fuelprice), under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
