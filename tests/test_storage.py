"""Tests for CSV, JSON, Text, Pickle, and Struct Binary storage (Member 2)."""

from storage.binary_store import (
    load_market_struct,
    load_pickle,
    save_market_struct,
    save_pickle,
)
from storage.csv_store import read_csv_records, write_csv_records
from storage.json_store import read_json_records, write_json_records
from storage.text_store import read_text_summary, write_text_summary


def test_all_four_storage_formats(tmp_path):
    rows = [
        {
            "price_id": "PRC-5001",
            "crop_code": "RIC-101",
            "crop_name": "Paddy (Rice)",
            "market_name": "Thanjavur Mandi",
            "state": "Tamil Nadu",
            "price_per_quintal": 2320.0,
            "arrivals_tonnes": 160.0,
            "recorded_date": "2026-03-28",
            "source": "test",
        }
    ]
    dataset = {"market_prices": rows}

    # CSV
    csv_path = write_csv_records(tmp_path / "prices.csv", list(rows[0].keys()), rows)
    assert read_csv_records(csv_path)[0]["crop_code"] == "RIC-101"

    # JSON
    json_path = write_json_records(tmp_path / "data.json", dataset)
    assert read_json_records(json_path)["market_prices"][0]["price_id"] == "PRC-5001"

    # TXT
    txt_path = write_text_summary(tmp_path / "summary.txt", dataset)
    assert "PRC-5001" in read_text_summary(txt_path)

    # Pickle binary
    pkl_path = save_pickle(tmp_path / "data.pkl", dataset)
    assert load_pickle(pkl_path)["market_prices"][0]["market_name"] == "Thanjavur Mandi"

    # Struct fixed-width binary
    bin_path = save_market_struct(tmp_path / "market.bin", rows)
    unpacked = load_market_struct(bin_path)
    assert len(unpacked) == 1
    assert unpacked[0]["price_id"] == "PRC-5001"
    assert unpacked[0]["price_per_quintal"] == 2320.0
