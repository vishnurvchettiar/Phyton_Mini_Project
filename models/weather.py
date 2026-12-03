"""Weather and soil observation domain model."""

from dataclasses import asdict, dataclass


@dataclass
class WeatherSoilRecord:
    """Represents rainfall, temperature, humidity, and soil NPK/pH telemetry."""

    observation_id: str
    district: str
    season: str
    date: str
    rainfall_mm: float
    temperature_c: float
    humidity_pct: float
    soil_ph: float
    nitrogen_kg_ha: float
    phosphorus_kg_ha: float
    potassium_kg_ha: float

    def to_dict(self) -> dict:
        """Serialize the weather/soil observation to a plain dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "WeatherSoilRecord":
        """Construct a WeatherSoilRecord from a dictionary or CSV row."""
        return cls(
            observation_id=str(data["observation_id"]).strip().upper(),
            district=str(data["district"]).strip(),
            season=str(data["season"]).strip().title(),
            date=str(data["date"]).strip(),
            rainfall_mm=float(data["rainfall_mm"]),
            temperature_c=float(data["temperature_c"]),
            humidity_pct=float(data["humidity_pct"]),
            soil_ph=float(data["soil_ph"]),
            nitrogen_kg_ha=float(data["nitrogen_kg_ha"]),
            phosphorus_kg_ha=float(data["phosphorus_kg_ha"]),
            potassium_kg_ha=float(data["potassium_kg_ha"]),
        )
