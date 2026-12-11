"""Crop-wise, season-wise, and market-wise report builders plus Matplotlib charts."""

import hashlib
import os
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
)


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


def generate_matplotlib_charts(data_manager, tenant_key: str = "admin") -> dict[str, str]:
    """Render charts into a directory that is served only to the owning account."""
    with _CHART_LOCK:
        return _render_matplotlib_charts(data_manager, tenant_key)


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


def _save_chart_atomically(fig, target_path) -> None:
    """Write a PNG figure to a temporary file and atomically replace target_path."""
    tmp_path = target_path.with_name(
        f".{target_path.name}.{os.getpid()}.{threading.get_ident()}.tmp"
    )
    fig.savefig(tmp_path, format="png", dpi=140, facecolor=fig.get_facecolor())
    os.replace(tmp_path, target_path)


def _render_matplotlib_charts(data_manager, tenant_key: str) -> dict[str, str]:
    """Write PNG charts under the tenant's private report directory."""
    private_key = hashlib.sha256(tenant_key.encode("utf-8")).hexdigest()
    chart_dir = (config.CHARTS_DIR / private_key).resolve()
    chart_dir.mkdir(parents=True, exist_ok=True)
    yield_data = analyze_crop_yields(data_manager.cultivations, data_manager.crops)
    market_data = analyze_market_prices(data_manager.market_prices)

    paths: dict[str, str] = {}

    # 1. Crop-wise total production chart
    crop_rows = yield_data["by_crop"]
    crop_chart = chart_dir / "crop_yield_chart.png"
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
    _save_chart_atomically(fig, crop_chart)
    plt.close(fig)
    paths["crop_chart"] = "crop_yield_chart.png"

    # 2. Season-wise average yield per hectare
    season_rows = yield_data["by_season"]
    season_chart = chart_dir / "season_production_chart.png"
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
    _save_chart_atomically(fig, season_chart)
    plt.close(fig)
    paths["season_chart"] = "season_production_chart.png"

    # 3. Market-wise average price chart
    market_rows = market_data["by_market"]
    market_chart = chart_dir / "market_price_chart.png"
    market_height = min(16.0, max(4.2, 2.0 + len(market_rows) * 0.42))
    fig, ax = plt.subplots(figsize=(8.5, market_height))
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
    _save_chart_atomically(fig, market_chart)
    plt.close(fig)
    paths["market_chart"] = "market_price_chart.png"

    return paths
