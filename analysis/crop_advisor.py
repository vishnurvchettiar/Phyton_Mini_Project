"""Soil NPK fertility diagnostics and multi-factor crop suitability recommendation engine."""

from collections import defaultdict

import numpy as np


def _rating(value: float, low: float, high: float) -> str:
    if value < low:
        return "Low"
    if value <= high:
        return "Optimal"
    return "High"


def _ph_label(ph: float) -> str:
    if ph < 5.8:
        return "Acidic"
    if ph <= 7.5:
        return "Optimal"
    return "Alkaline"


def assess_soil_npk(weather_records: list) -> list[dict]:
    """Summarize district soil pH and NPK fertility with actionable fertilizer advice."""
    grouped: dict[str, list[dict]] = defaultdict(list)
    for rec in weather_records:
        item = rec.to_dict() if hasattr(rec, "to_dict") else dict(rec)
        grouped[str(item.get("district", "Unknown")).strip()].append(item)

    summaries: list[dict] = []
    for district, rows in sorted(grouped.items()):
        avg_ph = round(float(np.mean([float(r.get("soil_ph", 7.0)) for r in rows])), 2)
        avg_n = round(float(np.mean([float(r.get("nitrogen_kg_ha", 0.0)) for r in rows])), 1)
        avg_p = round(float(np.mean([float(r.get("phosphorus_kg_ha", 0.0)) for r in rows])), 1)
        avg_k = round(float(np.mean([float(r.get("potassium_kg_ha", 0.0)) for r in rows])), 1)
        avg_temp = round(float(np.mean([float(r.get("temperature_c", 25.0)) for r in rows])), 1)
        avg_rain = round(float(np.mean([float(r.get("rainfall_mm", 0.0)) for r in rows])), 1)

        n_status = _rating(avg_n, 240.0, 320.0)
        p_status = _rating(avg_p, 35.0, 55.0)
        k_status = _rating(avg_k, 160.0, 240.0)
        ph_status = _ph_label(avg_ph)

        ph_score = max(0.0, 25.0 - abs(avg_ph - 6.75) * 10.0)
        n_score = min(25.0, (avg_n / 280.0) * 25.0)
        p_score = min(25.0, (avg_p / 48.0) * 25.0)
        k_score = min(25.0, (avg_k / 200.0) * 25.0)
        fertility_index = round(float(ph_score + n_score + p_score + k_score), 1)

        advice_parts: list[str] = []
        if ph_status == "Acidic":
            advice_parts.append("Apply agricultural lime (200-300 kg/ha) to buffer acidity.")
        elif ph_status == "Alkaline":
            advice_parts.append("Apply gypsum and organic compost to lower alkalinity.")
        if n_status == "Low":
            advice_parts.append("Supplement Nitrogen via split urea or neem-coated nitrogen.")
        if p_status == "Low":
            advice_parts.append("Basal-apply DAP / single super phosphate for root vigor.")
        if k_status == "Low":
            advice_parts.append("Apply MOP (potash) to improve grain filling and stress tolerance.")
        if not advice_parts:
            advice_parts.append("NPK and pH are balanced; maintain organic carbon with compost.")

        summaries.append(
            {
                "district": district,
                "observations": len(rows),
                "avg_soil_ph": avg_ph,
                "ph_status": ph_status,
                "avg_nitrogen_kg_ha": avg_n,
                "nitrogen_status": n_status,
                "avg_phosphorus_kg_ha": avg_p,
                "phosphorus_status": p_status,
                "avg_potassium_kg_ha": avg_k,
                "potassium_status": k_status,
                "avg_temp_c": avg_temp,
                "avg_rainfall_mm": avg_rain,
                "fertility_index": fertility_index,
                "fertilizer_advice": " ".join(advice_parts),
            }
        )

    return sorted(summaries, key=lambda x: x["fertility_index"], reverse=True)


def recommend_crops_for_districts(
    crops: list,
    weather_records: list,
    market_prices: list,
    cultivations: list | None = None,
    target_season: str | None = None,
) -> dict:
    """Rank crops per district using temperature fit, soil pH/NPK, rainfall, and mandi value."""
    soil_health = assess_soil_npk(weather_records)
    if not crops or not soil_health:
        return {"soil_health": soil_health, "recommendations": []}

    # Best price by crop_code
    best_market_by_crop: dict[str, dict] = {}
    for mp in market_prices:
        item = mp.to_dict() if hasattr(mp, "to_dict") else dict(mp)
        code = str(item.get("crop_code", "")).upper()
        price = float(item.get("price_per_quintal", 0.0))
        cur = best_market_by_crop.get(code)
        if cur is None or price > float(cur.get("price_per_quintal", 0.0)):
            best_market_by_crop[code] = item

    # Mean historical yield/ha by crop_code
    yields_by_crop: dict[str, list[float]] = defaultdict(list)
    for rec in cultivations or []:
        item = rec.to_dict() if hasattr(rec, "to_dict") else dict(rec)
        area = float(item.get("area_planted_ha", 0.0))
        ykg = float(item.get("yield_kg", 0.0))
        if area > 0 and ykg > 0:
            yields_by_crop[str(item.get("crop_code", "")).upper()].append(ykg / area)

    season_rows: dict[tuple[str, str], dict] = {}
    for w in weather_records:
        item = w.to_dict() if hasattr(w, "to_dict") else dict(w)
        key = (str(item.get("district", "")).strip(), str(item.get("season", "")).strip().title())
        season_rows.setdefault(key, item)

    recommendations: list[dict] = []
    for district_info in soil_health:
        district = district_info["district"]
        for crop in crops:
            c = crop.to_dict() if hasattr(crop, "to_dict") else dict(crop)
            crop_season = str(c.get("season", "Kharif")).title()
            if target_season and crop_season.lower() != target_season.strip().lower():
                continue

            seasonal_weather = season_rows.get((district, crop_season))
            ref_temp = float(
                seasonal_weather["temperature_c"]
                if seasonal_weather
                else district_info["avg_temp_c"]
            )
            ref_rain = float(
                seasonal_weather["rainfall_mm"]
                if seasonal_weather
                else district_info["avg_rainfall_mm"]
            )
            ideal_temp = float(c.get("ideal_temp_c", 25.0))

            # Score components (0-100)
            temp_diff = abs(ref_temp - ideal_temp)
            temp_score = max(0.0, 35.0 - temp_diff * 2.5)
            ph_score = max(0.0, 25.0 - abs(district_info["avg_soil_ph"] - 6.75) * 10.0)
            npk_score = (district_info["fertility_index"] / 100.0) * 25.0
            season_bonus = 10.0 if seasonal_weather else 5.0
            rain_bonus = 5.0 if (crop_season != "Kharif" or ref_rain >= 100.0) else 2.5
            total_score = round(min(100.0, temp_score + ph_score + npk_score + season_bonus + rain_bonus), 1)

            if total_score >= 80:
                tier = "Excellent"
            elif total_score >= 65:
                tier = "Good"
            elif total_score >= 50:
                tier = "Moderate"
            else:
                tier = "Low"

            code = str(c["crop_code"]).upper()
            best_mkt = best_market_by_crop.get(code, {})
            best_price = float(best_mkt.get("price_per_quintal", 0.0))
            avg_yha = (
                round(float(np.mean(yields_by_crop[code])), 1)
                if yields_by_crop.get(code)
                else 3500.0
            )
            est_rev_ha = round((avg_yha / 100.0) * best_price, 0) if best_price > 0 else 0.0

            recommendations.append(
                {
                    "district": district,
                    "crop_code": code,
                    "crop_name": c["crop_name"],
                    "season": crop_season,
                    "suitability_score": total_score,
                    "tier": tier,
                    "temp_delta_c": round(ref_temp - ideal_temp, 1),
                    "soil_diagnosis": (
                        f"pH {district_info['avg_soil_ph']} ({district_info['ph_status']}), "
                        f"NPK {district_info['nitrogen_status']}/{district_info['phosphorus_status']}/{district_info['potassium_status']}"
                    ),
                    "fertilizer_advice": district_info["fertilizer_advice"],
                    "best_market": best_mkt.get("market_name", "N/A"),
                    "best_price_per_quintal": best_price,
                    "expected_yield_kg_ha": avg_yha,
                    "est_revenue_per_ha": est_rev_ha,
                }
            )

    recommendations.sort(
        key=lambda item: (item["suitability_score"], item["est_revenue_per_ha"]),
        reverse=True,
    )
    return {
        "soil_health": soil_health,
        "recommendations": recommendations,
    }
