"""Permitted web data acquisition layer with robots.txt checks, caching, and fallbacks (Member 4)."""

from scraper.agri_info_scraper import fetch_agri_advisories
from scraper.price_scraper import fetch_market_prices
from scraper.weather_scraper import fetch_live_weather

__all__ = [
    "fetch_agri_advisories",
    "fetch_live_weather",
    "fetch_market_prices",
]
