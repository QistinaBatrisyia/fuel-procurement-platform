"""The made-up data should be predictable."""
from datetime import date

from generate_source_data import ITEMS, agreed_price

FUEL_PUMP = ITEMS[0]


def test_price_before_the_rise():
    assert agreed_price(FUEL_PUMP, date(2026, 6, 30)) == 25000


def test_price_from_the_first_day_of_the_rise():
    assert agreed_price(FUEL_PUMP, date(2026, 7, 1)) == 26250
