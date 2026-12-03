"""Plain-text report/log persistence helpers."""

from datetime import UTC, datetime
from pathlib import Path


def write_text_summary(filepath: Path, dataset: dict) -> Path:
    """Write a human-readable plain-text ledger of agricultural records."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "====================================================================",
        "SMART AGRICULTURE & CROP MARKET INTELLIGENCE SYSTEM - TEXT LEDGER",
        f"Generated UTC: {datetime.now(UTC).isoformat(timespec='seconds')}",
        "====================================================================",
        "",
    ]

    for section in (
        "farmers",
        "lands",
        "crops",
        "cultivations",
        "weather_soil",
        "market_prices",
    ):
        rows = dataset.get(section, [])
        lines.append(f"[{section.upper()}] Total Records: {len(rows)}")
        lines.append("-" * 68)
        if not rows:
            lines.append("  (No records)")
        else:
            for row in rows:
                formatted = " | ".join(f"{k}={v}" for k, v in row.items())
                lines.append(f"  - {formatted}")
        lines.append("")

    try:
        filepath.write_text("\n".join(lines), encoding="utf-8")
        return filepath
    except OSError as exc:
        raise RuntimeError(f"Failed to write text summary {filepath}: {exc}") from exc


def read_text_summary(filepath: Path) -> str:
    """Read the plain-text ledger content."""
    if not filepath.exists():
        return ""
    return filepath.read_text(encoding="utf-8")
