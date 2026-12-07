"""Menu-driven CLI entry point for Smart Agriculture & Crop Market Intelligence System."""

from pprint import pprint

from analysis import (
    analyze_crop_yields,
    analyze_market_prices,
    analyze_weather_and_soil,
    correlate_weather_with_yield,
    recommend_crops_for_districts,
)
from reports import (
    build_crop_wise_report,
    build_intelligence_report,
    build_market_wise_report,
    build_season_wise_report,
    generate_matplotlib_charts,
)
from scraper import fetch_agri_advisories, fetch_live_weather, fetch_market_prices
from storage import AgriDataManager
from validators import ValidationError


def _prompt_dict(fields: list[tuple[str, str]]) -> dict[str, str]:
    payload: dict[str, str] = {}
    for key, label in fields:
        payload[key] = input(f"  {label}: ").strip()
    return payload


def run_cli() -> None:
    """Interactive terminal menu demonstrating all 5 team modules."""
    dm = AgriDataManager()
    dm.sync_all_formats()

    while True:
        print("\n=== Smart Agriculture & Crop Market Intelligence System (CLI) ===")
        print("1. List / Add Farmer Profile")
        print("2. List / Add Crop & Cultivation Record")
        print("3. Inventory Data Structures (Dict/Set/Stack/Queue)")
        print("4. List / Add Weather & Soil Record")
        print("5. Market Prices & Web Scraper (BS4 + Open-Meteo)")
        print("6. NumPy & Pandas Analytics")
        print("7. Generate Crop/Season/Market Reports & Charts")
        print("8. Sync & Inspect CSV, JSON, Text, and Binary Files")
        print("9. Smart Crop Suitability, NPK & Mandi Arbitrage Advisor")
        print("0. Exit")

        choice = input("Select option: ").strip()

        if choice == "1":
            print(f"\nRegistered Farmers ({len(dm.farmers)}):")
            for f in dm.farmers:
                print(
                    f"  {f.farmer_id} | {f.name} | {f.phone} | {f.district}, {f.state}"
                )
            if input("Add new farmer? (y/n): ").strip().lower() == "y":
                payload = _prompt_dict(
                    [
                        ("farmer_id", "Farmer ID (FRM-XXXX)"),
                        ("name", "Full Name"),
                        ("phone", "Mobile (+91/10-digit)"),
                        ("email", "Email"),
                        ("village", "Village"),
                        ("district", "District"),
                        ("state", "State"),
                    ]
                )
                try:
                    dm.add_farmer(payload)
                    print("Farmer added and saved to all 4 storage formats.")
                except ValidationError as exc:
                    print(f"Regex Validation Error: {exc}")

        elif choice == "2":
            print(f"\nCultivation Records ({len(dm.cultivations)}):")
            for c in dm.cultivations:
                print(
                    f"  {c.record_id} | {c.farmer_id} | {c.crop_code} | {c.season} {c.year} | "
                    f"{c.area_planted_ha} ha | {c.yield_kg} kg ({c.yield_per_hectare_kg} kg/ha)"
                )
            if input("Add new cultivation? (y/n): ").strip().lower() == "y":
                payload = _prompt_dict(
                    [
                        ("record_id", "Record ID (CUL-XXXX)"),
                        ("farmer_id", "Farmer ID (FRM-XXXX)"),
                        ("land_id", "Land ID (LND-XXXX)"),
                        ("crop_code", "Crop Code (e.g., RIC-101)"),
                        ("season", "Season (Kharif/Rabi/Zaid)"),
                        ("year", "Year (20XX)"),
                        ("sowing_date", "Sowing Date (YYYY-MM-DD)"),
                        ("harvest_date", "Harvest Date (YYYY-MM-DD)"),
                        ("area_planted_ha", "Planted Area (ha)"),
                        ("yield_kg", "Yield (kg)"),
                    ]
                )
                try:
                    dm.add_cultivation(payload)
                    print("Cultivation record added.")
                except ValidationError as exc:
                    print(f"Regex Validation Error: {exc}")

        elif choice == "3":
            print("\nInventory Snapshot (Dict, Set, Stack, Queue):")
            pprint(dm.inventory.snapshot())

        elif choice == "4":
            print(f"\nWeather & Soil Records ({len(dm.weather_soil)}):")
            for w in dm.weather_soil:
                print(
                    f"  {w.observation_id} | {w.district} ({w.season}) | Rain: {w.rainfall_mm} mm | "
                    f"Temp: {w.temperature_c} C | Soil pH: {w.soil_ph}"
                )

        elif choice == "5":
            print("\nLive Weather Feed:")
            pprint(fetch_live_weather()["data"])
            print("\nExtracted Web Market Prices:")
            pprint(fetch_market_prices()["data"])
            print("\nAgricultural Advisories:")
            pprint(fetch_agri_advisories()["data"])

        elif choice == "6":
            print("\n--- Yield Analytics (NumPy + Pandas) ---")
            pprint(analyze_crop_yields(dm.cultivations, dm.crops))
            print("\n--- Weather & Soil Summary ---")
            pprint(analyze_weather_and_soil(dm.weather_soil))
            print("\n--- Weather & Yield Correlation ---")
            pprint(correlate_weather_with_yield(dm.cultivations, dm.weather_soil))
            print("\n--- Market Price Spread ---")
            pprint(analyze_market_prices(dm.market_prices))

        elif choice == "7":
            charts = generate_matplotlib_charts(dm)
            print("\nCrop-Wise Report:")
            pprint(build_crop_wise_report(dm)["rows"])
            print("\nSeason-Wise Report:")
            pprint(build_season_wise_report(dm)["rows"])
            print("\nMarket-Wise Report:")
            pprint(build_market_wise_report(dm)["recommendations"])
            print(f"\nCharts saved: {charts}")

        elif choice == "8":
            paths = dm.sync_all_formats()
            print("\nSynchronized All 4 Storage Formats:")
            pprint(paths)
            print("\nStruct Binary Market Preview (first 3):")
            pprint(dm.read_binary_market_preview()[:3])

        elif choice == "9":
            print("\n--- Smart Crop Suitability & Soil NPK Advisor ---")
            advisor = recommend_crops_for_districts(
                dm.crops, dm.weather_soil, dm.market_prices, dm.cultivations
            )
            pprint(advisor["soil_health"])
            print("\nTop 5 District-Crop Recommendations:")
            pprint(advisor["recommendations"][:5])
            print("\n--- Mandi Arbitrage & Weather Risk Alerts ---")
            intel = build_intelligence_report(dm)
            pprint(intel["arbitrage_opportunities"])
            pprint(intel["weather_alerts"])

        elif choice == "0":
            print("Exiting Smart Agriculture System.")
            break
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    run_cli()
