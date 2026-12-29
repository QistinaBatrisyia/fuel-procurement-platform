"""Source 3: copy REAL weekly fuel prices from data.gov.my into bronze.

Tries the API first. If the API is down, uses the official CSV file instead.
"""
import csv
import io

import requests

from bronze import load_to_bronze

API_URL = "https://api.data.gov.my/data-catalogue"
CSV_URL = "https://storage.data.gov.my/commodities/fuelprice.csv"
LIMIT = 10000  # far more than the dataset has, so nothing is cut off
REQUIRED = {"date", "series_type", "ron95", "ron97", "diesel"}


def fetch_from_api():
    response = requests.get(
        API_URL,
        params={"id": "fuelprice", "sort": "date", "limit": LIMIT},
        timeout=30,
    )
    response.raise_for_status()  # stop here if the API returned an error
    records = response.json()
    if len(records) >= LIMIT:
        raise ValueError("Limit reached, so some records may be missing")
    return records


def fetch_from_csv():
    response = requests.get(CSV_URL, timeout=60)
    response.raise_for_status()
    text = response.content.decode("utf-8-sig")
    # An empty cell becomes None, the same as a null from the API
    return [
        {name: value or None for name, value in row.items()}
        for row in csv.DictReader(io.StringIO(text))
    ]


def fetch_prices():
    try:
        return fetch_from_api(), "data.gov.my API"
    except requests.RequestException as error:
        print(f"API failed ({type(error).__name__}), using the CSV instead")
        return fetch_from_csv(), "data.gov.my CSV"


def main():
    records, source = fetch_prices()
    if not records:
        raise ValueError("No fuel prices were returned")
    missing = REQUIRED - set(records[0])
    if missing:
        raise ValueError(f"Fuel prices are missing columns: {missing}")

    columns = list(records[0])
    rows = [[record.get(name) for name in columns] for record in records]
    load_to_bronze("api_fuel_prices", columns, rows, source=source)

    dates = [record["date"] for record in records]
    print(f"source: {source}, dates: {min(dates)} to {max(dates)}")


if __name__ == "__main__":
    main()
