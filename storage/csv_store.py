"""CSV storage helpers with strict schema ordering and UTF-8 handling."""

import csv
from pathlib import Path


def read_csv_records(filepath: Path) -> list[dict[str, str]]:
    """Read all rows from a CSV file as a list of dictionaries."""
    if not filepath.exists():
        return []
    try:
        with filepath.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))
    except OSError as exc:
        raise RuntimeError(f"Failed to read CSV file {filepath}: {exc}") from exc


def write_csv_records(filepath: Path, fieldnames: list[str], rows: list[dict]) -> Path:
    """Write a list of record dicts to CSV using the specified column order."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    try:
        with filepath.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle, fieldnames=fieldnames, extrasaction="ignore"
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        return filepath
    except OSError as exc:
        raise RuntimeError(f"Failed to write CSV file {filepath}: {exc}") from exc
