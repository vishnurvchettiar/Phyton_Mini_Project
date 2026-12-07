"""Permitted web data acquisition layer with robots.txt checks, caching, and fallbacks (Member 4)."""

from scraper.agri_info_scraper import build_dynamic_advisories, fetch_agri_advisories
from scraper.base_scraper import is_safe_public_url
from scraper.price_scraper import fetch_market_prices
from scraper.weather_scraper import compute_weather_alerts, fetch_live_weather

__all__ = [
    "build_dynamic_advisories",
    "compute_weather_alerts",
    "fetch_agri_advisories",
    "fetch_live_weather",
    "fetch_market_prices",
    "is_safe_public_url",
]
