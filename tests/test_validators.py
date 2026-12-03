"""Tests for regular expression validators (Member 2)."""

from validators import (
    validate_crop_code,
    validate_date,
    validate_email,
    validate_farmer_id,
    validate_farmer_payload,
    validate_market_payload,
    validate_phone,
)


def test_regex_primitives():
    assert validate_farmer_id("FRM-1001")
    assert not validate_farmer_id("FARM-10")

    assert validate_phone("+919876543210")
    assert validate_phone("9876543210")
    assert not validate_phone("12345")

    assert validate_email("farmer@agri.in")
    assert not validate_email("bad-email")

    assert validate_crop_code("RIC-101")
    assert validate_crop_code("MAIZ-103")
    assert not validate_crop_code("r1")

    assert validate_date("2026-03-28")
    assert not validate_date("2026-02-30")


def test_payload_validators():
    ok, errors = validate_farmer_payload(
        {
            "farmer_id": "FRM-1099",
            "name": "Sita Devi",
            "phone": "9876543210",
            "email": "sita@agri.in",
            "village": "Niphad",
            "district": "Nashik",
            "state": "Maharashtra",
        }
    )
    assert ok and errors == []

    bad_ok, bad_errors = validate_market_payload(
        {
            "price_id": "BAD",
            "crop_code": "12",
            "crop_name": "",
            "market_name": "Mandi",
            "state": "MH",
            "price_per_quintal": "-100",
            "arrivals_tonnes": "10",
            "recorded_date": "2026-99-99",
        }
    )
    assert not bad_ok
    assert len(bad_errors) >= 4
