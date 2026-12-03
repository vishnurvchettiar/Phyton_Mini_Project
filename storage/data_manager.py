"""Unified DataManager coordinating domain models, validation, inventory, and 4-format storage."""

import threading

import config
from models import (
    Crop,
    CropInventoryManager,
    CultivationRecord,
    Farmer,
    LandParcel,
    MarketPriceRecord,
    WeatherSoilRecord,
)
from storage.binary_store import (
    load_market_struct,
    load_pickle,
    save_market_struct,
    save_pickle,
)
from storage.csv_store import read_csv_records, write_csv_records
from storage.json_store import read_json_records, write_json_records
from storage.text_store import write_text_summary
from validators import (
    ValidationError,
    validate_crop_payload,
    validate_cultivation_payload,
    validate_farmer_payload,
    validate_land_payload,
    validate_market_payload,
    validate_weather_payload,
)


class AgriDataManager:
    """Central facade for loading, validating, updating, and persisting all records."""

    def __init__(self) -> None:
        self.farmers: list[Farmer] = []
        self.lands: list[LandParcel] = []
        self.crops: list[Crop] = []
        self.cultivations: list[CultivationRecord] = []
        self.weather_soil: list[WeatherSoilRecord] = []
        self.market_prices: list[MarketPriceRecord] = []
        self.inventory = CropInventoryManager()
        self._lock = threading.RLock()
        self.load_all()

    def load_all(self) -> None:
        """Load datasets from CSV (falling back to JSON/pickle if CSV is absent) and sync inventory."""
        if all(path.exists() for path in config.CSV_FILES.values()):
            raw = {
                key: read_csv_records(path) for key, path in config.CSV_FILES.items()
            }
        elif config.JSON_DATA_FILE.exists():
            raw = read_json_records(config.JSON_DATA_FILE)
        elif config.PICKLE_DATA_FILE.exists():
            raw = load_pickle(config.PICKLE_DATA_FILE)
        else:
            raw = {key: [] for key in config.CSV_FILES}

        self.farmers = [Farmer.from_dict(r) for r in raw.get("farmers", [])]
        self.lands = [LandParcel.from_dict(r) for r in raw.get("lands", [])]
        self.crops = [Crop.from_dict(r) for r in raw.get("crops", [])]
        self.cultivations = [
            CultivationRecord.from_dict(r) for r in raw.get("cultivations", [])
        ]
        self.weather_soil = [
            WeatherSoilRecord.from_dict(r) for r in raw.get("weather_soil", [])
        ]
        self.market_prices = [
            MarketPriceRecord.from_dict(r) for r in raw.get("market_prices", [])
        ]
        self.inventory.load_from_records(self.cultivations, self.market_prices)

    def to_raw_dict(self) -> dict[str, list[dict]]:
        """Convert all in-memory domain objects into serializable dictionaries."""
        return {
            "farmers": [item.to_dict() for item in self.farmers],
            "lands": [item.to_dict() for item in self.lands],
            "crops": [item.to_dict() for item in self.crops],
            "cultivations": [item.to_dict() for item in self.cultivations],
            "weather_soil": [item.to_dict() for item in self.weather_soil],
            "market_prices": [item.to_dict() for item in self.market_prices],
        }

    def sync_all_formats(self) -> dict[str, str]:
        """Persist all datasets simultaneously into CSV, JSON, Text, and Binary (pickle + struct)."""
        with self._lock:
            raw = self.to_raw_dict()
            for key, path in config.CSV_FILES.items():
                write_csv_records(path, config.CSV_SCHEMAS[key], raw[key])
            write_json_records(config.JSON_DATA_FILE, raw)
            write_text_summary(config.TEXT_SUMMARY_FILE, raw)
            save_pickle(config.PICKLE_DATA_FILE, raw)
            save_market_struct(config.STRUCT_MARKET_FILE, raw["market_prices"])
            return {
                "csv": str(config.DATA_DIR),
                "json": str(config.JSON_DATA_FILE),
                "txt": str(config.TEXT_SUMMARY_FILE),
                "pickle": str(config.PICKLE_DATA_FILE),
                "binary_struct": str(config.STRUCT_MARKET_FILE),
            }

    def add_farmer(self, payload: dict) -> Farmer:
        ok, errors = validate_farmer_payload(payload)
        if not ok:
            raise ValidationError(errors)
        farmer = Farmer.from_dict(payload)
        with self._lock:
            if any(f.farmer_id == farmer.farmer_id for f in self.farmers):
                raise ValidationError([f"Farmer ID {farmer.farmer_id} already exists."])
            self.farmers.append(farmer)
            self.sync_all_formats()
        return farmer

    def add_land(self, payload: dict) -> LandParcel:
        ok, errors = validate_land_payload(payload)
        if not ok:
            raise ValidationError(errors)
        land = LandParcel.from_dict(payload)
        with self._lock:
            if not any(f.farmer_id == land.farmer_id for f in self.farmers):
                raise ValidationError([f"Farmer ID {land.farmer_id} does not exist."])
            if any(item.land_id == land.land_id for item in self.lands):
                raise ValidationError([f"Land ID {land.land_id} already exists."])
            self.lands.append(land)
            self.sync_all_formats()
        return land

    def add_crop(self, payload: dict) -> Crop:
        ok, errors = validate_crop_payload(payload)
        if not ok:
            raise ValidationError(errors)
        crop = Crop.from_dict(payload)
        with self._lock:
            if any(c.crop_code == crop.crop_code for c in self.crops):
                raise ValidationError([f"Crop code {crop.crop_code} already exists."])
            self.crops.append(crop)
            self.sync_all_formats()
        return crop

    def add_cultivation(self, payload: dict) -> CultivationRecord:
        ok, errors = validate_cultivation_payload(payload)
        if not ok:
            raise ValidationError(errors)
        rec = CultivationRecord.from_dict(payload)
        with self._lock:
            if any(c.record_id == rec.record_id for c in self.cultivations):
                raise ValidationError([f"Record ID {rec.record_id} already exists."])
            self.cultivations.append(rec)
            self.inventory.add_stock(
                rec.crop_code, rec.yield_kg, note=f"Harvest {rec.record_id}"
            )
            self.sync_all_formats()
        return rec

    def add_weather_soil(self, payload: dict) -> WeatherSoilRecord:
        ok, errors = validate_weather_payload(payload)
        if not ok:
            raise ValidationError(errors)
        obs = WeatherSoilRecord.from_dict(payload)
        with self._lock:
            if any(w.observation_id == obs.observation_id for w in self.weather_soil):
                raise ValidationError(
                    [f"Observation ID {obs.observation_id} already exists."]
                )
            self.weather_soil.append(obs)
            self.sync_all_formats()
        return obs

    def add_market_price(self, payload: dict) -> MarketPriceRecord:
        ok, errors = validate_market_payload(payload)
        if not ok:
            raise ValidationError(errors)
        price = MarketPriceRecord.from_dict(payload)
        with self._lock:
            if any(p.price_id == price.price_id for p in self.market_prices):
                raise ValidationError([f"Price ID {price.price_id} already exists."])
            self.market_prices.append(price)
            self.inventory.price_index.setdefault(price.crop_code, []).append(
                price.to_dict()
            )
            self.inventory.active_markets.add(price.market_name)
            self.inventory.available_crop_codes.add(price.crop_code)
            self.sync_all_formats()
        return price

    def read_binary_market_preview(self) -> list[dict]:
        """Read directly from the struct-packed binary market file for verification/demo."""
        return load_market_struct(config.STRUCT_MARKET_FILE)
