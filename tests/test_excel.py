"""The Excel loader should be strict about headings, not about values."""
import pytest
from openpyxl import Workbook

from load_excel import read_excel


def make_file(folder, rows):
    workbook = Workbook()
    for row in rows:
        workbook.active.append(row)
    path = folder / "test.xlsx"
    workbook.save(path)
    return path


def test_messy_values_are_kept(tmp_path):
    path = make_file(tmp_path, [["item", "price"], ["A", "RM 6,000.00"]])
    assert read_excel(path, ["item", "price"]) == [["A", "RM 6,000.00"]]


def test_empty_rows_are_skipped(tmp_path):
    path = make_file(tmp_path, [["item", "price"], ["A", 1],
                                [None, None], ["B", 2]])
    assert read_excel(path, ["item", "price"]) == [["A", 1], ["B", 2]]


def test_column_order_does_not_matter(tmp_path):
    path = make_file(tmp_path, [["price", "note", "item"], [1, "x", "A"]])
    assert read_excel(path, ["item", "price"]) == [["A", 1]]


def test_missing_heading_stops_the_load(tmp_path):
    path = make_file(tmp_path, [["item", "price (RM)"], ["A", 1]])
    with pytest.raises(ValueError, match="price"):
        read_excel(path, ["item", "price"])
