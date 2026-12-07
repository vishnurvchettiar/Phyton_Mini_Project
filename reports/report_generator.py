"""Crop-wise, season-wise, and market-wise report builders plus Matplotlib charts."""

import re
import threading

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

_CHART_LOCK = threading.Lock()

import config
from analysis import (
    analyze_crop_yields,
    analyze_market_prices,
    analyze_weather_and_soil,
    assess_soil_npk,
    correlate_weather_with_yield,
    recommend_crops_for_districts,
)
from scraper import fetch_live_weather


def build_crop_wise_report(data_manager) -> dict:
    """Generate structured crop-wise yield, stock, and price summary."""
    yield_data = analyze_crop_yields(data_manager.cultivations, data_manager.crops)
    market_data = analyze_market_prices(data_manager.market_prices)
    market_map = {row["crop_code"]: row for row in market_data["by_crop"]}
    best_map = {row["crop_code"]: row for row in market_data["recommendations"]}

    rows: list[dict] = []
    for item in yield_data["by_crop"]:
        code = item["crop_code"]
        m_info = market_map.get(code, {})
        b_info = best_map.get(code, {})
        rows.append(
            {
                **item,
                "current_stock_kg": round(
                    data_manager.inventory.stock_by_crop.get(code, 0.0), 2
                ),
                "avg_market_price": m_info.get("avg_price", 0.0),
                "best_market": b_info.get("best_market", "N/A"),
                "best_price": b_info.get("best_price_per_quintal", 0.0),
            }
        )
    return {
        "title": "Crop-Wise Production & Market Report",
        "rows": rows,
        "kpis": yield_data["kpis"],
    }


def build_season_wise_report(data_manager) -> dict:
    """Generate season-wise production joined with rainfall and temperature averages."""
    yield_data = analyze_crop_yields(data_manager.cultivations, data_manager.crops)
    weather_data = analyze_weather_and_soil(data_manager.weather_soil)
    weather_map = {row["season"]: row for row in weather_data["by_season"]}

    rows: list[dict] = []
    for item in yield_data["by_season"]:
        w_info = weather_map.get(item["season"], {})
        rows.append(
            {
                **item,
                "avg_rainfall_mm": w_info.get("avg_rainfall_mm", 0.0),
                "avg_temp_c": w_info.get("avg_temp_c", 0.0),
                "avg_soil_ph": w_info.get("avg_soil_ph", 0.0),
            }
        )
    return {"title": "Season-Wise Production & Climate Report", "rows": rows}


def build_market_wise_report(data_manager) -> dict:
    """Generate market-wise mandi arrivals, average prices, and best-crop highlights."""
    market_data = analyze_market_prices(data_manager.market_prices)
    return {
        "title": "Market-Wise Price & Arrivals Report",
        "markets": market_data["by_market"],
        "recommendations": market_data["recommendations"],
    }


def chart_filenames(scope: str = "admin") -> dict[str, str]:
    """Return relative static chart paths scoped by tenant/admin to prevent overwrites."""
    safe_scope = re.sub(r"[^A-Za-z0-9_-]", "", scope or "admin") or "admin"
    prefix = "" if safe_scope == "admin" else f"{safe_scope}_"
    return {
        "crop_chart": f"charts/{prefix}crop_yield_chart.png",
        "season_chart": f"charts/{prefix}season_production_chart.png",
        "market_chart": f"charts/{prefix}market_price_chart.png",
        "soil_chart": f"charts/{prefix}soil_npk_chart.png",
    }


def build_intelligence_report(data_manager) -> dict:
    """Assemble a unified agronomic & market intelligence report for JSON export or API."""
    stock_map = getattr(getattr(data_manager, "inventory", None), "stock_by_crop", {})
    farmers = getattr(data_manager, "farmers", [])
    weather_feed = fetch_live_weather(force_refresh=False)
    advisor = recommend_crops_for_districts(
        data_manager.crops,
        data_manager.weather_soil,
        data_manager.market_prices,
        data_manager.cultivations,
    )
    market_data = analyze_market_prices(data_manager.market_prices, stock_by_crop=stock_map)
    correlation = correlate_weather_with_yield(
        data_manager.cultivations, data_manager.weather_soil, farmers=farmers
    )
    return {
        "title": "Smart Agriculture Executive Intelligence Report",
        "soil_health": assess_soil_npk(data_manager.weather_soil),
        "crop_recommendations": advisor["recommendations"],
        "arbitrage_opportunities": market_data["arbitrage"],
        "market_signals": market_data["recommendations"],
        "weather_alerts": weather_feed.get("alerts", []),
        "climate_yield_correlation": correlation,
    }


def generate_matplotlib_charts(data_manager, scope: str = "admin") -> dict[str, str]:
    """Render and save crop, season, market, and soil NPK charts into static/charts/."""
    with _CHART_LOCK:
        return _render_matplotlib_charts(data_manager, scope=scope)


def _style_dark_axes(fig, ax, grid_axis: str = "y") -> None:
    """Apply Dark Cinematic styling so Matplotlib charts match the dashboard theme."""
    fig.patch.set_facecolor("#0b1612")
    ax.set_facecolor("#0e1b16")
    ax.tick_params(colors="#b7d7c8", labelsize=9)
    ax.xaxis.label.set_color("#b7d7c8")
    ax.yaxis.label.set_color("#b7d7c8")
    ax.title.set_color("#ecfdf5")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color("#1e3a2f")
    ax.grid(axis=grid_axis, linestyle="--", alpha=0.3, color="#34d399")


def _render_matplotlib_charts(data_manager, scope: str = "admin") -> dict[str, str]:
    """Thread-locked helper that writes scoped PNG charts into static/charts/."""
    config.CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    yield_data = analyze_crop_yields(data_manager.cultivations, data_manager.crops)
    market_data = analyze_market_prices(data_manager.market_prices)
    soil_rows = assess_soil_npk(data_manager.weather_soil)
    rel_paths = chart_filenames(scope)

    # 1. Crop-wise total production chart
    crop_rows = yield_data["by_crop"]
    crop_chart = config.STATIC_DIR / rel_paths["crop_chart"]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    if crop_rows:
        labels = [r["crop_name"] for r in crop_rows]
        values = [r["total_yield_kg"] for r in crop_rows]
        bars = ax.bar(labels, values, color="#34d399", edgecolor="#059669")
        ax.bar_label(bars, fmt="%.0f", padding=4, fontsize=8, color="#ecfdf5")
    ax.set_title("Crop-Wise Total Production (kg)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Total Yield (kg)")
    ax.tick_params(axis="x", rotation=18)
    _style_dark_axes(fig, ax, grid_axis="y")
    fig.tight_layout()
    fig.savefig(crop_chart, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)

    # 2. Season-wise average yield per hectare
    season_rows = yield_data["by_season"]
    season_chart = config.STATIC_DIR / rel_paths["season_chart"]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    if season_rows:
        labels = [r["season"] for r in season_rows]
        values = [r["avg_yield_per_ha"] for r in season_rows]
        bars = ax.bar(
            labels, values, color=["#34d399", "#fbbf24", "#38bdf8"][: len(labels)]
        )
        ax.bar_label(bars, fmt="%.0f", padding=4, fontsize=9, color="#ecfdf5")
    ax.set_title("Season-Wise Average Yield (kg/ha)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Avg Yield (kg / ha)")
    _style_dark_axes(fig, ax, grid_axis="y")
    fig.tight_layout()
    fig.savefig(season_chart, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)

    # 3. Market-wise average price chart
    market_rows = market_data["by_market"][:8]
    market_chart = config.STATIC_DIR / rel_paths["market_chart"]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    if market_rows:
        labels = [r["market_name"] for r in market_rows]
        values = [r["avg_price_per_quintal"] for r in market_rows]
        bars = ax.barh(labels[::-1], values[::-1], color="#fbbf24", edgecolor="#d97706")
        ax.bar_label(bars, fmt="%.0f", padding=4, fontsize=8, color="#ecfdf5")
    ax.set_title(
        "Market-Wise Average Price (INR / Quintal)", fontsize=12, fontweight="bold"
    )
    ax.set_xlabel("Avg Price (INR / Quintal)")
    _style_dark_axes(fig, ax, grid_axis="x")
    fig.tight_layout()
    fig.savefig(market_chart, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)

    # 4. District Soil NPK & Fertility Index chart
    soil_chart = config.STATIC_DIR / rel_paths["soil_chart"]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    if soil_rows:
        districts = [r["district"] for r in soil_rows]
        n_vals = [r["avg_nitrogen_kg_ha"] for r in soil_rows]
        p_vals = [r["avg_phosphorus_kg_ha"] for r in soil_rows]
        k_vals = [r["avg_potassium_kg_ha"] for r in soil_rows]
        x = list(range(len(districts)))
        width = 0.25
        ax.bar([i - width for i in x], n_vals, width=width, label="Nitrogen (N)", color="#34d399")
        ax.bar(x, p_vals, width=width, label="Phosphorus (P)", color="#fbbf24")
        ax.bar([i + width for i in x], k_vals, width=width, label="Potassium (K)", color="#38bdf8")
        ax.set_xticks(x)
        ax.set_xticklabels(districts, rotation=15)
        ax.legend(facecolor="#0e1b16", edgecolor="#1e3a2f", labelcolor="#ecfdf5", fontsize=8)
    ax.set_title("District Soil NPK Nutrient Profile (kg/ha)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Concentration (kg / ha)")
    _style_dark_axes(fig, ax, grid_axis="y")
    fig.tight_layout()
    fig.savefig(soil_chart, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)

    return rel_paths
