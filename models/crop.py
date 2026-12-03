"""Crop catalog and cultivation activity domain models."""

from dataclasses import asdict, dataclass


@dataclass
class Crop:
    """Represents a crop master definition."""

    crop_code: str
    crop_name: str
    category: str
    season: str
    duration_days: int
    ideal_temp_c: float

    def to_dict(self) -> dict:
        """Serialize the crop definition to a plain dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Crop":
        """Construct a Crop instance from a dictionary or CSV row."""
        return cls(
            crop_code=str(data["crop_code"]).strip().upper(),
            crop_name=str(data["crop_name"]).strip(),
            category=str(data["category"]).strip(),
            season=str(data["season"]).strip().title(),
            duration_days=int(float(data["duration_days"])),
            ideal_temp_c=float(data["ideal_temp_c"]),
        )


@dataclass
class CultivationRecord:
    """Represents a seasonal cultivation and harvest yield record."""

    record_id: str
    farmer_id: str
    land_id: str
    crop_code: str
    season: str
    year: int
    sowing_date: str
    harvest_date: str
    area_planted_ha: float
    yield_kg: float

    @property
    def yield_per_hectare_kg(self) -> float:
        """Return productivity in kg per hectare, guarding against zero area."""
        if self.area_planted_ha <= 0:
            return 0.0
        return round(self.yield_kg / self.area_planted_ha, 2)

    def to_dict(self) -> dict:
        """Serialize the cultivation record to a plain dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "CultivationRecord":
        """Construct a CultivationRecord from a dictionary or CSV row."""
        return cls(
            record_id=str(data["record_id"]).strip().upper(),
            farmer_id=str(data["farmer_id"]).strip().upper(),
            land_id=str(data["land_id"]).strip().upper(),
            crop_code=str(data["crop_code"]).strip().upper(),
            season=str(data["season"]).strip().title(),
            year=int(float(data["year"])),
            sowing_date=str(data["sowing_date"]).strip(),
            harvest_date=str(data["harvest_date"]).strip(),
            area_planted_ha=float(data["area_planted_ha"]),
            yield_kg=float(data["yield_kg"]),
        )
