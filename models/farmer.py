"""Farmer profile domain model."""

from dataclasses import asdict, dataclass


@dataclass
class Farmer:
    """Represents a registered farmer in the Smart Agriculture system."""

    farmer_id: str
    name: str
    phone: str
    email: str
    village: str
    district: str
    state: str

    def to_dict(self) -> dict[str, str]:
        """Serialize the farmer record to a plain dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Farmer":
        """Construct a Farmer instance from a dictionary or CSV row."""
        return cls(
            farmer_id=str(data["farmer_id"]).strip().upper(),
            name=str(data["name"]).strip(),
            phone=str(data["phone"]).strip(),
            email=str(data["email"]).strip().lower(),
            village=str(data["village"]).strip(),
            district=str(data["district"]).strip(),
            state=str(data["state"]).strip(),
        )
