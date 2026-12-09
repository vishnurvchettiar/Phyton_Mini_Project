"""Market price comparison, volatility, and best-market recommendation using Pandas & NumPy."""

import numpy as np
import pandas as pd


def analyze_market_prices(market_prices: list) -> dict:
    """Analyze crop price spreads across markets and rank markets by average price."""
    rows = [m.to_dict() if hasattr(m, "to_dict") else dict(m) for m in market_prices]
    if not rows:
        return {"by_crop": [], "by_market": [], "recommendations": []}

    df = pd.DataFrame(rows)
    df["price_per_quintal"] = pd.to_numeric(
        df["price_per_quintal"], errors="coerce"
    ).fillna(0.0)
    df["arrivals_tonnes"] = pd.to_numeric(
        df["arrivals_tonnes"], errors="coerce"
    ).fillna(0.0)

    by_crop = (
        df.groupby(["crop_code", "crop_name"], as_index=False)
        .agg(
            market_count=("market_name", "nunique"),
            min_price=("price_per_quintal", "min"),
            avg_price=("price_per_quintal", "mean"),
            max_price=("price_per_quintal", "max"),
            std_price=(
                "price_per_quintal",
                lambda s: float(np.std(s.to_numpy(dtype=float))),
            ),
            total_arrivals_tonnes=("arrivals_tonnes", "sum"),
        )
        .round(2)
    )
    by_crop["price_spread"] = (by_crop["max_price"] - by_crop["min_price"]).round(2)

    # Best market per crop
    idx = df.groupby("crop_code")["price_per_quintal"].idxmax()
    best_df = df.loc[
        idx,
        [
            "crop_code",
            "crop_name",
            "market_name",
            "state",
            "price_per_quintal",
            "recorded_date",
            "source",
        ],
    ]
    best_df = best_df.rename(
        columns={
            "market_name": "best_market",
            "price_per_quintal": "best_price_per_quintal",
        }
    )

    by_market = (
        df.groupby(["market_name", "state"], as_index=False)
        .agg(
            crops_listed=("crop_code", "nunique"),
            avg_price_per_quintal=("price_per_quintal", "mean"),
            total_arrivals_tonnes=("arrivals_tonnes", "sum"),
        )
        .sort_values("avg_price_per_quintal", ascending=False)
        .round(2)
    )

    return {
        "by_crop": by_crop.sort_values("avg_price", ascending=False).to_dict(
            orient="records"
        ),
        "by_market": by_market.to_dict(orient="records"),
        "recommendations": best_df.sort_values(
            "best_price_per_quintal", ascending=False
        ).to_dict(orient="records"),
    }
