"""Market price comparison, volatility, arbitrage, and best-market recommendation using Pandas & NumPy."""

import numpy as np
import pandas as pd


def _classify_sell_signal(best_price: float, avg_price: float, spread_pct: float) -> str:
    if best_price <= 0 or avg_price <= 0:
        return "Hold / Monitor"
    premium_pct = ((best_price - avg_price) / avg_price) * 100.0
    if premium_pct >= 3.0 or spread_pct >= 6.0:
        return "Strong Sell"
    if best_price >= avg_price:
        return "Sell"
    return "Hold / Monitor"


def compute_arbitrage_opportunities(
    market_prices: list, stock_by_crop: dict[str, float] | None = None
) -> list[dict]:
    """Identify inter-mandi price spreads and projected revenue upside for stocked crops."""
    rows = [m.to_dict() if hasattr(m, "to_dict") else dict(m) for m in market_prices]
    if not rows:
        return []

    df = pd.DataFrame(rows)
    df["price_per_quintal"] = pd.to_numeric(
        df["price_per_quintal"], errors="coerce"
    ).fillna(0.0)
    df["arrivals_tonnes"] = pd.to_numeric(
        df["arrivals_tonnes"], errors="coerce"
    ).fillna(0.0)

    opportunities: list[dict] = []
    stock_map = stock_by_crop or {}
    for code, group in df.groupby("crop_code"):
        if group["market_name"].nunique() < 2:
            continue
        best_row = group.loc[group["price_per_quintal"].idxmax()]
        low_row = group.loc[group["price_per_quintal"].idxmin()]
        spread = round(
            float(best_row["price_per_quintal"]) - float(low_row["price_per_quintal"]),
            2,
        )
        low_price = float(low_row["price_per_quintal"])
        spread_pct = round((spread / low_price) * 100.0, 2) if low_price > 0 else 0.0
        stock_kg = round(float(stock_map.get(str(code), 0.0)), 2)
        potential_gain = round((stock_kg / 100.0) * spread, 2) if stock_kg > 0 else 0.0

        opportunities.append(
            {
                "crop_code": str(code),
                "crop_name": str(best_row["crop_name"]),
                "best_market": str(best_row["market_name"]),
                "best_price_per_quintal": round(float(best_row["price_per_quintal"]), 2),
                "lowest_market": str(low_row["market_name"]),
                "lowest_price_per_quintal": round(low_price, 2),
                "spread_per_quintal": spread,
                "spread_pct": spread_pct,
                "available_stock_kg": stock_kg,
                "potential_gain_inr": potential_gain,
            }
        )

    return sorted(
        opportunities,
        key=lambda item: (item["potential_gain_inr"], item["spread_per_quintal"]),
        reverse=True,
    )


def analyze_market_prices(
    market_prices: list, stock_by_crop: dict[str, float] | None = None
) -> dict:
    """Analyze crop price spreads, volatility, sell signals, and rank markets by price."""
    rows = [m.to_dict() if hasattr(m, "to_dict") else dict(m) for m in market_prices]
    if not rows:
        return {"by_crop": [], "by_market": [], "recommendations": [], "arbitrage": []}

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
    by_crop["price_spread_pct"] = np.where(
        by_crop["min_price"] > 0,
        np.round((by_crop["price_spread"] / by_crop["min_price"]) * 100.0, 2),
        0.0,
    )
    by_crop["volatility_cv_pct"] = np.where(
        by_crop["avg_price"] > 0,
        np.round((by_crop["std_price"] / by_crop["avg_price"]) * 100.0, 2),
        0.0,
    )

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
            "arrivals_tonnes",
            "recorded_date",
        ],
    ].rename(
        columns={
            "market_name": "best_market",
            "price_per_quintal": "best_price_per_quintal",
        }
    )
    best_df = pd.merge(
        best_df,
        by_crop[["crop_code", "min_price", "avg_price", "price_spread", "price_spread_pct", "volatility_cv_pct"]],
        on="crop_code",
        how="left",
    )
    best_df["sell_signal"] = [
        _classify_sell_signal(float(bp), float(ap), float(sp))
        for bp, ap, sp in zip(
            best_df["best_price_per_quintal"],
            best_df["avg_price"],
            best_df["price_spread_pct"],
        )
    ]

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
    by_market["liquidity_tier"] = np.where(
        by_market["total_arrivals_tonnes"] >= 300,
        "High Liquidity",
        np.where(by_market["total_arrivals_tonnes"] >= 150, "Moderate Liquidity", "Thin Volume"),
    )

    return {
        "by_crop": by_crop.sort_values("avg_price", ascending=False).to_dict(
            orient="records"
        ),
        "by_market": by_market.to_dict(orient="records"),
        "recommendations": best_df.sort_values(
            "best_price_per_quintal", ascending=False
        ).to_dict(orient="records"),
        "arbitrage": compute_arbitrage_opportunities(rows, stock_by_crop=stock_by_crop),
    }
