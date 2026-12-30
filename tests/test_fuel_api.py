"""The fuel price loader should survive an API outage."""
import pytest
import requests

import load_fuel_api

CSV = (b"series_type,date,ron95,ron97,diesel,ron95_budi95\n"
       b"level,2017-03-30,2.13,2.41,2.11,\n")


def reply(status, body):
    response = requests.Response()
    response.status_code = status
    response._content = body
    return response


def test_api_is_used_when_it_works(monkeypatch):
    body = b'[{"date": "2026-12-24", "ron95": 3.37}]'
    monkeypatch.setattr(requests, "get", lambda *a, **k: reply(200, body))
    records, source = load_fuel_api.fetch_prices()
    assert source == "data.gov.my API"
    assert records[0]["ron95"] == 3.37


def test_csv_is_used_when_the_api_times_out(monkeypatch):
    def fake_get(url, **kwargs):
        if url == load_fuel_api.API_URL:
            raise requests.ReadTimeout()
        return reply(200, CSV)

    monkeypatch.setattr(requests, "get", fake_get)
    records, source = load_fuel_api.fetch_prices()
    assert source == "data.gov.my CSV"
    assert records[0]["ron95"] == "2.13"
    assert records[0]["ron95_budi95"] is None  # an empty cell is not ""


def test_load_stops_when_both_are_down(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: reply(504, b""))
    with pytest.raises(requests.HTTPError):
        load_fuel_api.fetch_prices()
