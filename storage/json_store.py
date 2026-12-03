"""JSON storage helpers for structured agricultural datasets."""

import json
from datetime import datetime, timezone
from pathlib import Path


def write_json_records(filepath: Path, dataset: dict) -> Path:
    """Persist the complete agricultural dataset dictionary as formatted JSON."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "records": dataset,
    }
    try:
        with filepath.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
        return filepath
    except (OSError, TypeError) as exc:
        raise RuntimeError(f"Failed to write JSON file {filepath}: {exc}") from exc


def read_json_records(filepath: Path) -> dict:
    """Load the JSON dataset file and return the inner records dictionary."""
    if not filepath.exists():
        return {}
    try:
        with filepath.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload.get("records", payload)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Failed to read JSON file {filepath}: {exc}") from exc
