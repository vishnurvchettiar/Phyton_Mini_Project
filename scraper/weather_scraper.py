"""Live agricultural weather extractor (Open-Meteo public API + cached/sample fallback)."""

from datetime import UTC, datetime

import requests

from scraper.base_scraper import USER_AGENT, read_cache, write_cache

AGRI_HUBS = [
    {"district": "Nashik", "state": "Maharashtra", "lat": 20.00, "lon": 73.78},
    {"district": "Ludhiana", "state": "Punjab", "lat": 30.90, "lon": 75.85},
    {"district": "Thanjavur", "state": "Tamil Nadu", "lat": 10.79, "lon": 79.14},
    {"district": "Indore", "state": "Madhya Pradesh", "lat": 22.72, "lon": 75.86},
]

FALLBACK_WEATHER = [
    {
        "district": "Nashik",
        "state": "Maharashtra",
        "temperature_c": 27.4,
        "humidity_pct": 64.0,
        "rainfall_mm": 6.2,
        "wind_kmh": 11.5,
        "source": "fallback-sample",
    },
    {
        "district": "Ludhiana",
        "state": "Punjab",
        "temperature_c": 23.8,
        "humidity_pct": 52.0,
        "rainfall_mm": 1.4,
        "wind_kmh": 9.8,
        "source": "fallback-sample",
    },
    {
        "district": "Thanjavur",
        "state": "Tamil Nadu",
        "temperature_c": 31.2,
        "humidity_pct": 74.0,
        "rainfall_mm": 12.0,
        "wind_kmh": 14.2,
        "source": "fallback-sample",
    },
    {
        "district": "Indore",
        "state": "Madhya Pradesh",
        "temperature_c": 26.5,
        "humidity_pct": 58.0,
        "rainfall_mm": 3.5,
        "wind_kmh": 10.4,
        "source": "fallback-sample",
    },
]


def fetch_live_weather(force_refresh: bool = False) -> dict:
    """Fetch current weather updates from Open-Meteo or return cached/fallback data."""
    if not force_refresh:
        cached = read_cache("weather_updates", ttl_minutes=120)
        if cached:
            return cached

    results: list[dict] = []
    for hub in AGRI_HUBS:
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={hub['lat']}&longitude={hub['lon']}"
            f"&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
        )
        try:
            resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=3)
            resp.raise_for_status()
            current = resp.json().get("current", {})
            results.append(
                {
                    "district": hub["district"],
                    "state": hub["state"],
                    "temperature_c": round(
                        float(current.get("temperature_2m", 26.0)), 1
                    ),
                    "humidity_pct": round(
                        float(current.get("relative_humidity_2m", 60.0)), 1
                    ),
                    "rainfall_mm": round(float(current.get("precipitation", 0.0)), 2),
                    "wind_kmh": round(float(current.get("wind_speed_10m", 8.0)), 1),
                    "source": "open-meteo-live",
                }
            )
        except (requests.RequestException, ValueError, TypeError):
            continue

    if results:
        write_cache("weather_updates", results, source="open-meteo-live")
        return {
            "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "source": "open-meteo-live",
            "data": results,
        }

    return {
        "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": "fallback-sample",
        "data": FALLBACK_WEATHER,
    }
