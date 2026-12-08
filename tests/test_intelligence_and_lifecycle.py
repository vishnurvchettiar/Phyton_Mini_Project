"""Tests for Smart Agriculture intelligence engines, SSRF guards, and lifecycle workflows."""

import shutil

import app as app_module
import config
from analysis import (
    analyze_market_prices,
    assess_soil_npk,
    compute_arbitrage_opportunities,
    correlate_weather_with_yield,
    recommend_crops_for_districts,
)
from reports import generate_matplotlib_charts
from scraper.base_scraper import is_safe_public_url
from scraper.weather_scraper import compute_weather_alerts
from storage import AgriDataManager


def _isolated_manager(tmp_path, monkeypatch):
    data_tmp = tmp_path / "data"
    shutil.copytree(config.DATA_DIR, data_tmp)
    monkeypatch.setattr(config, "DATA_DIR", data_tmp)
    monkeypatch.setattr(
        config,
        "CSV_FILES",
        {k: data_tmp / p.name for k, p in config.CSV_FILES.items()},
    )
    monkeypatch.setattr(config, "JSON_DATA_FILE", data_tmp / "agri_records.json")
    monkeypatch.setattr(config, "TEXT_SUMMARY_FILE", data_tmp / "agri_summary.txt")
    monkeypatch.setattr(config, "PICKLE_DATA_FILE", data_tmp / "agri_records.pkl")
    monkeypatch.setattr(config, "STRUCT_MARKET_FILE", data_tmp / "market_records.bin")
    monkeypatch.setattr(config, "CLIENT_ACTIVITY_FILE", data_tmp / "client_activity.json")
    monkeypatch.setattr(config, "DISPATCH_ORDERS_FILE", data_tmp / "dispatch_orders.json")
    monkeypatch.setattr(config, "USERS_FILE", data_tmp / "users.json")
    monkeypatch.setattr(config, "CHARTS_DIR", tmp_path / "charts")
    monkeypatch.setattr(config, "STATIC_DIR", tmp_path)
    (tmp_path / "charts").mkdir(parents=True, exist_ok=True)
    return AgriDataManager()


def test_ssrf_url_guard_and_weather_alerts():
    assert is_safe_public_url("https://api.open-meteo.com/v1/forecast")
    assert not is_safe_public_url("http://127.0.0.1:5000/admin")
    assert not is_safe_public_url("http://[::ffff:127.0.0.1]/admin")
    assert not is_safe_public_url("http://169.254.169.254/latest/meta-data/")
    assert not is_safe_public_url("http://localhost/internal")
    assert not is_safe_public_url("file:///etc/passwd")

    alerts = compute_weather_alerts(
        [
            {
                "district": "Nagpur",
                "state": "Maharashtra",
                "temperature_c": 39.0,
                "humidity_pct": 30.0,
                "rainfall_mm": 0.0,
                "wind_kmh": 8.0,
                "forecast_3d": [{"date": "2026-05-01", "temp_max_c": 41.0, "rain_mm": 0.0}],
            },
            {
                "district": "Nashik",
                "state": "Maharashtra",
                "temperature_c": 24.0,
                "humidity_pct": 86.0,
                "rainfall_mm": 30.0,
                "wind_kmh": 12.0,
                "forecast_3d": [{"date": "2026-05-01", "temp_max_c": 27.0, "rain_mm": 30.0}],
            },
        ]
    )
    alert_types = {a["type"] for a in alerts}
    assert "Heat Stress Risk" in alert_types
    assert "Heavy Rain & Waterlogging" in alert_types


def test_crop_advisor_arbitrage_and_climate_sensitivity():
    dm = AgriDataManager()
    soil = assess_soil_npk(dm.weather_soil)
    assert len(soil) >= 4
    assert all(0 <= row["fertility_index"] <= 100 for row in soil)

    advisor = recommend_crops_for_districts(
        dm.crops, dm.weather_soil, dm.market_prices, dm.cultivations
    )
    assert advisor["recommendations"]
    top = advisor["recommendations"][0]
    assert 0 <= top["suitability_score"] <= 100
    assert top["tier"] in {"Excellent", "Good", "Moderate", "Low"}

    market_data = analyze_market_prices(
        dm.market_prices, stock_by_crop=dm.inventory.stock_by_crop
    )
    assert market_data["arbitrage"]
    assert all("sell_signal" in rec for rec in market_data["recommendations"])
    arb = compute_arbitrage_opportunities(dm.market_prices, dm.inventory.stock_by_crop)
    assert any(item["potential_gain_inr"] > 0 for item in arb)

    corr = correlate_weather_with_yield(
        dm.cultivations, dm.weather_soil, farmers=dm.farmers
    )
    assert corr["district_season_joined"]
    assert corr["yield_sensitivity"] is not None


def test_referential_integrity_username_uniqueness_and_scoped_charts(tmp_path, monkeypatch):
    dm = _isolated_manager(tmp_path, monkeypatch)

    # Duplicate email prefixes should generate unique usernames cleanly
    u1 = dm.register_client_user("Rahul One", "rahul@gmail.com", "secret123")
    u2 = dm.register_client_user("Rahul Two", "rahul@yahoo.com", "secret123")
    assert u1["username"] != u2["username"]

    # Cross-farmer land_id or excessive planted area must be rejected
    try:
        dm.add_cultivation(
            {
                "record_id": "CUL-9901",
                "farmer_id": "FRM-1001",
                "land_id": "LND-2002",  # Belongs to FRM-1002
                "crop_code": "RIC-101",
                "season": "Kharif",
                "year": "2026",
                "sowing_date": "2026-06-10",
                "harvest_date": "2026-10-15",
                "area_planted_ha": "2.0",
                "yield_kg": "5000",
            }
        )
        assert False, "Expected cross-farmer land rejection"
    except Exception as exc:
        assert "belongs to" in str(exc)

    try:
        dm.add_cultivation(
            {
                "record_id": "CUL-9902",
                "farmer_id": "FRM-1001",
                "land_id": "LND-2001",  # 3.2 ha
                "crop_code": "RIC-101",
                "season": "Kharif",
                "year": "2026",
                "sowing_date": "2026-06-10",
                "harvest_date": "2026-10-15",
                "area_planted_ha": "10.0",
                "yield_kg": "5000",
            }
        )
        assert False, "Expected area overflow rejection"
    except Exception as exc:
        assert "exceeds parcel" in str(exc)

    # Scoped chart paths should not overwrite admin charts
    admin_charts = generate_matplotlib_charts(dm, scope="admin")
    client_charts = generate_matplotlib_charts(dm, scope="client_FRM-1001")
    assert admin_charts["soil_chart"] == "charts/soil_npk_chart.png"
    assert client_charts["crop_chart"] == "charts/client_FRM-1001_crop_yield_chart.png"
    assert (tmp_path / admin_charts["soil_chart"]).exists()
    assert (tmp_path / client_charts["crop_chart"]).exists()


def test_dispatch_cancel_reject_persistent_undo_and_intelligence_apis(tmp_path, monkeypatch):
    dm = _isolated_manager(tmp_path, monkeypatch)
    original_dm = app_module.data_manager
    app_module.data_manager = dm
    try:
        client = app_module.app.test_client()
        assert (
            client.post(
                "/api/auth/login",
                json={"identifier": "arjun.deshmukh@agri.in", "password": "farmer123"},
            ).status_code
            == 200
        )

        # Farmer profile update works for owner
        upd = client.put(
            "/api/farmers/FRM-1001",
            json={"village": "Lasalgaon"},
        )
        assert upd.status_code == 200
        assert upd.get_json()["state"]["farmers"][0]["village"] == "Lasalgaon"

        # Repeated BS4 scrape succeeds with unique IDs and then upserts
        s1 = client.post("/api/market-prices/scrape", json={})
        s2 = client.post("/api/market-prices/scrape", json={})
        assert s1.status_code == 200 and s1.get_json()["counts"]["added"] >= 1
        assert s2.status_code == 200

        # Intelligence APIs and export work for authenticated client
        for endpoint in (
            "/api/intelligence/crop-advisor",
            "/api/intelligence/arbitrage",
            "/api/intelligence/weather-risk",
            "/api/intelligence/summary",
            "/api/dispatch-updates",
            "/download/intelligence",
        ):
            resp = client.get(endpoint)
            assert resp.status_code == 200, f"Endpoint {endpoint} failed"

        # Client books and cancels a pending dispatch
        assert (
            client.post(
                "/api/inventory/dispatch",
                json={
                    "order_id": "DSP-701",
                    "crop_code": "ONIN-105",
                    "market_name": "Lasalgaon APMC",
                    "quantity_kg": 500,
                },
            ).status_code
            == 200
        )
        cancel_resp = client.post("/api/inventory/dispatch/DSP-701/cancel")
        assert cancel_resp.status_code == 200
        assert all(o["order_id"] != "DSP-701" for o in dm.inventory.dispatch_queue)

        # Client books another dispatch; Admin rejects it cleanly
        assert (
            client.post(
                "/api/inventory/dispatch",
                json={
                    "order_id": "DSP-702",
                    "crop_code": "ONIN-105",
                    "market_name": "Lasalgaon APMC",
                    "quantity_kg": 400,
                },
            ).status_code
            == 200
        )
        act_702 = next(
            a["activity_id"]
            for a in dm.client_activity
            if (a.get("metadata") or {}).get("order_id") == "DSP-702"
        )

        # Client books DSP-703 for approve -> dispatch -> persistent undo test
        assert (
            client.post(
                "/api/inventory/dispatch",
                json={
                    "order_id": "DSP-703",
                    "crop_code": "ONIN-105",
                    "market_name": "Lasalgaon APMC",
                    "quantity_kg": 300,
                },
            ).status_code
            == 200
        )
        act_703 = next(
            a["activity_id"]
            for a in dm.client_activity
            if (a.get("metadata") or {}).get("order_id") == "DSP-703"
        )

        admin = app_module.app.test_client()
        assert (
            admin.post(
                "/api/auth/login",
                json={"identifier": "admin", "password": "admin123"},
            ).status_code
            == 200
        )
        assert admin.post(f"/api/admin/activity/{act_702}/reject", json={"reason": "Test"}).status_code == 200
        assert admin.post(f"/api/admin/activity/{act_703}/approve").status_code == 200
        assert admin.post("/api/inventory/process-dispatch").status_code == 200
        assert admin.post("/api/inventory/undo").status_code == 200

        # After reload, DSP-703 must remain Approved and queued (undo persisted!)
        reloaded = AgriDataManager()
        rec_703 = next(o for o in reloaded.dispatch_orders if o["order_id"] == "DSP-703")
        assert rec_703["status"] == "Approved"
        assert [o.order_id for o in reloaded.inventory.dispatch_queue] == ["DSP-703"]
    finally:
        app_module.data_manager = original_dm
