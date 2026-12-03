"""Market price record domain model."""

from dataclasses import asdict, dataclass


@dataclass
class MarketPriceRecord:
    """Represents a mandi/market price snapshot for a crop."""

    price_id: str
    crop_code: str
    crop_name: str
    market_name: str
    state: str
    price_per_quintal: float
    arrivals_tonnes: float
    recorded_date: str
    source: str = "manual"

    def to_dict(self) -> dict:
        """Serialize the market price record to a plain dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "MarketPriceRecord":
        """Construct a MarketPriceRecord from a dictionary or CSV row."""
        return cls(
            price_id=str(data["price_id"]).strip().upper(),
            crop_code=str(data["crop_code"]).strip().upper(),
            crop_name=str(data["crop_name"]).strip(),
            market_name=str(data["market_name"]).strip(),
            state=str(data["state"]).strip(),
            price_per_quintal=float(data["price_per_quintal"]),
            arrivals_tonnes=float(data["arrivals_tonnes"]),
            recorded_date=str(data["recorded_date"]).strip(),
            source=str(data.get("source", "manual")).strip(),
        )
