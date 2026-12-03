"""Crop yield and seasonal production analysis using NumPy and Pandas."""

import numpy as np
import pandas as pd


def _to_cultivation_df(cultivations: list, crops: list | None = None) -> pd.DataFrame:
    rows = [c.to_dict() if hasattr(c, "to_dict") else dict(c) for c in cultivations]
    if not rows:
        return pd.DataFrame(
            columns=[
                "record_id",
                "farmer_id",
                "land_id",
                "crop_code",
                "crop_name",
                "season",
                "year",
                "area_planted_ha",
                "yield_kg",
                "yield_per_ha",
            ]
        )

    df = pd.DataFrame(rows)
    df["area_planted_ha"] = pd.to_numeric(
        df["area_planted_ha"], errors="coerce"
    ).fillna(0.0)
    df["yield_kg"] = pd.to_numeric(df["yield_kg"], errors="coerce").fillna(0.0)
    df["yield_per_ha"] = np.where(
        df["area_planted_ha"] > 0,
        np.round(df["yield_kg"] / df["area_planted_ha"], 2),
        0.0,
    )

    if crops:
        crop_map = {
            (c.crop_code if hasattr(c, "crop_code") else c["crop_code"]): (
                c.crop_name if hasattr(c, "crop_name") else c["crop_name"]
            )
            for c in crops
        }
        df["crop_name"] = df["crop_code"].map(crop_map).fillna(df["crop_code"])
    else:
        df["crop_name"] = df["crop_code"]
    return df


def compute_overall_kpis(cultivations: list, crops: list | None = None) -> dict:
    """Compute headline production metrics using NumPy vectorized operations."""
    df = _to_cultivation_df(cultivations, crops)
    if df.empty:
        return {
            "total_records": 0,
            "total_production_kg": 0.0,
            "total_area_ha": 0.0,
            "mean_yield_per_ha": 0.0,
            "std_yield_per_ha": 0.0,
            "p75_yield_per_ha": 0.0,
            "top_crop": "N/A",
        }

    yield_arr = df["yield_per_ha"].to_numpy(dtype=float)
    total_prod = float(np.sum(df["yield_kg"].to_numpy(dtype=float)))
    total_area = float(np.sum(df["area_planted_ha"].to_numpy(dtype=float)))
    top_crop = (
        df.groupby("crop_name")["yield_kg"].sum().sort_values(ascending=False).index[0]
    )

    return {
        "total_records": len(df),
        "total_production_kg": round(total_prod, 2),
        "total_area_ha": round(total_area, 2),
        "mean_yield_per_ha": round(float(np.mean(yield_arr)), 2),
        "std_yield_per_ha": round(float(np.std(yield_arr)), 2),
        "p75_yield_per_ha": round(float(np.percentile(yield_arr, 75)), 2),
        "top_crop": str(top_crop),
    }


def analyze_crop_yields(cultivations: list, crops: list | None = None) -> dict:
    """Return crop-wise, season-wise, and farmer-wise production tables via Pandas groupby."""
    df = _to_cultivation_df(cultivations, crops)
    if df.empty:
        return {
            "by_crop": [],
            "by_season": [],
            "by_farmer": [],
            "kpis": compute_overall_kpis([]),
        }

    by_crop = (
        df.groupby(["crop_code", "crop_name"], as_index=False)
        .agg(
            records=("record_id", "count"),
            total_area_ha=("area_planted_ha", "sum"),
            total_yield_kg=("yield_kg", "sum"),
            avg_yield_per_ha=("yield_per_ha", "mean"),
            max_yield_per_ha=("yield_per_ha", "max"),
        )
        .sort_values("total_yield_kg", ascending=False)
    )
    for col in (
        "total_area_ha",
        "total_yield_kg",
        "avg_yield_per_ha",
        "max_yield_per_ha",
    ):
        by_crop[col] = by_crop[col].round(2)

    by_season = (
        df.groupby("season", as_index=False)
        .agg(
            records=("record_id", "count"),
            total_area_ha=("area_planted_ha", "sum"),
            total_yield_kg=("yield_kg", "sum"),
            avg_yield_per_ha=("yield_per_ha", "mean"),
        )
        .sort_values("total_yield_kg", ascending=False)
    )
    for col in ("total_area_ha", "total_yield_kg", "avg_yield_per_ha"):
        by_season[col] = by_season[col].round(2)

    by_farmer = (
        df.groupby("farmer_id", as_index=False)
        .agg(
            cultivations=("record_id", "count"),
            total_area_ha=("area_planted_ha", "sum"),
            total_yield_kg=("yield_kg", "sum"),
            avg_yield_per_ha=("yield_per_ha", "mean"),
        )
        .sort_values("total_yield_kg", ascending=False)
    )
    for col in ("total_area_ha", "total_yield_kg", "avg_yield_per_ha"):
        by_farmer[col] = by_farmer[col].round(2)

    return {
        "kpis": compute_overall_kpis(cultivations, crops),
        "by_crop": by_crop.to_dict(orient="records"),
        "by_season": by_season.to_dict(orient="records"),
        "by_farmer": by_farmer.to_dict(orient="records"),
    }
