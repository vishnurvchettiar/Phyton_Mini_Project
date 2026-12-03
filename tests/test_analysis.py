"""Tests for NumPy & Pandas yield, weather, and market analysis (Member 3)."""

from analysis import (
    analyze_crop_yields,
    analyze_market_prices,
    analyze_weather_and_soil,
    correlate_weather_with_yield,
)
from storage import AgriDataManager


def test_numpy_pandas_analytics_on_seed_data():
    dm = AgriDataManager()
    yield_summary = analyze_crop_yields(dm.cultivations, dm.crops)
    assert yield_summary["kpis"]["total_records"] >= 8
    assert yield_summary["kpis"]["mean_yield_per_ha"] > 0
    assert len(yield_summary["by_crop"]) >= 4

    weather_summary = analyze_weather_and_soil(dm.weather_soil)
    assert weather_summary["overall"]["observations"] >= 6

    corr = correlate_weather_with_yield(dm.cultivations, dm.weather_soil)
    assert len(corr["joined_seasons"]) >= 2

    market_summary = analyze_market_prices(dm.market_prices)
    assert len(market_summary["recommendations"]) >= 4
