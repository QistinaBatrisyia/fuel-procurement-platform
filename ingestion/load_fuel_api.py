"""Source 3: copy REAL weekly fuel prices from data.gov.my into bronze."""
import requests

from bronze import load_to_bronze

URL = "https://api.data.gov.my/data-catalogue"
LIMIT = 10000  # far more than the dataset has, so nothing is cut off


def fetch_prices():
    response = requests.get(
        URL,
        params={"id": "fuelprice", "sort": "date", "limit": LIMIT},
        timeout=30,
    )
    response.raise_for_status()  # stop here if the API returned an error
    records = response.json()

    if not records:
        raise ValueError("The API returned no records")
    if len(records) >= LIMIT:
        raise ValueError("Limit reached, so some records may be missing")
    return records


def main():
    records = fetch_prices()
    columns = list(records[0])
    rows = [[record.get(name) for name in columns] for record in records]
    load_to_bronze("api_fuel_prices", columns, rows, source="data.gov.my")
    print(f"dates: {records[0]['date']} to {records[-1]['date']}")


if __name__ == "__main__":
    main()
