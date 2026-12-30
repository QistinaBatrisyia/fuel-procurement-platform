# Fuel Station Procurement Data Platform

[![Tests](https://github.com/QistinaBatrisyia/fuel-procurement-platform/actions/workflows/tests.yml/badge.svg)](https://github.com/QistinaBatrisyia/fuel-procurement-platform/actions/workflows/tests.yml)

A data platform that brings together purchase orders, supplier prices, budgets
and fuel prices, so problems in fuel station purchasing are easier to find.

> **Status: in progress.** Loading, cleaning, the star schema, reliability
> checks, scheduling and automatic tests are finished. The Power BI report and
> the Databricks comparison are planned.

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
    D --> E[(Silver<br>clean data)]
    E --> F[(Gold<br>star schema)]
    R[Rule tables] --> F
    F -.-> G[Power BI]
    H[Airflow<br>schedule, retries, alerts] --> P
    H --> D
```

Solid lines are built. Dotted lines are planned. Python loads bronze, and dbt
builds and tests silver and gold. Airflow runs both every day at 7 am, retries
failed loads, records every task in `ops.run_log` and sends a Telegram alert
when a task has failed for good.

This map from the dbt documentation shows how the tables connect. Green is
bronze, grey is silver, purple is rule tables and brown is gold.

![dbt lineage map](docs/images/dbt_lineage.png)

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

## Results so far

All business figures below come from made-up data.

**1. Late or above the agreed price?** 75 orders are late, and 30 cost more
than agreed, by RM 88,772.66 in total.

**2. Within budget?** OPEX looks badly overspent until the spend types are
corrected:

| OPEX for 2026 | Amount (RM) | Share of budget |
|---|---|---|
| Budget | 768,000.00 | |
| Orders as recorded | 1,296,295.95 | 169% |
| Orders after applying the spend type rules | 617,830.25 | 80% |

Some stations still go over in single quarters.

**3. Misclassified?** 40 orders have a spend type that does not match the
rules. The platform flags them and suggests an action, and a person decides.

### Checked against the answer key

| Check | Planted | Found | Missed | False alarms |
|---|---|---|---|---|
| Late or not delivered | 75 | 75 | 0 | 0 |
| Price above agreed | 30 | 30 | 0 | 0 |
| Invoiced more than received | 20 | 20 | 0 | 0 |
| Duplicate invoice | 10 | 10 | 0 | 0 |
| Wrong spend type | 40 | 40 | 0 | 0 |
| Possible split order | 15 | 15 | 0 | 0 |
| Rejected orders | 13 | 13 | 0 | 0 |

The 15 split orders also have the wrong spend type, so they count in both
rows. I planted these mistakes and also wrote the checks, so a perfect score
shows that the logic works as designed. Real data would be messier.

### Scheduling

A full run in Airflow took between 21.6 and 43 seconds on my laptop (4 cores,
16 GB of memory).

### Reliability

`checks/check_reliability.py` changes the source on purpose and checks what the
loader does. All 8 checks pass.

| Situation | What the loader does |
|---|---|
| Nothing is new | Reads only the latest rows again, with no duplicates |
| New or changed orders | Loads only those rows and updates the old version |
| A new column appears | Adds it to bronze and reports it |
| A column disappears or is renamed | Stops, names the column and keeps the old rows |

### Automatic tests

Every push makes GitHub build the whole project on a new, empty database:

1. 11 Python tests, such as an API outage and a missing Excel heading
2. Create the tables and load all sources
3. Build silver and gold, with 55 dbt tests
4. Compare the results with the answer key
5. Run the 8 reliability checks

If any step fails, the push gets a red cross.

## What is loaded

| Source | Bronze tables | Rows |
|---|---|---|
| Purchasing database | 7 | 2,461 |
| Excel files | 2 | 85 |
| Fuel prices (on 30 Dec 2026) | 1 | 985 |

## How to run it

You need Docker Desktop, Python 3.13 and Git. These commands are for Windows
PowerShell.

1. Clone the repository and open the folder.
2. Copy `.env.example` to `.env` and choose your own password. The Telegram
   lines can stay empty.
3. Run:

```powershell
docker compose up -d --wait postgres
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

# Make the made-up data
.venv\Scripts\python ingestion\generate_source_data.py
.venv\Scripts\python ingestion\generate_excel_files.py

# Load the three sources into bronze
.venv\Scripts\python ingestion\load_source_db.py
.venv\Scripts\python ingestion\load_excel.py
.venv\Scripts\python ingestion\load_fuel_api.py

# Build and test silver and gold, then compare with the answer key
.\run_dbt.cmd build
.venv\Scripts\python checks\compare_with_answer_key.py

# Optional: run it all from Airflow instead (http://localhost:8081)
# Turn on the switch beside fuel_procurement to start it
docker compose up -d --build

# Optional: run the Python tests
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest

# Optional: test the loader, then rebuild silver and gold
.venv\Scripts\python checks\check_reliability.py
.\run_dbt.cmd build
```

## Design choices and trade-offs

| Choice | Why | Trade-off |
|---|---|---|
| Bronze stores every value as text | A messy value like `RM 6,000.00` cannot break the load | Silver has to convert the types |
| Orders, receipts and invoices load only new or changed rows, using `updated_at` | Avoids copying everything each time | Deleted rows are not noticed until a full reload (`--full`) |
| The loader reads the last saved moment again | Rows saved at the same moment are never missed | A few rows are loaded twice, but replaced and not doubled |
| Small lists, Excel files and fuel prices are replaced each time | They are small, so this is simpler | Would be slow if they grew a lot |
| Rules are in tables (`transform/seeds`), not in code | Finance can read and change them | Someone has to keep them up to date |
| Rejected rows are kept with a reason | Nothing disappears without an explanation | Someone has to review the list |
| Repeated bills are flagged, not removed | Paying twice is a real problem to show | Quantity checks have to leave them out |
| Orders use the price valid on the order date | A later price rise does not change old results | The price list needs a start date for each price |
| Reviews are cancelled if the order amount changes | An old approval cannot hide a new problem | Some orders are reviewed twice |
| Tests use a small saved sample of fuel prices | A website outage cannot fail the tests | They do not notice if the live API changes |
| Package versions are fixed in `requirements.txt` | The project installs the same way everywhere | They have to be updated by hand |
| Airflow runs in one container, without Redis or separate workers | Fits on a laptop | Cannot spread work over several computers |
| dbt and the loaders have their own Python environment inside the Airflow image | Their packages cannot clash with Airflow's | A larger image |
| Alerts are sent only after the last retry | Problems that fix themselves do not disturb anyone | The alert comes a few minutes later |
| Fuel prices fall back to the official CSV | The API was down for part of the build | Two routes to look after |
| Source and warehouse share one PostgreSQL server | Light enough for a laptop | A real company would keep them apart |

## Failures and fixes

### Real failure: fuel price API outage, 30 December 2026

- **What happened:** the load stopped with a 30-second timeout.
- **How I found the cause:** I sent the smallest possible request, for 2 rows.
  It returned a server error page (HTTP 504), so the problem was not my code.
- **Fix:** the script now tries the API first, then the official CSV on a
  separate server. The `_source` column records which one was used.
- **Check:** when the API came back, both routes returned 985 rows with the
  same first and last dates.

### Failures I caused on purpose, 31 December 2026

| What broke | How it showed up | Fix |
|---|---|---|
| The database renamed `unit_price` to `price` | `load_source_db` failed twice and named the missing column | Restored the column while Airflow was still retrying, so the 3rd attempt worked |
| Someone renamed a heading in the Excel price list | `load_excel` failed 3 times, dbt was held back and Telegram sent an alert | Restored the file from Git and ran it again |
| A new item type (solar panel) had no spend type rule | All loads worked, but a dbt test failed and Telegram sent an alert | Added a rule to `spend_type_rules.csv`, with no code change |

![Airflow after the Excel failure](docs/images/airflow_failure.png)

**What I learned:** waiting can fix a website that is down, but not wrong data.
So the loads retry, and the dbt step does not.

You can repeat these with `checks/cause_failure.py`.

## Limitations

- The business data is made up, so results show that the process works. They
  say nothing about a real business.
- Each purchase order has only one item.
- "Actual" spending means the value of orders placed, not money paid.
- Overdue orders are measured on 15 December 2026, when the made-up data ends.
- Orders without a station are rejected, so they are missing from the budgets.
- Fuel prices are cleaned but not used in a report yet.
- Bronze keeps the latest version of each row, not every past version.
- New rows are only found if the source keeps `updated_at` correct.
- The schedule only runs while my laptop and Docker are on.
- The GitHub tests do not start Airflow itself.
- Airflow has no login page. That is only acceptable because its port is open
  to this laptop alone.

## Data credit

Fuel prices: Ministry of Finance Malaysia, via
[data.gov.my](https://data.gov.my/data-catalogue/fuelprice), under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
