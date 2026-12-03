"""Weather, soil fertility, and climate-yield correlation analysis using NumPy & Pandas."""

import numpy as np
import pandas as pd


def _classify_ph(ph: float) -> str:
    if ph < 6.0:
        return "Acidic"
    if ph <= 7.5:
        return "Optimal / Neutral"
    return "Alkaline"


def analyze_weather_and_soil(weather_records: list) -> dict:
    """Compute seasonal weather stats and district soil nutrient summaries."""
    rows = [w.to_dict() if hasattr(w, "to_dict") else dict(w) for w in weather_records]
    if not rows:
        return {"overall": {}, "by_season": [], "by_district": []}

    df = pd.DataFrame(rows)
    numeric_cols = [
        "rainfall_mm",
        "temperature_c",
        "humidity_pct",
        "soil_ph",
        "nitrogen_kg_ha",
        "phosphorus_kg_ha",
        "potassium_kg_ha",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    overall = {
        "observations": len(df),
        "mean_rainfall_mm": round(float(np.mean(df["rainfall_mm"])), 2),
        "std_rainfall_mm": round(float(np.std(df["rainfall_mm"])), 2),
        "mean_temp_c": round(float(np.mean(df["temperature_c"])), 2),
        "mean_humidity_pct": round(float(np.mean(df["humidity_pct"])), 2),
        "mean_soil_ph": round(float(np.mean(df["soil_ph"])), 2),
    }

    by_season = (
        df.groupby("season", as_index=False)
        .agg(
            observations=("observation_id", "count"),
            avg_rainfall_mm=("rainfall_mm", "mean"),
            total_rainfall_mm=("rainfall_mm", "sum"),
            avg_temp_c=("temperature_c", "mean"),
            avg_humidity_pct=("humidity_pct", "mean"),
            avg_soil_ph=("soil_ph", "mean"),
        )
        .round(2)
    )

    by_district = (
        df.groupby("district", as_index=False)
        .agg(
            observations=("observation_id", "count"),
            avg_rainfall_mm=("rainfall_mm", "mean"),
            avg_temp_c=("temperature_c", "mean"),
            avg_soil_ph=("soil_ph", "mean"),
            avg_nitrogen=("nitrogen_kg_ha", "mean"),
            avg_phosphorus=("phosphorus_kg_ha", "mean"),
            avg_potassium=("potassium_kg_ha", "mean"),
        )
        .round(2)
    )
    by_district["soil_status"] = by_district["avg_soil_ph"].apply(_classify_ph)

    return {
        "overall": overall,
        "by_season": by_season.to_dict(orient="records"),
        "by_district": by_district.to_dict(orient="records"),
    }


def correlate_weather_with_yield(cultivations: list, weather_records: list) -> dict:
    """Compute seasonal correlation between rainfall/temperature and average yield/ha."""
    c_rows = [c.to_dict() if hasattr(c, "to_dict") else dict(c) for c in cultivations]
    w_rows = [
        w.to_dict() if hasattr(w, "to_dict") else dict(w) for w in weather_records
    ]
    if not c_rows or not w_rows:
        return {
            "rainfall_yield_corr": None,
            "temp_yield_corr": None,
            "joined_seasons": [],
        }

    c_df = pd.DataFrame(c_rows)
    c_df["area_planted_ha"] = pd.to_numeric(
        c_df["area_planted_ha"], errors="coerce"
    ).fillna(0.0)
    c_df["yield_kg"] = pd.to_numeric(c_df["yield_kg"], errors="coerce").fillna(0.0)
    c_df["yield_per_ha"] = np.where(
        c_df["area_planted_ha"] > 0, c_df["yield_kg"] / c_df["area_planted_ha"], 0.0
    )

    w_df = pd.DataFrame(w_rows)
    for col in ("rainfall_mm", "temperature_c"):
        w_df[col] = pd.to_numeric(w_df[col], errors="coerce").fillna(0.0)

    c_season = c_df.groupby("season", as_index=False)["yield_per_ha"].mean()
    w_season = w_df.groupby("season", as_index=False)[
        ["rainfall_mm", "temperature_c"]
    ].mean()
    merged = pd.merge(c_season, w_season, on="season", how="inner").round(2)

    rain_corr = None
    temp_corr = None
    if len(merged) >= 2:
        if np.std(merged["rainfall_mm"]) > 0 and np.std(merged["yield_per_ha"]) > 0:
            rain_corr = round(
                float(np.corrcoef(merged["rainfall_mm"], merged["yield_per_ha"])[0, 1]),
                3,
            )
        if np.std(merged["temperature_c"]) > 0 and np.std(merged["yield_per_ha"]) > 0:
            temp_corr = round(
                float(
                    np.corrcoef(merged["temperature_c"], merged["yield_per_ha"])[0, 1]
                ),
                3,
            )

    return {
        "rainfall_yield_corr": rain_corr,
        "temp_yield_corr": temp_corr,
        "joined_seasons": merged.to_dict(orient="records"),
    }
