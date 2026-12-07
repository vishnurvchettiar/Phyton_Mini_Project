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


def _safe_pearson(x: np.ndarray, y: np.ndarray) -> float | None:
    if len(x) < 2 or np.std(x) <= 0 or np.std(y) <= 0:
        return None
    return round(float(np.corrcoef(x, y)[0, 1]), 3)


def correlate_weather_with_yield(
    cultivations: list, weather_records: list, farmers: list | None = None
) -> dict:
    """Compute seasonal & district-level climate/NPK correlations and linear yield sensitivity."""
    c_rows = [c.to_dict() if hasattr(c, "to_dict") else dict(c) for c in cultivations]
    w_rows = [
        w.to_dict() if hasattr(w, "to_dict") else dict(w) for w in weather_records
    ]
    if not c_rows or not w_rows:
        return {
            "rainfall_yield_corr": None,
            "temp_yield_corr": None,
            "soil_ph_yield_corr": None,
            "nitrogen_yield_corr": None,
            "joined_seasons": [],
            "district_season_joined": [],
            "yield_sensitivity": None,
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
    for col in ("rainfall_mm", "temperature_c", "soil_ph", "nitrogen_kg_ha"):
        w_df[col] = pd.to_numeric(w_df.get(col, 0.0), errors="coerce").fillna(0.0)

    c_season = c_df.groupby("season", as_index=False)["yield_per_ha"].mean()
    w_season = w_df.groupby("season", as_index=False)[
        ["rainfall_mm", "temperature_c"]
    ].mean()
    merged = pd.merge(c_season, w_season, on="season", how="inner").round(2)

    rain_corr = _safe_pearson(merged["rainfall_mm"].to_numpy(dtype=float), merged["yield_per_ha"].to_numpy(dtype=float)) if len(merged) >= 2 else None
    temp_corr = _safe_pearson(merged["temperature_c"].to_numpy(dtype=float), merged["yield_per_ha"].to_numpy(dtype=float)) if len(merged) >= 2 else None

    district_joined: list[dict] = []
    soil_ph_corr = None
    nitrogen_corr = None
    sensitivity = None

    if farmers:
        f_rows = [f.to_dict() if hasattr(f, "to_dict") else dict(f) for f in farmers]
        farmer_district = {
            str(f.get("farmer_id", "")).upper(): str(f.get("district", "")).strip()
            for f in f_rows
        }
        c_df["district_key"] = c_df["farmer_id"].str.upper().map(farmer_district).fillna("").str.casefold()
        c_df["season_key"] = c_df["season"].astype(str).str.strip().str.casefold()
        w_df["district_key"] = w_df["district"].astype(str).str.strip().str.casefold()
        w_df["season_key"] = w_df["season"].astype(str).str.strip().str.casefold()

        c_ds = c_df.groupby(["district_key", "season_key"], as_index=False).agg(
            yield_per_ha=("yield_per_ha", "mean"),
            records=("record_id", "count"),
        )
        w_ds = w_df.groupby(["district_key", "season_key"], as_index=False).agg(
            district=("district", "first"),
            season=("season", "first"),
            rainfall_mm=("rainfall_mm", "mean"),
            temperature_c=("temperature_c", "mean"),
            soil_ph=("soil_ph", "mean"),
            nitrogen_kg_ha=("nitrogen_kg_ha", "mean"),
        )
        ds_merged = pd.merge(c_ds, w_ds, on=["district_key", "season_key"], how="inner").round(2)
        if not ds_merged.empty:
            district_joined = ds_merged[
                ["district", "season", "records", "yield_per_ha", "rainfall_mm", "temperature_c", "soil_ph", "nitrogen_kg_ha"]
            ].to_dict(orient="records")
            y = ds_merged["yield_per_ha"].to_numpy(dtype=float)
            if len(ds_merged) >= 3:
                soil_ph_corr = _safe_pearson(ds_merged["soil_ph"].to_numpy(dtype=float), y)
                nitrogen_corr = _safe_pearson(ds_merged["nitrogen_kg_ha"].to_numpy(dtype=float), y)
                rain_x = ds_merged["rainfall_mm"].to_numpy(dtype=float)
                temp_x = ds_merged["temperature_c"].to_numpy(dtype=float)
                design = np.column_stack([np.ones(len(y)), rain_x, temp_x])
                coeffs, *_ = np.linalg.lstsq(design, y, rcond=None)
                preds = design @ coeffs
                ss_tot = float(np.sum((y - np.mean(y)) ** 2))
                ss_res = float(np.sum((y - preds) ** 2))
                r_sq = round(1.0 - (ss_res / ss_tot), 3) if ss_tot > 0 else 0.0
                sensitivity = {
                    "sample_pairs": len(ds_merged),
                    "rain_slope_kg_per_mm": round(float(coeffs[1]), 2),
                    "temp_slope_kg_per_c": round(float(coeffs[2]), 2),
                    "r_squared": max(0.0, r_sq),
                }

    return {
        "rainfall_yield_corr": rain_corr,
        "temp_yield_corr": temp_corr,
        "soil_ph_yield_corr": soil_ph_corr,
        "nitrogen_yield_corr": nitrogen_corr,
        "joined_seasons": merged.to_dict(orient="records"),
        "district_season_joined": district_joined,
        "yield_sensitivity": sensitivity,
    }
