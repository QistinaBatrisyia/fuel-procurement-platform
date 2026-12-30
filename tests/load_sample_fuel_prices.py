"""Load a small saved sample, so tests do not depend on a live website."""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.append(str(HERE.parent / "ingestion"))
from bronze import load_to_bronze  # noqa: E402

with open(HERE / "data/fuel_prices_sample.csv", newline="") as file:
    header, *rows = csv.reader(file)
load_to_bronze("api_fuel_prices", header, rows, source="test sample")
