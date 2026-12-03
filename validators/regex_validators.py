"""Compiled regular expression validators for agricultural and market entities."""

import re
from datetime import datetime


class ValidationError(ValueError):
    """Raised when one or more fields fail regex or domain validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


PATTERNS = {
    "farmer_id": re.compile(r"^FRM-\d{4}$"),
    "land_id": re.compile(r"^LND-\d{4}$"),
    "record_id": re.compile(r"^CUL-\d{4}$"),
    "observation_id": re.compile(r"^OBS-\d{4}$"),
    "price_id": re.compile(r"^PRC-\d{4}$"),
    "crop_code": re.compile(r"^[A-Z]{3,5}-\d{2,3}$"),
    "phone": re.compile(r"^(?:\+91[- ]?)?[6-9]\d{9}$"),
    "email": re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"),
    "name": re.compile(r"^[A-Za-z][A-Za-z .'-]{1,58}[A-Za-z.]$"),
    "iso_date": re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$"),
    "decimal": re.compile(r"^-?\d+(?:\.\d{1,2})?$"),
    "positive_decimal": re.compile(r"^\d+(?:\.\d{1,2})?$"),
    "season": re.compile(r"^(?:Kharif|Rabi|Zaid)$", re.IGNORECASE),
    "year": re.compile(r"^20\d{2}$"),
}


def validate_farmer_id(farmer_id: str) -> bool:
    """Validate farmer ID format (e.g., FRM-1001)."""
    return bool(PATTERNS["farmer_id"].match(str(farmer_id).strip().upper()))


def validate_phone(phone: str) -> bool:
    """Validate 10-digit Indian mobile number with optional +91 prefix."""
    return bool(PATTERNS["phone"].match(str(phone).strip()))


def validate_email(email: str) -> bool:
    """Validate standard email format."""
    return bool(PATTERNS["email"].match(str(email).strip()))


def validate_crop_code(crop_code: str) -> bool:
    """Validate crop code format (e.g., RIC-101, WHT-102, MAIZ-103)."""
    return bool(PATTERNS["crop_code"].match(str(crop_code).strip().upper()))


def validate_date(date_str: str) -> bool:
    """Validate YYYY-MM-DD syntax and calendar validity."""
    text = str(date_str).strip()
    if not PATTERNS["iso_date"].match(text):
        return False
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_price_record(price_per_quintal: object, arrivals_tonnes: object) -> bool:
    """Validate numeric market price (> 0) and arrivals (>= 0)."""
    p_str = str(price_per_quintal).strip()
    a_str = str(arrivals_tonnes).strip()
    if not PATTERNS["positive_decimal"].match(p_str) or not PATTERNS[
        "positive_decimal"
    ].match(a_str):
        return False
    return float(p_str) > 0 and float(a_str) >= 0


def validate_farmer_payload(data: dict) -> tuple[bool, list[str]]:
    """Validate all fields for a Farmer profile."""
    errors: list[str] = []
    if not validate_farmer_id(data.get("farmer_id", "")):
        errors.append("Farmer ID must match FRM-XXXX (e.g., FRM-1001).")
    if not PATTERNS["name"].match(str(data.get("name", "")).strip()):
        errors.append("Farmer name must be 3-60 alphabetic characters.")
    if not validate_phone(data.get("phone", "")):
        errors.append("Phone must be a valid 10-digit mobile number (optional +91).")
    if not validate_email(data.get("email", "")):
        errors.append("Email address is invalid.")
    for field in ("village", "district", "state"):
        if len(str(data.get(field, "")).strip()) < 2:
            errors.append(f"{field.title()} must be at least 2 characters.")
    return (len(errors) == 0, errors)


def validate_land_payload(data: dict) -> tuple[bool, list[str]]:
    """Validate all fields for a LandParcel."""
    errors: list[str] = []
    if not PATTERNS["land_id"].match(str(data.get("land_id", "")).strip().upper()):
        errors.append("Land ID must match LND-XXXX (e.g., LND-2001).")
    if not validate_farmer_id(data.get("farmer_id", "")):
        errors.append("Farmer ID must match FRM-XXXX.")
    area = str(data.get("area_hectares", "")).strip()
    if not PATTERNS["positive_decimal"].match(area) or float(area) <= 0:
        errors.append("Area (hectares) must be a positive decimal.")
    for field in ("soil_type", "irrigation_type", "location"):
        if len(str(data.get(field, "")).strip()) < 2:
            errors.append(f"{field.replace('_', ' ').title()} is required.")
    return (len(errors) == 0, errors)


def validate_crop_payload(data: dict) -> tuple[bool, list[str]]:
    """Validate all fields for a Crop master entry."""
    errors: list[str] = []
    if not validate_crop_code(data.get("crop_code", "")):
        errors.append("Crop code must match AAA-NN or AAAA-NNN (e.g., RIC-101).")
    if len(str(data.get("crop_name", "")).strip()) < 2:
        errors.append("Crop name is required.")
    if not PATTERNS["season"].match(str(data.get("season", "")).strip()):
        errors.append("Season must be Kharif, Rabi, or Zaid.")
    dur = str(data.get("duration_days", "")).strip()
    if not dur.isdigit() or not (20 <= int(dur) <= 365):
        errors.append("Duration days must be an integer between 20 and 365.")
    temp = str(data.get("ideal_temp_c", "")).strip()
    if not PATTERNS["decimal"].match(temp) or not (-5 <= float(temp) <= 50):
        errors.append("Ideal temperature must be between -5 and 50 °C.")
    return (len(errors) == 0, errors)


def validate_cultivation_payload(data: dict) -> tuple[bool, list[str]]:
    """Validate all fields for a CultivationRecord."""
    errors: list[str] = []
    if not PATTERNS["record_id"].match(str(data.get("record_id", "")).strip().upper()):
        errors.append("Record ID must match CUL-XXXX.")
    if not validate_farmer_id(data.get("farmer_id", "")):
        errors.append("Farmer ID must match FRM-XXXX.")
    if not PATTERNS["land_id"].match(str(data.get("land_id", "")).strip().upper()):
        errors.append("Land ID must match LND-XXXX.")
    if not validate_crop_code(data.get("crop_code", "")):
        errors.append("Crop code must match AAA-NN / AAAA-NNN.")
    if not PATTERNS["season"].match(str(data.get("season", "")).strip()):
        errors.append("Season must be Kharif, Rabi, or Zaid.")
    if not PATTERNS["year"].match(str(data.get("year", "")).strip()):
        errors.append("Year must be in 20XX format.")
    sow = str(data.get("sowing_date", "")).strip()
    har = str(data.get("harvest_date", "")).strip()
    if not validate_date(sow):
        errors.append("Sowing date must be a valid YYYY-MM-DD date.")
    if not validate_date(har):
        errors.append("Harvest date must be a valid YYYY-MM-DD date.")
    if validate_date(sow) and validate_date(har) and har < sow:
        errors.append("Harvest date cannot precede sowing date.")
    for num_field, label in (
        ("area_planted_ha", "Planted area"),
        ("yield_kg", "Yield (kg)"),
    ):
        val = str(data.get(num_field, "")).strip()
        if not PATTERNS["positive_decimal"].match(val) or float(val) <= 0:
            errors.append(f"{label} must be a positive number.")
    return (len(errors) == 0, errors)


def validate_weather_payload(data: dict) -> tuple[bool, list[str]]:
    """Validate weather and soil observation fields."""
    errors: list[str] = []
    if not PATTERNS["observation_id"].match(
        str(data.get("observation_id", "")).strip().upper()
    ):
        errors.append("Observation ID must match OBS-XXXX.")
    if len(str(data.get("district", "")).strip()) < 2:
        errors.append("District is required.")
    if not PATTERNS["season"].match(str(data.get("season", "")).strip()):
        errors.append("Season must be Kharif, Rabi, or Zaid.")
    if not validate_date(data.get("date", "")):
        errors.append("Date must be a valid YYYY-MM-DD date.")
    ph_str = str(data.get("soil_ph", "")).strip()
    if not PATTERNS["positive_decimal"].match(ph_str) or not (
        0.0 <= float(ph_str) <= 14.0
    ):
        errors.append("Soil pH must be between 0.0 and 14.0.")
    for field in (
        "rainfall_mm",
        "humidity_pct",
        "nitrogen_kg_ha",
        "phosphorus_kg_ha",
        "potassium_kg_ha",
    ):
        val = str(data.get(field, "")).strip()
        if not PATTERNS["positive_decimal"].match(val):
            errors.append(f"{field.replace('_', ' ').title()} must be non-negative.")
    temp = str(data.get("temperature_c", "")).strip()
    if not PATTERNS["decimal"].match(temp) or not (-10 <= float(temp) <= 55):
        errors.append("Temperature must be between -10 and 55 °C.")
    return (len(errors) == 0, errors)


def validate_market_payload(data: dict) -> tuple[bool, list[str]]:
    """Validate all fields for a MarketPriceRecord."""
    errors: list[str] = []
    if not PATTERNS["price_id"].match(str(data.get("price_id", "")).strip().upper()):
        errors.append("Price ID must match PRC-XXXX.")
    if not validate_crop_code(data.get("crop_code", "")):
        errors.append("Crop code must match AAA-NN / AAAA-NNN.")
    if len(str(data.get("crop_name", "")).strip()) < 2:
        errors.append("Crop name is required.")
    if len(str(data.get("market_name", "")).strip()) < 2:
        errors.append("Market name is required.")
    if len(str(data.get("state", "")).strip()) < 2:
        errors.append("State is required.")
    if not validate_price_record(
        data.get("price_per_quintal", ""), data.get("arrivals_tonnes", "")
    ):
        errors.append(
            "Price per quintal (> 0) and arrivals (>= 0) must be valid decimals."
        )
    if not validate_date(data.get("recorded_date", "")):
        errors.append("Recorded date must be a valid YYYY-MM-DD date.")
    return (len(errors) == 0, errors)
