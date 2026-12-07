"""Live agricultural weather extractor (Open-Meteo concurrent API + forecast + risk alerts)."""

from concurrent.futures import ThreadPoolExecutor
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


def compute_weather_alerts(weather_rows: list[dict]) -> list[dict]:
    """Derive actionable agrometeorological risk alerts from hub telemetry and 3-day forecasts."""
    alerts: list[dict] = []
    for row in weather_rows:
        district = row.get("district", "Unknown")
        state = row.get("state", "")
        temp = float(row.get("temperature_c", 0.0))
        humidity = float(row.get("humidity_pct", 0.0))
        rain = float(row.get("rainfall_mm", 0.0))
        wind = float(row.get("wind_kmh", 0.0))
        forecast = row.get("forecast_3d") or []
        rain_3d = sum(float(day.get("rain_mm", 0.0)) for day in forecast)
        max_3d = max((float(day.get("temp_max_c", temp)) for day in forecast), default=temp)

        if temp >= 35.0 or max_3d >= 38.0:
            alerts.append(
                {
                    "district": district,
                    "state": state,
                    "level": "Warning",
                    "type": "Heat Stress Risk",
                    "recommendation": (
                        f"Peak temperature reaching {max(temp, max_3d):.1f}°C in {district}; "
                        "schedule early-morning irrigation and apply organic mulching."
                    ),
                }
            )
        elif temp <= 8.0:
            alerts.append(
                {
                    "district": district,
                    "state": state,
                    "level": "Warning",
                    "type": "Cold / Frost Risk",
                    "recommendation": (
                        f"Low temperature ({temp:.1f}°C) in {district}; "
                        "protect tender seedlings with light evening irrigation."
                    ),
                }
            )

        if rain >= 25.0 or rain_3d >= 50.0:
            alerts.append(
                {
                    "district": district,
                    "state": state,
                    "level": "Alert",
                    "type": "Heavy Rain & Waterlogging",
                    "recommendation": (
                        f"Significant rainfall ({rain:.1f} mm current / {rain_3d:.1f} mm 3-day) in {district}; "
                        "clear field drainage channels and defer fertilizer top-dressing."
                    ),
                }
            )
        elif humidity >= 80.0 and 18.0 <= temp <= 32.0:
            alerts.append(
                {
                    "district": district,
                    "state": state,
                    "level": "Caution",
                    "type": "Fungal & Blight Humidity",
                    "recommendation": (
                        f"High humidity ({humidity:.0f}%) at {temp:.1f}°C in {district}; "
                        "inspect Onion/Paddy leaves for early fungal spots."
                    ),
                }
            )
        elif wind <= 15.0 and rain < 2.0 and humidity < 75.0:
            alerts.append(
                {
                    "district": district,
                    "state": state,
                    "level": "Favorable",
                    "type": "Ideal Spray & Harvest Window",
                    "recommendation": (
                        f"Calm wind ({wind:.1f} km/h) and dry skies in {district}; "
                        "suitable for foliar nutrient spray or grain drying."
                    ),
                }
            )
    return alerts


def _fetch_single_hub(hub: dict) -> dict | None:
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={hub['lat']}&longitude={hub['lon']}"
        f"&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_sum"
        f"&forecast_days=3&timezone=auto"
    )
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=3)
        resp.raise_for_status()
        body = resp.json()
        current = body.get("current", {})
        daily = body.get("daily", {})
        dates = daily.get("time", []) or []
        tmax = daily.get("temperature_2m_max", []) or []
        tmin = daily.get("temperature_2m_min", []) or []
        prcp = daily.get("precipitation_sum", []) or []
        forecast_3d = [
            {
                "date": dates[i],
                "temp_max_c": round(float(tmax[i]), 1) if i < len(tmax) and tmax[i] is not None else None,
                "temp_min_c": round(float(tmin[i]), 1) if i < len(tmin) and tmin[i] is not None else None,
                "rain_mm": round(float(prcp[i]), 2) if i < len(prcp) and prcp[i] is not None else 0.0,
            }
            for i in range(min(3, len(dates)))
        ]
        return {
            "district": hub["district"],
            "state": hub["state"],
            "temperature_c": round(float(current.get("temperature_2m", 26.0)), 1),
            "humidity_pct": round(float(current.get("relative_humidity_2m", 60.0)), 1),
            "rainfall_mm": round(float(current.get("precipitation", 0.0)), 2),
            "wind_kmh": round(float(current.get("wind_speed_10m", 8.0)), 1),
            "forecast_3d": forecast_3d,
            "source": "open-meteo-live",
        }
    except (requests.RequestException, ValueError, TypeError):
        return None


def fetch_live_weather(force_refresh: bool = False) -> dict:
    """Fetch current weather & 3-day forecasts concurrently from Open-Meteo or return cached/fallback data."""
    if not force_refresh:
        cached = read_cache("weather_updates", ttl_minutes=120)
        if cached:
            if cached.get("source") != "fallback-sample" or read_cache("weather_updates", ttl_minutes=10):
                cached.setdefault("alerts", compute_weather_alerts(cached.get("data", [])))
                return cached

    with ThreadPoolExecutor(max_workers=len(AGRI_HUBS)) as executor:
        fetched = list(executor.map(_fetch_single_hub, AGRI_HUBS))
    results = [item for item in fetched if item is not None]

    if results:
        write_cache("weather_updates", results, source="open-meteo-live")
        return {
            "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "source": "open-meteo-live",
            "data": results,
            "alerts": compute_weather_alerts(results),
        }

    fallback_rows = [dict(row) for row in FALLBACK_WEATHER]
    write_cache("weather_updates", fallback_rows, source="fallback-sample")
    return {
        "cached_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": "fallback-sample",
        "data": fallback_rows,
        "alerts": compute_weather_alerts(fallback_rows),
    }
