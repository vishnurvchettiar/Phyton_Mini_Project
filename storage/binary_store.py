"""Binary storage helpers using both pickle serialization and struct packing."""

import pickle
import struct
from pathlib import Path

# Fixed-width binary record layout for market prices:
# price_id (12s), crop_code (12s), market_name (24s), price_per_quintal (f),
# arrivals_tonnes (f), recorded_date (12s) -> 68 bytes per record.
MARKET_RECORD_STRUCT = struct.Struct("<12s12s24sff12s")
HEADER_STRUCT = struct.Struct("<4sI")
MAGIC_HEADER = b"AGRI"


def save_pickle(filepath: Path, dataset: dict) -> Path:
    """Serialize the full dataset dictionary into a binary pickle file."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    try:
        with filepath.open("wb") as handle:
            pickle.dump(dataset, handle, protocol=pickle.HIGHEST_PROTOCOL)
        return filepath
    except (OSError, pickle.PicklingError) as exc:
        raise RuntimeError(f"Failed to write pickle file {filepath}: {exc}") from exc


def load_pickle(filepath: Path) -> dict:
    """Deserialize a pickle binary snapshot back into a dictionary."""
    if not filepath.exists():
        return {}
    try:
        with filepath.open("rb") as handle:
            return pickle.load(handle)
    except (OSError, pickle.UnpicklingError, EOFError) as exc:
        raise RuntimeError(f"Failed to read pickle file {filepath}: {exc}") from exc


def _encode_fixed(value: str, size: int) -> bytes:
    return value.encode("utf-8", errors="replace")[:size].ljust(size, b"\x00")


def _decode_fixed(raw: bytes) -> str:
    return raw.rstrip(b"\x00").decode("utf-8", errors="replace")


def save_market_struct(filepath: Path, market_rows: list[dict]) -> Path:
    """Pack market price records into a compact fixed-record binary (.bin) file using struct."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    try:
        with filepath.open("wb") as handle:
            handle.write(HEADER_STRUCT.pack(MAGIC_HEADER, len(market_rows)))
            for row in market_rows:
                packed = MARKET_RECORD_STRUCT.pack(
                    _encode_fixed(str(row["price_id"]), 12),
                    _encode_fixed(str(row["crop_code"]), 12),
                    _encode_fixed(str(row["market_name"]), 24),
                    float(row["price_per_quintal"]),
                    float(row["arrivals_tonnes"]),
                    _encode_fixed(str(row["recorded_date"]), 12),
                )
                handle.write(packed)
        return filepath
    except (OSError, struct.error, KeyError, ValueError) as exc:
        raise RuntimeError(
            f"Failed to pack binary market file {filepath}: {exc}"
        ) from exc


def load_market_struct(filepath: Path) -> list[dict]:
    """Unpack fixed-width binary market price records from a .bin file."""
    if not filepath.exists():
        return []
    try:
        with filepath.open("rb") as handle:
            header = handle.read(HEADER_STRUCT.size)
            if len(header) < HEADER_STRUCT.size:
                return []
            magic, count = HEADER_STRUCT.unpack(header)
            if magic != MAGIC_HEADER:
                raise ValueError("Invalid binary file signature.")

            records: list[dict] = []
            for _ in range(count):
                chunk = handle.read(MARKET_RECORD_STRUCT.size)
                if len(chunk) < MARKET_RECORD_STRUCT.size:
                    break
                p_id, c_code, m_name, price, arrivals, r_date = (
                    MARKET_RECORD_STRUCT.unpack(chunk)
                )
                records.append(
                    {
                        "price_id": _decode_fixed(p_id),
                        "crop_code": _decode_fixed(c_code),
                        "market_name": _decode_fixed(m_name),
                        "price_per_quintal": round(price, 2),
                        "arrivals_tonnes": round(arrivals, 2),
                        "recorded_date": _decode_fixed(r_date),
                    }
                )
            return records
    except (OSError, struct.error, ValueError) as exc:
        raise RuntimeError(
            f"Failed to unpack binary market file {filepath}: {exc}"
        ) from exc
