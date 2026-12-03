"""Land parcel domain model."""

from dataclasses import asdict, dataclass


@dataclass
class LandParcel:
    """Represents an agricultural land parcel owned or cultivated by a farmer."""

    land_id: str
    farmer_id: str
    area_hectares: float
    soil_type: str
    irrigation_type: str
    location: str

    def to_dict(self) -> dict:
        """Serialize the land parcel record to a plain dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "LandParcel":
        """Construct a LandParcel instance from a dictionary or CSV row."""
        return cls(
            land_id=str(data["land_id"]).strip().upper(),
            farmer_id=str(data["farmer_id"]).strip().upper(),
            area_hectares=float(data["area_hectares"]),
            soil_type=str(data["soil_type"]).strip(),
            irrigation_type=str(data["irrigation_type"]).strip(),
            location=str(data["location"]).strip(),
        )
