"""Multi-format storage layer: CSV, JSON, Text, and Binary (Member 2)."""

from storage.binary_store import (
    load_market_struct,
    load_pickle,
    save_market_struct,
    save_pickle,
)
from storage.csv_store import read_csv_records, write_csv_records
from storage.data_manager import AgriDataManager
from storage.json_store import read_json_records, write_json_records
from storage.text_store import read_text_summary, write_text_summary

__all__ = [
    "AgriDataManager",
    "load_market_struct",
    "load_pickle",
    "read_csv_records",
    "read_json_records",
    "read_text_summary",
    "save_market_struct",
    "save_pickle",
    "write_csv_records",
    "write_json_records",
    "write_text_summary",
]
