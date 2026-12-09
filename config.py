"""Central configuration, filesystem paths, and schema constants."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"
CHARTS_DIR = BASE_DIR / "private_charts"
SCRAPER_CACHE_DIR = BASE_DIR / "scraper" / "cache"

DATA_DIR.mkdir(parents=True, exist_ok=True)
CHARTS_DIR.mkdir(parents=True, exist_ok=True)
SCRAPER_CACHE_DIR.mkdir(parents=True, exist_ok=True)

SEASONS = ("Kharif", "Rabi", "Zaid")

CSV_FILES = {
    "farmers": DATA_DIR / "farmers.csv",
    "lands": DATA_DIR / "lands.csv",
    "crops": DATA_DIR / "crops.csv",
    "cultivations": DATA_DIR / "cultivations.csv",
    "weather_soil": DATA_DIR / "weather_soil.csv",
    "market_prices": DATA_DIR / "market_prices.csv",
}

JSON_DATA_FILE = DATA_DIR / "agri_records.json"
TEXT_SUMMARY_FILE = DATA_DIR / "agri_summary.txt"
PICKLE_DATA_FILE = DATA_DIR / "agri_records.pkl"
STRUCT_MARKET_FILE = DATA_DIR / "market_records.bin"
CLIENT_ACTIVITY_FILE = DATA_DIR / "client_activity.json"
DISPATCH_ORDERS_FILE = DATA_DIR / "dispatch_orders.json"
USERS_FILE = DATA_DIR / "users.json"
MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE") or "kisankinetic"

CSV_SCHEMAS = {
    "farmers": ["farmer_id", "name", "phone", "email", "village", "district", "state"],
    "lands": [
        "land_id",
        "farmer_id",
        "area_hectares",
        "soil_type",
        "irrigation_type",
        "location",
    ],
    "crops": [
        "crop_code",
        "crop_name",
        "category",
        "season",
        "duration_days",
        "ideal_temp_c",
    ],
    "cultivations": [
        "record_id",
        "farmer_id",
        "land_id",
        "crop_code",
        "season",
        "year",
        "sowing_date",
        "harvest_date",
        "area_planted_ha",
        "yield_kg",
    ],
    "weather_soil": [
        "observation_id",
        "district",
        "season",
        "date",
        "rainfall_mm",
        "temperature_c",
        "humidity_pct",
        "soil_ph",
        "nitrogen_kg_ha",
        "phosphorus_kg_ha",
        "potassium_kg_ha",
    ],
    "market_prices": [
        "price_id",
        "crop_code",
        "crop_name",
        "market_name",
        "state",
        "price_per_quintal",
        "arrivals_tonnes",
        "recorded_date",
        "source",
    ],
}
